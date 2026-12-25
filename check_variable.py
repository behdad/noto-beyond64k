#!/usr/bin/env python3
"""Compare variable font shaping with the corresponding inputs."""

from hashlib import sha256
import os
from pathlib import Path

import variable
import verify
from fontTools.ttLib import TTFont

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


def check(target):
    os.chdir(variable.build.ROOT)
    font = Path(variable.stem(target) + ".ttf")
    family, cjk = variable.build.TARGETS[target]
    original = Path(variable.build.stem(target) + ".lst").read_text().splitlines()
    sources = font.with_suffix(".lst").read_text().splitlines()
    start = tests = variable_inputs = 0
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
        for text, lang, weight, features in samples(script):
            opts = [f"--variations=wght={weight}", "--show-extents", *features]
            expected = verify.shape(src, text, lang, *opts)
            actual = verify.shape(font, text, lang, *opts)
            assert expected and all(item["g"] for item in expected), (src, text)
            for item in expected:
                item["g"] += start
            if actual != expected:
                raise ValueError((src, weight, lang, text, features, expected, actual))
            tests += 1
        with TTFont(src) as f:
            variable_inputs += "fvar" in f
            for cp, name in f.getBestCmap().items():
                expected_map.setdefault(cp, start + f.getGlyphID(name))
            for key, gid in verify.variation_sequences(f, start).items():
                expected_sequences.setdefault(key, gid)
            start += f["maxp"].numGlyphs
    assert start == count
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
