"""Repository hygiene: standard library only, no data files, no control bytes, and the honesty rule for ROADMAP.md."""

from __future__ import annotations

import ast
import pathlib
import sys
from collections.abc import Iterator

import idnawire

ROOT = pathlib.Path(__file__).resolve().parents[1]
PKG = pathlib.Path(idnawire.__file__).resolve().parent
SKIP = {
    ".git",
    ".github",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "__pycache__",
    "dist",
    "build",
}
DATA = {".json", ".xml", ".csv", ".zip", ".gz", ".xz", ".txt", ".tar", ".yaml", ".yml"}
BAR = chr(124)
TICK = chr(96)
STATUSES = {"[ok]", "[part]", "[ ]", "[no]"}


def tree() -> Iterator[pathlib.Path]:
    for path in ROOT.rglob("*"):
        if path.is_file() and not (set(path.relative_to(ROOT).parts) & SKIP):
            yield path


def test_package_imports_only_the_standard_library_and_itself() -> None:
    stdlib = set(sys.stdlib_module_names)
    network = {"urllib", "http", "socket", "ssl", "asyncio", "subprocess", "sqlite3"}
    for path in PKG.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            for name in names:
                top = name.partition(".")[0]
                assert top in stdlib or top == "idnawire", (path.name, name)
                assert top not in network, (path.name, name)


def test_no_unicode_or_rfc_data_files_in_the_tree() -> None:
    found = [p.name for p in tree() if p.suffix.lower() in DATA]
    assert not found, found


def test_no_control_bytes_in_text_sources() -> None:
    bad = []
    for path in tree():
        text = path.suffix in {".py", ".md", ".toml", ".yml"} or path.name in {"LICENSE", "NOTICE"}
        if text and any(b < 0x20 and b not in (9, 10, 13) for b in path.read_bytes()):
            bad.append(path.name)
    assert not bad, bad


def _rows() -> list[dict[str, str]]:
    out = []
    for line in (ROOT / "ROADMAP.md").read_text(encoding="utf-8").splitlines():
        if line.startswith(BAR + " " + TICK + "idna."):
            cells = [c.strip() for c in line.split(BAR)]
            out.append(
                {
                    "id": cells[1].strip(TICK),
                    "status": cells[4].strip(TICK),
                    "evidence": cells[5].strip(TICK),
                }
            )
    return out


def test_roadmap_rows_have_known_statuses_and_unique_lowercase_ids() -> None:
    rows = _rows()
    assert len(rows) > 15
    assert all(r["status"] in STATUSES for r in rows)
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids))
    assert all(i == i.lower() for i in ids)


def test_a_row_claimed_done_names_a_test_that_exists() -> None:
    problems = []
    for r in _rows():
        if r["status"] != "[ok]":
            continue
        file, sep, name = r["evidence"].partition("::")
        path = ROOT / file.strip()
        if not sep or not path.is_file():
            problems.append(f"{r['id']}: {r['evidence']!r}")
        elif f"def {name.split('[')[0].strip()}(" not in path.read_text(encoding="utf-8"):
            problems.append(f"{r['id']}: no {name}")
    assert not problems, problems


def test_an_open_row_does_not_claim_a_passing_test() -> None:
    bad = [
        r["id"]
        for r in _rows()
        if r["status"] == "[ ]" and "::" in r["evidence"] and "to be written" not in r["evidence"]
    ]
    assert not bad, bad
