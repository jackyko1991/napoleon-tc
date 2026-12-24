"""Download the pinned open fonts and their licences into fonts/ and verify them."""
import hashlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import config

GH = "https://raw.githubusercontent.com"
GF = f"{GH}/google/fonts/2dc383b040338e23689816af208f590a7c5f2b5d/ofl/librebaskerville"
HEI, SUNG = f"{GH}/chiron-fonts/chiron-hei-hk/v2.610", f"{GH}/chiron-fonts/chiron-sung-hk/v1.025"
FILES = {  # name: (url, sha256)
    "ChironHeiHK-M.ttf": (f"{HEI}/STATIC_TTF/ChironHeiHK-M.ttf", "1978e88cace5713f33e790346c4aba9ad349df2c71ef9f027e62b0ba079d933f"),
    "ChironSungHK-SB.ttf": (f"{SUNG}/STATIC_TTF/ChironSungHK-SB.ttf", "e8408b3e40e475623bd0a5b523982cbe15ee29b9ec77452fcfad03d3b62563fa"),
    "LibreBaskerville.ttf": (f"{GF}/LibreBaskerville%5Bwght%5D.ttf", "05a95421961341c5b2556285e8415df9db27dab4f4abe22b446b3c6a8b916c5d"),
    "OFL-ChironHeiHK.txt": (f"{HEI}/LICENSE.md", "8f6a49079a7accfffdff0026c868bbb5e62ada6a9b2554c28ae94349bdeab03f"),
    "OFL-ChironSungHK.txt": (f"{SUNG}/LICENSE.md", "c1e698418d695c36e09668e0428f34ec9c08e777744e37cf83a226fd5ea90b82"),
    "OFL-LibreBaskerville.txt": (f"{GF}/OFL.txt", "3624eddd4c8f8a908130a417ae7cd089c9da69899c4e0ca1a5217d0a6fae16fd"),
}


def fetch(name: str) -> str:
    url, want = FILES[name]
    path = config.FONTS / name
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == want:
        return f"{name}: already here"
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    if (got := hashlib.sha256(data).hexdigest()) != want:
        sys.exit(f"{name}: expected sha256 {want}, got {got}")
    path.write_bytes(data)
    return f"{name}: downloaded"


if __name__ == "__main__":
    config.FONTS.mkdir(exist_ok=True)
    with ThreadPoolExecutor() as pool:
        print("\n".join(pool.map(fetch, FILES)))
