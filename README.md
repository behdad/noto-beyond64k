# Noto Beyond64K

**Two variable fonts, each using every [Boring Expansion](https://github.com/harfbuzz/boring-expansion-spec#what-do-we-want-to-change)
feature.** Noto Sans and Noto Serif Beyond64K both include CJK and combine
24-bit glyph IDs, cubic curves in `GLYF`, variable composites (`VARC`) and
`avar` version 2.

**[Try Noto Beyond64K in your browser](https://behdad.github.io/noto-beyond64k/)**

> [!WARNING]
> **Live text has only been verified in a custom Chromium build on Linux.**
> It includes the changes in [Chromium CL 9046265](https://chromium-review.googlesource.com/c/chromium/src/+/9046265/1)
> and the Skia, PDFium and OTS patches listed there. The CL alone won’t build
> with Chromium’s pinned dependencies. Stock Chrome 158 shows static proofs.
>
> Opening the specimen downloads **15.0 MiB** for Serif at weight 600.
> Switching to Sans downloads another **14.7 MiB**. Moving the weight
> slider requires no additional downloads.

This technology preview is designed for horizontal text.
[Download both fonts as TTF or WOFF2](https://github.com/behdad/noto-beyond64k/releases/latest)
or [build them from source](#build).

## Technologies

The fonts exercise features of the [fifth edition of the Open Font Format](https://www.iso.org/standard/14496-22)
(ISO/IEC 14496-22:2026).

- **Beyond64K** lets both fonts address more than 65,535 glyphs using
  24-bit glyph IDs.
- **avar2** (`avar` version 2) lets [both fonts](#variable-fonts)
  use one weight slider while preserving the weight curves of the individual
  source fonts.
- **Variable composites** (`VARC`) build CJK glyphs from shared parts.
  [VARClaudia 0.3.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.3.0)
  supplies 59,609 composites in Sans and 59,474 in Serif.
- **Cubic Bézier curves in `GLYF`** let both fonts mix cubic and
  quadratic segments. Fewer points also mean fewer weight deltas in
  `GVAR`.

## How we got here

Behdad Esfahbod introduced the Boring Expansion in his 2021 talk
[Better-Engineered Font Formats](https://behdad.org/doc/#better-engineered-font-formats).
His [handwritten sketch](https://behdad.org/doc/?slide=4#better-engineered-font-formats)
of `gid > 64k` tackled the 65,535-glyph limit (Beyond64K). He also proposed
cubic curves in TrueType outlines, variable composites (`VARC`) and a way
to map one slider to multiple axes (`avar` version 2). Cubic curves and
the idea behind `VARC` date back to his [2015 OpenType wishlist](https://behdad.org/doc/opentype-be).

In 2022, Esfahbod [prototyped the four extensions in FontTools and HarfBuzz](https://behdad.org/doc/text2024/#heading-h.n8nlgi3jdmdc).
Dave Crossland, Esfahbod, Laurence Penney, Liam Quin and Rod Sheeter
[submitted the proposals to ISO](https://github.com/harfbuzz/boring-expansion-spec/blob/main/iso_docs/WG03_otf-improvements.pdf)
in April 2023. At [ATypI Paris](https://behdad.org/doc/better-engineered-font-formats-2023-slides.pdf)
that year, Esfahbod and Crossland showed a merged Noto Sans with over
100,000 glyphs, even without CJK.

In July 2026, ISO published the [fifth edition of the Open Font Format](https://www.iso.org/standard/14496-22)
with all four extensions. The rollout began in earnest when the standard became
[free to download on September 28](https://lists.aau.at/pipermail/mpeg-otspec/2026-September/003558.html).
On October 22, [HarfBuzz 15.0.0](https://github.com/harfbuzz/harfbuzz/releases/tag/15.0.0)
enabled Beyond64K and cubic outlines by default. Today, all four features
work together in Noto Sans and Noto Serif Beyond64K. Sans fits 180,497
glyphs, including CJK, in a 14.7 MiB web font.

## Variable fonts

One weight slider runs from Regular (400) to Bold (700) for CJK, Latin,
Arabic, Tamil and other scripts. Serif uses Noto Naskh Arabic. Set `wght`
and leave the hidden axes at their defaults. CJK defaults to Japanese forms.
Set the text language to select regional variants.

**↓ Smaller files download faster. ↑ More code points mean broader
coverage.** Glyph counts include regional forms and reusable parts, so
they can grow without adding characters.

| Font | TTF ↓ | WOFF2 ↓ | Glyphs | Unicode code points ↑ | Variable inputs |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Sans](proofs/Sans.png) | [36.7 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSansBeyond64K.ttf) | [14.7 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSansBeyond64K.woff2) | 180,497 | 70,920 | [28 of 177](NotoSansBeyond64K.lst) |
| [Serif](proofs/Serif.png) | [30.5 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSerifBeyond64K.ttf) | [15.0 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSerifBeyond64K.woff2) | 108,170 | 59,688 | [29 of 40](NotoSerifBeyond64K.lst) |

“Variable inputs” counts the source fonts that respond to the weight
slider. The remaining 149 Sans inputs and 11 Serif inputs stay at Regular.

## Speed

**Sharing CJK parts with `VARC` cuts the web font download by 38% for
Serif and 26% for Sans.** With the WOFF2 file already in memory,
Chromium took **37% less time for Serif and 22% less for Sans** to load
the font and draw 1,000 distinct Han characters.

### First page in Chromium

We built each font twice from the same sources. The unshared build stores
each CJK glyph’s contours directly. Both builds have the same character
coverage, weight range and layout features. Chromium used Skrifa for both.

**↓ Lower is better.** Each pair goes from unshared outlines to `VARC`.
Negative percentages are savings. The first row measures elapsed time
from loading the WOFF2 bytes in memory through drawing the text at 32 px.

| Metric ↓ | Serif, unshared → `VARC` | Change ↓ | Sans, unshared → `VARC` | Change ↓ |
| --- | ---: | ---: | ---: | ---: |
| **Load + first draw** | **494 → 310 ms** | **−37%** | **449 → 349 ms** | **−22%** |
| Font load | 440.9 → 231.2 ms | −48% | 403.3 → 276.6 ms | −31% |
| First draw alone | 52.6 → 78.2 ms | +49% | 45.0 → 73.1 ms | +62% |
| WOFF2 download | 24.0 → 15.0 MiB | −38% | 20.0 → 14.7 MiB | −26% |
| TTF size | 59.7 → 30.5 MiB | −49% | 52.0 → 36.7 MiB | −29% |

For Serif, sharing parts saved **210 ms** on loading and added **26 ms**
to the first draw. For Sans, it saved **127 ms** and added **28 ms**.
An immediate redraw took about 4 ms in all four cases.
Times are medians of 15 runs. We computed the changes before rounding
and measured the total separately, so the rows may not add up exactly.

### Drawing outlines

**HarfBuzz drew the `VARC` outlines fastest.** For 1,000 distinct Han
characters, Skrifa used **2.55 ms more CPU time for Serif and 2.13 ms
more for Sans** than HarfBuzz, a gap of 29–30%. Skrifa and FreeType
finished within 0.2 ms of each other in both families.

**↓ Lower times are faster.** Use the first two numeric columns to
compare renderers on the distributed fonts. A lower multiplier in the
last column means a smaller relative slowdown for that renderer.
Times are medians of 101 runs on one core at weight 400, excluding
font loading and rasterization.

| Font | Renderer | With `VARC` ↓ | vs. HarfBuzz with `VARC` ↓ | Unshared ↓ | `VARC` ÷ unshared ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| Serif | HarfBuzz | **8.76 ms** | 0% | 0.97 ms | 9.0× |
| Serif | FreeType | 11.16 ms | +27% | 1.77 ms | 6.3× |
| Serif | Skrifa | 11.31 ms | +29% | 1.41 ms | 8.0× |
| Sans | HarfBuzz | **7.01 ms** | 0% | 0.73 ms | 9.6× |
| Sans | FreeType | 8.95 ms | +28% | 1.39 ms | 6.4× |
| Sans | Skrifa | 9.14 ms | +30% | 1.07 ms | 8.5× |

For Serif, FreeType starts at 1.77 ms and HarfBuzz at 0.97 ms. That
higher starting time gives FreeType a smaller multiplier (6.3× versus
9.0×), even though it takes **2.40 ms longer** to draw the `VARC` outlines.

**How much does a faster renderer help in Chromium?** We tested the
same `VARC` fonts with and without [Fontations #2601](https://github.com/googlefonts/fontations/pull/2601).
The optimization cut Skrifa’s outline time by **22–25%**, Chromium’s
first draw by **12–14%**, and loading plus first draw by **4–5%**.
The [Skrifa measurements](demo/README.md#skrifa-in-chromium) show how
much of the gain reaches the browser.

See the [benchmark method](demo/README.md#browser-benchmark) and the
[development builds](demo/README.md#rendering-libraries) we tested.

## Script-specific line metrics

The default line spacing comes from Noto Sans or Noto Serif. Both fonts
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
enabled Beyond64K by default. In Serif, the Hong Kong form of 糨 and the
Taiwan form of 糪 straddle the 16-bit glyph limit. Try Tamil in Sans or
[Arabic joining and mark positioning](proofs/Arabic.png) in either font.

```sh
hb-shape NotoSerifBeyond64K.ttf '糨' --language=zh-HK --no-glyph-names
# [65535=0+1000]
hb-shape NotoSerifBeyond64K.ttf '糪' --language=zh-TW --no-glyph-names
# [65536=0+1000]

hb-shape NotoSansBeyond64K.ttf 'தமிழ்' --no-glyph-names
hb-shape NotoSerifBeyond64K.ttf 'السَّلَامُ' --language=ar --no-glyph-names
hb-view NotoSansBeyond64K.ttf 'السَّلَامُ' --language=ar --variations=wght=600 --draw -o arabic.png
hb-view NotoSansBeyond64K.ttf '東京都' --variations=wght=600 --draw -o tokyo.png
```

For Regular, use the default weight of 400. To remove the visible slider,
use `hb-subset` with [HarfBuzz #7081](https://github.com/harfbuzz/harfbuzz/pull/7081).
Earlier builds can change the width of the space in Japanese text like
`骨 骨`. With that fix, all 288,667 outlines and horizontal advances
matched at 400. The output retains the hidden axes and `VARC` for CJK.

```sh
hb-subset NotoSansBeyond64K.ttf --keep-everything --variations=wght=400 -o Sans400.ttf
hb-subset NotoSerifBeyond64K.ttf --keep-everything --variations=wght=400 -o Serif400.ttf
```

The FreeType 2.15.0 and Fontations backends also work. Run
`hb-shape --list-font-funcs` to see which ones your build includes.
See the [compatibility notes](https://github.com/behdad/noto-beyond64k/releases/latest)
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

./fetch.sh   # Fetch Noto and the pinned VARClaudia release
./build.py   # Build Sans and Serif
./verify.py  # Check both fonts and write verified.json
./proof.sh   # Render the samples at weight 600
```

Use `./build.py --only sans` or `./build.py --only serif` to rebuild one font.

The CJK inputs are the Japanese VARClaudia variable TTFs.
[`varclaudia.py`](varclaudia.py) checks their SHA-256 digests. The build
preserves the source outlines, variation deltas and 16 hidden component
axes. It maps the 400–700 slider to the original CJK weight coordinates
through `avar` version 2, so the parts keep their original shapes.

## Verify and package

Run `./verify.py` to update the
[verification report](verified.json) with coverage, file sizes and SHA-256
checksums. To run the same checks and stage the release files in `dist/`,
install the Python `brotli` package and run `./package.sh`. This also builds
WOFF2 files and checks every decoded table against its TTF. To repeat only
the WOFF2 step, run `./webfonts.py` on the staged files.

For downloaded files, run `sha256sum -c SHA256SUMS` for the TTFs or
`sha256sum -c WOFF2-SHA256SUMS` for the web fonts.

## Licenses

The code uses the [MIT License](LICENSE). The fonts use the
[SIL Open Font License 1.1](OFL.txt), including [Noto CJK](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/LICENSE).
