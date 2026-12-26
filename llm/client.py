"""Client Ollama local, sans outils ni accès aux fichiers du poste."""
import os
import time
from dataclasses import dataclass
from typing import Any, Self
from urllib.parse import urlparse

from dotenv import load_dotenv


@dataclass
class LLMConfig:
    base_url: str = "http://localhost:11434/v1"
    api_key: str = "ollama"
    model: str = "qwen2.5:3b"
    temperature: float = 0
    max_tokens: int = 512
    timeout: float = 120

    @property
    def local(self) -> bool:
        return urlparse(self.base_url).hostname in {"localhost", "127.0.0.1", "::1"}

    @classmethod
    def from_env(cls) -> Self:
        load_dotenv()
        cfg = cls(os.getenv("LLM_BASE_URL", cls.base_url), os.getenv("LLM_API_KEY", "ollama"),
                  os.getenv("LLM_MODEL", cls.model), float(os.getenv("LLM_TEMPERATURE", "0")),
                  int(os.getenv("LLM_MAX_TOKENS", "512")), float(os.getenv("LLM_TIMEOUT", "120")))
        if not cfg.local or urlparse(cfg.base_url).path.rstrip("/") != "/v1":
            raise ValueError("TP7 exige un serveur local avec le suffixe /v1")
        return cfg

class LLMClient:
    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig.from_env()
        if not self.config.local:
            raise ValueError("Serveur distant interdit dans ce TP local")

    def chat(self, messages: list[dict[str, str]], json_mode: bool = False) -> dict[str, Any]:
        import httpx
        from openai import OpenAI
        start = time.perf_counter()
        with httpx.Client(trust_env=False, timeout=self.config.timeout) as transport:
            with OpenAI(base_url=self.config.base_url, api_key=self.config.api_key,
                        http_client=transport, max_retries=0) as client:
                response = client.chat.completions.create(
                    model=self.config.model, messages=messages, temperature=self.config.temperature,
                    max_tokens=self.config.max_tokens,
                    **({"response_format": {"type": "json_object"}} if json_mode else {}))
        return {"text": response.choices[0].message.content or "", "latence": time.perf_counter()-start,
                "tokens": response.usage.model_dump() if response.usage else {}}
