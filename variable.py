#!/usr/bin/env python3
"""Build a mixed static/variable Beyond64K Sans test font."""

from pathlib import Path
import logging
import os

import build
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib import builder, varStore  # registers remap_device_varidxes

NO_DELTA = 0xFFFFFFFF
FAMILY = "Noto Sans Beyond64K Variable"
NAME = "NotoSansBeyond64KVariable"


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
                axes = [
                    (a.axisTag, a.minValue, a.defaultValue, a.maxValue)
                    for a in f["fvar"].axes
                ]
                if family == "NotoSans":
                    avar = f["avar"].segments
                if (
                    axes == [("wght", 400, 400, 700)]
                    and "avar" in f
                    and f["avar"].segments == avar
                    and not any(
                        tag in f and getattr(f[tag].table, "FeatureVariations", None)
                        for tag in ("GSUB", "GPOS")
                    )
                ):
                    yield str(vf)
                    continue
        yield path


def new_store():
    return builder.buildVarStore(builder.buildVarRegionList([], ["wght"]), [])


def append_store(out, store):
    """Append one font's variation data and return the old-to-new index map."""
    shift = len(out.VarRegionList.Region)
    out.VarRegionList.Region.extend(store.VarRegionList.Region)
    out.VarRegionList.RegionCount = len(out.VarRegionList.Region)
    indices = {NO_DELTA: NO_DELTA}
    for old, data in enumerate(store.VarData):
        data.VarRegionIndex = [idx + shift for idx in data.VarRegionIndex]
        new = len(out.VarData)
        indices.update(
            {(old << 16) | i: (new << 16) | i for i in range(len(data.Item))}
        )
        out.VarData.append(data)
    out.VarDataCount = len(out.VarData)
    return indices


def split_kerning(f):
    """Keep 16-bit offsets to variation indices in reach after widening GIDs."""
    for idx, lookup in enumerate(f["GPOS"].table.LookupList.Lookup):
        subidx = 0
        while subidx < len(lookup.SubTable):
            sub = lookup.SubTable[subidx]
            table = getattr(sub, "ExtSubTable", sub)
            if isinstance(table, ot.PairPos) and needs_split(table):
                # Split the compact table while FontTools can still partition
                # its coverage and renumber the classes.
                record = build.OverflowErrorRecord(
                    ("GPOS", idx, subidx, "Coverage", None)
                )
                sub.DontShare = True
                if not ot.fixSubTableOverFlows(f, record):
                    raise ValueError("Could not split large PairPos")
                if hasattr(sub, "ExtSubTable"):
                    lookup.SubTable[subidx + 1].ExtensionLookupType = (
                        sub.ExtensionLookupType
                    )
                continue
            subidx += 1


def needs_split(table):
    # Reserve half the offset range for variation indices and coverage.
    size = 2 * (table.ValueFormat1.bit_count() + table.ValueFormat2.bit_count())
    if table.Format == 2:
        return size * table.Class1Count * table.Class2Count > 32768
    # Each explicit pair also carries a three-byte second glyph ID.
    pairs = sum(len(row.PairValueRecord) for row in table.PairSet)
    return len(table.PairSet) > 1 and pairs * (size + 3) > 32768


class WeightMerger(build.NotoMerger):
    def __init__(self, regular):
        super().__init__()
        self.regular = regular
        self.options.drop_tables = build.DROP + [
            "fvar",
            "avar",
            "GVAR",
            "HVAR",
            "VVAR",
            "MVAR",
            "prep",
            "gasp",
        ]
        self.gvar = newTable("GVAR")
        self.advances = []
        self.metrics = new_store()
        self.layout = new_store()

    def _preMerge(self, f):
        # Apply the same duplicate-glyph policy to UI and script variants.
        f._merger__fontfile = self.regular[self.index]
        if self.index == 0:
            self.axis_tables = {tag: f[tag] for tag in ("fvar", "avar", "STAT")}
        if "GVAR" in f:
            self.gvar.variations.update(f["GVAR"].variations)
        if "HVAR" in f:
            hvar = f["HVAR"].table
            assert not hvar.LsbMap and not hvar.RsbMap
            ids = append_store(self.metrics, hvar.VarStore)
            m = hvar.AdvWidthMap
            for gid, name in enumerate(f.getGlyphOrder()):
                self.advances.append(ids[m.mapping[name] if m else gid])
        else:
            self.advances.extend([NO_DELTA] * len(f.getGlyphOrder()))
        if "GDEF" in f and getattr(f["GDEF"].table, "VarStore", None):
            gdef = f["GDEF"].table
            ids = append_store(self.layout, gdef.VarStore)
            gdef.VarStore = None
            visited = set()
            for tag in ("GDEF", "GPOS", "GSUB"):
                if tag in f:
                    f[tag].table.remap_device_varidxes(ids, done=visited)
        if "GPOS" in f and "GVAR" in f:
            split_kerning(f)
        super()._preMerge(f)

    def _postMerge(self, f):
        super()._postMerge(f)
        for tag, table in self.axis_tables.items():
            f[tag] = table
        f["GVAR"] = self.gvar
        f["GDEF"].table.VarStore = self.layout
        f["HVAR"] = newTable("HVAR")
        hvar = f["HVAR"].table = ot.HVAR()
        hvar.Version = 0x10000
        hvar.VarStore = self.metrics
        hvar.AdvWidthMap = builder.buildVarIdxMap(self.advances, f.getGlyphOrder())
        hvar.LsbMap = hvar.RsbMap = None
        for i in f["fvar"].instances:
            if i.postscriptNameID != 0xFFFF:
                suffix = f["name"].getDebugName(i.subfamilyNameID).replace(" ", "")
                f["name"].setName(NAME + "-" + suffix, i.postscriptNameID, 3, 1, 0x409)
        f["name"].setName(NAME, 25, 3, 1, 0x409)


if __name__ == "__main__":
    os.chdir(build.ROOT)
    os.environ.setdefault(
        "SOURCE_DATE_EPOCH", build.git("upstream", "log", "-1", "--format=%ct")
    )
    regular = Path(build.stem("sans-no-cjk") + ".lst").read_text().splitlines()
    selected = list(candidates(regular))
    if regular[0] == selected[0]:
        raise ValueError("Noto Sans no longer matches the test weight range")
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(filename="logs/variable.log", filemode="w")
    Path(NAME + ".lst").write_text("\n".join(selected) + "\n")
    print(sum(p != q for p, q in zip(regular, selected)), "variable inputs", flush=True)
    merger = WeightMerger(regular)
    font = merger.merge(selected)
    print(build.save(merger, font, NAME, FAMILY, len(selected)))
