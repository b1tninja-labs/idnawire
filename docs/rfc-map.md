# Specification map

Every claim in this project comes from a text listed here. RFC text was read from the rfclib corpus: the `rfclib`
MCP server was not connected in this session, so the same corpus was read from its local mirror (`rfcNNNN.txt`, in slices;
pinned by sha256 where a test depends on it) and status, relations and errata from its `rfclib.db`, read-only.

| RFC | Title | Status | Relations | Used for |
|---|---|---|---|---|
| 3492 | Punycode | Proposed Standard | updated by 5891 | `punycode.py`: sections 3.3, 3.4, 5, 6.1 to 6.4, 7.1 samples, 7.2 trace |
| 5890 | IDNA: Definitions and Document Framework | Proposed Standard | obsoletes 3490, updates 4343 | `label.classify`: section 2.3.1 and 2.3.2; length limits |
| 5891 | IDNA: Protocol | Proposed Standard | obsoletes 3490, 3491; updates 3492 | `label.py`, `domain.py`: sections 3, 4, 5 |
| 5892 | The Unicode Code Points and IDNA | Proposed Standard | updated by 8753 | `derived.py`, `contextual.py`: sections 2, 3, Appendix A, Appendix B (test oracle) |
| 5893 | Right-to-Left Scripts for IDNA | Proposed Standard | none | `bidi.py`: sections 1.4, 2 |
| 8753 | IDNA Review for New Unicode Versions | Proposed Standard | updates 5892 | section 6 (the corrected contextual rules); sections 3 to 5 (the Unicode-version policy) |
| 9233 | IDNA2008 and Unicode 12.0.0 | Proposed Standard | none | Appendices A to F (test oracle); sections 4 and 5 |
| 1035 | Domain Names - Implementation and Specification | Internet Standard | | section 2.3.4 name and label limits |
| 5894 | IDNA: Background, Explanation and Rationale | Informational | | not read; cited by the RFCs read |

Not read, so not relied on: RFC 6452 (the Unicode 6.0 review, cited by RFC 9233), UTS #46, Unicode Standard Annexes, Scripts.txt,
ArabicShaping.txt, the IANA registry `IDNA Rules and Derived Property Values`.

Errata: see `ROADMAP.md` section 2, finding 2.
