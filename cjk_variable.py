"""Fit variable CJK outlines at both ends of the merged weight range."""

from pathlib import Path

from fontTools.cu2qu import curves_to_quadratic
from fontTools.misc.roundTools import otRound
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import dropImpliedOnCurvePoints
from fontTools.ttLib.tables.TupleVariation import TupleVariation

SUPPORT = (0, 1, 1)


def source_path(family):
    return Path("cjk") / family / "Variable/OTF" / f"Noto{family}CJKjp-VF.otf"


def fit_pair(sets, name):
    """Choose each segment type and each implied point for both weights together."""
    records = []
    for gs in sets:
        rec = RecordingPen()
        gs[name].draw(rec)
        records.append(rec.value)

    output = [TTGlyphPen(None) for _ in sets]
    pens = [ReverseContourPen(p, outputImpliedClosingLine=True) for p in output]
    for (op, a), (other, b) in zip(*records, strict=True):
        if op != other:
            raise ValueError(f"Incompatible CFF2 commands for {name}")
        if op == "curveTo":
            regular, bold = curves_to_quadratic(
                [(x, *a), (y, *b)], [1.0, 1.0], all_quadratic=False
            )
            op = "curveTo" if len(regular) == 4 else "qCurveTo"
            a, b = regular[1:], bold[1:]
        if a:
            # Fit before rounding. Reverse winding after rounding so a tiny
            # difference in closing coordinates doesn't add a spurious line.
            x, y = a[-1], b[-1]
            a = [tuple(map(otRound, pt)) for pt in a]
            b = [tuple(map(otRound, pt)) for pt in b]
            end = a[-1], b[-1]
            if op == "moveTo":
                start = end
        elif op == "closePath" and start != end:
            # Some Serif contours need the closing line at just one weight.
            for pen, pt in zip(pens, start):
                pen.lineTo(pt)
        getattr(pens[0], op)(*a)
        getattr(pens[1], op)(*b)

    glyphs = [pen.glyph() for pen in output]
    dropImpliedOnCurvePoints(*glyphs)
    return glyphs


def check_sources(source, font):
    def cmap(f):
        return {cp: f.getGlyphID(g) for cp, g in f.getBestCmap().items()}

    if (
        source["head"].unitsPerEm != font["head"].unitsPerEm
        or len(source.getGlyphOrder()) != len(font.getGlyphOrder())
        or cmap(source) != cmap(font)
    ):
        raise ValueError("CJK CFF2 and TrueType glyph mappings differ")

    # The two endpoints suffice because CJK uses one linear blend in
    # normalized weight space. The rebased TTF supplies the avar mapping.
    store = source["CFF2"].cff.topDictIndex[0].VarStore.otVarStore
    (region,) = store.VarRegionList.Region
    (axis,) = region.VarRegionAxis
    if (axis.StartCoord, axis.PeakCoord, axis.EndCoord) != SUPPORT:
        raise ValueError("Unexpected CJK CFF2 variation support")

    def position(w):
        return source.normalizeLocation({"wght": w})["wght"]

    lo, hi = position(400), position(700)
    for w in range(400, 701):
        value = font.normalizeLocation({"wght": w})["wght"]
        if abs((position(w) - lo) / (hi - lo) - value) > 1 / 16384:
            raise ValueError(f"CJK weight mappings differ at {w}")


def replace_outlines(font, family):
    glyf = font["GLYF"]
    variations = font["GVAR"].variations
    metrics = font["HMTX"].metrics
    with TTFont(source_path(family)) as source:
        check_sources(source, font)
        sets = [source.getGlyphSet(location={"wght": w}) for w in (400, 700)]
        for cid, name in zip(source.getGlyphOrder(), font.getGlyphOrder(), strict=True):
            regular, bold = fit_pair(sets, cid)
            # Decode GVAR against the old point count before replacing GLYF.
            # Keep the four metric (phantom) points from the rebased TTF.
            phantom = [(0, 0)] * 4
            if variations[name]:
                (old,) = variations[name]
                if old.axes != {"wght": SUPPORT}:
                    raise ValueError(f"Unexpected variation support for {name}")
                phantom = [p or (0, 0) for p in old.coordinates[-4:]]
            deltas = list(bold.coordinates - regular.coordinates) + phantom
            variations[name] = (
                [TupleVariation({"wght": SUPPORT}, deltas)]
                if any(x or y for x, y in deltas)
                else []
            )
            glyf[name] = regular
            if regular.numberOfContours:
                regular.recalcBounds(glyf)
                metrics[name] = (metrics[name][0], regular.xMin)

    # The variable merger preserves all other inputs' existing bounds.
    font["MAXP"].recalc(font)
    font["HHEA"].recalc(font)
