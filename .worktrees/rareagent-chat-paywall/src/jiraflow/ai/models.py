"""
Multi-model AI provider support.
Allows selection between GPT-4, Claude, Gemini, and local models.
"""


# FIX (Performance): Move import time/asyncio to module level
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, TypeVar

import httpx
import structlog
from pydantic import BaseModel, Field

from jiraflow.core.config import settings

logger = structlog.get_logger()

T = TypeVar("T")


class AIProvider(str, Enum):
    """Supported AI providers."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    LOCAL = "local"
    AZURE_OPENAI = "azure_openai"
    AWS_BEDROCK = "aws_bedrock"


class AIModel(str, Enum):
    """Supported AI models."""

    # OpenAI
    GPT4 = "gpt-4"
    GPT4_TURBO = "gpt-4-turbo"
    GPT4O = "gpt-4o"
    GPT4O_MINI = "gpt-4o-mini"

    # Anthropic
    CLAUDE_3_OPUS = "claude-3-opus"
    CLAUDE_3_SONNET = "claude-3-sonnet"
    CLAUDE_35_SONNET = "claude-3-5-sonnet"
    CLAUDE_3_HAIKU = "claude-3-haiku"

    # Google
    GEMINI_PRO = "gemini-pro"
    GEMINI_15_PRO = "gemini-1.5-pro"
    GEMINI_15_FLASH = "gemini-1.5-flash"

    # Local
    OLLAMA_LLAMA = "ollama/llama3"
    OLLAMA_CODELLAMA = "ollama/codellama"
    OLLAMA_MISTRAL = "ollama/mistral"


@dataclass
class ModelCapabilities:
    """Model capability metadata."""

    context_window: int
    max_output_tokens: int
    supports_vision: bool = False
    supports_function_calling: bool = True
    supports_json_mode: bool = True
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0


MODEL_CAPABILITIES: dict[AIModel, ModelCapabilities] = {
    # OpenAI
    AIModel.GPT4: ModelCapabilities(8192, 4096, cost_per_1k_input=0.03, cost_per_1k_output=0.06),
    AIModel.GPT4_TURBO: ModelCapabilities(
        128000, 4096, True, cost_per_1k_input=0.01, cost_per_1k_output=0.03
    ),
    AIModel.GPT4O: ModelCapabilities(
        128000, 16384, True, cost_per_1k_input=0.0025, cost_per_1k_output=0.01
    ),
    AIModel.GPT4O_MINI: ModelCapabilities(
        128000, 16384, True, cost_per_1k_input=0.00015, cost_per_1k_output=0.0006
    ),
    # Anthropic
    AIModel.CLAUDE_3_OPUS: ModelCapabilities(
        200000, 4096, True, cost_per_1k_input=0.015, cost_per_1k_output=0.075
    ),
    AIModel.CLAUDE_3_SONNET: ModelCapabilities(
        200000, 4096, True, cost_per_1k_input=0.003, cost_per_1k_output=0.015
    ),
    AIModel.CLAUDE_35_SONNET: ModelCapabilities(
        200000, 8192, True, cost_per_1k_input=0.003, cost_per_1k_output=0.015
    ),
    AIModel.CLAUDE_3_HAIKU: ModelCapabilities(
        200000, 4096, True, cost_per_1k_input=0.00025, cost_per_1k_output=0.00125
    ),
    # Google
    AIModel.GEMINI_PRO: ModelCapabilities(
        32000, 8192, cost_per_1k_input=0.00025, cost_per_1k_output=0.0005
    ),
    AIModel.GEMINI_15_PRO: ModelCapabilities(
        2000000, 8192, True, cost_per_1k_input=0.00125, cost_per_1k_output=0.005
    ),
    AIModel.GEMINI_15_FLASH: ModelCapabilities(
        1000000, 8192, True, cost_per_1k_input=0.000075, cost_per_1k_output=0.0003
    ),
    # Local (no cost)
    AIModel.OLLAMA_LLAMA: ModelCapabilities(8192, 4096),
    AIModel.OLLAMA_CODELLAMA: ModelCapabilities(16384, 4096),
    AIModel.OLLAMA_MISTRAL: ModelCapabilities(32000, 4096),
}


class Message(BaseModel):
    """Chat message."""

    role: str  # "system", "user", "assistant"
    content: str


class CompletionRequest(BaseModel):
    """Request for AI completion."""

    messages: list[Message]

    # Preferred logical model (used for routing + fallback).
    model: AIModel = AIModel.GPT4O

    # Optional raw provider model name override (e.g. "claude-sonnet-4-20250514").
    # When provided, clients should send this exact string to the provider.
    model_override: str | None = None

    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=4096, ge=1)
    json_mode: bool = False
    stop_sequences: list[str] = Field(default_factory=list)


class CompletionResponse(BaseModel):
    """Response from AI completion."""

    content: str
    model: str
    provider: AIProvider
    usage: dict[str, int] = Field(default_factory=dict)
    finish_reason: str = "stop"
    latency_ms: float = 0


class AIProviderClient(ABC):
    """Base class for AI provider clients."""

    provider: AIProvider

    @abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Generate a completion."""
        raise NotImplementedError

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is healthy."""
        raise NotImplementedError


class OpenAIClient(AIProviderClient):
    """OpenAI API client."""

    provider = AIProvider.OPENAI

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        # `settings` is the application Settings; AI keys live under `settings.ai`.
        self.api_key = api_key or (
            settings.ai.openai_api_key.get_secret_value()
            if settings.ai.openai_api_key is not None
            else None
        )
        self.base_url = base_url or "https://api.openai.com/v1"
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=120.0,
            )
        return self._client

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        start = time.time()

        # Map model to OpenAI model name
        model_map = {
            AIModel.GPT4: "gpt-4",
            AIModel.GPT4_TURBO: "gpt-4-turbo-preview",
            AIModel.GPT4O: "gpt-4o",
            AIModel.GPT4O_MINI: "gpt-4o-mini",
        }

        payload = {
            "model": request.model_override or model_map.get(request.model, "gpt-4o"),
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }

        if request.json_mode:
            payload["response_format"] = {"type": "json_object"}

        if request.stop_sequences:
            payload["stop"] = request.stop_sequences

        response = await self.client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()

        return CompletionResponse(
            content=data["choices"][0]["message"]["content"],
            model=data["model"],
            provider=self.provider,
            usage={
                "prompt_tokens": data["usage"]["prompt_tokens"],
                "completion_tokens": data["usage"]["completion_tokens"],
                "total_tokens": data["usage"]["total_tokens"],
            },
            finish_reason=data["choices"][0]["finish_reason"],
            latency_ms=(time.time() - start) * 1000,
        )

    async def health_check(self) -> bool:
        try:
            response = await self.client.get("/models")
            return response.status_code == 200
        except Exception:
            return False


class AnthropicClient(AIProviderClient):
    """Anthropic Claude API client."""

    provider = AIProvider.ANTHROPIC

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or (
            settings.ai.anthropic_api_key.get_secret_value()
            if settings.ai.anthropic_api_key is not None
            else None
        )
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url="https://api.anthropic.com/v1",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                timeout=120.0,
            )
        return self._client

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        start = time.time()

        model_map = {
            AIModel.CLAUDE_3_OPUS: "claude-3-opus-20240229",
            AIModel.CLAUDE_3_SONNET: "claude-3-sonnet-20240229",
            AIModel.CLAUDE_35_SONNET: "claude-3-5-sonnet-20241022",
            AIModel.CLAUDE_3_HAIKU: "claude-3-haiku-20240307",
        }

        # Extract system message
        system_msg = None
        messages = []
        for m in request.messages:
            if m.role == "system":
                system_msg = m.content
            else:
                messages.append({"role": m.role, "content": m.content})

        payload = {
            "model": request.model_override
            or model_map.get(request.model, "claude-3-5-sonnet-20241022"),
            "messages": messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }

        if system_msg:
            payload["system"] = system_msg

        response = await self.client.post("/messages", json=payload)
        response.raise_for_status()
        data = response.json()

        return CompletionResponse(
            content=data["content"][0]["text"],
            model=data["model"],
            provider=self.provider,
            usage={
                "input_tokens": data["usage"]["input_tokens"],
                "output_tokens": data["usage"]["output_tokens"],
            },
            finish_reason=data["stop_reason"],
            latency_ms=(time.time() - start) * 1000,
        )

    async def health_check(self) -> bool:
        try:
            # Simple health check via minimal completion
            response = await self.client.post(
                "/messages",
                json={
                    "model": "claude-3-haiku-20240307",
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "ping"}],
                },
            )
            return response.status_code == 200
        except Exception:
            return False


class GoogleClient(AIProviderClient):
    """Google Gemini API client."""

    provider = AIProvider.GOOGLE

    def __init__(self, api_key: str | None = None):
        # NOTE: We don't currently expose a first-class Google key in Settings;
        # keep this optional for future expansion.
        self.api_key = api_key or getattr(settings.ai, "google_api_key", None)
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url="https://generativelanguage.googleapis.com/v1beta",
                params={"key": self.api_key},
                timeout=120.0,
            )
        return self._client

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        start = time.time()

        model_map = {
            AIModel.GEMINI_PRO: "gemini-pro",
            AIModel.GEMINI_15_PRO: "gemini-1.5-pro-latest",
            AIModel.GEMINI_15_FLASH: "gemini-1.5-flash-latest",
        }

        model = request.model_override or model_map.get(request.model, "gemini-1.5-flash-latest")

        # Convert messages to Gemini format
        contents = []
        system_instruction = None

        for m in request.messages:
            if m.role == "system":
                system_instruction = m.content
            else:
                role = "user" if m.role == "user" else "model"
                contents.append({"role": role, "parts": [{"text": m.content}]})

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.max_tokens,
            },
        }

        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        response = await self.client.post(f"/models/{model}:generateContent", json=payload)
        response.raise_for_status()
        data = response.json()

        content = data["candidates"][0]["content"]["parts"][0]["text"]

        return CompletionResponse(
            content=content,
            model=model,
            provider=self.provider,
            usage=data.get("usageMetadata", {}),
            finish_reason=data["candidates"][0].get("finishReason", "STOP"),
            latency_ms=(time.time() - start) * 1000,
        )

    async def health_check(self) -> bool:
        try:
            response = await self.client.get("/models")
            return response.status_code == 200
        except Exception:
            return False


class OllamaClient(AIProviderClient):
    """Ollama local model client."""

    provider = AIProvider.LOCAL

    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=300.0,  # Longer timeout for local models
            )
        return self._client

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        start = time.time()

        model_map = {
            AIModel.OLLAMA_LLAMA: "llama3",
            AIModel.OLLAMA_CODELLAMA: "codellama",
            AIModel.OLLAMA_MISTRAL: "mistral",
        }

        model = request.model_override or model_map.get(request.model, "llama3")

        # Build prompt from messages
        prompt_parts = []
        for m in request.messages:
            if m.role == "system":
                prompt_parts.append(f"System: {m.content}\n")
            elif m.role == "user":
                prompt_parts.append(f"User: {m.content}\n")
            else:
                prompt_parts.append(f"Assistant: {m.content}\n")

        prompt_parts.append("Assistant:")
        prompt = "".join(prompt_parts)

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens,
            },
        }

        response = await self.client.post("/api/generate", json=payload)
        response.raise_for_status()
        data = response.json()

        return CompletionResponse(
            content=data["response"],
            model=model,
            provider=self.provider,
            usage={
                "prompt_tokens": data.get("prompt_eval_count", 0),
                "completion_tokens": data.get("eval_count", 0),
            },
            finish_reason="stop",
            latency_ms=(time.time() - start) * 1000,
        )

    async def health_check(self) -> bool:
        try:
            response = await self.client.get("/api/tags")
            return response.status_code == 200
        except Exception:
            return False


class AIModelManager:
    """
    Unified AI model manager with failover support.

    Usage:
        manager = AIModelManager()

        response = await manager.complete(
            messages=[Message(role="user", content="Hello")],
            model=AIModel.CLAUDE_35_SONNET,
        )
    """

    def __init__(self):
        self._clients: dict[AIProvider, AIProviderClient] = {}
        self._model_to_provider: dict[AIModel, AIProvider] = {
            AIModel.GPT4: AIProvider.OPENAI,
            AIModel.GPT4_TURBO: AIProvider.OPENAI,
            AIModel.GPT4O: AIProvider.OPENAI,
            AIModel.GPT4O_MINI: AIProvider.OPENAI,
            AIModel.CLAUDE_3_OPUS: AIProvider.ANTHROPIC,
            AIModel.CLAUDE_3_SONNET: AIProvider.ANTHROPIC,
            AIModel.CLAUDE_35_SONNET: AIProvider.ANTHROPIC,
            AIModel.CLAUDE_3_HAIKU: AIProvider.ANTHROPIC,
            AIModel.GEMINI_PRO: AIProvider.GOOGLE,
            AIModel.GEMINI_15_PRO: AIProvider.GOOGLE,
            AIModel.GEMINI_15_FLASH: AIProvider.GOOGLE,
            AIModel.OLLAMA_LLAMA: AIProvider.LOCAL,
            AIModel.OLLAMA_CODELLAMA: AIProvider.LOCAL,
            AIModel.OLLAMA_MISTRAL: AIProvider.LOCAL,
        }
        self._fallback_chain: list[AIModel] = [
            AIModel.CLAUDE_35_SONNET,
            AIModel.GPT4O,
            AIModel.GEMINI_15_FLASH,
        ]

    def register_client(self, provider: AIProvider, client: AIProviderClient) -> None:
        """Register a provider client."""
        self._clients[provider] = client
        logger.info("ai_client_registered", provider=provider.value)

    def get_client(self, provider: AIProvider) -> AIProviderClient | None:
        """Get client for a provider."""
        return self._clients.get(provider)

    def get_capabilities(self, model: AIModel) -> ModelCapabilities:
        """Get capabilities for a model."""
        return MODEL_CAPABILITIES.get(model, ModelCapabilities(8192, 4096))

    async def complete(
        self,
        messages: list[Message],
        model: AIModel = AIModel.CLAUDE_35_SONNET,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        json_mode: bool = False,
        with_fallback: bool = True,
        model_override: str | None = None,
    ) -> CompletionResponse:
        """
        Generate a completion with optional fallback.

        Args:
            messages: Chat messages
            model: Model to use
            temperature: Sampling temperature
            max_tokens: Maximum output tokens
            json_mode: Enable JSON output mode
            with_fallback: Try fallback models on failure

        Returns:
            Completion response
        """
        request = CompletionRequest(
            messages=messages,
            model=model,
            model_override=model_override,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode,
        )

        # Try primary model
        try:
            return await self._try_complete(request)
        except Exception as e:
            if not with_fallback:
                raise

            logger.warning("primary_model_failed", model=model.value, error=str(e))

            # Try fallback chain
            for fallback_model in self._fallback_chain:
                if fallback_model == model:
                    continue

                try:
                    request.model = fallback_model
                    logger.info("trying_fallback_model", model=fallback_model.value)
                    return await self._try_complete(request)
                except Exception as fallback_e:
                    logger.warning(
                        "fallback_model_failed",
                        model=fallback_model.value,
                        error=str(fallback_e),
                    )

            raise RuntimeError("All models failed") from e

    async def _try_complete(self, request: CompletionRequest) -> CompletionResponse:
        """Try to complete with a specific model."""
        provider = self._model_to_provider.get(request.model)
        if not provider:
            raise ValueError(f"Unknown model: {request.model}")

        client = self._clients.get(provider)
        if not client:
            raise RuntimeError(f"No client registered for provider: {provider}")

        return await client.complete(request)

    async def health_check(self) -> dict[str, bool]:
        """Check health of all registered providers."""
        results = {}
        for provider, client in self._clients.items():
            try:
                results[provider.value] = await client.health_check()
            except Exception:
                results[provider.value] = False
        return results

    def estimate_cost(
        self,
        model: AIModel,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Estimate cost for a completion."""
        caps = self.get_capabilities(model)
        input_cost = (input_tokens / 1000) * caps.cost_per_1k_input
        output_cost = (output_tokens / 1000) * caps.cost_per_1k_output
        return input_cost + output_cost


class AITaskProfile(str, Enum):
    """High-level task profiles for consistent model selection."""

    TRIAGE = "triage"
    CLASSIFY = "classify"
    SUMMARIZE = "summarize"
    CODEGEN = "codegen"


def _guess_ai_model(value: str | None, default: AIModel) -> AIModel:
    """Best-effort mapping from a provider model string to our logical AIModel enum."""

    if not value:
        return default

    v = value.lower()
    if "haiku" in v:
        return AIModel.CLAUDE_3_HAIKU
    if "sonnet" in v:
        return AIModel.CLAUDE_35_SONNET
    if "opus" in v:
        return AIModel.CLAUDE_3_OPUS
    if "gpt-4o-mini" in v:
        return AIModel.GPT4O_MINI
    if "gpt-4o" in v:
        return AIModel.GPT4O

    return default


def get_default_model_for_profile(profile: AITaskProfile) -> tuple[AIModel, str | None, float]:
    """Return (logical_model, raw_model_override, temperature)."""

    # We keep a *logical* model for routing/fallback and optionally pass the raw
    # provider model string from settings as an override.
    if profile == AITaskProfile.TRIAGE:
        return (
            _guess_ai_model(settings.ai.triage_model, AIModel.CLAUDE_3_HAIKU),
            settings.ai.triage_model,
            settings.ai.triage_temperature,
        )

    if profile in (AITaskProfile.CLASSIFY, AITaskProfile.SUMMARIZE):
        # Defaults optimized for cost/latency; callers can override.
        return (AIModel.GPT4O_MINI, None, 0.2)

    # CODEGEN (agent execution)
    return (
        _guess_ai_model(settings.ai.anthropic_model, AIModel.CLAUDE_35_SONNET),
        settings.ai.anthropic_model,
        0.7,
    )


# Global model manager instance
model_manager = AIModelManager()


async def ensure_default_ai_clients_registered() -> None:
    """Register provider clients from Settings on first use.

    This keeps call sites simple while ensuring we don't bypass the central router.
    """

    if AIProvider.ANTHROPIC not in model_manager._clients:
        model_manager.register_client(AIProvider.ANTHROPIC, AnthropicClient())

    # Optional fallback
    if AIProvider.OPENAI not in model_manager._clients and settings.ai.openai_api_key is not None:
        model_manager.register_client(AIProvider.OPENAI, OpenAIClient())


class _AnthropicCompatTextBlock(BaseModel):
    text: str


class _AnthropicCompatResponse(BaseModel):
    content: list[_AnthropicCompatTextBlock]


class AnthropicCompatClient:
    """A minimal Anthropic SDK compatibility wrapper.

    Existing agent code expects `client.messages.create(...)` returning an object
    with `content[0].text`.

    This wrapper routes the call through the central `model_manager`.
    """

    def __init__(
        self,
        profile: AITaskProfile = AITaskProfile.CODEGEN,
    ):
        self.profile = profile

        class _Messages:
            def __init__(self, outer: "AnthropicCompatClient"):
                self._outer = outer

            async def create(self, model: str, max_tokens: int, messages: list[dict[str, str]]):
                await ensure_default_ai_clients_registered()

                logical_model, model_override, temperature = get_default_model_for_profile(
                    self._outer.profile
                )

                # Allow explicit model passed by callers to override settings.
                override = model_override
                if model:
                    override = model

                resp = await model_manager.complete(
                    messages=[Message(**m) for m in messages],
                    model=logical_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    with_fallback=True,
                    json_mode=False,
                    # Send exact provider string when available.
                    model_override=override,
                )

                return _AnthropicCompatResponse(
                    content=[_AnthropicCompatTextBlock(text=resp.content)]
                )

        self.messages = _Messages(self)


async def init_ai_clients(config: dict[str, Any] | None = None) -> None:
    """
    Initialize AI clients from configuration.

    Config format:
        {
            "openai": {"api_key": "..."},
            "anthropic": {"api_key": "..."},
            "google": {"api_key": "..."},
            "ollama": {"base_url": "http://localhost:11434"},
        }
    """
    config = config or {}

    if openai_config := config.get("openai"):
        model_manager.register_client(
            AIProvider.OPENAI,
            OpenAIClient(api_key=openai_config.get("api_key")),
        )

    if anthropic_config := config.get("anthropic"):
        model_manager.register_client(
            AIProvider.ANTHROPIC,
            AnthropicClient(api_key=anthropic_config.get("api_key")),
        )

    if google_config := config.get("google"):
        model_manager.register_client(
            AIProvider.GOOGLE,
            GoogleClient(api_key=google_config.get("api_key")),
        )

    if ollama_config := config.get("ollama"):
        model_manager.register_client(
            AIProvider.LOCAL,
            OllamaClient(base_url=ollama_config.get("base_url", "http://localhost:11434")),
        )
