#!/usr/bin/env python3
"""Build or verify the standalone Chinese Frontier Development archive."""

import argparse
import hashlib
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MOD = Path(__file__).resolve().parents[1]
ARCHIVE = MOD.parent / f"{MOD.name}.zip"
PAYLOAD_DIRS = (".metadata", "common", "localization", "gfx", "docs")


def source_files():
    files = [MOD / "README.md", *(MOD / "tools").glob("*.py")]
    for directory in PAYLOAD_DIRS:
        entries = sorted((MOD / directory).rglob("*"))
        if any(path.is_symlink() for path in entries):
            raise ValueError(f"Symlink in package sources: {directory}")
        files.extend(path for path in entries if path.is_file())
    return {f"{MOD.name}/{path.relative_to(MOD).as_posix()}": path for path in sorted(files)}


def checksum_line(archive):
    return f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n"


def verify_archive(archive):
    sources = source_files()
    with ZipFile(archive) as package:
        if package.namelist() != list(sources) or package.testzip() is not None:
            raise ValueError("ZIP member list or CRC differs from the source manifest")
        for name, path in sources.items():
            if package.read(name) != path.read_bytes():
                raise ValueError(f"ZIP content differs from source: {name}")
    if archive.with_suffix(".zip.sha256").read_text(encoding="ascii") != checksum_line(archive):
        raise ValueError("ZIP SHA-256 does not match")


def build_archive(archive):
    with tempfile.TemporaryDirectory(dir=archive.parent) as tmp:
        staged = Path(tmp) / archive.name
        with ZipFile(staged, "w") as package:
            for name, path in source_files().items():
                info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                package.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
        checksum = staged.with_suffix(".zip.sha256")
        checksum.write_text(checksum_line(staged), encoding="ascii", newline="\n")
        verify_archive(staged)
        staged.replace(archive)
        checksum.replace(archive.with_suffix(".zip.sha256"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify existing ZIP against sources")
    args = parser.parse_args()
    if not args.check:
        build_archive(ARCHIVE)
    verify_archive(ARCHIVE)
    print(checksum_line(ARCHIVE), end="")
