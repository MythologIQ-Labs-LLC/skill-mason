"""Adversarial and metamorphic contract tests for the bounded claim reducer."""
import copy
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.skill_to_app_intake import IntakeRefusal
from scripts.skill_to_app_release_gate import reduce_claims, SCHEMA

ROOT = Path(__file__).resolve().parents[1]
HEAD = "a" * 40
OLD_HEAD = "b" * 40
POLICY = "c" * 40


def fixture():
    return {"schema": SCHEMA, "candidate_revision": HEAD,
            "policy_revision": POLICY,
            "targets": ["linux", "windows"],
            "requirements": [
                {"target": "linux", "gate": "test"},
                {"target": "linux", "gate": "security"},
                {"target": "windows", "gate": "test"}],
            "observations": [
                {"target": "linux", "gate": "test", "revision": HEAD,
                 "attempt_id": "run-1", "outcome": "passed"},
                {"target": "linux", "gate": "security", "revision": HEAD,
                 "attempt_id": "run-2", "outcome": "passed"},
                {"target": "windows", "gate": "test", "revision": HEAD,
                 "attempt_id": "run-3", "outcome": "passed"}]}


class GateClaimsTests(unittest.TestCase):
    def refuse(self, value, code):
        with self.assertRaises(IntakeRefusal) as ex:
            reduce_claims(value)
        self.assertEqual(ex.exception.code, code)

    def test_full_green_claims_remain_conditional_and_without_authority(self):
        r = reduce_claims(fixture())
        self.assertEqual(r["state"], "CONDITIONAL_ALL_REPORTED_PASS")
        self.assertEqual(r["counts"]["PASS_CLAIM"], 3)
        self.assertEqual(r["scope"]["declared_gate_target_count"], 3)
        self.assertFalse(r["scope"]["exhaustive_policy_attested"])
        self.assertEqual(r["policy_authority"], "NOT_AUTHENTICATED")
        self.assertEqual(r["observation_integrity"], "NOT_AUTHENTICATED")
        self.assertFalse(r["release_authority"])
        self.assertFalse(r["app_compilation_authority"])
        self.assertFalse(r["production_eligible"])
        self.assertNotIn("READY_FOR_OWNER_DECISION", json.dumps(r))

    def test_failed_required_check_causes_conditional_hold(self):
        x = fixture()
        x["observations"][0]["outcome"] = "failed"
        r = reduce_claims(x)
        self.assertEqual(r["state"], "CONDITIONAL_HOLD")
        self.assertEqual(r["counts"]["FAILURE_CLAIM"], 1)

    def test_missing_check_never_vacuously_passes(self):
        x = fixture()
        x["observations"].pop(1)
        r = reduce_claims(x)
        self.assertEqual(r["state"], "EVIDENCE_INCOMPLETE")
        self.assertEqual(r["counts"]["NOT_ESTABLISHED"], 1)
        self.assertTrue(any(z["reason"] == "MISSING_OBSERVATION" for z in r["rows"]))

    def test_failed_check_outweighs_other_missing_evidence(self):
        x = fixture()
        x["observations"][0]["outcome"] = "failed"
        x["observations"].pop()
        r = reduce_claims(x)
        self.assertEqual(r["state"], "CONDITIONAL_HOLD")
        self.assertEqual(r["counts"]["NOT_ESTABLISHED"], 1)

    def test_mismatched_passing_revision_does_not_prove_candidate(self):
        x = fixture()
        x["observations"][0]["revision"] = OLD_HEAD
        r = reduce_claims(x)
        self.assertEqual(r["state"], "EVIDENCE_INCOMPLETE")
        self.assertIn("REVISION_MISMATCH", [z["reason"] for z in r["rows"]])

    def test_mismatched_failing_revision_does_not_prove_candidate_failed(self):
        x = fixture()
        x["observations"][0]["revision"] = OLD_HEAD
        x["observations"][0]["outcome"] = "failed"
        self.assertEqual(reduce_claims(x)["state"], "EVIDENCE_INCOMPLETE")

    def test_historical_failure_does_not_hide_fresh_candidate_pass(self):
        x = fixture()
        old = x["observations"][0].copy()
        old.update(revision=OLD_HEAD, outcome="failed", attempt_id="old-run")
        x["observations"].append(old)
        r = reduce_claims(x)
        self.assertEqual(r["state"], "CONDITIONAL_ALL_REPORTED_PASS")
        row = next(z for z in r["rows"] if z["gate"] == "test" and z["target"] == "linux")
        self.assertEqual(row["candidate_observation_count"], 1)
        self.assertEqual(row["historical_observation_count"], 1)
        self.assertEqual(row["historical_failure_claim_count"], 1)
        self.assertFalse(r["release_authority"])

    def test_historical_pass_does_not_override_fresh_failure(self):
        x = fixture()
        old = x["observations"][0].copy()
        old.update(revision=OLD_HEAD, attempt_id="old-run")
        x["observations"][0]["outcome"] = "failed"
        x["observations"].append(old)
        self.assertEqual(reduce_claims(x)["state"], "CONDITIONAL_HOLD")

    def test_receipt_binds_exact_claims_and_candidate_policy_identities(self):
        x = fixture()
        a = reduce_claims(x)
        self.assertEqual(a["candidate_revision"], HEAD)
        self.assertEqual(a["policy_revision"], POLICY)
        self.assertEqual(len(a["canonical_claim_sha256"]), 64)
        x["observations"][0]["attempt_id"] = "run-other"
        b = reduce_claims(x)
        self.assertEqual(a["state"], b["state"])
        self.assertNotEqual(a["canonical_claim_sha256"], b["canonical_claim_sha256"])
        x["policy_revision"] = "d" * 40
        self.assertNotEqual(b["canonical_claim_sha256"], reduce_claims(x)["canonical_claim_sha256"])

    def test_skipped_cancelled_are_not_pass(self):
        for outcome in ("skipped", "cancelled"):
            with self.subTest(outcome=outcome):
                x = fixture()
                x["observations"][0]["outcome"] = outcome
                self.assertEqual(reduce_claims(x)["state"], "EVIDENCE_INCOMPLETE")

    def test_multiple_retries_or_duplicate_observations_cannot_pick_latest(self):
        x = fixture()
        extra = copy.deepcopy(x["observations"][0])
        extra["attempt_id"] = "run-99"
        extra["outcome"] = "failed"
        x["observations"].append(extra)
        r = reduce_claims(x)
        self.assertEqual(r["state"], "EVIDENCE_INCOMPLETE")
        self.assertIn("MULTIPLE_ATTEMPTS_UNRESOLVED", [z["reason"] for z in r["rows"]])
        extra["outcome"] = "passed"
        self.assertEqual(reduce_claims(x)["state"], "EVIDENCE_INCOMPLETE")

    def test_empty_policy_and_target_gaps_rejected(self):
        x = fixture()
        x["requirements"] = []
        self.refuse(x, "INVALID_REQUIREMENTS")
        x = fixture()
        x["requirements"] = x["requirements"][:2]
        self.refuse(x, "TARGET_GAP")

    def test_no_targets_and_duplicate_targets_rejected(self):
        x = fixture()
        x["targets"] = []
        self.refuse(x, "INVALID_TARGETS")
        x = fixture()
        x["targets"].append("linux")
        self.refuse(x, "INVALID_TARGETS")

    def test_duplicate_policy_gate_rejected(self):
        x = fixture()
        x["requirements"].append(x["requirements"][0].copy())
        self.refuse(x, "DUPLICATE_REQUIREMENT")

    def test_unknown_gate_observation_refused_not_silently_ignored(self):
        x = fixture()
        x["observations"][0]["gate"] = "unlisted"
        self.refuse(x, "OBSERVATION_SCOPE")

    def test_forged_policy_and_trust_root_fields_refused(self):
        x = fixture()
        x["independently_approved"] = True
        self.refuse(x, "INPUT_SCHEMA")
        x = fixture()
        x["observations"][0]["trusted_signature"] = "sure"
        self.refuse(x, "OBSERVATION_SCHEMA")

    def test_malformed_nested_observation_identifiers_rejected_typed(self):
        for bad in ([], {}, None, False, 42):
            with self.subTest(bad=bad):
                x = fixture()
                x["observations"][0]["gate"] = bad
                self.refuse(x, "OBSERVATION_SCOPE")

    def test_revision_pin_must_be_full_lowercase_hex(self):
        for bad in ("a" * 8, "A" * 40, "", 42):
            x = fixture()
            x["candidate_revision"] = bad
            self.refuse(x, "INPUT_REVISION")

    def test_injected_command_attempt_id_rejected_not_executed(self):
        x = fixture()
        x["observations"][0]["attempt_id"] = "$(touch /tmp/should-not-exist)"
        self.refuse(x, "OBSERVATION_VALUE")

    def test_malformed_missing_fields_do_not_default_to_pass(self):
        x = fixture()
        del x["requirements"][0]["gate"]
        self.refuse(x, "REQUIREMENT_SCHEMA")
        x = fixture()
        del x["observations"][0]["outcome"]
        self.refuse(x, "OBSERVATION_SCHEMA")

    def test_permuting_inputs_has_identical_receipt(self):
        original = fixture()
        expect = reduce_claims(original)
        for reqs in itertools.permutations(original["requirements"]):
            x = copy.deepcopy(original)
            x["requirements"] = list(reqs)
            x["targets"].reverse()
            x["observations"].reverse()
            self.assertEqual(reduce_claims(x), expect)

    def test_added_passing_claim_cannot_hide_failed_mandatory_gate(self):
        x = fixture()
        x["observations"][0]["outcome"] = "failed"
        for _ in range(3):
            # Existing required observations duplicated, never secretly selected.
            y = copy.deepcopy(x)
            y["observations"].append(y["observations"][1].copy())
            self.assertEqual(reduce_claims(y)["state"], "CONDITIONAL_HOLD")

    def test_empty_observations_remain_unknown_not_false_success(self):
        x = fixture()
        x["observations"] = []
        r = reduce_claims(x)
        self.assertEqual(r["state"], "EVIDENCE_INCOMPLETE")
        self.assertEqual(r["counts"]["NOT_ESTABLISHED"], 3)

    def test_claim_reducer_can_run_as_standalone_cli_without_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.json"
            path.write_text(json.dumps(fixture()), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "scripts.skill_to_app_release_gate",
                 "--claims", str(path)],
                cwd=ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            parsed = json.loads(result.stdout)
            self.assertEqual(parsed["state"], "CONDITIONAL_ALL_REPORTED_PASS")
            self.assertFalse(parsed["production_eligible"])

    def test_cli_duplicate_json_keys_fails_without_authority(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.json"
            path.write_text('{"schema":"bad","schema":"bad"}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "scripts.skill_to_app_release_gate",
                 "--claims", str(path)],
                cwd=ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stderr)["code"], "DUPLICATE_JSON_KEY")


if __name__ == "__main__":
    unittest.main()
