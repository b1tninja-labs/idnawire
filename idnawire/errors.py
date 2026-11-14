"""Exceptions. Only `IdnaError` (and so `ValueError`) escapes the package on hostile input."""

from __future__ import annotations


class IdnaError(ValueError):
    """A string is not valid under the rules asked for.

    ``rule`` names the requirement that failed, as a short stable identifier such as
    ``"rfc5891-4.2.3.1"`` or ``"rfc3492-6.2"``; callers switch on it, never on the message.
    ``position`` is the index of the offending code point or character in the input when there is one.
    """

    def __init__(self, rule: str, message: str, *, position: int | None = None) -> None:
        super().__init__(f"{rule}: {message}")
        self.rule = rule
        self.detail = message
        self.position = position


class PunycodeError(IdnaError):
    """RFC 3492 decoding or encoding failed (bad digit, overflow, truncated input, basic code point)."""


class LimitExceeded(IdnaError):
    """An input exceeded a bound in `Limits` before any real work was done on it."""


class InvalidLabel(IdnaError):
    """A label violates RFC 5890 definitions or the RFC 5891 protocol rules."""


class ContextError(InvalidLabel):
    """A CONTEXTJ or CONTEXTO code point has no rule, or its rule gave a negative or inconclusive result."""


class BidiError(InvalidLabel):
    """A label violates the Bidi rule of RFC 5893 section 2; ``rule`` carries the condition number."""
