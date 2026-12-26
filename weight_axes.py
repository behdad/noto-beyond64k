"""Drive several weight curves from a single visible axis."""

from copy import copy

from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.varLib import builder, featureVars
from fontTools.varLib.models import normalizeValue, piecewiseLinearMap

CJK_AXIS = "CJKW"


def project(f, tag, axes):
    """Assign all of this input's variation data to its weight coordinate."""
    # Decode tuples with the original fvar before replacing it.
    source_axes = [tag] + [a.axisTag for a in f["fvar"].axes[1:]]
    gvar = f["GVAR"]
    if tag != "wght":
        for variations in gvar.variations.values():
            for v in variations:
                if "wght" in v.axes:
                    v.axes[tag] = v.axes.pop("wght")
    for table in ("GDEF", "HVAR", "BASE"):
        if table not in f or getattr(f[table].table, "VarStore", None) is None:
            continue
        regions = f[table].table.VarStore.VarRegionList
        regions.RegionAxisCount = len(axes)
        for region in regions.Region:
            old = dict(zip(source_axes, region.VarRegionAxis, strict=True))
            region.VarRegionAxis = [
                old[axis] if axis in old else builder.buildVarRegionAxis((0, 0, 0))
                for axis in axes
            ]


def instance_knots(f, curve):
    # The variation store evaluates at F2DOT14 coordinates. Pin named
    # instances to the source's mapped value before rounding the input.
    # Otherwise a knot close to 1/3 or 2/3 can shift a weight by one unit.
    limits = f["fvar"].getAxes()["wght"]
    result = curve.copy()
    for instance in f["fvar"].instances:
        x = normalizeValue(instance.coordinates["wght"], limits)
        peak = floatToFixedToFloat(x, 14)
        if peak in curve:
            continue
        result[peak] = floatToFixedToFloat(piecewiseLinearMap(x, curve), 14)
        # Confine the adjustment to the two adjacent grid intervals.
        for neighbor in (peak - 1 / 16384, peak + 1 / 16384):
            result[neighbor] = floatToFixedToFloat(
                piecewiseLinearMap(neighbor, curve), 14
            )
    return result


def share_weight(f, curves):
    """Add a hidden coordinate for each additional weight curve."""
    axes = list(curves)
    stat = f["STAT"].table
    for i, tag in enumerate(axes[1:], 1):
        axis = copy(f["fvar"].axes[0])
        axis.axisTag = tag
        label = "CJK Weight" if tag == CJK_AXIS else f"Weight Curve {i}"
        component = curves[tag] is None
        axis.axisNameID = f["name"].addName("Component shape" if component else label)
        axis.minValue = -1 if component else 0
        axis.defaultValue = 0
        axis.maxValue = 1
        axis.flags = 1
        f["fvar"].axes.append(axis)
        for instance in f["fvar"].instances:
            instance.coordinates[tag] = 0

        record = copy(stat.DesignAxisRecord.Axis[0])
        record.AxisTag = tag
        record.AxisNameID = axis.axisNameID
        record.AxisOrdering = i
        stat.DesignAxisRecord.Axis.append(record)
    stat.DesignAxisCount = len(axes)

    # avar 2 applies all deltas simultaneously. The visible axis starts at the
    # linear weight, and each hidden axis starts at zero.
    avar = f["avar"]
    regions = []
    rows = [[] for _ in axes]
    for i, curve in enumerate(curves.values()):
        if curve is None:
            continue  # VARC supplies this coordinate at component draw time.
        if i and axes[i] != CJK_AXIS:
            curve = instance_knots(f, curve)
        # The CJK source default is lighter than Regular. A constant region
        # carries the offset at 400 and the tents encode changes from there.
        bias = curve[0]
        if bias:
            regions.append({})
            for j, row in enumerate(rows):
                row.append(round(16384 * bias) if i == j else 0)
        keys = sorted(k for k in curve if k >= 0)
        for n, peak in enumerate(keys[1:], 1):
            delta = curve[peak] - bias - (0 if i else peak)
            if not delta:
                continue
            end = keys[n + 1] if n + 1 < len(keys) else peak
            regions.append({"wght": (keys[n - 1], peak, end)})
            for j, row in enumerate(rows):
                row.append(round(16384 * delta) if i == j else 0)
    avar.segments = {tag: {-1: -1, 0: 0, 1: 1} for tag in axes}
    avar.majorVersion = 2
    avar.table.VarIdxMap = None
    avar.table.VarStore = builder.buildVarStore(
        builder.buildVarRegionList(regions, axes),
        [builder.buildVarData(range(len(regions)), rows)],
    )


class ConditionalSpacing:
    """Preserve the extra palt/vpal lookups that activate near Bold."""

    def __init__(self, gpos, axis_index):
        self.features = {}
        self.condition = None
        fv = getattr(gpos, "FeatureVariations", None)
        if not fv or not fv.FeatureVariationRecord:
            return
        (rec,) = fv.FeatureVariationRecord
        (self.condition,) = rec.ConditionSet.ConditionTable
        if self.condition.Format != 1 or self.condition.AxisIndex != 0:
            raise ValueError("Unexpected CJK variation condition")
        self.condition.AxisIndex = axis_index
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
