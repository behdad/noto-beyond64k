# Noto Beyond64K

These experimental static Regular fonts exercise glyph IDs above 65,535.
They use 1,000 units per em, uppercase GLYF, LOCA, MAXP, HHEA and HMTX,
GSUB/GPOS 1.2 and GDEF 1.4.

| Font | Inputs | Glyphs | Unicode code points | Code points with GID ≥ 65,536 |
| --- | ---: | ---: | ---: | ---: |
| [Sans](NotoSansBeyond64K-Regular.lst) | 177 | 178,783 | 70,920 | 50,209 |
| [Serif](NotoSerifBeyond64K-Regular.lst) | 39 | 104,424 | 58,477 | 25,542 |
| [Sans without CJK](NotoSansBeyond64KNoCJK-Regular.lst) | 176 | 113,248 | 27,446 | 6,735 |

The table links to the ordered input lists. The two Sans files share the same
initial glyph order. The first CJK glyph is 113,248 in Sans and 38,889 in Serif.
Try Tamil for high glyph IDs in either Sans build.
See the [Sans proof](proofs/Sans.png) and
[Serif proof](proofs/Serif.png).

## Try it

[HarfBuzz 15.0.0](https://github.com/harfbuzz/harfbuzz/releases/tag/15.0.0)
enabled Beyond64K by default. Use `hb-shape` with its default OpenType
font functions and `hb-view --draw` to render outlines through HarfBuzz.

```sh
export PATH="${HB_BIN:-$HOME/harfbuzz/build/util}:$PATH"
hb-shape NotoSansBeyond64K-Regular.ttf 'தமிழ்' --no-glyph-names
hb-shape NotoSerifBeyond64K-Regular.ttf '漢字骨' --language=zh-cn
hb-view NotoSansBeyond64K-Regular.ttf '東京都' --draw -o tokyo.png
```

To test the 16-bit boundary, shape U+749B and U+749C in Serif with
Hong Kong Chinese localization. With the inputs in [sources.txt](sources.txt),
the two glyph IDs are 65,535 and 65,536.

```sh
hb-shape NotoSerifBeyond64K-Regular.ttf -u 749B,749C --language=zh-hk --no-glyph-names
# [65535=0+1000|65536=1+1000]
```

Other parts of the font stack also need to support 24-bit glyph IDs.
In testing, OTS 9.3.0 rejected all three fonts because it expected
lowercase `maxp`, and `hb-shape --font-funcs=ft` with FreeType 2.13.3
returned missing glyphs for the Tamil sample.

## Rebuild

The build uses Python 3.11 or later, Bash, Git, [FontTools](https://github.com/fonttools/fonttools)
and [HarfBuzz](https://github.com/harfbuzz/harfbuzz). The scripts look for
the FontTools checkout in `~/fonttools` and HarfBuzz utilities in
`~/harfbuzz/build/util`. Set `FONTTOOLS` and `HB_BIN` to override these paths.
Use the HarfBuzz build directory for access to `hb-draw-all`, which
verification needs alongside `hb-shape`. Building uses `hb-subset` and
the optional proofs use `hb-view`.

Use the FontTools revision in [sources.txt](sources.txt) or a later version
that includes [#4596](https://github.com/fonttools/fonttools/pull/4596)
and [#4597](https://github.com/fonttools/fonttools/pull/4597).

```sh
git clone https://github.com/behdad/noto-beyond64k.git
cd noto-beyond64k
./fetch.sh       # Only needed to fetch or update upstream fonts
./build.py       # Or use --only sans, --only serif or --only sans-no-cjk
./verify.py      # Checks all three outputs
./proof.sh       # Regenerates the PNG proofs
```

The merger resolves default variation sequences against their source
cmap and puts its synthetic locl lookup ahead of the input font's own
lookups. The Noto build handles design preferences and requests extension
lookups to reduce packing retries.

The build and checks run offline once the sources are present. See
[sources.txt](sources.txt) for the revisions and [verified.json](verified.json)
for sizes, SHA-256 digests and verification counts. Each .lst records the
ordered paths used by that font. The two source repositories are sparse
checkouts, so their other blobs may require a network connection.

## Release files

Run `./package.sh` to check all three fonts and stage them in `dist/` with
the license, verification report and SHA256SUMS. The script stays local.
Use the files in that directory as GitHub Release assets. The source
repository tracks the build, manifests, verification report and sample
proofs. Downloaded fonts and generated TTFs are excluded from Git.

## Earlier merge

The earlier `merged-beyond64k.ttf` in the Noto Fonts checkout matches the
182 inputs in `unhinted/ttf/NotoSans.lst`. Concatenating their glyph
orders gives 104,404 glyphs. Taking the first input mapping for each Unicode
value, shifted by the preceding glyph counts, reproduces all 26,768 nominal
mappings in the old file. NotoSans.lst.devalast would give 101,862 glyphs.
This identifies the input order and is consistent with a FontTools merge.
The exact historical command line was not recorded with the font.

## Inputs and design choices

* [Noto's distribution](https://github.com/notofonts/notofonts.github.io)
  supplied all 226 unhinted `*-Regular.ttf` files in upstream/fonts. Each build
  uses the matching NotoSans or NotoSerif prefix in filename order, excluding
  the two Test fixtures. This keeps Duployan, SignWriting, Math glyphs, UI
  fonts and other style variants. Serif has no
  Arabic companion under that prefix. [Noto Emoji](https://github.com/googlefonts/noto-emoji)
  is a separate font family. The build and release do not use it.
* The [CJK](https://github.com/notofonts/noto-cjk) Regular OTFs are 1,000 UPEM
  and use CFF. The build instances the full language-specific Japanese
  TrueType VFs at wght=400 using hb-subset. These preserve all 65,535 glyphs
  per family, with Japanese defaults and language-specific forms through
  locl. The static OTFs provide the Regular names and a coverage cross-check.
  Only Serif Todhri needed scale_upem, from 1,024 to 1,000. Derived inputs
  live under regular/ and both source checkouts remain unchanged.
* FontTools Merger preserves every input glyph. The first mapping wins for
  shared characters. The base fonts handle Latin, Greek and Cyrillic.
  Secondary designs do not get automatic locl substitutions that replace
  the primary design. Script-specific duplicates are selected before
  localized forms, including regional Han forms. Variation sequences that
  relied on a different default glyph receive explicit mappings.
* These are horizontal test fonts. As in the old file there are no vertical
  metrics, BASE or MATH tables. Merged global ascenders and descenders can
  give generous line spacing. The proofs use explicit line extents.
  FontTools reports duplicate mappings and a legacy Mac cmap in logs/.
  Some secondary glyphs are only accessible by ID.

## Verification

HarfBuzz 15.0.0 with its default settings and 15.2.0 produced identical
verification reports and PNG proofs for the builds in [verified.json](verified.json).

verify.py checks checksums, table versions, glyph counts and locations,
all horizontal metrics, every nominal mapping and every variation sequence
against the ordered inputs. It compares HarfBuzz output against individual
fonts including shifted glyph IDs, clusters, positions and advances.
The CJK samples exercise ja, zh-cn, zh-hk, zh-tw and ko. Additional tests
disable locl on shared default variation sequences. hb-draw-all walks the
outlines of every glyph. Shaping tests cover representative strings
and selected script and feature combinations.

The fonts are under the [SIL Open Font License 1.1](OFL.txt). See also
the [CJK license](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/LICENSE) and the source copyright notices
embedded in name ID 0 of each output.
