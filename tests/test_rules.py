"""One test per validation rule: change a single field and check the right issue is raised."""

import pytest

from hl7validator import validate
from tests.helpers import ADT_A01, ORU_R01, build, set_field, without


def codes(segments):
    return validate(build(segments)).codes()


def test_clean_messages_have_no_issues():
    for segments in (ADT_A01, ORU_R01):
        report = validate(build(segments))
        assert report.is_valid, report.issues
        assert report.warnings == []


# --- header ---------------------------------------------------------------
@pytest.mark.parametrize("number, code", [
    (3, "REQUIRED_FIELD"), (4, "REQUIRED_FIELD"), (7, "REQUIRED_FIELD"),
    (10, "REQUIRED_FIELD"), (11, "REQUIRED_FIELD"), (12, "REQUIRED_FIELD"),
])
def test_required_msh_fields(number, code):
    assert code in codes(set_field(ADT_A01, "MSH", number, ""))


def test_invalid_processing_id():
    assert "INVALID_CODE" in codes(set_field(ADT_A01, "MSH", 11, "X"))


def test_message_timestamp_must_be_real():
    assert "INVALID_DATATYPE" in codes(set_field(ADT_A01, "MSH", 7, "20261340990000"))


def test_control_id_length_limit():
    assert "TOO_LONG" in codes(set_field(ADT_A01, "MSH", 10, "X" * 21))
    assert "TOO_LONG" not in codes(set_field(ADT_A01, "MSH", 10, "X" * 20))


def test_unknown_version_is_a_warning_not_an_error():
    report = validate(build(set_field(ADT_A01, "MSH", 12, "9.9")))
    assert "UNKNOWN_VERSION" in report.codes()
    assert report.is_valid


def test_unsupported_message_type():
    assert "UNSUPPORTED_TYPE" in codes(set_field(ADT_A01, "MSH", 9, "MFN^M02"))


# --- structure --------------------------------------------------------------
@pytest.mark.parametrize("segment", ["EVN", "PID", "PV1"])
def test_adt_requires_segment(segment):
    assert "MISSING_SEGMENT" in codes(without(ADT_A01, segment))


@pytest.mark.parametrize("segment", ["PID", "OBR", "OBX"])
def test_oru_requires_segment(segment):
    assert "MISSING_SEGMENT" in codes(without(ORU_R01, segment))


def test_segment_order():
    shuffled = [ADT_A01[0], ADT_A01[1], ADT_A01[3], ADT_A01[2]]
    assert "SEGMENT_ORDER" in codes(shuffled)


def test_duplicate_pid_is_an_error():
    assert "DUPLICATE_SEGMENT" in codes(ADT_A01 + [ADT_A01[2]])


def test_repeating_obx_is_allowed():
    assert "DUPLICATE_SEGMENT" not in codes(ORU_R01)


# --- patient identity -------------------------------------------------------
@pytest.mark.parametrize("value, ok", [
    ("19850412", True), ("1985", True), ("198504", True), ("20000229", True),
    ("19851345", False), ("19850230", False), ("19990229", False), ("85-04-12", False), ("April 1985", False),
])
def test_birth_date_format(value, ok):
    assert ("INVALID_DATATYPE" not in codes(set_field(ADT_A01, "PID", 7, value))) is ok


@pytest.mark.parametrize("value, ok", [("F", True), ("M", True), ("U", True), ("Female", False), ("X", False)])
def test_administrative_sex_code(value, ok):
    assert ("INVALID_CODE" not in codes(set_field(ADT_A01, "PID", 8, value))) is ok


def test_patient_identifier_required():
    assert "REQUIRED_FIELD" in codes(set_field(ADT_A01, "PID", 3, ""))


def test_identifier_without_number():
    assert "EMPTY_IDENTIFIER" in codes(set_field(ADT_A01, "PID", 3, "^^^GENHOSP^MR"))


def test_identifier_without_type_is_a_warning():
    report = validate(build(set_field(ADT_A01, "PID", 3, "100234^^^GENHOSP")))
    assert "IDENTIFIER_TYPE" in report.codes()
    assert report.is_valid


def test_patient_name_required_and_needs_family_name():
    assert "REQUIRED_FIELD" in codes(set_field(ADT_A01, "PID", 5, ""))
    assert "MISSING_FAMILY_NAME" in codes(set_field(ADT_A01, "PID", 5, "^Alex"))


def test_birth_date_after_message_date():
    assert "BIRTH_AFTER_MESSAGE" in codes(set_field(ADT_A01, "PID", 7, "20270101"))


# --- visits -----------------------------------------------------------------
@pytest.mark.parametrize("value, ok", [("I", True), ("O", True), ("E", True), ("Z", False), ("", False)])
def test_patient_class(value, ok):
    assert validate(build(set_field(ADT_A01, "PV1", 2, value))).is_valid is ok


def test_inpatient_needs_location_but_outpatient_does_not():
    no_bed = set_field(ADT_A01, "PV1", 3, "")
    assert "INPATIENT_NO_LOCATION" in codes(no_bed)
    assert "INPATIENT_NO_LOCATION" not in codes(set_field(no_bed, "PV1", 2, "O"))


def _a03(discharge, admit="20260115082500"):
    segments = set_field(ADT_A01, "MSH", 9, "ADT^A03^ADT_A03")
    segments = set_field(segments, "EVN", 1, "A03")
    segments = set_field(segments, "PV1", 44, admit)
    return set_field(segments, "PV1", 45, discharge)


def test_discharge_needs_time():
    assert "MISSING_DISCHARGE_TIME" in codes(_a03(""))
    assert validate(build(_a03("20260118133000"))).is_valid


def test_discharge_time_must_be_valid():
    assert "INVALID_DATATYPE" in codes(_a03("20260118256000"))


def test_discharge_before_admission():
    assert "DISCHARGE_BEFORE_ADMIT" in codes(_a03("20260110090000"))


def test_event_type_mismatch_is_a_warning():
    report = validate(build(set_field(ADT_A01, "EVN", 1, "A04")))
    assert "EVENT_MISMATCH" in report.codes()
    assert report.is_valid


# --- results ----------------------------------------------------------------
def test_numeric_result_must_be_a_number():
    assert "VALUE_NOT_NUMERIC" in codes(set_field(ORU_R01, "OBX", 5, "high"))
    for value in ("182", "-3", "0.9", ".5", "+12.0"):
        assert "VALUE_NOT_NUMERIC" not in codes(set_field(ORU_R01, "OBX", 5, value))


def test_final_result_needs_a_value_but_cancelled_does_not():
    empty = set_field(ORU_R01, "OBX", 5, "")
    assert "FINAL_RESULT_NO_VALUE" in codes(empty)
    assert "FINAL_RESULT_NO_VALUE" not in codes(set_field(empty, "OBX", 11, "X"))


@pytest.mark.parametrize("number, value, code", [
    (2, "", "REQUIRED_FIELD"), (2, "ZZ", "INVALID_CODE"),
    (3, "", "REQUIRED_FIELD"), (11, "", "REQUIRED_FIELD"), (11, "Q", "INVALID_CODE"),
    (8, "HIGH", "INVALID_CODE"), (14, "yesterday", "INVALID_DATATYPE"), (1, "0", "INVALID_DATATYPE"),
])
def test_obx_field_rules(number, value, code):
    assert code in codes(set_field(ORU_R01, "OBX", number, value))


def test_second_obx_is_located_precisely():
    report = validate(build(set_field(ORU_R01, "OBX", 5, "n/a", occurrence=2)))
    assert [i.location for i in report.errors] == ["OBX[2]-5"]


def test_flag_without_reference_range_is_a_warning():
    report = validate(build(set_field(ORU_R01, "OBX", 7, "")))
    assert "FLAG_WITHOUT_RANGE" in report.codes()
    assert report.is_valid


def test_set_ids_should_count_up():
    report = validate(build(set_field(ORU_R01, "OBX", 1, "5", occurrence=2)))
    assert "SET_ID_SEQUENCE" in report.codes()


def test_set_ids_restart_under_each_obr():
    segments = ORU_R01 + [ORU_R01[2].replace("OBR|1", "OBR|2"), ORU_R01[3]]
    assert "SET_ID_SEQUENCE" not in codes(segments)


def test_order_control_code():
    orm = [
        "MSH|^~\\&|CPOE|GENHOSP|LIS|GENLAB|20260115090000||ORM^O01|T3|P|2.5.1",
        "PID|1||100234^^^GENHOSP^MR||Testpatient^Alex||19850412|F",
        "ORC|NW|ORD5001",
        "OBR|1|ORD5001||24323-8^CMP^LN",
    ]
    assert validate(build(orm)).is_valid
    assert "INVALID_CODE" in codes(set_field(orm, "ORC", 1, "ZZ"))
    assert "REQUIRED_FIELD" in codes(set_field(orm, "OBR", 4, ""))


def test_report_to_dict():
    data = validate(build(set_field(ADT_A01, "PID", 8, "Q"))).to_dict()
    assert data["valid"] is False
    assert data["message_type"] == "ADT^A01"
    assert data["control_id"] == "T0001"
    assert data["issues"][0]["location"] == "PID-8"


def test_parse_error_becomes_an_issue():
    report = validate("not a message")
    assert report.codes() == {"PARSE_ERROR"}
    assert not report.is_valid


def test_date_valued_result_must_be_a_real_date():
    dated = set_field(set_field(ORU_R01, "OBX", 2, "DT"), "OBX", 5, "20261301")
    assert "INVALID_DATATYPE" in codes(dated)
    assert validate(build(set_field(dated, "OBX", 5, "20260114"))).is_valid


def test_accepts_an_already_parsed_message():
    from hl7validator import parse

    assert validate(parse(build(ADT_A01))).is_valid
