"""Validate HL7 v2 messages (ADT, ORM, ORU) for structure, required fields and data types."""

from .parser import Message, ParseError, parse
from .validator import Issue, Report, validate

__all__ = ["Message", "ParseError", "parse", "Issue", "Report", "validate"]
__version__ = "1.0.0"
