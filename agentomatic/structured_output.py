"""Validate untrusted agent proposals; never grant permissions or verify claims."""
import json
from dataclasses import dataclass

MAX_OUTPUT_BYTES = 16_384
MAX_SUMMARY_CHARS = 2_000
MAX_EVIDENCE_ITEMS = 16
MAX_EVIDENCE_CHARS = 512
_STATUSES = frozenset({"proposed", "blocked", "needs_input"})
_FIELDS = frozenset({"version", "status", "summary", "evidence"})


@dataclass(frozen=True)
class AgentProposal:
    version: int
    status: str
    summary: str
    evidence: tuple[str, ...]


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _reject_constant(_value):
    raise ValueError("nonfinite JSON value")


def _bounded_text(value, limit):
    if (type(value) is not str or not value.strip() or len(value) > limit
            or any(ord(char) < 32 and char not in "\n\t" for char in value)):
        raise ValueError("invalid text field")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError("invalid Unicode field") from None
    return value


def parse_proposal(raw: str) -> AgentProposal:
    """Parse exactly one versioned JSON object with bounded untrusted text.

    Evidence is claimed evidence, not a verified test result. The trusted
    controller must independently check it and authorize any side effect.
    """
    if type(raw) is not str or len(raw) > MAX_OUTPUT_BYTES:
        raise ValueError("invalid output size or type")
    try:
        if len(raw.encode("utf-8")) > MAX_OUTPUT_BYTES:
            raise ValueError("output exceeds byte budget")
        data = json.loads(raw, object_pairs_hook=_unique_object,
                          parse_constant=_reject_constant)
    except (UnicodeError, RecursionError, ValueError):
        raise ValueError("invalid agent JSON output") from None
    if type(data) is not dict or data.keys() != _FIELDS:
        raise ValueError("invalid proposal fields")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("unsupported proposal version")
    status = data["status"]
    if type(status) is not str or status not in _STATUSES:
        raise ValueError("invalid proposal status")
    summary = _bounded_text(data["summary"], MAX_SUMMARY_CHARS)
    evidence = data["evidence"]
    if type(evidence) is not list or len(evidence) > MAX_EVIDENCE_ITEMS:
        raise ValueError("invalid evidence list")
    return AgentProposal(1, status, summary, tuple(
        _bounded_text(item, MAX_EVIDENCE_CHARS) for item in evidence
    ))
