"""The derived property computed here against the tables printed in two RFCs.

RFC 5892 Appendix B lists the derived property of all 1,114,112 code points for Unicode 5.2.
RFC 9233 Appendices A to F list, for Unicode 6.0.0 through 12.0.0, every code point whose value moved from
UNASSIGNED. Together they pin the computation on 28,546 code points the RFC authors computed independently.

The RFC text is read from a directory outside the repository, named by ``IDNAWIRE_RFC_DIR`` (the rfclib
mirror's ``rfc`` folder holds ``rfc5892.txt`` and ``rfc9233.txt``), and each file is pinned by size and sha256.
The tests skip, loudly, when the variable is unset; nothing from either RFC is vendored.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import re

import pytest

from idnawire import derived_property

PINS = {
    "rfc5892.txt": (187370, "606dd3619e1d17b3625ef323ac44b0aad272712d067692185d1e417416b66c70"),
    "rfc9233.txt": (70045, "cf3f2a3d2aefb37acff9434cdc3b1ca9317d7dc3d8867a821e656b9ce11063e1"),
}
LINE = re.compile(r"^([0-9A-F]{4,6})(?:\.\.([0-9A-F]{4,6}))?\s*;\s*(\w+)\s*#")

#: RFC 6452 and RFC 9233 section 1: the three incompatible changes between Unicode 5.2.0 and 6.0.0.
KNOWN_5_2_TO_6_0 = {0x0CF1: "PVALID", 0x0CF2: "PVALID", 0x19DA: "DISALLOWED"}


def _read(name: str) -> list[str]:
    root = os.environ.get("IDNAWIRE_RFC_DIR")
    if not root:
        pytest.skip(
            "IDNAWIRE_RFC_DIR is not set; the RFC cross-check needs rfc5892.txt and rfc9233.txt"
        )
    path = pathlib.Path(root) / name
    if not path.is_file():
        pytest.skip(f"{path} is absent")
    data = path.read_bytes()
    if name in PINS:
        size, digest = PINS[name]
        assert len(data) == size, f"{name}: size changed"
        assert hashlib.sha256(data).hexdigest() == digest, f"{name}: sha256 changed"
    return data.decode("utf-8").splitlines()


def _table(lines: list[str], start: int = 0) -> dict[int, str]:
    out: dict[int, str] = {}
    for line in lines[start:]:
        m = LINE.match(line)
        if m:
            for cp in range(int(m[1], 16), int(m[2] or m[1], 16) + 1):
                out[cp] = m[3]
    return out


def test_rfc5892_appendix_b_matches_for_every_code_point_assigned_in_unicode_5_2() -> None:
    table = _table(_read("rfc5892.txt"))
    assert len(table) == 0x110000
    moved = {
        cp: derived_property(cp).value
        for cp, expected in table.items()
        if expected != "UNASSIGNED" and derived_property(cp).value != expected
    }
    assert moved == KNOWN_5_2_TO_6_0


def test_rfc5892_appendix_b_unassigned_code_points_never_became_contextual_or_join() -> None:
    table = _table(_read("rfc5892.txt"))
    became = {
        derived_property(cp).value
        for cp, expected in table.items()
        if expected == "UNASSIGNED" and derived_property(cp).value != "UNASSIGNED"
    }
    assert became <= {"PVALID", "DISALLOWED"}


def test_rfc9233_appendices_a_to_f_match_the_final_value_of_each_listed_code_point() -> None:
    lines = _read("rfc9233.txt")
    start = next(i for i, line in enumerate(lines) if line.startswith("Appendix A.  Changes"))
    final = _table(lines, start)
    # Appendix F lists only changes from UNASSIGNED; the DISALLOWED to PVALID move of U+111C9 between Unicode
    # 11.0.0 and 12.0.0 is stated in section 4 and section 3.4, not as a table row.
    assert final[0x111C9] == "DISALLOWED"
    final[0x111C9] = "PVALID"
    assert len(final) > 25000
    wrong = {hex(cp): v for cp, v in final.items() if derived_property(cp).value != v}
    assert wrong == {}
