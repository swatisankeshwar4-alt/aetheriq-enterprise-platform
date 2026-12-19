"""Modular AI provider resolution supporting Diggibyte Databricks AI Gateway + transparent fallback."""

from __future__ import annotations

import json
import logging
from typing import Any

from backend.ai.prompts import SYSTEM_PROMPT, build_user_prompt
from backend.config.settings import Settings

logger = logging.getLogger("contractpulse.ai.provider")


class AiProviderResolver:
    """Resolves active AI backend in priority order:
    1. Databricks AI Gateway (system.ai.claude-haiku-5-5, budget-safe max_tokens=900)
    2. OpenAI-compatible LLM (if OPENAI_API_KEY is set)
    3. Transparent Rule-Based Analytical Engine (deterministic fallback)
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def get_active_engine_info(self) -> tuple[str, str]:
        pref = (self.settings.ai_provider or "auto").lower()
        if pref in ("auto", "databricks") and self.settings.has_databricks_ai_gateway:
            return (
                "databricks_ai_gateway",
                f"Databricks AI Gateway ({self.settings.databricks_ai_model})",
            )
        if pref in ("auto", "openai") and self.settings.has_openai:
            return ("openai_llm", f"OpenAI LLM ({self.settings.openai_model})")
        return (
            "rule_based_analytical_engine",
            "Rule-Based Analytical Engine (Deterministic Fallback)",
        )

    def try_llm_analysis(
        self,
        question: str,
        analysis_type: str,
        context: dict[str, Any],
    ) -> dict[str, Any] | None:
        mode, _ = self.get_active_engine_info()
        if mode == "rule_based_analytical_engine":
            return None

        user_prompt = build_user_prompt(question=question, analysis_type=analysis_type, context=context)

        try:
            if mode == "databricks_ai_gateway":
                return self._call_openai_compatible(
                    api_key=self.settings.databricks_token or "",
                    base_url=self.settings.databricks_ai_gateway_url,
                    model=self.settings.databricks_ai_model,
                    user_prompt=user_prompt,
                    max_tokens=900,
                )
            if mode == "openai_llm":
                return self._call_openai_compatible(
                    api_key=self.settings.openai_api_key or "",
                    base_url=self.settings.openai_base_url,
                    model=self.settings.openai_model,
                    user_prompt=user_prompt,
                    max_tokens=900,
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("AI provider %s failed; falling back to deterministic engine: %s", mode, exc)
            return None
        return None

    def _call_openai_compatible(
        self,
        api_key: str,
        base_url: str | None,
        model: str,
        user_prompt: str,
        max_tokens: int = 900,
    ) -> dict[str, Any]:
        from openai import OpenAI

        kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        client = OpenAI(**kwargs)
        completion = client.chat.completions.create(
            model=model,
            temperature=0.1,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw_text = completion.choices[0].message.content or "{}"
        return _parse_json_payload(raw_text)


def _parse_json_payload(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)
