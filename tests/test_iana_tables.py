"""The derived property computed here against IANA's "IDNA Rules and Derived Property Values" registry.

The registry (https://www.iana.org/assignments/idna-tables-12.0.0/idna-tables-properties.csv; the undated registry
URL redirects to it) carries Unicode 12.0.0, the version RFC 9233 Appendix F reviewed; IANA has not published a later
table. It is read from ``$IDNAWIRE_IANA_DIR/idna-tables-properties-12.0.0.csv`` (outside every repository), pinned by
size and sha256, and never vendored. The tests skip, loudly, when the variable is unset or the file is absent.

The interpreter carries a later Unicode version, so the comparison has two parts: every code point the registry does
not call UNASSIGNED must agree exactly, and every code point it does call UNASSIGNED may have been assigned since, but
only as PVALID or DISALLOWED, never as a contextual rule or an unknown value.
"""

from __future__ import annotations

import csv
import hashlib
import os
import pathlib
import unicodedata

import pytest

from idnawire import derived_property

NAME = "idna-tables-properties-12.0.0.csv"
SIZE = 161210
SHA256 = "160b72e33a377a84253393c572dc338879f39b93beccbb9cb9baebbf4d6dd743"
VALUES = {"PVALID", "CONTEXTJ", "CONTEXTO", "DISALLOWED", "UNASSIGNED"}


def _registry() -> dict[int, str]:
    root = os.environ.get("IDNAWIRE_IANA_DIR")
    if not root:
        pytest.skip(f"IDNAWIRE_IANA_DIR is not set; the registry cross-check needs {NAME}")
    path = pathlib.Path(root) / NAME
    if not path.is_file():
        pytest.skip(f"{path} is absent")
    data = path.read_bytes()
    assert len(data) == SIZE, f"{NAME}: size changed"
    assert hashlib.sha256(data).hexdigest() == SHA256, f"{NAME}: sha256 changed"
    rows = list(csv.reader(data.decode("utf-8").splitlines()))
    assert rows[0] == ["Codepoint", "Property", "Status", "Description"]
    table: dict[int, str] = {}
    for codepoint, prop, *_ in rows[1:]:
        low, _, high = codepoint.partition("-")
        assert prop in VALUES, prop
        for cp in range(int(low, 16), int(high or low, 16) + 1):
            assert cp not in table, f"U+{cp:04X} listed twice"
            table[cp] = prop
    return table


def test_the_registry_covers_every_code_point_once() -> None:
    assert sorted(_registry()) == list(range(0x110000))


def test_derived_property_matches_the_registry() -> None:
    table = _registry()
    moved = {
        cp: (expected, derived_property(cp).value)
        for cp, expected in table.items()
        if expected != "UNASSIGNED" and derived_property(cp).value != expected
    }
    assert moved == {}, "a code point the registry assigns in Unicode 12.0.0 disagrees"


def test_code_points_assigned_after_12_0_0_are_only_pvalid_or_disallowed() -> None:
    table = _registry()
    later = {
        cp: derived_property(cp).value
        for cp, expected in table.items()
        if expected == "UNASSIGNED" and derived_property(cp).value != "UNASSIGNED"
    }
    assert set(later.values()) <= {"PVALID", "DISALLOWED"}
    # and each really is assigned in the interpreter's database, not a noncharacter slipping through
    assert all(unicodedata.category(chr(cp)) != "Cn" for cp in later)
    if unicodedata.unidata_version == "16.0.0":
        assert (
            len(later) == 17070
        )  # 15,535 PVALID and 1,535 DISALLOWED, assigned in Unicode 13.0 to 16.0
        assert sum(v == "PVALID" for v in later.values()) == 15535
