import unittest

from test_review_policy import case
from minute_facts import compare
from nli import focus_index, sentences


class TypedEvidenceTests(unittest.TestCase):
    @staticmethod
    def status(source, claim):
        ledger, draft = case(source, claim)
        rows = [("S1", s) for s in sentences(source)]
        result = compare(draft["items"][0], rows, ledger["segments"])
        return result[0] if result else None

    def test_range_bounds_and_instrument_are_separate(self):
        source = ("Consistent with the Committee's decision to raise the target range for the federal funds "
                  "rate to 3-1/4 to 3-1/2 percent, the Board of Governors of the Federal Reserve System voted "
                  "unanimously to raise the interest rate paid on reserve balances to 3.4 percent, effective May 2, 2023.")
        for claim, expected in [
            ("The adopted range had a lower bound of 3.25 percent.", "Supported"),
            ("The adopted range had an upper bound of 3.25 percent.", "Contradicted"),
            ("The reserve balance rate was set at 3.5 percent.", "Contradicted"),
            ("The reserve balance rate was set at 3.4 percent.", "Supported"),
            ("The mortgage rate was set at 3.4 percent.", None),
        ]:
            with self.subTest(claim=claim):
                self.assertEqual(self.status(source, claim), expected)

    def test_target_and_deadline_are_distinct(self):
        source = "RESOLUTION: Publish Atlas at the earliest possible opportunity, aiming for May 03, no later than June 7."
        self.assertEqual(self.status(source, "May 3 was the intended publication date."), "Supported")
        self.assertEqual(self.status(source, "May 3 was the latest date in the publication resolution."), "Contradicted")
        self.assertEqual(self.status(source.replace("RESOLUTION", "PROPOSAL"), "May 3 was the intended publication date."), None)
        self.assertEqual(self.status(source + " The deadline was extended.", "June 7 was the latest date in the publication resolution."), "Ambiguous")

    def test_vote_counts_and_later_disagreement(self):
        claim = "Nobody voted against this action."
        self.assertEqual(self.status("Voting against this action: 2.", claim), "Contradicted")
        self.assertEqual(self.status("Voting against this action: 2.", "2 members voted against this action."), "Supported")
        self.assertEqual(self.status("Voting against this action: None. Actually, Lee voted against it.", claim), "Ambiguous")
        self.assertEqual(self.status("Hypothetical example. Voting against this action: None.", claim), "Ambiguous")

    def test_retrieval_preserves_numeric_precision_and_rare_surnames(self):
        rows = [("S1", "Chair Blake proposed 4.25 percent."), ("S2", "Member Evans proposed 4.5 percent.")]
        self.assertEqual(focus_index("Evans favored 4.5 percent.", rows), 1)
        self.assertEqual(focus_index("Blake favored 4.25 percent.", rows), 0)
