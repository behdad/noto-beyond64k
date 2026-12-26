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

To repeat the [first-page timings](../README.md#first-page-in-chromium),
use Node.js with Playwright installed and point `CHROMIUM` at the patched
executable with the [Fontations changes](#rendering-libraries) below.
We used Chromium 162.0.8240.0 with `is_debug = false` and
`is_component_build = false`. Run the benchmark from the repository root
with both WOFF2 files in `dist/`. It uses weight 400 throughout. The
interactive specimen starts at weight 600.

```sh
CHROMIUM="$HOME/chromium/src/out/BoringExpansionRelease/chrome" \
  node demo/bench.cjs dist/
```

The script opens a fresh page for each sample, reads the file into memory,
then times font loading and the first canvas draw separately. It discards
one warm-up per file and prints the median of seven runs.

### Rendering libraries

Chromium uses Fontations for these fonts on Linux. We applied Fontations
PRs #2597–#2602 to Chromium’s copies of `read-fonts` and `skrifa`, including
the [`GVAR` optimization](https://github.com/googlefonts/fontations/pull/2601).

The [native benchmarks](../README.md#drawing-every-outline) used optimized
builds from December 26, 2026.

| Library | Base commit | Changes included |
| --- | --- | --- |
| HarfBuzz | [6fd794a20](https://github.com/harfbuzz/harfbuzz/commit/6fd794a20a6be1055515747681fa5fe6d8659b94) | Includes [#7074](https://github.com/harfbuzz/harfbuzz/pull/7074) upstream |
| FreeType | [7f8530a61](https://gitlab.freedesktop.org/freetype/freetype/-/commit/7f8530a61d4619cccd20009ad41bcd578703d71f) | MRs !497–!505, including [!500](https://gitlab.freedesktop.org/freetype/freetype/-/merge_requests/500) and [!503](https://gitlab.freedesktop.org/freetype/freetype/-/merge_requests/503) |
| Fontations | [47dc906e3](https://github.com/googlefonts/fontations/commit/47dc906e3a90de658fb91de56c12771ee08fd72b) | PRs #2597–#2602, with [#2600](https://github.com/googlefonts/fontations/pull/2600) including #2598 |

We linked `hb-draw-all` to these builds and used the same FreeType library
for `ftbench`. The latter ran with `-b ac -c 1 -p -s 32 -f 2 -a 400` and
the CJK glyph ranges `-i 112509-180496` for Sans and `-i 38614-106761` for Serif.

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
