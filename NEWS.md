# What's new

The table shows the sizes of the variable fonts with CJK. The first
release in each column sets the 100% baseline.

| Release | Sans TTF | Sans WOFF2 | Serif TTF | Serif WOFF2 |
| --- | ---: | ---: | ---: | ---: |
| 0.11.0 | 27.8 MiB, 50% | 12.3 MiB, 59% | 23.5 MiB, 34% | 12.7 MiB, 48% |
| 0.10.1 | 32.2 MiB, 58% | 13.1 MiB, 63% | 23.9 MiB, 35% | 12.7 MiB, 48% |
| 0.10.0 | 32.2 MiB, 58% | 13.1 MiB, 63% | 24.7 MiB, 36% | 13.0 MiB, 49% |
| 0.9.0 | 32.7 MiB, 59% | 13.6 MiB, 65% | 25.3 MiB, 37% | 13.5 MiB, 51% |
| 0.8.0 | 35.2 MiB, 63% | 14.3 MiB, 69% | 28.7 MiB, 42% | 14.6 MiB, 55% |
| 0.7.1 | 36.7 MiB, 66% | 14.7 MiB, 71% | 30.5 MiB, 45% | 15.0 MiB, 56% |
| 0.7.0 | 36.7 MiB, 66% | 14.7 MiB, 71% | 30.5 MiB, 45% | 15.0 MiB, 56% |
| 0.6.0 | 52.9 MiB, 95% | 19.6 MiB, 94% | 61.9 MiB, 91% | 24.6 MiB, 92% |
| 0.5.0 | 55.6 MiB, 100% | 20.8 MiB, 100% | 68.3 MiB, 100% | 26.7 MiB, 100% |
| 0.4.0 | 55.6 MiB, 100% | 20.8 MiB, 100% | 68.3 MiB, 100% | 26.7 MiB, 100% |
| 0.3.1 | 55.6 MiB, 100% | — | 68.3 MiB, 100% | — |
| 0.3.0 | 55.6 MiB, 100% | — | 68.3 MiB, 100% | — |
| 0.2.0 | 55.6 MiB, 100% | — | — | — |

The fonts with CJK cover 59,688 Unicode code points in Serif. Sans covers
68,787 since 0.11.0, and 70,920 before that. You can download
[all releases from GitHub](https://github.com/behdad/noto-beyond64k/releases).

## 0.11.0 (2026-12-29)

- The fonts no longer contain glyphs that text can’t reach. Most were
  duplicates of characters that another Noto font already supplies.
- Sans no longer includes alternative designs: Noto Sans Mono, the UI,
  Looped and Unjoined fonts, Syriac Eastern and Western, and the regional
  Tifinagh fonts. It also leaves out Noto Sans Math.
- Sans covers 2,133 fewer code points. All but 7 came from Noto Sans Math:
  mathematical alphanumerics, and some operators, arrows and symbols.
  It also has 51 fewer variation sequences.
- Another 605 symbols in Sans now come from a different Noto font. Box
  drawing characters, for example, are now full width.
- Compared with 0.10.1, the Sans TTF is 13.6% smaller and the WOFF2 file
  6.7% smaller. Serif is 1.9% and 0.3% smaller, with the same coverage.
- Many glyph IDs changed. The remaining outlines are the same.
- The build needs `hb-subset` with [HarfBuzz #7091](https://github.com/harfbuzz/harfbuzz/pull/7091).

## 0.10.1 (2026-12-29)

- Serif no longer includes Noto Serif Display. Noto Serif already supplies
  all of its characters, so text never used the 3,692 Display glyphs.
- The Serif TTF is 3.0% smaller and the WOFF2 file 1.7% smaller. Many glyph
  IDs changed. The remaining outlines, the Unicode coverage and the
  variation sequences are the same.
- Sans is unchanged.

## 0.10.0 (2026-12-28)

- [VARClaudia 0.6.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.6.0)
  refits shared parts across all the CJK glyphs that use them. Sans needs
  1,172 fewer glyphs and Serif 563 fewer. Many glyph IDs changed, but
  both fonts keep the same Unicode coverage and variation sequences.
- Compared with 0.9.0, the Sans and Serif web fonts are 3.1% and 3.8%
  smaller. The TTFs are 1.6% and 2.4% smaller, respectively.
- In [back-to-back tests](https://github.com/behdad/noto-beyond64k/releases/tag/0.10.0)
  at weight 400, HarfBuzz, Skrifa and FreeType took 7–10% less CPU time
  to draw the outlines in Sans and 5–7% less in Serif.

## 0.9.0 (2026-12-26)

- Both web fonts are now under 14 MiB. Compared with 0.8.0, the WOFF2 files
  are 5.3% smaller in Sans and 7.4% smaller in Serif. The TTFs are 7.1%
  and 11.9% smaller, respectively.
- [VARClaudia 0.5.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.5.0)
  lets one `VARC` composite use another, so CJK glyphs can share whole
  groups of strokes.

## 0.8.0 (2026-12-26)

- With [VARClaudia 0.4.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.4.0),
  each CJK component specifies only the axes it needs.
- The Sans TTF is 4.1% smaller and the Serif TTF 6.0% smaller. Both
  WOFF2 files are about 3% smaller.

## 0.7.1 (2026-12-26)

- We now ship one variable font per family, each with CJK. For Regular,
  use the default weight of 400. The last release with separate static
  fonts and Sans without CJK is [0.7.0](https://github.com/behdad/noto-beyond64k/releases/tag/0.7.0).
- We shortened the filenames and the names inside the fonts. Only the
  `name` table and checksum adjustment changed in the two TTFs.

## 0.7.0 (2026-12-26)

- [VARClaudia 0.3.0](https://github.com/behdad/noto-cjk-varclaudia/releases/tag/0.3.0)
  brings variable composites (`VARC`) to both families. Variable Sans
  and Serif now use all four [Boring Expansion features](README.md#technologies).
- CJK glyphs share parts. This changes glyph IDs and leaves character
  coverage and variation sequences intact.
- Together the two fonts save 47.46 MiB as TTF and 14.48 MiB as WOFF2
  compared with 0.6.0. The other four fonts are unchanged.
- The smaller web fonts load faster, though each new ideograph takes
  longer to draw. In our [optimized Chromium build](https://github.com/behdad/noto-beyond64k/releases/tag/0.7.0),
  the time to load from memory and draw 1,000 distinct Han characters
  fell from 478 to 385 ms for Sans and from 518 to 327 ms for Serif.

## 0.6.0 (2026-12-25)

- Variable Sans and Serif now mix cubic and quadratic curves in CJK
  outlines. Fitting Regular and Bold together keeps corresponding points
  aligned across weights.
- Fewer points save 4.86 MiB in the outlines (`GLYF`) and 4.38 MiB in the
  weight deltas (`GVAR`) across the two TTFs. The web fonts save 3.33 MiB.

## 0.5.0 (2026-12-25)

- Sans and Serif Regular now mix cubic and quadratic curves in `GLYF`
  for CJK. Together the two static fonts save 7.9 MiB as TTF and 1.0 MiB
  as WOFF2. The variable fonts are unchanged.

## 0.4.0 (2026-12-25)

- All six fonts now store each script’s ascender and descender in the
  `BASE` table. Applications can give tall scripts more room while
  keeping the usual line spacing for Latin.
- The [browser specimen](https://behdad.github.io/noto-beyond64k/) lets
  you edit text, choose a language and animate the weight slider in a
  patched Chromium build. Other browsers can show static proofs.
- WOFF2 downloads are available for all six fonts.

## 0.3.1 (2026-12-25)

- Restored the line spacing of the original Noto Sans and Noto Serif.
  At 64 px in Chromium, the caret shrank from 193 px in Sans and 180 px
  in Serif to 87 px in both. The Windows clipping bounds are unchanged.

## 0.3.0 (2026-12-25)

- Variable Serif brings Noto Serif, Noto Serif CJK and Noto Naskh Arabic
  together on one weight slider.
- Fixed joining and mark placement in Sans when the language is set to
  Arabic. Serif now composes Hentaigana with combining voicing marks.

## 0.2.0 (2026-12-25)

- Added variable Sans with and without CJK. One slider runs from Regular
  (400) to Bold (700). The CJK version uses `avar` version 2 to preserve
  the weight curves of the source fonts.

## 0.1.0 (2026-12-25)

- First release of three static Regular fonts for testing 24-bit glyph
  IDs in horizontal text. Sans has 178,783 glyphs and Serif 105,839.
  Even Sans without CJK has 113,248 glyphs.
