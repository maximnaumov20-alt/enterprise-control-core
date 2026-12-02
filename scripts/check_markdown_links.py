#!/usr/bin/env python3
"""Validate repository-relative Markdown links without network access."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK_RE = re.compile(r"!?(?:\[[^\]]*\])\((?:<([^>]+)>|([^\s)]+))(?:\s+[^)]*)?\)")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")


def markdown_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.md") if ".git" not in path.parts)


def strip_code_fences(content: str) -> str:
    output: list[str] = []
    fence_char: str | None = None
    fence_size = 0
    for line in content.splitlines():
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence_char is None:
                fence_char, fence_size = marker[0], len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_size:
                fence_char = None
                fence_size = 0
            continue
        if fence_char is None:
            output.append(line)
    return "\n".join(output)


def broken_links(root: Path) -> list[str]:
    root = root.resolve()
    failures: list[str] = []
    for source in markdown_files(root):
        text = strip_code_fences(source.read_text(encoding="utf-8"))
        for match in LINK_RE.finditer(text):
            target = match.group(1) or match.group(2) or ""
            parsed = urlsplit(target)
            if not parsed.path or parsed.scheme or parsed.netloc:
                continue
            decoded = unquote(parsed.path)
            candidate = (root / decoded.lstrip("/")) if decoded.startswith("/") else (source.parent / decoded)
            candidate = candidate.resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                failures.append(f"{source.relative_to(root)}: link escapes repository: {target}")
                continue
            if candidate.is_dir():
                valid = (candidate / "README.md").is_file() or (candidate / "index.md").is_file()
            else:
                valid = candidate.is_file()
            if not valid:
                line = text.count("\n", 0, match.start()) + 1
                failures.append(f"{source.relative_to(root)}:{line}: missing target: {target}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    failures = broken_links(args.root)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        print(f"Found {len(failures)} broken Markdown link(s).", file=sys.stderr)
        return 1
    count = len(markdown_files(args.root))
    print(f"Markdown link check passed ({count} files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
