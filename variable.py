#!/usr/bin/env python3
"""Build a mixed static/variable Beyond64K Sans test font."""

import argparse
import logging
import os
from pathlib import Path

import build
import cjk_weight
from fontTools.ttLib import TTFont

FAMILY = "Noto Sans Beyond64K Variable"


def stem(cjk):
    return FAMILY.replace(" ", "") + ("CJK" if cjk else "")


def candidates(paths):
    """Use slim variable fonts with the base Sans axis and normalization."""
    avar = None
    for path in paths:
        family = Path(path).stem.removesuffix("-Regular")
        folder = Path("upstream/fonts") / family.removesuffix("UI")
        file = (
            family[:-2] + "-UI-VF.ttf"
            if family.endswith("UI")
            else family + "[wght].ttf"
        )
        vf = folder / "unhinted/slim-variable-ttf" / file
        if family == "NotoSans" and not vf.exists():
            raise FileNotFoundError("Fetch the variable inputs with ./fetch.sh first")
        if vf.exists():
            with TTFont(vf) as f:
                if family == "NotoSans":
                    avar = f["avar"].segments
                if (
                    f["fvar"].getAxes() == {"wght": (400, 400, 700)}
                    and "avar" in f
                    and f["avar"].majorVersion == 1
                    and f["avar"].segments == avar
                    and not any(
                        tag in f and getattr(f[tag].table, "FeatureVariations", None)
                        for tag in ("GSUB", "GPOS")
                    )
                ):
                    yield str(vf)
                    continue
        yield path


class WeightMerger(build.NotoMerger):
    def __init__(self, regular, cjk):
        super().__init__()
        self.regular = regular
        self.options.drop_tables = [t for t in build.DROP if t != "STAT"] + [
            "VVAR",
            "MVAR",
            "prep",
            "gasp",
        ]
        self.cjk = cjk

    def _preMerge(self, f):
        is_cjk = self.index == len(self.regular)
        if is_cjk:
            self.spacing = cjk_weight.ConditionalSpacing(f["GPOS"].table)
        else:
            # Apply the static build's duplicate-glyph policy to the UI variants.
            f._merger__fontfile = self.regular[self.index]
        if self.cjk and "fvar" in f:
            cjk_weight.project(f, is_cjk)
            if self.index == 0:
                with TTFont(cjk_weight.CJK_INPUT) as src:
                    cjk_weight.share_weight(f, src["avar"].segments["wght"])
                self.axes = f["fvar"], f["avar"]
            else:
                f["fvar"], f["avar"] = self.axes
        super()._preMerge(f)

    def _postMerge(self, f):
        super()._postMerge(f)
        if self.cjk:
            self.spacing.restore(f["GPOS"].table)
        name = stem(self.cjk)
        for i in f["fvar"].instances:
            if i.postscriptNameID != 0xFFFF:
                suffix = f["name"].getDebugName(i.subfamilyNameID).replace(" ", "")
                f["name"].setName(name + "-" + suffix, i.postscriptNameID, 3, 1, 0x409)
        f["name"].setName(name, 25, 3, 1, 0x409)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cjk", action="store_true")
    args = parser.parse_args()
    os.chdir(build.ROOT)
    os.environ.setdefault(
        "SOURCE_DATE_EPOCH", build.git("upstream", "log", "-1", "--format=%ct")
    )
    regular = Path(build.stem("sans-no-cjk") + ".lst").read_text().splitlines()
    selected = list(candidates(regular))
    if regular[0] == selected[0]:
        raise ValueError("Noto Sans no longer matches the test weight range")
    Path("logs").mkdir(exist_ok=True)
    name = stem(args.cjk)
    logging.basicConfig(filename=f"logs/{name}.log", filemode="w")
    family = FAMILY + (" CJK" if args.cjk else "")
    if args.cjk:
        selected.append(cjk_weight.rebase())
    Path(name + ".lst").write_text("\n".join(selected) + "\n")
    print(
        sum(p != q for p, q in zip(regular, selected)) + int(args.cjk),
        "variable inputs",
        flush=True,
    )
    merger = WeightMerger(regular, args.cjk)
    font = merger.merge(selected)
    print(build.save(merger, font, name, family, len(selected)))
