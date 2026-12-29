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

## Benchmarks

The [timings](../README.md#speed) cover every entry in each font’s default
Unicode `cmap` at weight 400. The TTFs and WOFF2s have identical mappings.
We verified that the three native backends agree on every glyph ID.

Each pass over the 0.10.0 fonts visits 70,920 code points in Sans and
59,688 in Serif, in Unicode order. If several code points map to one
glyph, we draw it once for each code point. This includes spaces and other characters without ink. We skip
variation sequences and glyphs with no direct mapping. A renderer can
still draw those glyphs as parts of a composite.

For each font, the estimate per 1,000 is the total drawing time multiplied
by 1,000 and divided by the number of code points. Each code point carries
equal weight, so a particular language or passage can have a different cost.

### Outline benchmark

[bench-draw.cc](bench-draw.cc) uses `hb_face_collect_unicodes` to list the
mappings and resolves them to glyph IDs before timing. Each backend draws
the same sequence with empty callbacks on one CPU core. We rotate which
backend goes first, discard one warm-up per backend and report median CPU
time over nine passes. This excludes font loading, shaping and rasterization.

```sh
HB="$HOME/harfbuzz"
c++ -O2 -std=c++17 -I"$HB/src" demo/bench-draw.cc -L"$HB/build/src" \
  -Wl,-rpath,"$HB/build/src" -lharfbuzz -o /tmp/bench-draw
for family in Sans Serif; do
  taskset -c 5 /tmp/bench-draw "dist/Noto${family}Beyond64K.ttf"
done
```

### Browser benchmark

[bench.cjs](bench.cjs) uses the release WOFF2 files. Put them in `dist/`
and run this from the repository root with Playwright, Python, FontTools
and Brotli installed.

```sh
CHROMIUM="$HOME/chromium/src/out/BoringExpansionRelease/chrome" \
  node demo/bench.cjs dist/
```

Each run starts on a fresh page. Before timing, the script reads the
WOFF2 into memory and prepares the characters from its `cmap` with
FontTools. It times loading the web font, then drawing each character
separately with `fillText` at 32 px. A pixel readback flushes the canvas
before each reuse. These times include JavaScript, browser text layout
and rasterization. Chromium can apply shaping or fallback even for a
single character. We discard one warm-up and report median elapsed time
over five runs. The combined time is the median of the individual runs’
totals, so it can differ from the sum of the two medians.

### Rendering libraries

We used a Ryzen 9 5900X running Linux and optimized builds on December 28,
2026. We ran the outline benchmark on 0.9.0 immediately before 0.10.0
for each family. The original 0.9.0 timings were higher, with other
builds running on the machine.

Patched Chromium 162.0.8240.0 used `is_debug = false` and
`is_component_build = false`. Both the browser and native benchmarks
include Fontations #2597–#2602 and #2604–#2607. The newest three
changes speed up CFF2. The fonts here use `GLYF` and `GVAR` for outlines
and deltas.

| Library | Base commit | Changes included |
| --- | --- | --- |
| HarfBuzz | [6fd794a20](https://github.com/harfbuzz/harfbuzz/commit/6fd794a20a6be1055515747681fa5fe6d8659b94) | Includes [#7074](https://github.com/harfbuzz/harfbuzz/pull/7074) upstream |
| FreeType | [7f8530a61](https://gitlab.freedesktop.org/freetype/freetype/-/commit/7f8530a61d4619cccd20009ad41bcd578703d71f) | MRs !497–!511, including [!510](https://gitlab.freedesktop.org/freetype/freetype/-/merge_requests/510) for loading VARC components |
| Fontations | [47dc906e3](https://github.com/googlefonts/fontations/commit/47dc906e3a90de658fb91de56c12771ee08fd72b) | PRs #2597–#2602, [#2604](https://github.com/googlefonts/fontations/pull/2604), [#2605](https://github.com/googlefonts/fontations/pull/2605), [#2606](https://github.com/googlefonts/fontations/pull/2606) and [#2607](https://github.com/googlefonts/fontations/pull/2607) |

Build HarfBuzz with both the FreeType and Fontations backends enabled.
Check that `hb-shape --list-font-funcs` lists `ot`, `ft` and `fontations`.

### README charts

After updating the timing tables in [README.md](../README.md),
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
