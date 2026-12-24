"""Zip the pack with its installer: dist/napoleon-tc-<version>.zip and a .sha256 file."""
import argparse
import hashlib
import re
import zipfile

import config

PACKAGING = config.ROOT / "packaging"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?", default="dev")
    version = parser.parse_args().version
    if not re.fullmatch(r"dev|v\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?", version):
        parser.error("version must look like v1.2.3 or v1.2.3-beta1")
    members = {config.PACK.name: config.PACK}
    members |= {p.name: p for p in sorted(PACKAGING.iterdir())}
    members |= {f"licences/{p.name}": p for p in sorted(config.FONTS.glob("OFL-*.txt"))}
    out = config.ROOT / "dist" / f"napoleon-tc-{version}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, path in members.items():
            archive.write(path, name)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_name(out.name + ".sha256").write_text(f"{digest}  {out.name}\n", encoding="ascii", newline="\n")
    print(f"{out.name}: {len(members)} files, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
