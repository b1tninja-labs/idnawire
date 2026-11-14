"""RFC 5892 Appendix A contextual rules, with RFC 8753 section 6 (Erratum 3312) applied."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable

import pytest

from idnawire import ContextError, Properties, check_context, ucd

VIRAMA = "्"
ZWNJ = "‌"
ZWJ = "‍"


def _joining(table: dict[int, str]) -> Callable[[int], str | None]:
    def joining_type(cp: int) -> str | None:
        return table.get(cp) or ucd.default_joining_type(cp)

    return joining_type


PERSIAN = Properties(joining_type=_joining({0x0628: "D", 0x0627: "R", 0x0644: "D"}))


def test_zwnj_after_a_virama_is_valid() -> None:
    check_context("क" + VIRAMA + ZWNJ + "ष")


def test_zwj_after_a_virama_is_valid_and_elsewhere_is_not() -> None:
    check_context("क" + VIRAMA + ZWJ + "ष")
    with pytest.raises(ContextError):
        check_context("क" + ZWJ + "ष")


def test_a_join_control_at_the_start_is_undefined_and_so_invalid() -> None:
    with pytest.raises(ContextError):
        check_context(ZWNJ + "ष")
    with pytest.raises(ContextError):
        check_context(ZWJ + "ष")


def test_zwnj_between_joining_letters_needs_a_joining_type_table() -> None:
    label = "ب" + ZWNJ + "ا"
    check_context(label, props=PERSIAN)
    # An interpreter whose Unicode version is not the generated table's knows no L, D or R, so the
    # joining branch fails closed rather than guessing.
    unknown = Properties(
        joining_type=lambda cp: "T" if unicodedata.category(chr(cp)) in ("Mn", "Me", "Cf") else None
    )
    with pytest.raises(ContextError):
        check_context(label, props=unknown)


def test_default_joining_type_is_exact_when_the_table_matches_the_interpreter() -> None:
    if not ucd._TABLES_EXACT:
        pytest.skip("this interpreter's Unicode version is not the generated table's")
    check_context("ب" + ZWNJ + "ا")  # D, ZWNJ, R: valid on the default properties
    with pytest.raises(ContextError):
        check_context("ا" + ZWNJ + "ا")  # R before is not L or D


def test_fallback_when_the_table_does_not_match_the_interpreter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ucd, "_TABLES_EXACT", False)
    assert ucd.default_joining_type(0x0628) is None  # unknown, not "non-joining"
    assert ucd.default_joining_type(0x0300) == "T"
    assert ucd.script_of(0x03B1) == "Greek"  # the name-based approximation still answers
    with pytest.raises(ContextError):
        check_context("ب" + ZWNJ + "ا")


def test_zwnj_joining_branch_skips_transparent_characters_on_both_sides() -> None:
    label = "بَ" + ZWNJ + "َا"  # D, Mn(T), ZWNJ, Mn(T), R
    check_context(label, props=PERSIAN)


def test_zwnj_joining_branch_needs_l_or_d_before_and_r_or_d_after() -> None:
    with pytest.raises(ContextError):
        check_context("ا" + ZWNJ + "ا", props=PERSIAN)  # R before
    with pytest.raises(ContextError):
        check_context("ب" + ZWNJ + "بب"[:0], props=PERSIAN)  # nothing after


def test_every_occurrence_of_a_rule_must_hold() -> None:
    # Erratum 3312, RFC 8753 section 6: the second ZWNJ has no joining letter after it.
    good = "ب" + ZWNJ + "ا"
    check_context(good, props=PERSIAN)
    with pytest.raises(ContextError):
        check_context(good + ZWNJ, props=PERSIAN)
    # And the corrected regular expression is about this occurrence of the code point: a ZWNJ elsewhere in
    # the label that happens to match must not vouch for one that does not.
    with pytest.raises(ContextError):
        check_context("ا" + ZWNJ + "ا" + good, props=PERSIAN)


def test_middle_dot_only_between_two_l() -> None:
    check_context("l·l")
    for bad in ("a·l", "l·a", "·l", "l·", "·"):
        with pytest.raises(ContextError):
            check_context(bad)


def test_keraia_needs_a_following_greek_character() -> None:
    check_context("͵α")
    with pytest.raises(ContextError):
        check_context("͵a")
    with pytest.raises(ContextError):
        check_context("α͵")


def test_geresh_and_gershayim_need_a_preceding_hebrew_character() -> None:
    for mark in ("׳", "״"):
        check_context("א" + mark)
        with pytest.raises(ContextError):
            check_context("a" + mark)
        with pytest.raises(ContextError):
            check_context(mark + "א")


def test_katakana_middle_dot_needs_hiragana_katakana_or_han_somewhere() -> None:
    check_context("ab・日")  # Han
    check_context("・あ")  # Hiragana
    check_context("・ア")  # Katakana
    with pytest.raises(ContextError):
        check_context("ab・cd")
    with pytest.raises(ContextError):
        check_context("・")


def test_katakana_middle_dot_is_not_itself_in_any_of_the_scripts() -> None:
    # RFC 5892 A.7: its Script is none of the three. Neither is the prolonged sound mark (Common).
    assert ucd.script_of(0x30FB) is None
    assert ucd.script_of(0x30FC) is None
    with pytest.raises(ContextError):
        check_context("・ー")


def test_arabic_indic_digits_do_not_mix_with_extended_ones() -> None:
    check_context("٠١")
    check_context("۰۱")
    with pytest.raises(ContextError):
        check_context("٠۰")
    with pytest.raises(ContextError):
        check_context("۹a٩")


def test_contexto_only_needs_a_rule_at_lookup_but_contextj_is_always_evaluated() -> None:
    check_context("a·b", contexto=False)  # a CONTEXTO rule exists, so lookup passes it
    with pytest.raises(ContextError):
        check_context(
            "a" + ZWNJ + "b", contexto=False
        )  # CONTEXTJ is evaluated at lookup (Appendix A "Lookup")


def test_script_names_the_five_scripts_and_nothing_else() -> None:
    assert ucd.script_of(0x03B1) == "Greek"
    assert ucd.script_of(0x05D0) == "Hebrew"
    assert ucd.script_of(0x05F3) == "Hebrew"
    assert ucd.script_of(0x3042) == "Hiragana"
    assert ucd.script_of(0x30A2) == "Katakana"
    assert ucd.script_of(0x65E5) == "Han"
    assert ucd.script_of(0x3005) == "Han"
    assert ucd.script_of(0x0061) is None
    # the keraia is itself Greek (Scripts.txt); the name-based fallback excludes it
    assert ucd.script_of(0x0375) == ("Greek" if ucd._TABLES_EXACT else None)
    assert ucd.script_of(0x0345) is None  # combining Greek ypogegrammeni is Inherited
