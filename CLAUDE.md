# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Awesome Claude Code is a curated list of Claude Code resources (slash-commands, CLAUDE.md files, hooks, agent skills, tooling, workflows, official docs). It is implemented as a small "full-stack" system: `THE_RESOURCES_TABLE.csv` is the single source of truth, and every README variant (and most SVG assets) is generated from it. **Do not hand-edit generated files** — edit the CSV/templates/generators and regenerate instead.

| Item | Value |
|---|---|
| Language | Python ≥3.11 (`.python-version` pins 3.11) |
| Package | `awesome-claude-code` v2.0.1 (`pyproject.toml`) |
| Task runner | `Makefile` — always use `make`, not raw `python`/`pytest` |
| Lint/format | `ruff` |
| Type checker | `mypy` |
| Tests | `pytest` (`tests/`) |
| Source of truth | `THE_RESOURCES_TABLE.csv` |
| Config | `acc-config.yaml` |
| Python env (local) | `venv/bin/python3`; CI uses system `python3` (see `PYTHON` var in `Makefile`) |

## Commands

```bash
make install               # Install package + dev deps (pip install -e ".[dev]")
make test                  # Run pytest suite (tests/)
make coverage               # pytest with term/html/xml coverage reports
make mypy                   # mypy scripts tests
make format                 # ruff check --fix + ruff format
make format-check           # ruff check + ruff format --check (no changes)
make ci                     # format-check + mypy + test + docs-tree-check (mirrors CI)
make sort                   # sort THE_RESOURCES_TABLE.csv (also runs automatically before generate)
make generate                # sort CSV, then regenerate all README styles + assets
make generate-toc-assets    # regenerate subcategory TOC SVGs (after categories.yaml changes)
make generate-resource-id   # compute the ID for a new CSV row
make add-category           # interactive tool to add a category (edits categories.yaml)
make download-resources     # mirror/download referenced repos into resources/
make validate                # validate all resource links in the CSV
make validate-single URL=<url>       # validate one URL
make validate-github          # validate GitHub-hosted resource links
make validate-toc            # validate TOC anchors against generated READMEs
make docs-tree                # refresh the file-tree block in docs/README-GENERATION.md
make docs-tree-check           # fail if that tree block is stale
make test-regenerate           # regenerate READMEs from a clean tree; fail on any diff (requires clean git status)
make test-regenerate-allow-diff   # same, but tolerates a dirty tree
make test-regenerate-cycle     # full regen integration test (root_style + selector order)
make clean / clean-all         # remove caches/artifacts (clean-all also removes venv/)
```

Run a single test: `venv/bin/python3 -m pytest tests/test_generate_readme.py::test_name -v` (or `python3 -m pytest ...` in CI, where `CI=true` selects system Python — see the `Makefile` `PYTHON` variable).

Pre-commit hooks (`.pre-commit-config.yaml`) run ruff lint/format, `make test`, and a check that `README.md` matches what `make generate` produces — expect these to run on commit.

## Architecture

### The multi-list generation pipeline

1. **`THE_RESOURCES_TABLE.csv`** (repo root) — master data, one row per resource. Key columns: `ID` (`{category-prefix}-{sha256(display_name+primary_link)[:8]}`, immutable once set), `Display Name`, `Category`/`Sub-Category` (must match `templates/categories.yaml`), `Primary Link` (must be reachable, 200 OK), `Secondary Link`, `Author Name`/`Author Link`, `Active` (`TRUE`/`FALSE`), `Date Added` (`YYYY-MM-DD:HH-MM-SS`), `License` (SPDX id or `No License / Not Specified`), `Description`, `Removed From Origin`.
2. **`templates/categories.yaml`** — single source of truth for category/subcategory definitions (id, name, prefix, icon, description, order, subcategories). Adding a category here propagates to generators, validation, ID prefixes, and the `add-category` tool.
3. **`acc-config.yaml`** — which README style is written to root `README.md` (`readme.root_style`, currently `awesome`), plus `styles`/`style_order` metadata (badge, highlight color, filename) driving the style-selector UI embedded in every README.
4. **`scripts/readme/generate_readme.py`** — entrypoint (`make generate`). Runs generator classes for every style, always writing all styles under `README_ALTERNATIVES/`, then writes the configured `root_style` an extra time to `README.md`.
5. Generator classes (`scripts/readme/generators/`) extend `ReadmeGenerator` (ABC, Template Method pattern) in `generators/base.py`:
   - `VisualReadmeGenerator` (`visual.py`) → Extra style (`README_EXTRA.md`, SVG-heavy, CRT/vintage theme)
   - `MinimalReadmeGenerator` (`minimal.py`) → Classic style (`README_CLASSIC.md`)
   - `AwesomeReadmeGenerator` (`awesome.py`) → Awesome-list style (`README_AWESOME.md`) — currently the root style
   - `ParameterizedFlatListGenerator` (`flat.py`) → Flat style, parameterized by `category_slug` × `sort_type`, producing 44 `README_FLAT_*.md` table views from one class (categories × sorts is simulated navigation, since Markdown can't sort/filter client-side — see `FLAT_CATEGORIES` in `flat.py` to add/remove one)
   - Registered in `STYLE_GENERATORS` inside `generate_readme.py`; adding a style means: new template in `templates/`, new generator class, register it, add a style badge, add an `acc-config.yaml` entry.
6. Supporting modules:
   - `scripts/readme/helpers/` — config loading (`readme_config.py`), shared parsing/anchor utilities (`readme_utils.py`), SVG asset writers (`readme_assets.py`), path token resolution (`readme_paths.py`), TOC asset generation (`generate_toc_assets.py`).
   - `scripts/readme/markup/` — per-style Markdown/HTML renderers (`awesome.py`, `flat.py`, `minimal.py`, `visual.py`, `shared.py`).
   - `scripts/readme/svg_templates/` — SVG renderers for badges, headers, dividers, TOC elements.
   - Templates use `{{PLACEHOLDER}}` tokens (e.g. `{{ASSET_PATH('x.svg')}}`, `{{STYLE_SELECTOR}}`, `{{TABLE_OF_CONTENTS}}`, `{{BODY_SECTIONS}}`); content outside placeholders is manual copy, untouched by generation. Generated files are prefixed with `<!-- GENERATED FILE: do not edit directly -->`.

### Path resolution (fragile — see `docs/README-GENERATION.md`)

- Repo root is discovered by walking up from a file until `pyproject.toml` is found (`scripts/utils/repo_root.py`; tests replicate this in `tests/conftest.py`). Any test using temp directories with path resolution needs a stub `pyproject.toml` in the temp root. GitHub Actions using sparse checkout must include `pyproject.toml` (and any data the job reads: `THE_RESOURCES_TABLE.csv`, `templates/`, etc.) so `find_repo_root()` can locate the repo.
- Exactly one style is `root_style` and lives at `README.md`; every style (including root) also lives under the fixed `README_ALTERNATIVES/` directory; `assets/` is a fixed direct child of repo root. Asset/link prefixes differ between root (`assets/`, `README_ALTERNATIVES/file.md`) and alternatives (`../assets/`, bare `file.md`). Don't rename `README_ALTERNATIVES/`, nest alternative folders, or introduce a second root README — these assumptions are asserted by `tests/test_style_selector_paths.py`.

### Resource submission automation (GitHub-driven, not PR-driven)

New resources are **not** added via hand-written PRs (the `gh` CLI is explicitly blocked for submissions — only the GitHub web UI issue form is accepted). Users submit via the `recommend-resource.yml` issue form; GitHub Actions (`.github/workflows/*`, `scripts/resources/`) parse the issue, validate it (`scripts/resources/detect_informal_submission.py`, `scripts/validation/validate_links.py`), and — once a maintainer runs `/approve` — auto-append a row to the CSV, regenerate READMEs, and open the PR (`scripts/resources/create_resource_pr.py`, `resource_utils.py`). State is tracked via issue labels: `resource-submission`, `validation-passed`/`validation-failed`, `approved`, `pr-created`, `changes-requested`, `rejected`, `broken-links`, `do-not-disturb` (skips badge notification). Resource IDs are `{category-prefix}-{sha256(name+link)[:8]}` (`scripts/ids/`). See `docs/HOW_IT_WORKS.md` for the full label/state machine and `docs/COOLDOWN.md` for submission cooldown/ban rules.

### Other scripts

- `scripts/categories/` — category management (`category_utils.py`, `add_category.py`, both marked experimental in docs).
- `scripts/ticker/` — fetches GitHub stats for featured repos (`fetch_repo_ticker_data.py`, needs `GITHUB_TOKEN`) and renders animated scrolling SVG tickers (`generate_ticker_svg.py`) into `data/repo-ticker*.csv` / `assets/repo-ticker*.svg`.
- `scripts/maintenance/` — repo health checks (`check_repo_health.py`), GitHub release data updates (`update_github_release_data.py`).
- `scripts/badges/` — notifies resource authors' repos when their resource is merged in (skippable via `do-not-disturb` label); see `scripts/badges/BADGE_AUTOMATION_SETUP.md`.
- `scripts/graphics/` — `generate_logo_svgs.py`, standalone logo/graphic generation.
- `scripts/testing/` — integration test helpers (`test_regenerate_cycle.py`, `validate_toc_anchors.py`) used by the `make test-regenerate*`/`make validate-toc` targets.
- `scripts/archive/` — old/retired scripts; **excluded** from tests, coverage, mypy, and ruff linting — do not touch.
- `tools/readme_tree/` — regenerates the file-tree block embedded in `docs/README-GENERATION.md` from `tools/readme_tree/config.yaml` (`make docs-tree`).
- `resources/` — curated mirrored content referenced by the list (`claude.md-files/`, `slash-commands/`, `workflows-knowledge-guides/`, `official-documentation/`), populated via `make download-resources`.

### Tests

`tests/` mirrors `scripts/`; `tests/conftest.py` provides a `repo_root` fixture and a `github_stub` fixture (monkeypatches `PyGithub`'s `Github` client with dummy objects to avoid network calls in tests exercising `scripts/utils/github_utils.py` or badge notifications). `scripts/archive/` is excluded from test discovery, mypy, and coverage.

## Coding conventions

- **Run scripts with `python -m`**, dot notation: `python -m scripts.resources.parse_issue_form` (not slash paths, no `.py`). `scripts.*` is the package root — import from repo root or set `PYTHONPATH`.
- All directly-invocable scripts have `if __name__ == "__main__":`.
- Ruff line length: 100 chars.
- Type annotations required on new code; `mypy` is enforced in CI.
- Temp-directory tests must create a minimal `pyproject.toml` so `find_repo_root()` resolves correctly.
- Never commit generated READMEs without also committing the CSV/template changes that produced them.
- `GITHUB_TOKEN` env var is required for scripts that call the GitHub API (avoids rate limits).

## Key gotchas

- Running near midnight may cause `make test-regenerate` to fail due to date-stamp changes in generated READMEs — rerun when the clock is stable.
- `make test-regenerate` requires a clean working tree (`git status` empty); use `make test-regenerate-allow-diff` to bypass.
- The Flat README system generates 44 files. Removing a flat category requires updating `FLAT_CATEGORIES` in `scripts/readme/generators/flat.py` **and** manually deleting the orphaned `.md` files from `README_ALTERNATIVES/`.

## Key docs

- `docs/README-GENERATION.md` — authoritative reference for the generation pipeline, adding categories/subcategories/styles/sort-types, asset types, and path-resolution rules. Read this before touching anything under `scripts/readme/`.
- `docs/HOW_IT_WORKS.md` — submission/validation/PR-automation flow and label state machine.
- `docs/TESTING.md` — test/coverage/regeneration-cycle commands.
- `docs/CONTRIBUTING.md` — resource submission policy (submissions must go through the issue form, not PRs).
- `docs/COOLDOWN.md` — submission cooldown/ban rules.
- `docs/development/` — working notes on tech debt, path-resolution migration, cooldown enforcement, TOC anchor generation, and the vintage/CRT visual style guide.
