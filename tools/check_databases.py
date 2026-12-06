#!/usr/bin/env python3
"""Check that every bundled .dat index still matches its text file.

A checkout with CRLF line endings (git on Windows without .gitattributes)
shifts every byte offset; this check catches that before a release.
"""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "custom_components"))

from fortune.engine import STR_ROTATED, FortuneFile, strfile  # noqa: E402


def main() -> int:
    """Rebuild each index in a temp dir and compare it byte for byte."""
    base = ROOT / "custom_components" / "fortune" / "databases"
    bad: list[str] = []
    checked = 0
    with tempfile.TemporaryDirectory() as tmp:
        for dat in sorted(base.rglob("*.dat")):
            text = dat.with_suffix("")
            raw = text.read_bytes()
            if b"\r\n" in raw:
                bad.append(f"{text.relative_to(base)}: CRLF line endings")
                continue
            header = FortuneFile.open(str(text), text.name, False)
            fresh = Path(tmp) / "x.dat"
            strfile(str(text), str(fresh), rotated=bool(header.flags & STR_ROTATED))
            if fresh.read_bytes() != dat.read_bytes():
                bad.append(f"{dat.relative_to(base)}: index does not match the text")
            checked += 1
    for line in bad:
        print(line)
    print(f"{checked} databases checked, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
