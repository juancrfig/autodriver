import unittest

from autodriver import budget, models


class BudgetTest(unittest.TestCase):
    def test_threshold_keeps_the_reserve(self):
        self.assertEqual(budget.clean_stop_threshold(200000, 0.85, 40000), 160000)

    def test_threshold_never_before_half(self):
        self.assertEqual(budget.clean_stop_threshold(100000, 0.85, 90000), 50000)

    def test_cache_reads_are_not_ingested(self):
        self.assertEqual(budget.ingested({"input": 10, "cacheWrite": 5, "cacheRead": 999, "output": 3}), (15, 3))

    def test_malformed_usage_is_none(self):
        self.assertIsNone(budget.ingested({"input": -1}))
        self.assertIsNone(budget.ingested({"input": True}))


class ModelsTest(unittest.TestCase):
    def test_capacity_errors_fall_back(self):
        for error in ("429 Too Many Requests", "overloaded_error", "You have exceeded your monthly quota"):
            self.assertIsNotNone(models.fallback_reason(error), error)

    def test_other_errors_do_not(self):
        self.assertIsNone(models.fallback_reason("SyntaxError in test file"))
        self.assertIsNone(models.fallback_reason(None))

    def test_cross_model_resume(self):
        self.assertTrue(models.rejected_cross_model_resume("Cannot continue history from a different model"))
