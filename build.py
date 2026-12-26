#!/usr/bin/env python3
"""Build static Beyond64K fonts from the sparse checkouts made by fetch.sh."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import logging
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
FT = Path(os.environ.get("FONTTOOLS", Path.home() / "fonttools"))
HB = Path(os.environ.get("HB_BIN", Path.home() / "harfbuzz/build/util"))
sys.path.insert(0, str(FT / "Lib"))

import fontTools
from fontTools.merge import Merger, Options
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otBase import OverflowErrorRecord

# Both Sans builds share the same glyph order up to the CJK glyphs.
TARGETS = {
    "sans": ("Sans", True),
    "serif": ("Serif", True),
    "sans-no-cjk": ("Sans", False),
}
DROP = ["vhea", "vmtx", "VHEA", "VMTX", "MATH", "STAT", "meta"]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def tool(name):
    return HB / name if (HB / name).is_file() else name


def family_name(target):
    family, cjk = TARGETS[target]
    return f"Noto {family} Beyond64K" + ("" if cjk else " No CJK")


def stem(target):
    return family_name(target).replace(" ", "") + "-Regular"


def subset_variations(vf, dest, location, *options):
    # Use all glyphs, including the non-default regional variants.
    subprocess.run(
        [
            tool("hb-subset"),
            vf,
            "--gids=*",
            "--unicodes=*",
            "--layout-features=*",
            "--name-IDs=*",
            f"--variations={location}",
            "--no-hinting",
            *options,
            "-o",
            dest,
        ],
        check=True,
    )


def cjk_otf(family):
    return Path("cjk") / family / "OTF/Japanese" / f"Noto{family}CJKjp-Regular.otf"


def cjk_regular(family):
    name = f"Noto{family}CJKjp"
    root = Path("cjk") / family
    vf = root / "Variable/TTF" / (name + "-VF.ttf")
    otf = cjk_otf(family)
    dest = Path("regular") / (name + "-Regular.ttf")
    subset_variations(vf, dest, "wght=400")
    with TTFont(dest) as static, TTFont(otf) as reference, TTFont(vf) as source:
        if not (
            static["maxp"].numGlyphs == source["maxp"].numGlyphs
            and static.getBestCmap().keys() == source.getBestCmap().keys()
        ):
            raise ValueError(f"{name} lost coverage during instancing")
        # hb-subset retains Thin/ExtraLight names from the default master.
        static["name"] = reference["name"]
        static["OS/2"].fsSelection = reference["OS/2"].fsSelection
        if "STAT" in static:
            del static["STAT"]
        static.save(dest)
    return dest


def use_cjk_outlines(font, family):
    """Fit the Regular CFF outlines into GLYF, keeping the TTF layout and advances."""

    def cmap_gids(f):
        return {cp: f.getGlyphID(name) for cp, name in f.getBestCmap().items()}

    with TTFont(cjk_otf(family)) as source:
        if (
            source["head"].unitsPerEm != font["head"].unitsPerEm
            or len(source.getGlyphOrder()) != len(font.getGlyphOrder())
            or cmap_gids(source) != cmap_gids(font)
        ):
            raise ValueError(f"Incompatible Noto {family} CJK Regular OTF and TTF")
        outlines = source.getGlyphSet()
        glyf = font["GLYF"]
        metrics = font["HMTX"].metrics
        for cid, name in zip(source.getGlyphOrder(), font.getGlyphOrder(), strict=True):
            pen = TTGlyphPen(None)
            # Reverse CFF winding and keep cubics that need multiple quadratics.
            fit = Cu2QuPen(pen, max_err=1.0, all_quadratic=False)
            outlines[cid].draw(ReverseContourPen(fit))
            glyph = pen.glyph(dropImpliedOnCurves=True)
            glyf[name] = glyph
            if glyph.numberOfContours:
                glyph.recalcBounds(glyf)
                metrics[name] = (metrics[name][0], glyph.xMin)


def prepare():
    regular = Path("regular")
    regular.mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    files = sorted(
        Path("upstream/fonts").glob("*/unhinted/ttf/*-Regular.ttf"),
        key=lambda p: p.name,
    )
    families = {"Sans": [], "Serif": []}
    for path in files:
        for family, inputs in families.items():
            if not path.name.startswith("Noto" + family) or path.name.endswith(
                "Test-Regular.ttf"
            ):
                continue
            with TTFont(path) as f:
                if f["head"].unitsPerEm != 1000:
                    print(
                        f"Scaling {path.name} from {f['head'].unitsPerEm} to 1000 UPEM"
                    )
                    scale_upem(f, 1000)
                    path = regular / path.name
                    f.save(path)
            inputs.append(path)
    for target, (family, include_cjk) in TARGETS.items():
        inputs = list(families[family])
        if not inputs or inputs[0].name != f"Noto{family}-Regular.ttf":
            raise ValueError(f"Missing base Noto {family} Regular")
        if include_cjk:
            inputs.append(cjk_regular(family))
        if family == "Serif":
            # Keep existing glyph IDs stable and exercise Arabic shaping above 64K.
            inputs.append(
                Path("upstream/fonts/NotoNaskhArabic/unhinted/ttf")
                / "NotoNaskhArabic-Regular.ttf"
            )
        Path(stem(target) + ".lst").write_text("".join(f"{p}\n" for p in inputs))
    print(f"Found {len(files)} upstream Regular TTFs", flush=True)
    with open("sources.txt", "w") as out:
        for repo in ("upstream", "cjk"):
            print(
                git(repo, "remote", "get-url", "origin"),
                git(repo, "rev-parse", "HEAD"),
                file=out,
            )
        print("FontTools", fontTools.__version__, file=out)
        if (FT / ".git").exists():
            revision, tree, *parents = git(FT, "log", "-1", "--format=%H %T %P").split()
            if len(parents) == 2:
                # A local merge commit varies by builder. Record its inputs
                # and the resulting tree so the checkout can be reproduced.
                revision = f"{parents[0]} + {parents[1]} (tree {tree})"
            if git(FT, "diff", "HEAD", "--name-only", "--", "Lib/fontTools/merge"):
                revision += " (local merger changes)"
            print("FontTools revision", revision, file=out)
        print(
            subprocess.check_output(
                [tool("hb-subset"), "--version"], text=True
            ).splitlines()[0],
            file=out,
        )
        print("SOURCE_DATE_EPOCH", os.environ["SOURCE_DATE_EPOCH"], file=out)


class NotoMerger(Merger):
    """Retain all glyphs but keep secondary designs from taking over a script."""

    def __init__(self):
        super().__init__(Options(drop_tables=DROP, script_metrics=True))
        self.copyrights = {}
        self.index = 0

    def _preMerge(self, font):
        family = Path(font._merger__fontfile).stem.removesuffix("-Regular")
        # The merger has promoted glyf to GLYF, which can store cubic segments.
        if family.endswith("CJKjp") and "fvar" not in font:
            use_cjk_outlines(font, family.removeprefix("Noto").removesuffix("CJKjp"))
        self.copyrights[font["name"].getDebugName(0)] = None
        # e.g. Mono, Display and CJK also claim Latin, Greek and Cyrillic.
        if self.index:
            for tag in ("GSUB", "GPOS"):
                if tag in font:
                    scripts = font[tag].table.ScriptList
                    scripts.ScriptRecord = [
                        r
                        for r in scripts.ScriptRecord
                        if r.ScriptTag not in {"latn", "grek", "cyrl"}
                    ]
                    scripts.ScriptCount = len(scripts.ScriptRecord)
        if family == "NotoSerifHentaigana":
            # Hentaigana's kana compositions live in DFLT. Once CJK supplies
            # an explicit kana script, shaping no longer falls back to DFLT.
            scripts = font["GSUB"].table.ScriptList
            if [r.ScriptTag for r in scripts.ScriptRecord] == ["DFLT"]:
                kana = deepcopy(scripts.ScriptRecord[0])
                kana.ScriptTag = "kana"
                scripts.ScriptRecord.append(kana)
                scripts.ScriptCount += 1
        # Do not synthesize locl for copies of primary designs. Siyaq Numbers
        # shares Arabic alef and digits, but must not replace them in Arabic.
        if (
            family.endswith(
                (
                    "UI",
                    "Unjoined",
                    "Looped",
                    "SyriacEastern",
                    "SyriacWestern",
                    "IndicSiyaqNumbers",
                )
            )
            or family.startswith("NotoSansTifinagh")
            and family != "NotoSansTifinagh"
        ):
            self.duplicateGlyphsPerFont[self.index].clear()
        self.index += 1
        super()._preMerge(font)


def build(target):
    name = stem(target)
    logging.basicConfig(filename=f"logs/{name}.log", filemode="w", force=True)
    inputs = Path(name + ".lst").read_text().splitlines()
    merger = NotoMerger()
    font = merger.merge(inputs)
    return save(merger, font, name, family_name(target), len(inputs))


def save(merger, font, name, family, input_count):
    if "MAXP" not in font or font["MAXP"].numGlyphs <= 65535:
        raise ValueError(
            "Expected Beyond64K output. Check the inputs and FontTools revision."
        )

    # Avoid many expensive retries in FontTools' pure Python offset packer.
    # Its overflow helper promotes every lookup from the indicated one on.
    for tag, extension in (("GSUB", 7), ("GPOS", 9)):
        for i, lookup in enumerate(font[tag].table.LookupList2.Lookup):
            if lookup.LookupType != extension:
                record = OverflowErrorRecord((tag, i, 0, None, None))
                otTables.fixLookupOverFlows(font, record)
                break

    revision = git("upstream", "rev-parse", "--short", "HEAD")
    font["head"].fontRevision = 1.0
    for key, value in {
        0: "\n".join(filter(None, merger.copyrights)),
        1: family,
        2: "Regular",
        3: f"1.000;{revision};{name}",
        4: family + " Regular",
        5: f"Version 1.000; experimental merge {revision}",
        6: name,
        10: (
            "Experimental Beyond64K merge of Noto variable and Regular fonts."
            if "fvar" in font
            else "Experimental Beyond64K merge of Noto Regular fonts."
        ),
    }.items():
        font["name"].setName(value, key, 3, 1, 0x409)

    temp = Path(name + ".tmp")
    font.save(temp)
    temp.replace(name + ".ttf")
    return f"{name}.ttf  {input_count} inputs  {font['MAXP'].numGlyphs:,} glyphs"


if __name__ == "__main__":
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only", choices=TARGETS, help="Build just one of the three outputs"
    )
    args = parser.parse_args()
    os.environ.setdefault(
        "SOURCE_DATE_EPOCH", git("upstream", "log", "-1", "--format=%ct")
    )
    prepare()
    targets = [args.only] if args.only else list(TARGETS)
    with ProcessPoolExecutor(max_workers=len(targets)) as pool:
        for result in pool.map(build, targets):
            print(result, flush=True)
