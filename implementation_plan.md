# Plan: Markdown → HTML Converter (Python) with Testing & DevOps

Source requirements: [README.md](README.md)

**Decisions confirmed**
- Custom hand-written parser (no `markdown` library dependency)
- Deployment targets: **GitHub Pages + Docker image (GHCR)** only, with no PyPI
- Supports **Python 3.10+**, with **no APIs that are deprecated anywhere from 3.10 to the current release**

## 1. Requirements → How Each Is Met

| README requirement | How the plan satisfies it |
|---|---|
| A software project | `md2html`: a Python CLI + library that converts `.md` files to standalone `.html` files |
| Unit test coverage ≥ 75% | `pytest` + `pytest-cov`, enforced with `--cov-fail-under=75` (CI fails below this) |
| ≥ 5 integration tests | `tests/integration/` with 7 end-to-end tests (real files, CLI subprocess, full pipeline) |
| Central repository | GitHub repo (the existing local `markdownpythontestrepo` git repo pushed to GitHub) |
| Test + build on commit/merge | GitHub Actions `ci.yml` on `push` and `pull_request` |
| Automatic build & "one-click" deployment | GitHub Actions `release.yml` started with the **"Run workflow" button** (`workflow_dispatch`) or a `v*` tag; deploys GitHub Pages and pushes a Docker image to GHCR |

## 2. Proposed Repository Layout

```
markdownpythontestrepo/
├── .github/
│   └── workflows/
│       ├── ci.yml            # lint + test + build on every push / PR
│       └── release.yml       # one-click deployment (Pages + GHCR)
├── src/
│   └── md2html/
│       ├── __init__.py
│       ├── __main__.py       # enables `python -m md2html`
│       ├── cli.py            # argparse: input file/dir, output dir, --title, --css
│       ├── parser.py         # block-level parsing (headings, lists, code, quotes…)
│       ├── inline.py         # inline parsing (bold, italic, code, links, images)
│       ├── renderer.py       # wraps body in full HTML document, escaping
│       ├── converter.py      # file/dir I/O: read .md → write .html
│       └── templates/
│           └── page.html     # HTML template loaded via importlib.resources.files()
├── tests/
│   ├── unit/
│   │   ├── test_inline.py
│   │   ├── test_parser.py
│   │   ├── test_renderer.py
│   │   └── test_cli.py
│   ├── integration/
│   │   └── test_end_to_end.py
│   └── fixtures/             # sample .md inputs + expected .html outputs
├── docs/                     # project docs in Markdown → converted & published to Pages
├── Dockerfile
├── .dockerignore
├── pyproject.toml            # metadata, deps, console script, pytest/coverage/ruff config
├── README.md                 # assignment text + usage, badges, deploy instructions
└── .gitignore
```

## 3. Application Design

### Parser architecture (two stages, so there's plenty to test)
1. **Block parser (`parser.py`)**: reads lines one at a time with a small state machine and produces a list of block nodes (`Heading`, `Paragraph`, `List`, `CodeBlock`, `BlockQuote`, `HorizontalRule`). Nodes are `@dataclass` classes.
2. **Inline parser (`inline.py`)**: turns the text inside each block into HTML. It handles escaping first, then code spans, images, links, bold, then italic. Order matters, and each step is unit-tested.
3. **Renderer (`renderer.py`)**: turns nodes into HTML and inserts them into the page template (title, optional CSS link).
4. **Converter (`converter.py`)**: works with files and directories through `pathlib.Path`, always reading and writing UTF-8 explicitly.

### Supported Markdown subset
- Headings `#`–`######` (7+ `#` stays a paragraph)
- Paragraphs (consecutive lines merged), hard line breaks
- Bold `**x**`/`__x__`, italic `*x*`/`_x_`, inline code `` `x` ``
- Links `[text](url)` and images `![alt](src)`
- Unordered (`-`, `*`, `+`) and ordered (`1.`) lists, including one level of nesting
- Fenced code blocks (```` ``` ```` with optional language → `class="language-x"`)
- Blockquotes `>` and horizontal rules `---`, `***`
- HTML special characters are always escaped with `html.escape`

### CLI
```
md2html input.md                    # writes input.html next to it
md2html docs/ -o site/              # converts a whole directory (recursively)
python -m md2html input.md --title "My Page" --css style.css
```
Exit codes: `0` success, `1` input not found / not Markdown, `2` argparse usage error.

## 4. Python 3.10+ Compatibility & No-Deprecation Policy

> [!IMPORTANT]
> CI runs on every supported version, and tests run with `-W error::DeprecationWarning -W error::PendingDeprecationWarning`. Any use of a deprecated API **fails the build**, so the policy is enforced automatically and doesn't depend on remembering it.

**Use**
- Built-in generics and `X | None` unions (`list[str]`, `dict[str, int]`), which work on 3.10 at runtime
- `pathlib.Path` and `encoding="utf-8"` on every file open/read/write
- `importlib.resources.files("md2html") / "templates" / "page.html"` to load the template
- `dataclasses`, `re`, `html.escape`, `argparse`, `datetime.now(timezone.utc)` if timestamps are needed
- `pyproject.toml` (PEP 621) with `license = "MIT"` as an SPDX string and `requires-python = ">=3.10"`

**Avoid (deprecated or removed at some point in 3.10 → current)**
- `typing.List`, `Dict`, `Optional`, `Union` and similar aliases
- `datetime.utcnow()` / `utcfromtimestamp()` (deprecated in 3.12)
- `distutils`, `pkg_resources`, `setup.py` / `setup.cfg` packaging
- `importlib.resources` legacy functions (`open_text`, `read_text`, `path`…) in favour of `files()`
- `asyncio.get_event_loop()` without a running loop (not needed anyway)
- `argparse` arguments deprecated in 3.14 (e.g. `type`/`choices`/`metavar` on `BooleanOptionalAction`), and `FileType` (deprecated in 3.14). Paths are taken as `str` and converted to `Path` instead.
- Anything newer than 3.10, such as `match` with fancy features from later versions, `tomllib` (3.11+), `typing.Self` (3.11+) or PEP 695 generics (3.12+)

**Tooling enforcement**
- `ruff` with `target-version = "py310"` and rule sets `E, F, W, I, UP, B`. `UP` (pyupgrade) flags old typing aliases and outdated idioms.
- CI matrix: **3.10, 3.11, 3.12, 3.13, 3.14** (plus the newest release when it is available in `actions/setup-python`)

## 5. Testing Strategy

### Unit tests (aim for 85–90%; CI-enforced minimum 75%)
Isolated tests using `pytest` and `@pytest.mark.parametrize`:
- `inline.py`: each emphasis type, nesting (`***bold italic***`), links, images, code spans that contain `*`, escaping `<`/`&`, unmatched or stray markers
- `parser.py`: each block type, transitions between blocks, blank-line handling, nested lists, unterminated code fence, empty input, `#######`
- `renderer.py`: template output, title escaping, optional CSS, each node → HTML
- `cli.py`: argument parsing (calling `main(argv)` directly), missing file → exit 1, `--help`

### Integration tests (7; requirement is 5)
These use pytest's `tmp_path` with real files on disk:
1. Single `.md` file → `.html` file that matches an expected fixture
2. Directory of multiple files (including subfolders) → mirrored `.html` tree
3. CLI run as a subprocess (`sys.executable -m md2html …`), checking the exit code and output file
4. `--output` directory is created when it doesn't exist
5. Full-feature fixture (all syntax) → output parsed with `html.parser.HTMLParser` to check tags are balanced
6. Missing input path via subprocess → non-zero exit code and a readable stderr message
7. Unicode content (emoji, accented characters, CJK) round-trips as UTF-8

Integration tests are marked `@pytest.mark.integration` so you can run them on their own with `pytest -m integration`.

### `pyproject.toml` test config
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--cov=md2html --cov-report=term-missing --cov-report=xml --cov-fail-under=75"
markers = ["integration: end-to-end tests"]
filterwarnings = ["error::DeprecationWarning", "error::PendingDeprecationWarning"]
```

## 6. GitHub Setup

1. Create an empty GitHub repo, add it as `origin`, and push `main`.
2. **Branch protection on `main`**: require pull requests and require the CI checks (all matrix jobs) to pass before merging.
3. Workflow: feature branch → PR → CI runs → merge → CI runs again on `main`.
4. **Pages**: Settings → Pages → Source: **GitHub Actions**.
5. **GHCR**: no secrets needed. The workflow uses the built-in `GITHUB_TOKEN` with `packages: write`. After the first push, set the package's visibility to public if you want anyone to be able to pull it.

## 7. CI Workflow: `.github/workflows/ci.yml`

**Triggers:** `push` (all branches), `pull_request` to `main`.

```mermaid
flowchart LR
    A["push / PR"] --> B["Checkout"]
    B --> C["setup-python matrix 3.10 to 3.14"]
    C --> D["pip install -e .[dev]"]
    D --> E["ruff check"]
    E --> F["pytest: unit + integration, coverage at least 75%, deprecations = errors"]
    F --> G["python -m build: wheel + sdist"]
    G --> H["Upload dist and coverage.xml artifacts"]
    F --> I["docker build to check the image builds"]
```

Extras: a coverage summary written to the job summary, and CI status + coverage badges in the README.

## 8. One-Click Deployment: `.github/workflows/release.yml`

**Triggers:** `workflow_dispatch` (Actions tab → *Release* → **Run workflow**, with a `version` input) and pushing a `v*` tag.

```mermaid
flowchart TD
    A["Click Run workflow, or push tag v1.0.0"] --> B["Re-run full test suite"]
    B --> C["Build and push Docker image to ghcr.io, tagged with the version and latest"]
    B --> D["Install md2html, convert docs/*.md to site/"]
    D --> E["upload-pages-artifact, then deploy-pages"]
    C --> F["Job summary: image URL and Pages URL"]
    E --> F
```

- **Docker image** (`python:3.x-slim` base, multi-stage, non-root user):
  `docker run --rm -v "${PWD}:/data" ghcr.io/<user>/md2html /data/notes.md`
- **GitHub Pages**: the project's own `docs/` Markdown, converted by the tool and hosted at `https://<user>.github.io/<repo>/`. This shows that both the build and the deployment work.

## 9. Implementation Order (Milestones)

1. **Scaffold**: `pyproject.toml`, `src/` layout, `.gitignore`, then push to GitHub.
2. **CI first**: `ci.yml` with a placeholder test, so automation and the version matrix work from day one.
3. **Core features (TDD)**: `inline.py` → `parser.py` → `renderer.py` → `converter.py` → `cli.py`, writing unit tests alongside each.
4. **Integration tests** + fixtures.
5. **Turn on the coverage gate** and branch protection.
6. **Dockerfile** + `release.yml` (GHCR + Pages).
7. **Docs**: README usage, badges, and "How to deploy: Actions → Release → Run workflow"; sample pages in `docs/`.
8. **Demo run**: trigger a release, check the Pages site and `docker run`, and take screenshots for your report.

## 10. Tooling Summary

| Purpose | Tool |
|---|---|
| Language | Python ≥ 3.10, standard library only at runtime |
| Tests | `pytest`, `pytest-cov` |
| Lint/format | `ruff` (`target-version = "py310"`, `UP` rules) |
| Packaging | `pyproject.toml` + `build` (setuptools backend, no `setup.py`) |
| CI/CD | GitHub Actions (`actions/checkout`, `setup-python`, `docker/build-push-action`, `actions/deploy-pages`) |
| Deployment | GitHub Pages, GitHub Container Registry |
