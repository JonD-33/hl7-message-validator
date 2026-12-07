"""Every sample file gives the expected verdict, and each invalid sample names its problem."""

from pathlib import Path

import pytest

from hl7validator import validate

SAMPLES = Path(__file__).resolve().parent.parent / "samples"

EXPECTED_INVALID = {
    "bad_birth_date.hl7": "INVALID_DATATYPE",
    "discharge_without_time.hl7": "MISSING_DISCHARGE_TIME",
    "duplicate_pid.hl7": "DUPLICATE_SEGMENT",
    "final_result_no_value.hl7": "FINAL_RESULT_NO_VALUE",
    "inpatient_without_bed.hl7": "INPATIENT_NO_LOCATION",
    "invalid_sex_code.hl7": "INVALID_CODE",
    "missing_control_id.hl7": "REQUIRED_FIELD",
    "missing_patient_id.hl7": "REQUIRED_FIELD",
    "missing_pid.hl7": "MISSING_SEGMENT",
    "non_numeric_result.hl7": "VALUE_NOT_NUMERIC",
    "not_hl7.hl7": "PARSE_ERROR",
    "segments_out_of_order.hl7": "SEGMENT_ORDER",
}


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8-sig")


@pytest.mark.parametrize("path", sorted((SAMPLES / "valid").glob("*.hl7")), ids=lambda p: p.name)
def test_valid_samples_pass_cleanly(path):
    report = validate(_read(path))
    assert report.is_valid, [str(i) for i in report.issues]
    assert report.warnings == []


@pytest.mark.parametrize("name, code", sorted(EXPECTED_INVALID.items()))
def test_invalid_samples_fail_for_the_right_reason(name, code):
    report = validate(_read(SAMPLES / "invalid" / name))
    assert not report.is_valid
    assert report.codes() == {code}, [str(i) for i in report.issues]


def test_missing_patient_id_points_at_pid_3():
    report = validate(_read(SAMPLES / "invalid" / "missing_patient_id.hl7"))
    assert [(i.code, i.location) for i in report.errors] == [("REQUIRED_FIELD", "PID-3")]


def test_two_patients_in_one_result_is_caught():
    # A lab result carrying two PID segments could be filed to the wrong patient.
    report = validate(_read(SAMPLES / "invalid" / "duplicate_pid.hl7"))
    assert [(i.code, i.location) for i in report.errors] == [("DUPLICATE_SEGMENT", "PID")]


def test_every_invalid_sample_is_listed():
    on_disk = {p.name for p in (SAMPLES / "invalid").glob("*.hl7")}
    assert on_disk == set(EXPECTED_INVALID)
