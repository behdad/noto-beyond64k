# Noto Beyond64K

**Variable Sans and Serif with CJK each use every [Boring Expansion](https://github.com/harfbuzz/boring-expansion-spec#what-do-we-want-to-change)
feature in one font.** Both combine 24-bit glyph IDs (Beyond64K), cubic
curves in `GLYF`, variable composites (`VARC`) and `avar` version 2.

**[Try Noto Beyond64K in your browser](https://behdad.github.io/noto-beyond64k/)**

> [!WARNING]
> **Live text has only been verified in a custom Chromium build on Linux.**
> It includes the changes in [Chromium CL 9046265](https://chromium-review.googlesource.com/c/chromium/src/+/9046265/1)
> and the Skia, PDFium and OTS patches listed there. The CL alone won’t build
> with Chromium’s pinned dependencies. Stock Chrome 158 shows static proofs.
>
> Opening the specimen downloads **15.0 MiB** of WOFF2 for variable Serif with CJK.
> Each new font you select downloads another **5.3–15.0 MiB**.

These experimental Noto fonts are designed for horizontal text.
[Download all six fonts as TTF or WOFF2](https://github.com/behdad/noto-beyond64k/releases/latest)
or [build](#build) the [variable fonts](#variable-fonts) and [static fonts](#static-regular) from source.

## Technologies

The fonts exercise features of the [fifth edition of the Open Font Format](https://www.iso.org/standard/14496-22)
(OFF5, ISO/IEC 14496-22:2026).

- **Beyond64K** lets all six fonts address more than 65,535 glyphs using
  24-bit glyph IDs.
- **avar2** (`avar` version 2) lets [variable Serif and Sans with CJK](#variable-fonts)
  use one weight slider while preserving the weight curves of the individual
  source fonts.
- **Variable composites** (`VARC`) build CJK glyphs from shared parts in the
  two variable CJK fonts. [VARClaudia 0.3.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.3.0)
  supplies 59,609 composites in Sans and 59,474 in Serif.
- **Cubic Bézier curves in `GLYF`** let all four CJK fonts mix cubic and
  quadratic segments. Fewer points also mean fewer weight deltas in
  `GVAR`. Both Sans fonts without CJK use quadratic outlines.

## How we got here

Behdad Esfahbod introduced the Boring Expansion in his 2021 talk
[Better-Engineered Font Formats](https://behdad.org/doc/#better-engineered-font-formats).
The first problem in his [handwritten slides](https://behdad.org/doc/better-engineered-font-formats-2022-slides.pdf#page=4)
was `gid > 64k`. Two ideas behind his four proposals, cubic curves in
TrueType outlines and smart components, go back to his
[2015 OpenType wishlist](https://behdad.org/doc/opentype-be).

Rod Sheeter [summarized Esfahbod’s proposals in 2021](https://github.com/harfbuzz/boring-expansion-spec/blob/5ffd1b85390e23eb706d896b5e9de81345ba1d8d/README.md).
In 2022, Esfahbod [prototyped them in FontTools and HarfBuzz](https://behdad.org/doc/text2024/#heading-h.n8nlgi3jdmdc).
Dave Crossland, Esfahbod, Laurence Penney, Liam Quin and Sheeter
[submitted the proposals to ISO](https://github.com/harfbuzz/boring-expansion-spec/blob/main/iso_docs/WG03_otf-improvements.pdf)
in April 2023. At [ATypI Paris](https://behdad.org/doc/better-engineered-font-formats-2023-slides.pdf)
that year, Esfahbod and Crossland showed a merged Noto Sans with over
100,000 glyphs, even without CJK.

ISO published all four features in [OFF5](https://www.iso.org/standard/14496-22)
in July 2026. The rollout began in earnest when the standard became
[free to download on September 28](https://lists.aau.at/pipermail/mpeg-otspec/2026-September/003558.html).
On October 22, [HarfBuzz 15.0.0](https://github.com/harfbuzz/harfbuzz/releases/tag/15.0.0)
enabled Beyond64K and cubic outlines by default. In December,
[Noto Beyond64K 0.7.0](https://github.com/behdad/noto-beyond64k/releases/tag/0.7.0)
brought all four features together in both variable fonts with CJK.
Sans now fits 180,497 glyphs in a 14.7 MiB web font.

## Variable fonts

One weight slider runs from Regular (400) to Bold (700) for Latin, Arabic,
Tamil and other scripts. Both larger builds include variable CJK. Serif uses
Noto Naskh Arabic. Each build covers the same code points as its static
counterpart, with different glyph IDs.

| Font | TTF | WOFF2 | Glyphs | Unicode code points | Variable inputs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sans with CJK | 36.7 MiB | 14.7 MiB | 180,497 | 70,920 | [28 of 177](NotoSansBeyond64KVariableCJK.lst) |
| Serif with CJK | 30.5 MiB | 15.0 MiB | 108,170 | 59,688 | [29 of 40](NotoSerifBeyond64KVariable.lst) |
| Sans without CJK | 21.1 MiB | 6.0 MiB | 112,509 | 27,446 | [27 of 176](NotoSansBeyond64KVariable.lst) |

The remaining 11 Serif inputs and 149 Sans inputs stay at Regular.
The two variable CJK builds require both `avar` version 2 and `VARC`. Set
`wght` and leave the hidden axes at their defaults.

Together, the variable CJK fonts are **47.46 MiB smaller as TTF** and
**14.48 MiB smaller as WOFF2** than in [0.6.0](https://github.com/behdad/noto-beyond64k/releases/tag/0.6.0).
The [speed measurements](#speed) show the tradeoff between loading the
font and drawing the text.

## Static Regular

| Font | TTF | WOFF2 | Glyphs | Unicode code points | Code points with glyph IDs above 65,535 | Source fonts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Sans](proofs/Sans.png) | 36.6 MiB | 13.6 MiB | 178,783 | 70,920 | 50,209 | [177](NotoSansBeyond64K-Regular.lst) |
| [Serif](proofs/Serif.png) | 35.8 MiB | 15.0 MiB | 105,839 | 59,688 | 26,753 | [40](NotoSerifBeyond64K-Regular.lst) |
| Sans without CJK | 18.4 MiB | 5.3 MiB | 113,248 | 27,446 | 6,735 | [176](NotoSansBeyond64KNoCJK-Regular.lst) |

Both static Sans fonts use the same glyph IDs for their shared glyphs. Try Tamil
in either Sans font or Arabic in Serif (Noto Naskh Arabic) to exercise
high glyph IDs. CJK defaults to Japanese forms. Set the language to
select regional variants.

## Speed

**The variable CJK fonts load faster from WOFF2, but drawing each new
ideograph takes longer.** The browser can reuse a glyph it has already
drawn. Changing the weight makes it draw the glyph again.

| Font | WOFF2 download | WOFF2 decode | Load one CJK glyph | Rasterize it at 32 px |
| --- | ---: | ---: | ---: | ---: |
| Sans 0.6.0 | 19.6 MiB | 200 ms | 0.72 µs | 5.78 µs |
| Sans 0.7.0 | 14.7 MiB | 148 ms | 10.95 µs | 5.26 µs |
| Serif 0.6.0 | 24.6 MiB | 240 ms | 1.10 µs | 7.79 µs |
| Serif 0.7.0 | 15.0 MiB | 130 ms | 15.36 µs | 8.31 µs |

At 100 Mbit/s, the smaller downloads alone save about **0.41 seconds
for Sans** and **0.81 seconds for Serif**, assuming a steady transfer.
Even with the bytes already in memory, the time saved decoding WOFF2
covers the extra FreeType loading time for roughly 5,100 distinct CJK
glyphs in Sans or 7,700 in Serif.

These measurements use a Ryzen 9 5900X on Linux. Decode times are medians
of seven runs of [Google’s WOFF2 decoder](https://github.com/behdad/noto-cjk-varclaudia/blob/0.3.0/tools/unwoff.cc).
The last two columns are separate FreeType 2.15.0 operations at weight 400.
Each is the median of three `ftbench` runs over the CJK glyph range,
unhinted. A glyph load includes assembling and interpolating its parts.

### First page in Chromium

A page with 1,000 different Han characters puts the extra work up front.
In our [browser test](demo/README.md#browser-benchmark), the new fonts
were ready about a second sooner. Drawing all 1,000 characters took
longer, so the total increased by 0.65 s in Sans and 0.20 s in Serif.

| Font | Load from memory | First draw | Total |
| --- | ---: | ---: | ---: |
| Sans 0.6.0 | 2.33 s | 0.87 s | 3.10 s |
| Sans 0.7.0 | 1.36 s | 2.33 s | 3.75 s |
| Serif 0.6.0 | 2.40 s | 0.90 s | 3.34 s |
| Serif 0.7.0 | 1.06 s | 2.37 s | 3.54 s |

This was a **debug build of Chromium 162** on the same machine. The
[benchmark](demo/bench.cjs) starts with WOFF2 bytes in memory and draws
U+4E00 through U+51E7 on a canvas at 32 px and weight 400, then reads the
pixels back. Each column is the median of seven runs. Network transfer
time is excluded.

### Drawing every outline

Time in milliseconds to draw every glyph in each merged TTF once at weight
400, including the non-CJK glyphs and the reusable parts, without rasterizing.
These are median CPU times for seven runs of
[`hb-draw-all`](https://github.com/behdad/noto-cjk-varclaudia/blob/0.3.0/tools/bench.py)
on one core.

| Font | HarfBuzz 15.2.0 | FreeType 2.15.0 | Skrifa 0.50.0 |
| --- | ---: | ---: | ---: |
| Sans 0.6.0 | 94 | 154 | 145 |
| Sans 0.7.0 | 698 | 1,176 | 1,019 |
| Serif 0.6.0 | 104 | 167 | 157 |
| Serif 0.7.0 | 886 | 1,612 | 1,346 |

## Script-specific line metrics

The default line spacing comes from Noto Sans or Noto Serif. All six fonts
store each script’s ascender and descender in the horizontal
[`BASE` table](https://learn.microsoft.com/en-us/typography/opentype/spec/base).
For example, Sans uses 1069/−293 for Latin, 1374/−738 for Arabic and
1669/−1340 for Duployan, in units of 1/1000 em.

Call [`hb_ot_layout_get_font_extents2`](https://harfbuzz.github.io/harfbuzz-hb-ot-layout.html#hb-ot-layout-get-font-extents2)
with the script of each text run to read these values. Applications that
use font-wide metrics may need extra line spacing for tall scripts.

To try this in the [specimen](https://behdad.github.io/noto-beyond64k/), add
[Chromium CL 9050930](https://chromium-review.googlesource.com/c/chromium/src/+/9050930)
to the build above and launch with `--enable-features=FontScriptMetrics`.
This separate experiment uses HarfBuzz. At 64 px in Sans, type Latin and
Arabic on separate lines in the editor. The caret should grow from 87 px
to 135 px as you move from Latin to Arabic.

## Try it

The [browser specimen](https://behdad.github.io/noto-beyond64k/) lets you
edit text, change its language and animate the weight axis. You can also
[run it locally](demo/README.md).

[HarfBuzz 15.0.0](https://github.com/harfbuzz/harfbuzz/releases/tag/15.0.0)
enabled Beyond64K by default. Try shaping U+749B and U+749C in Serif
with Hong Kong Chinese localization.
The two glyph IDs fall on either side of the 16-bit limit. The variable
Serif specimen reaches the same IDs with 糨 (`zh-HK`) and 糪 (`zh-TW`).
For [Arabic joining and mark positioning](proofs/Arabic.png), set the language to `ar`.

```sh
hb-shape NotoSerifBeyond64K-Regular.ttf -u 749B,749C --language=zh-hk --no-glyph-names
# [65535=0+1000|65536=1+1000]

hb-shape NotoSansBeyond64K-Regular.ttf 'தமிழ்' --no-glyph-names
hb-shape NotoSerifBeyond64K-Regular.ttf 'السَّلَامُ' --language=ar --no-glyph-names
hb-view NotoSansBeyond64K-Regular.ttf 'السَّلَامُ' --language=ar --draw -o arabic.png
hb-view NotoSansBeyond64K-Regular.ttf '東京都' --draw -o tokyo.png
```

The FreeType 2.15.0 and Fontations backends also work. Run
`hb-shape --list-font-funcs` to see which ones your build includes.
See the [0.7.0 compatibility notes](https://github.com/behdad/noto-beyond64k/releases/tag/0.7.0)
for tested versions and known limitations.

## Build

You’ll need Python 3.11+, Bash, Git, [FontTools d6c5e83bf](https://github.com/fonttools/fonttools/commit/d6c5e83bfd2115ac099325bf0428d0247ce3d445)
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

./fetch.sh  # Fetch Noto sources and the pinned VARClaudia release
```

### Build variable fonts

The CJK inputs are the Japanese VARClaudia variable TTFs.
[`varclaudia.py`](varclaudia.py) checks their SHA-256 digests. The build
preserves the source outlines, variation deltas and 16 hidden component
axes. It maps the 400–700 slider to the original CJK weight coordinates
through `avar` version 2, so the parts keep their original shapes.

```sh
./variable.py --serif
./check_variable.py --serif
hb-shape NotoSerifBeyond64KVariable.ttf 'السَّلَامُ' --language=ar --variations=wght=550

./variable.py --cjk
./check_variable.py --cjk
hb-shape NotoSansBeyond64KVariableCJK.ttf '東京漢字骨' --language=ja --variations=wght=550

./variable.py
./check_variable.py
hb-shape NotoSansBeyond64KVariable.ttf 'தமிழ்' --variations=wght=550
```

### Build static fonts

The CJK outlines come from the Japanese Noto CJK Regular OTFs. FontTools
`cu2qu` fits a single quadratic where possible within one font unit before
rounding and keeps the other curves cubic. The matching TrueType instances
supply the glyph order, layout and advances.

```sh
./build.py       # Build the three static fonts
./verify.py      # Check coverage, metrics, outlines and shaping
./proof.sh       # Render the sample images
```

To build a single font, run `./build.py --only sans`, `--only serif` or
`--only sans-no-cjk`. Run `./verify.py` after building all three static fonts.

## Verify and package

After building all six fonts, run `./verify.py --all` to update the
[verification report](verified.json) with coverage, file sizes and SHA-256
checksums. To run the same checks and stage the release files in `dist/`,
install the Python `brotli` package and run `./package.sh`. This also builds
WOFF2 files and checks every decoded table against its TTF. To repeat only
the WOFF2 step, run `./webfonts.py` on the staged files.

For downloaded files, run `sha256sum -c SHA256SUMS` for the six TTFs or
`sha256sum -c WOFF2-SHA256SUMS` for the six web fonts.

## Licenses

The code uses the [MIT License](LICENSE). The fonts use the
[SIL Open Font License 1.1](OFL.txt), including [Noto CJK](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/LICENSE).
