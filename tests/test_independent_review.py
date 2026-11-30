import os
import unittest
from unittest.mock import patch

from test_editorial import example
from verify import form, verify


class IndependentReviewTests(unittest.TestCase):
    def setUp(self):
        self.ledger = example("schedule.source.json")
        self.draft = example("brief.draft.json")
        self.item = self.draft["items"][-1]
        self.item["review"] = form(self.ledger, self.draft, self.item)
        self.ids = [p["id"] for p in self.item["evidence"]]
        for f in self.item["review"]["facts"]:
            f.update(status="Supported", sources=self.ids, reason="Host review")

    @patch.dict(os.environ, ECHOQUILL_NLI_MODEL="test-model")
    @patch("nli.model")
    def test_neutral_preserves_host_verdict(self, model):
        model.return_value.predict.return_value = ("Insufficient", "neutral")
        item, findings = verify(self.ledger, self.draft, self.item)
        self.assertIsNotNone(item)
        self.assertIn("nli.focus", [f[0] for f in findings])
        self.assertTrue(all(f[0] != "nli.owner" for f in findings))

    @patch("nli.model")
    def test_changed_assignment_is_not_vetoed_by_first_sentence(self, model):
        from nli import gate
        model.return_value.predict.return_value = ("Contradicted", "disagreement")
        ledger = {"segments": [{"id": "S1", "raw": "Mira writes the checklist. Omar will write the checklist."}]}
        item = {"kind": "context", "text": "Omar will write the checklist.", "evidence": [{"id":"S1"}]}
        self.assertIs(gate("test", ledger, item, [])[0], item)

    def test_explicit_approval_amount(self):
        from nli import gate
        ledger = {"segments": [{"id": "S1", "raw": "主持：最终批准项目预算九万元。"}]}
        item = {"event": "approve", "text": "项目预算为 ¥80,000。", "evidence": [{"id":"S1"}]}
        self.assertIsNone(gate("unused", ledger, item, [])[0])
        item["text"] = "项目预算为 ¥90,000。"
        with patch("nli.model") as m:
            m.return_value.predict.return_value = ("Insufficient", "neutral")
            accepted, findings = gate("test", ledger, item, [])
        self.assertIs(accepted, item)
        self.assertEqual(findings[0][2], "Supported")

    @patch.dict(os.environ, ECHOQUILL_NLI_MODEL="test-model")
    @patch("nli.model")
    def test_host_rejection_cannot_be_overridden(self, model):
        self.item["review"]["facts"][0]["status"] = "Contradicted"
        self.assertIsNone(verify(self.ledger, self.draft, self.item)[0])
        model.assert_not_called()

    @patch.dict(os.environ, ECHOQUILL_NLI_MODEL="test-model")
    @patch("nli.model", side_effect=RuntimeError("missing weights"))
    def test_no_silent_fallback(self, _):
        with self.assertRaisesRegex(RuntimeError, "missing weights"):
            verify(self.ledger, self.draft, self.item)
