# idnawire

IDNA 2008 in the standard library: Punycode, U-label and A-label conversion with the registration and lookup rules,
the RFC 5892 derived property computed from `unicodedata`, the contextual rules, and the Bidi rule.

```python
from idnawire import to_ascii, to_unicode, Mode

to_ascii("bücher.example")                 # 'xn--bcher-kva.example'
to_unicode("xn--bcher-kva.example")        # 'bücher.example'
to_ascii("Bücher.example")                 # InvalidLabel: no mapping, uppercase is DISALLOWED
to_ascii("ok.example", Mode.REGISTRATION)  # the stricter registry rules
```

| Module | What |
|---|---|
| `punycode` | RFC 3492 encode and decode, no prefix |
| `derived` | `derived_property(cp)` to PVALID, CONTEXTJ, CONTEXTO, DISALLOWED or UNASSIGNED |
| `contextual` | RFC 5892 Appendix A, with RFC 8753's corrections |
| `bidi` | RFC 5893 section 2 |
| `label`, `domain` | RFC 5891 on labels and names, both modes |
| `ucd` | the properties `unicodedata` lacks, and where they are approximate |

## What it is not

It does not map input (no case folding, no UTS #46), does not fetch, and does not decide registry policy (RFC 5891
section 4.3). It gives the same answer as the RFC tables for every code point those RFCs list, and says where it cannot.

## Two limits to know

* **Unicode version.** It is the interpreter's: 15.0.0 on Python 3.12, 16.0.0 on 3.14. A character assigned later is
  UNASSIGNED and refused. `idnawire.unicode_version()` tells you.
* **ZWNJ joining and Script.** `unicodedata` has no Joining_Type letters or Script property. A ZERO WIDTH NON-JOINER between
  Arabic letters is refused unless you pass `Properties(joining_type=...)`; after a virama it is accepted. `Script` for the
  five scripts the contextual rules name is read from character names. See `ROADMAP.md`.

Standard library only; Python 3.12 or newer; Apache-2.0.
