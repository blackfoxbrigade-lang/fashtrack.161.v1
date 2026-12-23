"""Run python scripts/research_snapshot.py NEW_FOLDER on separate storage.
Verify later with python scripts/research_snapshot.py FOLDER --verify MANIFEST_SHA256.
Keep the printed fingerprint separately. Covers selected public research data only.
"""
import argparse
import hashlib
from datetime import datetime, timezone
import json
import tempfile
import urllib.request
from pathlib import Path

ROOT = "https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/data/"
FILES = ("documents.json", "network.json", "archive_coups.json", "archive_parties.json")


def fetch(name):
    with urllib.request.urlopen(ROOT + name, timeout=90) as response:
        return response.read()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(folder, expected):
    raw = (folder / "release.json").read_bytes()
    if digest(raw) != expected:
        raise ValueError("Wrong release fingerprint")
    release = json.loads(raw)
    if release["validation"]["status"] != "valid":
        raise ValueError("Unvalidated release")
    for name in FILES:
        data = (folder / name).read_bytes()
        if digest(data) != release["datasets"]["data/" + name]["sha256"]:
            raise ValueError("Mismatch in " + name)
        json.loads(data)


def capture(folder, read=fetch):
    if folder.exists():
        raise FileExistsError(folder)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        path = Path(tmp)
        manifest = read("release.json")
        (path / "release.json").write_bytes(manifest)
        for name in FILES:
            (path / name).write_bytes(read(name))
        fingerprint = digest(manifest)
        verify(path, fingerprint)
        path.rename(folder)
        return fingerprint


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--verify")
    parser.add_argument("--daily", action="store_true", help="Use an existing archive root with UTC day folders")
    args = parser.parse_args()
    if args.daily:
        if args.verify or not args.folder.is_dir():
            parser.error("Provide an existing archive root and omit --verify")
        args.folder = args.folder / datetime.now(timezone.utc).date().isoformat()
    if args.verify:
        verify(args.folder, args.verify)
        print("Verified", *FILES)
    else:
        print("Save this release fingerprint separately", capture(args.folder))
