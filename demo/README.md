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
from 400 to 700. Green samples use glyph IDs above 65,535.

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
times. We repeated the test with the directory order reversed. The total
savings changed by less than half a percentage point in both families.

### Comparison fonts

We used the same source list, weight mapping, merger and WOFF2 compressor
for both builds. Only the CJK input differs. The comparison fonts store
each glyph’s contours directly. They are local benchmark inputs.

To reproduce them, work in a separate copy of the build directory.

1. Use [VARClaudia’s extraction and TTF tools](https://github.com/behdad/noto-cjk-varclaudia/tree/a959826f42971425a7eedfc3fa2ee7dec69a9161/tools)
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
Of the 1,000 benchmark characters, 995 in Sans and 991 in Serif use `VARC`.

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

### Skrifa and shared peaks

Each `VARC` component can set its own coordinates. A renderer that cached
the result for the whole font must recompute it when those coordinates
change. [Fontations #2604](https://github.com/googlefonts/fontations/pull/2604)
records the one or two axes that affect most shared peaks and precomputes
reciprocals for those axes. This lets Skrifa skip the other axes and
replace divisions with multiplications that preserve the exact rounding
of the original calculation.

We drew the same 1,000 characters at weight 400 in the Fontations backend
of HarfBuzz with and without #2604. Linux `perf` counted retired instructions
and division operations on one core over 36 passes with empty callbacks.
These counts cover the entire draw loop, including work outside Skrifa.

**↓ Lower is better.** Each row shows the effect of #2604 on a fixed font.

| Font | Instructions ↓ | Change ↓ | Division operations ↓ | Change ↓ |
| --- | ---: | ---: | ---: | ---: |
| Serif | 5.75 billion → 4.54 billion | −21% | 11.22 million → 0.25 million | −98% |
| Sans | 4.64 billion → 3.66 billion | −21% | 9.48 million → 0.23 million | −98% |

### Rendering libraries

Chromium uses Fontations for these fonts on Linux. We applied Fontations
PRs #2597–#2602 and [#2604](https://github.com/googlefonts/fontations/pull/2604)
to Chromium’s copies of `read-fonts` and `skrifa`.

The [native benchmarks](../README.md#drawing-outlines) used optimized
builds from December 26, 2026.

| Library | Base commit | Changes included |
| --- | --- | --- |
| HarfBuzz | [6fd794a20](https://github.com/harfbuzz/harfbuzz/commit/6fd794a20a6be1055515747681fa5fe6d8659b94) | Includes [#7074](https://github.com/harfbuzz/harfbuzz/pull/7074) upstream |
| FreeType | [7f8530a61](https://gitlab.freedesktop.org/freetype/freetype/-/commit/7f8530a61d4619cccd20009ad41bcd578703d71f) | MRs !497–!511, including [!510](https://gitlab.freedesktop.org/freetype/freetype/-/merge_requests/510) for loading VARC components |
| Fontations | [47dc906e3](https://github.com/googlefonts/fontations/commit/47dc906e3a90de658fb91de56c12771ee08fd72b) | PRs #2597–#2602 and [#2604](https://github.com/googlefonts/fontations/pull/2604), with [#2600](https://github.com/googlefonts/fontations/pull/2600) including #2598 |

Build HarfBuzz with both the FreeType and Fontations backends enabled.
Check that `hb-shape --list-font-funcs` lists `ot`, `ft` and `fontations`.

### README charts

After updating the timing and file size tables in [README.md](../README.md),
run `python3 demo/charts.py` to regenerate the light and dark SVGs in
`proofs/`. The charts read the table values directly.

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
