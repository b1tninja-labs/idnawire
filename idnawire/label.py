"""Labels: classification (RFC 5890 section 2.3), U-label validation and A-label conversion (RFC 5891).

`Mode.REGISTRATION` follows RFC 5891 section 4 and `Mode.LOOKUP` follows section 5. They differ where the
RFC says they do and nowhere else:

* registration refuses an A-label with an uppercase letter (4.2.1); lookup lowercases it first (5.3);
* registration refuses a label that starts or ends with a hyphen (4.2.3.1); lookup's list (5.4) names only
  "--" in the third and fourth positions, so a lone leading or trailing hyphen passes the character tests
  and is left to the DNS;
* registration requires every contextual rule to hold (4.2.3.3); lookup requires CONTEXTJ rules to hold and,
  for CONTEXTO, only that a rule exists, unless ``check_contexto`` asks for more (5.4 "MAY");
* registration requires the Bidi rule (4.2.3.4); lookup applies it unless ``check_bidi`` is false (5.4 "SHOULD").

Every other test is shared: NFC, no DISALLOWED or UNASSIGNED code point, no "--" at positions 3 and 4, no
leading combining mark, and a Punycode round trip for any A-label.
"""

from __future__ import annotations

import enum
import unicodedata

from . import punycode
from .bidi import check_bidi as _check_bidi
from .bidi import is_rtl_label
from .contextual import DEFAULT_PROPERTIES, Properties, check_context
from .derived import Property, derived_property
from .errors import IdnaError, InvalidLabel, LimitExceeded
from .limits import DEFAULT_LIMITS, Limits

ACE_PREFIX = "xn--"
_LDH_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")


class Mode(enum.Enum):
    REGISTRATION = "registration"
    LOOKUP = "lookup"


class LabelKind(enum.Enum):
    EMPTY = "empty"
    #: LDH, no "--" in positions 3 and 4 (RFC 5890 section 2.3.1).
    NR_LDH = "nr-ldh"
    #: LDH with "--" in positions 3 and 4 but not the ``xn--`` prefix: not IDNA-valid, never processed as LDH.
    RESERVED_LDH = "r-ldh"
    #: ``xn--`` (any case) and otherwise LDH; an A-label if the remainder is valid Punycode, else a fake one.
    XN = "xn"
    #: Contains a non-ASCII character: a putative U-label.
    UNICODE = "unicode"
    #: ASCII but not LDH: an underscore label, a leading or trailing hyphen, other characters.
    NON_LDH = "non-ldh"


def classify(label: str) -> LabelKind:
    """Sort a label into the classes of RFC 5890 figure 1. Length is not tested here."""
    if not label:
        return LabelKind.EMPTY
    if not label.isascii():
        return LabelKind.UNICODE
    if not set(label) <= _LDH_CHARS or label[0] == "-" or label[-1] == "-":
        return LabelKind.NON_LDH
    if label[2:4] == "--":
        return LabelKind.XN if label[:4].lower() == ACE_PREFIX else LabelKind.RESERVED_LDH
    return LabelKind.NR_LDH


def _length_check(label: str, limits: Limits) -> None:
    if len(label) > limits.max_input_chars:
        raise LimitExceeded(
            "limits-input", f"{len(label)} characters exceed {limits.max_input_chars}"
        )


def check_u_label(
    label: str,
    mode: Mode = Mode.LOOKUP,
    *,
    props: Properties = DEFAULT_PROPERTIES,
    check_bidi: bool = True,
    check_contexto: bool = True,
    force_bidi: bool = False,
    limits: Limits = DEFAULT_LIMITS,
) -> None:
    """Validate a putative U-label (RFC 5891 sections 4.2 and 5.4); raise `InvalidLabel` on the first failure.

    ``force_bidi`` applies the Bidi rule even to a label with no RTL character, which a Bidi domain name needs
    for its other labels (RFC 5893 section 2). Registration ignores ``check_bidi`` and ``check_contexto``.
    """
    _length_check(label, limits)
    if not label:
        raise InvalidLabel("rfc5890-2.3.2.1", "empty label")
    registration = mode is Mode.REGISTRATION
    where = "rfc5891-4.1" if registration else "rfc5891-5.4"
    if not unicodedata.is_normalized("NFC", label):
        raise InvalidLabel(where, "label is not in Normalization Form C")
    for i, ch in enumerate(label):
        value = derived_property(ord(ch))
        if value in (Property.DISALLOWED, Property.UNASSIGNED):
            raise InvalidLabel(
                "rfc5891-4.2.2" if registration else "rfc5891-5.4",
                f"U+{ord(ch):04X} is {value.value} (Unicode {unicodedata.unidata_version})",
                position=i,
            )
    if label[2:4] == "--":
        raise InvalidLabel(
            "rfc5891-4.2.3.1" if registration else "rfc5891-5.4",
            "'--' in the third and fourth positions",
            position=2,
        )
    if registration and (label[0] == "-" or label[-1] == "-"):
        raise InvalidLabel("rfc5891-4.2.3.1", "label starts or ends with a hyphen")
    if unicodedata.category(label[0]) in ("Mn", "Mc", "Me"):
        raise InvalidLabel(
            "rfc5891-4.2.3.2" if registration else "rfc5891-5.4",
            "label starts with a combining mark",
            position=0,
        )
    check_context(label, props=props, contexto=check_contexto or registration)
    if (registration or check_bidi) and (force_bidi or is_rtl_label(label)):
        _check_bidi(label)


def to_a_label(
    label: str,
    mode: Mode = Mode.LOOKUP,
    *,
    props: Properties = DEFAULT_PROPERTIES,
    check_bidi: bool = True,
    check_contexto: bool = True,
    force_bidi: bool = False,
    strict_ldh: bool = True,
    limits: Limits = DEFAULT_LIMITS,
) -> str:
    """The ASCII form of one label: an NR-LDH label unchanged, an A-label validated, a U-label encoded.

    An ASCII label that is not LDH (``_tcp``, ``-x``) is refused when ``strict_ldh`` and passed through
    otherwise, since IDNA is not defined for it (RFC 5891 section 3.2). An R-LDH label that does not start
    with ``xn--`` is always refused (RFC 5890 section 2.3.1).
    """
    _length_check(label, limits)
    kind = classify(label)
    if kind is LabelKind.EMPTY:
        raise InvalidLabel("rfc5890-2.3.2.1", "empty label")
    if kind is LabelKind.UNICODE:
        check_u_label(
            label,
            mode,
            props=props,
            check_bidi=check_bidi,
            check_contexto=check_contexto,
            force_bidi=force_bidi,
            limits=limits,
        )
        out = ACE_PREFIX + punycode.encode(label, limits=limits)
        _octets(out, limits)
        return out
    _octets(label, limits)
    if kind is LabelKind.NR_LDH:
        return label
    if kind is LabelKind.RESERVED_LDH:
        raise InvalidLabel("rfc5890-2.3.1", "reserved LDH label without the xn-- prefix")
    if kind is LabelKind.NON_LDH:
        if strict_ldh:
            raise InvalidLabel("rfc5890-2.3.1", "ASCII label is not an LDH label")
        return label
    to_u_label(
        label,
        mode,
        props=props,
        check_bidi=check_bidi,
        check_contexto=check_contexto,
        force_bidi=force_bidi,
        limits=limits,
    )
    return label.lower()


def to_u_label(
    label: str,
    mode: Mode = Mode.LOOKUP,
    *,
    props: Properties = DEFAULT_PROPERTIES,
    check_bidi: bool = True,
    check_contexto: bool = True,
    force_bidi: bool = False,
    strict_ldh: bool = True,
    limits: Limits = DEFAULT_LIMITS,
) -> str:
    """The Unicode form of one label.

    An A-label is lowercased (lookup) or required to be lowercase (registration), decoded, validated as a
    U-label, re-encoded and compared with the original: RFC 5891 section 5.3 rejects a label whose
    conversion is "not identical to the original", and RFC 5890 section 2.3.2.1 requires the symmetry. A decoded
    label with no non-ASCII character is not a U-label, so ``xn--`` followed by Punycode of ASCII is refused.
    """
    _length_check(label, limits)
    kind = classify(label)
    if kind is LabelKind.EMPTY:
        raise InvalidLabel("rfc5890-2.3.2.1", "empty label")
    if kind is LabelKind.UNICODE:
        check_u_label(
            label,
            mode,
            props=props,
            check_bidi=check_bidi,
            check_contexto=check_contexto,
            force_bidi=force_bidi,
            limits=limits,
        )
        return label
    _octets(label, limits)
    if kind is LabelKind.NR_LDH:
        return label
    if kind is LabelKind.RESERVED_LDH:
        raise InvalidLabel("rfc5890-2.3.1", "reserved LDH label without the xn-- prefix")
    if kind is LabelKind.NON_LDH:
        if strict_ldh:
            raise InvalidLabel("rfc5890-2.3.1", "ASCII label is not an LDH label")
        return label
    if mode is Mode.REGISTRATION and label != label.lower():
        raise InvalidLabel("rfc5891-4.2.1", "A-label is not in lowercase")
    lowered = label.lower()
    body = lowered[len(ACE_PREFIX) :]
    if not body:
        raise InvalidLabel("rfc5890-2.3.2.1", "nothing after the xn-- prefix")
    try:
        decoded = punycode.decode(body, limits=limits)
    except IdnaError as exc:
        raise InvalidLabel(
            "rfc5891-4.2.1" if mode is Mode.REGISTRATION else "rfc5891-5.3",
            f"fake A-label: {exc.detail}",
        ) from exc
    if decoded.isascii():
        raise InvalidLabel(
            "rfc5890-2.3.2.1", "A-label decodes to a label with no non-ASCII character"
        )
    check_u_label(
        decoded,
        mode,
        props=props,
        check_bidi=check_bidi,
        check_contexto=check_contexto,
        force_bidi=force_bidi,
        limits=limits,
    )
    if ACE_PREFIX + punycode.encode(decoded, limits=limits) != lowered:
        raise InvalidLabel("rfc5891-5.3", "A-label is not the canonical encoding of its U-label")
    return decoded


def check_registration_pair(u_label: str, a_label: str, **kwargs: object) -> None:
    """RFC 5891 section 4.2.1 for a registry given both forms: they must be the same label.

    The A-label must be lowercase, convert to a U-label that passes registration, equal the U-label given
    (exactly), and the A-label produced from that U-label must equal the one given.
    """
    # kwargs are the property and limit arguments of the label functions.
    converted = to_u_label(a_label, Mode.REGISTRATION, **kwargs)  # type: ignore[arg-type]
    if converted != u_label:
        raise InvalidLabel("rfc5891-4.2.1", "the U-label is not the conversion of the A-label")
    if to_a_label(u_label, Mode.REGISTRATION, **kwargs) != a_label:  # type: ignore[arg-type]
        raise InvalidLabel("rfc5891-4.2.1", "the A-label is not the conversion of the U-label")


def _octets(label: str, limits: Limits) -> None:
    if len(label) > limits.max_label_octets:
        raise LimitExceeded(
            "rfc5890-2.3.1",
            f"label is {len(label)} octets, more than {limits.max_label_octets}",
        )
