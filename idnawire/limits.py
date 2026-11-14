"""Bounds applied to every input before it is processed.

The DNS limits are the protocol's (RFC 5890 section 2.3.1: a label is at most 63 octets; RFC 1035 section
2.3.4: a name is at most 255 octets on the wire, which is 253 octets of presentation form without the
trailing dot: one length octet per label plus the root label's). The remaining bounds exist so that hostile
input cannot cost more than a fixed amount of work.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True, slots=True)
class Limits:
    #: Octets in one label in ACE form, prefix included.
    max_label_octets: int = 63
    #: Octets in a whole name in ACE form, without a trailing dot.
    max_domain_octets: int = 253
    #: Labels in a name. 253 octets cannot hold more than 127 non-empty labels.
    max_labels: int = 127
    #: Characters accepted in any single input string, checked before anything else.
    max_input_chars: int = 1024
    #: Characters accepted by the raw Punycode functions. A valid A-label carries at most 59.
    max_punycode_chars: int = 1024


DEFAULT_LIMITS = Limits()
