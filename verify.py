#!/usr/bin/env python3
"""Verify each rebuilt font using the input manifest, FontTools and HarfBuzz."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from build import ROOT, TARGETS, cjk_otf, family_name, stem, tool
from fontTools import unicodedata
from fontTools.pens.basePen import NullPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagCubic
from weight_axes import CJK_AXIS

SAMPLES = {
    "": ["office AV HÉllo", "Αθήνα", "Кириллица", "fífi", "12345 AÉΩ"],
    "Arabic": ["سلام", "السَّلَامُ", "فارسی", "۱۲۳", "عربي، تجريبي"],
    "Hentaigana": ["𛀂𛀃𛀄", "𛁲゙𛂠゙𛂰゚"],
    "NPHmong": ["𞄀𞄁𞄂"],
    "Khojki": ["𑈀𑈁𑈂"],
    "Hebrew": ["שָׁלוֹם"],
    "Devanagari": ["भारत", "क्षि", "हिन्दी", "श्री"],
    "Tamil": ["தமிழ்", "பவர்", "கொம்பு"],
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


def compare_shapes(source, merged, script, start):
    tested = 0
    for text in SAMPLES.get(script, ()):
        for lang in sample_languages(script, text):
            expected = shape(source, text, lang)
            actual = shape(merged, text, lang)
            if not expected or any(not item["g"] for item in expected):
                raise ValueError(f"Bad sample for {source}: {text}")
            for item in expected:
                item["g"] += start
            if actual != expected:
                raise ValueError(f"{merged} {text} ({lang})\n{expected=}\n{actual=}")
            tested += 1
    return tested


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


def check_line_metrics(merged, sources):
    """Check global line spacing, clipping limits and per-script extents."""
    with TTFont(sources[0], lazy=True) as base:
        for field in ("ascent", "descent", "lineGap"):
            assert getattr(merged["HHEA"], field) == getattr(base["hhea"], field), field
        for field in ("sTypoAscender", "sTypoDescender", "sTypoLineGap"):
            assert getattr(merged["OS/2"], field) == getattr(base["OS/2"], field), field

    # Find the source of each mapped glyph independently of the build, by
    # looking up its final glyph ID in the concatenated glyph ranges.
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
        index = bisect_right(ends, merged.getGlyphID(glyph))
        for tag in unicodedata.ot_tags_from_script(unicodedata.script(chr(cp))):
            if tag != "DFLT":
                coverage[tag][index] += 1
    base = merged["BASE"].table
    axis = base.HorizAxis
    records = axis.BaseScriptList.BaseScriptRecord
    scripts = {r.BaseScriptTag: r.BaseScript for r in records}
    expected = set(coverage)
    if cjk:
        assert base.VertAxis == cjk.VertAxis
        assert axis.BaseTagList == cjk.HorizAxis.BaseTagList
        for record in cjk.HorizAxis.BaseScriptList.BaseScriptRecord:
            tag = record.BaseScriptTag
            expected.add(tag)
            assert scripts[tag].BaseValues == record.BaseScript.BaseValues, tag
        if "fvar" in merged:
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


def verify(target):
    family, include_cjk = TARGETS[target]
    path = Path(stem(target) + ".ttf")
    inputs = path.with_suffix(".lst").read_text().splitlines()
    t = TTFont(path, checkChecksums=2)
    for tag in t.reader.keys():
        t.reader[tag]  # Checksum validation also for lazily accessed tables.
    required = {"GLYF", "LOCA", "MAXP", "HMTX", "HHEA"}
    assert required.issubset(t.keys())
    assert not (
        {"fvar", "gvar", "GVAR"} | {tag.lower() for tag in required}
    ).intersection(t.keys())
    assert t["head"].unitsPerEm == 1000 and t["OS/2"].usWeightClass == 400
    check_line_metrics(t, inputs)
    assert t["name"].getDebugName(1) == family_name(target)
    assert t["name"].getDebugName(6) == stem(target)
    for tag, version in (("GSUB", 0x10002), ("GPOS", 0x10002), ("GDEF", 0x10004)):
        assert t[tag].table.Version == version
    order = t.getGlyphOrder()
    count = len(order)
    assert (
        count == t["MAXP"].numGlyphs == len(t["GLYF"].glyphs) == len(t["HMTX"].metrics)
    )
    offsets = t["LOCA"].locations
    assert count > 65535 and len(offsets) == count + 1
    assert offsets[0] == 0 and offsets[-1] == t.reader.tables["GLYF"].length
    assert all(a <= b for a, b in zip(offsets, offsets[1:]))
    expected = {}
    uvs = {}
    shared_defaults = {}
    start = samples = cubic_glyphs = 0
    pen = NullPen()
    for src in inputs:
        with TTFont(src) as f:
            assert "fvar" not in f and f["head"].unitsPerEm == 1000
            nominal = f.getBestCmap()
            for cp, name in nominal.items():
                expected.setdefault(cp, start + f.getGlyphID(name))
            for pair, gid in variation_sequences(f, start).items():
                cp, _ = pair
                if (
                    pair not in uvs
                    and gid != expected[cp]
                    and gid == start + f.getGlyphID(nominal[cp])
                ):
                    shared_defaults[pair] = gid
                uvs.setdefault(pair, gid)
            script = (
                Path(src).stem.removeprefix("Noto" + family).removesuffix("-Regular")
            )
            if script == "CJKjp":
                with TTFont(cjk_otf(family)) as otf:
                    assert variation_sequences(f) == variation_sequences(otf)
            for i, name in enumerate(f.getGlyphOrder(), start):
                advance, lsb = f["hmtx"].metrics[name]
                if script == "CJKjp":
                    # The advance comes from the TTF. The bearing follows the
                    # new outline, whose mixed segments must decode cleanly.
                    glyph = t["GLYF"][order[i]]
                    if glyph.numberOfContours:
                        glyph.draw(pen, t["GLYF"])
                        lsb = min(x for x, y in glyph.coordinates)
                        cubic_glyphs += any(flag & flagCubic for flag in glyph.flags)
                if t["HMTX"].metrics[order[i]] != (advance, lsb):
                    raise ValueError(f"Changed metrics at {src} {name} (gid {i})")
            samples += compare_shapes(src, path, script, start)
            start += f["maxp"].numGlyphs
    assert start == count
    assert bool(cubic_glyphs) == include_cjk
    actual = {cp: t.getGlyphID(name) for cp, name in t.getBestCmap().items()}
    assert expected == actual and max(actual.values()) < count
    assert uvs == variation_sequences(t)
    # Explicitly test sequences sharing a character with another input.
    for (cp, vs), gid in shared_defaults.items():
        row = shape(path, chr(cp) + chr(vs), "und", "--features=-locl")
        assert [g["g"] for g in row] == [gid], (path, cp, vs, gid, row)
    high = sum(gid >= 65536 for gid in actual.values())
    assert high > 0 and samples > 0
    subprocess.run([tool("hb-draw-all"), path, "ot"], check=True)
    return dict(
        file=str(path),
        inputs=len(inputs),
        glyphs=count,
        cjk_glyphs_with_cubics=cubic_glyphs,
        codepoints=len(actual),
        mapped_above_65535=high,
        variation_sequences=len(uvs),
        shaping_comparisons=samples,
        shared_defaults_checked_without_locl=len(shared_defaults),
        bytes=path.stat().st_size,
        sha256=sha256(path.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    os.chdir(ROOT)
    if not __debug__:
        raise SystemExit("Run without -O so all assertions are checked.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--all",
        action="store_true",
        help="Also check variable fonts and write verified.json",
    )
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=len(TARGETS)) as pool:
        results = list(pool.map(verify, TARGETS))
        if args.all:
            from check_variable import check

            results.extend(pool.map(check, TARGETS))
    report = json.dumps(results, indent=2)
    print(report)
    if args.all:
        Path("verified.json").write_text(report + "\n")
