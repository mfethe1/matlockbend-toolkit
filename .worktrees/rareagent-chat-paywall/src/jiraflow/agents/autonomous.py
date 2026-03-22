"""Autonomous Agent with ReAct loop capabilities.

Cost / safety controls:
- Bounded in-memory history and file cache
- Hard cap on *context* size (approx token counting)
- Hard cap on *response* tokens per LLM call

We intentionally use a lightweight token estimator (chars/4) to avoid a hard
runtime dependency on tiktoken while still enforcing strict budgets.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from typing import Any, Protocol
from uuid import uuid4

import structlog
from pydantic import BaseModel

from jiraflow.agents.task import AgentTask, TaskResult, TaskStatus
from jiraflow.integrations.github import GitHubClient

logger = structlog.get_logger()

# Configuration constants
MAX_HISTORY_ENTRIES = 50  # Maximum conversation history entries to keep
MAX_FILE_CACHE_SIZE = 20  # Maximum number of files to cache
MAX_FILE_CONTENT_SIZE = 100_000  # Maximum file content size to cache (100KB)

# Approximate token budget controls
MAX_CONTEXT_TOKENS = 12_000  # hard cap for all messages sent to the model
MAX_RESPONSE_TOKENS = 2_048  # hard cap for one model response
MAX_MESSAGE_CHARS = 16_000  # hard cap per history entry (prevents huge file dumps)


def estimate_tokens(text: str) -> int:
    """Approximate token count.

    This is intentionally conservative and dependency-free.
    """

    if not text:
        return 0
    return max(1, len(text) // 4)


class BoundedLRUCache(OrderedDict):
    """A bounded LRU cache implementation."""

    def __init__(self, max_size: int = 20):
        super().__init__()
        self.max_size = max_size

    def __getitem__(self, key):
        self.move_to_end(key)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if key in self:
            self.move_to_end(key)
        super().__setitem__(key, value)
        while len(self) > self.max_size:
            oldest_key = next(iter(self))
            del self[oldest_key]
            logger.debug("file_cache_evicted", key=oldest_key)


class ToolResult(BaseModel):
    output: str
    error: str | None = None
    success: bool


class AgentTool(Protocol):
    async def execute(self, **kwargs) -> ToolResult: ...


class AutonomousAgent:
    """Autonomous agent that uses a ReAct loop to solve tasks."""

    def __init__(
        self,
        task: AgentTask,
        github_client: GitHubClient,
        anthropic_client: Any,  # Any to avoid circular imports / allow easy mocking
        model: str = "claude-sonnet-4-5",  # Upgraded from Claude 3.5 (2024) to 4.5 (2026)
        max_steps: int = 10,
        max_history: int = MAX_HISTORY_ENTRIES,
        max_file_cache: int = MAX_FILE_CACHE_SIZE,
        max_context_tokens: int = MAX_CONTEXT_TOKENS,
        max_response_tokens: int = MAX_RESPONSE_TOKENS,
    ):
        self.task = task
        self.gh = github_client
        self.ai = anthropic_client
        self.model = model
        self.max_steps = max_steps

        self._max_history = max_history
        self._max_context_tokens = max_context_tokens
        self._max_response_tokens = max_response_tokens

        self.history: list[dict[str, str]] = []
        self._repo_owner = ""
        self._repo_name = ""

        self._files_content: BoundedLRUCache = BoundedLRUCache(max_size=max_file_cache)

        self._parse_repo_url()

    def _parse_repo_url(self) -> None:
        match = re.match(
            r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?$",
            self.task.repository_url,
        )
        if match:
            self._repo_owner = match.group(1)
            self._repo_name = match.group(2)
        else:
            raise ValueError(f"Invalid GitHub URL: {self.task.repository_url}")

    def _cache_file_content(self, path: str, content: str) -> None:
        if len(content) > MAX_FILE_CONTENT_SIZE:
            logger.debug(
                "file_too_large_to_cache",
                path=path,
                size=len(content),
                max_size=MAX_FILE_CONTENT_SIZE,
            )
            return
        self._files_content[path] = content

    def _add_history(self, role: str, content: str) -> None:
        """Append to history with per-message size control."""

        if len(content) > MAX_MESSAGE_CHARS:
            truncated = content[:MAX_MESSAGE_CHARS]
            content = (
                truncated
                + "\n\n[...truncated: message exceeded MAX_MESSAGE_CHARS="
                + str(MAX_MESSAGE_CHARS)
                + "]"
            )
        self.history.append({"role": role, "content": content})

    def _history_token_count(self, system_prompt: str) -> int:
        total = estimate_tokens(system_prompt)
        for m in self.history:
            total += estimate_tokens(m.get("content", ""))
        return total

    def _trim_history(self, system_prompt: str) -> None:
        """Trim history by entries and token budget."""

        # Entry-based trimming first
        if len(self.history) > self._max_history:
            keep_first = 2
            keep_recent = self._max_history - keep_first
            if keep_recent > 0:
                self.history = self.history[:keep_first] + self.history[-keep_recent:]
            else:
                self.history = self.history[-self._max_history :]
            logger.debug("history_trimmed", new_size=len(self.history), max_size=self._max_history)

        # Token-based trimming (hard budget)
        # Keep first 2 entries (task context + initial reads) if present.
        keep_first = 2
        while self.history and self._history_token_count(system_prompt) > self._max_context_tokens:
            if len(self.history) <= keep_first:
                # Can't trim further without losing essential context.
                break
            # Drop the oldest non-essential message.
            dropped = self.history.pop(keep_first)
            logger.debug(
                "history_token_trim_drop",
                dropped_role=dropped.get("role"),
                dropped_tokens=estimate_tokens(dropped.get("content", "")),
                new_tokens=self._history_token_count(system_prompt),
                max_tokens=self._max_context_tokens,
            )

    async def run(self) -> TaskResult:
        self.task.status = TaskStatus.RUNNING

        await self._load_initial_context()

        step_count = 0
        while step_count < self.max_steps:
            step_count += 1
            self.task.current_step = f"Step {step_count}/{self.max_steps}"

            response = await self._think()
            action = self._parse_action(response)

            if not action:
                if "DONE" in response:
                    return await self._finish("Task completed by agent.")
                continue

            result = await self._act(action)

            self._add_history(
                "user",
                f"Tool Output: {result.output}\nError: {result.error or 'None'}",
            )

            self._trim_history(self._system_prompt())

            if action["tool"] == "submit":
                return await self._finish(result.output)

        return TaskResult(
            task_id=self.task.id,
            success=False,
            summary="Max steps reached without completion.",
            warnings=["Agent timed out"],
        )

    async def _load_initial_context(self) -> None:
        context = (
            f"Task: {self.task.title}\n{self.task.description}\n\n"
            f"Target Files: {self.task.target_files}"
        )
        self._add_history("user", context)

        # Read target files (but keep both cache and history bounded)
        for file_path in self.task.target_files:
            try:
                content, _sha = await self.gh.get_file_content(
                    self._repo_owner, self._repo_name, file_path, self.task.base_branch
                )
                self._cache_file_content(file_path, content)

                # Don't spam history with huge files; _add_history truncates.
                self._add_history(
                    "user",
                    f"Read file {file_path}:\n```\n{content}\n```",
                )
                self._trim_history(self._system_prompt())
            except Exception as e:
                self._add_history(
                    "user",
                    f"Failed to read initial file {file_path}: {e}",
                )

    def _system_prompt(self) -> str:
        return """You are an autonomous developer agent.
You have access to a GitHub repository.
Your goal is to complete the assigned task.

Available Tools:
1. read_file(path) - Read a file from the repo.
2. write_file(path, content) - Write/Update a file (outputs full content).
3. list_files(path) - List files in a directory.
4. submit(summary) - Submit your changes and create a PR.

Format your response as:
THOUGHT: <your reasoning>
ACTION: <tool_name>
<tool_args (JSON or text)>
"""

    async def _think(self) -> str:
        system_prompt = self._system_prompt()

        # Enforce strict history budget *before* calling the model.
        self._trim_history(system_prompt)

        messages = [{"role": "system", "content": system_prompt}] + self.history

        response = await self.ai.messages.create(
            model=self.model,
            max_tokens=self._max_response_tokens,
            messages=messages,
        )
        text = response.content[0].text
        self._add_history("assistant", text)
        return text

    def _parse_action(self, response: str) -> dict | None:
        match = re.search(r"ACTION:\s*(\w+)\s*\n(.*)", response, re.DOTALL)
        if match:
            return {"tool": match.group(1).strip(), "args": match.group(2).strip()}
        return None

    async def _act(self, action: dict) -> ToolResult:
        tool = action["tool"]
        args = action["args"]

        try:
            if tool == "read_file":
                path = args.strip()
                content, _ = await self.gh.get_file_content(
                    self._repo_owner, self._repo_name, path, self.task.base_branch
                )
                self._cache_file_content(path, content)
                return ToolResult(output=content, success=True)

            if tool == "write_file":
                parts = args.split("\n", 1)
                if len(parts) < 2:
                    return ToolResult(output="", error="Invalid format for write_file", success=False)
                path = parts[0].strip()
                content = parts[1]

                self._cache_file_content(path, content)
                return ToolResult(output=f"File {path} updated in memory.", success=True)

            if tool == "submit":
                return await self._submit_pr(args)

            return ToolResult(output="", error=f"Unknown tool: {tool}", success=False)

        except Exception as e:
            return ToolResult(output="", error=str(e), success=False)

    async def _finish(self, summary: str) -> TaskResult:
        return TaskResult(
            task_id=self.task.id,
            success=True,
            summary=summary,
            files_modified=[{"path": k} for k in self._files_content.keys()],
            pr_created=True,
        )

    async def _submit_pr(self, summary: str) -> ToolResult:
        branch_name = f"agent/{self.task.ticket_id.lower()}-{uuid4().hex[:6]}"

        base = await self.gh.get_branch(self._repo_owner, self._repo_name, self.task.base_branch)
        await self.gh.create_branch(self._repo_owner, self._repo_name, branch_name, base.commit_sha)

        for path, content in self._files_content.items():
            await self.gh.create_or_update_file(
                self._repo_owner,
                self._repo_name,
                path,
                content,
                f"Update {path}",
                branch_name,
            )

        pr = await self.gh.create_pull_request(
            self._repo_owner,
            self._repo_name,
            f"[{self.task.ticket_id}] {self.task.title}",
            summary,
            branch_name,
            self.task.base_branch,
        )

        return ToolResult(output=f"PR Created: {pr.html_url}", success=True)
