"""RFC 5893 section 2: the six conditions of the Bidi rule."""

from __future__ import annotations

import pytest

from idnawire import BidiError, check_bidi, is_rtl_label

ALEF = "א"
BET = "ב"
ARABIC_ALEF = "ا"
POINT = "ְ"  # Hebrew point sheva, Bidi class NSM


@pytest.mark.parametrize(
    "label",
    [
        "abc",
        "ab1",
        "a-b",
        ALEF + BET,
        ALEF + BET + "1",
        ALEF + "-" + BET,
        ALEF + BET + POINT,
        ARABIC_ALEF + "١",  # AL then AN
        "ab" + POINT,
    ],
)
def test_labels_that_satisfy_the_rule(label: str) -> None:
    check_bidi(label)


@pytest.mark.parametrize(
    ("label", "rule"),
    [
        ("1" + ALEF, "rfc5893-2.1"),  # first is EN
        ("-a", "rfc5893-2.1"),  # first is ES
        ("", "rfc5893-2.1"),
        (ALEF + "a", "rfc5893-2.2"),  # L inside an RTL label
        (ALEF + BET + "-", "rfc5893-2.3"),  # ends in ES
        (ALEF + POINT + "-", "rfc5893-2.3"),
        (ALEF + "1١", "rfc5893-2.4"),  # EN and AN together
        ("a" + ALEF, "rfc5893-2.5"),  # R inside an LTR label
        ("a١", "rfc5893-2.5"),  # AN inside an LTR label
        ("ab-", "rfc5893-2.6"),
    ],
)
def test_each_condition_fails_with_its_number(label: str, rule: str) -> None:
    with pytest.raises(BidiError) as caught:
        check_bidi(label)
    assert caught.value.rule == rule


def test_rtl_label_means_r_al_or_an_present() -> None:
    assert is_rtl_label(ALEF)
    assert is_rtl_label("a١")
    assert not is_rtl_label("abc1")
    assert not is_rtl_label("")
