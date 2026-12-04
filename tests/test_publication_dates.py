import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/echoquill/scripts"))
from date_evidence import publication_date_finding
from render import render
from verify import form


SOURCE = "RESOLUTION: Publish graph-api, aiming for April 5, no later than April 20."
GOOD = "April 5 was the intended publication date."
SWAP = "The group set April 5 as the absolute latest publication date."


def build(source=SOURCE, text=GOOD, quote=None, extra=None, host="Supported"):
    ledger = {"version": 1, "source": "test", "segments": [
        {"id": "S1", "raw": source, "start": None, "end": None}]}
    if extra:
        ledger["segments"].append({"id": "S2", "raw": extra, "start": None, "end": None})
    item = {"kind":"context", "text":text,
            "evidence":[{"id":"S1", "quote": source if quote is None else quote}]}
    draft = {"title":"Test", "mode":"meeting", "corrections":[], "items":[item]}
    item["review"] = form(ledger,draft,item)
    for fact in item["review"]["facts"]:
        fact.update(status=host, sources=["S1"], reason="Controlled host result")
    return ledger, draft, item


class Dates(unittest.TestCase):
    def outcome(self, source=SOURCE, text=GOOD, classifier="Insufficient", **kwargs):
        ledger, draft, _ = build(source, text, **kwargs)
        with patch.dict(os.environ, ECHOQUILL_NLI_MODEL="test"), patch("nli.model") as model:
            model.return_value.predict.return_value = (classifier, "controlled")
            _, body, audit = render(ledger, draft)
        return f"- {text}　[S1]" in body, audit

    def test_rescues_exact_role_with_neutral_nli(self):
        published, audit = self.outcome()
        self.assertTrue(published)
        self.assertIn("Supported · rule.publication_date", audit)
        self.assertIn("Insufficient · nli.focus", audit)

    def test_swapped_role_stays_blocked_even_with_nli_support(self):
        published, audit = self.outcome(text=SWAP, classifier="Supported")
        self.assertFalse(published)
        self.assertIn("Contradicted · rule.publication_date", audit)

    def test_other_model_blockers_are_preserved(self):
        for classifier in ("Contradicted", "Unassessed"):
            with self.subTest(classifier=classifier):
                self.assertFalse(self.outcome(classifier=classifier)[0])
        self.assertFalse(self.outcome(host="Contradicted")[0])

    def test_partial_or_revised_source_is_not_certified(self):
        for source in (SOURCE + " It was withdrawn.", "PROPOSED: " + SOURCE,
                       SOURCE.replace("April 20.", "April 20, subject to review."),
                       SOURCE.replace("April 5", "February 30")):
            with self.subTest(source=source):
                self.assertFalse(self.outcome(source=source)[0])
        self.assertFalse(self.outcome(extra="The publication date was withdrawn.")[0])
        self.assertFalse(self.outcome(quote="no later than April 20.")[0])

    def test_scope_and_year(self):
        for claim in ("April 5 was the day it was published.",
                      "The intended publication date for other-api was April 5.",
                      "2027-04-05 was the intended publication date."):
            ledger, _, item = build(text=claim)
            self.assertIsNone(publication_date_finding(ledger, item))
        self.assertTrue(self.outcome(text="The intended publication date for graph-api was April 05.")[0])

    def test_legacy_model_disabled_uses_legacy_policy(self):
        ledger, draft, _ = build()
        with patch.dict(os.environ, ECHOQUILL_NLI_MODEL=""):
            _, body, audit = render(ledger,draft)
        self.assertIn(GOOD, body)
        self.assertNotIn("rule.publication_date", audit)


if __name__ == "__main__":
    unittest.main()
