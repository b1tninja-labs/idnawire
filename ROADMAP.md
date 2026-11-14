# Specification completeness and roadmap

The obligation matrix for `idnawire`: every requirement of the IDNA 2008 documents the project has taken on, with an
honest status against the code at `HEAD`.

**The honesty rule:** a row may read `[ok]` only when a named test would fail if the behaviour regressed.
`tests/test_hygiene.py` fails on any `[ok]` row whose evidence cell does not name a test that exists, and on an open row
that names a test without saying it is still to be written.

Legend: `[ok]` implemented and pinned by a named test -- `[part]` partial, with what is missing stated --
`[ ]` not implemented -- `[no]` deliberate non-goal.

Row ids are lowercase: `idna.<area>.<what>`. Sources are in `docs/rfc-map.md`.

## 1. Obligations

### Punycode (RFC 3492)

| Id | Obligation | Source | Status | Evidence |
|---|---|---|---|---|
| `idna.punycode.codec` | encode and decode the Bootstring of section 6 with the section 5 parameters; all 19 sample strings of section 7.1 | RFC 3492 sections 5, 6, 7.1 | `[ok]` | `tests/test_punycode.py::test_rfc3492_section_7_1_sample_encodes_and_decodes` |
| `idna.punycode.bias` | the adaptation function against the decoding trace of section 7.2 | RFC 3492 section 6.1, 7.2 | `[ok]` | `tests/test_punycode.py::test_rfc3492_section_7_2_bias_adaptation_after_the_first_two_deltas_of_example_b` |
| `idna.punycode.case` | decoder accepts either case and mixed-case annotation; encoder emits lowercase | RFC 3492 section 5, Appendix A; RFC 5890 section 2.3.1 | `[ok]` | `tests/test_punycode.py::test_decoder_accepts_uppercase_digits_and_mixed_case` |
| `idna.punycode.errors` | non-ASCII input, a character with no digit value, a leading delimiter and truncation fail with `PunycodeError` | RFC 3492 section 6.2 | `[ok]` | `tests/test_punycode.py::test_malformed_punycode_fails_with_punycode_error` |
| `idna.punycode.overflow` | overflow and a decoded value that is not a scalar value fail | RFC 3492 section 6.4, 5 | `[ok]` | `tests/test_punycode.py::test_decoder_refuses_overflow_and_non_scalar_results` |

### Derived property (RFC 5892 sections 2 and 3)

| Id | Obligation | Source | Status | Evidence |
|---|---|---|---|---|
| `idna.derived.property` | the five values from categories A to J in the algorithm's order | RFC 5892 sections 2, 3 | `[ok]` | `tests/test_derived.py::test_derived_property_values` |
| `idna.derived.exceptions` | the 41-entry Exceptions table (6 PVALID, 25 CONTEXTO, 10 DISALLOWED) | RFC 5892 section 2.6 | `[ok]` | `tests/test_derived.py::test_exceptions_table_has_the_forty_one_code_points_of_section_2_6` |
| `idna.derived.crosscheck-5892` | agrees with Appendix B (Unicode 5.2, all 1,114,112 code points) except the three known incompatible changes U+0CF1, U+0CF2, U+19DA. Skips without `IDNAWIRE_RFC_DIR` | RFC 5892 Appendix B; RFC 9233 section 1 | `[ok]` | `tests/test_rfc_crosscheck.py::test_rfc5892_appendix_b_matches_for_every_code_point_assigned_in_unicode_5_2` |
| `idna.derived.crosscheck-9233` | agrees with all 28,546 listed code points of RFC 9233 Appendices A to F (Unicode 7 to 12), U+111C9 per its section 4. Skips without `IDNAWIRE_RFC_DIR` | RFC 9233 Appendices A to F | `[ok]` | `tests/test_rfc_crosscheck.py::test_rfc9233_appendices_a_to_f_match_the_final_value_of_each_listed_code_point` |
| `idna.derived.backward-compatible` | category G is empty; no exception was added through Unicode 12.0.0 | RFC 5892 section 2.7; RFC 9233 section 5 | `[ok]` | `tests/test_rfc_crosscheck.py::test_rfc9233_appendices_a_to_f_match_the_final_value_of_each_listed_code_point` |
| `idna.derived.later-unicode` | RFC 8753 expects exceptions to preserve validity when a later Unicode version changes a value. No such exception is recorded here for Unicode 13 to 16, because no RFC reviewing them was read. The IANA registry was fetched in round 9 and stops at Unicode 12.0.0 (see `idna.iana.crosscheck`), so it cannot show a value that moved after 12.0.0; the 17,070 code points assigned since are all PVALID (15,535) or DISALLOWED (1,535) and none changed value | RFC 8753 sections 3 and 4 | `[ ]` | `tests/test_derived.py::test_later_unicode_exceptions` (to be written) |
| `idna.iana.crosscheck` | the derived property against the IANA "IDNA Rules and Derived Property Values" registry. The registry carries Unicode 12.0.0 (the undated URL redirects to `idna-tables-12.0.0`; IANA has no later table), so the interpreter's 16.0.0 is compared in two parts: every code point the registry does not call UNASSIGNED agrees exactly (zero differences), and the code points the registry calls UNASSIGNED and 13.0 to 16.0 assigned are only PVALID or DISALLOWED. Skips without `IDNAWIRE_IANA_DIR`; file pinned by size and sha256 | RFC 8753 section 7 | `[ok]` | `tests/test_iana_tables.py::test_derived_property_matches_the_registry` |

### Unicode data (`unicodedata` only)

| Id | Obligation | Source | Status | Evidence |
|---|---|---|---|---|
| `idna.ucd.version` | report the Unicode version in use; code points assigned later are UNASSIGNED and refused | RFC 5891 section 5.4 ("unassigned in the version of Unicode being used") | `[ok]` | `tests/test_derived.py::test_code_points_newer_than_the_interpreters_unicode_are_unassigned` |
| `idna.ucd.script` | `Script` for Greek, Hebrew, Hiragana, Katakana and Han. Exact for all 1,114,112 code points when the interpreter carries Unicode 16.0.0: `script_of` reads a table generated from Scripts.txt (`tools/gen_ucd_tables.py`, `idnawire/_ucd_tables.py`, sources pinned by size and sha256). On any other interpreter it falls back to the character-name approximation, which is wrong for 497 code points of 16.0.0 (Hentaigana and the circled Katakana among them, a few Common characters named GREEK; pinned by `test_the_name_based_approximation_is_wrong_for_the_pinned_number_of_code_points`). The test needs `IDNAWIRE_UCD_DIR` and a 16.0.0 interpreter, else it skips | RFC 5892 Appendix A.4 to A.7 | `[ok]` | `tests/test_ucd_crosscheck.py::test_script_of_equals_scripts_txt_for_every_code_point` |
| `idna.ucd.joining` | `Joining_Type`. Exact for all 1,114,112 code points on a Unicode 16.0.0 interpreter: the explicit entries of ArabicShaping.txt from the generated table, then T for Mn, Me and Cf and U for the rest as the file's header says. On any other interpreter only T is derived and the ZWNJ joining branch fails closed unless the caller supplies a function | RFC 5892 Appendix A.1 | `[ok]` | `tests/test_ucd_crosscheck.py::test_joining_type_equals_arabicshaping_then_the_general_category_rule` |
| `idna.ucd.generated-tables` | `idnawire/_ucd_tables.py` is exactly what `tools/gen_ucd_tables.py` renders from the pinned files | RFC 5892 Appendix A | `[ok]` | `tests/test_ucd_crosscheck.py::test_the_generated_tables_are_what_the_generator_renders` |
| `idna.ucd.hangul-ignorable` | the name-based Hangul_Syllable_Type L, V, T and the Default_Ignorable_Code_Point members among the LetterDigits equal HangulSyllableType.txt and DerivedCoreProperties.txt for every code point of 16.0.0 | RFC 5892 sections 2.8, 2.9 | `[ok]` | `tests/test_ucd_crosscheck.py::test_the_default_hangul_and_ignorable_approximations_agree_with_the_files` |
| `idna.ucd.unicodedata-differences` | `unicodedata` 16.0.0 General_Category equals the one printed in the comment column of DerivedCoreProperties.txt 16.0.0 for all 853,820 code points listed there (zero differences); the real differences are in properties `unicodedata` lacks (Script, Joining_Type), which the generated tables fill | RFC 5892 section 2 | `[ok]` | `tests/test_ucd_crosscheck.py::test_unicodedata_general_category_agrees_with_the_files_comments` |

### Contextual rules (RFC 5892 Appendix A, RFC 8753 section 6)

| Id | Obligation | Source | Status | Evidence |
|---|---|---|---|---|
| `idna.context.zwnj-virama` | A.1 and A.2: a join control after a Virama | RFC 5892 A.1, A.2 | `[ok]` | `tests/test_contextual.py::test_zwnj_after_a_virama_is_valid` |
| `idna.context.every-occurrence` | each occurrence is evaluated; the regular expression matches around that occurrence (Erratum 3312) | RFC 8753 section 6 | `[ok]` | `tests/test_contextual.py::test_every_occurrence_of_a_rule_must_hold` |
| `idna.context.zwnj-joining` | the joining-type branch of A.1: succeeds on the default properties on a Unicode 16.0.0 interpreter (Joining_Type from ArabicShaping.txt), fails closed on any other, and always accepts an injected table (the fallback is pinned by `test_fallback_when_the_table_does_not_match_the_interpreter`) | RFC 5892 A.1 | `[ok]` | `tests/test_contextual.py::test_default_joining_type_is_exact_when_the_table_matches_the_interpreter` |
| `idna.context.contexto` | A.3 to A.9: middle dot, keraia, geresh, gershayim, katakana middle dot, the two digit sets | RFC 5892 A.3 to A.9 | `[ok]` | `tests/test_contextual.py::test_middle_dot_only_between_two_l` |
| `idna.context.lookup` | lookup evaluates CONTEXTJ rules and only requires a rule to exist for CONTEXTO | RFC 5891 section 5.4; RFC 5892 Appendix A "Lookup" | `[ok]` | `tests/test_contextual.py::test_contexto_only_needs_a_rule_at_lookup_but_contextj_is_always_evaluated` |
| `idna.context.undefined` | `Before` and `After` off the label end make the label invalid | RFC 5892 Appendix A; RFC 5891 section 4.2.3.3 | `[ok]` | `tests/test_contextual.py::test_a_join_control_at_the_start_is_undefined_and_so_invalid` |

### Bidi rule (RFC 5893)

| Id | Obligation | Source | Status | Evidence |
|---|---|---|---|---|
| `idna.bidi.rule` | the six conditions, each failing with its own number | RFC 5893 section 2 | `[ok]` | `tests/test_bidi.py::test_each_condition_fails_with_its_number` |
| `idna.bidi.domain` | in a Bidi domain name every label, ASCII ones included, is tested; registration cannot skip it, lookup may | RFC 5893 sections 1.4, 2; RFC 5891 sections 4.2.3.4, 5.4 | `[ok]` | `tests/test_label.py::test_bidi_domain_applies_the_rule_to_every_label` |

### Protocol (RFC 5891) and definitions (RFC 5890)

| Id | Obligation | Source | Status | Evidence |
|---|---|---|---|---|
| `idna.label.classify` | LDH, R-LDH, XN, non-LDH and Unicode labels | RFC 5890 section 2.3.1, figure 1 | `[ok]` | `tests/test_label.py::test_classification_follows_rfc_5890_figure_1` |
| `idna.label.convert` | U-label to A-label and back, validated both ways | RFC 5891 sections 4.4, 5.3, 5.5 | `[ok]` | `tests/test_label.py::test_u_label_and_a_label_convert_both_ways` |
| `idna.label.registration` | registration versus lookup differences: hyphens, contextual, Bidi, A-label case | RFC 5891 sections 4.2, 5.4 | `[ok]` | `tests/test_label.py::test_hyphen_rules_differ_between_registration_and_lookup` |
| `idna.label.fake-a-label` | an `xn--` label that is not canonical Punycode of a valid U-label is refused | RFC 5891 section 5.3; RFC 5890 section 2.3.2.1 | `[ok]` | `tests/test_label.py::test_fake_a_labels_are_refused` |
| `idna.label.pair` | registrars given both forms | RFC 5891 section 4.2.1 | `[ok]` | `tests/test_label.py::test_registration_pair_must_agree` |
| `idna.label.no-mapping` | uppercase, NFD and compatibility forms are refused, not mapped | RFC 5891 section 4.1, 5.2 | `[ok]` | `tests/test_label.py::test_no_mapping_uppercase_and_nfd_are_refused` |
| `idna.name.convert` | whole names, trailing dot, no label may be empty, the ideographic full stop is not a separator | RFC 5890 section 2.2; RFC 5891 section 5.2 | `[ok]` | `tests/test_label.py::test_name_conversion_keeps_the_trailing_dot_and_ascii_labels` |
| `idna.limits.dns` | 63 octets per label in ACE, 253 per name, 127 labels | RFC 5890 section 2.3.1; RFC 1035 section 2.3.4 | `[ok]` | `tests/test_label.py::test_name_length_and_label_count_limits` |
| `idna.limits.hostile` | only `IdnaError` escapes on seeded random input, in both modes | hostile-input posture | `[ok]` | `tests/test_label.py::test_hostile_strings_raise_only_idna_errors` |
| `idna.limits.bounds` | oversized input is refused before work | hostile-input posture | `[ok]` | `tests/test_label.py::test_oversized_input_is_refused_before_work` |
| `idna.homograph.readme` | a homograph label (all Cyrillic) and a mixed-script label are valid and accepted in both modes, because RFC 5891 and RFC 5893 do not refuse them and RFC 5891 section 4.3 leaves confusability to registries; the README says so and tells a caller to compare A-labels and add its own confusable policy (round 12 review C2 note). Errata read for RFC 5891 (3969, held, editorial) and RFC 5893 (none); RFC text read from the mirror because the rfclib MCP was not connected | RFC 5891 section 4.3, RFC 5894 sections 3.2 and 3.3 | `[ok]` | `tests/test_label.py::test_homograph_and_mixed_script_labels_are_valid_idna_and_the_readme_says_so` |
| `idna.mapping` | UTS #46 style mapping and the RFC 5894 mapping discussion | RFC 5891 section 5.2 puts mapping outside the protocol | `[no]` | none (deliberate: the protocol takes NFC input and no mapping) |

## 2. Findings

1. **Unicode version.** `unicodedata` carries 15.0.0 on Python 3.12.13 and 16.0.0 on 3.14.3 (measured; 3.13 was not run). The
   RFC cross-checks pass on both. A code point assigned after the interpreter's version is
   UNASSIGNED, so a label with a newer character is refused at registration and at lookup (RFC 5891 section 5.4). RFC 8753
   says IDNA does not require any particular Unicode version.
2. **Errata read** (RFC Editor errata via the rfclib database): RFC 5892 3312 (Verified, applied through RFC 8753 section 6);
   RFC 3492 265 (Verified, wording only), 3026 (Held, the capital `D` of example I is case annotation), 9167 (Rejected);
   RFC 5890 4695, 4696 (Verified, "252 octets", not characters), 4823 and 4824 (Held, a tighter bound of 59 code points,
   which `Limits` does not rely on), 5484, 9026 (editorial), 7291 (RFC 5890 also updates RFC 4343); RFC 5891 3969 (Held,
   the Unicode reference for "combining mark"); RFC 5893 has none.
3. **RFC 5892 is updated by RFC 8753**, whose section 6 changes Appendix A and A.1. The RFC 5892 text as printed is wrong for a
   label with more than one ZWNJ; the code follows RFC 8753.
4. **RFC 3492 is updated by RFC 5891** (section 4.4 re-points the ACE-prefix reference at RFC 5891).
5. **The 5.2 table and the current computation differ at three code points** (U+0CF1, U+0CF2 DISALLOWED to PVALID; U+19DA PVALID to
   DISALLOWED) and U+111C9 moved DISALLOWED to PVALID in Unicode 12; RFC 9233 records that no exception was added.
6. **Default_Ignorable_Code_Point** is not in `unicodedata`; it only matters for Mn and Lo code points (RFC 9233 Appendix A lists
   U+17B4 and U+17B5 as DISALLOWED, and the check passes). The Cf and White_Space members are DISALLOWED anyway.
7. **A Bidi domain name tests ASCII labels too** (RFC 5893 section 2): `1com` after a Hebrew label fails condition 1.
