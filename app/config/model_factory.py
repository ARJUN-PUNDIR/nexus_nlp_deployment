"""
Centralized Model Factory for Nexus AI
Instantiates LLM models and Embedding models based on settings.py configuration.
"""

import contextvars
import json
import urllib.request
from typing import Any
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage
from app.config.settings import (
    LLM_PROVIDER,
    LLM_MODEL_NAME,
    TEMPERATURE,
    MAX_TOKENS,
    OLLAMA_BASE_URL,
    OPENAI_API_KEY,
    ANTHROPIC_API_KEY,
    NVIDIA_API_KEY,
    NVIDIA_BASE_URL,
    EMBEDDING_PROVIDER,
    EMBEDDING_MODEL_NAME,
)


_REQUEST_LLM: contextvars.ContextVar[Any] = contextvars.ContextVar("nexus_request_llm", default=None)

PROVIDER_DEFAULT_MODELS: dict[str, tuple[str, str | None]] = {
    "nvidia": ("nvidia/nemotron-3-ultra-550b-a55b", NVIDIA_BASE_URL),
    "google": ("gemini-2.5-flash", "https://generativelanguage.googleapis.com/v1beta/openai/"),
    "openai": ("gpt-4o-mini", None),
    "anthropic": ("claude-3-5-sonnet-latest", None),
    "groq": ("llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
    "openrouter": ("meta-llama/llama-3.3-70b-instruct", "https://openrouter.ai/api/v1"),
}

PROVIDER_DISPLAY_NAMES: dict[str, str] = {
    "nvidia": "NVIDIA",
    "google": "Google Gemini",
    "openai": "OpenAI",
    "anthropic": "Anthropic Claude",
    "groq": "Groq",
    "openrouter": "OpenRouter",
    "ollama": "Ollama (Local)",
}


def set_request_llm(llm_instance: Any) -> contextvars.Token:
    """Binds a per-request LLM instance inside the current execution context."""
    return _REQUEST_LLM.set(llm_instance)


def reset_request_llm(token: contextvars.Token) -> None:
    """Restores the previous request LLM context."""
    _REQUEST_LLM.reset(token)


def resolve_llm(default_llm: Any) -> Any:
    """Returns per-request LLM override if active, otherwise falls back to module-level LLM."""
    override = _REQUEST_LLM.get()
    return override if override is not None else default_llm


def validate_provider_request(provider: str | None, api_key: str | None = None) -> tuple[str, str | None]:
    """
    Validates UI/API provider selection:
    - 'nvidia' uses user key if supplied, else server's configured NVIDIA_API_KEY.
    - 'ollama' is unavailable in cloud deployments and returns an informative error.
    - Other cloud providers require a user-provided API key.
    """
    prov = (provider or LLM_PROVIDER or "nvidia").lower().strip()
    user_key = (api_key or "").strip()

    if prov == "ollama":
        raise ValueError(
            "Local LLM (Ollama) is right now unavailable in the cloud, "
            "but with some time it will be available."
        )

    if prov == "nvidia":
        effective_key = user_key or NVIDIA_API_KEY
        if not effective_key:
            raise ValueError("Please enter your NVIDIA API key to continue.")
        return prov, effective_key

    if prov not in PROVIDER_DEFAULT_MODELS:
        raise ValueError(f"Unsupported provider '{prov}'. Choose NVIDIA, Google, OpenAI, Anthropic, Groq, or OpenRouter.")

    if not user_key:
        label = PROVIDER_DISPLAY_NAMES.get(prov, prov.capitalize())
        raise ValueError(f"Please enter your {label} API key to use this model.")

    return prov, user_key


class _AnthropicHttpChat:
    """Minimal fallback client for Anthropic Messages API when langchain-anthropic is absent."""

    def __init__(self, model: str, api_key: str, temperature: float, max_tokens: int):
        self.model = model
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens

    def invoke(self, prompt_or_messages: Any) -> AIMessage:
        if isinstance(prompt_or_messages, str):
            system_text = ""
            messages = [{"role": "user", "content": prompt_or_messages}]
        else:
            system_parts = []
            messages = []
            for m in prompt_or_messages:
                mtype = getattr(m, "type", "human")
                text = str(getattr(m, "content", m))
                if mtype == "system":
                    system_parts.append(text)
                elif mtype in ("ai", "assistant"):
                    messages.append({"role": "assistant", "content": text})
                else:
                    messages.append({"role": "user", "content": text})
            system_text = "\n\n".join(system_parts)

        body: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "messages": messages or [{"role": "user", "content": "Hello"}],
        }
        if system_text:
            body["system"] = system_text

        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        parts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
        return AIMessage(content="".join(parts))


def get_llm(
    provider: str | None = None,
    model_name: str | None = None,
    api_key: str | None = None,
) -> Any:
    """
    Factory function returning the configured Chat LLM instance.
    Supports: NVIDIA NIM, Google Gemini, OpenAI, Anthropic Claude, Groq, OpenRouter, Ollama.
    """
    prov = (provider or LLM_PROVIDER).lower().strip()
    explicit_model = (model_name or "").strip()
    user_key = (api_key or "").strip()

    if prov == "nvidia":
        resolved_model = explicit_model or (
            LLM_MODEL_NAME
            if LLM_MODEL_NAME and ("/" in LLM_MODEL_NAME or "llama" in LLM_MODEL_NAME)
            else "nvidia/nemotron-3-ultra-550b-a55b"
        )
        key = user_key or NVIDIA_API_KEY
        try:
            # Prefer OpenAI-compatible NIM endpoint so configurable request timeouts (>60s)
            # and full MAX_TOKENS (e.g. 4096) apply cleanly for large 550B reasoning models.
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=resolved_model,
                api_key=key,
                base_url=NVIDIA_BASE_URL,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
                timeout=180,
                max_retries=2,
            )
        except Exception:
            try:
                from langchain_nvidia_ai_endpoints import ChatNVIDIA
                return ChatNVIDIA(
                    model=resolved_model,
                    api_key=key,
                    temperature=TEMPERATURE,
                    max_tokens=MAX_TOKENS,
                )
            except Exception as err:
                raise RuntimeError(f"Failed to initialize NVIDIA LLM: {err}")

    elif prov == "anthropic":
        resolved_model = explicit_model or (
            LLM_MODEL_NAME if "claude" in LLM_MODEL_NAME else "claude-3-5-sonnet-latest"
        )
        key = user_key or ANTHROPIC_API_KEY
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=resolved_model,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
                api_key=key,
            )
        except ImportError:
            return _AnthropicHttpChat(
                model=resolved_model,
                api_key=key,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
            )

    elif prov in ("google", "openai", "groq", "openrouter"):
        from langchain_openai import ChatOpenAI
        default_model, base_url = PROVIDER_DEFAULT_MODELS[prov]
        resolved_model = explicit_model or default_model
        key = user_key or (OPENAI_API_KEY if prov == "openai" else "")
        kwargs: dict[str, Any] = {
            "model": resolved_model,
            "api_key": key,
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
            "timeout": 180,
            "max_retries": 2,
        }
        if base_url:
            kwargs["base_url"] = base_url
        return ChatOpenAI(**kwargs)

    else:
        # Local Ollama
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=explicit_model or LLM_MODEL_NAME,
            base_url=OLLAMA_BASE_URL,
            temperature=TEMPERATURE,
        )


class _NvidiaNimEmbeddings(Embeddings):
    """Lightweight LangChain Embeddings wrapper for active NVIDIA NIM /v1/embeddings models."""

    def __init__(self, model: str, api_key: str, base_url: str = NVIDIA_BASE_URL):
        self.model = model
        self.api_key = api_key
        self.endpoint = base_url.rstrip("/") + "/embeddings"

    def _request_batch(self, texts: list[str], input_type: str) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        batch_size = 32
        for i in range(0, len(texts), batch_size):
            batch = [t[:8000] if t else " " for t in texts[i : i + batch_size]]
            payload = json.dumps({
                "model": self.model,
                "input": batch,
                "input_type": input_type,
                "encoding_format": "float",
            }).encode("utf-8")
            req = urllib.request.Request(
                self.endpoint,
                data=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            ordered = sorted(data.get("data", []), key=lambda item: item.get("index", 0))
            vectors.extend(item["embedding"] for item in ordered)
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._request_batch(texts, input_type="passage")

    def embed_query(self, text: str) -> list[float]:
        res = self._request_batch([text], input_type="query")
        return res[0] if res else []


def get_embedding_model() -> Any:
    """
    Factory function returning the configured Embedding model instance.
    Supports: NVIDIA NIM, HuggingFace (Local), Ollama, OpenAI.
    """
    provider = EMBEDDING_PROVIDER.lower().strip()

    if provider == "nvidia":
        embed_model = (
            EMBEDDING_MODEL_NAME
            if "embed" in EMBEDDING_MODEL_NAME and "/" in EMBEDDING_MODEL_NAME
            else "nvidia/nemotron-3.5-embed-1b"
        )
        return _NvidiaNimEmbeddings(
            model=embed_model,
            api_key=NVIDIA_API_KEY,
            base_url=NVIDIA_BASE_URL,
        )

    elif provider == "openai":
        try:
            from langchain_openai import OpenAIEmbeddings
            return OpenAIEmbeddings(
                model=EMBEDDING_MODEL_NAME if "text-embedding" in EMBEDDING_MODEL_NAME else "text-embedding-3-small",
                api_key=OPENAI_API_KEY,
            )
        except ImportError:
            raise ImportError("langchain-openai package required for OpenAI embeddings.")

    elif provider == "ollama":
        try:
            from langchain_ollama import OllamaEmbeddings
            return OllamaEmbeddings(
                model=EMBEDDING_MODEL_NAME if EMBEDDING_MODEL_NAME != "sentence-transformers/all-MiniLM-L6-v2" else "nomic-embed-text",
                base_url=OLLAMA_BASE_URL,
            )
        except ImportError:
            raise ImportError("langchain-ollama package required for Ollama embeddings.")

    else:
        # Default: Local HuggingFace, falling back to NVIDIA NIM if key present, else Ollama
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
            return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
        except ImportError:
            try:
                from langchain_community.embeddings import HuggingFaceEmbeddings
                return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
            except (ImportError, Exception):
                if NVIDIA_API_KEY:
                    return _NvidiaNimEmbeddings(
                        model="nvidia/nemotron-3.5-embed-1b",
                        api_key=NVIDIA_API_KEY,
                        base_url=NVIDIA_BASE_URL,
                    )
                from langchain_ollama import OllamaEmbeddings
                return OllamaEmbeddings(model="nomic-embed-text", base_url=OLLAMA_BASE_URL)
