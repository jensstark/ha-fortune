#!/usr/bin/env python3
"""Fill in the GitHub owner (and optionally the repository name).

Usage: python tools/set_owner.py <github-user> [repository-name]

Replaces the placeholder YOUR_GITHUB_USER (and the default repository name
ha-fortune) in the manifest, the READMEs and the guides.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
FILES = [
    "custom_components/fortune/manifest.json",
    "README.md",
    "README.de.md",
    "README.fr.md",
    "README.it.md",
    "README.es.md",
    "blueprints/automation/fortune/fortune_notification.yaml",
    "PUBLISHING.md",
    "CONTRIBUTING.md",
]
PLACEHOLDER = "YOUR_GITHUB_USER"
DEFAULT_REPO = "ha-fortune"


def main(argv: list[str]) -> int:
    """Replace the placeholders."""
    if len(argv) not in (2, 3) or not re.fullmatch(r"[A-Za-z0-9-]+", argv[1]):
        print(__doc__)
        return 1
    owner = argv[1]
    repo = argv[2] if len(argv) == 3 else DEFAULT_REPO
    for name in FILES:
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        new = text.replace(f"{PLACEHOLDER}/{DEFAULT_REPO}", f"{owner}/{repo}")
        new = new.replace(PLACEHOLDER, owner)
        if new != text:
            path.write_text(new, encoding="utf-8", newline="\n")
            print(f"updated {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
