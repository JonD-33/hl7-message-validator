"""A small, dependency-free HL7 v2 parser.

An HL7 v2 message is plain text:

    MSH|^~\\&|SENDING_APP|SENDING_FAC|...      <- one segment per line
    PID|1||12345^^^HOSP^MR||Doe^Jane||...

* Segments are separated by carriage returns (this parser also accepts \\n and \\r\\n).
* MSH-1 is the field separator (usually ``|``); MSH-2 holds the other
  encoding characters: component ``^``, repetition ``~``, escape ``\\``, subcomponent ``&``.

Field numbers follow the HL7 convention, so ``PID-5`` is the fifth field after
the segment name, and for MSH the field separator itself counts as MSH-1.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class ParseError(ValueError):
    """The text cannot be read as an HL7 v2 message at all."""


@dataclass(frozen=True)
class Encoding:
    field: str = "|"
    component: str = "^"
    repetition: str = "~"
    escape: str = "\\"
    subcomponent: str = "&"


@dataclass
class Segment:
    name: str
    fields: list[str]          # fields[0] is the segment name; fields[n] is <NAME>-n
    line: int                  # 1-based position of the segment in the message
    encoding: Encoding = field(default_factory=Encoding)

    def get(self, number: int) -> str:
        """Raw value of field ``number`` (``""`` when absent)."""
        return self.fields[number] if number < len(self.fields) else ""

    def component(self, number: int, comp: int) -> str:
        """Component ``comp`` (1-based) of the first repetition of field ``number``."""
        value = self.get(number).split(self.encoding.repetition)[0]
        parts = value.split(self.encoding.component)
        return parts[comp - 1] if comp - 1 < len(parts) else ""

    def repetitions(self, number: int) -> list[str]:
        value = self.get(number)
        return value.split(self.encoding.repetition) if value else []


@dataclass
class Message:
    segments: list[Segment]
    encoding: Encoding

    def first(self, name: str) -> Segment | None:
        return next((s for s in self.segments if s.name == name), None)

    def all(self, name: str) -> list[Segment]:
        return [s for s in self.segments if s.name == name]

    @property
    def names(self) -> list[str]:
        return [s.name for s in self.segments]

    @property
    def message_type(self) -> str:
        """MSH-9 as ``CODE^EVENT``, for example ``ADT^A01``."""
        msh = self.segments[0]
        code, event = msh.component(9, 1), msh.component(9, 2)
        return f"{code}^{event}" if event else code


SEGMENT_NAME = re.compile(r"^[A-Z][A-Z0-9]{2}$")


def parse(text: str) -> Message:
    """Parse HL7 v2 text into a :class:`Message`. Raises :class:`ParseError` if unreadable."""
    if not text or not text.strip():
        raise ParseError("message is empty")

    lines = [ln for ln in re.split(r"\r\n|\r|\n", text.strip("\r\n")) if ln.strip()]
    first = lines[0].lstrip("﻿")  # tolerate a UTF-8 byte-order mark from Windows editors
    if not first.startswith("MSH"):
        raise ParseError("message must start with an MSH segment")
    if len(first) < 8:
        raise ParseError("MSH segment is too short to hold the encoding characters")

    sep = first[3]
    enc_chars = first[4:8]
    if sep.isalnum() or len(set(sep + enc_chars)) != 5:
        raise ParseError(f"invalid separators in MSH-1/MSH-2: {first[3:8]!r}")
    encoding = Encoding(sep, enc_chars[0], enc_chars[1], enc_chars[2], enc_chars[3])

    segments: list[Segment] = []
    for index, raw in enumerate([first] + lines[1:], start=1):
        parts = raw.split(sep)
        name = parts[0]
        if not SEGMENT_NAME.match(name):
            raise ParseError(f"line {index}: {name!r} is not a valid segment name")
        if name == "MSH":
            # MSH-1 is the separator itself, so shift everything one place to the right.
            fields = ["MSH", sep] + parts[1:]
        else:
            fields = parts
        segments.append(Segment(name, fields, index, encoding))
    return Message(segments, encoding)
