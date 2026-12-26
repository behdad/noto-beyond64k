#!/usr/bin/env bash
# Stage the verified GitHub Release assets locally.
set -euo pipefail
cd "$(dirname "$0")"
./verify.py --all
mkdir -p dist
fonts=(
    NotoSansBeyond64K-Regular.ttf
    NotoSansBeyond64KNoCJK-Regular.ttf
    NotoSerifBeyond64K-Regular.ttf
    NotoSansBeyond64KVariable.ttf
    NotoSansBeyond64KVariableCJK.ttf
    NotoSerifBeyond64KVariable.ttf
)
cp "${fonts[@]}" OFL.txt verified.json dist/
(cd dist && sha256sum "${fonts[@]}" > SHA256SUMS)
./webfonts.py
