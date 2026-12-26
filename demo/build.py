#!/usr/bin/env python3
"""Stage a self-contained specimen from verified local or release fonts."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path, nargs="?", default=Path("."))
parser.add_argument("--output", type=Path, default=Path("_site"))
parser.add_argument("--tag", help="GitHub release tag, if building from a release")
args = parser.parse_args()

site = args.output
demo = Path(__file__).resolve().parent
fonts = json.loads((args.source / "verified.json").read_text())
# Earlier releases also included static fonts and builds without CJK.
fonts = [font for font in fonts if font.get("varc_glyphs")]
if len(fonts) != 2 or not all(font.get("variable_inputs") for font in fonts):
    raise ValueError("Expected variable Sans and Serif with VARC")
checksums = args.source / "WOFF2-SHA256SUMS"
web = None
if checksums.exists():
    web = {}
    for line in checksums.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name in web:
            raise ValueError(f"Duplicate checksum for {name}")
        web[name] = digest
for font in fonts:
    name = font["file"]
    if Path(name).name != name or not name.endswith(".ttf"):
        raise ValueError(f"Invalid font filename: {name}")
    if web is not None:
        if args.tag:
            font["ttf"] = {"file": name, "bytes": font["bytes"]}
        name = Path(name).with_suffix(".woff2").name
        if name not in web:
            raise ValueError(f"Missing checksum for {name}")
        font.update(
            file=name, sha256=web[name], bytes=(args.source / name).stat().st_size
        )
    with (args.source / name).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != font["sha256"]:
            raise ValueError(f"Checksum mismatch for {name}")
site.mkdir(parents=True, exist_ok=True)
for font in fonts:
    name = font["file"]
    shutil.copyfile(args.source / name, site / name)

shutil.copyfile(args.source / "OFL.txt", site / "OFL.txt")
for name in ("index.html", "specimen.css", "specimen.js"):
    shutil.copyfile(demo / name, site / name)
for name in ("Sans.png", "Serif.png"):
    shutil.copyfile(demo.parent / "proofs" / name, site / name)
# A script can also be loaded when opening the page directly from disk.
manifest = json.dumps({"tag": args.tag, "fonts": fonts}, indent=2)
(site / "fonts.js").write_text(f"const specimen = {manifest};\n")
print(f"Staged {len(fonts)} fonts in {site / 'index.html'}")
