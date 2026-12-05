import json
import re
from typing import Any, Callable, TypeVar
import httpx
from pydantic import BaseModel, ValidationError
from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)


class AIOrchestrator:
    """Provider-agnostic LLM orchestration layer with JSON schema validation,
    retry handling, and honest fallback labeling.
    """

    def __init__(self):
        self.settings = get_settings()

    @property
    def active_provider(self) -> str:
        provider = (self.settings.LLM_PROVIDER or "heuristic").lower()
        if provider == "gemini" and self.settings.GEMINI_API_KEY:
            return "gemini"
        if provider == "openai" and self.settings.OPENAI_API_KEY:
            return "openai"
        return "heuristic_structured_synthesis"

    def _extract_json(self, raw_text: str) -> Any:
        cleaned = raw_text.strip()
        fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if fenced:
            cleaned = fenced.group(1).strip()
        return json.loads(cleaned)

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=self.settings.LLM_MODEL or "gemini-2.5-flash",
            contents=f"{system_prompt}\n\n{user_prompt}",
            config=types.GenerateContentConfig(
                temperature=0.35,
                response_mime_type="application/json",
            ),
        )
        return response.text or "{}"

    def _call_openai(self, system_prompt: str, user_prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.settings.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.LLM_MODEL or "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.35,
            "response_format": {"type": "json_object"},
        }
        with httpx.Client(timeout=25.0) as client:
            resp = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def generate_structured(
        self,
        schema: type[T],
        system_prompt: str,
        user_prompt: str,
        fallback_fn: Callable[[], dict[str, Any]],
        max_retries: int = 2,
    ) -> tuple[T, str, str | None]:
        """Returns (validated_model, generation_mode, provider_error_note).
        Never mislabels heuristic fallback output as LLM-generated.
        """
        provider = self.active_provider
        if provider == "heuristic_structured_synthesis":
            fallback_data = fallback_fn()
            return schema.model_validate(fallback_data), "heuristic_structured_synthesis", None

        last_error: str | None = None
        for _ in range(max_retries):
            try:
                raw = (
                    self._call_gemini(system_prompt, user_prompt)
                    if provider == "gemini"
                    else self._call_openai(system_prompt, user_prompt)
                )
                parsed = self._extract_json(raw)
                validated = schema.model_validate(parsed)
                return validated, f"llm:{provider}:{self.settings.LLM_MODEL}", None
            except (json.JSONDecodeError, ValidationError, httpx.HTTPError, Exception) as exc:
                last_error = str(exc)

        fallback_data = fallback_fn()
        return (
            schema.model_validate(fallback_data),
            "heuristic_fallback_after_provider_error",
            f"External LLM unavailable or invalid JSON ({last_error}); produced structured heuristic output.",
        )

    def generate_text_response(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_fn: Callable[[], str],
    ) -> tuple[str, str]:
        provider = self.active_provider
        if provider == "heuristic_structured_synthesis":
            return fallback_fn(), "heuristic_structured_synthesis"

        try:
            if provider == "gemini":
                from google import genai
                client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
                response = client.models.generate_content(
                    model=self.settings.LLM_MODEL or "gemini-2.5-flash",
                    contents=f"{system_prompt}\n\n{user_prompt}",
                )
                if response.text:
                    return response.text, f"llm:{provider}:{self.settings.LLM_MODEL}"
            elif provider == "openai":
                headers = {
                    "Authorization": f"Bearer {self.settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": self.settings.LLM_MODEL or "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.35,
                }
                with httpx.Client(timeout=25.0) as client:
                    resp = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
                    resp.raise_for_status()
                    text = resp.json()["choices"][0]["message"]["content"]
                    return text, f"llm:{provider}:{self.settings.LLM_MODEL}"
        except Exception:
            pass

        return fallback_fn(), "heuristic_fallback_after_provider_error"


ai_orchestrator = AIOrchestrator()
