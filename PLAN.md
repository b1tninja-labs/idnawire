# Plan

Status: scaffolded and first pass built 2026-11-13. `ROADMAP.md` is the work queue.

## 1. Why this project exists

The portfolio's DNS and certificate libraries meet internationalised names (SANs, SRV targets, registration data) and
need a name converter that follows IDNA 2008 exactly, with the standard library, and that says where it is approximate.
No existing sibling holds one.

## 2. Design

```
limits, errors
   ^
punycode          RFC 3492
ucd               properties derived from unicodedata (approximations named)
derived           RFC 5892 sections 2 and 3
contextual        RFC 5892 Appendix A + RFC 8753 section 6
bidi              RFC 5893
label             RFC 5890 classes, RFC 5891 registration and lookup
domain            names
```

Label functions take a `Mode`; the two modes differ only where RFC 5891 says they do. Properties the standard library cannot
supply are passed through `Properties`, so an exact table can replace an approximation without a code change.

## 3. Out of scope

Mapping (UTS #46, RFC 5894 discussion), registry policy, DNS I/O, the IANA table download (a row, blocked on approval).

## 4. Stopping rule

Freeze when no sibling imports it. It is about 700 lines; carrying it costs little.
