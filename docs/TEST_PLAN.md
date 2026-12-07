# Test Plan: HL7 v2 Message Validator

## 1. Objective

Show that the validator accepts well-formed ADT, ORM and ORU messages and rejects each
kind of defect listed in [RULES.md](RULES.md), naming the right field every time.

## 2. Scope

**In scope:** parsing (separators, line endings, components, repetitions), every rule in
RULES.md, the command line (exit codes, JSON, strict mode, folders), and the Python API.

**Out of scope:** MLLP transport and ACK messages, escape-sequence decoding, Z-segments,
message types other than the six supported, and performance with very large batches.

## 3. Approach

| Level | What | Where |
|---|---|---|
| Unit: parser | Line endings, MSH numbering, components, custom separators, BOM, unreadable input | `tests/test_parser.py` (15) |
| Unit: rules | One rule per test, changing a single field of a clean message | `tests/test_rules.py` (69) |
| End to end: samples | Each sample file gives the expected verdict and exactly the expected code | `tests/test_samples.py` (20) |
| System: CLI | Exit codes 0/1/2, JSON, strict, folder search, `python -m` | `tests/test_cli.py` (8) |

**Techniques used**

- **Equivalence partitioning:** valid and invalid classes for each code table (PID-8, PV1-2, OBX-11).
- **Boundary value analysis:** control ID at 20 and 21 characters; birth dates `20000229` (valid leap day), `19990229`, `19850230`, `19851345`; partial dates `1985` and `198504`.
- **Decision table:** OBX-5 empty × OBX-11 status (F and C need a value, X doesn't); PV1-2 inpatient × PV1-3 empty.
- **Negative testing:** empty text, missing MSH, broken separators, lowercase segment names.
- **Mutation check:** rules were switched off on purpose to confirm tests fail.

## 4. Test data

Synthetic only. Five valid samples (admit, discharge, outpatient registration, lab order,
lab result with glucose, creatinine and potassium using LOINC codes) and twelve invalid
samples, each broken in exactly one way.

## 5. Environment

Python 3.10+ on Windows and Linux. CI runs Windows and Ubuntu with Python 3.10 and 3.13.

## 6. Entry and exit criteria

- **Entry:** package imports and the sample folder is present.
- **Exit:** all tests pass, code coverage is at least 90%, and every invalid sample fails for its expected reason only.

## 7. Risks

| Risk | Mitigation |
|---|---|
| Git converts the `\r` segment endings in samples | `.gitattributes` marks `*.hl7` as `-text`; the parser also accepts `\n` and `\r\n` |
| Real interfaces use local variations | Rules stick to HL7 v2.5.1 base; unknown versions are warnings, not errors |
| A rule is silently broken | One test per rule plus the mutation check |
