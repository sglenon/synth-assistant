from __future__ import annotations

import json
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GoogleGeminiProvider:
    """Google Gemini provider using JSON mode plus local Pydantic validation."""

    def __init__(self, api_key: str, default_model: str, *, base_url: str | None = None):
        self.api_key = api_key
        self.default_model = default_model
        self.base_url = (base_url or _GEMINI_API_BASE).rstrip("/")

    async def extract(
        self,
        *,
        schema: type[SchemaT],
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> tuple[SchemaT, str]:
        model_name = self._normalize_model(model or self.default_model)
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        prompt = (
            f"{system_prompt}\n\n"
            "Return only valid JSON matching this JSON Schema:\n"
            f"{schema_json}\n\n"
            f"{user_prompt}"
        )
        url = f"{self.base_url}/models/{model_name}:generateContent"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
            },
        }
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                url,
                headers={"x-goog-api-key": self.api_key},
                json=payload,
            )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Gemini request failed with {response.status_code}: {response.text}"
            ) from exc

        data = response.json()
        raw_content = self._extract_text(data)
        try:
            return schema.model_validate_json(raw_content), raw_content
        except ValidationError as exc:
            raise ValueError(f"Structured-output parsing failed: {exc}") from exc

    @staticmethod
    def _normalize_model(model: str) -> str:
        if model.startswith("google/"):
            return model.removeprefix("google/")
        if model.startswith("models/"):
            return model.removeprefix("models/")
        return model

    @staticmethod
    def _extract_text(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            raise ValueError(f"Gemini returned no candidates: {data}")
        parts = candidates[0].get("content", {}).get("parts") or []
        text_parts = [part.get("text", "") for part in parts if part.get("text")]
        raw_content = "".join(text_parts).strip()
        if not raw_content:
            raise ValueError(f"Gemini returned no text content: {data}")
        return raw_content
