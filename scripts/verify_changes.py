"""Plan checks for this checkout. Execution requires --run and an unused --out.

Only use reviewed local checkouts. Full verification includes the original
npm scripts, their external tool requirements and live-source checks.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
TEST = re.compile(r"tsx --test(?: [A-Za-z0-9_./~-]+\.test\.tsx?)+")
SENSITIVE = re.compile(r"id|sdk|privac|auth|permission|"
                       r"consent|access|contract|openapi|spec|security|token|schema|rights", re.I)
PROFILE = {
    "scripts/country_profile_sync.py", "scripts/country_profile_expand.py",
    "scripts/country_profile_deepen.py", "scripts/map_sample.py",
    "scripts/world_profiles_bridge.py", "scripts/test_country_profile_sync.py",
    "scripts/test_country_profile_expand.py", "scripts/test_world_profiles_bridge.py",
    "docs/world_profiles.md",
}


def git_changes(base):
    """Both paths of a rename matter. Include untracked files, exclude ignored files."""
    if not re.fullmatch("[0-9a-f]{40}", base):
        raise ValueError("--base requires a full commit SHA")
    names = set()
    for command in (["diff", "--no-renames", "--name-only", "-z", base, "--"],
                    ["ls-files", "--others", "--exclude-standard", "-z"]):
        data = subprocess.check_output(["git", *command], cwd=ROOT)
        names.update(path for path in data.decode().split("\0") if path)
    return sorted(names)


def direct_tests(scripts, key):
    cmd = scripts[key]
    if (not TEST.fullmatch(cmd) or "pre" + key in scripts or "post" + key in scripts):
        return []
    tests = cmd.split()[2:]
    return tests if all(not p.startswith(("/", "-")) and ".." not in p.split("/")
                        for p in tests) else []


def plan(scripts, paths, snapshot=False):
    """A union is valid only inside this run, using one local binary and one process."""
    verify = [key for key in scripts if key.startswith("verify:")]
    if not verify or not {"lint", "typecheck"} <= scripts.keys():
        raise ValueError("missing check definitions")
    tests = {k: direct_tests(scripts, k) for k in verify}
    selected = set()
    full, profiles, replay = not paths, snapshot, snapshot
    for path in paths:
        if path in PROFILE:
            profiles = True
            replay |= not (path.startswith("scripts/test_") or path.startswith("docs/"))
        elif path.startswith(("legacy/", "World-Profiles/")):
            profiles = replay = True
        else:
            # A known test-only edit can narrow checks. Production code, sensitive
            # surfaces, opaque invocations and uncatalogued tests stay conservative.
            owners = {k for k in verify if path in tests[k]}
            if (not owners or SENSITIVE.search(path)
                    or any(path in scripts[k] and not tests[k] for k in verify)):
                full = True
            selected.update(owners)
    if full:
        selected, profiles, replay = set(verify), True, True
    checks = [key for key in verify if key in selected]
    names = [test for key in checks for test in tests[key]]
    typed = ["lint", "typecheck"] if checks else []
    if (scripts["lint"] == scripts["typecheck"] == "tsc --noEmit"
            and not any(h + k in scripts for k in typed for h in ("pre", "post"))):
        typed = typed[-1:]
    return {
        "scope": "full" if full else "targeted", "profile_tests": profiles,
        "profile_replay": replay, "checks": checks, "type_checks": typed,
        "direct_tests": list(dict.fromkeys(names)), "direct_references": len(names),
        "unmodified_scripts": [k for k in checks if not tests[k]],
    }


def jobs(selection, args, out):
    py = [sys.executable, "-B"]
    if selection["profile_tests"]:
        yield "profile-unit", ROOT / "scripts", py + [
            "-m", "unittest", "test_country_profile_sync", "test_country_profile_expand",
            "test_world_profiles_bridge", "test_verify_changes"]
        if not args.repos:
            raise ValueError("--repos required for World-Profiles verification")
        wp = args.repos.resolve() / "World-Profiles"
        if selection["profile_replay"]:
            if not args.snapshot or not args.sha256:
                raise ValueError("profile replay requires --snapshot and --sha256")
            if (args.repos / "AGID-Global-Address-Infrastructure").resolve() != ROOT:
                raise ValueError("the selected AGID checkout must be this checkout")
            # verify_consumers includes the six approved mirror pins before export.
            cmd = py + [wp / "verify_consumers.py", "--repos", args.repos.resolve(),
                        "--snapshot", args.snapshot.resolve(), "--sha256", args.sha256,
                        "--only", "agid", "pcr", "--out", out / "contracts"]
            if args.maps:
                cmd.extend(["--maps", args.maps.resolve()])
            yield "profile-contracts", ROOT, cmd
        else:
            yield "profile-pins", ROOT, py + ["scripts/world_profiles_bridge.py", "verify",
                                                "--legacy", wp / "legacy"]
    for key in selection["type_checks"]:
        yield key, ROOT, ["npm", "run", key]
    if selection["direct_tests"]:
        # One invocation gives every shared test the same environment, runner,
        # working directory, dependency tree and arguments. No cross-run cache.
        yield "tsx-tests", ROOT, ["node", "--import", "tsx",
                                  "--test", *selection["direct_tests"]]
    for key in selection["unmodified_scripts"]:
        yield key, ROOT, ["npm", "run", key]


def validate_replay(out, pin):
    summary = json.loads((out / "contracts/summary.json").read_bytes())
    checks = summary["checks"]
    if (summary.get("schema") != "world-profiles/consumer-verification-v1"
            or summary.get("snapshot_sha256") != pin or summary.get("ok") is not True
            or set(checks) != {"agid", "pcr"}
            or any(check.get("regions") != 250 or check.get("ok") is not True
                   for check in checks.values())
            or set(checks["agid"]["canonical_sha256"]) != {"expanded.json", "supplement.json"}
            or set(checks["pcr"]["matching_sha256"]) != {"design", "evidence"}):
        raise ValueError("incomplete compatibility proof")
    return checks


def execute(args, selection):
    out = args.out.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    start = time.monotonic()
    report = {"schema": "agid/checks-v1", "ok": False, "plan": selection, "steps": []}
    try:
        files = ["package.json", "package-lock.json"]
        pins = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files}
        report["inputs"] = pins
        report["runner_sha256"] = sha256(Path(__file__).read_bytes()).hexdigest()
        if (ROOT / ".git").exists():
            report["commit"] = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        for number, (name, cwd, cmd) in enumerate(jobs(selection, args, out), 1):
            step = {"name": name, "ok": False}
            report["steps"].append(step)
            then = time.monotonic()
            with (out / f"{number}.log").open("wb") as log:
                done = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                                      stderr=subprocess.STDOUT, timeout=1800)
            step.update(exit_code=done.returncode, seconds=round(time.monotonic() - then, 4))
            if done.returncode:
                raise ValueError(f"{name} failed, see {number}.log")
            if name == "profile-contracts":
                step["checks"] = validate_replay(out, args.sha256)
                step["snapshot_sha256"] = args.sha256
            step["ok"] = True
        if any(sha256((ROOT / k).read_bytes()).hexdigest() != v for k, v in pins.items()):
            raise ValueError("package inputs changed during verification")
        report["ok"] = True
    except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        report["failure"] = str(exc)
        report["first_failure_seconds"] = round(time.monotonic() - start, 4)
    report["seconds"] = round(time.monotonic() - start, 4)
    (out / "summary.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n",
                                     encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--changed", nargs="+", help="complete list of repository-relative paths")
    source.add_argument("--base", help="full Git SHA to compare against this checkout")
    parser.add_argument("--run", action="store_true", help="execute the plan, stopping at first failure")
    for key in ("repos", "snapshot", "out", "maps"):
        parser.add_argument("--" + key, type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.run and not args.out:
        parser.error("--run requires --out NEW_PRIVATE_DIR")
    try:
        scripts = json.loads((ROOT / "package.json").read_bytes())["scripts"]
        paths = git_changes(args.base) if args.base else args.changed or []
        selection = plan(scripts, paths, bool(args.snapshot or args.sha256 or args.maps))
        if not args.run:
            print(json.dumps(selection, sort_keys=True))
            return 0
        report = execute(args, selection)
        print(json.dumps({key: value for key, value in report.items() if key != "plan"}))
        return int(not report["ok"])
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
