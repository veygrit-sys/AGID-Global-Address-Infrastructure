"""Offline regression tests for the profile mirror and legacy wire formats."""
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import world_profiles_bridge as bridge
    from .country_profile_sync import CODES
else:
    import world_profiles_bridge as bridge
    from country_profile_sync import CODES


def fixture():
    rows = {}
    for cc in CODES:
        item = {"value": cc + "A", "source": "test", "year": None}
        rows[cc] = {"iso3": item["value"], "fields": {"iso_alpha3": item},
                    "extensions": {"supplement": {}}}
    rows["JP"]["extensions"]["supplement"]["n"] = {
        "value": 0, "year": 2026, "source": "test", "status": "observed"}
    return {
        "schema": "world-profiles/v1", "profiles": rows,
        "legacy": {
            "base": {"schema": "country-stats-v0.2", "coverage": {"iso_alpha3": 250}},
            "supplement": {"schema": "country-profile-supplement-v0.3",
                           "coverage": {"n": 1}, "postal_panel": {"JP": {"2024": {}}}},
        },
    }


class WorldProfilesBridge(unittest.TestCase):
    def test_export_wire_format_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "snapshot.json"
            target = Path(folder) / "v2"
            raw = json.dumps(fixture()).encode()
            snapshot.write_bytes(raw)
            digest = bridge.digest(raw)
            with self.assertRaises(ValueError):
                bridge.export(snapshot, "invalid", target)
            self.assertFalse(target.exists())
            hashes = bridge.export(snapshot, digest, target)
            for name, checksum in hashes.items():
                self.assertEqual(bridge.digest((target / name).read_bytes()), checksum)
            base = (target / "expanded.json").read_bytes()
            supplement = (target / "supplement.json").read_bytes()
            self.assertTrue(base.endswith(b"\n"))
            self.assertNotIn(b": ", base)
            self.assertFalse(supplement.endswith(b"\n"))
            self.assertIn(b": ", supplement)
            self.assertEqual(json.loads(supplement)["profiles"]["JP"]["n"]["value"], 0)
            self.assertEqual(json.loads(supplement)["profiles"]["US"], {})
            self.assertIn("JP", json.loads(supplement)["postal_panel"])
            with self.assertRaises(FileExistsError):
                bridge.export(snapshot, digest, target)

    def test_version_identity_and_scope(self):
        for change in (lambda s: s.update(schema="unknown"),
                       lambda s: s["profiles"].pop("XK"),
                       lambda s: s["profiles"]["JP"].update(iso3="XXX"),
                       lambda s: s["legacy"]["base"].update(profiles={}),
                       lambda s: s["legacy"]["supplement"].update(coverage={})):
            data = fixture()
            change(data)
            with self.assertRaises(ValueError):
                bridge.restore(data)

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            json.loads('{"JP":true,"JP":false}', object_pairs_hook=bridge.unique_object)

    def test_only_reviewed_mirror(self):
        with tempfile.TemporaryDirectory() as folder:
            dst = Path(folder)
            with self.assertRaises(ValueError):
                bridge.mirror(bridge.SCRIPTS, dst)
            self.assertEqual(set(bridge.mirror(bridge.SCRIPTS, dst, True)), set(bridge.APPROVED))
            self.assertEqual(bridge.mirror(bridge.SCRIPTS, dst), [])
            first, *_, last = bridge.APPROVED
            (dst / first).unlink()
            (dst / last).write_bytes(b"local edit")
            with self.assertRaises(ValueError):
                bridge.mirror(bridge.SCRIPTS, dst, True)
            self.assertFalse((dst / first).exists())
            self.assertEqual((dst / last).read_bytes(), b"local edit")
            (dst / first).write_bytes((bridge.SCRIPTS / first).read_bytes())
            with self.assertRaises(ValueError):
                bridge.mirror(dst, bridge.SCRIPTS)


if __name__ == "__main__":
    unittest.main()
