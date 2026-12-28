#!/usr/bin/env python3
"""Copy the artwork this app uses out of your Windows Control Center.

Usage: extract_assets.py SOURCE

SOURCE is a zip or a folder that holds CC40.exe and KBLED.dll. On Windows
both are in FnKey\\CC40 inside the CLEVOCO.FnhotkeysandOSD app. The programs
are only read, never run.
"""

import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from app import assets, resources  # noqa: E402

PROGRAMS = {"cc40.exe": "cc40", "kbled.dll": "kbled"}


def programs(source):
    """Yield (prefix, content) for each program found in `source`."""
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as archive:
            for member in archive.namelist():
                prefix = PROGRAMS.get(member.replace("\\", "/").rsplit("/", 1)[-1].lower())
                if prefix:
                    yield prefix, archive.read(member)
        return
    for path in sorted(source.rglob("*")):
        if path.name.lower() in PROGRAMS and path.is_file():
            yield PROGRAMS[path.name.lower()], path.read_bytes()


def extract(source, target):
    """Write the wanted files under `target` and return the names still missing."""
    for prefix, content in programs(Path(source)):
        for name, payload in resources.read(content).items():
            key = f"{prefix}/{name}"
            # Only names from our own list are written, so nothing can escape.
            if key in assets.FILES:
                path = Path(target) / key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(payload)
    return assets.missing(target)


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 2
    source, target = Path(argv[1]).expanduser(), assets.default_dir()
    if not source.exists():
        print(f"Not found: {source}", file=sys.stderr)
        return 1
    left = extract(source, target)
    print(f"{len(assets.FILES) - len(left)} of {len(assets.FILES)} pictures in {target}")
    for name in left:
        print(f"  missing: {name}")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
