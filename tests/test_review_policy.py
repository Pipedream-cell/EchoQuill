import os
import unittest
from unittest.mock import patch

from test_editorial import render
from review_policy import disposition
from verify import form, verify


def case(source, text, kind="decision", count=1):
    ledger = {"version": 1, "source": "test", "segments": [
        {"id": "S1", "raw": source, "start": None, "end": None}]}
    draft = {"mode": "meeting", "title": "Meeting", "items": [], "corrections": []}
    for _ in range(count):
        item = {"kind": kind, "text": text, "evidence": [{"id": "S1", "quote": source}]}
        draft["items"].append(item)
        item["review"] = form(ledger, draft, item)
        for fact in item["review"]["facts"]:
            fact.update(status="Supported", sources=["S1"], reason="Test host")
    return ledger, draft


class PolicyTests(unittest.TestCase):
    def test_correctable_amount_revalidated(self):
        for source, claim in [
            ("最终批准的预算为九万元。", "最终批准的预算为十万元。"),
            ("The approved budget is 8,000 yuan.", "The approved budget is 6,000 yuan."),
        ]:
            ledger, draft = case(source, claim)
            _, body, audit = render(ledger, draft)
            self.assertIn(source, body)
            self.assertNotIn(claim, body)
            self.assertIn("CORRECTABLE", audit)
            with patch.dict(os.environ, ECHOQUILL_NLI_MODEL="test"), patch("nli.model") as m:
                m.return_value.predict.return_value = ("Contradicted", "model conflict")
                _, body, audit = render(ledger, draft)
                self.assertNotIn(source, body)
                self.assertIn("CRITICAL", audit)

    def test_asr_conflict_batches_without_correcting(self):
        ledger, draft = case("最终批准的预算为十五万元。", "最终批准的预算为十五万元。", count=2)
        ledger["origin"] = {"second_pass": {"model": "test"}}
        ledger["segments"][0]["second_pass"] = {"status": "disagree", "text": "最终批准的预算为五十万元。", "reasons": []}
        _, body, audit = render(ledger, draft)
        self.assertEqual(body.count("请回听并比较"), 1)
        self.assertIn("条目 1, 2", body)
        self.assertIn("五十万元", audit)
        self.assertNotIn("已定事项", body)

    def test_wider_context_cannot_override_reversal(self):
        item = {"kind": "decision", "text": "Ship the order."}
        findings = [("nli.focus", "", "Insufficient", "", []), ("nli.context", "", "Supported", "", [])]
        self.assertEqual(disposition(item, item, findings), "VERIFIED")
        findings.append(("temporal.later", "", "Ambiguous", "", []))
        self.assertEqual(disposition(item, item, findings), "CRITICAL")

    def test_unknown_owner_and_low_importance_ambiguity(self):
        ledger, draft = case("We need someone to help.", "Help is needed.", "action")
        item = draft["items"][0]
        item["owner"] = "Alex"
        item["review"] = form(ledger, draft, item)
        _, body, audit = render(ledger, draft)
        self.assertIn("未能确认负责人", body)
        self.assertNotIn("Alex", body)
        self.assertIn("UNSUPPORTED", audit)
        ledger, draft = case("We discussed the room.", "The room was quiet.", "context")
        draft["items"][0]["review"]["facts"][0]["status"] = "Ambiguous"
        _, body, audit = render(ledger, draft)
        self.assertIn("AMBIGUOUS", audit)
        self.assertNotIn("quiet", body)
