# Noto Beyond64K

Experimental Noto fonts for testing 24-bit glyph IDs in horizontal text.
[Download the three Regular fonts and two variable Sans fonts](https://github.com/behdad/noto-beyond64k/releases/latest)
or build the [static fonts](#build) and [variable Sans](#variable-sans) from source.

## Technologies

Both Beyond64K and avar2 are part of the [fifth edition of the Open Font Format](https://www.iso.org/standard/14496-22)
(OFF5, ISO/IEC 14496-22:2026).

- **Beyond64K** lets all five fonts address more than 65,535 glyphs using
  24-bit glyph IDs.
- **avar2** (`avar` version 2) lets [Variable Sans with CJK](#variable-sans)
  use one weight slider while preserving the distinct weight curves of
  Noto Sans and Noto Sans CJK.

## Static Regular

| Font | File size | Glyphs | Unicode code points | Code points with glyph IDs above 65,535 | Source fonts |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Sans](proofs/Sans.png) | 38.8 MiB | 178,783 | 70,920 | 50,209 | [177](NotoSansBeyond64K-Regular.lst) |
| [Serif](proofs/Serif.png) | 41.5 MiB | 105,839 | 59,688 | 26,753 | [40](NotoSerifBeyond64K-Regular.lst) |
| Sans without CJK | 18.4 MiB | 113,248 | 27,446 | 6,735 | [176](NotoSansBeyond64KNoCJK-Regular.lst) |

Both static Sans fonts use the same glyph IDs for their shared glyphs. Try Tamil
in either Sans font or Arabic in Serif (Noto Naskh Arabic) to exercise
high glyph IDs. CJK defaults to Japanese forms. Set the language to
select regional variants.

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
See the [0.2.0 compatibility notes](https://github.com/behdad/noto-beyond64k/releases/tag/0.2.0)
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
./build.py       # Build the three static fonts
./verify.py      # Check coverage, metrics, outlines and shaping
./proof.sh       # Render the sample images
```

To build a single font, run `./build.py --only sans`, `--only serif` or
`--only sans-no-cjk`. Run `./verify.py` after building all three static fonts.

## Variable Sans

One weight slider runs from Regular (400) to Bold (700) for Latin, Arabic,
Tamil and other scripts, including CJK in the larger build. The remaining
149 inputs stay at Regular. Each build covers the same code points as its static
counterpart, with different glyph IDs.

| Font | File size | Glyphs | Unicode code points | Variable inputs |
| --- | ---: | ---: | ---: | ---: |
| Sans with CJK | 55.6 MiB | 178,044 | 70,920 | [28 of 177](NotoSansBeyond64KVariableCJK.lst) |
| Sans without CJK | 21.1 MiB | 112,509 | 27,446 | [27 of 176](NotoSansBeyond64KVariable.lst) |

The CJK build needs `avar` version 2 support. Set `wght` and leave the
hidden `CJKW` axis at its default.

Use [FontTools aec029434](https://github.com/fonttools/fonttools/commit/aec029434654acf5f797cc6e17c5771132294979)
or later for the variable builds.
Follow the [build instructions](#build) through `./fetch.sh`, then run

```sh
./variable.py --cjk
./check_variable.py --cjk
hb-shape NotoSansBeyond64KVariableCJK.ttf '東京漢字骨' --language=ja --variations=wght=550

./variable.py
./check_variable.py
hb-shape NotoSansBeyond64KVariable.ttf 'தமிழ்' --variations=wght=550
```

## Verify and package

After building all five fonts, run `./verify.py --all` to update the
[verification report](verified.json) with coverage, file sizes and SHA-256
checksums. To run the same checks and stage the release files in `dist/`,
use `./package.sh`.

## Licenses

The code uses the [MIT License](LICENSE). The fonts use the
[SIL Open Font License 1.1](OFL.txt), including [Noto CJK](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/LICENSE).
