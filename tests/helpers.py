"""Build small synthetic HL7 messages for tests, changing one field at a time."""

from __future__ import annotations

ADT_A01 = [
    "MSH|^~\\&|REGADT|GENHOSP|EHR|GENHOSP|20260115083000||ADT^A01^ADT_A01|T0001|P|2.5.1",
    "EVN|A01|20260115083000",
    "PID|1||100234^^^GENHOSP^MR||Testpatient^Alex^J||19850412|F",
    "PV1|1|I|4W^401^A^GENHOSP",
]

ORU_R01 = [
    "MSH|^~\\&|LIS|GENLAB|EHR|GENHOSP|20260115113000||ORU^R01^ORU_R01|T0002|P|2.5.1",
    "PID|1||100234^^^GENHOSP^MR||Testpatient^Alex^J||19850412|F",
    "OBR|1|ORD5001|LAB7781|24323-8^Comprehensive metabolic panel^LN|||20260115093000",
    "OBX|1|NM|2345-7^Glucose^LN||182|mg/dL|70-99|H|||F|||20260115110000",
    "OBX|2|NM|2160-0^Creatinine^LN||0.9|mg/dL|0.6-1.1|N|||F|||20260115110000",
]


def build(segments: list[str], sep: str = "\r") -> str:
    return sep.join(segments) + sep


def set_field(segments: list[str], seg_name: str, number: int, value: str, occurrence: int = 1) -> list[str]:
    """Return a copy of ``segments`` with ``<seg_name>-<number>`` set to ``value``."""
    out, seen = [], 0
    for seg in segments:
        if seg.split("|", 1)[0] == seg_name:
            seen += 1
            if seen == occurrence:
                parts = seg.split("|")
                index = number - 1 if seg_name == "MSH" else number  # MSH-1 is the separator itself
                parts += [""] * (index + 1 - len(parts))
                parts[index] = value
                seg = "|".join(parts)
        out.append(seg)
    return out


def without(segments: list[str], seg_name: str) -> list[str]:
    return [s for s in segments if not s.startswith(seg_name + "|")]
