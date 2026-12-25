#!/usr/bin/env python3
"""Compare variable Sans shaping with each corresponding input."""

from pathlib import Path
import os
import variable
import verify
from fontTools.ttLib import TTFont


def check():
    os.chdir(variable.build.ROOT)
    font = variable.NAME + ".ttf"
    original = (
        Path(variable.build.stem("sans-no-cjk") + ".lst").read_text().splitlines()
    )
    sources = Path(variable.NAME + ".lst").read_text().splitlines()
    start = tests = 0
    weights = [400, 500, 550, 600, 700]
    with TTFont(font) as merged:
        assert "GVAR" in merged and "HVAR" in merged
        count = merged["MAXP"].numGlyphs
        (axis,) = merged["fvar"].axes
        assert axis.axisTag == "wght" and (
            axis.minValue,
            axis.defaultValue,
            axis.maxValue,
        ) == (400, 400, 700)
        mappings = {cp: merged.getGlyphID(g) for cp, g in merged.getBestCmap().items()}
        sequences = verify.variation_sequences(merged)
    expected_map = {}
    expected_sequences = {}
    for base, src in zip(original, sources, strict=True):
        script = Path(base).stem.removeprefix("NotoSans").removesuffix("-Regular")
        for text in verify.SAMPLES.get(script, ()):
            for weight in weights:
                opts = [f"--variations=wght={weight}"]
                expected = verify.shape(src, text, "und", *opts)
                actual = verify.shape(font, text, "und", *opts)
                assert expected and all(item["g"] for item in expected), (src, text)
                for item in expected:
                    item["g"] += start
                if actual != expected:
                    raise ValueError((src, weight, text, expected, actual))
                tests += 1
        with TTFont(src) as f:
            for cp, name in f.getBestCmap().items():
                expected_map.setdefault(cp, start + f.getGlyphID(name))
            for key, gid in verify.variation_sequences(f, start).items():
                expected_sequences.setdefault(key, gid)
            start += f["maxp"].numGlyphs
    assert start == count
    assert mappings == expected_map
    assert sequences == expected_sequences
    # Check an actual change above the 16-bit boundary.
    normal, bold = [
        verify.shape(font, "தமிழ்", "ta", f"--variations=wght={w}") for w in (400, 700)
    ]
    assert all(g["g"] > 65535 for g in normal)
    assert normal != bold
    print(tests, "shaping checks at", weights, "passed")


if __name__ == "__main__":
    check()
