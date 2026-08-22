"""Tests for scripts/maintenance/search_resources.py."""

from __future__ import annotations

from scripts.maintenance.search_resources import (
    format_result,
    main,
    search_resources,
)


def make_row(**overrides: str) -> dict[str, str]:
    row = {
        "ID": "skill-00000000",
        "Display Name": "Example Resource",
        "Category": "Agent Skills",
        "Sub-Category": "General",
        "Primary Link": "https://example.com/resource",
        "Secondary Link": "",
        "Author Name": "Someone",
        "Author Link": "https://example.com/someone",
        "Active": "TRUE",
        "Description": "A resource that does example things.",
    }
    row.update(overrides)
    return row


SAMPLE_ROWS = [
    make_row(
        **{
            "Display Name": "Great Hooks Toolkit",
            "Category": "Hooks",
            "Sub-Category": "Pre-Tool-Use",
            "Description": "Automates pre-commit checks via hooks.",
            "Active": "TRUE",
        }
    ),
    make_row(
        **{
            "Display Name": "Code Review Skill",
            "Category": "Agent Skills",
            "Sub-Category": "Code Review",
            "Description": "Runs an automated code review pass.",
            "Active": "TRUE",
        }
    ),
    make_row(
        **{
            "Display Name": "Archived Widget",
            "Category": "Agent Skills",
            "Sub-Category": "General",
            "Description": "No longer maintained.",
            "Active": "FALSE",
        }
    ),
]


def test_search_by_query_matches_description():
    results = search_resources(SAMPLE_ROWS, query="hooks")
    names = {r["Display Name"] for r in results}
    assert names == {"Great Hooks Toolkit"}


def test_search_by_query_is_case_insensitive():
    results = search_resources(SAMPLE_ROWS, query="REVIEW")
    assert len(results) == 1
    assert results[0]["Display Name"] == "Code Review Skill"


def test_search_by_category_filters_substring():
    results = search_resources(SAMPLE_ROWS, category="agent skills")
    names = {r["Display Name"] for r in results}
    assert names == {"Code Review Skill", "Archived Widget"}


def test_search_active_only_excludes_inactive():
    results = search_resources(SAMPLE_ROWS, category="Agent Skills", active_only=True)
    names = {r["Display Name"] for r in results}
    assert names == {"Code Review Skill"}


def test_search_with_no_filters_returns_everything():
    results = search_resources(SAMPLE_ROWS)
    assert len(results) == len(SAMPLE_ROWS)


def test_search_no_match_returns_empty():
    results = search_resources(SAMPLE_ROWS, query="nonexistent-keyword-xyz")
    assert results == []


def test_format_result_includes_key_fields():
    output = format_result(SAMPLE_ROWS[0])
    assert "Great Hooks Toolkit" in output
    assert "Hooks > Pre-Tool-Use" in output
    assert "https://example.com/resource" in output


def test_format_result_truncates_long_descriptions():
    row = make_row(Description="x" * 300)
    output = format_result(row)
    assert "..." in output
    assert "x" * 300 not in output


def test_main_requires_query_or_category(capsys):
    exit_code = None
    try:
        main([])
    except SystemExit as exc:
        exit_code = exc.code
    assert exit_code == 2
    captured = capsys.readouterr()
    assert "Provide a query" in captured.err


def test_main_reports_no_matches(tmp_path, capsys):
    csv_file = tmp_path / "resources.csv"
    csv_file.write_text(
        "ID,Display Name,Category,Sub-Category,Primary Link,Description,Active\n"
        "skill-1,Example,Agent Skills,General,https://example.com,Example thing,TRUE\n",
        encoding="utf-8",
    )
    exit_code = main(["nonexistent-keyword-xyz", "--csv-file", str(csv_file)])
    assert exit_code == 1
    assert "No matching resources found." in capsys.readouterr().out


def test_main_prints_and_limits_matches(tmp_path, capsys):
    csv_file = tmp_path / "resources.csv"
    csv_file.write_text(
        "ID,Display Name,Category,Sub-Category,Primary Link,Description,Active\n"
        "skill-1,Alpha Hooks,Hooks,General,https://example.com/a,Uses hooks heavily,TRUE\n"
        "skill-2,Beta Hooks,Hooks,General,https://example.com/b,Also uses hooks,TRUE\n",
        encoding="utf-8",
    )
    exit_code = main(["hooks", "--csv-file", str(csv_file), "--limit", "1"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "Alpha Hooks" in out
    assert "Beta Hooks" not in out
    assert "Showing 1 of 2 matches" in out
