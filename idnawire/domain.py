"""Whole names: split on the full stop, convert each label, apply the Bidi rule across the name.

RFC 5890 section 2.2 leaves the complete-name convention (the trailing dot) out of IDNA; here one trailing
dot is accepted and kept. IDNA defines no mapping (RFC 5891 section 5.2 puts it before the protocol), so the
other dots (U+3002 and its relatives) are not label separators: they are DISALLOWED code points and the
label that contains one is refused.

A name is a Bidi domain name when any label is an RTL label (RFC 5893 section 1.4), and then every label,
ASCII ones included, must satisfy the Bidi rule (section 2).
"""

from __future__ import annotations

from .bidi import check_bidi as _check_bidi
from .bidi import is_bidi_domain
from .contextual import DEFAULT_PROPERTIES, Properties
from .errors import InvalidLabel, LimitExceeded
from .label import Mode, to_a_label, to_u_label
from .limits import DEFAULT_LIMITS, Limits


def _split(name: str, limits: Limits) -> tuple[list[str], bool]:
    if len(name) > limits.max_input_chars:
        raise LimitExceeded(
            "limits-input", f"{len(name)} characters exceed {limits.max_input_chars}"
        )
    if not name:
        raise InvalidLabel("rfc5890-2.2", "empty name")
    dotted = name.endswith(".") and len(name) > 1
    labels = (name[:-1] if dotted else name).split(".")
    if len(labels) > limits.max_labels:
        raise LimitExceeded("limits-labels", f"{len(labels)} labels exceed {limits.max_labels}")
    return labels, dotted


def _bidi_across(labels: list[str], enabled: bool) -> None:
    if enabled and is_bidi_domain(labels):
        for label in labels:
            _check_bidi(label)


def to_ascii(
    name: str,
    mode: Mode = Mode.LOOKUP,
    *,
    props: Properties = DEFAULT_PROPERTIES,
    check_bidi: bool = True,
    check_contexto: bool = True,
    strict_ldh: bool = True,
    limits: Limits = DEFAULT_LIMITS,
) -> str:
    """Convert every label of ``name`` to ASCII (RFC 5891 sections 4.4 and 5.5)."""
    labels, dotted = _split(name, limits)
    out: list[str] = []
    unicode_forms: list[str] = []
    for index, label in enumerate(labels):
        try:
            # The U-form first: it validates an A-label by decoding it, and the Bidi rule is applied to
            # U-forms. Encoding the U-form then gives the canonical lowercase A-label.
            u = to_u_label(
                label,
                mode,
                props=props,
                check_bidi=check_bidi,
                check_contexto=check_contexto,
                strict_ldh=strict_ldh,
                limits=limits,
            )
            unicode_forms.append(u)
            out.append(
                to_a_label(
                    u,
                    mode,
                    props=props,
                    check_bidi=check_bidi,
                    check_contexto=check_contexto,
                    strict_ldh=strict_ldh,
                    limits=limits,
                )
            )
        except InvalidLabel as exc:
            raise type(exc)(
                exc.rule, f"label {index}: {exc.detail}", position=exc.position
            ) from exc
    _bidi_across(unicode_forms, check_bidi or mode is Mode.REGISTRATION)
    result = ".".join(out)
    if len(result) > limits.max_domain_octets:
        raise LimitExceeded(
            "rfc1035-2.3.4",
            f"name is {len(result)} octets, more than {limits.max_domain_octets}",
        )
    return result + "." if dotted else result


def to_unicode(
    name: str,
    mode: Mode = Mode.LOOKUP,
    *,
    props: Properties = DEFAULT_PROPERTIES,
    check_bidi: bool = True,
    check_contexto: bool = True,
    strict_ldh: bool = True,
    limits: Limits = DEFAULT_LIMITS,
) -> str:
    """Convert every A-label of ``name`` to its U-label, refusing the name on the first invalid label."""
    labels, dotted = _split(name, limits)
    out: list[str] = []
    for index, label in enumerate(labels):
        try:
            out.append(
                to_u_label(
                    label,
                    mode,
                    props=props,
                    check_bidi=check_bidi,
                    check_contexto=check_contexto,
                    strict_ldh=strict_ldh,
                    limits=limits,
                )
            )
        except InvalidLabel as exc:
            raise type(exc)(
                exc.rule, f"label {index}: {exc.detail}", position=exc.position
            ) from exc
    _bidi_across(out, check_bidi or mode is Mode.REGISTRATION)
    result = ".".join(out)
    return result + "." if dotted else result
