#!/usr/bin/env bash
# Stage the verified GitHub Release assets locally.
set -euo pipefail
cd "$(dirname "$0")"
./verify.py
mkdir -p dist
fonts=(NotoSansBeyond64K.ttf NotoSerifBeyond64K.ttf)
# Clear any obsolete font assets when repackaging an earlier release.
rm -f dist/Noto{Sans,Serif}Beyond64K*.{ttf,woff2}
cp "${fonts[@]}" OFL.txt verified.json dist/
(cd dist && sha256sum "${fonts[@]}" > SHA256SUMS)
./webfonts.py
