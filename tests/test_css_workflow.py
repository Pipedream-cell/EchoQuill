import unittest
from test_policy_evidence import outcome

ISSUE = ("[css-fonts] default font-size in closed shadow trees "
         "<github-bot> OK, I'll post this discussion to https://github.com/w3c/csswg-drafts/issues/4321. "
         "rae: We can investigate. chair: we're over time, take it back to the issue github-bot, end topic")
BACK = "Discussion of issue #4321 was sent back to the issue tracker."
DRAFT = "Web Modules 2 was approved for a new working draft."
RECORD = "chair: objections? RESOLUTION: Publish new WD of Web Modules 2"


class CssProcedure(unittest.TestCase):
    def test_binds_exact_issue_and_heading(self):
        self.assertTrue(outcome(BACK, ISSUE)[0])
        self.assertTrue(outcome("Discussion of the font-sizing issue was sent back to the issue tracker.", ISSUE)[0])
        for text, raw in (
            (BACK.replace("4321","4322"), ISSUE),
            (BACK, ISSUE.replace("end topic", "did not end the topic")),
            (BACK, ISSUE.replace("we're over time, take it back to the issue", "maybe we can take it back to the issue")),
            (BACK, ISSUE.replace("take it back to the issue", "take it back to the issue, only if approved")),
            (BACK, ISSUE.replace("chair:", "RESOLUTION: Settle the issue. chair:")),
            (BACK, ISSUE.replace("end topic", "end topic The chair then reopened #4321.")),
        ):
            with self.subTest(text=text, raw=raw):
                self.assertFalse(outcome(text, raw)[0])
        self.assertFalse(outcome(BACK, ISSUE, quote="take it back to the issue")[0])
        self.assertFalse(outcome(BACK, ISSUE, extra="The group reopened issue #4321.")[0])
        self.assertFalse(outcome("The group approved a final design for issue #4321.",ISSUE)[0])

    def test_only_formal_draft_authorization(self):
        self.assertTrue(outcome(DRAFT, RECORD)[0])
        self.assertTrue(outcome(DRAFT, "chair: Proposed: Publish new WD of Web Modules 2 "
                                "RESOLUTION: Publish new WD of Web Modules 2")[0])
        for text,raw in (
            (DRAFT, "alice: Proposed: Publish new WD of Web Modules 2"),
            (DRAFT, 'alice quoted: "chair: objections? RESOLUTION: Publish new WD of Web Modules 2"'),
            (DRAFT, RECORD.replace("objections?", "objections? member: I object.")),
            (DRAFT, RECORD.replace("WD", "Recommendation")),
            (DRAFT, RECORD.replace("Web Modules 2","Web Modules 3")),
            (DRAFT.replace("approved for", "already published as"), RECORD),
            (DRAFT.replace("for a new working draft","as a final Recommendation"), RECORD),
            (DRAFT, RECORD+" RESOLUTION: Publish Web Modules 2 as a Recommendation."),
        ):
            with self.subTest(text=text, raw=raw):
                self.assertFalse(outcome(text,raw)[0])

    def test_nli_veto_and_later_withdrawal_unchanged(self):
        self.assertFalse(outcome(DRAFT, RECORD, extra="The decision was rescinded.")[0])
        self.assertFalse(outcome(DRAFT, RECORD, nli="Contradicted")[0])
        self.assertFalse(outcome(DRAFT, RECORD, nli="Unassessed")[0])
        self.assertFalse(outcome(DRAFT, RECORD, host="Contradicted")[0])


if __name__ == "__main__":
    unittest.main()
