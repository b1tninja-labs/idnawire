"""The Bidi rule, RFC 5893 section 2, on `unicodedata.bidirectional`.

Only sections 1.4 and 2 of RFC 5893 are normative. The six conditions are numbered as in the RFC and
a failure carries the number in ``BidiError.rule`` (``"rfc5893-2.3"`` is condition 3).
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence

from .errors import BidiError

_RTL_ALLOWED = frozenset({"R", "AL", "AN", "EN", "ES", "CS", "ET", "ON", "BN", "NSM"})
_RTL_END = frozenset({"R", "AL", "EN", "AN"})
_LTR_ALLOWED = frozenset({"L", "EN", "ES", "CS", "ET", "ON", "BN", "NSM"})
_LTR_END = frozenset({"L", "EN"})


def classes(label: str) -> list[str]:
    return [unicodedata.bidirectional(ch) for ch in label]


def is_rtl_label(label: str) -> bool:
    """RFC 5893 section 1.4: an RTL label contains at least one character of type R, AL or AN."""
    return any(c in ("R", "AL", "AN") for c in classes(label))


def is_bidi_domain(labels: Sequence[str]) -> bool:
    """A Bidi domain name contains at least one RTL label."""
    return any(is_rtl_label(label) for label in labels)


def check_bidi(label: str) -> None:
    """Apply the Bidi rule to one label; raise `BidiError` for the first condition that fails."""
    if not label:
        raise BidiError("rfc5893-2.1", "empty label")
    cls = classes(label)
    first = cls[0]
    if first not in ("L", "R", "AL"):
        raise BidiError("rfc5893-2.1", f"first character has Bidi class {first}", position=0)
    end = len(cls)
    while end > 0 and cls[end - 1] == "NSM":
        end -= 1
    if first == "L":
        for i, c in enumerate(cls):
            if c not in _LTR_ALLOWED:
                raise BidiError("rfc5893-2.5", f"Bidi class {c} in an LTR label", position=i)
        if end == 0 or cls[end - 1] not in _LTR_END:
            raise BidiError(
                "rfc5893-2.6", "an LTR label must end in L or EN, then NSM", position=end - 1
            )
        return
    for i, c in enumerate(cls):
        if c not in _RTL_ALLOWED:
            raise BidiError("rfc5893-2.2", f"Bidi class {c} in an RTL label", position=i)
    if end == 0 or cls[end - 1] not in _RTL_END:
        raise BidiError(
            "rfc5893-2.3", "an RTL label must end in R, AL, EN or AN, then NSM", position=end - 1
        )
    if "EN" in cls and "AN" in cls:
        raise BidiError("rfc5893-2.4", "an RTL label has both EN and AN")
