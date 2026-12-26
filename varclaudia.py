"""Fetch the released VARClaudia TTFs used by the variable CJK builds."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

RELEASE = "0.3.0"
URL = "https://github.com/behdad/noto-cjk-varclaudia/releases"
CHECKSUMS = {
    "Sans": "8946c296fa5ddfa4a78c74b3f21351a4133e5ada69d49c6cefb1ddfae6808e59",
    "Serif": "b89c888b8c965489a8d14ce158aaa820e7f858ca1b59d8d7c60ac60592f60cb8",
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
