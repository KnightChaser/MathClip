"""Fetch and verify runtime resources during development or packaging."""

import argparse
import hashlib
import json
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"
LOCK = json.loads((ROOT / "vendor-lock.json").read_text("utf-8"))


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(url, target, expected):
    if target.is_file() and sha256(target) == expected.lower():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        download = Path(work) / "download"
        with urlopen(url, timeout=60) as source, download.open("wb") as dest:
            shutil.copyfileobj(source, dest)
        if sha256(download) != expected.lower():
            raise SystemExit(f"SHA-256 mismatch for {url}")
        download.replace(target)


def unpack_katex(archive):
    target = VENDOR / "katex"
    with tempfile.TemporaryDirectory(dir=VENDOR) as work:
        with tarfile.open(archive, "r:gz") as package:
            names = {
                "package/LICENSE",
                "package/dist/katex.min.js",
                "package/dist/katex.min.css",
            }
            for member in package.getmembers():
                name = member.name
                if not member.isfile() or (
                    name not in names and not name.startswith("package/dist/fonts/")
                ):
                    continue
                relative = name.removeprefix("package/").removeprefix("dist/")
                path = Path(work) / relative
                if not path.resolve().is_relative_to(Path(work).resolve()):
                    raise SystemExit("Unsafe KaTeX archive path")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(package.extractfile(member).read())
        shutil.copytree(work, target, dirs_exist_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    for name, checksum in LOCK["files"].items():
        file = VENDOR / "pix" / name
        if not args.verify_only:
            fetch(f"{LOCK['repository']}/{name}", file, checksum)
        if not file.is_file() or sha256(file) != checksum.lower():
            raise SystemExit(f"Missing or invalid model resource: {name}")
    for extra in LOCK.get("extra_files", []):
        name = extra["name"]
        checksum = extra["sha256"]
        file = VENDOR / "pix" / name
        if not args.verify_only:
            fetch(extra["url"], file, checksum)
        if not file.is_file() or sha256(file) != checksum.lower():
            raise SystemExit(f"Missing or invalid model resource: {name}")
    katex = LOCK["katex"]
    archive = VENDOR / "downloads" / f"katex-{katex['version']}.tgz"
    if not args.verify_only:
        fetch(katex["url"], archive, katex["sha256"])
    if not archive.is_file() or sha256(archive) != katex["sha256"]:
        raise SystemExit("Missing or invalid KaTeX archive.")
    # Reproduce extracted runtime assets from the verified archive before building.
    unpack_katex(archive)
    print("MathClip vendor resources verified.")


if __name__ == "__main__":
    main()
