"""Unit tests for DE-075 Grounded AI Incident Explainer & Databricks AI Gateway fallback."""

import unittest

from backend.ai.intelligence_service import IntelligenceService
from backend.config.settings import Settings
from backend.data_engineering.store import PlatformDataStore


class TestDE075AiIntelligence(unittest.TestCase):
    def test_deterministic_fallback_is_grounded_and_transparent(self) -> None:
        settings = Settings(
            databricks_token=None,
            openai_api_key=None,
            ai_provider="auto",
        )
        store = PlatformDataStore(settings=settings)
        service = IntelligenceService(settings=settings)

        mode, label = service.get_engine_info()
        self.assertEqual(mode, "rule_based_analytical_engine")
        self.assertIn("Rule-Based", label)

        brief = service.build_brief(store.get_snapshot())
        self.assertGreater(brief.ml_validation.f1_score, 0.7)
        self.assertEqual(len(brief.top_feature_attributions), 4)
        self.assertGreaterEqual(len(brief.root_cause_analysis.observed_facts), 4)
        self.assertGreaterEqual(len(brief.action_plan.recommendations), 3)

    def test_databricks_gateway_mode_selected_when_token_set(self) -> None:
        settings = Settings(
            databricks_token="test-token-not-real",
            databricks_ai_model="system.ai.claude-haiku-5-5",
            ai_provider="auto",
        )
        service = IntelligenceService(settings=settings)
        mode, label = service.get_engine_info()
        self.assertEqual(mode, "databricks_ai_gateway")
        self.assertIn("system.ai.claude-haiku-5-5", label)


if __name__ == "__main__":
    unittest.main()
