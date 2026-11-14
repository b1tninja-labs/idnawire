# Security policy

`idnawire` converts names taken from certificates, DNS data and user input. Treat every byte as hostile.

- Every input is length-checked before any work (`Limits`); labels and names obey the DNS limits.
- Only `IdnaError` (a `ValueError`) escapes on hostile input; a seeded random test exercises both modes.
- Unknown is refused: a code point newer than the interpreter's Unicode version is UNASSIGNED, and a property the project
  cannot compute exactly either follows a documented approximation or fails closed.
- There is no mapping: lookalike and compatibility forms are refused, not normalised. IDNA does not stop homograph attacks;
  registry policy does (RFC 5891 section 4.3).

Report a problem by opening an issue once the repository is published.
