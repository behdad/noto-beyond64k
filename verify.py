#!/usr/bin/env python3
"""Verify each rebuilt font using the input manifest, FontTools and HarfBuzz."""

from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from build import ROOT, TARGETS, family_name, source_name, stem, tool
import varclaudia
from fontTools import unicodedata
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagCubic
from fontTools.ttLib.tables.otTables import VarComponentFlags
from weight_axes import CJK_AXIS

SAMPLES = {
    "": ["office AV HÉllo", "Αθήνα", "Кириллица", "fífi", "12345 AÉΩ"],
    "Arabic": ["سلام", "السَّلَامُ", "فارسی", "۱۲۳", "عربي، تجريبي"],
    "Hentaigana": ["𛀂𛀃𛀄", "𛁲゙𛂠゙𛂰゚"],
    "NPHmong": ["𞄀𞄁𞄂"],
    "Khojki": ["𑈀𑈁𑈂"],
    "Hebrew": ["שָׁלוֹם"],
    "Devanagari": ["भारत", "क्षि", "हिन्दी", "श्री"],
    # Without HarfBuzz #7091, hb-subset drops the ligature in the last one.
    "Tamil": ["தமிழ்", "பவர்", "கொம்பு", "க்ஷீ"],
    "Telugu": ["తెలుగు"],
    "Khmer": ["ខ្មែរ"],
    "Gujarati": ["ગુજરાતી"],
    "Armenian": ["Հայերեն"],
    "Gurmukhi": ["ਪੰਜਾਬੀ"],
    "Malayalam": ["മലയാളം"],
    "Bengali": ["বাংলা", "ক্ষেত্র"],
    "Tibetan": ["བོད་ཡིག"],
    "Georgian": ["საქართველო"],
    "Syriac": ["ܫܠܡܐ"],
    "Ethiopic": ["አማርኛ"],
    "Thai": ["ภาษาไทย", "น้ำ"],
    "Lao": ["ພາສາລາວ"],
    "Kannada": ["ಕನ್ನಡ"],
    "Myanmar": ["မြန်မာ"],
    "Sinhala": ["සිංහල"],
    "Yi": ["ꀀꀁ"],
    "Adlam": ["𞤀𞤣𞤤𞤢𞤥"],
    "Tifinagh": ["ⵣⵓⵍ"],
    "CJKjp": [
        "東京漢字骨",
        "한국어",
        "にほんご",
        "简体中文",
        "東京都漢字骨",
        "豅骨",
        "カタカナ",
    ],
    "Tangut": ["𗀀𗀁"],
    "Todhri": ["\U000105c0\U000105c1"],
    "Mongolian": ["ᠮᠣᠩᠭᠣᠯ"],
    "SignWriting": ["𝠀𝪛"],
    "Balinese": ["ᬩᬮᬶ"],
    "ZanabazarSquare": ["𑨀𑨋"],
    "Oriya": ["ଓଡ଼ିଆ"],
}
SAMPLES["NotoNaskhArabic"] = SAMPLES["Arabic"] + ["بـي، نعم؟", "اُردُو ۱۲۳۴۵۶۷۸۹۰"]


def shape(path, text, lang, *options):
    result = subprocess.check_output(
        [
            tool("hb-shape"),
            "--no-glyph-names",
            *options,
            "-O",
            "json",
            "--language=" + lang,
            path,
            text,
        ]
    )
    return json.loads(result)


def sample_languages(script, text):
    if script == "Hentaigana":
        return ("ja",)
    if "骨" in text:
        return ("ja", "zh-cn", "zh-hk", "zh-tw", "ko")
    # Explicit language records from secondary inputs used to hide the
    # primary font's default joining and mark lookups, notably for ar.
    if script in ("Arabic", "NotoNaskhArabic"):
        return ("und", "ar", "fa", "ur")
    if script == "Syriac":
        return ("und", "syr-Syrj", "syr-Syrn")
    if script == "Thai":
        return ("und", "th", "ms", "sa")
    return ("und",)


def variation_sequences(font, start=0):
    # Format 14 suffices if all non-default variation glyphs fit in 16 bits.
    nominal = font.getBestCmap()
    return {
        (cp, vs): start + font.getGlyphID(glyph or nominal[cp])
        for sub in font["cmap"].tables
        if sub.format in (14, 15)
        for vs, pairs in sub.uvsDict.items()
        for cp, glyph in pairs
    }


def check_line_metrics(merged, sources, kept):
    """Check global line spacing, clipping limits and per-script extents."""
    with TTFont(sources[0], lazy=True) as base:
        for field in ("ascent", "descent", "lineGap"):
            assert getattr(merged["HHEA"], field) == getattr(base["hhea"], field), field
        for field in ("sTypoAscender", "sTypoDescender", "sTypoLineGap"):
            assert getattr(merged["OS/2"], field) == getattr(base["OS/2"], field), field

    # Find the source of each mapped glyph independently of the build, by
    # looking up its original glyph ID in the concatenated glyph ranges.
    ends = []
    extents = []
    coverage = defaultdict(Counter)
    cjk = None
    ascent = descent = 0
    for index, path in enumerate(sources):
        with TTFont(path, lazy=True) as source:
            os2 = source["OS/2"]
            hhea = source.get("HHEA") or source["hhea"]
            ascent = max(ascent, os2.usWinAscent)
            descent = max(descent, os2.usWinDescent)
            ends.append(
                (ends[-1] if ends else 0)
                + (source.get("MAXP") or source["maxp"]).numGlyphs
            )
            if os2.fsSelection & (1 << 7):
                assert os2.sTypoLineGap == 0, path
                extents.append((os2.sTypoAscender, os2.sTypoDescender))
            else:
                assert hhea.lineGap == 0, path
                extents.append((hhea.ascent, hhea.descent))
            if "CJKjp" in path:
                cjk = source["BASE"].table
            if "MATH" in source:
                coverage["math"][index] = 1
    assert merged["OS/2"].usWinAscent == ascent
    assert merged["OS/2"].usWinDescent == descent

    for cp, glyph in merged.getBestCmap().items():
        index = bisect_right(ends, kept[merged.getGlyphID(glyph)])
        for tag in unicodedata.ot_tags_from_script(unicodedata.script(chr(cp))):
            if tag != "DFLT":
                coverage[tag][index] += 1
    base = merged["BASE"].table
    axis = base.HorizAxis
    records = axis.BaseScriptList.BaseScriptRecord
    scripts = {r.BaseScriptTag: r.BaseScript for r in records}
    expected = set(coverage)
    assert cjk is not None
    assert base.VertAxis == cjk.VertAxis
    assert axis.BaseTagList == cjk.HorizAxis.BaseTagList
    for record in cjk.HorizAxis.BaseScriptList.BaseScriptRecord:
        tag = record.BaseScriptTag
        expected.add(tag)
        assert scripts[tag].BaseValues == record.BaseScript.BaseValues, tag
    regions = base.VarStore.VarRegionList
    assert regions.RegionAxisCount == len(merged["fvar"].axes)
    assert base.VarStore.VarData == cjk.VarStore.VarData
    tags = list(merged["fvar"].getAxes())
    original = cjk.VarStore.VarRegionList.Region
    for region, ref in zip(regions.Region, original, strict=True):
        for tag, axis in zip(tags, region.VarRegionAxis, strict=True):
            if tag == CJK_AXIS:
                assert axis == ref.VarRegionAxis[0]
            else:
                assert axis.StartCoord == axis.PeakCoord == axis.EndCoord == 0
    assert [r.BaseScriptTag for r in records] == sorted(expected)
    for tag in coverage:
        counts = coverage[tag]
        primary = max(counts, key=lambda i: (counts[i], -i))
        limits = scripts[tag].DefaultMinMax
        actual = limits.MaxCoord.Coordinate, limits.MinCoord.Coordinate
        assert actual == extents[primary], (tag, sources[primary], actual)


WEIGHTS = (400, 500, 550, 600, 700)


def samples(script):
    for text in SAMPLES.get(script, ()):
        for lang in sample_languages(script, text):
            for weight in WEIGHTS:
                yield text, lang, weight, ()
    if script == "CJKjp":
        # Extra spacing lookups activate at the bold end of the axis.
        for weight in (699, 700):
            for feature in ("palt", "vpal"):
                yield "えきけこごさざすせぜそぞ", "ja", weight, (
                    "--features=" + feature,
                )


def check_weight_curves(merged, sources):
    # Allow one F2DOT14 unit for rounding the normalized coordinate and
    # its avar 2 adjustment. Each source must match one entire output curve.
    locations = [{"wght": weight} for weight in range(400, 701)]
    actual = [merged.normalizeLocation(loc) for loc in locations]
    tags = set(merged["fvar"].getAxes())
    matched = set()
    components = set()
    for path in sources:
        with TTFont(path, lazy=True) as source:
            if "fvar" not in source:
                continue
            if "VARC" in source:
                for axis in source["fvar"].axes[1:]:
                    tag = axis.axisTag
                    assert merged["fvar"].getAxes()[tag] == (-1, 0, 1)
                    assert all(pos.get(tag, 0) == 0 for pos in actual)
                    components.add(tag)
            expected = [source.normalizeLocation(loc)["wght"] for loc in locations]
        matches = {
            tag
            for tag in tags
            if all(
                abs(pos.get(tag, 0) - value) <= 1 / 16384
                for pos, value in zip(actual, expected)
            )
        }
        assert matches, path
        if "CJKjp" in path:
            assert "CJKW" in matches
        matched.update(matches)
    assert matched == tags - components


def check_cjk(merged, source, start, kept):
    """Compare every CJK glyph, variation tuple and VARC component by ID."""
    order = merged.getGlyphOrder()
    originals = source.getGlyphOrder()
    # Merged name of each source glyph that text can reach
    names = {
        originals[i - start]: order[gid]
        for gid, i in enumerate(kept)
        if start <= i < start + len(originals)
    }
    cubic = 0
    for old, name in names.items():
        assert merged["HMTX"][name] == source["HMTX"][old], old
        glyph = merged["GLYF"][name]
        assert glyph == source["GLYF"][old], old
        if glyph.numberOfContours:
            cubic += flagCubic in glyph.flags
        original = source["GVAR"].variations[old]
        for variation in original:
            if "wght" in variation.axes:
                variation.axes["CJKW"] = variation.axes.pop("wght")
        assert merged["GVAR"].variations[name] == original, old
    assert cubic > 0

    before, after = source["VARC"].table, merged["VARC"].table
    assert before.MultiVarStore is after.MultiVarStore is None
    assert before.ConditionList is after.ConditionList is None

    def components(font, table, glyph):
        axes = list(font["fvar"].getAxes())
        for c in glyph.components:
            indices = ()
            if c.axisIndicesIndex is not None:
                indices = table.AxisIndicesList.Item[c.axisIndicesIndex]
            flags = c.flags & ~VarComponentFlags.GID_IS_24BIT
            yield (
                c.glyphName,
                flags,
                dict(zip([axes[i] for i in indices], c.axisValues, strict=True)),
                c.transform,
            )

    composites = [
        (name, glyph)
        for name, glyph in zip(
            before.Coverage.glyphs,
            before.VarCompositeGlyphs.VarCompositeGlyph,
            strict=True,
        )
        if name in names
    ]
    assert [names[name] for name, _ in composites] == after.Coverage.glyphs
    for (_, old), new in zip(
        composites, after.VarCompositeGlyphs.VarCompositeGlyph, strict=True
    ):
        expected = [
            (names[name], *rest) for name, *rest in components(source, before, old)
        ]
        assert expected == list(components(merged, after, new))
    return cubic, len(composites)


def check_default_composites(src, dst, start, kept, expected, actual):
    # At 400 the CJK coordinate is nonzero, so HarfBuzz computes transformed
    # composite bounds instead of using the stored integer box. Compare the
    # actual paths in addition to shaping and allow one unit per edge.
    def path(font, glyph):
        gs = font.getGlyphSet(location={"wght": 400})
        pen = DecomposingRecordingPen(gs)
        gs[font.getGlyphName(glyph)].draw(pen)
        return pen.value

    with TTFont(src) as source, TTFont(dst) as merged:
        for a, b in zip(expected, actual, strict=True):
            if a == b:
                continue
            assert path(source, a["g"] - start) == path(merged, kept.index(b["g"]))
            for origin, size in (("xb", "w"), ("yb", "h")):
                offset = a.pop(origin) - b.pop(origin)
                assert abs(offset) <= 1
                assert abs(offset + a.pop(size) - b.pop(size)) <= 1


def check(target):
    font = Path(stem(target) + ".ttf")
    family = TARGETS[target]
    sources = font.with_suffix(".lst").read_text().splitlines()
    start = tests = variable_inputs = cubic = varc = 0
    # The build drops glyphs that text cannot reach. Compare all others by the
    # IDs from before, where each source has a consecutive range.
    kept = [int(i) for i in Path("logs", font.stem + ".gids").read_text().split()]
    assert kept == sorted(set(kept))
    with TTFont(font, checkChecksums=2) as merged:
        for tag in merged.reader.keys():
            merged.reader[tag]
        required = {"GLYF", "LOCA", "MAXP", "HMTX", "HHEA", "GVAR", "HVAR", "VARC"}
        assert required.issubset(merged.keys())
        assert not {tag.lower() for tag in required}.intersection(merged.keys())
        assert merged["head"].unitsPerEm == 1000 and merged["OS/2"].usWeightClass == 400
        for tag, version in (("GSUB", 0x10002), ("GPOS", 0x10002), ("GDEF", 0x10004)):
            assert merged[tag].table.Version == version
        check_line_metrics(merged, sources, kept)
        count = merged["MAXP"].numGlyphs
        assert (
            count
            == len(merged.getGlyphOrder())
            == len(merged["GLYF"].glyphs)
            == len(merged["HMTX"].metrics)
            == len(kept)
        )
        offsets = merged["LOCA"].locations
        assert count > 65535 and len(offsets) == count + 1
        assert offsets[0] == 0 and offsets[-1] == merged.reader.tables["GLYF"].length
        assert all(a <= b for a, b in zip(offsets, offsets[1:]))
        axes = merged["fvar"].axes
        assert all(a.flags & 1 for a in axes[1:])
        assert not axes[0].flags & 1
        assert merged["name"].getDebugName(1) == family_name(target)
        assert merged["name"].getDebugName(6) == font.stem
        axis = axes[0]
        assert axis.axisTag == "wght" and (
            axis.minValue,
            axis.defaultValue,
            axis.maxValue,
        ) == (400, 400, 700)
        assert CJK_AXIS in merged["fvar"].getAxes()
        assert merged["avar"].majorVersion == 2
        check_weight_curves(merged, sources)
        mappings = {cp: merged.getGlyphID(g) for cp, g in merged.getBestCmap().items()}
        above = sum(gid > 65535 for gid in mappings.values())
        mappings = {cp: kept[gid] for cp, gid in mappings.items()}
        sequences = {k: kept[gid] for k, gid in variation_sequences(merged).items()}
    expected_map = {}
    expected_sequences = {}
    shared_defaults = {}
    for src in sources:
        script = source_name(src).removeprefix("Noto" + family)
        if script == "CJKjp":
            assert Path(src) == varclaudia.source(family)
        for text, lang, weight, features in samples(script):
            opts = [f"--variations=wght={weight}", *features]
            opts.append("--show-extents")
            expected = shape(src, text, lang, *opts)
            actual = shape(font, text, lang, *opts)
            assert expected and all(item["g"] for item in expected), (src, text)
            for item in expected:
                item["g"] += start
            for item in actual:
                item["g"] = kept[item["g"]]
            if script == "Hentaigana" and weight == 400 and actual != expected:
                check_default_composites(src, font, start, kept, expected, actual)
            if actual != expected:
                raise ValueError((src, weight, lang, text, features, expected, actual))
            tests += 1
        with TTFont(src) as f:
            if script == "CJKjp":
                with TTFont(font) as output:
                    cubic, varc = check_cjk(output, f, start, kept)
            variable_inputs += "fvar" in f
            for cp, name in f.getBestCmap().items():
                expected_map.setdefault(cp, start + f.getGlyphID(name))
            for key, gid in variation_sequences(f, start).items():
                cp, vs = key
                if (
                    key not in expected_sequences
                    and gid != expected_map[cp]
                    and gid == start + f.getGlyphID(f.getBestCmap()[cp])
                ):
                    shared_defaults[key] = gid
                expected_sequences.setdefault(key, gid)
            start += (f.get("MAXP") or f["maxp"]).numGlyphs
    assert kept[-1] < start
    assert cubic > 0 and varc > 0
    assert mappings == expected_map
    assert sequences == expected_sequences
    # Check actual outline or metric changes above the 16-bit boundary.
    high_glyphs = [("السَّلَامُ", "ar")] if target == "serif" else [("தமிழ்", "ta")]
    high_glyphs.append(("骨", "ja"))
    for text, lang in high_glyphs:
        normal, bold = [
            shape(font, text, lang, "--show-extents", f"--variations=wght={w}")
            for w in (400, 700)
        ]
        assert all(g["g"] > 65535 for g in normal)
        assert normal != bold
    for (cp, vs), gid in shared_defaults.items():
        row = shape(font, chr(cp) + chr(vs), "und", "--features=-locl")
        assert [kept[g["g"]] for g in row] == [gid], (font, cp, vs, gid, row)
    subprocess.run(
        [tool("hb-draw-all"), font, "ot"], check=True, stdout=subprocess.DEVNULL
    )
    return dict(
        file=str(font),
        shared_defaults_checked_without_locl=len(shared_defaults),
        inputs=len(sources),
        variable_inputs=variable_inputs,
        glyphs=count,
        unreachable_glyphs_dropped=start - count,
        cjk_glyphs_with_cubics=cubic,
        varc_glyphs=varc,
        codepoints=len(mappings),
        mapped_above_65535=above,
        variation_sequences=len(sequences),
        shaping_comparisons=tests,
        bytes=font.stat().st_size,
        sha256=sha256(font.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so all assertions are checked.")
    os.chdir(ROOT)
    with ProcessPoolExecutor(max_workers=len(TARGETS)) as pool:
        results = list(pool.map(check, TARGETS))
    report = json.dumps(results, indent=2)
    print(report)
    Path("verified.json").write_text(report + "\n")
