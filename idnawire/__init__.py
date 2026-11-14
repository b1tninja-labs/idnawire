"""IDNA 2008 in the standard library: RFC 5890 to 5893 and Punycode (RFC 3492).

>>> from idnawire import to_ascii, to_unicode
>>> to_ascii("bücher.example")
'xn--bcher-kva.example'
>>> to_unicode("xn--bcher-kva.example")
'bücher.example'

`unicode_version()` is the interpreter's Unicode version; see `idnawire.ucd` for what that means.
"""

from __future__ import annotations

from . import punycode
from .bidi import check_bidi, is_rtl_label
from .contextual import DEFAULT_PROPERTIES, Properties, check_context
from .derived import Property, derived_property
from .domain import to_ascii, to_unicode
from .errors import (
    BidiError,
    ContextError,
    IdnaError,
    InvalidLabel,
    LimitExceeded,
    PunycodeError,
)
from .label import (
    LabelKind,
    Mode,
    check_registration_pair,
    check_u_label,
    classify,
    to_a_label,
    to_u_label,
)
from .limits import DEFAULT_LIMITS, Limits
from .ucd import unicode_version

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_LIMITS",
    "DEFAULT_PROPERTIES",
    "BidiError",
    "ContextError",
    "IdnaError",
    "InvalidLabel",
    "LabelKind",
    "LimitExceeded",
    "Limits",
    "Mode",
    "Properties",
    "Property",
    "PunycodeError",
    "check_bidi",
    "check_context",
    "check_registration_pair",
    "check_u_label",
    "classify",
    "derived_property",
    "is_rtl_label",
    "punycode",
    "to_a_label",
    "to_ascii",
    "to_u_label",
    "to_unicode",
    "unicode_version",
]
