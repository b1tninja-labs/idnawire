"""The IDNA derived property, RFC 5892 sections 2 and 3, computed for any code point.

The categories A to J are the RFC's; the algorithm is section 3's, in its order. Category G
(BackwardCompatible, section 2.7) is empty in RFC 5892, and RFC 9233 section 5 records that no exception
was added for Unicode 6.0.0 through 12.0.0; later Unicode versions have no table in this project.
"""

from __future__ import annotations

import enum
import functools
import unicodedata

from . import ucd


class Property(enum.Enum):
    PVALID = "PVALID"
    CONTEXTJ = "CONTEXTJ"
    CONTEXTO = "CONTEXTO"
    DISALLOWED = "DISALLOWED"
    UNASSIGNED = "UNASSIGNED"


#: Category F (section 2.6): the Exceptions table, value per code point.
EXCEPTIONS: dict[int, Property] = {
    **dict.fromkeys((0x00DF, 0x03C2, 0x06FD, 0x06FE, 0x0F0B, 0x3007), Property.PVALID),
    **dict.fromkeys(
        (0x00B7, 0x0375, 0x05F3, 0x05F4, 0x30FB, *range(0x0660, 0x066A), *range(0x06F0, 0x06FA)),
        Property.CONTEXTO,
    ),
    **dict.fromkeys(
        (0x0640, 0x07FA, 0x302E, 0x302F, 0x3031, 0x3032, 0x3033, 0x3034, 0x3035, 0x303B),
        Property.DISALLOWED,
    ),
}
#: Category G (section 2.7). Empty, as in the RFC.
BACKWARD_COMPATIBLE: dict[int, Property] = {}

_LETTER_DIGITS = frozenset({"Ll", "Lu", "Lo", "Nd", "Lm", "Mn", "Mc"})


def is_ldh(cp: int) -> bool:
    """Category E."""
    return cp == 0x002D or 0x30 <= cp <= 0x39 or 0x61 <= cp <= 0x7A


def is_unstable(cp: int) -> bool:
    """Category B: ``toNFKC(toCaseFold(toNFKC(cp))) != cp``.

    ``str.casefold`` is full case folding, which is what Section 3.13 of the Unicode Standard defines
    as ``toCaseFold``.
    """
    ch = chr(cp)
    nfkc = unicodedata.normalize
    return nfkc("NFKC", nfkc("NFKC", ch).casefold()) != ch


def is_ignorable_property(cp: int) -> bool:
    """Category C."""
    return (
        ucd.is_white_space(cp)
        or ucd.is_noncharacter(cp)
        or unicodedata.category(chr(cp)) == "Cf"
        or ucd.is_default_ignorable_letter_digit(cp)
    )


@functools.lru_cache(maxsize=8192)
def derived_property(cp: int) -> Property:
    """The derived property value of ``cp`` for the interpreter's Unicode version (section 3)."""
    if not 0 <= cp <= 0x10FFFF:
        raise ValueError(f"not a code point: {cp:#x}")
    if cp in EXCEPTIONS:
        return EXCEPTIONS[cp]
    if cp in BACKWARD_COMPATIBLE:
        return BACKWARD_COMPATIBLE[cp]
    cat = ucd.category(cp)
    if cat == "Cn" and not ucd.is_noncharacter(cp):  # category J
        return Property.UNASSIGNED
    if is_ldh(cp):
        return Property.PVALID
    if ucd.is_join_control(cp):
        return Property.CONTEXTJ
    if is_unstable(cp):
        return Property.DISALLOWED
    if is_ignorable_property(cp):
        return Property.DISALLOWED
    if ucd.in_ignorable_block(cp):
        return Property.DISALLOWED
    if ucd.hangul_syllable_type(cp) is not None:
        return Property.DISALLOWED
    if cat in _LETTER_DIGITS:
        return Property.PVALID
    return Property.DISALLOWED
