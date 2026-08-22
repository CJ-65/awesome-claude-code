#!/usr/bin/env python3
"""
Command-line search over THE_RESOURCES_TABLE.csv.

With 200+ resources, finding an entry by grepping the CSV means fighting
quoted commas and column order. This gives a quick keyword/category/active
lookup from the terminal.

Usage:
    python -m scripts.maintenance.search_resources "hooks"
    python -m scripts.maintenance.search_resources --category "Agent Skills"
    python -m scripts.maintenance.search_resources "review" --active-only --limit 5
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from scripts.utils.repo_root import find_repo_root

REPO_ROOT = find_repo_root(Path(__file__))
CSV_FILE = REPO_ROOT / "THE_RESOURCES_TABLE.csv"

# Columns a free-text query is matched against.
SEARCHABLE_FIELDS = (
    "Display Name",
    "Description",
    "Category",
    "Sub-Category",
    "Author Name",
)


def load_resources(csv_file: Path = CSV_FILE) -> list[dict[str, str]]:
    """Load all resource rows from the CSV."""
    with open(csv_file, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def search_resources(
    rows: list[dict[str, str]],
    query: str | None = None,
    category: str | None = None,
    active_only: bool = False,
) -> list[dict[str, str]]:
    """
    Filter resource rows by a free-text query, category, and/or active status.

    `query` is matched case-insensitively as a substring against
    SEARCHABLE_FIELDS. `category` is matched case-insensitively as a
    substring against the Category column.
    """
    results = rows

    if active_only:
        results = [r for r in results if r.get("Active", "").strip().upper() == "TRUE"]

    if category:
        needle = category.lower()
        results = [r for r in results if needle in r.get("Category", "").lower()]

    if query:
        needle = query.lower()
        results = [
            r
            for r in results
            if any(needle in r.get(field, "").lower() for field in SEARCHABLE_FIELDS)
        ]

    return results


def format_result(row: dict[str, str]) -> str:
    """Render a single resource row as a short human-readable block."""
    name = row.get("Display Name", "Unknown")
    category = row.get("Category", "")
    subcategory = row.get("Sub-Category", "")
    location = f"{category} > {subcategory}" if subcategory else category
    link = row.get("Primary Link", "")
    description = row.get("Description", "")
    if len(description) > 140:
        description = description[:137] + "..."

    lines = [f"• {name}", f"  {location}", f"  {link}"]
    if description:
        lines.append(f"  {description}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Search THE_RESOURCES_TABLE.csv from the command line."
    )
    parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help="Keyword to search for in name, description, category, sub-category, or author",
    )
    parser.add_argument("--category", help="Filter to resources whose category contains this")
    parser.add_argument(
        "--active-only", action="store_true", help="Only include resources marked Active"
    )
    parser.add_argument("--limit", type=int, default=None, help="Cap the number of results shown")
    parser.add_argument(
        "--csv-file", default=CSV_FILE, type=Path, help=f"Path to CSV file (default: {CSV_FILE})"
    )

    args = parser.parse_args(argv)

    if not args.query and not args.category:
        parser.error("Provide a query and/or --category to search for")

    rows = load_resources(args.csv_file)
    results = search_resources(
        rows, query=args.query, category=args.category, active_only=args.active_only
    )

    total = len(results)
    if args.limit is not None:
        results = results[: args.limit]

    if not results:
        print("No matching resources found.")
        return 1

    for row in results:
        print(format_result(row))
        print()

    shown = len(results)
    if shown < total:
        print(f"Showing {shown} of {total} matches (use --limit to see more).")
    else:
        print(f"{total} match{'es' if total != 1 else ''} found.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
