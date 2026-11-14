"""The computed and generated Unicode properties against the Unicode Character Database files.

Reads ``Scripts.txt``, ``ArabicShaping.txt``, ``DerivedCoreProperties.txt`` and ``HangulSyllableType.txt`` of Unicode
16.0.0 from the directory ``$IDNAWIRE_UCD_DIR`` (outside every repository), each pinned by size and sha256, and never
vendored. Without the variable, or on an interpreter whose Unicode version is not the pinned one, the tests skip
loudly and say why. ``unicodedata`` itself is the reference for General_Category, so these tests also report whether
the interpreter's database agrees with the files it is checked against.
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import pathlib
import re
import unicodedata
from collections.abc import Callable

import pytest

from idnawire import _ucd_tables, ucd

PINNED_VERSION = "16.0.0"
PINS = {
    "Scripts.txt": (189588, "9e88f0a677df47311106340be8ede2ecdacd9c1c931831218d2be6d5508e0039"),
    "ArabicShaping.txt": (
        41236,
        "764f420cedfc8b43d9fec251c957a5d55fc45d40f6573f162990ed1dce7e36e0",
    ),
    "DerivedCoreProperties.txt": (
        1115959,
        "39d35161f2954497f69e08bdb9e701493f476a3d30222de20028feda36c1dabd",
    ),
    "HangulSyllableType.txt": (
        51360,
        "329612f2aea8672379d93202ca6fcd948b4f08062d4fc43ee31c7061c66ed279",
    ),
}
FIVE = {"Greek", "Hebrew", "Hiragana", "Katakana", "Han"}
LETTER_DIGIT = ("Ll", "Lu", "Lo", "Nd", "Lm", "Mn", "Mc")
#: How many code points the name-based approximation gets wrong against Scripts.txt 16.0.0, by (true, answered).
APPROXIMATION_ERRORS = 497


def _bytes(name: str) -> bytes:
    root = os.environ.get("IDNAWIRE_UCD_DIR")
    if not root:
        pytest.skip(f"IDNAWIRE_UCD_DIR is not set; the UCD cross-check needs {name}")
    if unicodedata.unidata_version != PINNED_VERSION:
        pytest.skip(
            f"the pinned UCD files are Unicode {PINNED_VERSION}; this interpreter carries "
            f"{unicodedata.unidata_version}"
        )
    path = pathlib.Path(root) / name
    if not path.is_file():
        pytest.skip(f"{path} is absent")
    data = path.read_bytes()
    size, digest = PINS[name]
    assert len(data) == size, f"{name}: size changed"
    assert hashlib.sha256(data).hexdigest() == digest, f"{name}: sha256 changed"
    return data


def _field_table(name: str) -> dict[int, str]:
    """Code point to the value after the first semicolon, for the files that list ranges."""
    table: dict[int, str] = {}
    for line in _bytes(name).decode("utf-8").splitlines():
        body = line.split("#", 1)[0].strip()
        if not body:
            continue
        span, _, value = (part.strip() for part in body.partition(";"))
        low, _, high = span.partition("..")
        for cp in range(int(low, 16), int(high or low, 16) + 1):
            table[cp] = value
    return table


def _property_set(name: str, wanted: str) -> set[int]:
    """Code points listed under one property of a file that lists several (DerivedCoreProperties.txt)."""
    found: set[int] = set()
    for line in _bytes(name).decode("utf-8").splitlines():
        body = line.split("#", 1)[0].strip()
        if not body:
            continue
        span, _, value = (part.strip() for part in body.partition(";"))
        if value == wanted:
            low, _, high = span.partition("..")
            found.update(range(int(low, 16), int(high or low, 16) + 1))
    return found


def _shaping() -> dict[int, str]:
    table: dict[int, str] = {}
    for line in _bytes("ArabicShaping.txt").decode("utf-8").splitlines():
        body = line.split("#", 1)[0].strip()
        if body:
            fields = [part.strip() for part in body.split(";")]
            table[int(fields[0], 16)] = fields[2]
    return table


def _scripts_five() -> dict[int, str]:
    return {cp: s for cp, s in _field_table("Scripts.txt").items() if s in FIVE}


def test_the_generated_module_was_built_from_exactly_these_files() -> None:
    assert _ucd_tables.UNICODE_VERSION == PINNED_VERSION
    for name in ("Scripts.txt", "ArabicShaping.txt"):
        assert _ucd_tables.SOURCES[name] == PINS[name]
        _bytes(name)


def test_the_generated_tables_are_what_the_generator_renders() -> None:
    tool = pathlib.Path(__file__).resolve().parents[1] / "tools" / "gen_ucd_tables.py"
    if not tool.is_file():
        pytest.skip("tools/gen_ucd_tables.py is not in this tree")
    spec = importlib.util.spec_from_file_location("gen_ucd_tables", tool)
    assert spec is not None
    assert spec.loader is not None
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    fresh: dict[str, object] = {}
    exec(  # noqa: S102 - the generator's own output
        compile(gen.render(_bytes("Scripts.txt"), _bytes("ArabicShaping.txt")), "<render>", "exec"),
        fresh,
    )
    for key in ("UNICODE_VERSION", "SOURCES", "SCRIPT_RANGES", "JOINING_RANGES"):
        assert fresh[key] == getattr(_ucd_tables, key), key


def test_script_of_equals_scripts_txt_for_every_code_point() -> None:
    expected = _scripts_five()
    wrong = [cp for cp in range(0x110000) if ucd.script_of(cp) != expected.get(cp)]
    assert wrong == []
    assert (
        ucd.table_script_of(0x0375) == "Greek"
    )  # the keraia is itself Greek, whatever its rule says
    assert ucd.script_of(0x30FB) is None  # KATAKANA MIDDLE DOT is Common
    assert (
        ucd.script_of(0x1B132) == "Hiragana"
    )  # HIRAGANA LETTER SMALL KO: a name the approximation misses


def test_the_name_based_approximation_is_wrong_for_the_pinned_number_of_code_points() -> None:
    """The fallback for other Unicode versions. This pins how good it is; it is not a claim that it is right."""
    expected = _scripts_five()
    wrong = [cp for cp in range(0x110000) if ucd.approximate_script_of(cp) != expected.get(cp)]
    assert len(wrong) == APPROXIMATION_ERRORS
    assert 0x37E in wrong  # GREEK QUESTION MARK is Common
    assert 0x32D0 in wrong  # CIRCLED KATAKANA A is Katakana, and the name says CIRCLED


def test_joining_type_equals_arabicshaping_then_the_general_category_rule() -> None:
    explicit = _shaping()

    def expected(cp: int) -> str:
        if cp in explicit:
            return explicit[cp]
        return "T" if unicodedata.category(chr(cp)) in ("Mn", "Me", "Cf") else "U"

    wrong = [cp for cp in range(0x110000) if ucd.default_joining_type(cp) != expected(cp)]
    assert wrong == []
    # a few values the file prints
    assert ucd.default_joining_type(0x0627) == "R"  # ARABIC LETTER ALEF
    assert ucd.default_joining_type(0x0628) == "D"  # ARABIC LETTER BEH
    assert ucd.default_joining_type(0x200C) == "U"
    assert ucd.default_joining_type(0x200D) == "C"
    assert ucd.default_joining_type(0x070F) == "T"  # explicit, and a Cf


def test_zwnj_joining_table_matches_arabicshaping() -> None:
    """The ZWNJ branch of RFC 5892 A.1 succeeds on the default properties now that L, D and R are known."""
    from idnawire import ContextError, check_context

    zwnj = "‌"
    check_context("ب" + zwnj + "ا")  # D, ZWNJ, R
    check_context("بَ" + zwnj + "َا")  # D, Mn, ZWNJ, Mn, R
    for label in ("ا" + zwnj + "ا", "ب" + zwnj + "x"):  # R before; nothing joining after
        with pytest.raises(ContextError):
            check_context(label)


def test_the_default_hangul_and_ignorable_approximations_agree_with_the_files() -> None:
    hangul = _field_table("HangulSyllableType.txt")
    ours: Callable[[int], str | None] = ucd.hangul_syllable_type
    assert [
        cp
        for cp in range(0x110000)
        if ours(cp) != (hangul.get(cp) if hangul.get(cp) in ("L", "V", "T") else None)
    ] == []
    members = _property_set("DerivedCoreProperties.txt", "Default_Ignorable_Code_Point")
    # RFC 5892 rule C consults the property only for LetterDigits, so that is the set the function must get right.
    wrong = [
        cp
        for cp in range(0x110000)
        if unicodedata.category(chr(cp)) in LETTER_DIGIT
        and ucd.is_default_ignorable_letter_digit(cp) != (cp in members)
    ]
    assert wrong == []


def test_unicodedata_general_category_agrees_with_the_files_comments() -> None:
    """DerivedCoreProperties.txt prints each code point's General_Category in its comment column."""
    pattern = re.compile(
        r"^([0-9A-F]+)(?:\.\.([0-9A-F]+))?\s*;\s*\S+\s*#\s*(?:\[\d+\]\s*)?([A-Z][a-z]?)\s"
    )
    checked = 0
    wrong = []
    for line in _bytes("DerivedCoreProperties.txt").decode("utf-8").splitlines():
        match = pattern.match(line)
        if not match:
            continue
        for cp in range(int(match[1], 16), int(match[2] or match[1], 16) + 1):
            checked += 1
            if unicodedata.category(chr(cp)) != match[3]:
                wrong.append(cp)
    assert wrong == []
    assert checked == 853820
