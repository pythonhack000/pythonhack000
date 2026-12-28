"""Refresh the generated parts of README.md: the project count and the hackathon podiums.

Usage: python scripts/readme.py
"""

import re

from card import ROOT, fetch_shipped
from record import fetch_record, podiums

README = ROOT / "README.md"


def fill(text: str, name: str, value: str) -> str:
    """Replace what stands between <!-- name --> and <!-- /name -->."""
    pattern = re.compile(rf"(<!-- {name} -->).*?(<!-- /{name} -->)", re.S)
    if not pattern.search(text):
        raise SystemExit(f"README.md has no <!-- {name} --> block")
    return pattern.sub(lambda m: m[1] + value + m[2], text)


def podium_line(label: str, entry: dict) -> str:
    line = f"- **{label} place**, {entry['title']}, {entry['year']}"
    projects = [
        f"[{p['name']}]({p['url']}). {p['summary']}" if p.get("url") else f"{p['name']}. {p['summary']}"
        for p in entry["projects"]
    ]
    return f"{line}: {' '.join(projects)}" if projects else line


def main() -> None:
    podium = "\n".join(podium_line(label, entry) for label, entry in podiums(fetch_record()))
    text = README.read_text(encoding="utf-8")
    text = fill(text, "shipped", str(fetch_shipped()))
    text = fill(text, "podiums", f"\n{podium}\n")
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
