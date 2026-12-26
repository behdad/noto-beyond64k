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
> Opening the specimen downloads **13.5 MiB** for Serif at weight 600.
> Switching to Sans downloads another **13.6 MiB**. Moving the weight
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
  [VARClaudia 0.5.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.5.0)
  supplies 76,504 composites in Sans and 71,583 in Serif. A component
  can itself be a composite, so characters can share whole groups of strokes.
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
work together in Noto Sans and Noto Serif Beyond64K. Sans fits 194,948
glyphs, including CJK, in a 13.6 MiB web font.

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
| [Sans](proofs/Sans.png) | [32.7 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSansBeyond64K.ttf) | [13.6 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSansBeyond64K.woff2) | 194,948 | 70,920 | [28 of 177](NotoSansBeyond64K.lst) |
| [Serif](proofs/Serif.png) | [25.3 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSerifBeyond64K.ttf) | [13.5 MiB](https://github.com/behdad/noto-beyond64k/releases/latest/download/NotoSerifBeyond64K.woff2) | 118,967 | 59,688 | [29 of 40](NotoSerifBeyond64K.lst) |

“Variable inputs” counts the source fonts that respond to the weight
slider. The remaining 149 Sans inputs and 11 Serif inputs stay at Regular.

## Speed

**Sharing CJK parts with `VARC` cuts the WOFF2 download by 44% for
Serif and 32% for Sans.** In patched Chromium, loading the font from memory
and drawing 1,000 distinct Han characters took **46% less time for Serif
and 27% less for Sans**.

### First page in Chromium

We built each font twice from the same sources. The unshared build stores
each CJK glyph’s contours directly. Both builds have the same character
coverage, weight range and layout features. Chromium used Skrifa for both.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="proofs/browser-dark.svg">
  <img src="proofs/browser.svg" alt="Compared with unshared outlines, VARC reduces downloads and total time in Chromium for both families. The first draw alone takes longer.">
</picture>

**↓ Lower is better.** Each panel has its own scale. The table compares
unshared outlines with `VARC`. Negative percentages are savings. The
first row measures elapsed time from loading the WOFF2 bytes in memory
through drawing the text at 32 px.

| Metric ↓ | Serif, unshared → `VARC` | Change ↓ | Sans, unshared → `VARC` | Change ↓ |
| --- | ---: | ---: | ---: | ---: |
| **Load + first draw** | **513.5 → 275.1 ms** | **−46%** | **464.8 → 337.3 ms** | **−27%** |
| Font load | 459.6 → 198.9 ms | −57% | 418.7 → 267.7 ms | −36% |
| First draw alone | 53.4 → 75.7 ms | +42% | 45.6 → 69.5 ms | +52% |
| WOFF2 download | 24.0 → 13.5 MiB | −44% | 20.0 → 13.6 MiB | −32% |
| TTF size | 59.7 → 25.3 MiB | −58% | 52.0 → 32.7 MiB | −37% |

Assembling glyphs from parts added 22–24 ms to the first draw. The smaller
files saved **261 ms** in font loading for Serif and **151 ms** for Sans.
An immediate redraw took about 4 ms. Times are medians of 15 runs. We
measured the total separately, so the rows may not add up exactly.

### Drawing outlines

**HarfBuzz and Skrifa finished within 0.12 ms of each other** on both
`VARC` fonts. Drawing 1,000 distinct Han characters took about 9 ms for
Serif and 7 ms for Sans. FreeType took 13–14% longer than HarfBuzz.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="proofs/outlines-dark.svg">
  <img src="proofs/outlines.svg" alt="CPU time for 1,000 Han outlines. HarfBuzz and Skrifa are close on both VARC fonts, followed by FreeType. Unshared outlines take less time in every renderer.">
</picture>

**↓ Lower times are faster.** Compare the first two numeric columns to
see which renderer draws the shared outlines fastest. The last column
shows how much more time each renderer needs relative to its own
unshared baseline. Times are medians of 101 runs on one core at weight
400, excluding font loading and rasterization.

| Font | Renderer | With `VARC` ↓ | vs. HarfBuzz with `VARC` ↓ | Unshared ↓ | `VARC` ÷ unshared ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| Serif | HarfBuzz | **8.88 ms** | 0% | 1.00 ms | 8.86× |
| Serif | Skrifa | 9.00 ms | +1.3% | 1.42 ms | 6.36× |
| Serif | FreeType | 10.07 ms | +13% | 2.04 ms | 4.93× |
| Sans | HarfBuzz | **6.94 ms** | 0% | 0.75 ms | 9.26× |
| Sans | Skrifa | 7.03 ms | +1.3% | 1.07 ms | 6.56× |
| Sans | FreeType | 7.90 ms | +14% | 1.61 ms | 4.91× |

FreeType has the smallest multiplier because it takes longer to draw the
unshared outlines. In Serif, it starts at 2.04 ms compared with 1.00 ms
for HarfBuzz. With `VARC`, FreeType still takes **1.19 ms longer**.

These measurements include [Fontations #2604](https://github.com/googlefonts/fontations/pull/2604).
It lets Skrifa skip axes that do not affect a component and reuse
precomputed reciprocals. That eliminated **98% of division operations**
and reduced the [instruction count](demo/README.md#skrifa-and-shared-peaks)
by 21% in this test.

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
enabled Beyond64K by default. Try Chinese in both families, Tamil in Sans
or [Arabic joining and mark positioning](proofs/Arabic.png) in either font.

```sh
hb-shape NotoSerifBeyond64K.ttf '璛璜' --language=zh-HK --no-glyph-names
hb-shape NotoSansBeyond64K.ttf 'தமிழ்' --no-glyph-names
hb-shape NotoSerifBeyond64K.ttf 'السَّلَامُ' --language=ar --no-glyph-names
hb-view NotoSansBeyond64K.ttf 'السَّلَامُ' --language=ar --variations=wght=600 --draw -o arabic.png
hb-view NotoSansBeyond64K.ttf '東京都' --variations=wght=600 --draw -o tokyo.png
```

For Regular, use the default weight of 400. To remove the visible slider,
use `hb-subset` with [HarfBuzz #7081](https://github.com/harfbuzz/harfbuzz/pull/7081).
Earlier builds can change the width of the space in Japanese text like
`骨 骨`. With that fix, all 313,915 outlines and horizontal advances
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

You’ll need Python 3.11+, Bash, Git, [FontTools a89e7bf45](https://github.com/fonttools/fonttools/commit/a89e7bf4592633529adc347bbbf2ad63c7ad2423)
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
