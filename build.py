#!/usr/bin/env python3
"""Build Noto Beyond64K variable fonts with CJK from the inputs fetched by fetch.sh."""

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
import cjk_variable
import varclaudia
import weight_axes
from fontTools.merge import Merger, Options
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otBase import OverflowErrorRecord

TARGETS = {"sans": "Sans", "serif": "Serif"}
WEIGHT = {"wght": (400, 400, 700)}
LINEAR = {-1: -1, 0: 0, 1: 1}


# Alternatives to other inputs that nevertheless add a few characters, and Math,
# whose larger sizes need the MATH table.
EXCLUDED = {
    "NotoSansLaoLooped",
    "NotoSansMath",
    "NotoSansMono",
    "NotoSansSyriacWestern",
}

DROP = [
    "vhea",
    "vmtx",
    "VHEA",
    "VMTX",
    "MATH",
    "meta",
    "VORG",
    "VVAR",
    "MVAR",
    "prep",
    "gasp",
]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def tool(name):
    return HB / name if (HB / name).is_file() else name


def family_name(target):
    return f"Noto {TARGETS[target]} Beyond64K"


def stem(target):
    return family_name(target).replace(" ", "")


def source_name(path):
    """Recover the Noto family name from any of the input file conventions."""
    name = Path(path).stem
    if name.endswith("-UI-VF"):
        return name.removesuffix("-UI-VF") + "UI"
    for suffix in ("-Regular", "[wght]", "-Variable", "-VARClaudia-VF"):
        if name.endswith(suffix):
            return name.removesuffix(suffix)
    raise ValueError(f"Unrecognized Noto input: {path}")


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


def drop_unreachable(path, kept):
    """Keep the glyphs that text can reach through cmap, layout and VARC.

    Secondary fonts repeat characters that an earlier font already has. List the
    remaining glyphs by their IDs before this step, for verify.py.
    """

    def subset(src):
        # hb-subset maps its input into memory, so don't write over it.
        dest = src.with_suffix(".subset.tmp")
        subprocess.run(
            [
                tool("hb-subset"),
                src,
                "--unicodes=*",
                "--layout-features=*",
                "--layout-scripts=*",
                "--name-IDs=*",
                "--name-languages=*",
                "--notdef-outline",
                "--drop-tables=",
                "-o",
                dest,
            ],
            check=True,
        )
        dest.replace(src)

    # hb-subset doesn't say which glyphs it kept. Number them in the metrics of
    # a copy, which don't affect the choice, and read the numbers back.
    numbered = path.with_suffix(".numbered.tmp")
    with TTFont(path, lazy=True, recalcBBoxes=False) as f:
        f["HMTX"].metrics = {
            name: divmod(i, 0x8000) for i, name in enumerate(f.getGlyphOrder())
        }
        f.save(numbered)
    subset(numbered)
    with TTFont(numbered, lazy=True) as f:
        metrics = f["HMTX"].metrics
        ids = [metrics[name] for name in f.getGlyphOrder()]
    numbered.unlink()
    kept.write_text("".join(f"{high * 0x8000 + low}\n" for high, low in ids))
    subset(path)
    return len(ids)


def prepare(family):
    """Use the Regular sources to establish which families to include and in what order."""
    regular = Path("regular")
    files = sorted(
        Path("upstream/fonts").glob(
            f"Noto{family}*/unhinted/ttf/Noto{family}*-Regular.ttf"
        ),
        key=lambda p: p.name,
    )
    if not files or files[0].name != f"Noto{family}-Regular.ttf":
        raise ValueError(f"Missing base Noto {family} Regular")
    inputs = []
    covered = set()
    for path in files:
        if path.name.endswith("Test-Regular.ttf") or source_name(path) in EXCLUDED:
            continue
        with TTFont(path) as f:
            # The first input with a character supplies its glyph. Skip Display,
            # UI and other alternatives to a design that is already in the font.
            characters = f.getBestCmap().keys()
            if characters <= covered:
                print(f"Skipping {path.name}, which adds no characters")
                continue
            covered |= characters
            if f["head"].unitsPerEm != 1000:
                print(f"Scaling {path.name} from {f['head'].unitsPerEm} to 1000 UPEM")
                scale_upem(f, 1000)
                path = regular / path.name
                f.save(path)
        inputs.append(path)
    inputs.append(varclaudia.source(family))
    if family == "Serif":
        # Keep the Arabic glyphs above the 16-bit boundary.
        inputs.append(
            Path(
                "upstream/fonts/NotoNaskhArabic/unhinted/ttf/NotoNaskhArabic-Regular.ttf"
            )
        )
    return inputs


def write_sources():
    with open("sources.txt", "w") as out:
        print(
            git("upstream", "remote", "get-url", "origin"),
            git("upstream", "rev-parse", "HEAD"),
            file=out,
        )
        print(f"{varclaudia.URL}/tag/{varclaudia.RELEASE}", file=out)
        print("FontTools", fontTools.__version__, file=out)
        if (FT / ".git").exists():
            revision = git(FT, "rev-parse", "HEAD")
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


def rebase(path, family):
    """Keep the default width and restrict weight to Regular through Bold."""
    dest = Path("regular") / (family + "-Variable.ttf")
    dest.parent.mkdir(exist_ok=True)
    with TTFont(path) as src:
        axes = src["fvar"].getAxes()
        location = "wght=400:400:700"
        if "wdth" in axes:
            location += ",wdth=drop"
        subset_variations(path, dest, location, "--notdef-outline")
        with TTFont(dest) as f:
            if f["fvar"].getAxes() != WEIGHT:
                raise ValueError(f"Unexpected weight range after rebasing {path}")
            if (
                f["maxp"].numGlyphs != src["maxp"].numGlyphs
                or f.getBestCmap().keys() != src.getBestCmap().keys()
            ):
                raise ValueError(f"Coverage changed while rebasing {path}")
    return dest


def candidate(family, target):
    design = TARGETS[target]
    folder = Path("upstream/fonts") / family.removesuffix("UI")
    file = (
        family[:-2] + "-UI-VF.ttf" if family.endswith("UI") else family + "[wght].ttf"
    )
    vf = folder / "unhinted/slim-variable-ttf" / file
    if not vf.exists():
        if family in ("Noto" + design, "NotoNaskhArabic"):
            raise FileNotFoundError(f"Fetch {vf} with ./fetch.sh first")
        return None
    if family in ("NotoSerifMyanmar", "NotoSerifOriya"):
        return rebase(vf, family)
    return vf


def select_inputs(regular, target):
    """Use variable sources when their weight curves can be shared."""
    selected = list(regular)
    tags = [None] * len(regular)
    curves = {}
    for i, path in enumerate(regular):
        family = source_name(path)
        vf = path if family.endswith("CJKjp") else candidate(family, target)
        if vf is None:
            continue
        with TTFont(vf) as f:
            if family.endswith("CJKjp"):
                cjk_variable.add_axes(f, curves, weight_axes.CJK_AXIS)
                tags[i] = weight_axes.CJK_AXIS
                selected[i] = vf
                continue
            if (
                f["fvar"].getAxes() != WEIGHT
                or "avar" in f
                and f["avar"].majorVersion != 1
                or any(
                    tag in f and getattr(f[tag].table, "FeatureVariations", None)
                    for tag in ("GSUB", "GPOS")
                )
            ):
                continue
            curve = f["avar"].segments["wght"] if "avar" in f else LINEAR
        if not i:
            curves["wght"] = curve
        tag = next((t for t, mapping in curves.items() if mapping == curve), None)
        if not tag:
            if target != "serif":
                continue
            tag = f"WGT{len(curves)}"
        curves[tag] = curve
        tags[i] = tag
        selected[i] = vf
    if not tags[0] or weight_axes.CJK_AXIS not in curves:
        raise ValueError("Missing variable base font or CJK source")
    return selected, tags, curves


class NotoMerger(Merger):
    """Keep each script’s primary design and share weight across sources."""

    def __init__(self, target, tags, curves):
        super().__init__(Options(drop_tables=DROP))
        self.copyrights = {}
        self.index = 0
        self.target = target
        self.tags = tags
        self.curves = curves

    def _preMerge(self, font):
        family = source_name(font._merger__fontfile)
        tag = self.tags[self.index]
        if tag == weight_axes.CJK_AXIS:
            self.varc = cjk_variable.take_varc(font, list(self.curves))
            self.spacing = weight_axes.ConditionalSpacing(
                font["GPOS"].table, list(self.curves).index(tag)
            )
        if tag:
            weight_axes.project(font, tag, self.curves)
            if self.index == 0:
                weight_axes.share_weight(font, self.curves)
                self.axes = font["fvar"], font["avar"]
            else:
                font["fvar"], font["avar"] = self.axes
        self.copyrights[font["name"].getDebugName(0)] = None
        # e.g. CJK also claims Latin, Greek and Cyrillic.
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

    def _postMerge(self, f):
        super()._postMerge(f)
        f["VARC"] = self.varc
        self.spacing.restore(f["GPOS"].table)
        name = stem(self.target)
        for i in f["fvar"].instances:
            if i.postscriptNameID != 0xFFFF:
                suffix = f["name"].getDebugName(i.subfamilyNameID).replace(" ", "")
                f["name"].setName(name + "-" + suffix, i.postscriptNameID, 3, 1, 0x409)
        f["name"].setName(name, 25, 3, 1, 0x409)


def build(target):
    name = stem(target)
    logging.basicConfig(filename=f"logs/{name}.log", filemode="w", force=True)
    inputs, tags, curves = select_inputs(prepare(TARGETS[target]), target)
    Path(name + ".lst").write_text("".join(f"{p}\n" for p in inputs))
    merger = NotoMerger(target, tags, curves)
    font = merger.merge([str(p) for p in inputs])
    # Preserve the source bounds and the origin relative to the left bearing.
    font.recalcBBoxes = False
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
        10: "Experimental Beyond64K merge of Noto variable and Regular fonts.",
    }.items():
        font["name"].setName(value, key, 3, 1, 0x409)

    temp = Path(name + ".tmp")
    font.save(temp)
    count = drop_unreachable(temp, Path("logs", name + ".gids"))
    temp.replace(name + ".ttf")
    merged = font["MAXP"].numGlyphs
    return f"{name}.ttf  {input_count} inputs  {count:,} of {merged:,} glyphs"


if __name__ == "__main__":
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=TARGETS, help="Build only one family")
    args = parser.parse_args()
    os.environ.setdefault(
        "SOURCE_DATE_EPOCH", git("upstream", "log", "-1", "--format=%ct")
    )
    Path("regular").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    write_sources()
    targets = [args.only] if args.only else list(TARGETS)
    with ProcessPoolExecutor(max_workers=len(targets)) as pool:
        for result in pool.map(build, targets):
            print(result, flush=True)
