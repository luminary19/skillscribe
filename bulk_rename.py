#!/usr/bin/env python3
"""Bulk-rename files in a folder using a regex pattern.

By default this runs as a DRY RUN: it prints every rename it *would* make and
changes nothing on disk. Add --apply to actually perform the renames.

Examples
--------
# Preview: strip a "IMG_" prefix from every .jpg
python bulk_rename.py ./photos --pattern "^IMG_" --replace ""

# Preview: "report_2024_final.pdf" -> "2024-report.pdf"
python bulk_rename.py ./docs --pattern "report_(\\d{4})_final" --replace "\\1-report"

# Zero-pad numbers: "file7.txt" -> "file007.txt" (uses a callable via --eval is NOT
# supported; for padding, pre-format with a capture group, e.g. below)
python bulk_rename.py ./logs --pattern "file(\\d+)" --replace "file_\\1" --apply

# Actually do it, recursing into subfolders, case-insensitive match:
python bulk_rename.py ./data --pattern "(?i)copy of " --replace "" --recursive --apply
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def build_renames(
    folder: Path,
    pattern: re.Pattern[str],
    replacement: str,
    *,
    recursive: bool,
    include_ext: bool,
) -> list[tuple[Path, Path]]:
    """Return a list of (source, destination) pairs for files that change name."""
    files = (p for p in (folder.rglob("*") if recursive else folder.iterdir()) if p.is_file())

    renames: list[tuple[Path, Path]] = []
    for src in sorted(files):
        # Match against the name (with extension) or just the stem.
        target = src.name if include_ext else src.stem
        new_target = pattern.sub(replacement, target)

        if new_target == target:
            continue  # no change

        new_name = new_target if include_ext else new_target + src.suffix

        if not new_name or new_name in {".", ".."} or "/" in new_name or "\\" in new_name:
            print(f"  ! skipping {src.name!r}: produced invalid name {new_name!r}", file=sys.stderr)
            continue

        renames.append((src, src.with_name(new_name)))

    return renames


def find_collisions(renames: list[tuple[Path, Path]]) -> list[str]:
    """Detect destinations that collide with each other or with untouched files."""
    problems: list[str] = []

    # Two sources mapping to the same destination.
    seen: dict[str, Path] = {}
    for src, dst in renames:
        key = str(dst).lower() if sys.platform.startswith("win") else str(dst)
        if key in seen:
            problems.append(f"collision: {seen[key].name!r} and {src.name!r} both -> {dst.name!r}")
        else:
            seen[key] = src

    # Destination already exists on disk and isn't itself being renamed away.
    sources = {str(s).lower() if sys.platform.startswith("win") else str(s) for s, _ in renames}
    for _src, dst in renames:
        dkey = str(dst).lower() if sys.platform.startswith("win") else str(dst)
        if dst.exists() and dkey not in sources:
            problems.append(f"target exists: {dst.name!r} already on disk")

    return problems


def apply_renames(renames: list[tuple[Path, Path]]) -> int:
    """Rename via a temp staging pass so swaps/cycles (a->b, b->a) work safely."""
    staged: list[tuple[Path, Path]] = []
    for i, (src, _dst) in enumerate(renames):
        tmp = src.with_name(f".bulk_rename_tmp_{i}_{src.name}")
        src.rename(tmp)
        staged.append((tmp, renames[i][1]))

    count = 0
    for tmp, dst in staged:
        tmp.rename(dst)
        count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="Folder containing the files to rename.")
    parser.add_argument("--pattern", required=True, help="Regex pattern to search for (Python re syntax).")
    parser.add_argument("--replace", default="", help="Replacement string (use \\1, \\2 for capture groups). Default: empty.")
    parser.add_argument("--recursive", action="store_true", help="Recurse into subfolders.")
    parser.add_argument("--include-ext", action="store_true", help="Match against the full name including extension (default: stem only).")
    parser.add_argument("--apply", action="store_true", help="Actually perform renames. Without this, it's a dry run.")
    args = parser.parse_args(argv)

    if not args.folder.is_dir():
        print(f"error: {args.folder} is not a directory", file=sys.stderr)
        return 2

    try:
        pattern = re.compile(args.pattern)
    except re.error as exc:
        print(f"error: invalid regex: {exc}", file=sys.stderr)
        return 2

    renames = build_renames(
        args.folder, pattern, args.replace,
        recursive=args.recursive, include_ext=args.include_ext,
    )

    if not renames:
        print("No files matched — nothing to rename.")
        return 0

    print(f"{len(renames)} file(s) would be renamed:\n")
    for src, dst in renames:
        print(f"  {src.name}  ->  {dst.name}")

    problems = find_collisions(renames)
    if problems:
        print(f"\n{len(problems)} problem(s) detected — aborting (no files touched):", file=sys.stderr)
        for p in problems:
            print(f"  ! {p}", file=sys.stderr)
        return 1

    if not args.apply:
        print(f"\nDRY RUN — nothing changed. Re-run with --apply to rename these {len(renames)} file(s).")
        return 0

    count = apply_renames(renames)
    print(f"\nDone. Renamed {count} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
