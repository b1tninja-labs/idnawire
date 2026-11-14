"""The contextual rules of RFC 5892 Appendix A, with the clarifications of RFC 8753 section 6.

Each rule is evaluated separately for every occurrence of its code point in the label, and every occurrence
must come out True (RFC 8753 section 6, item 1, from verified Erratum 3312). The ZERO WIDTH NON-JOINER rule is
the corrected one of item 2: its regular-expression branch matches around *this* occurrence.

The pseudo-code's "Undefined" (a ``Before`` or ``After`` off either end of the label) ends the rule at once
and is not True, so the label is invalid (RFC 5891 section 4.2.3.3: "negative or inconclusive").

Two properties are exact only when the interpreter's Unicode version is the one of the generated tables
(`idnawire._ucd_tables`); see `idnawire.ucd`. On any other interpreter `script_of` is approximate and the Joining_Type
letters L, D and R are unknown unless the caller supplies a ``joining_type`` function. Then, with the default,
the joining branch of the ZWNJ rule fails closed; the Virama branch is exact.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

from . import ucd
from .derived import Property, derived_property
from .errors import ContextError

VIRAMA = 9


@dataclasses.dataclass(frozen=True, slots=True)
class Properties:
    """The property functions the rules consult, replaceable by exact ones."""

    script: Callable[[int], str | None] = ucd.script_of
    joining_type: Callable[[int], str | None] = ucd.default_joining_type


DEFAULT_PROPERTIES = Properties()

Rule = Callable[[list[int], int, Properties], bool]


def _virama_before(label: list[int], i: int) -> bool:
    return i > 0 and ucd.canonical_combining_class(label[i - 1]) == VIRAMA


def rule_zwnj(label: list[int], i: int, props: Properties) -> bool:
    """A.1 (U+200C)."""
    if _virama_before(label, i):
        return True
    j = i - 1
    while j >= 0 and props.joining_type(label[j]) == "T":
        j -= 1
    if j < 0 or props.joining_type(label[j]) not in ("L", "D"):
        return False
    k = i + 1
    while k < len(label) and props.joining_type(label[k]) == "T":
        k += 1
    return k < len(label) and props.joining_type(label[k]) in ("R", "D")


def rule_zwj(label: list[int], i: int, props: Properties) -> bool:  # noqa: ARG001
    """A.2 (U+200D)."""
    return _virama_before(label, i)


def rule_middle_dot(label: list[int], i: int, props: Properties) -> bool:  # noqa: ARG001
    """A.3 (U+00B7): between two U+006C."""
    return 0 < i < len(label) - 1 and label[i - 1] == 0x6C and label[i + 1] == 0x6C


def rule_keraia(label: list[int], i: int, props: Properties) -> bool:
    """A.4 (U+0375): the following character is Greek."""
    return i + 1 < len(label) and props.script(label[i + 1]) == "Greek"


def rule_hebrew_punctuation(label: list[int], i: int, props: Properties) -> bool:
    """A.5 (U+05F3) and A.6 (U+05F4): the preceding character is Hebrew."""
    return i > 0 and props.script(label[i - 1]) == "Hebrew"


def rule_katakana_middle_dot(label: list[int], i: int, props: Properties) -> bool:  # noqa: ARG001
    """A.7 (U+30FB): some character of the label is Hiragana, Katakana or Han."""
    return any(props.script(cp) in ("Hiragana", "Katakana", "Han") for cp in label)


def rule_arabic_indic_digits(label: list[int], i: int, props: Properties) -> bool:  # noqa: ARG001
    """A.8 (U+0660..0669): no Extended Arabic-Indic digit in the label."""
    return not any(0x06F0 <= cp <= 0x06F9 for cp in label)


def rule_extended_arabic_indic_digits(
    label: list[int],
    i: int,  # noqa: ARG001
    props: Properties,  # noqa: ARG001
) -> bool:
    """A.9 (U+06F0..06F9): no Arabic-Indic digit in the label."""
    return not any(0x0660 <= cp <= 0x0669 for cp in label)


RULES: dict[int, Rule] = {
    0x200C: rule_zwnj,
    0x200D: rule_zwj,
    0x00B7: rule_middle_dot,
    0x0375: rule_keraia,
    0x05F3: rule_hebrew_punctuation,
    0x05F4: rule_hebrew_punctuation,
    0x30FB: rule_katakana_middle_dot,
    **dict.fromkeys(range(0x0660, 0x066A), rule_arabic_indic_digits),
    **dict.fromkeys(range(0x06F0, 0x06FA), rule_extended_arabic_indic_digits),
}

#: Appendix A "Lookup" field: True where the rule is recommended at lookup time. Only the two join
#: controls are True (A.1, A.2); every CONTEXTO rule says False.
LOOKUP_RULES = frozenset({0x200C, 0x200D})


def check_context(
    label: str,
    *,
    props: Properties = DEFAULT_PROPERTIES,
    contexto: bool = True,
) -> None:
    """Apply RFC 5891 section 4.2.3.3 to ``label``: every CONTEXTJ and CONTEXTO code point needs a rule that holds.

    With ``contexto=False`` (a lookup, RFC 5891 section 5.4) a CONTEXTO code point only needs a rule to
    exist; a CONTEXTJ code point is always evaluated. Raises `ContextError` naming the first failure.
    """
    cps = [ord(ch) for ch in label]
    for i, cp in enumerate(cps):
        kind = derived_property(cp)
        if kind not in (Property.CONTEXTJ, Property.CONTEXTO):
            continue
        rule = RULES.get(cp)
        if rule is None:
            raise ContextError(
                "rfc5891-4.2.3.3", f"U+{cp:04X} is {kind.value} and has no rule", position=i
            )
        if kind is Property.CONTEXTO and not contexto:
            continue
        if not rule(cps, i, props):
            raise ContextError(
                "rfc5892-A", f"contextual rule for U+{cp:04X} is not satisfied", position=i
            )
