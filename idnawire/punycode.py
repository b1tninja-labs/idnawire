"""Punycode, RFC 3492: the Bootstring parameters of section 5 and the procedures of section 6.

The procedures follow the pseudocode of sections 6.1 to 6.3 step for step, with the overflow checks of
section 6.4 made against ``MAXINT`` (an unsigned 32-bit bound, the choice of the RFC's own sample code; 26 bits
suffice for every valid IDNA label). Python integers do not overflow, so the checks are explicit.

No ACE prefix is handled here: ``decode("ihqwcrb4cv8a8dqg056pqjye")`` is the Punycode of RFC 3492
section 7.1 example B. The prefix belongs to RFC 5891 section 4.4 and lives in `idnawire.label`.

Case: the decoder accepts digits in either case (section 5), so mixed-case annotation (Appendix A) is
tolerated and ignored; the encoder emits lowercase digits only, which RFC 5890 section 2.3.1 asks of A-labels.
Basic code points are copied through unchanged in both directions, so their case is preserved.
"""

from __future__ import annotations

from .errors import LimitExceeded, PunycodeError
from .limits import DEFAULT_LIMITS, Limits

BASE = 36
TMIN = 1
TMAX = 26
SKEW = 38
DAMP = 700
INITIAL_BIAS = 72
INITIAL_N = 128
DELIMITER = "-"
MAXINT = 0xFFFFFFFF
MAX_CODE_POINT = 0x10FFFF

_DIGITS = "abcdefghijklmnopqrstuvwxyz0123456789"


def _adapt(delta: int, numpoints: int, firsttime: bool) -> int:
    """RFC 3492 section 6.1."""
    delta = delta // DAMP if firsttime else delta // 2
    delta += delta // numpoints
    k = 0
    while delta > ((BASE - TMIN) * TMAX) // 2:
        delta //= BASE - TMIN
        k += BASE
    return k + ((BASE - TMIN + 1) * delta) // (delta + SKEW)


def _digit_value(ch: str) -> int | None:
    """Section 5: A-Z and a-z are 0 to 25, 0-9 are 26 to 35; everything else has no digit value."""
    o = ord(ch)
    if 0x61 <= o <= 0x7A:
        return o - 0x61
    if 0x41 <= o <= 0x5A:
        return o - 0x41
    if 0x30 <= o <= 0x39:
        return o - 0x30 + 26
    return None


def _threshold(k: int, bias: int) -> int:
    """t(j) of section 3.3, clamped to TMIN..TMAX (section 6.2's expression with "+ tmin" omitted)."""
    if k <= bias:
        return TMIN
    if k >= bias + TMAX:
        return TMAX
    return k - bias


def _is_scalar(cp: int) -> bool:
    return 0 <= cp <= MAX_CODE_POINT and not 0xD800 <= cp <= 0xDFFF


def decode(text: str, *, limits: Limits = DEFAULT_LIMITS) -> str:
    """Decode Punycode (RFC 3492 section 6.2) to a Unicode string.

    Fails with `PunycodeError` on a non-ASCII input character, a character with no digit value,
    truncated input, overflow, and a decoded value that is not a Unicode scalar value. A delimiter that is the
    first character is not consumed as one (section 6.2: "if more than zero code points were consumed then
    consume one more"), so it is read as a digit and fails.
    """
    if len(text) > limits.max_punycode_chars:
        raise LimitExceeded(
            "limits-punycode", f"{len(text)} characters exceed {limits.max_punycode_chars}"
        )
    for index, ch in enumerate(text):
        if ord(ch) >= 0x80:
            raise PunycodeError("rfc3492-6.2", "non-basic code point in input", position=index)
    cut = text.rfind(DELIMITER)
    if cut > 0:
        output = list(text[:cut])
        pos = cut + 1
    else:
        output = []
        pos = 0
    n = INITIAL_N
    i = 0
    bias = INITIAL_BIAS
    size = len(text)
    while pos < size:
        oldi = i
        w = 1
        k = BASE
        while True:
            if pos >= size:
                raise PunycodeError("rfc3492-6.2", "input ends inside a number", position=pos)
            digit = _digit_value(text[pos])
            if digit is None:
                raise PunycodeError("rfc3492-6.2", "character has no digit value", position=pos)
            pos += 1
            if digit > (MAXINT - i) // w:
                raise PunycodeError("rfc3492-6.4", "overflow", position=pos - 1)
            i += digit * w
            t = _threshold(k, bias)
            if digit < t:
                break
            if w > MAXINT // (BASE - t):
                raise PunycodeError("rfc3492-6.4", "overflow", position=pos - 1)
            w *= BASE - t
            k += BASE
        length = len(output) + 1
        bias = _adapt(i - oldi, length, oldi == 0)
        if i // length > MAXINT - n:
            raise PunycodeError("rfc3492-6.4", "overflow", position=pos - 1)
        n += i // length
        i %= length
        if not _is_scalar(n):
            raise PunycodeError("rfc3492-5", f"decoded value U+{n:X} is not a Unicode scalar value")
        output.insert(i, chr(n))
        i += 1
    return "".join(output)


def encode(text: str, *, limits: Limits = DEFAULT_LIMITS) -> str:
    """Encode a Unicode string as Punycode (RFC 3492 section 6.3), digits in lowercase.

    A string of basic code points only encodes as itself followed by a delimiter (section 7.1 example S);
    IDNA never does that (RFC 3492 section 5), and `idnawire.label` refuses it.
    """
    if len(text) > limits.max_punycode_chars:
        raise LimitExceeded(
            "limits-punycode", f"{len(text)} characters exceed {limits.max_punycode_chars}"
        )
    points = [ord(ch) for ch in text]
    for index, cp in enumerate(points):
        if not _is_scalar(cp):
            raise PunycodeError(
                "rfc3492-5", f"U+{cp:04X} is not a Unicode scalar value", position=index
            )
    out = [chr(cp) for cp in points if cp < 0x80]
    b = len(out)
    h = b
    if b > 0:
        out.append(DELIMITER)
    n = INITIAL_N
    delta = 0
    bias = INITIAL_BIAS
    total = len(points)
    while h < total:
        m = min(cp for cp in points if cp >= n)
        if (m - n) > (MAXINT - delta) // (h + 1):
            raise PunycodeError("rfc3492-6.4", "overflow")
        delta += (m - n) * (h + 1)
        n = m
        for cp in points:
            if cp < n:
                delta += 1
                if delta > MAXINT:
                    raise PunycodeError("rfc3492-6.4", "overflow")
            if cp == n:
                q = delta
                k = BASE
                while True:
                    t = _threshold(k, bias)
                    if q < t:
                        break
                    out.append(_DIGITS[t + (q - t) % (BASE - t)])
                    q = (q - t) // (BASE - t)
                    k += BASE
                out.append(_DIGITS[q])
                bias = _adapt(delta, h + 1, h == b)
                delta = 0
                h += 1
        delta += 1
        n += 1
    return "".join(out)
