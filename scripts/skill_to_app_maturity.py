#!/usr/bin/env python3
"""Stable-reference maturity prefilter. Inputs are data, not authority.

This checks candidate identity against a separately selected, byte-pinned
evidence register. It does NOT independently authenticate a publisher,
reviewer, receipt, package bytes, registry selection, or rights.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath
from scripts.skill_to_app_intake import IntakeRefusal, parse_json, read_regular_file, require

SCHEMA = "qortara/stable-reference-evidence/1"
CANDIDATE = "qortara/stable-reference-candidate/1"
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
STABLE_VERSION = re.compile(r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
SLUG = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,100}")
IDENTITY = ("repository", "skill", "version", "source_commit", "package_tree",
            "members", "license")


def pinned_registry(path, expected_sha256):
    require(isinstance(expected_sha256, str) and SHA256.fullmatch(expected_sha256),
            "REGISTRY_PIN", "a separately selected SHA-256 registry pin is mandatory")
    raw = read_regular_file(path, 512_000)
    require(hashlib.sha256(raw).hexdigest() == expected_sha256,
            "REGISTRY_MISMATCH", "evidence register bytes differ from selected pin")
    return parse_json(raw)


def valid_hex(value, pattern):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def validate_members(members):
    require(isinstance(members, list) and 0 < len(members) <= 1000,
            "MEMBER_LIST", "nonempty bounded package inventory required")
    result = {}
    for row in members:
        require(isinstance(row, dict) and set(row) == {"path", "mode", "blob", "size"},
                "MEMBER_SCHEMA", "closed member schema required")
        p = row["path"]
        require(isinstance(p, str) and 0 < len(p) <= 512 and "\\" not in p
                and not any(ord(ch) < 32 for ch in p), "MEMBER_PATH", "invalid package path")
        path = PurePosixPath(p)
        require(not path.is_absolute() and p == path.as_posix() and
                all(part not in ("", ".", "..") for part in p.split("/")),
                "MEMBER_PATH", "unsafe or ambiguous package path")
        require(row["mode"] in ("100644", "100755") and valid_hex(row["blob"], SHA1)
                and type(row["size"]) is int and 0 < row["size"] <= 20_000_000,
                "MEMBER_VALUE", "regular nonempty pinned files only")
        require(p not in result, "DUPLICATE_MEMBER", "duplicate package path")
        result[p] = (row["mode"], row["blob"], row["size"])
    for p in result:
        parts = p.split("/")
        require(not any("/".join(parts[:i]) in result for i in range(1, len(parts))),
                "MEMBER_COLLISION", "file/directory collision")
    return result


def candidate_identity(candidate):
    require(isinstance(candidate, dict) and set(candidate) == set(IDENTITY) | {"schema"}
            and candidate["schema"] == CANDIDATE, "CANDIDATE_SCHEMA", "closed candidate schema required")
    require(isinstance(candidate["repository"], str) and len(candidate["repository"].split("/")) == 2
            and all(SLUG.fullmatch(p) for p in candidate["repository"].split("/"))
            and isinstance(candidate["skill"], str) and SLUG.fullmatch(candidate["skill"])
            and valid_hex(candidate["source_commit"], SHA1)
            and valid_hex(candidate["package_tree"], SHA1)
            and isinstance(candidate["license"], str) and 0 < len(candidate["license"]) <= 80
            and isinstance(candidate["version"], str) and 0 < len(candidate["version"]) <= 64,
            "CANDIDATE_IDENTITY", "invalid candidate identity")
    members = validate_members(candidate["members"])
    return {k: candidate[k] for k in IDENTITY if k != "members"}, members


def verify_snapshot_members(root, expected):
    """Check member bytes in a caller-protected, stable snapshot; do not execute.

    The host must keep the snapshot stable. No authentication of filesystem
    containment under concurrent ancestor replacement is claimed.
    """
    root = Path(root).absolute()
    require(not any(p.is_symlink() for p in (root, *root.parents))
            and root.is_dir(), "SNAPSHOT_ROOT", "stable nonsymlinked directory required")
    actual = set()
    remaining = 64_000_000

    def fail_walk(_):
        raise IntakeRefusal("SNAPSHOT_IO", "cannot enumerate complete snapshot")

    for directory, dirs, files in os.walk(root, followlinks=False, onerror=fail_walk):
        require(not any((Path(directory) / name).is_symlink() for name in dirs),
                "SNAPSHOT_SYMLINK", "directory symlinks are not permitted")
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            require(relative in expected, "SNAPSHOT_EXTRA_MEMBER",
                    "snapshot contains an unregistered file")
            _, blob, size = expected[relative]
            require(size <= remaining, "SNAPSHOT_BOUNDS", "snapshot exceeds byte budget")
            data = read_regular_file(path, size)
            require(len(data) == size, "SNAPSHOT_SIZE", "snapshot member size differs")
            digest = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + bytes(1) + data).hexdigest()
            require(digest == blob, "SNAPSHOT_BLOB_MISMATCH", "snapshot member bytes differ")
            remaining -= len(data)
            actual.add(relative)
    require(actual == set(expected), "SNAPSHOT_MISSING_MEMBER", "snapshot is incomplete")


def screen(candidate, registry, package_root=None):
    identity, members = candidate_identity(candidate)
    require(isinstance(registry, dict) and registry.get("schema") == SCHEMA
            and registry.get("evidence_class") == "AUTHOR_READBACK_OF_RECORDED_INDEPENDENT_ACCEPTANCE"
            and isinstance(registry.get("records"), list) and len(registry["records"]) <= 1000,
            "REGISTRY_SCHEMA", "unsupported separately selected registry")
    blockers = []
    if not STABLE_VERSION.fullmatch(identity["version"]):
        blockers.append("FORMAL_STABLE_VERSION_REQUIRED")
    if not {"README.md", "SKILL.md", "LICENSE"} <= set(members):
        blockers.append("STANDALONE_PACKAGE_DOCUMENTATION_REQUIRED")
    matches = []
    for record in registry["records"]:
        require(isinstance(record, dict), "REGISTRY_RECORD", "invalid record")
        if all(record.get(k) == v for k, v in identity.items()):
            if validate_members(record.get("members")) == members:
                matches.append(record)
    if len(matches) != 1:
        blockers.append("EXACT_PACKAGE_ACCEPTANCE_AND_DELIVERY_RECORD_REQUIRED")
    if len(matches) == 1:
        record = matches[0]
        a, d = record.get("acceptance"), record.get("delivery")
        require(isinstance(a, dict) and isinstance(d, dict), "REGISTRY_RECEIPTS", "missing receipts")
        if not (a.get("decision") == "ACCEPT_SCOPE" and
                a.get("scope") == "stable-portable-reference" and
                a.get("package_tree") == identity["package_tree"] and
                valid_hex(a.get("candidate_commit"), SHA1) and
                isinstance(a.get("receipt"), str) and a["receipt"].startswith("https://github.com/")):
            blockers.append("G5_EXACT_SCOPE_ACCEPTANCE_REQUIRED")
        if not (all(d.get(g) == "PASS" for g in ("g6", "g7", "g8")) and
                d.get("package_tree") == identity["package_tree"] and
                d.get("source_commit") == identity["source_commit"] and
                d.get("tag") == "authored-" + identity["source_commit"] and
                d.get("asset") == identity["skill"] + ".zip" and
                type(d.get("release_id")) is int and d["release_id"] > 0 and
                type(d.get("asset_id")) is int and d["asset_id"] > 0 and
                isinstance(d.get("published_at"), str) and bool(d["published_at"]) and
                valid_hex(d.get("asset_sha256"), SHA256) and
                isinstance(d.get("receipt"), str) and d["receipt"].startswith("https://github.com/")):
            blockers.append("G6_G8_EXACT_DELIVERY_REQUIRED")
    bytes_matched = False
    if not blockers and package_root is not None:
        verify_snapshot_members(package_root, members)
        bytes_matched = True
    return {"schema": "qortara/stable-reference-screen/1",
            "state": "HOLD_MATURITY" if blockers else "MATCHED_RECORDED_STABLE_REFERENCE",
            "blockers": blockers, "candidate": identity,
            "member_count": len(members),
            "recorded_reference_match": not blockers,
            "registry_origin_authenticated": False,
            "candidate_bytes_verified": bytes_matched,
            "snapshot_stability_authenticated": False,
            "snapshot_file_modes_verified": False,
            "readme_completeness_adjudicated_by_this_check": False,
            "independent_review_of_translation": False,
            "semantic_fitness": "NOT_ESTABLISHED",
            "measured_incremental_value": "NOT_ESTABLISHED",
            "compilation_authority": False, "production_eligible": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--package-root", help="optional host-protected stable package snapshot; omit for metadata-only triage")
    parser.add_argument("--expected-registry-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        registry = pinned_registry(args.registry, args.expected_registry_sha256)
        candidate = parse_json(read_regular_file(args.candidate, 256_000))
        result = screen(candidate, registry, args.package_root)
        print(json.dumps(result, sort_keys=True, indent=2))
        return 0 if result["recorded_reference_match"] else 3
    except IntakeRefusal as exc:
        print(json.dumps({"state": "REFUSED", "code": exc.code,
                          "compilation_authority": False, "production_eligible": False}),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
