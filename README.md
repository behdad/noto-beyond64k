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
enabled Beyond64K and cubic outlines by default. In December,
[Noto Beyond64K 0.7.0](https://github.com/behdad/noto-beyond64k/releases/tag/0.7.0)
put all four features to work in variable Sans and Serif with CJK.
Sans now fits 180,497 glyphs in a 14.7 MiB web font.

## Variable fonts

One weight slider runs from Regular (400) to Bold (700) for CJK, Latin,
Arabic, Tamil and other scripts. Serif uses Noto Naskh Arabic. Set `wght`
and leave the hidden axes at their defaults. CJK defaults to Japanese forms.
Set the text language to select regional variants.

| Font | TTF | WOFF2 | Glyphs | Unicode code points | Variable inputs |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Sans](proofs/Sans.png) | [36.7 MiB](https://github.com/behdad/noto-beyond64k/releases/download/0.7.1/NotoSansBeyond64K.ttf) | [14.7 MiB](https://github.com/behdad/noto-beyond64k/releases/download/0.7.1/NotoSansBeyond64K.woff2) | 180,497 | 70,920 | [28 of 177](NotoSansBeyond64K.lst) |
| [Serif](proofs/Serif.png) | [30.5 MiB](https://github.com/behdad/noto-beyond64k/releases/download/0.7.1/NotoSerifBeyond64K.ttf) | [15.0 MiB](https://github.com/behdad/noto-beyond64k/releases/download/0.7.1/NotoSerifBeyond64K.woff2) | 108,170 | 59,688 | [29 of 40](NotoSerifBeyond64K.lst) |

The remaining 149 Sans inputs and 11 Serif inputs stay at Regular.
Together, the fonts are **47.46 MiB smaller as TTF** and
**14.48 MiB smaller as WOFF2** than in [0.6.0](https://github.com/behdad/noto-beyond64k/releases/tag/0.6.0).
The [speed measurements](#speed) show the tradeoff between loading the
font and drawing the text.

## Speed

**Loading the font and drawing 1,000 different Han characters took
21% less time in Sans and 37% less in Serif** in our optimized Chromium
build. Both fonts load faster. Drawing a new ideograph takes longer
because the renderer assembles its parts. The browser can reuse a glyph
it has already drawn at the same size and weight.

### First page in Chromium

| Font | Load from memory | First draw | Total |
| --- | ---: | ---: | ---: |
| Sans 0.6.0 | 416 ms | 45 ms | 462 ms |
| Sans 0.7.1 | 281 ms | 84 ms | 366 ms |
| Serif 0.6.0 | 474 ms | 54 ms | 528 ms |
| Serif 0.7.1 | 239 ms | 95 ms | 334 ms |

The [benchmark](demo/README.md#browser-benchmark) starts with WOFF2 bytes
in memory, excluding download time. It loads the font, draws U+4E00
through U+51E7 on a canvas at 32 px and weight 400, then reads the pixels
back. We used a release build of patched Chromium 162.0.8240.0 on a
Ryzen 9 5900X running Linux. Each column is the median of seven runs, so
the first two columns may not add up to the third. Reversing the order
of the two releases gave the same percentages after rounding.

### Download, decode and rasterization

The measurements below compare 0.6.0 with 0.7.0, which introduced
`VARC`. The new names in 0.7.1 leave the outlines, metrics, variations
and layout unchanged.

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

On the same machine, decode times are medians of seven runs of
[Google’s WOFF2 decoder](https://github.com/behdad/noto-cjk-varclaudia/blob/0.3.0/tools/unwoff.cc).
The last two columns are separate FreeType 2.15.0 operations at weight 400.
Each is the median of three `ftbench` runs over the CJK glyph range,
unhinted. A glyph load includes assembling and interpolating its parts.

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
See the [0.7.1 compatibility notes](https://github.com/behdad/noto-beyond64k/releases/tag/0.7.1)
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
