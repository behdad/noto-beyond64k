"""Drive Noto Sans and rebased CJK from the same user-facing weight axis."""

from copy import copy
from pathlib import Path

import build
from fontTools.ttLib import TTFont
from fontTools.varLib import builder, featureVars

CJK_AXIS = "CJKW"
CJK_SOURCE = Path("cjk/Sans/Variable/TTF/NotoSansCJKjp-VF.ttf")
CJK_INPUT = Path("regular/NotoSansCJKjp-Variable.ttf")


def rebase():
    CJK_INPUT.parent.mkdir(exist_ok=True)
    build.subset_cjk(CJK_SOURCE, CJK_INPUT, "400:400:700", "--notdef-outline")
    with TTFont(CJK_INPUT) as f, TTFont(CJK_SOURCE) as src:
        if (
            f["fvar"].getAxes() != {"wght": (400, 400, 700)}
            or f["avar"].majorVersion != 1
        ):
            raise ValueError("hb-subset did not rebase CJK to the requested range")
        if (
            f["maxp"].numGlyphs != src["maxp"].numGlyphs
            or f.getBestCmap().keys() != src.getBestCmap().keys()
        ):
            raise ValueError("CJK coverage changed during rebasing")
    return str(CJK_INPUT)


def project(f, is_cjk):
    """Assign the source's deltas to one of the two output coordinates."""
    # Decode tuples with the original one-axis fvar before replacing it.
    gvar = f["GVAR"]
    if is_cjk:
        for variations in gvar.variations.values():
            for v in variations:
                v.axes = {CJK_AXIS: v.axes["wght"]}
    for tag in ("GDEF", "HVAR"):
        if tag not in f or getattr(f[tag].table, "VarStore", None) is None:
            continue
        regions = f[tag].table.VarStore.VarRegionList
        regions.RegionAxisCount = 2
        for region in regions.Region:
            region.VarRegionAxis.insert(
                0 if is_cjk else 1, builder.buildVarRegionAxis((0, 0, 0))
            )


def share_weight(f, cjk_map):
    # The visible axis and a hidden coordinate each get a curve driven by
    # the original, linear weight. avar 2 applies both sets of deltas at once.
    axis = copy(f["fvar"].axes[0])
    axis.axisTag = CJK_AXIS
    axis.axisNameID = f["name"].addName("CJK Weight")
    axis.minValue = axis.defaultValue = 0
    axis.maxValue = 1
    axis.flags = 1
    f["fvar"].axes.append(axis)
    for instance in f["fvar"].instances:
        instance.coordinates[CJK_AXIS] = 0

    stat = f["STAT"].table
    record = copy(stat.DesignAxisRecord.Axis[0])
    record.AxisTag = CJK_AXIS
    record.AxisNameID = axis.axisNameID
    record.AxisOrdering = 1
    stat.DesignAxisRecord.Axis.append(record)
    stat.DesignAxisCount = 2

    avar = f["avar"]
    regions = []
    rows = [[], []]
    for i, curve in enumerate([avar.segments["wght"], cjk_map]):
        keys = sorted(k for k in curve if k >= 0)
        for n, peak in enumerate(keys[1:], 1):
            delta = curve[peak] - (0 if i else peak)
            if not delta:
                continue
            end = keys[n + 1] if n + 1 < len(keys) else peak
            regions.append({"wght": (keys[n - 1], peak, end)})
            rows[i].append(round(16384 * delta))
            rows[1 - i].append(0)
    axes = ["wght", CJK_AXIS]
    avar.segments = {tag: {-1: -1, 0: 0, 1: 1} for tag in axes}
    avar.majorVersion = 2
    avar.table.VarIdxMap = None
    avar.table.VarStore = builder.buildVarStore(
        builder.buildVarRegionList(regions, axes),
        [builder.buildVarData(range(len(regions)), rows)],
    )


class ConditionalSpacing:
    """Preserve the extra palt/vpal lookups that activate near Bold."""

    def __init__(self, gpos):
        self.features = {}
        self.condition = None
        fv = getattr(gpos, "FeatureVariations", None)
        if not fv or not fv.FeatureVariationRecord:
            return
        (rec,) = fv.FeatureVariationRecord
        (self.condition,) = rec.ConditionSet.ConditionTable
        if self.condition.Format != 1 or self.condition.AxisIndex != 0:
            raise ValueError("Unexpected CJK variation condition")
        self.condition.AxisIndex = 1
        lookups = gpos.LookupList.Lookup
        for subst in rec.FeatureTableSubstitution.SubstitutionRecord:
            feature = gpos.FeatureList.FeatureRecord[subst.FeatureIndex]
            (base,) = feature.Feature.LookupListIndex
            first, extra = subst.Feature.LookupListIndex
            if base != first or feature.FeatureTag not in ("palt", "vpal"):
                raise ValueError("Unexpected CJK variation substitution")
            self.features[feature.FeatureTag] = (lookups[base], lookups[extra])
        gpos.FeatureVariations = None

    def restore(self, gpos):
        if not self.features:
            return
        lookups = gpos.LookupList.Lookup
        # Only the default lookups have references after a static merge.
        indices = {id(lookup): i for i, lookup in enumerate(lookups)}
        changes = []
        for idx, feature in enumerate(gpos.FeatureList.FeatureRecord):
            if feature.FeatureTag not in self.features:
                continue
            base, extra = self.features[feature.FeatureTag]
            ids = feature.Feature.LookupListIndex
            if indices[id(base)] not in ids:
                continue
            if id(extra) not in indices:
                indices[id(extra)] = len(lookups)
                lookups.append(extra)
            changes.append(
                featureVars.buildFeatureTableSubstitutionRecord(
                    idx, ids + [indices[id(extra)]]
                )
            )
        if any(id(extra) not in indices for _, extra in self.features.values()):
            raise ValueError("Lost CJK variation lookups")
        gpos.LookupList.LookupCount = len(lookups)
        gpos.FeatureVariations = featureVars.buildFeatureVariations(
            [featureVars.buildFeatureVariationRecord([self.condition], changes)]
        )
        gpos.Version = 0x10001
