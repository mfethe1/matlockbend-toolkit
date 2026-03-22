"""
Git sparse checkout for efficient repository cloning.

Enables cloning only the files needed for a task, saving:
- Disk space (up to 99% reduction for monorepos)
- Network bandwidth
- Clone time

Uses git sparse-checkout with cone mode for performance.
"""

import asyncio
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import structlog

logger = structlog.get_logger()


@dataclass
class SparseCheckoutConfig:
    """Configuration for sparse checkout."""

    # Clone settings
    depth: int = 1  # Shallow clone depth
    single_branch: bool = True
    branch: str = "main"

    # Sparse checkout settings
    cone_mode: bool = True  # Faster pattern matching
    sparse_index: bool = True  # Faster index operations

    # Cache settings
    use_shared_objects: bool = True  # Share git objects between clones
    object_cache_dir: str | None = None

    # Cleanup
    auto_cleanup: bool = True
    max_workspace_age_hours: int = 24


@dataclass
class WorkspaceInfo:
    """Information about a prepared workspace."""

    path: Path
    repo_url: str
    branch: str
    commit_sha: str
    files_checked_out: list[str]
    created_at: datetime = field(default_factory=datetime.utcnow)
    size_bytes: int = 0

    def cleanup(self) -> None:
        """Remove the workspace."""
        if self.path.exists():
            shutil.rmtree(self.path)


class GitSparseManager:
    """
    Manage sparse checkouts for efficient repository access.

    Features:
    - Sparse checkout with cone mode
    - Shallow cloning
    - Shared object cache
    - Automatic cleanup

    Usage:
        manager = GitSparseManager()

        workspace = await manager.prepare_workspace(
            repo_url="https://github.com/org/repo.git",
            target_paths=["src/module/", "tests/module/"],
        )

        # Work with files in workspace.path
        # ...

        workspace.cleanup()
    """

    def __init__(self, config: SparseCheckoutConfig | None = None):
        self.config = config or SparseCheckoutConfig()
        self._workspaces: dict[str, WorkspaceInfo] = {}

        # Set up object cache
        if self.config.use_shared_objects:
            self._object_cache = Path(
                self.config.object_cache_dir or os.path.expanduser("~/.jiraflow/git-cache")
            )
            self._object_cache.mkdir(parents=True, exist_ok=True)
        else:
            self._object_cache = None

    async def prepare_workspace(
        self,
        repo_url: str,
        target_paths: list[str],
        workspace_dir: str | None = None,
        branch: str | None = None,
        commit: str | None = None,
    ) -> WorkspaceInfo:
        """
        Prepare a sparse checkout workspace.

        Args:
            repo_url: Git repository URL
            target_paths: Paths to check out (directories or files)
            workspace_dir: Where to create workspace (temp if None)
            branch: Branch to checkout (default from config)
            commit: Specific commit to checkout (overrides branch)

        Returns:
            WorkspaceInfo with path and metadata
        """
        branch = branch or self.config.branch

        # Create workspace directory
        if workspace_dir:
            workspace_path = Path(workspace_dir)
            workspace_path.mkdir(parents=True, exist_ok=True)
        else:
            workspace_path = Path(tempfile.mkdtemp(prefix="jiraflow-workspace-"))

        try:
            # Initialize repository
            await self._init_sparse_repo(workspace_path, repo_url, branch)

            # Configure sparse checkout patterns
            await self._configure_sparse_patterns(workspace_path, target_paths)

            # Checkout files
            await self._checkout(workspace_path, commit)

            # Get commit SHA
            commit_sha = await self._get_commit_sha(workspace_path)

            # Calculate size
            size_bytes = self._calculate_dir_size(workspace_path)

            info = WorkspaceInfo(
                path=workspace_path,
                repo_url=repo_url,
                branch=branch,
                commit_sha=commit_sha,
                files_checked_out=target_paths,
                size_bytes=size_bytes,
            )

            self._workspaces[str(workspace_path)] = info

            logger.info(
                "sparse_workspace_created",
                path=str(workspace_path),
                files=len(target_paths),
                size_mb=round(size_bytes / 1_000_000, 2),
            )

            return info

        except Exception as e:
            # Cleanup on failure
            if workspace_path.exists():
                shutil.rmtree(workspace_path)
            logger.error("sparse_workspace_failed", error=str(e))
            raise

    async def _init_sparse_repo(
        self,
        workspace_path: Path,
        repo_url: str,
        branch: str,
    ) -> None:
        """Initialize a sparse repository."""
        # Clone with sparse checkout enabled
        clone_args = [
            "git",
            "clone",
            "--filter=blob:none",  # Don't download blobs
            "--sparse",  # Enable sparse checkout
        ]

        if self.config.depth > 0:
            clone_args.extend(["--depth", str(self.config.depth)])

        if self.config.single_branch:
            clone_args.extend(["--single-branch", "--branch", branch])

        # Use shared object cache if available
        if self._object_cache:
            clone_args.extend(
                [
                    "--reference-if-able",
                    str(self._object_cache),
                ]
            )

        clone_args.extend([repo_url, str(workspace_path)])

        process = await asyncio.create_subprocess_exec(
            *clone_args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(f"Git clone failed: {stderr.decode()}")

        # Enable sparse index for performance
        if self.config.sparse_index:
            await self._run_git(workspace_path, ["config", "index.sparse", "true"])

        # Enable cone mode for faster pattern matching
        if self.config.cone_mode:
            await self._run_git(
                workspace_path,
                ["sparse-checkout", "init", "--cone"],
            )

    async def _configure_sparse_patterns(
        self,
        workspace_path: Path,
        target_paths: list[str],
    ) -> None:
        """Configure sparse checkout patterns."""
        # Normalize paths (remove leading slashes, ensure proper format)
        normalized_paths = []
        for path in target_paths:
            path = path.strip("/")
            if path:
                normalized_paths.append(path)

        if not normalized_paths:
            raise ValueError("No valid paths provided for sparse checkout")

        # Set sparse checkout patterns
        await self._run_git(
            workspace_path,
            ["sparse-checkout", "set", *normalized_paths],
        )

    async def _checkout(
        self,
        workspace_path: Path,
        commit: str | None = None,
    ) -> None:
        """Checkout files."""
        if commit:
            await self._run_git(workspace_path, ["checkout", commit])
        else:
            # Just ensure we have the files (already checked out by clone)
            await self._run_git(workspace_path, ["checkout"])

    async def _get_commit_sha(self, workspace_path: Path) -> str:
        """Get current commit SHA."""
        result = await self._run_git(
            workspace_path,
            ["rev-parse", "HEAD"],
            capture_output=True,
        )
        return result.strip()

    async def _run_git(
        self,
        workspace_path: Path,
        args: list[str],
        capture_output: bool = False,
    ) -> str:
        """Run a git command in workspace."""
        process = await asyncio.create_subprocess_exec(
            "git",
            *args,
            cwd=str(workspace_path),
            stdout=asyncio.subprocess.PIPE if capture_output else asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(f"Git command failed: {stderr.decode()}")

        return stdout.decode() if capture_output else ""

    def _calculate_dir_size(self, path: Path) -> int:
        """Calculate total size of directory."""
        total = 0
        for entry in path.rglob("*"):
            if entry.is_file():
                total += entry.stat().st_size
        return total

    async def add_paths(
        self,
        workspace_path: Path,
        additional_paths: list[str],
    ) -> None:
        """
        Add more paths to an existing sparse checkout.

        Useful when you discover you need additional files.
        """
        info = self._workspaces.get(str(workspace_path))
        if not info:
            raise ValueError(f"Unknown workspace: {workspace_path}")

        # Add to sparse checkout
        await self._run_git(
            workspace_path,
            ["sparse-checkout", "add", *additional_paths],
        )

        info.files_checked_out.extend(additional_paths)
        info.size_bytes = self._calculate_dir_size(workspace_path)

        logger.info(
            "sparse_paths_added",
            path=str(workspace_path),
            added_paths=len(additional_paths),
        )

    async def sync(self, workspace_path: Path) -> None:
        """
        Sync workspace with remote.

        Pulls latest changes for checked out files.
        """
        await self._run_git(workspace_path, ["pull", "--rebase"])

        info = self._workspaces.get(str(workspace_path))
        if info:
            info.commit_sha = await self._get_commit_sha(workspace_path)

    def cleanup_workspace(self, workspace_path: Path) -> None:
        """Remove a workspace."""
        info = self._workspaces.pop(str(workspace_path), None)
        if info:
            info.cleanup()
            logger.info("sparse_workspace_cleaned", path=str(workspace_path))

    async def cleanup_old_workspaces(self) -> int:
        """
        Cleanup workspaces older than max_workspace_age_hours.

        Returns number of workspaces cleaned.
        """
        if not self.config.auto_cleanup:
            return 0

        cutoff = datetime.now(UTC)
        from datetime import timedelta

        max_age = timedelta(hours=self.config.max_workspace_age_hours)

        cleaned = 0
        for path, info in list(self._workspaces.items()):
            if cutoff - info.created_at > max_age:
                info.cleanup()
                del self._workspaces[path]
                cleaned += 1

        if cleaned:
            logger.info("sparse_workspaces_cleaned", count=cleaned)

        return cleaned

    async def update_object_cache(self, repo_url: str) -> None:
        """
        Update the shared object cache for a repository.

        Call periodically to keep cache fresh and speed up clones.
        """
        if not self._object_cache:
            return

        # Create or update bare clone in cache
        cache_name = repo_url.replace("/", "_").replace(":", "_").replace(".", "_")
        cache_path = self._object_cache / cache_name

        if cache_path.exists():
            # Fetch updates
            await self._run_git(cache_path, ["fetch", "--all"])
        else:
            # Create bare clone
            process = await asyncio.create_subprocess_exec(
                "git",
                "clone",
                "--bare",
                "--mirror",
                repo_url,
                str(cache_path),
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()
            if process.returncode != 0:
                logger.warning("object_cache_update_failed", error=stderr.decode())

        logger.info("object_cache_updated", repo=repo_url)


async def create_sparse_workspace(
    repo_url: str,
    paths: list[str],
    branch: str = "main",
) -> WorkspaceInfo:
    """
    Convenience function to create a sparse checkout.

    Args:
        repo_url: Git repository URL
        paths: Paths to check out
        branch: Branch name

    Returns:
        WorkspaceInfo with workspace path
    """
    manager = GitSparseManager()
    return await manager.prepare_workspace(
        repo_url=repo_url,
        target_paths=paths,
        branch=branch,
    )
