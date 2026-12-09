#!/usr/bin/env python3
"""Bounded experimental tri-state reducer of *claims*, not a release verifier.

The application input is untrusted. Even an all-PASS report is conditional:
this function neither verifies source policy authority nor authenticates CI,
artifact signatures, rights, execution environment, exceptions or target scope.
"""
import argparse
import hashlib
import json
import re
import sys
from scripts.skill_to_app_intake import IntakeRefusal, parse_json, read_regular_file, require

SCHEMA = "qortara/release-gate-claims/0"
ID = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
REV = re.compile(r"^[0-9a-f]{40}$")
ATTEMPT = re.compile(r"^[a-zA-Z0-9_.:/-]{1,80}$")
OUTCOMES = ("passed", "failed", "skipped", "cancelled")
MAX_ITEMS = 256


def exact_fields(obj, required, code):
    require(isinstance(obj, dict) and set(obj) == set(required), code,
            "unexpected, missing, or ambiguous input fields")


def ident(value):
    return isinstance(value, str) and bool(ID.fullmatch(value))


def revision(value):
    return isinstance(value, str) and bool(REV.fullmatch(value))


def array(value, label, *, maximum=MAX_ITEMS):
    require(isinstance(value, list) and 0 < len(value) <= maximum,
            "INVALID_" + label.upper(), "required nonempty bounded list")
    return value


def reduce_claims(document):
    """Deterministically reduce declared observations with NO authority promotion."""
    exact_fields(document, ("schema", "candidate_revision", "policy_revision",
                            "targets", "requirements", "observations"), "INPUT_SCHEMA")
    require(document["schema"] == SCHEMA, "INPUT_SCHEMA", "unsupported schema")
    require(revision(document["candidate_revision"]) and
            revision(document["policy_revision"]), "INPUT_REVISION",
            "full lowercase Git commit identities required, not authenticated")
    targets = array(document["targets"], "targets", maximum=48)
    require(all(ident(t) for t in targets) and len(set(targets)) == len(targets),
            "INVALID_TARGETS", "invalid or duplicate target")
    target_set = set(targets)
    requirements = array(document["requirements"], "requirements")
    declared = set()
    for item in requirements:
        exact_fields(item, ("target", "gate"), "REQUIREMENT_SCHEMA")
        require(ident(item["target"]) and ident(item["gate"]) and item["target"] in target_set,
                "REQUIREMENT_SCOPE", "gate / target not in declared set")
        key = item["target"], item["gate"]
        require(key not in declared, "DUPLICATE_REQUIREMENT", "duplicate required gate")
        declared.add(key)
    require(target_set == set(t for t, _ in declared), "TARGET_GAP",
            "every declared release target must have at least one required gate")

    raw_observations = document["observations"]
    require(isinstance(raw_observations, list) and len(raw_observations) <= MAX_ITEMS,
            "OBSERVATION_BOUNDS", "observations exceed bound or are not a list")
    observed = {}
    for item in raw_observations:
        exact_fields(item, ("target", "gate", "revision",
                            "outcome", "attempt_id"), "OBSERVATION_SCHEMA")
        require(ident(item["target"]) and ident(item["gate"]),
                "OBSERVATION_SCOPE", "invalid observation target or gate")
        key = item["target"], item["gate"]
        require(key in declared, "OBSERVATION_SCOPE",
                "an observation refers to an unknown declared gate/target")
        require(revision(item["revision"]) and
                item["outcome"] in OUTCOMES and
                isinstance(item["attempt_id"], str) and
                ATTEMPT.fullmatch(item["attempt_id"]) is not None,
                "OBSERVATION_VALUE", "invalid revision, outcome or attempt identity")
        observed.setdefault(key, []).append(item)

    rows = []
    for target, gate in sorted(declared):
        all_obs = observed.get((target, gate), [])
        obs = [o for o in all_obs if o["revision"] == document["candidate_revision"]]
        historical_count = len(all_obs) - len(obs)
        if not obs:
            status = "NOT_ESTABLISHED"
            reason = "REVISION_MISMATCH" if historical_count else "MISSING_OBSERVATION"
        elif len(obs) > 1:
            # Same-revision retries still need an accepted selection rule.
            status, reason = "NOT_ESTABLISHED", "MULTIPLE_ATTEMPTS_UNRESOLVED"
        elif obs[0]["outcome"] == "failed":
            status, reason = "FAILURE_CLAIM", "REPORTED_FAILED"
        elif obs[0]["outcome"] == "passed":
            status, reason = "PASS_CLAIM", "REPORTED_PASSED_UNVERIFIED"
        else:
            status, reason = "NOT_ESTABLISHED", "NONPASS_TERMINATION"
        rows.append({"target": target, "gate": gate, "state": status,
                     "reason": reason, "observation_count": len(all_obs),
                     "candidate_observation_count": len(obs),
                     "historical_observation_count": historical_count,
                     "historical_failure_claim_count": sum(
                         o["outcome"] == "failed" for o in all_obs
                         if o["revision"] != document["candidate_revision"])})

    if any(x["state"] == "FAILURE_CLAIM" for x in rows):
        decision = "CONDITIONAL_HOLD"
    elif any(x["state"] == "NOT_ESTABLISHED" for x in rows):
        decision = "EVIDENCE_INCOMPLETE"
    else:
        decision = "CONDITIONAL_ALL_REPORTED_PASS"
    canonical = {
        "schema": SCHEMA,
        "candidate_revision": document["candidate_revision"],
        "policy_revision": document["policy_revision"],
        "targets": sorted(targets),
        "requirements": [{"target": t, "gate": g} for t, g in sorted(declared)],
        "observations": sorted(raw_observations,
                               key=lambda o: (o["target"], o["gate"], o["revision"],
                                              o["attempt_id"], o["outcome"]))
    }
    input_digest = hashlib.sha256(json.dumps(
        canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")).hexdigest()
    return {"schema": "qortara/release-gate-claims-receipt/0",
            "state": decision,
            "candidate_revision": document["candidate_revision"],
            "policy_revision": document["policy_revision"],
            "canonical_claim_sha256": input_digest,
            "rows": rows,
            "counts": {s: sum(x["state"] == s for x in rows)
                       for s in ("PASS_CLAIM", "FAILURE_CLAIM", "NOT_ESTABLISHED")},
            "scope": {"target_count": len(targets),
                      "declared_gate_target_count": len(declared),
                      "exhaustive_policy_attested": False},
            "policy_authority": "NOT_AUTHENTICATED",
            "observation_integrity": "NOT_AUTHENTICATED",
            "security_and_artifact_coverage": "OUT_OF_SCOPE",
            "release_authority": False,
            "app_compilation_authority": False,
            "production_eligible": False}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--claims", required=True, help="bounded inert JSON input file")
    args = ap.parse_args(argv)
    try:
        document = parse_json(read_regular_file(args.claims, 128_000))
        print(json.dumps(reduce_claims(document), indent=2, sort_keys=True))
        return 0
    except IntakeRefusal as exc:
        print(json.dumps({"state": "REFUSED", "code": exc.code,
                          "release_authority": False, "production_eligible": False}),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
