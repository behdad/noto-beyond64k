"""Fetch the released VARClaudia TTFs used by the variable CJK builds."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

RELEASE = "0.6.0"
URL = "https://github.com/behdad/noto-cjk-varclaudia/releases"
CHECKSUMS = {
    "Sans": "58b158438721eb241b043f4c27e4260286eb4bae46c366b4c9ef334158fb4702",
    "Serif": "5a49582245b04d07c55b717f5c6a14c25795d4282608efc2a85f5a5deb584cf6",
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
