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
Try Tamil for high glyph IDs
in either Sans build. See the [Sans proof](proofs/Sans.png) and
[Serif proof](proofs/Serif.png).

## Try it

Use a Beyond64K-capable build. On this machine HarfBuzz 15.2.0 shapes
the samples correctly. The system hb-shape 11.5.1 returns uniform 500-unit
advances and misses substitutions on these fonts.

```sh
cd ~/noto-beyond64k
~/harfbuzz/build/util/hb-shape NotoSansBeyond64K-Regular.ttf 'தமிழ்' --no-glyph-names
~/harfbuzz/build/util/hb-shape NotoSerifBeyond64K-Regular.ttf '漢字骨' --language=zh-cn
~/harfbuzz/build/util/hb-view NotoSansBeyond64K-Regular.ttf '東京都' --draw -o tokyo.png
```

## Rebuild

The build uses Python 3, Git, FontTools from ~/fonttools/Lib and the
utilities in ~/harfbuzz/build/util. Set FONTTOOLS to a different FontTools
checkout or HB_BIN to another HarfBuzz utilities directory if needed.

The build needs FontTools [#4596](https://github.com/fonttools/fonttools/pull/4596)
and [#4597](https://github.com/fonttools/fonttools/pull/4597). Until both
are upstream, use the following commands once in a fresh checkout. The
build automatically prefers the resulting local `.fonttools` directory,
unless FONTTOOLS is set.

```sh
git clone --no-checkout ~/fonttools .fonttools
git -C .fonttools sparse-checkout set Lib Tests/merge
git -C .fonttools checkout --detach 884f17e32ba2c21f2720048b681185d55549974a
git -C .fonttools apply ../fonttools-merge.patch
```

Then run the build.

```sh
cd ~/noto-beyond64k
./fetch.sh       # Only needed to fetch or update upstream fonts
./build.py       # Or use --only sans, --only serif or --only sans-no-cjk
./verify.py      # Checks all three outputs
./proof.sh       # Regenerates the PNG proofs
```

The merger resolves default variation sequences against their source
cmap and puts its synthetic locl
lookup ahead of the input font's own lookups. The Noto build handles design
preferences and requests extension lookups to reduce packing retries.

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

The old file at ~/noto-fonts/unhinted/ttf/merged-beyond64k.ttf matches the
182 inputs in NotoSans.lst in that directory. Concatenating their glyph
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

verify.py checks checksums, table versions, glyph counts and locations,
all horizontal metrics, every nominal mapping and every variation sequence
against the ordered inputs. It compares HarfBuzz output against individual
fonts including shifted glyph IDs, clusters, positions and advances.
The CJK samples exercise ja, zh-cn, zh-hk, zh-tw and ko. Additional tests
disable locl on shared default variation sequences. hb-draw-all walks the
outlines of every glyph. Shaping tests cover representative strings
and selected script and feature combinations.

The fonts are under the [SIL Open Font License 1.1](OFL.txt). See also
the [CJK license](cjk/Sans/LICENSE) and the source copyright notices
embedded in name ID 0 of each output.
