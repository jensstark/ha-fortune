#!/usr/bin/env python3
"""Build the bundled fortune databases from a fortune-mod checkout.

Usage: build_databases.py <fortune-mod/fortune-mod> <output dir>

Mirrors what fortune-mod's CMake build installs: the inoffensive cookie files
in the output directory and the offensive ones ROT13-encoded (strfile -x)
in ``off/``.  Every database gets a strfile(1)-compatible ``.dat`` index.
"""

from __future__ import annotations

import codecs
import os
import re
import shutil
import sys
import textwrap

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_components"))
from fortune.engine import strfile


def cmake_list(cmake: str, name: str) -> list[str]:
    m = re.search(rf"SET \({name}\s+(.*?)\)", cmake, re.S)
    if not m:
        raise SystemExit(f"{name} not found in CMakeLists.txt")
    return m.group(1).split()


def rules_of_acquisition(csv_path: str) -> str:
    """Python version of datfiles/data/rules-of-acquisition-gen.sh."""
    out: list[str] = []
    with open(csv_path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line:
                continue
            number, rule, source = [*line.split("|", 2), "", ""][:3]
            for part in (f"Ferengi Rule of Acquisition {number}:", rule, f"-- {source}"):
                wrapped = textwrap.wrap(
                    part, 78, break_long_words=True, break_on_hyphens=False
                ) or [""]
                out.extend(w.rstrip() for w in wrapped)
            out.append("%")
    return "\n".join(out) + "\n"


def main(src: str, dest: str) -> None:
    with open(os.path.join(src, "CMakeLists.txt"), encoding="utf-8") as fh:
        cmake = fh.read()
    cookies = cmake_list(cmake, "COOKIES")
    offensive = cmake_list(cmake, "OFFENSIVE_COOKIES")

    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(os.path.join(dest, "off"))
    total = 0

    for c in cookies:
        target = os.path.join(dest, c)
        if c == "rules-of-acquisition":
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(
                    rules_of_acquisition(
                        os.path.join(src, "datfiles", "data", "rules-of-acquisition.csv")
                    )
                )
        else:
            shutil.copyfile(os.path.join(src, "datfiles", c), target)
        total += strfile(target)["numstr"]

    off_total = 0
    for c in offensive:
        with open(
            os.path.join(src, "datfiles", "off", "unrotated", c),
            encoding="utf-8",
            errors="surrogateescape",
        ) as fh:
            text = fh.read()
        target = os.path.join(dest, "off", c)
        with open(target, "w", encoding="utf-8", errors="surrogateescape") as fh:
            fh.write(codecs.encode(text, "rot13"))
        off_total += strfile(target, rotated=True)["numstr"]

    for name in ("COPYING.txt",):
        shutil.copyfile(os.path.join(src, name), os.path.join(dest, "LICENSE-fortune-mod.txt"))
    print(
        f"{len(cookies)} databases / {total} fortunes, "
        f"{len(offensive)} offensive databases / {off_total} fortunes"
    )


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
