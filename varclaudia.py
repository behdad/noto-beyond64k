"""Fetch the released VARClaudia TTFs used by the variable CJK builds."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

RELEASE = "0.4.0"
URL = "https://github.com/behdad/noto-cjk-varclaudia/releases"
CHECKSUMS = {
    "Sans": "f940490a0057f530d6675db6689aab180cd82955af6d09b68786fdb54a82c4d0",
    "Serif": "72c8db6ddc95a60e1b7211d70d9e4b8ac424804d816bb0dde80b85d0290d37c2",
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
