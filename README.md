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

## Valid is not safe: homographs and mixed scripts

A label that passes here is a valid IDNA 2008 label. That is all. `to_ascii` accepts `"exаmple.com"` (a Cyrillic
a among Latin letters) and an all-Cyrillic label that looks like a Latin one, because RFC 5891 and RFC 5893 do not refuse
them: the character tables, the contextual rules and the Bidi rule are the protocol's limits, and RFC 5891 section 4.3
leaves the rest to registries ("Registries at all levels of the DNS, not just the top level, are expected to establish
policies about label registrations"), pointing to RFC 5894 section 3.2. RFC 5894 section 3.3 adds a role for "user
interface programs in warning against label forms that appear problematic". Mixing scripts is registry policy, not
protocol, so no mode of this library checks it (`Mode.REGISTRATION` applies the stricter RFC 5891 registration rules, not
a confusability check).

If you compare names for security, for example to decide that a host name is the one a person meant, do not treat a
successful `to_ascii` or `to_unicode` as a spoofing check:

* compare the A-label form (the `xn--` ASCII) for equality, never the display form;
* add your own confusable and mixed-script policy (Unicode's UTS #39 is the usual source) before you trust a name, or
  show the A-label to the person when a label mixes scripts;
* leave the registry rules to the registry: a name that is valid here may still be one a registry would refuse.

## Two limits to know

* **Unicode version.** It is the interpreter's: 15.0.0 on Python 3.12, 16.0.0 on 3.14. A character assigned later is
  UNASSIGNED and refused. `idnawire.unicode_version()` tells you.
* **ZWNJ joining and Script.** `unicodedata` has no Joining_Type letters or Script property. A ZERO WIDTH NON-JOINER between
  Arabic letters is refused unless you pass `Properties(joining_type=...)`; after a virama it is accepted. `Script` for the
  five scripts the contextual rules name is read from character names. See `ROADMAP.md`.

Standard library only; Python 3.12 or newer; Apache-2.0.
