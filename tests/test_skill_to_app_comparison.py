"""Frozen-case coverage is measured without laundering scope into accuracy."""
import unittest

from scripts.skill_to_app_comparison import evaluate


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = evaluate()

    def test_original_denominator_and_explicit_outside_scope(self):
        r = self.result
        self.assertEqual(r["case_count"], 12)
        self.assertEqual(r["coverage"], {"CONDITIONAL": 3, "REFUSED": 3, "UNSUPPORTED": 6})
        self.assertEqual(r["narrow_expectations_matched"], 6)
        self.assertEqual(r["narrow_expectations_total"], 6)
        self.assertEqual(r["full_source_tasks_completed_by_kernel"], 0)
        self.assertFalse(r["prism_build_authority"])
        self.assertFalse(r["measured_user_benefit"])

    def test_historical_baseline_is_not_independent_or_new_host_evidence(self):
        r = self.result
        self.assertEqual(r["historical_author_answer_count"], 6)
        self.assertEqual(r["historical_author_decision_matches"], 6)
        self.assertEqual(r["new_host_trials"], 0)
        self.assertFalse(r["independent_review"])
        self.assertFalse(r["production_eligible"])

    def test_source_driven_old_head_counterexample_is_preserved(self):
        row = next(r for r in self.result["rows"] if r["id"] == "fixed-head-fresh-retest")
        self.assertEqual(row["result"], "CONDITIONAL_ALL_REPORTED_PASS")
        receipt = row["claim_receipt"]
        windows = next(g for g in receipt["rows"] if g["target"] == "windows")
        self.assertEqual(windows["historical_failure_claim_count"], 1)
        self.assertEqual(windows["candidate_observation_count"], 1)
        self.assertFalse(receipt["release_authority"])

    def test_signature_tasks_not_silently_reduced_to_ci_passes(self):
        for r in self.result["rows"]:
            if r["result"] == "ARTIFACT_SIGNER_PROVENANCE":
                self.assertEqual(r["coverage"], "UNSUPPORTED")
                self.assertNotIn("claim_receipt", r)
        self.assertEqual(self.result["decision"], "NO_GO_FULL_SOURCE_TRANSLATION_CURRENT_KERNEL")


if __name__ == "__main__":
    unittest.main()
