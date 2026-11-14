# Instructions for coding agents

IDNA 2008 in the standard library: Punycode (RFC 3492), the derived property and contextual rules (RFC 5892, RFC 8753),
the Bidi rule (RFC 5893) and the registration and lookup protocols (RFC 5891) on labels and names. `ROADMAP.md` is the work
queue and the honest status, `PLAN.md` says what this is and is not, `docs/rfc-map.md` lists every source. Read those
before changing anything. This file takes precedence over `D:\code\AGENTS.md` for work in this project.

## Commands

Run from this directory, never from `D:\code`:

    PYTHONDONTWRITEBYTECODE=1 python -m pytest -q
    PYTHONDONTWRITEBYTECODE=1 python -O -m pytest -q
    python -m ruff check idnawire tests
    python -m ruff format --check idnawire tests
    python -m mypy idnawire tests

All five must pass. Set `IDNAWIRE_RFC_DIR` to a directory holding `rfc5892.txt` and `rfc9233.txt` (the rfclib mirror's `rfc`
folder) to run `tests/test_rfc_crosscheck.py`; without it those three tests skip with the reason. The files are pinned by size
and sha256 in the test and never copied into the tree.

## Dependencies

Standard library only, and no network module; `tests/test_hygiene.py` enforces it. Unicode data is `unicodedata`, so the
Unicode version is the interpreter's: say so in anything that depends on it.

## Invariants

1. **Roadmap honesty.** `[ok]` only if the test named in the Evidence cell exists and passes.
2. **No mapping.** Input is NFC and already lowercase; uppercase, NFD and compatibility forms are refused, not fixed
   (RFC 5891 sections 4.1 and 5.2). Do not add case folding or UTS #46 behaviour; `idna.mapping` is `[no]`.
3. **Fail closed on unknown data.** A code point newer than `unicodedata` is UNASSIGNED and refused. `Script` and
   `Joining_Type` come from `idnawire/_ucd_tables.py` (generated from Scripts.txt and ArabicShaping.txt 16.0.0 by
   `tools/gen_ucd_tables.py`) and are exact only when the interpreter's Unicode version equals the table's; on any other
   interpreter a property this project cannot compute exactly either follows a documented approximation or refuses; it
   never guesses "valid". Never edit the generated module by hand: regenerate it.
4. **Only `IdnaError` escapes** on hostile input, and every input is length-checked before work (`Limits`).
5. **RFC text is read, not remembered.** Every rule id (`rfc5891-4.2.3.1`) names a section that was read. Where an erratum
   or an update (RFC 8753) changes a rule, the code follows the update and the test names it.
6. **Real Unicode or RFC data is not committed.** Tests read the RFC tables from `IDNAWIRE_RFC_DIR`, the Unicode
   files from `IDNAWIRE_UCD_DIR` and the IANA registry CSV from `IDNAWIRE_IANA_DIR`; each is pinned by size and sha256
   and the tests skip loudly without it. The generated `_ucd_tables.py` is derived ranges, not a copy of a file.

## Style

Python 3.12 or newer. `from __future__ import annotations` first, ABCs from `collections.abc`, `X | None`,
`datetime.UTC`. Let `ruff format` decide line breaks. Commit messages carry no AI attribution. Check
`git rev-parse --show-toplevel` before committing: this directory is its own repository.
