#!/usr/bin/env bash
# Render local test sheets with the same HarfBuzz build as verify.py.
set -euo pipefail
cd "$(dirname "$0")"
hb_view="${HB_BIN:-$HOME/harfbuzz/build/util}/hb-view"
if [[ ! -x "$hb_view" ]]; then hb_view=hb-view; fi
mkdir -p proofs
for family in Sans Serif; do
    text='Noto Sans Beyond64K
Office AV — Zürich
العَرَبِيَّةُ   فارسی
नमस्ते दुनिया
தமிழ்
ภาษาไทย
東京都漢字骨
안녕하세요'
    if [[ "$family" == Serif ]]; then
        text='Noto Serif Beyond64K
Office AV — Zürich
العَرَبِيَّةُ   فارسی
שָׁלוֹם
नमस्ते दुनिया
தமிழ்
ภาษาไทย
東京都漢字骨
안녕하세요'
    fi
    "$hb_view" --draw --variations=wght=600 --font-size=48 --font-extents=54,22,0 --margin=36 \
        --foreground=172936 --background=FCFAF6 \
        "Noto${family}Beyond64K.ttf" "$text" -o "proofs/$family.png"
done

"$hb_view" --draw --variations=wght=600 --language=ar --font-size=144 --font-extents=148,54,0 --margin=24 \
    --foreground=172825 --background=F8F6F0 \
    NotoSansBeyond64K.ttf 'السَّلَامُ' -o proofs/Arabic.png
