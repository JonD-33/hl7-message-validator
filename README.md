# HL7 v2 Message Validator

![tests](https://github.com/JonD-33/hl7-message-validator/actions/workflows/tests.yml/badge.svg)

A Python tool that reads **HL7 v2** hospital messages and flags missing segments, missing
required fields, invalid codes, bad dates and clinically risky gaps, with the exact field
that's wrong (for example `PID-7` or `OBX[2]-5`).

**110 tests · 110 passing · 99% code coverage · no third-party runtime dependencies**

```text
> python -m hl7validator samples\invalid\bad_birth_date.hl7
FAIL  samples\invalid\bad_birth_date.hl7  ADT^A01  (1 errors, 0 warnings)
      ERROR   PID-7      INVALID_DATATYPE       Date/Time of Birth '19851345' is not a valid DT value

0 of 1 messages passed
```

## Why this matters in healthcare

HL7 v2 is the pipe-delimited text format that still carries most traffic inside a hospital.
When a patient is admitted, the registration system sends an **ADT** message to the EHR,
pharmacy, lab and billing. When a doctor orders a test, an **ORM** goes to the lab. When the
result is ready, an **ORU** comes back.

```text
MSH|^~\&|LIS|GENLAB|EHR|GENHOSP|20260115113000||ORU^R01^ORU_R01|MSG00005|P|2.5.1
PID|1||100234^^^GENHOSP^MR||Testpatient^Alex^J||19850412|F
OBR|1|ORD5001|LAB7781|24323-8^Comprehensive metabolic panel^LN|||20260115093000
OBX|1|NM|2345-7^Glucose^LN||182|mg/dL|70-99|H|||F|||20260115110000
```

Interface engines usually accept whatever is well-formed text. A bad message then fails
quietly downstream: a patient can't be matched, a bed board shows an admitted patient with
no bed, or a final lab result arrives with no value. Checking messages before they're sent,
or while testing an interface, catches those problems early.

| Problem in a real hospital | Rule that catches it |
|---|---|
| Lab result can't be filed to a chart | `MISSING_SEGMENT` (no PID), `REQUIRED_FIELD` (no PID-3 identifier) |
| Wrong patient matched | `INVALID_DATATYPE` on PID-7 birth date, `INVALID_CODE` on PID-8 sex |
| Admitted patient missing from the bed board | `INPATIENT_NO_LOCATION` (PV1-2 = I with no PV1-3) |
| Discharge never closes the visit or the bill | `MISSING_DISCHARGE_TIME`, `DISCHARGE_BEFORE_ADMIT` |
| Glucose sent as text, so no alerting or trending | `VALUE_NOT_NUMERIC` |
| "Final" result with nothing in it | `FINAL_RESULT_NO_VALUE` |
| Receiver can't acknowledge or de-duplicate | `REQUIRED_FIELD` on MSH-10 control ID |

The full rule list is in [docs/RULES.md](docs/RULES.md).

## Supported messages

| Type | Meaning | Required segments |
|---|---|---|
| `ADT^A01` | Admit | MSH, EVN, PID, PV1 |
| `ADT^A03` | Discharge | MSH, EVN, PID, PV1 (+ discharge time) |
| `ADT^A04` | Register outpatient | MSH, EVN, PID, PV1 |
| `ADT^A08` | Update patient info | MSH, EVN, PID, PV1 |
| `ORM^O01` | Order | MSH, PID, ORC, OBR |
| `ORU^R01` | Result | MSH, PID, OBR, OBX |

## Setup and run (Windows PowerShell)

You need Python 3.10 or newer. These commands call the virtual environment's Python
directly, so they work even when PowerShell blocks scripts like `Activate.ps1`.

```powershell
git clone https://github.com/JonD-33/hl7-message-validator.git
cd hl7-message-validator
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Validate one file, several files, or a whole folder:

```powershell
.venv\Scripts\python.exe -m hl7validator samples\valid\oru_r01_lab_result.hl7
.venv\Scripts\python.exe -m hl7validator samples
.venv\Scripts\python.exe -m hl7validator --json samples\invalid\non_numeric_result.hl7
.venv\Scripts\python.exe -m hl7validator --strict samples
```

| Option | Effect |
|---|---|
| `--json` | Machine-readable output, for use in a pipeline |
| `--strict` | Warnings also count as failures |

Exit codes: `0` all messages passed, `1` at least one failed, `2` no files or a file couldn't be read.

Run the tests:

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m pytest --cov=hl7validator --cov-report=term-missing
```

Use it from Python:

```python
from hl7validator import validate

report = validate(open("message.hl7", encoding="utf-8").read())
print(report.is_valid)
for issue in report.issues:
    print(issue.severity, issue.location, issue.message)
```

## Project layout

```
hl7-message-validator/
├── hl7validator/
│   ├── parser.py      # splits a message into segments, fields and components
│   ├── rules.py       # required segments per message type, field rules and HL7 code tables
│   ├── validator.py   # runs the checks and builds a report
│   └── cli.py         # command line
├── samples/
│   ├── valid/         # 5 clean synthetic messages
│   └── invalid/       # 11 messages, each broken in one way
├── tests/             # 110 pytest tests
├── docs/
│   ├── RULES.md
│   ├── TEST_PLAN.md
│   └── TEST_RESULTS.md
└── .github/workflows/tests.yml   # Windows + Linux, Python 3.10 and 3.13
```

## Test approach

- **One test per rule.** Each rule test starts from a clean message and changes a single field, so a failure points at exactly one rule.
- **Boundary values** for dates (leap day `20000229` passes, `19990229` fails), the 20-character control ID limit, and numeric formats (`.5`, `+12.0`, `-3`).
- **Sample files** give an end-to-end check: every valid sample must pass with no warnings, and every invalid sample must fail with exactly the expected code and nothing else.
- **Mutation check.** Switching off the result checks or the version check was confirmed to make 8 and 9 tests fail, so the tests do detect broken rules.

Details: [test plan](docs/TEST_PLAN.md) · [results](docs/TEST_RESULTS.md).

## Data

All messages are synthetic. Names like `Testpatient^Alex`, identifiers like `100234`, and
facilities like `GENHOSP` are made up. No real patient data is used.

## Limits

This checks the most important rules from HL7 v2.5.1, not every field of the standard.
It doesn't send or receive messages over MLLP and doesn't check site-specific Z-segments.

## Tech

Python (standard library only) · pytest · pytest-cov · HL7 v2.5.1 · GitHub Actions

## License

MIT
