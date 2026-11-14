"""The Unicode properties RFC 5892 and RFC 5893 need, computed from `unicodedata` alone.

`unicodedata` provides General_Category, Bidi_Class, Canonical_Combining_Class, normalisation and character
names, and nothing else the IDNA rules use. This module derives the rest and says, for each, how:

* ``Noncharacter_Code_Point`` and ``White_Space`` are fixed sets that the Unicode stability policy freezes.
* ``Join_Control`` is U+200C and U+200D, likewise frozen.
* ``Hangul_Syllable_Type`` L, V and T are read from the character names (``HANGUL CHOSEONG``,
  ``HANGUL JUNGSEONG`` and ``HANGUL JONGSEONG``), which is how the Jamo blocks are named.
* ``Default_Ignorable_Code_Point`` matters to RFC 5892 only for code points that are otherwise
  LetterDigits (category Ll, Lu, Lo, Nd, Lm, Mn or Mc); a Cf or White_Space code point is DISALLOWED whether or not
  it is ignorable. The Mn, Mc and Lo members are the variation selectors (read from their names) and a short
  fixed list, `_OTHER_DEFAULT_IGNORABLE`.
* ``Script`` is **exact when the interpreter's Unicode version is the one of the generated table**
  (`_ucd_tables.UNICODE_VERSION`, built from Scripts.txt by ``tools/gen_ucd_tables.py``): `script_of` answers
  for the five scripts the contextual rules name (Greek, Hebrew, Hiragana, Katakana, Han) from that table, and
  with ``None`` for every other code point. On any other interpreter it falls back to `approximate_script_of`,
  which reads the character name and is wrong for several hundred code points (Hentaigana, the circled
  Katakana, a few Common characters named GREEK). See ``ROADMAP.md`` row ``idna.ucd.script``.
* ``Joining_Type`` is **exact on the same condition**: `default_joining_type` answers L, D, R, C, T and U from the
  explicit entries of ArabicShaping.txt, then T for General_Category Mn, Me or Cf and U for the rest, as that file's
  header says. On any other interpreter it knows only that a nonspacing mark, enclosing mark or format character
  is Transparent (T) and answers ``None`` otherwise, so the ZERO WIDTH NON-JOINER joining branch fails closed.
  See ``ROADMAP.md`` row ``idna.ucd.joining``.

`unicode_version()` is the interpreter's. Code points assigned in a later Unicode version are UNASSIGNED here.
"""

from __future__ import annotations

import bisect
import unicodedata

from . import _ucd_tables

#: True when the interpreter's Unicode version is the one `_ucd_tables` was generated from.
_TABLES_EXACT = unicodedata.unidata_version == _ucd_tables.UNICODE_VERSION
_SCRIPT_STARTS = [lo for lo, _, _ in _ucd_tables.SCRIPT_RANGES]
_JOINING_STARTS = [lo for lo, _, _ in _ucd_tables.JOINING_RANGES]

_OTHER_DEFAULT_IGNORABLE = frozenset({0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x3164, 0xFFA0})
_WHITE_SPACE = frozenset(
    {0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0x85, 0xA0, 0x1680}
    | set(range(0x2000, 0x200B))
    | {0x2028, 0x2029, 0x202F, 0x205F, 0x3000}
)
_IDEOGRAPHIC_NAMES = frozenset(
    {
        "IDEOGRAPHIC ITERATION MARK",
        "IDEOGRAPHIC CLOSING MARK",
        "IDEOGRAPHIC NUMBER ZERO",
        "VERTICAL IDEOGRAPHIC ITERATION MARK",
    }
)
_HAN_PREFIXES = (
    "CJK UNIFIED IDEOGRAPH-",
    "CJK COMPATIBILITY IDEOGRAPH-",
    "CJK RADICAL ",
    "KANGXI RADICAL ",
    "HANGZHOU NUMERAL ",
)
#: Code points whose names begin with a script word but whose Script property is Common.
_NAME_PREFIX_EXCEPTIONS = frozenset({0x0375, 0x30FB})


def unicode_version() -> str:
    """The Unicode version of the interpreter's `unicodedata`, for example ``"16.0.0"``."""
    return unicodedata.unidata_version


def category(cp: int) -> str:
    return unicodedata.category(chr(cp))


def bidi_class(cp: int) -> str:
    return unicodedata.bidirectional(chr(cp))


def canonical_combining_class(cp: int) -> int:
    return unicodedata.combining(chr(cp))


def is_noncharacter(cp: int) -> bool:
    return 0xFDD0 <= cp <= 0xFDEF or (cp & 0xFFFE) == 0xFFFE


def is_white_space(cp: int) -> bool:
    return cp in _WHITE_SPACE


def is_join_control(cp: int) -> bool:
    return cp in (0x200C, 0x200D)


def hangul_syllable_type(cp: int) -> str | None:
    """``"L"``, ``"V"`` or ``"T"`` for a conjoining Hangul Jamo, else ``None``; read from the name."""
    name = unicodedata.name(chr(cp), "")
    if name.startswith("HANGUL CHOSEONG"):
        return "L"
    if name.startswith("HANGUL JUNGSEONG"):
        return "V"
    if name.startswith("HANGUL JONGSEONG"):
        return "T"
    return None


def is_default_ignorable_letter_digit(cp: int) -> bool:
    """Default_Ignorable_Code_Point restricted to the code points RFC 5892 rule C could change.

    See the module docstring for why the Cf and White_Space members need no entry.
    """
    if cp in _OTHER_DEFAULT_IGNORABLE:
        return True
    return "VARIATION SELECTOR" in unicodedata.name(chr(cp), "")


def in_ignorable_block(cp: int) -> bool:
    """Rule D (RFC 5892 section 2.4): the three blocks, whose ranges Blocks.txt fixes."""
    return 0x20D0 <= cp <= 0x20FF or 0x1D100 <= cp <= 0x1D1FF or 0x1D200 <= cp <= 0x1D24F


def _in_ranges(starts: list[int], ranges: tuple[tuple[int, int, str], ...], cp: int) -> str | None:
    i = bisect.bisect_right(starts, cp) - 1
    if i >= 0 and ranges[i][0] <= cp <= ranges[i][1]:
        return ranges[i][2]
    return None


def table_script_of(cp: int) -> str | None:
    """The generated table's answer (the five scripts, else ``None``), whatever the interpreter's version."""
    return _in_ranges(_SCRIPT_STARTS, _ucd_tables.SCRIPT_RANGES, cp)


def script_of(cp: int) -> str | None:
    """The script among ``Greek``, ``Hebrew``, ``Hiragana``, ``Katakana``, ``Han``, else ``None``.

    Exact (from Scripts.txt through the generated table) when the interpreter carries the table's Unicode
    version, otherwise `approximate_script_of`. ``None`` means "none of these five", not "Common".
    """
    if _TABLES_EXACT:
        return table_script_of(cp)
    return approximate_script_of(cp)


def approximate_script_of(cp: int) -> str | None:
    """`script_of` from the character name, with the Common exceptions in `_NAME_PREFIX_EXCEPTIONS`.

    Kept as the fallback for an interpreter whose Unicode version is not the table's. Against Scripts.txt 16.0.0
    it is wrong for 497 code points (see ``tests/test_ucd_crosscheck.py``).
    """
    if cp in _NAME_PREFIX_EXCEPTIONS:
        return None
    name = unicodedata.name(chr(cp), "")
    if name.startswith("GREEK "):
        return "Greek"
    if name.startswith("HEBREW "):
        return "Hebrew"
    if name.startswith("HIRAGANA "):
        return "Hiragana"
    if name.startswith("KATAKANA "):
        return "Katakana"
    if name.startswith(_HAN_PREFIXES) or name in _IDEOGRAPHIC_NAMES:
        return "Han"
    return None


def table_joining_type(cp: int) -> str | None:
    """The explicit ArabicShaping.txt entry for ``cp`` from the generated table, else ``None``."""
    return _in_ranges(_JOINING_STARTS, _ucd_tables.JOINING_RANGES, cp)


def default_joining_type(cp: int) -> str | None:
    """The Joining_Type of ``cp``: L, D, R, C, T or U when exact, else ``"T"`` or ``None`` (unknown).

    When the interpreter carries the table's Unicode version the answer is exact: the explicit entry of
    ArabicShaping.txt, else T for General_Category Mn, Me or Cf, else U. Otherwise only the Transparent set
    is known (Mn, Me and Cf, except the two join controls) and everything else is ``None``, which is "unknown",
    not "non-joining", so the ZWNJ joining branch fails closed.
    """
    if _TABLES_EXACT:
        explicit = table_joining_type(cp)
        if explicit is not None:
            return explicit
        return "T" if category(cp) in ("Mn", "Me", "Cf") else "U"
    if cp in (0x200C, 0x200D):
        return None
    return "T" if category(cp) in ("Mn", "Me", "Cf") else None
