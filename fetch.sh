#!/usr/bin/env bash
# Fetch only the files needed from the current default branches.
set -euo pipefail
cd "$(dirname "$0")"

fetch_fonts() {
    local dir="$1" url="https://github.com/$2.git"
    shift 2
    if [[ ! -d "$dir/.git" ]]; then
        git clone --depth=1 --filter=blob:none --no-checkout "$url" "$dir"
        git -C "$dir" sparse-checkout set --no-cone "$@"
        git -C "$dir" checkout
    else
        git -C "$dir" sparse-checkout set --no-cone "$@"
        git -C "$dir" pull --ff-only --depth=1
    fi
    git -C "$dir" log -1 --format="%h %cs $dir %s"
}

fetch_fonts upstream notofonts/notofonts.github.io \
    '/fonts/*/unhinted/ttf/*-Regular.ttf' '/fonts/LICENSE' '/README.md' \
    '/fonts/NotoSans*/unhinted/slim-variable-ttf/*.ttf' \
    '/fonts/NotoSerif*/unhinted/slim-variable-ttf/*.ttf' \
    '/fonts/NotoNaskhArabic/unhinted/slim-variable-ttf/*.ttf' \
    '!/fonts/NotoSerifTest/unhinted/slim-variable-ttf/*.ttf' \
    '!/fonts/*/unhinted/slim-variable-ttf/*Italic*.ttf' \
    '/megamerge/README.md' '/megamerge/megamerge.py' '/state.json' '/fontrepos.json'
fetch_fonts cjk notofonts/noto-cjk \
    '/*/Variable/OTF/Noto*CJKjp-VF.otf' '/*/Variable/TTF/Noto*CJKjp-VF.ttf' \
    '/*/OTF/Japanese/Noto*CJKjp-Regular.otf' \
    '/*/LICENSE' '/*/README*' '/README.md'
