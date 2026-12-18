"""Run synthetic research checks from a checkout, without using a network or live keys."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--media", action="store_true", help="Include the QR and NDEF experiment")
    args = parser.parse_args()
    node = ["node", "--import", "tsx"]
    commands = [
        node + ["--test", "src/lib/agidSecureShare.test.ts"],
        node + [str(HERE / "keys" / "verify.cjs")],
        [sys.executable, "-B", str(HERE / "state" / "verify.py")],
        node + [str(HERE / "bridge" / "verify.cjs")],
        node + [str(HERE / "pq" / "verify.cjs")],
    ]
    if args.media:
        commands.append(node + [str(HERE.parent / "agid-s-transport" / "verify.cjs")])
    for cmd in commands:
        subprocess.run(cmd, check=True, cwd=ROOT, env={**os.environ, "PYTHON": sys.executable})


if __name__ == "__main__":
    main()
