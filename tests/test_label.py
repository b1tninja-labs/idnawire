"""RFC 5891 registration and lookup on labels and names."""

from __future__ import annotations

import contextlib
import pathlib
import random

import pytest

from idnawire import (
    BidiError,
    IdnaError,
    InvalidLabel,
    LabelKind,
    LimitExceeded,
    Limits,
    Mode,
    check_registration_pair,
    classify,
    punycode,
    to_a_label,
    to_ascii,
    to_u_label,
    to_unicode,
)

REG = Mode.REGISTRATION


def test_classification_follows_rfc_5890_figure_1() -> None:
    assert classify("") is LabelKind.EMPTY
    assert classify("example") is LabelKind.NR_LDH
    assert classify("ab--cd") is LabelKind.RESERVED_LDH
    assert classify("xn--bcher-kva") is LabelKind.XN
    assert classify("XN--bcher-kva") is LabelKind.XN
    assert classify("bücher") is LabelKind.UNICODE
    assert classify("_tcp") is LabelKind.NON_LDH
    assert classify("-a") is LabelKind.NON_LDH
    assert classify("a-") is LabelKind.NON_LDH


@pytest.mark.parametrize(
    ("u", "a"),
    [
        ("bücher", "xn--bcher-kva"),
        ("faß", "xn--fa-hia"),
        ("münchen", "xn--mnchen-3ya"),
        ("中文", "xn--fiq228c"),
        ("例え", "xn--r8jz45g"),
    ],
)
def test_u_label_and_a_label_convert_both_ways(u: str, a: str) -> None:
    for mode in Mode:
        assert to_a_label(u, mode) == a
        assert to_u_label(a, mode) == u
    check_registration_pair(u, a)


def test_the_sharp_s_and_final_sigma_are_kept_not_mapped() -> None:
    # IDNA2008 keeps U+00DF and U+03C2 (RFC 5892 section 2.6) where IDNA2003 mapped them.
    assert to_a_label("οδός").startswith("xn--")
    assert to_u_label(to_a_label("faß")) == "faß"


def test_no_mapping_uppercase_and_nfd_are_refused() -> None:
    for bad in ("Bücher", "bücher", "ｂücher"):
        with pytest.raises(InvalidLabel):
            to_a_label(bad)


def test_hyphen_rules_differ_between_registration_and_lookup() -> None:
    with pytest.raises(InvalidLabel) as caught:
        to_a_label("üa--b")
    assert caught.value.rule == "rfc5891-5.4"
    assert to_a_label("-ü").startswith("xn--")
    with pytest.raises(InvalidLabel) as reg:
        to_a_label("-ü", REG)
    assert reg.value.rule == "rfc5891-4.2.3.1"
    with pytest.raises(InvalidLabel):
        to_a_label("ü-", REG)


def test_leading_combining_mark_is_refused() -> None:
    with pytest.raises(InvalidLabel) as caught:
        to_a_label("̈a")
    assert caught.value.rule == "rfc5891-5.4"


def test_ldh_labels_pass_through_and_reserved_ones_do_not() -> None:
    assert to_a_label("example-1") == "example-1"
    with pytest.raises(InvalidLabel):
        to_a_label("ab--cd")
    with pytest.raises(InvalidLabel):
        to_a_label("_dmarc")
    assert to_a_label("_dmarc", strict_ldh=False) == "_dmarc"


def test_a_label_case_lookup_lowercases_and_registration_refuses() -> None:
    assert to_a_label("XN--BCHER-KVA") == "xn--bcher-kva"
    assert to_u_label("XN--BCHER-KVA") == "bücher"
    with pytest.raises(InvalidLabel) as caught:
        to_u_label("XN--BCHER-KVA", REG)
    assert caught.value.rule == "rfc5891-4.2.1"


def test_fake_a_labels_are_refused() -> None:
    for fake in ("xn--", "xn--a", "xn--ab-c", "xn--9999999999999999", "xn--abc-"):
        with pytest.raises(InvalidLabel):
            to_u_label(fake)
    # Uppercase in the basic part is lowercased by lookup (RFC 5891 section 5.3) and refused by registration.
    assert to_u_label("xn--" + punycode.encode("Bü")) == "bü"
    with pytest.raises(InvalidLabel):
        to_u_label("xn--" + punycode.encode("Bü"), REG)
    # A code point that decodes but is DISALLOWED.
    with pytest.raises(InvalidLabel):
        to_u_label("xn--" + punycode.encode("Ü"))


def test_registration_pair_must_agree() -> None:
    with pytest.raises(InvalidLabel):
        check_registration_pair("münchen", "xn--bcher-kva")
    with pytest.raises(InvalidLabel):
        check_registration_pair("bücher", "xn--bcher-kva-")


def test_label_length_limit_is_the_ace_length() -> None:
    to_a_label("一" * 15)
    with pytest.raises(LimitExceeded):
        to_a_label("一" * 60)
    with pytest.raises(LimitExceeded):
        to_a_label("a" * 64)
    assert to_a_label("a" * 63) == "a" * 63


def test_contextual_rule_applies_through_the_protocol() -> None:
    assert to_a_label("l·l").startswith("xn--")
    with pytest.raises(InvalidLabel):
        to_a_label("a·l")
    with pytest.raises(InvalidLabel):
        to_a_label("a‌b")


def test_name_conversion_keeps_the_trailing_dot_and_ascii_labels() -> None:
    assert to_ascii("www.bücher.example.") == "www.xn--bcher-kva.example."
    assert to_unicode("www.xn--bcher-kva.example.") == "www.bücher.example."
    assert to_ascii("example.com") == "example.com"


@pytest.mark.parametrize("bad", ["", ".", "a..b", ".example", "a b.example"])
def test_name_with_an_empty_or_invalid_label_is_refused(bad: str) -> None:
    with pytest.raises(InvalidLabel):
        to_ascii(bad)


def test_ideographic_full_stop_is_not_a_separator() -> None:
    with pytest.raises(InvalidLabel):
        to_ascii("example。com")


@pytest.mark.parametrize("mode", list(Mode))
def test_homograph_and_mixed_script_labels_are_valid_idna_and_the_readme_says_so(
    mode: Mode,
) -> None:
    # RFC 5891 section 4.3 leaves confusability to registries; the README warns callers, so pin the behaviour
    mixed = "exаmple.com"  # Latin letters with a Cyrillic a
    all_cyrillic = "аррӏе.com"  # reads as "apple" in many fonts
    assert to_ascii(mixed, mode) == "xn--exmple-4nf.com"
    assert to_unicode(to_ascii(all_cyrillic, mode), mode) == all_cyrillic
    readme = (pathlib.Path(__file__).resolve().parent.parent / "README.md").read_text(
        encoding="utf-8"
    )
    assert "Valid is not safe" in readme
    assert "RFC 5891 section 4.3" in readme


def test_name_length_and_label_count_limits() -> None:
    with pytest.raises(LimitExceeded):
        to_ascii(".".join(["a" * 63] * 5))
    with pytest.raises(LimitExceeded):
        to_ascii(".".join(["a"] * 200))
    assert to_ascii(".".join(["a" * 63] * 3 + ["a" * 61])).count(".") == 3


def test_errors_say_which_label() -> None:
    with pytest.raises(InvalidLabel) as caught:
        to_ascii("ok.Bücher.example")
    assert "label 1" in str(caught.value)


def test_bidi_domain_applies_the_rule_to_every_label() -> None:
    to_ascii("אב.example")
    with pytest.raises(BidiError):
        to_ascii("אב.1com")
    to_ascii("אב.1com", check_bidi=False)  # lookup may omit it (RFC 5891 section 5.4)
    with pytest.raises(BidiError):
        to_ascii("אב.1com", REG, check_bidi=False)  # registration may not
    with pytest.raises(BidiError):
        to_ascii("aא")  # a single mixed label


def test_hostile_strings_raise_only_idna_errors() -> None:
    rng = random.Random(8)
    pool = [
        *"abcXYZ019-._ ",
        *["xn--", "ü", "‌", "‍", "·", "א", "١", "̈", "\ud800"],
        *["一", "\U0010ffff", "\x00", "。", "️", "ᄀ"],
    ]
    for _ in range(4000):
        text = "".join(rng.choice(pool) for _ in range(rng.randint(0, 40)))
        for fn in (to_ascii, to_unicode):
            for mode in Mode:
                with contextlib.suppress(IdnaError):
                    fn(text, mode)
        with contextlib.suppress(IdnaError):
            punycode.decode("".join(rng.choice("abz09-Aé") for _ in range(rng.randint(0, 30))))


def test_oversized_input_is_refused_before_work() -> None:
    with pytest.raises(LimitExceeded):
        to_ascii("a" * 5000)
    with pytest.raises(LimitExceeded):
        to_a_label("ü" * 5000)
    with pytest.raises(LimitExceeded):
        to_unicode("a.", limits=Limits(max_input_chars=1))
