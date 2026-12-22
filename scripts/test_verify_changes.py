"""Routing invariants. No network or npm installation required."""
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import verify_changes as runner
else:
    import verify_changes as runner


class Routing(unittest.TestCase):
    def setUp(self):
        self.scripts = {
            "lint": "tsc --noEmit", "typecheck": "tsc --noEmit",
            "verify:a": "tsx --test a.test.ts b.test.ts",
            "verify:b": "tsx --test b.test.ts c.test.ts",
            "verify:serial": "tsx --test --test-concurrency=1 c.test.ts",
            "verify:sdk": "tsx --test sdk/contract.test.ts",
        }

    def test_test_file_intersection(self):
        result = runner.plan(self.scripts, ["b.test.ts"])
        self.assertEqual(result["scope"], "targeted")
        self.assertEqual(result["type_checks"], ["typecheck"])
        self.assertEqual(result["direct_references"], 4)
        self.assertEqual(result["direct_tests"], ["a.test.ts", "b.test.ts", "c.test.ts"])
        self.assertEqual(result["checks"], ["verify:a", "verify:b"])

    def test_full_for_opaque_sensitive_missing_or_mixed_paths(self):
        for paths in ([], ["c.test.ts"], ["sdk/contract.test.ts"], ["src/core.ts"],
                      ["package.json"], ["b.test.ts", "shared.json"]):
            with self.subTest(paths=paths):
                result = runner.plan(self.scripts, paths)
                self.assertEqual(result["scope"], "full")
                self.assertEqual(len(result["checks"]), 4)
                self.assertEqual(result["unmodified_scripts"], ["verify:serial"])
                self.assertTrue(result["profile_replay"])

    def test_preserve_hooks(self):
        self.scripts["preverify:a"] = "node setup.js"
        self.scripts["postlint"] = "node report.js"
        result = runner.plan(self.scripts, ["b.test.ts"])
        self.assertIn("verify:a", result["unmodified_scripts"])
        self.assertEqual(result["type_checks"], ["lint", "typecheck"])

    def test_distinct_typecheck_flags(self):
        self.scripts["lint"] += " --strict"
        self.assertEqual(runner.plan(self.scripts, [])["type_checks"], ["lint", "typecheck"])

    def test_profile_fast_and_full(self):
        paths = ["scripts/test_country_profile_sync.py"]
        fast = runner.plan(self.scripts, paths)
        self.assertTrue(fast["profile_tests"])
        self.assertFalse(fast["profile_replay"])
        self.assertEqual(fast["checks"], [])
        self.assertTrue(runner.plan(self.scripts, paths, True)["profile_replay"])
        for source in ("legacy/map_sample.py", "scripts/world_profiles_bridge.py"):
            result = runner.plan(self.scripts, [source])
            self.assertTrue(result["profile_replay"])
            self.assertEqual(result["checks"], [])

    def test_incomplete_consumer_run(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "contracts"
            path.mkdir()
            summary = {"schema": "world-profiles/consumer-verification-v1", "ok": True,
                       "snapshot_sha256": "pin", "checks": {"agid": {"regions": 250, "ok": True}}}
            (path / "summary.json").write_text(json.dumps(summary))
            with self.assertRaises(ValueError):
                runner.validate_replay(path.parent, "pin")

    def test_real_manifest_partition(self):
        scripts = json.loads((runner.ROOT / "package.json").read_bytes())["scripts"]
        result = runner.plan(scripts, [])
        declared = {k for k in scripts if k.startswith("verify:")}
        direct = {k for k in declared if runner.direct_tests(scripts, k)}
        self.assertEqual(declared - direct, set(result["unmodified_scripts"]))
        self.assertEqual(declared, set(result["checks"]))
        expected = {test for k in direct for test in runner.direct_tests(scripts, k)}
        self.assertCountEqual(result["direct_tests"], expected)


if __name__ == "__main__":
    unittest.main()
