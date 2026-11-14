# Changelog

## Unreleased

Scaffold and first pass (2026-11-13). Not committed or released.

- Project created: Apache-2.0, Python 3.12+, standard library only.
- `punycode` (RFC 3492, all 19 samples), `derived` (RFC 5892), `contextual` (Appendix A with RFC 8753), `bidi` (RFC 5893),
  `label` and `domain` (RFC 5891, registration and lookup), hostile-input limits.
- Cross-checked against RFC 5892 Appendix B (1,114,112 code points) and RFC 9233 Appendices A to F (28,546 code points)
  on Python 3.12 (Unicode 15.0.0) and 3.14 (16.0.0).
