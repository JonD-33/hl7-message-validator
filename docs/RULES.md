# Rule Catalogue

Each issue has a **code** (stable, good for filtering), a **severity** and a **location**
in HL7 notation: `PID-7` is the 7th field of the PID segment, and `OBX[2]-5` is field 5 of
the second OBX. Errors make a message fail. Warnings are reported but the message still passes
unless `--strict` is used.

## Message-level

| Code | Severity | Rule |
|---|---|---|
| `PARSE_ERROR` | error | Text can't be read as HL7: empty, doesn't start with MSH, bad separators, or a bad segment name |
| `UNSUPPORTED_TYPE` | error | MSH-9 is not one of ADT^A01, A03, A04, A08, ORM^O01, ORU^R01 |
| `UNKNOWN_VERSION` | warning | MSH-12 is not a known HL7 v2 version (2.3 to 2.8) |
| `MISSING_SEGMENT` | error | A segment the message type requires is missing |
| `SEGMENT_ORDER` | error | Required segments are out of order |
| `DUPLICATE_SEGMENT` | error | MSH, EVN, PID or PV1 appears more than once |

## Field rules

| Field | Name | Required | Check |
|---|---|---|---|
| MSH-3 | Sending Application | yes | |
| MSH-4 | Sending Facility | yes | |
| MSH-7 | Date/Time of Message | yes | TS (real date and time) |
| MSH-9 | Message Type | yes | |
| MSH-10 | Message Control ID | yes | at most 20 characters |
| MSH-11 | Processing ID | yes | Table 0103: P, T, D |
| MSH-12 | Version ID | yes | |
| EVN-2 | Recorded Date/Time | | TS |
| PID-3 | Patient Identifier List | yes | |
| PID-5 | Patient Name | yes | |
| PID-7 | Date/Time of Birth | | DT (real calendar date) |
| PID-8 | Administrative Sex | | Table 0001: F, M, O, U, A, N |
| PV1-2 | Patient Class | yes | Table 0004: E, I, O, P, R, B, C, N, U |
| PV1-44 | Admit Date/Time | | TS |
| ORC-1 | Order Control | yes | Table 0119 (common codes) |
| OBR-4 | Universal Service Identifier | yes | |
| OBR-7 | Observation Date/Time | | TS |
| OBX-1 | Set ID | | positive whole number |
| OBX-2 | Value Type | yes | Table 0125 (common codes) |
| OBX-3 | Observation Identifier | yes | |
| OBX-8 | Abnormal Flags | | Table 0078 |
| OBX-11 | Observation Result Status | yes | Table 0085 |
| OBX-14 | Date/Time of the Observation | | TS |

These produce `REQUIRED_FIELD`, `INVALID_DATATYPE`, `INVALID_CODE` or `TOO_LONG`.

## Clinical and business rules

| Code | Severity | Rule | Why |
|---|---|---|---|
| `MISSING_FAMILY_NAME` | error | PID-5 has no family name | Patient matching relies on it |
| `EMPTY_IDENTIFIER` | error | A PID-3 repetition has no ID number | The record can't be matched |
| `IDENTIFIER_TYPE` | warning | A PID-3 identifier has no type code (PID-3.5, such as MR) | Receiver can't tell an MRN from another number |
| `BIRTH_AFTER_MESSAGE` | error | Birth date is after the message date | Impossible, usually a typo |
| `INPATIENT_NO_LOCATION` | error | PV1-2 is I (inpatient) but PV1-3 is empty | Patient missing from the bed board and census |
| `MISSING_DISCHARGE_TIME` | error | ADT^A03 has no PV1-45 | Visit and billing can't close |
| `DISCHARGE_BEFORE_ADMIT` | error | PV1-45 is before PV1-44 | Length of stay goes negative |
| `EVENT_MISMATCH` | warning | EVN-1 differs from the event in MSH-9 | Sender configuration problem |
| `FINAL_RESULT_NO_VALUE` | error | OBX-11 is F or C but OBX-5 is empty | A "final" result with nothing in it |
| `VALUE_NOT_NUMERIC` | error | OBX-2 is NM but OBX-5 isn't a number | No alerting, trending or decision support |
| `FLAG_WITHOUT_RANGE` | warning | OBX-8 is H/L/HH/LL but OBX-7 is empty | Clinician can't see how abnormal it is |
| `SET_ID_SEQUENCE` | warning | OBX set IDs don't count 1, 2, 3 under each OBR | Results may be missing or out of order |
