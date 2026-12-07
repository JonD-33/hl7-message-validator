# Test Results

## Latest run

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Environment | Linux, Python 3.13, pytest 9.1, pytest-cov 7 |
| Result | **112 passed · 0 failed** in under 1 second |
| Code coverage | **99%** (statements) |

| Suite | Tests | Passed |
|---|---|---|
| Parser | 15 | 15 |
| Rules | 69 | 69 |
| Sample files | 20 | 20 |
| Command line | 8 | 8 |

Windows and Python 3.10 results come from the GitHub Actions run (see the badge on the README).

## Sample files

| File | Expected | Result |
|---|---|---|
| valid/adt_a01_admit.hl7 | pass | pass |
| valid/adt_a03_discharge.hl7 | pass | pass |
| valid/adt_a04_register_outpatient.hl7 | pass | pass |
| valid/orm_o01_lab_order.hl7 | pass | pass |
| valid/oru_r01_lab_result.hl7 | pass | pass |
| invalid/bad_birth_date.hl7 | `INVALID_DATATYPE` at PID-7 | caught |
| invalid/discharge_without_time.hl7 | `MISSING_DISCHARGE_TIME` at PV1-45 | caught |
| invalid/duplicate_pid.hl7 | `DUPLICATE_SEGMENT` PID (two patients in one lab result) | caught |
| invalid/final_result_no_value.hl7 | `FINAL_RESULT_NO_VALUE` at OBX-5 | caught |
| invalid/inpatient_without_bed.hl7 | `INPATIENT_NO_LOCATION` at PV1-3 | caught |
| invalid/invalid_sex_code.hl7 | `INVALID_CODE` at PID-8 | caught |
| invalid/missing_control_id.hl7 | `REQUIRED_FIELD` at MSH-10 | caught |
| invalid/missing_patient_id.hl7 | `REQUIRED_FIELD` at PID-3 | caught |
| invalid/missing_pid.hl7 | `MISSING_SEGMENT` PID | caught |
| invalid/non_numeric_result.hl7 | `VALUE_NOT_NUMERIC` at OBX-5 | caught |
| invalid/not_hl7.hl7 | `PARSE_ERROR` | caught |
| invalid/segments_out_of_order.hl7 | `SEGMENT_ORDER` | caught |

## Mutation check

| Change made on purpose | Tests that failed |
|---|---|
| Result (OBX) checks switched off | 8 |
| Version check switched off as well | 9 |

Both changes were caught, then reverted.

## Defects found while building

| Id | Found | Fix |
|---|---|---|
| BUG-001 | Python's default text mode turns `\r` segment endings into `\n` when reading a file. A script that split samples on `\r` saw one long line and silently skipped its edit, leaving a discharge sample with its date in PV1-44 instead of PV1-45. The validator caught it as `MISSING_DISCHARGE_TIME`. | Samples are written in binary-safe mode, `.gitattributes` protects them, and the parser accepts all three line endings. |
