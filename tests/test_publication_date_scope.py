import unittest
import test_publication_dates as legacy

from test_publication_dates import SOURCE, SWAP
from date_evidence import publication_date_finding


class Scope(unittest.TestCase):
    def test_distinct_followup_topic_in_same_row_can_be_safe(self):
        source = SOURCE + " Next item: Keyboard navigation. The team reviewed the key bindings."
        harness = legacy.Dates()
        self.assertTrue(harness.outcome(source=source, quote=SOURCE)[0])
        self.assertFalse(harness.outcome(source=source, quote=SOURCE, text=SWAP)[0])

    def test_approval_line_under_named_topic(self):
        source = "## Topic: graph-api\n" + SOURCE
        self.assertTrue(legacy.Dates().outcome(source=source, quote=SOURCE)[0])

    def test_later_rows_matter_even_when_uncited(self):
        unrelated = "Next item: Keyboard navigation. The team reviewed the key bindings."
        self.assertTrue(legacy.Dates().outcome(extra=unrelated)[0])
        for suffix in (
            "The chair said the April date was withdrawn.",
            "Next item: Keyboard navigation. Later, graph-api was reopened.",
            "Next item: Keyboard navigation. The draft will ship a week later.",
            "Next item: Keyboard navigation. Someone moved it back.",
            "Next item: Keyboard navigation. Publish a different draft by May 20.",
            "Next item: Keyboard navigation. " + SOURCE,
            "That concludes the update. The final release still needs approval.",
        ):
            with self.subTest(suffix=suffix):
                self.assertFalse(legacy.Dates().outcome(extra=suffix)[0])

    def test_evidence_is_unique_and_whole_resolution_is_covered(self):
        for source, quote in (
            (SOURCE + " " + SOURCE, SOURCE),
            (SOURCE, "no later than April 20."),
            ('The moderator quoted:\n' + SOURCE, SOURCE),
            ('```text\n## Topic: graph-api\n' + SOURCE + '\n```', SOURCE),
        ):
            with self.subTest(source=source):
                self.assertFalse(legacy.Dates().outcome(source=source, quote=quote)[0])

    def test_asr_disagreement_abstains(self):
        ledger, _, item = legacy.build()
        ledger["segments"][0]["second_pass"] = {"status":"disagree"}
        self.assertIsNone(publication_date_finding(ledger,item))

    def test_real_model_disagreement_remains_a_veto(self):
        src = SOURCE + " Next topic: Keyboard notes. The group discussed shortcuts."
        self.assertFalse(legacy.Dates().outcome(source=src,quote=SOURCE,classifier="Contradicted")[0])


if __name__ == "__main__":
    unittest.main()
