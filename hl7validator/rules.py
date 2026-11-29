"""Validation rules: which segments each message type needs, and what each field must hold.

These rules follow HL7 v2.5.1 and keep to the fields that matter most for
patient identity, admissions, orders and results. See docs/RULES.md for the catalogue.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- HL7 tables (code sets) -------------------------------------------------
ADMINISTRATIVE_SEX = {"F", "M", "O", "U", "A", "N"}                     # Table 0001
PATIENT_CLASS = {"E", "I", "O", "P", "R", "B", "C", "N", "U"}           # Table 0004
PROCESSING_ID = {"P", "T", "D"}                                         # Table 0103
ORDER_CONTROL = {"NW", "OK", "CA", "CR", "DC", "XO", "SC", "OC", "HD", "RL"}  # Table 0119 (common)
VALUE_TYPE = {"NM", "ST", "TX", "FT", "CE", "CWE", "SN", "DT", "TS", "TM", "ED"}  # Table 0125 (common)
RESULT_STATUS = {"F", "P", "C", "X", "I", "R", "S", "D", "W", "U", "N", "O"}  # Table 0085
ABNORMAL_FLAGS = {"", "L", "H", "LL", "HH", "N", "A", "AA", "<", ">", "U", "D", "B", "W", "S", "R", "I", "MS", "VS"}  # Table 0078


@dataclass(frozen=True)
class FieldRule:
    segment: str
    number: int
    name: str
    required: bool = False
    datatype: str | None = None          # "DT", "TS", "NM", "SI" or None
    table: frozenset[str] | None = None  # allowed codes (first component)
    max_length: int | None = None


def _f(segment, number, name, required=False, datatype=None, table=None, max_length=None):
    return FieldRule(segment, number, name, required, datatype,
                     frozenset(table) if table is not None else None, max_length)


FIELD_RULES: list[FieldRule] = [
    # MSH: message header
    _f("MSH", 3, "Sending Application", required=True),
    _f("MSH", 4, "Sending Facility", required=True),
    _f("MSH", 7, "Date/Time of Message", required=True, datatype="TS"),
    _f("MSH", 9, "Message Type", required=True),
    _f("MSH", 10, "Message Control ID", required=True, max_length=20),
    _f("MSH", 11, "Processing ID", required=True, table=PROCESSING_ID),
    _f("MSH", 12, "Version ID", required=True),
    # EVN: event
    _f("EVN", 2, "Recorded Date/Time", datatype="TS"),
    # PID: patient identity
    _f("PID", 3, "Patient Identifier List", required=True),
    _f("PID", 5, "Patient Name", required=True),
    _f("PID", 7, "Date/Time of Birth", datatype="DT"),
    _f("PID", 8, "Administrative Sex", table=ADMINISTRATIVE_SEX),
    # PV1: patient visit
    _f("PV1", 2, "Patient Class", required=True, table=PATIENT_CLASS),
    _f("PV1", 44, "Admit Date/Time", datatype="TS"),
    # ORC / OBR: orders
    _f("ORC", 1, "Order Control", required=True, table=ORDER_CONTROL),
    _f("OBR", 4, "Universal Service Identifier", required=True),
    _f("OBR", 7, "Observation Date/Time", datatype="TS"),
    # OBX: results
    _f("OBX", 1, "Set ID", datatype="SI"),
    _f("OBX", 2, "Value Type", required=True, table=VALUE_TYPE),
    _f("OBX", 3, "Observation Identifier", required=True),
    _f("OBX", 8, "Abnormal Flags", table=ABNORMAL_FLAGS),
    _f("OBX", 11, "Observation Result Status", required=True, table=RESULT_STATUS),
    _f("OBX", 14, "Date/Time of the Observation", datatype="TS"),
]


@dataclass(frozen=True)
class Structure:
    """Required segments for a message type, in the order they must appear."""
    description: str
    required: tuple[str, ...]
    repeating: tuple[str, ...] = ()


STRUCTURES: dict[str, Structure] = {
    "ADT^A01": Structure("Admit/visit notification", ("MSH", "EVN", "PID", "PV1")),
    "ADT^A03": Structure("Discharge/end visit", ("MSH", "EVN", "PID", "PV1")),
    "ADT^A04": Structure("Register a patient", ("MSH", "EVN", "PID", "PV1")),
    "ADT^A08": Structure("Update patient information", ("MSH", "EVN", "PID", "PV1")),
    "ORM^O01": Structure("General order", ("MSH", "PID", "ORC", "OBR"), repeating=("ORC", "OBR")),
    "ORU^R01": Structure("Observation result", ("MSH", "PID", "OBR", "OBX"), repeating=("OBR", "OBX")),
}

SUPPORTED_VERSIONS = {"2.3", "2.3.1", "2.4", "2.5", "2.5.1", "2.6", "2.7", "2.7.1", "2.8"}
