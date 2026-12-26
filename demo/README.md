# Browser specimen

For a local preview, use Python 3.11 or later from the repository root.
The release build uses WOFF2. You can also preview the uncompressed fonts
immediately after verification.

```sh
# Preview WOFF2 after running ./package.sh
python3 demo/build.py dist

# Preview TTF after running ./verify.py
python3 demo/build.py
```

Open `_site/index.html` directly or serve `_site/` as a static directory.
For release assets, pass `--tag TAG` to link to that release. Use
`--output DIR` to choose a different output directory. The builder checks
the SHA-256 hashes before copying the fonts. It reads `verified.json` and
`OFL.txt` from the source directory. If `WOFF2-SHA256SUMS` is present, all
the listed fonts must be available as WOFF2. The browser requests only
the selected font, starting with Serif at weight 600.

For live text, use a custom Chromium build with the changes in
[CL 9046265](https://chromium-review.googlesource.com/c/chromium/src/+/9046265/1)
and the Skia, PDFium and OTS patches it lists. We tested this build on
Linux. Both fonts use cubic and quadratic curves in `GLYF`, avar2 and VARC.

Drag **Weight** or choose **Play weight** to vary the visible `wght` axis
from 400 to 700. Green samples
exercise glyph IDs above 65,535. In Serif, the adjacent IDs 65,535 and 65,536
come from 糨 with `zh-HK` and 糪 with `zh-TW`. Recheck these
forms if the glyph order changes.

The editable line starts with السَّلَامُ. Switch between Arabic and Default
to check joining and mark positioning. Text outside the selected font’s
coverage can use browser fallback.

The editor uses `line-height: normal`. To try script-specific metrics, also
apply [CL 9050930](https://chromium-review.googlesource.com/c/chromium/src/+/9050930)
and run with HarfBuzz and `--enable-features=FontScriptMetrics`. At 64 px,
Sans gives Latin an 87 px caret and Arabic a 135 px caret. The sample grid
keeps its fixed line spacing.

## Browser benchmark

The [first-page comparison](../README.md#first-page-in-chromium) uses two
builds of each font. Put the [unshared fonts](#comparison-fonts) in
`flat/` and the distributed fonts in `dist/`, using the same filenames.
With Playwright installed, run this from the repository root.

```sh
CHROMIUM="$HOME/chromium/src/out/BoringExpansionRelease/chrome" \
  node demo/bench.cjs flat/ dist/
```

The script reports percentage changes relative to the first directory.
Pass just `dist/` to time the distributed fonts alone. We used patched
Chromium 162.0.8240.0 with the [Fontations changes](#rendering-libraries)
below, `is_debug = false` and `is_component_build = false` on a Ryzen 9
5900X running Linux.

Each sample starts on a fresh page with the WOFF2 bytes in memory.
The timer covers loading the font, drawing U+4E00 through U+51E7 on a
canvas at 32 px and weight 400, and reading the pixels back. We then
clear the canvas, time an immediate redraw separately and check that
its pixels match. We alternate the order, discard one warm-up per file
and compare medians of 15 runs. The total is the median of the combined
times. Reversing the starting order changed the total savings by less
than one percentage point for each family.

### Comparison fonts

We used the same source list, weight mapping, merger and WOFF2 compressor
for both builds. Only the CJK input differs. The comparison fonts store
each glyph’s contours directly. They are local benchmark inputs.

To reproduce them, work in a separate copy of the build directory.

1. Use [VARClaudia’s extraction and TTF tools](https://github.com/behdad/noto-cjk-varclaudia/tree/0.3.0/tools)
   with the Japanese variable OTFs from [Noto CJK](https://github.com/notofonts/noto-cjk/tree/f8d157532fbfaeda587e826d4cd5b21a49186f7c).
   Run `extract.py` to get the contours at both masters.
2. In VARClaudia’s `tools/build.py`, set `NAX = 0` and give the builder an
   empty plan with empty `plan`, `models`, `smodels` and `strokes` dictionaries.
   Skip the unused `fd` assignment that calls `max(cs, ...)`, the `VARC`
   construction block and the assignment to `shapes["VARC"]`. Use the
   default TTF settings. This keeps the mixed cubic and quadratic fitting
   for whole contours. The shared parts in the distributed fonts have
   their own fitting tolerance, so the two builds can differ slightly
   in outline coordinates.
3. In this project’s `build.py`, use those TTFs as the CJK inputs with
   filenames like `NotoSansCJKjp-Variable.ttf`. Set
   `curves[weight_axes.CJK_AXIS] = cjk_variable.weight_curve(f)` in place of
   `add_axes` and skip the two statements that transfer `VARC`. Merge with
   `build.py` and compress with `woff2.compress(..., transform_tables=set())`.

We mapped the glyph IDs back to the same source glyphs and checked every
Unicode mapping and variation sequence. All 458 shaping samples matched.
In each family, 994 of the 1,000 benchmark characters use `VARC`.

### Outline benchmark

[bench-draw.cc](bench-draw.cc) times the same 1,000 characters at weight
400 on one CPU core. It looks up the glyphs before timing and draws each
outline once with empty callbacks. It rotates the backend order, alternates
the two fonts and takes the median CPU time over 101 runs after a warm-up.
The first ratio uses the same backend without `VARC` as its baseline.
The second uses HarfBuzz with `VARC`.

```sh
HB="$HOME/harfbuzz"
c++ -O2 -std=c++17 -I"$HB/src" demo/bench-draw.cc -L"$HB/build/src" \
  -Wl,-rpath,"$HB/build/src" -lharfbuzz -o /tmp/bench-draw
for family in Serif Sans; do
  font="Noto${family}Beyond64K.ttf"
  taskset -c 5 /tmp/bench-draw "flat/$font" "dist/$font"
done
```

### Skrifa in Chromium

How much does an optimization in Skrifa change what a reader waits for?
We held the distributed `VARC` fonts fixed and built the rendering libraries
with and without [Fontations #2601](https://github.com/googlefonts/fontations/pull/2601)
at [808335d39](https://github.com/googlefonts/fontations/commit/808335d39e768202269de721d50c6c5cf1d400c1).
This change speeds up the calculation of point positions in variable
outlines. All other patches stayed in place.

**↓ Lower is faster.** Each pair goes from the build without #2601 to
the build with it. Negative percentages show the time saved.

| Measurement ↓ | Serif, without → with | Change ↓ | Sans, without → with | Change ↓ |
| --- | ---: | ---: | ---: | ---: |
| Chromium load + first draw | 326.1 → 311.2 ms | **−5%** | 355.8 → 342.6 ms | **−4%** |
| Chromium first draw alone | 92.4 → 79.1 ms | −14% | 81.8 → 71.8 ms | −12% |
| Skrifa outlines alone | 15.82 → 11.92 ms | −25% | 12.18 → 9.49 ms | −22% |

These are separate runs of the same 1,000-character workload. The native
test measured CPU time on one core over 101 paired runs. HarfBuzz served
as a control and its median changed by less than 1%. The Chromium test
alternated builds over 21 pairs of fresh pages and measured elapsed time.
The optimized build drew the text faster in every pair. The canvas pixels
matched in both families. The rows overlap and should not be added.

With the patch, two functions that calculate and apply point deltas
(`simple_deltas` and `accumulate_dense_deltas`) accounted for 63–64% of
sampled CPU cycles in the native Skrifa test. We sampled user-space cycles
with Linux `perf` while drawing the same outlines repeatedly. This share
measures where Skrifa spends time. Comparing it with HarfBuzz requires
accounting for the equivalent work in both implementations.

### Rendering libraries

Chromium uses Fontations for these fonts on Linux. We applied Fontations
PRs #2597–#2602 to Chromium’s copies of `read-fonts` and `skrifa`, including
the [`GVAR` optimization](https://github.com/googlefonts/fontations/pull/2601).

The [native benchmarks](../README.md#drawing-outlines) used optimized
builds from December 26, 2026.

| Library | Base commit | Changes included |
| --- | --- | --- |
| HarfBuzz | [6fd794a20](https://github.com/harfbuzz/harfbuzz/commit/6fd794a20a6be1055515747681fa5fe6d8659b94) | Includes [#7074](https://github.com/harfbuzz/harfbuzz/pull/7074) upstream |
| FreeType | [7f8530a61](https://gitlab.freedesktop.org/freetype/freetype/-/commit/7f8530a61d4619cccd20009ad41bcd578703d71f) | MRs !497–!505, including [!500](https://gitlab.freedesktop.org/freetype/freetype/-/merge_requests/500) and [!503](https://gitlab.freedesktop.org/freetype/freetype/-/merge_requests/503) |
| Fontations | [47dc906e3](https://github.com/googlefonts/fontations/commit/47dc906e3a90de658fb91de56c12771ee08fd72b) | PRs #2597–#2602, with [#2600](https://github.com/googlefonts/fontations/pull/2600) including #2598 |

Build HarfBuzz with both the FreeType and Fontations backends enabled.
Check that `hb-shape --list-font-funcs` lists `ot`, `ft` and `fontations`.

## GitHub Pages

[Try the live specimen](https://behdad.github.io/noto-beyond64k/). The
[Pages workflow](../.github/workflows/pages.yml) builds from the latest
stable release when a release is published or the specimen changes on
`main`. You can also run it manually from Actions. It downloads the WOFF2 files,
checksums, license and verification report. The TTF links point to the
same release. Both formats stay out of Git.

The `github-pages` environment allows deployments from `main` and release
tags matching `*.*.*`. Browsers that cannot load a Beyond64K font can view
the proofs at weight 600 and download the fonts.
