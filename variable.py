#!/usr/bin/env python3
"""Build a mixed static/variable Beyond64K test font."""

import argparse
import logging
import os
from pathlib import Path

import build
import cjk_variable
import varclaudia
import weight_axes
from fontTools.ttLib import TTFont

WEIGHT = {"wght": (400, 400, 700)}
LINEAR = {-1: -1, 0: 0, 1: 1}


def parse_target(description):
    parser = argparse.ArgumentParser(description=description)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--cjk", action="store_true", help="Include CJK in Sans")
    group.add_argument("--serif", action="store_true", help="Build Serif including CJK")
    args = parser.parse_args()
    if args.serif:
        return "serif"
    return "sans" if args.cjk else "sans-no-cjk"


def family_name(target):
    family, _ = build.TARGETS[target]
    return f"Noto {family} Beyond64K Variable" + (" CJK" if target == "sans" else "")


def stem(target):
    return family_name(target).replace(" ", "")


def rebase(path, family):
    """Keep the default width and restrict weight to Regular through Bold."""
    dest = Path("regular") / (family + "-Variable.ttf")
    dest.parent.mkdir(exist_ok=True)
    with TTFont(path) as src:
        axes = src["fvar"].getAxes()
        location = "wght=400:400:700"
        if "wdth" in axes:
            location += ",wdth=drop"
        build.subset_variations(path, dest, location, "--notdef-outline")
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
    design, _ = build.TARGETS[target]
    if family.endswith("CJKjp"):
        return varclaudia.source(design)
    folder = Path("upstream/fonts") / family.removesuffix("UI")
    file = (
        family[:-2] + "-UI-VF.ttf" if family.endswith("UI") else family + "[wght].ttf"
    )
    vf = folder / "unhinted/slim-variable-ttf" / file
    if not vf.exists():
        if family in ("Noto" + design, "NotoNaskhArabic"):
            raise FileNotFoundError(f"Fetch {vf} with ./fetch.sh first")
        return None
    if family in ("NotoSerifDisplay", "NotoSerifMyanmar", "NotoSerifOriya"):
        return rebase(vf, family)
    return vf


def select_inputs(regular, target):
    """Match inputs by weight curve, keeping the two existing Sans selections."""
    selected = list(regular)
    tags = [None] * len(regular)
    curves = {}
    for i, path in enumerate(regular):
        family = Path(path).stem.removesuffix("-Regular")
        vf = candidate(family, target)
        if vf is None:
            continue
        with TTFont(vf) as f:
            if family.endswith("CJKjp"):
                cjk_variable.add_axes(f, curves, weight_axes.CJK_AXIS)
                tags[i] = weight_axes.CJK_AXIS
                selected[i] = str(vf)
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
        selected[i] = str(vf)
    if not tags[0] or (build.TARGETS[target][1] and weight_axes.CJK_AXIS not in curves):
        raise ValueError("Missing variable base font or CJK source")
    return selected, tags, curves


class WeightMerger(build.NotoMerger):
    def __init__(self, target, regular, tags, curves):
        super().__init__()
        self.regular = regular
        self.target = target
        self.tags = tags
        self.curves = curves
        self.spacing = None
        self.varc = None
        self.options.drop_tables = [t for t in build.DROP if t != "STAT"] + [
            "VORG",
            "VVAR",
            "MVAR",
            "prep",
            "gasp",
        ]

    def _preMerge(self, f):
        tag = self.tags[self.index]
        if tag == weight_axes.CJK_AXIS:
            self.varc = cjk_variable.take_varc(f, list(self.curves))
            self.spacing = weight_axes.ConditionalSpacing(
                f["GPOS"].table, list(self.curves).index(tag)
            )
        # Apply the static build's duplicate-glyph policy to the UI variants.
        f._merger__fontfile = self.regular[self.index]
        if tag and len(self.curves) > 1:
            weight_axes.project(f, tag, self.curves)
            if self.index == 0:
                weight_axes.share_weight(f, self.curves)
                self.axes = f["fvar"], f["avar"]
            else:
                f["fvar"], f["avar"] = self.axes
        super()._preMerge(f)

    def _postMerge(self, f):
        super()._postMerge(f)
        if self.varc is not None:
            f["VARC"] = self.varc
            self.spacing.restore(f["GPOS"].table)
        name = stem(self.target)
        for i in f["fvar"].instances:
            if i.postscriptNameID != 0xFFFF:
                suffix = f["name"].getDebugName(i.subfamilyNameID).replace(" ", "")
                f["name"].setName(name + "-" + suffix, i.postscriptNameID, 3, 1, 0x409)
        f["name"].setName(name, 25, 3, 1, 0x409)


if __name__ == "__main__":
    target = parse_target(__doc__)
    os.chdir(build.ROOT)
    os.environ.setdefault(
        "SOURCE_DATE_EPOCH", build.git("upstream", "log", "-1", "--format=%ct")
    )
    regular = Path(build.stem(target) + ".lst").read_text().splitlines()
    Path("logs").mkdir(exist_ok=True)
    name = stem(target)
    logging.basicConfig(filename=f"logs/{name}.log", filemode="w")
    selected, tags, curves = select_inputs(regular, target)
    Path(name + ".lst").write_text("\n".join(selected) + "\n")
    print(sum(bool(tag) for tag in tags), "variable inputs", flush=True)
    merger = WeightMerger(target, regular, tags, curves)
    font = merger.merge(selected)
    # Keep source composite bounds. Recalculating a transformed component's
    # xMin can move its origin relative to the left side bearing.
    font.recalcBBoxes = False
    print(build.save(merger, font, name, family_name(target), len(selected)))
