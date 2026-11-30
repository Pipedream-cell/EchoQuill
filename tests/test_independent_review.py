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
    def test_reject_even_if_host_approves(self, model):
        model.return_value.predict.return_value = ("Insufficient", "neutral")
        item, findings = verify(self.ledger, self.draft, self.item)
        self.assertIsNone(item)
        self.assertIn("nli.owner", [f[0] for f in findings])
        premise, _ = model.return_value.predict.call_args_list[0].args
        self.assertEqual(premise, "\n".join(s["raw"] for s in self.ledger["segments"] if s["id"] in self.ids))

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
