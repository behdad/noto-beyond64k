# Noto Beyond64K

Three experimental Noto fonts for testing 24-bit glyph IDs in text shaping
and rendering. All three are static Regular fonts for horizontal text.

[Download the fonts](https://github.com/behdad/noto-beyond64k/releases/latest)
or [build them from source](#build).

| Font | Glyphs | Unicode code points | Code points with glyph IDs above 65,535 | Source fonts |
| --- | ---: | ---: | ---: | ---: |
| [Sans](proofs/Sans.png) | 178,783 | 70,920 | 50,209 | [177](NotoSansBeyond64K-Regular.lst) |
| [Serif](proofs/Serif.png) | 105,839 | 59,688 | 26,753 | [40](NotoSerifBeyond64K-Regular.lst) |
| Sans without CJK | 113,248 | 27,446 | 6,735 | [176](NotoSansBeyond64KNoCJK-Regular.lst) |

Both Sans fonts use the same glyph IDs for their shared glyphs. Try Tamil
in either Sans font or Arabic in Serif (Noto Naskh Arabic) to exercise
high glyph IDs. CJK defaults to Japanese forms. Set the language to
select regional variants.

## Variable Sans experiment

This branch adds a weight axis from 400 to 700 to Sans without CJK.
27 of the 176 inputs vary, including Latin, Arabic and Tamil. The other
inputs stay at Regular. The prototype covers the same 27,446 code points
as the static font, with a different glyph order.

From a clone of this repository, run

```sh
git switch experiment/wght
./fetch.sh
./variable.py
./check_variable.py
hb-shape NotoSansBeyond64KVariable.ttf 'தமிழ்' --variations=wght=550
```

## Try it

[HarfBuzz 15.0.0](https://github.com/harfbuzz/harfbuzz/releases/tag/15.0.0)
enabled Beyond64K by default. Try shaping U+749B and U+749C in Serif
with Hong Kong Chinese localization.
The two glyph IDs fall on either side of the 16-bit limit.

```sh
hb-shape NotoSerifBeyond64K-Regular.ttf -u 749B,749C --language=zh-hk --no-glyph-names
# [65535=0+1000|65536=1+1000]

hb-shape NotoSansBeyond64K-Regular.ttf 'தமிழ்' --no-glyph-names
hb-shape NotoSerifBeyond64K-Regular.ttf 'السَّلَامُ' --no-glyph-names
hb-view NotoSansBeyond64K-Regular.ttf '東京都' --draw -o tokyo.png
```

The FreeType 2.15.0 and Fontations backends also work. Run
`hb-shape --list-font-funcs` to see which ones your build includes.
See the [0.1.0 compatibility notes](https://github.com/behdad/noto-beyond64k/releases/tag/0.1.0)
for tested versions and known limitations.

## Build

You’ll need Python 3.11+, Bash, Git, [FontTools](https://github.com/fonttools/fonttools)
and a [HarfBuzz](https://github.com/harfbuzz/harfbuzz) build with
`hb-subset`, `hb-shape`, `hb-draw-all` and `hb-view`. See [sources.txt](sources.txt)
for the tested revisions.

```sh
git clone https://github.com/behdad/noto-beyond64k.git
cd noto-beyond64k

# Adjust these paths to match your checkouts.
export FONTTOOLS="$HOME/fonttools"
export HB_BIN="$HOME/harfbuzz/build/util"
export PATH="$HB_BIN:$PATH"

./fetch.sh       # Download the latest Noto sources
./build.py       # Build all three fonts
./verify.py      # Check coverage, metrics, outlines and shaping
./proof.sh       # Render the sample images
```

To build a single font, run `./build.py --only sans`, `--only serif` or
`--only sans-no-cjk`. Verification requires all three fonts. The
[verification report](verified.json) includes file sizes and SHA-256 checksums.

## Licenses

The code uses the [MIT License](LICENSE). The fonts use the
[SIL Open Font License 1.1](OFL.txt), including [Noto CJK](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/LICENSE).
