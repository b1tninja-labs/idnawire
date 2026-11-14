"""RFC 5892 derived property: the exceptions, each category, and the algorithm's order."""

from __future__ import annotations

import pytest

from idnawire import Property, derived_property, ucd
from idnawire.derived import EXCEPTIONS


@pytest.mark.parametrize(
    ("cp", "value"),
    [
        (0x002D, Property.PVALID),  # LDH
        (0x0030, Property.PVALID),
        (0x0061, Property.PVALID),
        (0x0041, Property.DISALLOWED),  # unstable under case folding
        (0x005F, Property.DISALLOWED),  # underscore
        (0x002E, Property.DISALLOWED),  # full stop is the separator, not a label character
        (0x0020, Property.DISALLOWED),
        (0x00DF, Property.PVALID),  # exception F: sharp s
        (0x03C2, Property.PVALID),  # exception F: final sigma
        (0x3007, Property.PVALID),
        (0x00B7, Property.CONTEXTO),
        (0x0660, Property.CONTEXTO),
        (0x06F9, Property.CONTEXTO),
        (0x30FB, Property.CONTEXTO),
        (0x200C, Property.CONTEXTJ),
        (0x200D, Property.CONTEXTJ),
        (0x0640, Property.DISALLOWED),  # exception F: tatweel
        (0x303B, Property.DISALLOWED),
        (0x00FC, Property.PVALID),  # u with diaeresis
        (0x00DC, Property.DISALLOWED),
        (0x4E00, Property.PVALID),
        (0x1100, Property.DISALLOWED),  # old Hangul jamo (rule I)
        (0x1160, Property.DISALLOWED),
        (0x11A8, Property.DISALLOWED),
        (0xD7B0, Property.DISALLOWED),
        (0xAC00, Property.PVALID),  # precomposed Hangul syllable
        (0x034F, Property.DISALLOWED),  # combining grapheme joiner: default ignorable Mn
        (0xFE0F, Property.DISALLOWED),  # variation selector
        (0xE0100, Property.DISALLOWED),
        (0x17B4, Property.DISALLOWED),  # RFC 9233 appendix A lists 17B4..17B5 DISALLOWED
        (0x20D0, Property.DISALLOWED),  # rule D block: combining marks for symbols
        (0x1D100, Property.DISALLOWED),  # musical symbols
        (0x1D200, Property.DISALLOWED),  # ancient Greek musical notation
        (0xFFFE, Property.DISALLOWED),  # noncharacter is not UNASSIGNED
        (0xFDD0, Property.DISALLOWED),
        (0x10FFFF, Property.DISALLOWED),
        (0xD800, Property.DISALLOWED),  # surrogate
        (0x0378, Property.UNASSIGNED),
        (0xE0FFF, Property.UNASSIGNED),
        (0x0300, Property.PVALID),  # combining grave accent is Mn
        (0x2126, Property.DISALLOWED),  # ohm sign is not NFKC stable
        (0xFF21, Property.DISALLOWED),  # fullwidth capital A
    ],
)
def test_derived_property_values(cp: int, value: Property) -> None:
    assert derived_property(cp) is value


def test_exceptions_table_has_the_forty_one_code_points_of_section_2_6() -> None:
    assert len(EXCEPTIONS) == 41
    by_value: dict[Property, int] = {}
    for value in EXCEPTIONS.values():
        by_value[value] = by_value.get(value, 0) + 1
    assert by_value == {Property.PVALID: 6, Property.CONTEXTO: 25, Property.DISALLOWED: 10}


def test_exceptions_win_over_every_other_rule() -> None:
    # U+0640 is Lm, stable and LetterDigits: rule A alone would say PVALID.
    assert ucd.category(0x0640) == "Lm"
    assert derived_property(0x0640) is Property.DISALLOWED
    # U+00DF is Ll but not NFKC-case-stable: the unstable rule alone would say DISALLOWED.
    assert derived_property(0x00DF) is Property.PVALID


def test_out_of_range_is_a_value_error() -> None:
    with pytest.raises(ValueError):
        derived_property(0x110000)
    with pytest.raises(ValueError):
        derived_property(-1)


def test_unicode_version_is_reported_and_matches_the_interpreter() -> None:
    import unicodedata

    assert ucd.unicode_version() == unicodedata.unidata_version
    major = int(ucd.unicode_version().split(".")[0])
    assert major >= 15


def test_code_points_newer_than_the_interpreters_unicode_are_unassigned() -> None:
    # Whatever the interpreter's version, the first unassigned code point of a plane-0 gap is UNASSIGNED
    # and never PVALID: a library built on this data refuses what it does not know (RFC 5891 section 5.4).
    unassigned = [cp for cp in range(0x0370, 0x0400) if ucd.category(cp) == "Cn"]
    assert unassigned
    assert all(derived_property(cp) is Property.UNASSIGNED for cp in unassigned)
