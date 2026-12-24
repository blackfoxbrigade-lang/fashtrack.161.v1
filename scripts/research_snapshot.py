"""Run python scripts/research_snapshot.py NEW_FOLDER on separate storage.
Verify later with python scripts/research_snapshot.py FOLDER --verify MANIFEST_SHA256.
Keep the printed fingerprint separately. Covers selected public research data only.
"""
import argparse
import hashlib
import json
import tempfile
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = "https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/data/"
FILES = ("documents.json", "network.json", "archive_coups.json", "archive_parties.json")


EXTRA = ("archive_liberties.json", "archive_registered.json", "archive_votingage.json", "archive_regime.json",
         "legislation.json", "leaders.json", "sources.json", "health.json", "countries.json", "events.json", "review_sample.json")


def selection(release):
    return FILES + tuple(name for name in EXTRA if "data/" + name in release["datasets"])


def fetch(name):
    with urllib.request.urlopen(ROOT + name, timeout=90) as response:
        return response.read()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(folder, expected, legacy=False):
    raw = (folder / "release.json").read_bytes()
    if digest(raw) != expected:
        raise ValueError("Wrong release fingerprint")
    release = json.loads(raw)
    if release["validation"]["status"] != "valid":
        raise ValueError("Unvalidated release")
    for name in (FILES if legacy else selection(release)):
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
        for name in selection(json.loads(manifest)):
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
    parser.add_argument("--legacy", action="store_true", help="Verify only the original four files in an older snapshot")
    args = parser.parse_args()
    if args.legacy and not args.verify:
        parser.error("--legacy requires --verify")
    if args.daily:
        if args.verify or not args.folder.is_dir():
            parser.error("Provide an existing archive root and omit --verify")
        args.folder = args.folder / datetime.now(UTC).date().isoformat()
    if args.verify:
        verify(args.folder, args.verify, args.legacy)
        print("Verified four legacy files" if args.legacy else "Verified selected public research files")
    else:
        print("Save this release fingerprint separately", capture(args.folder))
