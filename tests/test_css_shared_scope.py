import unittest
from test_policy_evidence import outcome
from test_css_workflow import BACK, DRAFT, ISSUE, RECORD
import test_publication_dates as dates


def agenda(content, number="7654", tag="cssom"):
    return (f"[{tag}] Adjacent agenda "
            f"<github-bot> OK, I'll post this discussion to w3c/csswg-drafts#{number}. " + content)


class SharedScope(unittest.TestCase):
    def test_distinct_scope_does_not_trigger_either_block(self):
        text = agenda("chair: instead use the other draft, cancel that test and reopen this issue.")
        for claim, initial in ((DRAFT, RECORD), (BACK, ISSUE)):
            with self.subTest(claim=claim):
                result,audit=outcome(claim,initial,extra=text)
                self.assertTrue(result)
                self.assertIn("Supported · rule.css_workflow",audit)
                self.assertNotIn("Ambiguous · temporal.",audit)

    def test_explicit_cross_reference_revokes_even_under_other_heading(self):
        for claim,initial,text in (
            (BACK,ISSUE,agenda("chair: as for #4321, we reversed its handback.")),
            (DRAFT,RECORD,agenda("chair: the Web Modules 2 decision is withdrawn.")),
            (DRAFT,RECORD,agenda("RESOLUTION: Change the publication stage for Web Modules 2.")),
            (DRAFT,RECORD,agenda("chair: we withdraw the earlier decision.")),
        ):
            with self.subTest(text=text):
                result,audit=outcome(claim,initial,extra=text,nli="Supported")
                self.assertFalse(result)
                self.assertIn("Ambiguous · temporal.css_scope",audit)
                self.assertNotIn("Supported · rule.css_workflow",audit)

    def test_unresolved_pronouns_and_same_spec_family_remain_blocked(self):
        for tail in ("chair: scrap the earlier decision and reopen it.",
                     agenda("chair: hold off on that publication.", tag="css-web-modules")):
            with self.subTest(tail=tail):
                result,audit=outcome(DRAFT,RECORD,extra=tail)
                self.assertFalse(result)
                self.assertIn("Ambiguous · temporal.css_scope",audit)

    def test_reported_bot_message_does_not_prove_distinct_scope(self):
        fake = ("speaker: hypothetical example <github-bot> OK, I'll post this discussion to "
                "w3c/csswg-drafts#8543. We should withdraw it.")
        result,audit=outcome(DRAFT,RECORD,extra=fake,nli="Supported")
        self.assertFalse(result)
        self.assertIn("Ambiguous · temporal.css_scope",audit)

    def test_explicit_same_issue_switch_is_preserved(self):
        for tail in ("github-bot, take up w3c/csswg-drafts#4321",agenda("chair: new comments",number="4321")):
            with self.subTest(tail=tail):
                result,audit=outcome(BACK,ISSUE,extra=tail,nli="Supported")
                self.assertFalse(result)
                self.assertIn("Ambiguous · temporal.css_scope",audit)

    def test_old_guards_still_apply(self):
        tail=agenda("chair: instead we cancel our tests.")
        self.assertFalse(outcome(DRAFT,RECORD,extra=tail,nli="Contradicted")[0])
        self.assertFalse(outcome(DRAFT,RECORD,extra=tail,nli="Unassessed")[0])
        self.assertFalse(outcome(BACK,ISSUE.replace("end topic","did not end the topic"),extra=tail)[0])
        self.assertFalse(dates.Dates().outcome(extra="The publication date was withdrawn.")[0])


if __name__=="__main__":
    unittest.main()
