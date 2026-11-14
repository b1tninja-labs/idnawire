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
* ``Script`` is **approximate**: `script_of` answers for the five scripts the contextual rules name
  (Greek, Hebrew, Hiragana, Katakana, Han) from the character name and says nothing for any other
  code point. It never reads Scripts.txt. See ``ROADMAP.md`` row ``idna.ucd.script``.
* ``Joining_Type`` is **partial**: `default_joining_type` knows only that a nonspacing mark, enclosing
  mark or format character is Transparent (T). L, D and R need ArabicShaping.txt, which this project has not
  read, so the ZERO WIDTH NON-JOINER joining branch cannot succeed by default (it fails closed). See
  ``ROADMAP.md`` row ``idna.ucd.joining``.

`unicode_version()` is the interpreter's. Code points assigned in a later Unicode version are UNASSIGNED here.
"""

from __future__ import annotations

import unicodedata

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


def script_of(cp: int) -> str | None:
    """The script among ``Greek``, ``Hebrew``, ``Hiragana``, ``Katakana``, ``Han``, else ``None``.

    Approximate: from the character name, with the Common exceptions in `_NAME_PREFIX_EXCEPTIONS`.
    ``None`` means "none of these five", not "Common".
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


def default_joining_type(cp: int) -> str | None:
    """``"T"`` for a transparent code point, else ``None`` (unknown, not "non-joining").

    The Transparent set is DerivedJoiningType's: Mn, Me and Cf, except the two join controls.
    """
    if cp in (0x200C, 0x200D):
        return None
    return "T" if category(cp) in ("Mn", "Me", "Cf") else None
