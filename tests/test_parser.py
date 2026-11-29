import pytest

from hl7validator import ParseError, parse
from tests.helpers import ADT_A01, build


def test_parses_segments_in_order():
    msg = parse(build(ADT_A01))
    assert msg.names == ["MSH", "EVN", "PID", "PV1"]
    assert msg.message_type == "ADT^A01"


@pytest.mark.parametrize("sep", ["\r", "\n", "\r\n"])
def test_accepts_any_line_ending(sep):
    assert parse(build(ADT_A01, sep)).names == ["MSH", "EVN", "PID", "PV1"]


def test_msh_field_numbers_follow_hl7_convention():
    msh = parse(build(ADT_A01)).first("MSH")
    assert msh.get(1) == "|"
    assert msh.get(2) == "^~\\&"
    assert msh.get(3) == "REGADT"
    assert msh.get(10) == "T0001"
    assert msh.get(12) == "2.5.1"


def test_components_and_repetitions():
    pid = parse(build(ADT_A01)).first("PID")
    assert pid.component(5, 1) == "Testpatient"
    assert pid.component(5, 2) == "Alex"
    assert pid.component(3, 5) == "MR"
    assert pid.get(99) == ""


def test_repeating_identifiers():
    seg = ADT_A01[2].replace("100234^^^GENHOSP^MR", "100234^^^GENHOSP^MR~999-00-0000^^^SSA^SS")
    pid = parse(build([ADT_A01[0], seg])).first("PID")
    assert len(pid.repetitions(3)) == 2


def test_custom_separators_are_honoured():
    text = "MSH#*!@%#APP#FAC#EHR#FAC#20260115083000##ADT*A01#X1#P#2.5.1\rPID#1##55*!**MR##Doe*Jo"
    msg = parse(text)
    assert msg.message_type == "ADT^A01"
    assert msg.first("PID").component(5, 1) == "Doe"


def test_byte_order_mark_is_ignored():
    assert parse("﻿" + build(ADT_A01)).names[0] == "MSH"


@pytest.mark.parametrize("text, reason", [
    ("", "empty"),
    ("   \r\n ", "empty"),
    ("PID|1||123", "must start with an MSH"),
    ("MSH|^~", "too short"),
    ("MSH|^^\\&|APP", "invalid separators"),
    ("MSH|^~\\&|APP\rpid|1", "not a valid segment name"),
])
def test_unreadable_messages_raise_parse_error(text, reason):
    with pytest.raises(ParseError, match=reason):
        parse(text)
