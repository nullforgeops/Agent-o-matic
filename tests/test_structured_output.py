import json
import unittest

from agentomatic.structured_output import (
    AgentProposal, MAX_OUTPUT_BYTES, parse_proposal,
)


def proposal(**overrides):
    data = {"version": 1, "status": "proposed", "summary": "Review needed",
            "evidence": ["tests/test_core.py"]}
    data.update(overrides)
    return json.dumps(data)


class StructuredOutputTests(unittest.TestCase):
    def test_valid_proposal(self):
        self.assertEqual(parse_proposal(proposal()),
                         AgentProposal(1, "proposed", "Review needed",
                                       ("tests/test_core.py",)))
        self.assertEqual(parse_proposal(proposal(status="blocked", evidence=[])).evidence, ())
        self.assertEqual(parse_proposal(proposal(status="needs_input")).status, "needs_input")

    def test_no_self_authorized_success_or_extra_fields(self):
        for raw in (proposal(status="verified"), proposal(status="merged"),
                    proposal(automerge=True), proposal(tests_passed=True)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_proposal(raw)

    def test_strict_version_and_types(self):
        for raw in (proposal(version=True), proposal(version=2),
                    proposal(version="1"), proposal(summary=1),
                    proposal(status=[]), proposal(evidence="file"),
                    proposal(evidence=[True]), "[]", "null", "{}"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_proposal(raw)

    def test_duplicate_keys_and_invalid_json(self):
        for raw in ('{"version":1,"version":1}', '{"x":NaN}',
                    '{"x":Infinity}', proposal() + " {}", "not JSON",
                    "```json\n" + proposal() + "\n```"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_proposal(raw)

    def test_text_and_collection_limits(self):
        for raw in (proposal(summary=" "), proposal(summary="x" * 2001),
                    proposal(evidence=["x"] * 17), proposal(evidence=["x" * 513]),
                    proposal(summary="\x00"), proposal(summary="\ud800")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_proposal(raw)

    def test_byte_budget_and_nesting(self):
        for raw in ("x" * (MAX_OUTPUT_BYTES + 1),
                    proposal(summary="😀" * 2000, evidence=["😀" * 512] * 5).encode().decode(),
                    "[" * 1500 + "]" * 1500, b"{}"):
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                parse_proposal(raw)
