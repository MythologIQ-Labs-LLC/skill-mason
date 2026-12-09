#!/usr/bin/env python3
"""Exact published-source behavioral oracle; NOT a Prism build or formal proof."""
import argparse
import copy
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import zipfile
from scripts.skill_to_app_intake import IntakeRefusal, require, read_regular_file, parse_json
from scripts.skill_to_app_maturity import screen, validate_members, verify_snapshot_members

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments/skill-to-app"
ARCHIVE_SHA = "ba80b8153ce33b6ec4410e3509c6cca58632e85fa8c2f1336addf5a17a90da51"
PACKAGE_TREE = "080ec97a4325e98b3adf47cb5f6462455d5100cc"
NAMES = ("alpha", "beta")
STAGES = ("backend_registry", "mcp_list", "host_visible")
FALSE_FLAGS = ("backend_revision_authenticated", "mcp_transport_observed",
               "host_behavior_independently_observed", "host_or_server_fault_assigned",
               "tool_invocations_tested", "scope_binding_authenticated",
               "capture_time_authenticated", "next_checks_authorize_actions")
MODES = ("complete", "context-drift", "revision-drift", "partial-stage",
         "missing-stage", "nonterminal-cursor", "wrong-observer", "stale-page",
         "future-stage")


def unpack_verified(archive, root, candidate):
    raw = read_regular_file(archive, 256_000)
    require(hashlib.sha256(raw).hexdigest() == ARCHIVE_SHA, "ARCHIVE_DRIFT",
            "published archive SHA-256 mismatch")
    expected = validate_members(candidate["members"])
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        require(len(infos) <= 30 and len({i.filename for i in infos}) == len(infos),
                "ZIP_INVENTORY", "unexpected or duplicate archive entries")
        files = {}
        for item in infos:
            p = PurePosixPath(item.filename)
            require(not p.is_absolute() and ".." not in p.parts and "\\" not in item.filename,
                    "ZIP_PATH", "unsafe archive member")
            kind = stat.S_IFMT(item.external_attr >> 16)
            require(kind in (0, stat.S_IFREG, stat.S_IFDIR), "ZIP_TYPE", "nonregular archive member")
            if item.is_dir():
                continue
            rel = p.as_posix()
            prefix = candidate["skill"] + "/"
            if rel.startswith(prefix):
                rel = rel[len(prefix):]
            require(rel in expected and rel not in files, "ZIP_MEMBER", "unexpected or duplicate package member")
            require(item.file_size == expected[rel][2], "ZIP_SIZE", "member length differs from exact source")
            files[rel] = item
        require(set(files) == set(expected), "ZIP_CLOSURE", "published package member set differs")
        for rel, item in files.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            data = z.read(item)
            require(len(data) == expected[rel][2], "ZIP_SIZE", "decoded size differs")
            target.write_bytes(data)
    verify_snapshot_members(root, expected)


def make_capture(backend, transport, host, mode):
    def records(states, explicit=False):
        out = []
        for name, state in zip(NAMES, states):
            if state == 0:
                continue
            row = {"name": name}
            if explicit:
                row["schema_observed"] = state != 3
            if state != 3:
                row["inputSchema"] = {"type": "object", "description": "A" if state == 1 else "B"}
            out.append(row)
        return out

    now = "2026-11-22T20:00:00Z"
    base = {"source_revision": "synthetic-rev-one", "context_tag": "synthetic-context",
            "captured_at": now, "complete": True, "surface_tag": "surface-one"}
    observed = {
        "backend_registry": {**base, "observer_tag": "backend-one", "tools": records(backend)},
        "mcp_list": {**base, "observer_tag": "transport-one", "pages": [
            {"request_cursor": None, "next_cursor": None, "ttlMs": 0, "cacheScope": "private",
             "captured_at": now, "tools": records(transport)}]},
        "host_visible": {**base, "observer_tag": "host-one", "tools": records(host, True)}
    }
    scope = {"surface_tag": "surface-one",
             "observers": {"backend_registry": "backend-one", "mcp_list": "transport-one",
                           "host_visible": "host-one"},
             "as_of": now, "max_age_seconds": 300}
    if mode == "context-drift":
        observed["host_visible"]["context_tag"] = "other-context"
    elif mode == "revision-drift":
        observed["backend_registry"]["source_revision"] = "other-revision"
    elif mode == "partial-stage":
        observed["host_visible"]["complete"] = False
    elif mode == "missing-stage":
        del observed["backend_registry"]
    elif mode == "nonterminal-cursor":
        observed["mcp_list"]["pages"][0]["next_cursor"] = ""
    elif mode == "wrong-observer":
        observed["host_visible"]["observer_tag"] = "other-host"
    elif mode == "stale-page":
        observed["mcp_list"]["pages"][0]["captured_at"] = "2026-11-22T19:54:59Z"
    elif mode == "future-stage":
        observed["host_visible"]["captured_at"] = "2026-11-22T20:00:01Z"
    return {"schema_version": 3, "protocol_revision": "2026-07-28",
            "source_revision": base["source_revision"], "context_tag": base["context_tag"],
            "expected_scope": scope, "stages": observed}


def expected_decision(backend, transport, host, mode):
    """Independent finite oracle from presence/coverage states, not output hashes."""
    if mode != "complete":
        return "INCONCLUSIVE", set()
    differences = set()
    for left, right, boundary in ((backend, transport, "backend_registry_to_mcp_list"),
                                  (transport, host, "mcp_list_to_host_visible")):
        for name, a, b in zip(NAMES, left, right):
            if a and not b:
                differences.add((boundary, "NOT_VISIBLE_DOWNSTREAM", name))
            elif b and not a:
                differences.add((boundary, "ONLY_VISIBLE_DOWNSTREAM", name))
            elif a and b and b != 3 and a != b:
                differences.add((boundary, "SCHEMA_FINGERPRINT_DIFF", name))
    status = "OBSERVED_DIFFERENCE" if differences else (
        "INCONCLUSIVE" if 3 in host else "OBSERVED_PARITY")
    return status, differences


def verify_behavior(audit):
    counts = {mode: 0 for mode in MODES}
    checked = 0
    failures = []
    for backend, transport, host in itertools.product(
            itertools.product(range(3), repeat=2),
            itertools.product(range(3), repeat=2),
            itertools.product(range(4), repeat=2)):
        for mode in MODES:
            doc = make_capture(backend, transport, host, mode)
            status, differences = expected_decision(backend, transport, host, mode)
            got = audit.audit(doc)
            observed = {(r["boundary"], r["finding"], r["name"])
                        for r in got["observed_differences"]}
            checked += 1
            if (got["status"] != status or observed != differences or
                    len(observed) != len(got["observed_differences"]) or
                    any(got.get(flag) is not False for flag in FALSE_FLAGS)):
                if len(failures) < 20:
                    failures.append({"mode": mode, "states": [backend, transport, host],
                                     "expected_status": status, "actual_status": got["status"],
                                     "expected_difference_count": len(differences),
                                     "actual_difference_count": len(observed)})
            else:
                counts[mode] += 1
    return {"checked": checked, "matched": sum(counts.values()), "matched_by_mode": counts,
            "first_failures": failures, "finite_domain_only": True}


def run(archive):
    candidate = parse_json(read_regular_file(EXPERIMENT / "mcp-auditor-stable-candidate.json", 64_000))
    registry = parse_json(read_regular_file(EXPERIMENT / "stable-reference-evidence.json", 64_000))
    require(candidate["package_tree"] == PACKAGE_TREE, "TREE_DRIFT", "expected exact accepted tree")
    with tempfile.TemporaryDirectory(prefix="mcp-auditor-reference-") as directory:
        root = Path(directory)
        unpack_verified(archive, root, candidate)
        maturity = screen(candidate, registry, root)
        require(maturity["recorded_reference_match"] and maturity["candidate_bytes_verified"],
                "MATURITY_HOLD", "accepted package and actual bytes must match")
        # Only the previously reviewed, exact published Python source is run.
        # No imports, scripts or commands from arbitrary candidate text.
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1",
               "LANG": "C.UTF-8"}
        result = subprocess.run([sys.executable, "-B", "-I", "-m", "unittest", "discover",
                                 "-s", str(root / "tests"), "-p", "test_audit.py", "-v"],
                                cwd=root, env=env, capture_output=True, text=True,
                                timeout=120, check=False)
        print(result.stderr, file=sys.stderr)
        require(result.returncode == 0, "BASELINE_FAILURE", "published reference tests failed")
        # -B in workflow prevents bytecode creation in the verified source tree.
        spec = importlib.util.spec_from_file_location("published_mcp_auditor", root / "scripts/audit.py")
        audit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(audit)
        grid = verify_behavior(audit)
        return {"schema": "qortara/mcp-auditor-source-oracle/1",
                "archive_sha256": ARCHIVE_SHA, "package_tree": PACKAGE_TREE,
                "published_baseline_test_exit": result.returncode,
                "package_member_bytes_matched": True, "comparison": grid,
                "native_prism_compiled": False, "independent_translation_review": False,
                "formal_proof": False, "actual_host_observation": False,
                "measured_incremental_value": False, "compilation_authority": False,
                "decision": "HOLD_FOR_NATIVE_TRANSLATION_AND_VALUE"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = run(args.archive)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["comparison"]["checked"] == report["comparison"]["matched"] else 1
    except (IntakeRefusal, zipfile.BadZipFile, OSError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"state": "REFUSED", "code": getattr(exc, "code", type(exc).__name__),
                          "compilation_authority": False}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
