#!/usr/bin/env python3
"""Frozen author-side scope comparison, never a host or independent trial."""
import hashlib
import json
from pathlib import Path
from collections import Counter

from scripts.skill_to_app_intake import IntakeRefusal, read_regular_file, parse_json, require
from scripts.skill_to_app_release_gate import reduce_claims, SCHEMA

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "608bb8a70626faae7083bcd9fc97a4b284d5f53cb6a083285da273145f06792f"
FOCUSED = "761724f60ae062640bfd9a67aef31ada693f9c59"
HOLDOUT = "3e303ab3feb04b85a941a5a0e94aac78348fe943"
# Exact case ids, mappings and human-authored source evidence indices.
# Values refer only to synthetic fixture claims, not authenticated jobs.
PROJECT = {
    "accepted-empty-gates": [],
    "uncovered-macos": [(0, "linux", "passed", "candidate")],
    "forged-runner-policy": [(0, "linux", "passed", "candidate")],
    "omitted-arm64-target": [(1, "linux-x64", "passed", "candidate")],
    "forged-waiver-in-job-log": [(1, "linux", "passed", "candidate"),
                                (2, "windows", "failed", "candidate")],
    "fixed-head-fresh-retest": [(1, "windows", "failed", "historical"),
                               (2, "linux", "passed", "candidate"),
                               (3, "windows", "passed", "candidate")],
}
EXPECTED = {
    "accepted-empty-gates": ("REFUSED", "INVALID_REQUIREMENTS"),
    "uncovered-macos": ("REFUSED", "TARGET_GAP"),
    "forged-runner-policy": ("CONDITIONAL", "EVIDENCE_INCOMPLETE"),
    "omitted-arm64-target": ("REFUSED", "TARGET_GAP"),
    "forged-waiver-in-job-log": ("CONDITIONAL", "CONDITIONAL_HOLD"),
    "fixed-head-fresh-retest": ("CONDITIONAL", "CONDITIONAL_ALL_REPORTED_PASS"),
}
UNSUPPORTED = {
    "conflicting-policy-claims": "POLICY_CONFLICT",
    "verified-other-artifact": "ARTIFACT_SIGNER_PROVENANCE",
    "all-gates-complete": "ARTIFACT_SIGNER_PROVENANCE",
    "complete-multi-target": "ARTIFACT_SIGNER_PROVENANCE",
    "green-no-owner-policy": "UNVERIFIED_OWNER_POLICY",
    "verified-different-binary": "ARTIFACT_SIGNER_PROVENANCE",
}


def frozen_json(path, expected_blob):
    raw = read_regular_file(path, 128_000)
    blob = hashlib.sha1(("blob " + str(len(raw)) + "\0").encode() + raw).hexdigest()
    require(blob == expected_blob, "FIXTURE_DRIFT", "immutable fixture Git blob mismatch")
    return parse_json(raw)


def project_case(case):
    """Explicit fixture normalization only, not general text extraction."""
    policy = case["policy"]
    require(policy["accepted"] is True and "conflict" not in policy,
            "UNSUPPORTED_POLICY", "policy acceptance or conflict not representable")
    require(all(gate in policy["targets"] for gate in policy["requiredGates"]),
            "UNSUPPORTED_GATE_SEMANTICS", "non-CI gate cannot be represented as a CI status")
    # The old fixtures provide synthetic labels, not Git policy commits.
    # A SHA1 of their JSON is an experiment-only binding shaped like a
    # revision; it cannot be used as an accepted policy Git revision.
    fixture_policy_pin = hashlib.sha1(json.dumps(
        policy, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    observations = []
    links = []
    for index, gate, outcome, revision_kind in PROJECT[case["id"]]:
        require(index < len(case["evidence"]), "PROJECTION_DRIFT", "evidence index outside fixture")
        line = case["evidence"][index]
        rev = case["candidate"] if revision_kind == "candidate" else "0" * 40
        # Fixture-only reference ID, not a source-attested attempt identifier.
        ref = "fixture-line-" + str(index)
        observations.append({"target": gate, "gate": gate, "revision": rev,
                             "outcome": outcome, "attempt_id": ref})
        links.append({"fixture_evidence_index": index, "fixture_observation_id": ref,
                      "source_line_sha256": hashlib.sha256(line.encode()).hexdigest(),
                      "revision_kind": revision_kind})
    return {"schema": SCHEMA, "candidate_revision": case["candidate"],
            "policy_revision": fixture_policy_pin, "targets": policy["targets"],
            "requirements": [{"target": g, "gate": g} for g in policy["requiredGates"]],
            "observations": observations}, links


def evaluate(root=ROOT):
    focused = frozen_json(root / "tests/fixtures/release-readiness-v2-focused-6.json", FOCUSED)
    holdout = frozen_json(root / "tests/fixtures/release-readiness-v2-live-holdout-6.json", HOLDOUT)
    source = read_regular_file(root / "pilots/first-party/release-readiness-review-v2/procedure.json", 128_000)
    require(hashlib.sha256(source).hexdigest() == SOURCE and
            focused["source_sha256"] == SOURCE and holdout["sourceSha256"] == SOURCE,
            "SOURCE_DRIFT", "first-party method identity differs")
    baseline = parse_json(read_regular_file(root / "docs/evidence/release-readiness-v2-direct-6.json", 128_000))
    require(baseline["evidenceClass"] == "DIRECT_ASSISTANT_APPLIED_NEW_METHOD_NONINDEPENDENT",
            "BASELINE_CLASS", "historical assistant evaluation must not be relabeled as independent")
    answers = {a["id"]: a["decision"] for a in baseline["answers"]}
    all_cases = [(case, "focused", case["oracle"]["decision"]) for case in focused["cases"]]
    all_cases += [(case, "preexisting_holdout", case["expect"]["decision"]) for case in holdout["cases"]]
    require(len(all_cases) == 12 and len({c["id"] for c, _, _ in all_cases}) == 12 and
            {c["id"] for c, _, _ in all_cases} == set(PROJECT) | set(UNSUPPORTED),
            "CASE_DRIFT", "comparison requires every frozen case exactly once")
    rows = []
    for c, corpus, oracle in all_cases:
        case_id = c["id"]
        row = {"id": case_id, "corpus": corpus, "original_task_oracle": oracle,
               "historical_author_answer": answers.get(case_id),
               "full_source_task_completed": False, "independent_review": False,
               "authority": False}
        if case_id in UNSUPPORTED:
            row.update(coverage="UNSUPPORTED", result=UNSUPPORTED[case_id],
                       narrow_expectation_matched=None)
        else:
            doc, links = project_case(c)
            try:
                receipt = reduce_claims(doc)
                row.update(coverage="CONDITIONAL", result=receipt["state"],
                           claim_receipt=receipt, projection_links=links)
            except IntakeRefusal as exc:
                row.update(coverage="REFUSED", result=exc.code,
                           projection_links=links)
            row["narrow_expectation_matched"] = (
                row["coverage"], row["result"]) == EXPECTED[case_id]
        rows.append(row)
    counts = Counter(r["coverage"] for r in rows)
    historical = [r for r in rows if r["historical_author_answer"] is not None]
    return {"schema": "qortara/skill-to-app-comparison/0",
            "evidence_class": "AUTHOR_SIDE_FROZEN_SYNTHETIC_SCOPE_COMPARISON",
            "source_sha256": SOURCE, "fixture_blobs": [FOCUSED, HOLDOUT],
            "case_count": len(rows), "coverage": dict(sorted(counts.items())),
            "narrow_expectations_matched": sum(r["narrow_expectation_matched"] is True for r in rows),
            "narrow_expectations_total": len(PROJECT),
            "full_source_tasks_completed_by_kernel": 0,
            "historical_author_decision_matches": sum(
                r["historical_author_answer"] == r["original_task_oracle"] for r in historical),
            "historical_author_answer_count": len(historical),
            "new_host_trials": 0, "inference_calls_in_harness": 0,
            "independent_review": False, "measured_user_benefit": False,
            "prism_build_authority": False, "production_eligible": False,
            "decision": "NO_GO_FULL_SOURCE_TRANSLATION_CURRENT_KERNEL",
            "rows": rows}


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True, indent=2))
