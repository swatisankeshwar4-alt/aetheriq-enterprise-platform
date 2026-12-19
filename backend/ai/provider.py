"""Modular LLM provider resolution with transparent deterministic fallback."""

from __future__ import annotations

import json
import logging
from typing import Any
import httpx

from backend.ai.prompts import SYSTEM_PROMPT, build_user_prompt
from backend.config.settings import Settings

logger = logging.getLogger("aetheriq.ai.provider")


class AiProviderResolver:
    """Resolves active AI backend in priority order:
    1. Databricks Model Serving endpoint (if configured)
    2. OpenAI-compatible LLM (if configured)
    3. Transparent Rule-Based Analytical Engine (always available)
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def get_active_engine_info(self) -> tuple[str, str]:
        pref = (self.settings.ai_provider or "auto").lower()
        if pref in ("auto", "databricks") and self.settings.has_databricks_serving:
            return (
                "databricks_model_serving",
                f"Databricks Model Serving ({self.settings.databricks_serving_endpoint})",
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
        """Attempt structured JSON generation via configured LLM; return None on unconfigured or failure."""
        mode, _ = self.get_active_engine_info()
        if mode == "rule_based_analytical_engine":
            return None

        user_prompt = build_user_prompt(question=question, analysis_type=analysis_type, context=context)

        try:
            if mode == "databricks_model_serving":
                return self._call_databricks_serving(user_prompt)
            if mode == "openai_llm":
                return self._call_openai(user_prompt)
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM provider %s failed; falling back to deterministic engine: %s", mode, exc)
            return None
        return None

    def _call_databricks_serving(self, user_prompt: str) -> dict[str, Any]:
        host = self.settings.databricks_host.rstrip("/")
        url = f"{host}/serving-endpoints/{self.settings.databricks_serving_endpoint}/invocations"
        headers = {
            "Authorization": f"Bearer {self.settings.databricks_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 1200,
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        raw_text = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        return _parse_json_payload(raw_text)

    def _call_openai(self, user_prompt: str) -> dict[str, Any]:
        from openai import OpenAI

        client_kwargs: dict[str, Any] = {"api_key": self.settings.openai_api_key}
        if self.settings.openai_base_url:
            client_kwargs["base_url"] = self.settings.openai_base_url
        client = OpenAI(**client_kwargs)
        completion = client.chat.completions.create(
            model=self.settings.openai_model,
            temperature=0.1,
            response_format={"type": "json_object"},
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
