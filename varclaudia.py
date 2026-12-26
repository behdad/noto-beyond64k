"""Fetch the released VARClaudia TTFs used by the variable CJK builds."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

RELEASE = "0.5.0"
URL = "https://github.com/behdad/noto-cjk-varclaudia/releases"
CHECKSUMS = {
    "Sans": "bbaf8d77529229e3c7f624d2a433678e3eb43233600e91fefce757f207af6e5a",
    "Serif": "9b8982744d918c7b5d150d9332f6180d2e32149a5bd62f957fa3d2cd48c24ddf",
}


def source(family, *, fetch=False):
    path = Path("varclaudia") / RELEASE / f"Noto{family}CJKjp-VARClaudia-VF.ttf"
    if path.exists():
        data = path.read_bytes()
    elif fetch:
        with urlopen(f"{URL}/download/{RELEASE}/{path.name}", timeout=120) as response:
            data = response.read()
    else:
        raise FileNotFoundError(f"Fetch {path} with ./fetch.sh first")
    if sha256(data).hexdigest() != CHECKSUMS[family]:
        raise ValueError(f"Checksum mismatch for {path}")
    if not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
    return path


if __name__ == "__main__":
    for family in CHECKSUMS:
        print(source(family, fetch=True))
