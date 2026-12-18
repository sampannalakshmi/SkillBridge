import json
import re
from typing import Any, Dict, List, Optional, Tuple, Type, TypeVar

import httpx
from pydantic import BaseModel

from app.config import settings

T = TypeVar("T", bound=BaseModel)


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return cleaned


class AIService:
    """Wrapper for OpenAI-compatible LLM chat & structured JSON outputs with safe Demo Mode fallback."""

    @property
    def is_live(self) -> bool:
        return settings.is_ai_configured

    @property
    def mode_label(self) -> str:
        return "live" if self.is_live else "demo"

    def chat_json(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        schema_cls: Type[T],
        temperature: float = 0.4,
    ) -> Tuple[Optional[T], str]:
        """Calls configured LLM and validates JSON response against a Pydantic model.
        Returns (validated_model, 'live') on success, or (None, 'demo') if unconfigured/unavailable.
        """
        if not self.is_live:
            return None, "demo"

        base_url = settings.AI_BASE_URL.rstrip("/")
        payload: Dict[str, Any] = {
            "model": settings.AI_MODEL,
            "temperature": temperature,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {settings.AI_API_KEY}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                body = resp.json()
            content = body["choices"][0]["message"]["content"]
            parsed = json.loads(_strip_json_fences(content))
            validated = schema_cls.model_validate(parsed)
            return validated, "live"
        except Exception:
            return None, "demo"


ai_service = AIService()
