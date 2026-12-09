"""Maturity controls: version labels, ZIP existence and claimed approval are insufficient."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.skill_to_app_intake import IntakeRefusal
from scripts.skill_to_app_maturity import screen, pinned_registry, CANDIDATE

ROOT = Path(__file__).resolve().parents[1] / "experiments/skill-to-app"
REG = ROOT / "stable-reference-evidence.json"
CAND = ROOT / "mcp-auditor-stable-candidate.json"


class MaturityTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(REG.read_bytes())
        self.candidate = json.loads(CAND.read_bytes())

    def test_exact_published_package_matches_record_but_does_not_authorize_build(self):
        result = screen(self.candidate, self.registry)
        self.assertEqual(result["state"], "MATCHED_RECORDED_STABLE_REFERENCE")
        self.assertEqual(result["member_count"], 9)
        self.assertFalse(result["registry_origin_authenticated"])
        self.assertFalse(result["candidate_bytes_verified"])
        self.assertFalse(result["compilation_authority"])
        self.assertFalse(result["production_eligible"])

    def test_version_header_or_zip_alone_does_not_establish_maturity(self):
        x = json.loads((ROOT / "scheduled-work-proof-auditor-excluded.json").read_bytes())
        result = screen(x, self.registry)
        self.assertEqual(result["state"], "HOLD_MATURITY")
        self.assertIn("STANDALONE_PACKAGE_DOCUMENTATION_REQUIRED", result["blockers"])
        self.assertIn("EXACT_PACKAGE_ACCEPTANCE_AND_DELIVERY_RECORD_REQUIRED", result["blockers"])

    def test_pre_release_metadata_cannot_override_stable_version_requirement(self):
        for version in ("0.9.9", "1.0.0-rc.1", "01.0.0"):
            x = copy.deepcopy(self.candidate)
            x["version"] = version
            self.assertIn("FORMAL_STABLE_VERSION_REQUIRED", screen(x, self.registry)["blockers"])

    def test_stale_package_tree_source_commit_or_member_fails_exact_match(self):
        for field in ("package_tree", "source_commit"):
            x = copy.deepcopy(self.candidate)
            x[field] = "a" * 40
            self.assertFalse(screen(x, self.registry)["recorded_reference_match"])
        x = copy.deepcopy(self.candidate)
        x["members"][0]["blob"] = "b" * 40
        self.assertFalse(screen(x, self.registry)["recorded_reference_match"])

    def test_missing_delivery_and_wrong_scope_are_not_promotable(self):
        for gate in ("g6", "g7", "g8"):
            r = copy.deepcopy(self.registry)
            r["records"][0]["delivery"][gate] = "NOT_RUN"
            self.assertIn("G6_G8_EXACT_DELIVERY_REQUIRED", screen(self.candidate, r)["blockers"])
        r = copy.deepcopy(self.registry)
        r["records"][0]["acceptance"]["scope"] = "author-draft"
        self.assertIn("G5_EXACT_SCOPE_ACCEPTANCE_REQUIRED", screen(self.candidate, r)["blockers"])

    def test_wrong_delivery_asset_or_tree_cannot_pass(self):
        for field, value in (("asset", "wrong.zip"), ("package_tree", "a" * 40),
                             ("asset_sha256", "bogus"), ("tag", "authored-latest")):
            r = copy.deepcopy(self.registry)
            r["records"][0]["delivery"][field] = value
            self.assertIn("G6_G8_EXACT_DELIVERY_REQUIRED", screen(self.candidate, r)["blockers"])

    def test_duplicate_acceptance_records_are_ambiguous(self):
        self.registry["records"].append(copy.deepcopy(self.registry["records"][0]))
        self.assertFalse(screen(self.candidate, self.registry)["recorded_reference_match"])

    def test_candidate_cannot_self_assert_approval(self):
        self.candidate["acceptance"] = self.registry["records"][0]["acceptance"]
        with self.assertRaises(IntakeRefusal):
            screen(self.candidate, self.registry)

    def test_invalid_member_paths_and_symlinks_are_refused(self):
        for path in ("../README.md", "/README.md", "x//README.md", "x/./README.md", "x\\README.md"):
            x = copy.deepcopy(self.candidate)
            x["members"][0]["path"] = path
            with self.assertRaises(IntakeRefusal):
                screen(x, self.registry)
        self.candidate["members"][0]["mode"] = "120000"
        with self.assertRaises(IntakeRefusal):
            screen(self.candidate, self.registry)

    def test_duplicate_members_are_refused(self):
        self.candidate["members"].append(copy.deepcopy(self.candidate["members"][0]))
        with self.assertRaises(IntakeRefusal):
            screen(self.candidate, self.registry)

    def test_member_order_is_not_semantic(self):
        before = screen(self.candidate, self.registry)
        self.candidate["members"].reverse()
        self.assertEqual(before, screen(self.candidate, self.registry))

    def test_snapshot_byte_checks_require_complete_exact_member_bytes(self):
        # Fictional local bytes, not a claim of verified public ZIP contents.
        x = copy.deepcopy(self.candidate)
        r = copy.deepcopy(self.registry)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for member in x["members"]:
                path = root / member["path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                raw = ("fixture:" + member["path"]).encode()
                path.write_bytes(raw)
                member["size"] = len(raw)
                member["blob"] = hashlib.sha1(
                    b"blob " + str(len(raw)).encode("ascii") + bytes(1) + raw).hexdigest()
            r["records"][0]["members"] = copy.deepcopy(x["members"])
            got = screen(x, r, root)
            self.assertTrue(got["candidate_bytes_verified"])
            self.assertFalse(got["snapshot_stability_authenticated"])
            self.assertFalse(got["snapshot_file_modes_verified"])
            self.assertFalse(got["compilation_authority"])
            path = root / "README.md"
            old = path.read_bytes()
            path.write_bytes(b"x" * len(old))
            with self.assertRaises(IntakeRefusal) as ctx:
                screen(x, r, root)
            self.assertEqual(ctx.exception.code, "SNAPSHOT_BLOB_MISMATCH")
            path.write_bytes(old)
            (root / "extra.txt").write_text("extra", encoding="utf-8")
            with self.assertRaises(IntakeRefusal) as ctx:
                screen(x, r, root)
            self.assertEqual(ctx.exception.code, "SNAPSHOT_EXTRA_MEMBER")
            (root / "extra.txt").unlink()
            path.unlink()
            with self.assertRaises(IntakeRefusal) as ctx:
                screen(x, r, root)
            self.assertEqual(ctx.exception.code, "SNAPSHOT_MISSING_MEMBER")

    def test_snapshot_blob_hash_matches_real_git_object_format(self):
        from scripts.skill_to_app_maturity import verify_snapshot_members
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "hello.txt").write_bytes(b"hello\n")
            # Independently obtained with git hash-object --stdin.
            verify_snapshot_members(root, {
                "hello.txt": ("100644", "ce013625030ba8dba906f756967f9e9ca394464a", 6)
            })

    def test_registry_pin_changes_require_explicit_new_selection(self):
        raw = REG.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        self.assertEqual(pinned_registry(REG, digest), self.registry)
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "changed.json"
            p.write_bytes(raw + b" ")
            with self.assertRaises(IntakeRefusal) as ctx:
                pinned_registry(p, digest)
            self.assertEqual(ctx.exception.code, "REGISTRY_MISMATCH")


if __name__ == "__main__":
    unittest.main()
