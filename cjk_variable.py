"""Keep VARClaudia's original weight coordinates and component axes."""

from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.misc.roundTools import otRound
from fontTools.varLib.models import normalizeValue, piecewiseLinearMap


def weight_curve(f):
    """Map the merged 400–700 slider to the unmoved CJK design space."""
    limits = f["fvar"].getAxes()["wght"]
    mapping = f["avar"].segments["wght"]
    samples = []
    for weight in range(400, 701):
        # OpenType normalizes and maps in 16.16, then evaluates variation
        # regions in F2DOT14. Preserve that order on both sides of the map.
        x = floatToFixedToFloat((weight - 400) / 300, 16)
        y = floatToFixedToFloat(normalizeValue(weight, limits), 16)
        y = floatToFixedToFloat(piecewiseLinearMap(y, mapping), 16)
        samples.append((otRound(x * 16384), otRound(y * 16384)))

    # Keep the fewest knots reproducing every integer weight. Allow for
    # rounding the avar2 delta to 16.16 before the final F2DOT14 rounding:
    # a linear fit within 1/2 - 1/8 of a step is safe in either direction.
    def fits(start, end):
        x0, y0 = samples[start]
        x1, y1 = samples[end]
        dx, dy = x1 - x0, y1 - y0
        return all(
            8 * abs((x - x0) * dy - (y - y0) * dx) < 3 * dx
            for x, y in samples[start + 1 : end]
        )

    paths = [[0]]
    for end in range(1, len(samples)):
        paths.append(
            min((path for path in paths if fits(path[-1], end)), key=len) + [end]
        )
    return dict((x / 16384, y / 16384) for x, y in (samples[i] for i in paths[-1]))


def add_axes(f, curves, tag):
    weight, *components = f["fvar"].axes
    if weight.axisTag != "wght" or f["avar"].majorVersion != 1 or "VARC" not in f:
        raise ValueError("Unexpected VARClaudia source")
    curves[tag] = weight_curve(f)
    for axis in components:
        if (
            axis.axisTag in curves
            or not axis.flags & 1
            or (axis.minValue, axis.defaultValue, axis.maxValue) != (-1, 0, 1)
            or f["avar"].segments[axis.axisTag]
        ):
            raise ValueError(f"Unexpected component axis {axis.axisTag}")
        curves[axis.axisTag] = None


def take_varc(f, axes):
    """Relocate component axis indices. The merger already renamed the glyphs."""
    varc = f["VARC"]
    table = varc.table
    if table.ConditionList or table.MultiVarStore:
        raise ValueError("Additional VARC axis references need remapping")
    indices = [axes.index(a.axisTag) for a in f["fvar"].axes[1:]]
    for row in table.AxisIndicesList.Item:
        if 0 in row:
            raise ValueError("Component overrides the CJK weight axis")
        row[:] = [indices[i - 1] for i in row]
    del f["VARC"]
    return varc
