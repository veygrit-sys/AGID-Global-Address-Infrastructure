"""Offline World-Profiles v1 adapter. No downloaded Python is imported or executed."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

SCRIPTS = Path(__file__).resolve().parent
# World-Profiles/legacy, initially migrated from AGID efa97e9a07715bbb35be4c5f4bbfe72b1b24fb89.
APPROVED = {
    "country_profile_sync.py": "3a2736f2ebe83bccde8a4c5ff01caab7775e0cee80d8dea201aa53e328dfbeea",
    "country_profile_expand.py": "77f8fe19811a557f3c3793251ef5954b664f206f994a29a8e4233b5cd72ebcc6",
    "country_profile_deepen.py": "f550ae6e29136f3b1e6a816116ab11e20a42136999d3aa91a7962a2838fd316a",
    "map_sample.py": "69588549598d3bcc0bc244a9c4acbb9c377afc28bbd5849f81d80330fada5c08",
    "test_country_profile_sync.py": "651aab1fc9b7271a47fd5a7a349ee25a6cffe3d4c0bf0cbac530507a5ca2a099",
    "test_country_profile_expand.py": "a214d41d0be6f924e1d7cb66ace3a0000d71902a4b8617c96f8150bd30268a82",
}
# When reviewing new pins, move the superseded hashes here to allow exact upgrades.
PREVIOUS = {}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mirror(legacy, scripts=SCRIPTS, apply=False):
    pending = {}
    for name, expected in APPROVED.items():
        src = legacy / name
        dst = scripts / name
        if src.is_symlink() or dst.is_symlink():
            raise ValueError("refusing symlink: " + name)
        data = src.read_bytes()
        if digest(data) != expected:
            raise ValueError("unapproved source: " + name)
        old = digest(dst.read_bytes()) if dst.exists() else None
        if old == expected:
            continue
        if old is not None and old != PREVIOUS.get(name):
            raise ValueError("unrecognized local changes: " + name)
        pending[dst] = data
    if not pending:
        return []
    if not apply:
        raise ValueError("mirror incomplete: " + ", ".join(p.name for p in pending))
    # Validate the whole set before touching any file. An interrupted sync is resumable.
    with tempfile.TemporaryDirectory(dir=scripts) as directory:
        for dst, data in pending.items():
            staged = Path(directory) / dst.name
            staged.write_bytes(data)
            if dst.exists():
                staged.chmod(dst.stat().st_mode & 0o777)
            os.replace(staged, dst)
    return [path.name for path in pending]


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def restore(snapshot):
    # Keep the original script importable by path and from the AGID repository root.
    if __package__:
        from .country_profile_sync import CODES
    else:
        from country_profile_sync import CODES
    rows = snapshot["profiles"]
    if snapshot["schema"] != "world-profiles/v1" or set(rows) != CODES:
        raise ValueError("invalid profile version or region set")
    if len({row["iso3"] for row in rows.values()}) != len(CODES):
        raise ValueError("duplicate region identity")
    for row in rows.values():
        if (not re.fullmatch(r"[A-Z]{3}", row["iso3"]) or
                row["iso3"] != row["fields"]["iso_alpha3"]["value"]):
            raise ValueError("region identity mismatch")
    docs = {}
    for name, schema in (("base", "country-stats-v0.2"),
                         ("supplement", "country-profile-supplement-v0.3")):
        metadata = snapshot["legacy"][name]
        if metadata["schema"] != schema or "profiles" in metadata:
            raise ValueError("unexpected legacy metadata")
        data = {cc: row["fields"] if name == "base" else row["extensions"]["supplement"]
                for cc, row in rows.items()}
        for record in data.values():
            if not isinstance(record, dict) or any(
                    not isinstance(field, dict) or not {"source", "year", "value"} <= field.keys()
                    for field in record.values()):
                raise ValueError("invalid legacy fields")
        coverage = collections.Counter(key for record in data.values() for key in record)
        if dict(coverage) != metadata["coverage"]:
            raise ValueError("coverage mismatch in " + name)
        docs[name] = dict(metadata, profiles=data)
    return docs["base"], docs["supplement"]


def export(snapshot, sha256, target):
    raw = snapshot.read_bytes()
    if digest(raw) != sha256:
        raise ValueError("snapshot hash mismatch")
    base, supplement = restore(json.loads(raw, object_pairs_hook=unique_object))
    # Match both legacy encoders exactly (spaces and final newline differ).
    fmt = dict(ensure_ascii=False, sort_keys=True, allow_nan=False)
    files = {
        "expanded.json": (json.dumps(base, separators=(",", ":"), **fmt) + "\n").encode(),
        "supplement.json": json.dumps(supplement, **fmt).encode(),
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        bundle = Path(temp) / "bundle"
        bundle.mkdir(mode=0o700)
        for name, data in files.items():
            (bundle / name).write_bytes(data)
        bundle.rename(target)
    return {name: digest(data) for name, data in files.items()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for operation in ("verify", "sync"):
        commands.add_parser(operation).add_argument("--legacy", type=Path, required=True)
    parser = commands.add_parser("export")
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", required=True, type=Path, help="new private directory")
    args = cli.parse_args()
    try:
        if args.command == "export":
            result = export(args.snapshot, args.sha256, args.out)
        else:
            result = {"approved": len(APPROVED),
                      "changed": mirror(args.legacy, apply=args.command == "sync")}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
