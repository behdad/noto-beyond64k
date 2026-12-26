#!/usr/bin/env python3
"""Compress the verified TTFs in dist/ and check every decoded WOFF2 table."""

from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build import ROOT
from fontTools.ttLib import TTFont, woff2

DIST = ROOT / "dist"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_tables(source, web):
    with TTFont(source, lazy=True) as ttf, TTFont(web, lazy=True) as decoded:
        if decoded.flavor != "woff2" or ttf.keys() != decoded.keys():
            raise ValueError(f"{web.name} has the wrong format or table set")
        for tag in ttf.reader.keys():
            expected = ttf.reader[tag]
            actual = decoded.reader[tag]
            if tag == "head":
                # WOFF2 sets bit 11 (lossless transform) and updates the checksum.
                expected = bytearray(expected)
                expected[8:12] = actual[8:12]
                expected[16] |= 0x08
            if actual != expected:
                raise ValueError(f"{web.name} changed the {tag} table")


def compress(font):
    name = font["file"]
    if Path(name).name != name or not name.endswith(".ttf"):
        raise ValueError(f"Invalid filename: {name}")
    source = DIST / name
    if digest(source) != font["sha256"]:
        raise ValueError(f"{name} differs from verified.json")
    web = source.with_suffix(".woff2")
    with TemporaryDirectory(dir=DIST) as tmp:
        output = Path(tmp) / web.name
        # Beyond64K uses GLYF and LOCA. The WOFF2 glyf transform is for 16-bit fonts.
        woff2.compress(source, output, transform_tables=set())
        check_tables(source, output)
        output.replace(web)
    print(f"{web.name}  {web.stat().st_size / 2**20:.1f} MiB", flush=True)
    return f"{digest(web)}  {web.name}\n"


if __name__ == "__main__":
    fonts = json.loads((DIST / "verified.json").read_text())
    with ProcessPoolExecutor(max_workers=min(6, len(fonts))) as pool:
        checksums = list(pool.map(compress, fonts))
    (DIST / "WOFF2-SHA256SUMS").write_text("".join(checksums))
