# md2html — Markdown to HTML Converter

[![CI](https://github.com/MetalBear4-2243/markdownpythontestrepo/actions/workflows/ci.yml/badge.svg)](https://github.com/MetalBear4-2243/markdownpythontestrepo/actions/workflows/ci.yml)
[![Release](https://github.com/MetalBear4-2243/markdownpythontestrepo/actions/workflows/release.yml/badge.svg)](https://github.com/MetalBear4-2243/markdownpythontestrepo/actions/workflows/release.yml)

`md2html` is a pure-Python (3.10+, zero runtime dependencies) CLI tool and library with a custom two-stage Markdown parser that converts `.md` and `.markdown` files into standalone, browser-ready HTML5 pages.

## Assignment Criteria

> Take a software project (new or existing from outside of this class ) and add (or expand) testing. Apply DevOps principles and technologies to automate the build and deployment of your project.
>
> Your unit test coverage should be at least 75%. There should be at least 5 integration tests. There should be a central repository for your code. Manage your workflow such that upon commit/merge, your codebase is tested and built automatically. Create an infrastructure such that the build and deployment of your software is automatic and triggered with minimal effort ("one click deployment").
>
> This project will take markdown files, and convert them into HTML files so they can be opened in a browser.

## Installation

```bash
pip install -e ".[dev]"
```

## Usage

### CLI

```bash
# Convert a single file (writes input.html next to input.md)
md2html input.md

# Convert a whole directory recursively
md2html docs/ -o site/

# Custom title, stylesheet, or module invocation
python -m md2html input.md --title "My Page" --css style.css
```

### Python Library

```python
from md2html import convert_directory, convert_file, convert_text

html_doc = convert_text("# Hello\n\nWelcome to **md2html**.")
convert_file("notes.md", "notes.html")
convert_directory("docs", "site")
```

### Docker

```bash
docker run --rm -v "${PWD}:/data" ghcr.io/metalbear4-2243/md2html:latest /data/notes.md
```

## Testing & Code Quality

The test suite runs `pytest` with branch coverage (`--cov-fail-under=75`) and treats all `DeprecationWarning` and `PendingDeprecationWarning` instances as errors to enforce zero deprecated APIs across Python 3.10–3.14.

```bash
# Lint
ruff check .

# Run all unit + 7 integration tests with coverage
pytest -v

# Run integration tests only
pytest -m integration -v --no-cov
```

## CI/CD & One-Click Deployment

- **Continuous Integration ([`.github/workflows/ci.yml`](.github/workflows/ci.yml))**: Triggers on every `push` and `pull_request` to `main`. Runs `ruff`, `pytest` (unit + integration, coverage ≥ 75%) across Python `3.10`–`3.14`, builds the wheel/sdist, and verifies the Docker image build.
- **One-Click Deployment ([`.github/workflows/release.yml`](.github/workflows/release.yml))**:
  1. Open the **Actions** tab on GitHub.
  2. Select the **Release** workflow.
  3. Click **Run workflow** (or push a `v*` tag).
  4. The workflow re-runs all checks, builds and pushes the Docker image to **GHCR** (`ghcr.io/metalbear4-2243/md2html`), renders `docs/` using `md2html`, and deploys the live site to **GitHub Pages**.

### One-Time Repository Settings

- **GitHub Pages**: Settings → Pages → Source: **GitHub Actions**.
- **Branch Protection**: Settings → Branches → protect `main` requiring pull requests and passing `CI` status checks.
