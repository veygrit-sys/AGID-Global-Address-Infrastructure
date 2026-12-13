"""Build the 2026-12-13 marine registry ZIP from local or GitHub-hosted parts."""
import argparse
import hashlib
from pathlib import Path
import tempfile
from urllib.request import urlopen

EDITION = "2026-12-13"
ARCHIVE = "world_marine_registry_20261213.zip"
SHA256 = "1d5b34f021862b96e46cd260d3b95fd357946f452a8ba1c42408dff94132998c"
SIZE = 43118960
CHUNK_SIZE = 3 * 1024 * 1024
BASE_URL = (
    "https://raw.githubusercontent.com/veygrit-sys/AGID-Global-Address-Infrastructure/"
    "main/data/marine-registry/" + EDITION
)

def build(destination):
    parts = Path(__file__).resolve().parent / EDITION
    digest = hashlib.sha256()
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
            temporary = Path(output.name)
            for offset in range(0, SIZE, CHUNK_SIZE):
                name = f"registry.zip.part{1 + offset // CHUNK_SIZE:02d}"
                source = parts / name
                stream = source.open("rb") if source.is_file() else urlopen(f"{BASE_URL}/{name}", timeout=90)
                with stream:
                    payload = stream.read(CHUNK_SIZE + 1)
                if len(payload) != min(CHUNK_SIZE, SIZE - offset):
                    raise ValueError(f"{name}: unexpected byte count")
                output.write(payload)
                digest.update(payload)
        if digest.hexdigest() != SHA256:
            raise ValueError("SHA-256 mismatch")
        temporary.replace(destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=ARCHIVE, type=Path)
    destination = parser.parse_args().output.resolve()
    if destination.exists():
        if destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == SHA256:
            print(f"{destination} (SHA-256 verified)")
            return
        parser.exit(1, f"File already exists: {destination}\n")
    try:
        build(destination)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Archive could not be built: {exc}\n")
    print(f"{destination} (SHA-256 verified)")

if __name__ == "__main__":
    main()
