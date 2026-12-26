#!/usr/bin/env python3
"""Compare variable font shaping with the corresponding inputs."""

from hashlib import sha256
import os
from pathlib import Path

import variable
import verify
import cjk_variable
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagCubic

WEIGHTS = (400, 500, 550, 600, 700)


def samples(script):
    for text in verify.SAMPLES.get(script, ()):
        for lang in verify.sample_languages(script, text):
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
    for path in sources:
        with TTFont(path, lazy=True) as source:
            if "fvar" not in source:
                continue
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
    assert matched == tags


def check_cjk(merged, source, family, start, sample_gids):
    """Check every advance, indexed delta and bearing, and sample the CFF2 ink."""
    order = merged.getGlyphOrder()
    glyf = merged["GLYF"]
    variations = merged["GVAR"].variations
    original = source["gvar"].variations
    cubic = 0

    def phantom(tuples):
        if not tuples:
            return [(0, 0)] * 4
        (v,) = tuples
        return [p or (0, 0) for p in v.coordinates[-4:]]

    for i, old in enumerate(source.getGlyphOrder(), start):
        name = order[i]
        glyph = glyf[name]
        advance, lsb = merged["HMTX"].metrics[name]
        assert advance == source["hmtx"].metrics[old][0]
        if glyph.numberOfContours:
            assert glyph.numberOfContours > 0 and glyph.xMin == lsb
            cubic += flagCubic in glyph.flags
        assert phantom(variations[name]) == phantom(original[old]), old
        if variations[name]:
            (v,) = variations[name]
            assert v.axes == {"CJKW": cjk_variable.SUPPORT}
            assert len(v.coordinates) == len(getattr(glyph, "flags", ())) + 4
    assert cubic > 0

    def bounds(gs, name):
        pen = BoundsPen(gs)
        gs[name].draw(pen)
        return pen.bounds

    with TTFont(cjk_variable.source_path(family)) as cff:
        assert verify.variation_sequences(cff) == verify.variation_sequences(source)
        for weight in WEIGHTS:
            location = {"wght": weight}
            expected = cff.getGlyphSet(location=location)
            actual = merged.getGlyphSet(location=location)
            for gid in sample_gids:
                a = bounds(expected, cff.getGlyphName(gid))
                b = bounds(actual, order[start + gid])
                # One unit for fitting, plus integer point and axis rounding.
                assert a == b or (
                    a and b and max(abs(x - y) for x, y in zip(a, b)) <= 2
                ), (family, gid, weight, a, b)
    return cubic


def check(target):
    os.chdir(variable.build.ROOT)
    font = Path(variable.stem(target) + ".ttf")
    family, cjk = variable.build.TARGETS[target]
    original = Path(variable.build.stem(target) + ".lst").read_text().splitlines()
    sources = font.with_suffix(".lst").read_text().splitlines()
    start = tests = variable_inputs = cubic = 0
    with TTFont(font, checkChecksums=2) as merged:
        for tag in merged.reader.keys():
            merged.reader[tag]
        assert "GVAR" in merged and "HVAR" in merged
        verify.check_line_metrics(merged, sources)
        count = merged["MAXP"].numGlyphs
        axes = merged["fvar"].axes
        assert all(a.flags & 1 for a in axes[1:])
        assert not axes[0].flags & 1
        assert merged["name"].getDebugName(1) == variable.family_name(target)
        assert merged["name"].getDebugName(6) == font.stem
        axis = axes[0]
        assert axis.axisTag == "wght" and (
            axis.minValue,
            axis.defaultValue,
            axis.maxValue,
        ) == (400, 400, 700)
        if cjk:
            assert "CJKW" in merged["fvar"].getAxes()
            assert merged["avar"].majorVersion == 2
        else:
            assert len(axes) == 1
        check_weight_curves(merged, sources)
        mappings = {cp: merged.getGlyphID(g) for cp, g in merged.getBestCmap().items()}
        sequences = verify.variation_sequences(merged)
    expected_map = {}
    expected_sequences = {}
    for base, src in zip(original, sources, strict=True):
        script = Path(base).stem.removeprefix("Noto" + family).removesuffix("-Regular")
        sample_gids = set()
        for text, lang, weight, features in samples(script):
            opts = [f"--variations=wght={weight}", *features]
            # Cubic control bounds can differ from those in the quadratic
            # layout source. Compare the actual ink with CFF2 separately.
            if script != "CJKjp":
                opts.append("--show-extents")
            expected = verify.shape(src, text, lang, *opts)
            actual = verify.shape(font, text, lang, *opts)
            assert expected and all(item["g"] for item in expected), (src, text)
            for item in expected:
                if script == "CJKjp":
                    sample_gids.add(item["g"])
                item["g"] += start
            if actual != expected:
                raise ValueError((src, weight, lang, text, features, expected, actual))
            tests += 1
        with TTFont(src) as f:
            if script == "CJKjp":
                with TTFont(font) as output:
                    cubic = check_cjk(output, f, family, start, sample_gids)
            variable_inputs += "fvar" in f
            for cp, name in f.getBestCmap().items():
                expected_map.setdefault(cp, start + f.getGlyphID(name))
            for key, gid in verify.variation_sequences(f, start).items():
                expected_sequences.setdefault(key, gid)
            start += f["maxp"].numGlyphs
    assert start == count
    assert bool(cubic) == cjk
    assert mappings == expected_map
    assert sequences == expected_sequences
    # Check actual outline or metric changes above the 16-bit boundary.
    high_glyphs = [("السَّلَامُ", "ar")] if target == "serif" else [("தமிழ்", "ta")]
    if cjk:
        high_glyphs.append(("骨", "ja"))
    for text, lang in high_glyphs:
        normal, bold = [
            verify.shape(font, text, lang, "--show-extents", f"--variations=wght={w}")
            for w in (400, 700)
        ]
        assert all(g["g"] > 65535 for g in normal)
        assert normal != bold
    return dict(
        file=str(font),
        inputs=len(sources),
        variable_inputs=variable_inputs,
        glyphs=count,
        cjk_glyphs_with_cubics=cubic,
        codepoints=len(mappings),
        mapped_above_65535=sum(gid > 65535 for gid in mappings.values()),
        variation_sequences=len(sequences),
        shaping_comparisons=tests,
        bytes=font.stat().st_size,
        sha256=sha256(font.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so all assertions are checked.")
    result = check(variable.parse_target(__doc__))
    print(
        f"{result['file']}: {result['glyphs']:,} glyphs and "
        f"{result['shaping_comparisons']} shaping comparisons passed"
    )
