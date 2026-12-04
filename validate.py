"""Check registry metadata or verify a submitted release ZIP without network access."""
import argparse
import base64
import hashlib
import json
import re
import struct
from pathlib import Path
from zipfile import ZipFile

DIGEST = re.compile("[0-9a-f]{64}")
IDENTIFIER = re.compile("[a-z0-9][a-z0-9.-]{0,63}")
REPO = re.compile("[a-zA-Z0-9-]{1,39}/[a-zA-Z0-9_.+-]{1,100}")
TAG = re.compile("[a-zA-Z0-9_.+-]{1,96}")
STABLE = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")
LIMIT = 1024 * 1024


def verify_catalog(path):
    data = path.read_bytes()
    if len(data) > 256 * 1024:
        raise ValueError("directory exceeds 256 KiB")
    catalog = json.loads(data)
    if set(catalog) != {"pluginApi", "plugins"} or catalog["pluginApi"] != 1:
        raise ValueError("unsupported registry format")
    entries = catalog["plugins"]
    if not isinstance(entries, list) or len(entries) > 200:
        raise ValueError("invalid plugin list")
    ids = set()
    for e in entries:
        required = {"id", "name", "repo", "version", "digest", "tag"}
        optional = {"description", "category", "reviewedHidDigests", "iconPng"}
        if not required <= e.keys() <= required | optional:
            raise ValueError("unexpected or missing registry field")
        for key, pattern in [("id", IDENTIFIER), ("repo", REPO), ("tag", TAG), ("version", STABLE), ("digest", DIGEST)]:
            if not pattern.fullmatch(e[key]):
                raise ValueError(f"invalid {key} in {e['id']}")
        if e["tag"] in [".", ".."] or e["repo"].split("/")[1] in [".", ".."] or e["id"] in ids:
            raise ValueError(f"invalid or duplicate entry {e['id']}")
        ids.add(e["id"])
        for key, limit in [("name", 72), ("description", 300), ("category", 24)]:
            if key in e and (not e[key].strip() or len(e[key]) > limit or not e[key].isprintable()):
                raise ValueError(f"invalid {key} in {e['id']}")
        pins = e.get("reviewedHidDigests", [])
        if not isinstance(pins, list) or len(pins) > 32 or not all(DIGEST.fullmatch(p) for p in pins):
            raise ValueError("invalid reviewed HID digest")
        if "iconPng" in e:
            image = base64.b64decode(e["iconPng"], validate=True)
            if len(e["iconPng"]) > 22000 or image[:8] != b"\x89PNG\r\n\x1a\n" or not all(1 <= n <= 256 for n in struct.unpack(">II", image[16:24])):
                raise ValueError("invalid icon")
    return entries


def verify_release(entries, path):
    if path.stat().st_size > 5 * LIMIT:
        raise ValueError("package exceeds 5 MiB")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with ZipFile(path) as z:
        info = z.getinfo("manifest.json")
        if info.file_size > LIMIT:
            raise ValueError("oversized manifest")
        manifest = json.loads(z.read(info))
    if not any(e["digest"] == digest and e["id"] == manifest["id"] and e["version"] == manifest["version"] for e in entries):
        raise ValueError("release does not match any reviewed entry")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    entries = verify_catalog(Path(__file__).with_name("registry-v1.json"))
    if args.archive:
        verify_release(entries, args.archive)
    print(f"{len(entries)} valid entries")
