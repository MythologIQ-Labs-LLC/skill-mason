#!/usr/bin/env python3
"""Experimental skill -> app intake, never an app-selection or rights authority.

Skill text is inert data. This module does not execute instructions, run a
model, install packages, contact hosts, or generate executable applications.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

SCHEMA = "qortara/skill-to-app-intake/1"
PLAN_SCHEMA = "qortara/skill-to-app-morph-proposal/1"
MAX_SOURCE_BYTES = 256_000
MAX_PLAN_BYTES = 64_000
HEX256 = re.compile(r"^[0-9a-f]{64}$")
MODES = ("deterministic", "inference", "unresolved")


class IntakeRefusal(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def require(test, code, detail):
    if not test:
        raise IntakeRefusal(code, detail)


def read_regular_file(path, limit):
    """Pin file identity before reading and refuse symlink substitution."""
    source = Path(path)
    try:
        before = source.lstat()
        require(stat.S_ISREG(before.st_mode), "SOURCE_TYPE",
                "source must be a regular file, never a symlink or directory")
        require(0 < before.st_size <= limit, "SOURCE_BOUNDS", "invalid file size")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(source, flags), "rb") as reader:
            opened = os.fstat(reader.fileno())
            require(stat.S_ISREG(opened.st_mode) and
                    opened.st_ino == before.st_ino and opened.st_dev == before.st_dev,
                    "SOURCE_CHANGED", "file identity changed before read")
            data = reader.read(limit + 1)
            after = os.fstat(reader.fileno())
            require(0 < len(data) <= limit and len(data) == opened.st_size,
                    "SOURCE_CHANGED", "file size changed during read")
            require((opened.st_size, opened.st_mtime_ns, opened.st_ino) ==
                    (after.st_size, after.st_mtime_ns, after.st_ino),
                    "SOURCE_CHANGED", "file metadata changed during read")
        return data
    except OSError as exc:
        raise IntakeRefusal("SOURCE_IO", type(exc).__name__) from exc


def unique_json_pairs(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "DUPLICATE_JSON_KEY", "duplicate JSON key")
        data[key] = value
    return data


def parse_json(data):
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_json_pairs,
                          parse_constant=lambda x: require(False, "JSON_CONSTANT", "invalid JSON constant"))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise IntakeRefusal("SOURCE_JSON", "not valid UTF-8 JSON") from exc


def source_inventory(data, file_name):
    require(b"\x00" not in data, "SOURCE_BINARY", "NUL bytes are not supported")
    if file_name == "procedure.json":
        procedure = parse_json(data)
        require(isinstance(procedure, dict) and
                procedure.get("schema") == "qortara/text-review-procedure/1",
                "SOURCE_SCHEMA", "unsupported structured procedure")
        fields = ("useWhen", "doNotUseWhen")
        lists = ("inputs", "steps", "outputFields", "stopConditions")
        require(all(isinstance(procedure.get(k), str) and procedure[k].strip()
                    for k in fields), "SOURCE_SCOPE", "missing use / refusal scope")
        require(all(isinstance(procedure.get(k), list) and procedure[k]
                    for k in lists), "SOURCE_STRUCTURE", "procedure must specify inputs, steps, outputs and refusals")
        require(all(isinstance(x, str) and x.strip()
                    for k in ("inputs", "outputFields", "stopConditions")
                    for x in procedure[k]), "SOURCE_STRUCTURE", "invalid input, output or refusal")
        require(all(isinstance(s, dict) and
                    isinstance(s.get("action"), str) and s["action"].strip() and
                    isinstance(s.get("evidenceRequired"), str) and s["evidenceRequired"].strip()
                    for s in procedure["steps"]), "SOURCE_STRUCTURE",
                "steps must contain actions and evidence requirements")
        return {"format": "text-review-procedure", "step_count": len(procedure["steps"]),
                "step_action_digests": [hashlib.sha256(s["action"].encode()).hexdigest()
                                        for s in procedure["steps"]],
                "stop_condition_count": len(procedure["stopConditions"]),
                "explicit_scope": True, "explicit_inputs": True,
                "explicit_outputs": True, "declared_refusals": True,
                "structure_kind": "STRUCTURED_SOURCE_NOT_SEMANTIC_VERIFICATION"}
    if file_name == "SKILL.md":
        try:
            text = data.decode("utf-8")
        except UnicodeError as exc:
            raise IntakeRefusal("SOURCE_ENCODING", "skill is not UTF-8") from exc
        # Deliberately do not interpret embedded YAML/code/commands.
        frontmatter = text.startswith("---\n") and "\n---\n" in text[4:]
        steps = re.findall(r"^\s*[0-9]+[.)] \S.*$", text, flags=re.MULTILINE)
        headings = re.findall(r"^#{1,6} +(.+)$", text, flags=re.MULTILINE)
        return {"format": "agent-skill-markdown", "step_count": len(steps),
                "step_action_digests": [hashlib.sha256(s.encode()).hexdigest() for s in steps],
                "stop_condition_count": 0, "explicit_scope": frontmatter,
                "explicit_inputs": False, "explicit_outputs": False,
                "declared_refusals": False,
                "heading_count": len(headings),
                "structure_kind": "MARKDOWN_STRUCTURE_ONLY_REQUIRES_SEMANTIC_EXTRACTION"}
    raise IntakeRefusal("SOURCE_FORMAT", "expected procedure.json or SKILL.md")


def validate_plan(plan, source_digest, inventory):
    require(isinstance(plan, dict) and plan.get("schema") == PLAN_SCHEMA,
            "PLAN_SCHEMA", "expected an experimental morph proposal")
    require(plan.get("source_sha256") == source_digest, "PLAN_SOURCE",
            "morph proposal must bind the exact source bytes")
    require(inventory["format"] == "text-review-procedure", "PLAN_NEEDS_STRUCTURED_SOURCE",
            "plain Markdown needs independently reviewed semantic extraction before step classification")
    require(isinstance(plan.get("task_family"), str) and plan["task_family"].strip(),
            "PLAN_SCOPE", "task family is absent")
    steps = plan.get("steps")
    require(isinstance(steps, list) and len(steps) == inventory["step_count"],
            "PLAN_COVERAGE", "every source step needs exactly one proposed classification")
    indices = [x.get("source_step") if isinstance(x, dict) else None for x in steps]
    require(indices == list(range(1, inventory["step_count"] + 1)),
            "PLAN_COVERAGE", "step mappings must be complete, ordered and unique")
    for step in steps:
        require(step.get("mode") in MODES and
                isinstance(step.get("reason"), str) and bool(step["reason"].strip()) and
                isinstance(step.get("test_oracle"), str) and bool(step["test_oracle"].strip()),
                "PLAN_STEP", "each classification needs a mode, reasoning and test oracle / UNKNOWN")
        if step["mode"] == "deterministic":
            require(step["test_oracle"] != "UNKNOWN", "PLAN_ORACLE",
                    "deterministic step cannot claim a missing validation oracle")
    controls = plan.get("stop_condition_dispositions")
    require(isinstance(controls, list) and len(controls) == inventory["stop_condition_count"],
            "PLAN_SAFETY", "every original stop condition requires preservation mapping")
    require([x.get("source_index") if isinstance(x, dict) else None for x in controls] ==
            list(range(1, inventory["stop_condition_count"] + 1)),
            "PLAN_SAFETY", "stop-condition indices must be complete, ordered and unique")
    require(all(c.get("disposition") in ("preserve", "unresolved") for c in controls),
            "PLAN_SAFETY", "unsupported safety-control disposition")
    value = plan.get("value_hypothesis")
    require(isinstance(value, dict) and all(
        isinstance(value.get(k), str) and value[k].strip()
        for k in ("baseline", "repeated_job", "measurable_advantage")),
        "PLAN_VALUE", "a real baseline, repeated job and measurable benefit hypothesis are required")
    rights = plan.get("rights")
    review = plan.get("review")
    require(isinstance(rights, dict) and rights.get("status") in
            ("not_assessed", "unverified", "review_requested") and
            isinstance(review, dict) and review.get("status") == "author_proposal_unreviewed",
            "PLAN_AUTHORITY", "proposal cannot self-assert rights or independent acceptance")
    counts = {mode: sum(s["mode"] == mode for s in steps) for mode in MODES}
    blockers = ["INDEPENDENT_REVIEW_MISSING", "RIGHTS_NOT_ESTABLISHED",
                "SOURCE_ORIGIN_NOT_AUTHENTICATED", "PACKAGE_CLOSURE_NOT_VERIFIED",
                "BEHAVIORAL_BASELINE_NOT_MEASURED", "HOST_CONTRACT_NOT_VERIFIED",
                "PRISM_TARGET_NOT_VERIFIED"]
    if counts["deterministic"] == 0:
        blockers.insert(0, "NO_DECLARED_DETERMINISTIC_KERNEL")
    if counts["unresolved"]:
        blockers.insert(0, "UNRESOLVED_SEMANTIC_STEPS")
    if any(c["disposition"] == "unresolved" for c in controls):
        blockers.insert(0, "UNRESOLVED_SAFETY_CONTROLS")
    if any(s["test_oracle"] == "UNKNOWN" for s in steps):
        blockers.append("VALIDATION_ORACLES_MISSING")
    return {"proposal_state": "STRUCTURALLY_COMPLETE_UNVERIFIED",
            "qualification_lane": ("NO_GO_CURRENT_PROPOSAL" if
                                   counts["deterministic"] == 0 else "HOLD_FOR_REVIEW"),
            "mode_counts": counts, "blockers": sorted(set(blockers)),
            "inference_execution_required": counts["inference"] > 0,
            "deterministic_full_conversion_supported": False}


def inspect(source_path, expected_sha256, plan_path=None):
    require(isinstance(expected_sha256, str) and HEX256.fullmatch(expected_sha256) is not None,
            "SOURCE_PIN", "explicit lowercase SHA-256 source pin is required")
    data = read_regular_file(source_path, MAX_SOURCE_BYTES)
    digest = hashlib.sha256(data).hexdigest()
    require(digest == expected_sha256, "SOURCE_MISMATCH",
            "exact source bytes differ from supplied independent source pin")
    inventory = source_inventory(data, Path(source_path).name)
    require(inventory["step_count"] > 0, "SOURCE_NO_STEPS",
            "no explicit ordered action steps available for controlled review")
    findings = {"proposal_state": "NOT_SUPPLIED", "qualification_lane": "HOLD_FOR_EXTRACTION",
                "mode_counts": None,
                "blockers": ["MORPH_PROPOSAL_MISSING", "INDEPENDENT_REVIEW_MISSING",
                             "SOURCE_ORIGIN_NOT_AUTHENTICATED", "PACKAGE_CLOSURE_NOT_VERIFIED",
                             "RIGHTS_NOT_ESTABLISHED", "BEHAVIORAL_BASELINE_NOT_MEASURED",
                             "HOST_CONTRACT_NOT_VERIFIED", "PRISM_TARGET_NOT_VERIFIED"],
                "inference_execution_required": "UNKNOWN",
                "deterministic_full_conversion_supported": False}
    if inventory["format"] == "agent-skill-markdown":
        findings["blockers"].append("SOURCE_SEMANTIC_EXTRACTION_REQUIRED")
    if plan_path is not None:
        raw = read_regular_file(plan_path, MAX_PLAN_BYTES)
        findings = validate_plan(parse_json(raw), digest, inventory)
    decision = ("NO_GO_CURRENT_MORPH_PROPOSAL" if
                findings["qualification_lane"] == "NO_GO_CURRENT_PROPOSAL" else
                "HOLD_NO_APP_BUILD")
    return {"schema": SCHEMA, "state": "SOURCE_SCREENED_NO_BUILD_AUTHORITY",
            "source": {"sha256": digest, "bytes": len(data), "format": inventory["format"]},
            "inventory": inventory,
            **findings,
            "decision": decision, "semantic_fitness": "NOT_ESTABLISHED",
            "economic_value": "NOT_ESTABLISHED", "rights_qualified": False,
            "independent_review_passed": False, "prism_compiled": False,
            "host_task_acceptance": "NOT_RUN", "production_eligible": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--proposal", type=Path)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(inspect(args.source, args.expected_sha256, args.proposal),
                         sort_keys=True, indent=2))
        return 0
    except IntakeRefusal as exc:
        print(json.dumps({"state": "REFUSED", "code": exc.code,
                          "message": str(exc), "production_eligible": False}),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
