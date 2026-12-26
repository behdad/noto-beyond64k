"""Keep the source fonts' horizontal line metrics in BASE.DefaultMinMax."""

from collections import Counter

from fontTools import unicodedata
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot


def collect(metrics, source, cmap):
    # A font can cover many scripts, and several designs can cover the same
    # script. Count only the mappings that survived in the merged cmap.
    coverage = Counter(
        tag
        for cp, glyph in source.getBestCmap().items()
        if cmap[cp] == glyph
        for tag in unicodedata.ot_tags_from_script(unicodedata.script(chr(cp)))
        if tag != "DFLT"
    )
    # Math symbols mostly have Unicode Script=Common.
    if "MATH" in source:
        coverage["math"] = 1

    os2 = source["OS/2"]
    if os2.fsSelection & (1 << 7):  # USE_TYPO_METRICS
        ascent, descent = os2.sTypoAscender, os2.sTypoDescender
    else:
        ascent, descent = source["HHEA"].ascent, source["HHEA"].descent
    for tag, count in coverage.items():
        if tag not in metrics or count > metrics[tag][0]:
            metrics[tag] = count, ascent, descent


def coord(value):
    result = ot.BaseCoord()
    result.Format = 1
    result.Coordinate = value
    return result


def build(metrics):
    # MinMax is independent of baseline positions. Leave BaseTagList and
    # BaseValues null so clients can keep synthesizing their own baselines.
    table = newTable("BASE")
    base = table.table = ot.BASE()
    base.Version = 0x00010000
    base.VertAxis = None
    axis = base.HorizAxis = ot.Axis()
    axis.BaseTagList = None
    scripts = axis.BaseScriptList = ot.BaseScriptList()
    scripts.BaseScriptRecord = []
    for tag, (_, ascent, descent) in sorted(metrics.items()):
        record = ot.BaseScriptRecord()
        record.BaseScriptTag = tag
        script = record.BaseScript = ot.BaseScript()
        script.BaseValues = None
        script.BaseLangSysRecord = []
        limits = script.DefaultMinMax = ot.MinMax()
        limits.MinCoord = coord(descent)
        limits.MaxCoord = coord(ascent)
        limits.FeatMinMaxRecord = []
        scripts.BaseScriptRecord.append(record)
    return table
