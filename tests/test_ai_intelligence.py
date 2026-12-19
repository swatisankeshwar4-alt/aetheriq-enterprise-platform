"""Unit tests for Grounded AI Context Builder, Intelligence Service, and transparent fallback."""

import unittest

from backend.ai.intelligence_service import IntelligenceService
from backend.config.settings import Settings
from backend.data_engineering.store import PlatformDataStore


class TestAiIntelligence(unittest.TestCase):
    def test_deterministic_fallback_is_transparently_labeled_and_grounded(self) -> None:
        settings = Settings(
            databricks_host=None,
            databricks_token=None,
            databricks_serving_endpoint=None,
            openai_api_key=None,
            ai_provider="auto",
        )
        store = PlatformDataStore(settings=settings)
        service = IntelligenceService(settings=settings)

        mode, label = service.get_engine_info()
        self.assertEqual(mode, "rule_based_analytical_engine")
        self.assertNotIn("LLM", label)
        self.assertIn("Rule-Based", label)

        result = service.analyze(
            snapshot=store.get_snapshot(),
            question="Why did SLA compliance degrade in recent runs?",
            analysis_type="copilot_qa",
        )
        self.assertEqual(result.engine_mode, "rule_based_analytical_engine")
        self.assertTrue(result.is_synthetic_data)
        self.assertGreaterEqual(len(result.observed_facts), 4)
        self.assertGreaterEqual(len(result.interpretations), 1)
        self.assertGreaterEqual(len(result.recommendations), 3)
        self.assertGreaterEqual(len(result.assumptions), 1)
        self.assertIn("estimated_recoverable_cost_usd", result.business_impact)


if __name__ == "__main__":
    unittest.main()
