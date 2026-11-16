"""Gemini provider using the GenerateContent REST API."""

import asyncio
import json
import logging
from typing import Dict, List, Optional

import httpx
import google.auth
from google.auth.transport.requests import Request
from google.oauth2 import service_account

from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter

logger = logging.getLogger("uvicorn.error")
_VERTEX_SCOPES = ["https://www.googleapis.com/auth/cloud-platform"]


class GeminiProvider(ILLMProvider):
    def __init__(
        self,
        api_key: str,
        default_model: Optional[str] = None,
        rate_limiter: Optional[ProviderRateLimiter] = None,
    ):
        super().__init__(rate_limiter=rate_limiter)
        self.api_key = api_key
        self.default_model = default_model or settings.GEMINI_MODEL
        self.project = settings.GOOGLE_CLOUD_PROJECT.strip()
        self.location = settings.GOOGLE_CLOUD_LOCATION.strip() or "global"
        self.service_account_json = settings.GOOGLE_SERVICE_ACCOUNT_JSON.strip()
        self._credentials = None
        self._auth_lock = asyncio.Lock()

    def _vertex_headers(self, url: str) -> Dict[str, str]:
        if self._credentials is None:
            if self.service_account_json:
                try:
                    info = json.loads(self.service_account_json)
                except json.JSONDecodeError as exc:
                    raise ValueError("Invalid GOOGLE_SERVICE_ACCOUNT_JSON payload.") from exc
                self._credentials = service_account.Credentials.from_service_account_info(
                    info,
                    scopes=_VERTEX_SCOPES,
                )
            else:
                self._credentials, _ = google.auth.default(scopes=_VERTEX_SCOPES)
        headers = {}
        self._credentials.before_request(Request(), "POST", url, headers)
        return headers

    @property
    def _endpoint(self) -> str:
        host = "aiplatform.googleapis.com" if self.location == "global" else f"{self.location}-aiplatform.googleapis.com"
        return f"https://{host}/v1/projects/{self.project}/locations/{self.location}/publishers/google/models"

    @property
    def provider_name(self) -> str:
        return "GEMINI"

    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        if not self.project and (not self.api_key or "dummy" in self.api_key.lower()):
            raise ValueError("Gemini API key is not configured or dummy.")

        model_name = (model or self.default_model).removeprefix("models/")
        # Leave output length to Gemini's model default, including when callers
        # supply max_tokens through the shared provider interface.
        config = {"temperature": temperature}
        thinking_level = settings.GEMINI_THINKING_LEVEL
        if thinking_level and model_name.startswith("gemini-3"):
            config["thinkingConfig"] = {"thinkingLevel": thinking_level}
            logger.info("Gemini GenerateContent model=%s thinking_level=%s", model_name, thinking_level)

        payload = {
            "contents": [{
                "role": "user",
                "parts": [{"text": "\n\n".join(message.get("content", "") for message in messages)}],
            }],
            "generationConfig": config,
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        if self.project:
            url = f"{self._endpoint}/{model_name}:generateContent"
            async with self._auth_lock:
                headers = await asyncio.to_thread(self._vertex_headers, url)
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            headers = {"x-goog-api-key": self.api_key}

        client = self._get_http_client()
        response = await client.post(
            url,
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        candidates = response.json().get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        result = "".join(part.get("text", "") for part in parts if not part.get("thought"))
        if not result.strip():
            raise RuntimeError("Gemini returned no text.")
        return result

    @classmethod
    def _get_http_client(cls) -> httpx.AsyncClient:
        """Return a per-event-loop keep-alive HTTP client for Gemini requests."""
        clients = cls.__dict__.get("_shared_http_clients")
        if clients is None:
            clients = {}
            cls._shared_http_clients = clients
        loop = asyncio.get_running_loop()
        for key in [k for k, (saved_loop, _) in clients.items() if saved_loop.is_closed()]:
            clients.pop(key, None)
        entry = clients.get(id(loop))
        if (
            entry is None
            or entry[0] is not loop
            or entry[1].is_closed
            or type(entry[1]) is not httpx.AsyncClient
        ):
            async_client = httpx.AsyncClient(timeout=120)
            clients[id(loop)] = (loop, async_client)
            return async_client
        return entry[1]
