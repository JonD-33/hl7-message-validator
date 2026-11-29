"""Check a parsed HL7 v2 message against the rules and return a report of issues."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime

from .parser import Message, ParseError, Segment, parse
from .rules import FIELD_RULES, STRUCTURES, SUPPORTED_VERSIONS, FieldRule

ERROR = "error"
WARNING = "warning"


@dataclass
class Issue:
    severity: str      # "error" or "warning"
    code: str          # short stable id, e.g. "REQUIRED_FIELD"
    location: str      # e.g. "PID-7" or "OBX[2]-5" or "message"
    message: str

    def __str__(self) -> str:
        return f"{self.severity.upper():7} {self.location:10} {self.code:22} {self.message}"


@dataclass
class Report:
    message_type: str = ""
    control_id: str = ""
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == WARNING]

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def codes(self) -> set[str]:
        return {i.code for i in self.issues}

    def to_dict(self) -> dict:
        return {
            "message_type": self.message_type,
            "control_id": self.control_id,
            "valid": self.is_valid,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [asdict(i) for i in self.issues],
        }


# --- data type checks ---------------------------------------------------------
_DT = re.compile(r"^(\d{4})(\d{2})?(\d{2})?$")
_TS = re.compile(r"^(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2}(\.\d{1,4})?)?([+-]\d{4})?$")
_NM = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
_SI = re.compile(r"^[1-9]\d*$")


def _to_date(value: str) -> date | None:
    """Return the calendar date in a DT/TS value, or None if it isn't a real date."""
    m = _TS.match(value)
    if not m:
        return None
    year, month, day = int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)
    hour, minute = int(m.group(4) or 0), int(m.group(5) or 0)
    second = int(float(m.group(6))) if m.group(6) else 0
    try:
        datetime(year, month, day, hour, minute, second)
    except ValueError:
        return None
    return date(year, month, day)


def _datatype_ok(datatype: str, value: str) -> bool:
    if datatype == "DT":
        return bool(_DT.match(value)) and _to_date(value) is not None
    if datatype == "TS":
        return _to_date(value) is not None
    if datatype == "NM":
        return bool(_NM.match(value))
    if datatype == "SI":
        return bool(_SI.match(value))
    return True


def _loc(segment: Segment, number: int | None, msg: Message) -> str:
    same = msg.all(segment.name)
    tag = segment.name if len(same) == 1 else f"{segment.name}[{same.index(segment) + 1}]"
    return tag if number is None else f"{tag}-{number}"


# --- checks -------------------------------------------------------------------
def _check_header(msg: Message, report: Report) -> None:
    msh = msg.segments[0]
    version = msh.component(12, 1)
    if version and version not in SUPPORTED_VERSIONS:
        report.issues.append(Issue(WARNING, "UNKNOWN_VERSION", "MSH-12",
                                   f"version {version!r} is not a recognised HL7 v2 version"))
    if msg.message_type and msg.message_type not in STRUCTURES:
        report.issues.append(Issue(ERROR, "UNSUPPORTED_TYPE", "MSH-9",
                                   f"message type {msg.message_type!r} is not supported "
                                   f"(supported: {', '.join(sorted(STRUCTURES))})"))


def _check_structure(msg: Message, report: Report) -> None:
    structure = STRUCTURES.get(msg.message_type)
    if structure is None:
        return
    names = msg.names
    for seg in structure.required:
        if seg not in names:
            report.issues.append(Issue(ERROR, "MISSING_SEGMENT", seg,
                                       f"{msg.message_type} requires a {seg} segment"))
    present = [s for s in structure.required if s in names]
    order = [names.index(s) for s in present]
    if order != sorted(order):
        report.issues.append(Issue(ERROR, "SEGMENT_ORDER", "message",
                                   f"segments must appear in the order {'-'.join(structure.required)}"))
    for seg in ("MSH", "EVN", "PID", "PV1"):
        if names.count(seg) > 1 and seg not in structure.repeating:
            report.issues.append(Issue(ERROR, "DUPLICATE_SEGMENT", seg,
                                       f"{seg} appears {names.count(seg)} times but is allowed once"))


def _check_field(rule: FieldRule, segment: Segment, msg: Message, report: Report) -> None:
    raw = segment.get(rule.number)
    loc = _loc(segment, rule.number, msg)
    first = segment.component(rule.number, 1)
    if not raw:
        if rule.required:
            report.issues.append(Issue(ERROR, "REQUIRED_FIELD", loc, f"{rule.name} is required"))
        return
    if rule.datatype and not _datatype_ok(rule.datatype, first):
        report.issues.append(Issue(ERROR, "INVALID_DATATYPE", loc,
                                   f"{rule.name} {first!r} is not a valid {rule.datatype} value"))
    if rule.table is not None and first not in rule.table:
        report.issues.append(Issue(ERROR, "INVALID_CODE", loc,
                                   f"{rule.name} {first!r} is not an allowed code "
                                   f"({', '.join(sorted(c for c in rule.table if c))})"))
    if rule.max_length and len(raw) > rule.max_length:
        report.issues.append(Issue(ERROR, "TOO_LONG", loc,
                                   f"{rule.name} is {len(raw)} characters; the limit is {rule.max_length}"))


def _check_fields(msg: Message, report: Report) -> None:
    for rule in FIELD_RULES:
        for segment in msg.all(rule.segment):
            _check_field(rule, segment, msg, report)


def _check_patient(msg: Message, report: Report) -> None:
    pid = msg.first("PID")
    if pid is None:
        return
    if pid.get(5) and not pid.component(5, 1):
        report.issues.append(Issue(ERROR, "MISSING_FAMILY_NAME", "PID-5",
                                   "patient name has no family name (PID-5.1)"))
    for rep in pid.repetitions(3):
        parts = rep.split(msg.encoding.component)
        if not parts[0]:
            report.issues.append(Issue(ERROR, "EMPTY_IDENTIFIER", "PID-3", "an identifier has no ID number"))
        elif len(parts) < 5 or not parts[4]:
            report.issues.append(Issue(WARNING, "IDENTIFIER_TYPE", "PID-3",
                                       f"identifier {parts[0]!r} has no type code (PID-3.5, e.g. MR)"))
    birth = _to_date(pid.component(7, 1)) if pid.get(7) else None
    sent = _to_date(msg.segments[0].component(7, 1))
    if birth and sent and birth > sent:
        report.issues.append(Issue(ERROR, "BIRTH_AFTER_MESSAGE", "PID-7",
                                   "date of birth is after the message was sent"))


def _check_visit(msg: Message, report: Report) -> None:
    pv1 = msg.first("PV1")
    if pv1 is None:
        return
    if pv1.component(2, 1) == "I" and not pv1.get(3):
        report.issues.append(Issue(ERROR, "INPATIENT_NO_LOCATION", "PV1-3",
                                   "an inpatient (PV1-2 = I) needs an assigned bed/location"))
    if msg.message_type == "ADT^A03":
        discharge = pv1.component(45, 1)
        if not discharge:
            report.issues.append(Issue(ERROR, "MISSING_DISCHARGE_TIME", "PV1-45",
                                       "a discharge (A03) needs a discharge date/time"))
        elif not _datatype_ok("TS", discharge):
            report.issues.append(Issue(ERROR, "INVALID_DATATYPE", "PV1-45",
                                       f"Discharge Date/Time {discharge!r} is not a valid TS value"))
        admit = _to_date(pv1.component(44, 1))
        if admit and _to_date(discharge) and _to_date(discharge) < admit:
            report.issues.append(Issue(ERROR, "DISCHARGE_BEFORE_ADMIT", "PV1-45",
                                       "discharge is before admission"))
    evn = msg.first("EVN")
    event = msg.segments[0].component(9, 2)
    if evn is not None and evn.get(1) and event and evn.get(1) != event:
        report.issues.append(Issue(WARNING, "EVENT_MISMATCH", "EVN-1",
                                   f"EVN-1 {evn.get(1)!r} does not match MSH-9 event {event!r}"))


def _check_results(msg: Message, report: Report) -> None:
    expected = 1
    for segment in msg.segments:
        if segment.name == "OBR":
            expected = 1
            continue
        if segment.name != "OBX":
            continue
        loc5 = _loc(segment, 5, msg)
        set_id = segment.get(1)
        if set_id and _SI.match(set_id) and int(set_id) != expected:
            report.issues.append(Issue(WARNING, "SET_ID_SEQUENCE", _loc(segment, 1, msg),
                                       f"OBX set ID is {set_id}; expected {expected}"))
        expected += 1
        value_type = segment.component(2, 1)
        value = segment.get(5)
        status = segment.component(11, 1)
        if status in {"F", "C"} and not value:
            report.issues.append(Issue(ERROR, "FINAL_RESULT_NO_VALUE", loc5,
                                       "a final or corrected result (OBX-11 F/C) must have a value"))
        if value and value_type == "NM" and not _NM.match(value):
            report.issues.append(Issue(ERROR, "VALUE_NOT_NUMERIC", loc5,
                                       f"OBX-2 is NM but the value {value!r} is not a number"))
        if value and value_type in {"DT", "TS"} and not _datatype_ok(value_type, value):
            report.issues.append(Issue(ERROR, "INVALID_DATATYPE", loc5,
                                       f"value {value!r} is not a valid {value_type}"))
        flag = segment.component(8, 1)
        if flag in {"H", "L", "HH", "LL"} and not segment.get(7):
            report.issues.append(Issue(WARNING, "FLAG_WITHOUT_RANGE", _loc(segment, 7, msg),
                                       f"result is flagged {flag!r} but has no reference range (OBX-7)"))


CHECKS = (_check_header, _check_structure, _check_fields, _check_patient, _check_visit, _check_results)


def validate(text_or_message: str | Message) -> Report:
    """Validate HL7 v2 text (or an already parsed message) and return a :class:`Report`."""
    report = Report()
    if isinstance(text_or_message, Message):
        msg = text_or_message
    else:
        try:
            msg = parse(text_or_message)
        except ParseError as exc:
            report.issues.append(Issue(ERROR, "PARSE_ERROR", "message", str(exc)))
            return report
    report.message_type = msg.message_type
    report.control_id = msg.segments[0].get(10)
    for check in CHECKS:
        check(msg, report)
    return report
