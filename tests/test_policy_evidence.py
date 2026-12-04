import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".agents/skills/echoquill/scripts"))
from render import render
from verify import form

BOARD = ("Consistent with the Committee's decision to lower the target range for the federal funds "
         "rate to 4-1/4 to 4-1/2 percent, the Board of Governors of the Federal Reserve System voted "
         "unanimously to lower the interest rate paid on reserve balances to 4.4 percent, "
         "effective December 19, 2024.")
PREF = ("Governor Smith preferred at this meeting to lower the target range for the federal funds "
        "rate by 25 basis points to 4-3/4 to 5 percent.")
VOTE = "Voting against this action: None."
RATE = "The reserve balance rate was set at 4.4 percent."
NO = "Nobody voted against this action."


def outcome(text, source, *, quote=None, extra=None, nli="Insufficient", host="Supported"):
    ledger={"version":1,"source":"minutes","segments":[{"id":"S1","raw":source,"start":None,"end":None}]}
    if extra:
        ledger["segments"].append({"id":"S2","raw":extra,"start":None,"end":None})
    item={"kind":"context","text":text,"evidence":[{"id":"S1","quote":quote if quote else source}]}
    draft={"title":"Policy test","mode":"meeting","corrections":[],"items":[item]}
    item["review"]=form(ledger,draft,item)
    for f in item["review"]["facts"]:
        f.update(status=host,reason="control",sources=["S1"])
    with patch.dict(os.environ,ECHOQUILL_NLI_MODEL="test"),patch("nli.model") as model:
        model.return_value.predict.return_value=(nli,"fixture NLI")
        _,body,audit=render(ledger,draft)
    return (f"- {text}　[S1]" in body, audit)


class MonetaryPolicy(unittest.TestCase):
    def test_separate_rates_directions_and_bounds(self):
        raw=VOTE+" "+PREF+" "+BOARD+" A separate vote set the primary credit rate at 4.5 percent."
        for text in (RATE,"The reserve balance rate was lowered to 4.4 percent.",
                     "The adopted range had an upper bound of 4.5 percent.",
                     "The Board voted to lower the rate paid on reserves."):
            with self.subTest(text=text):
                published,audit=outcome(text,raw)
                self.assertTrue(published)
                self.assertIn("Supported · rule.monetary_policy",audit)
        for text in ("The reserve balance rate was set at 4.5 percent.",
                     "The reserve balance rate was raised to 4.4 percent.",
                     "The adopted range had an upper bound of 5 percent."):
            with self.subTest(text=text):
                published,audit=outcome(text,raw,nli="Supported")
                self.assertFalse(published)
                self.assertIn("Contradicted · rule.monetary_policy",audit)

    def test_personal_preference_does_not_become_adopted_decision(self):
        raw=PREF+" "+BOARD
        self.assertTrue(outcome("Smith favored a quarter-point cut.",raw)[0])
        self.assertFalse(outcome("Smith favored a half-point cut.",raw,nli="Supported")[0])
        self.assertFalse(outcome("Smith wanted to hold the target range steady.",raw,nli="Supported")[0])
        published,audit=outcome("Jones favored a quarter-point cut.",raw)
        self.assertFalse(published)
        self.assertNotIn("rule.monetary_policy",audit)
        condition=PREF[:-1]+" only if inflation falls. "+BOARD
        self.assertNotIn("rule.monetary_policy",outcome("Smith favored a quarter-point cut.",condition)[1])

    def test_dissent_is_not_missing_vote_data(self):
        self.assertTrue(outcome(NO,VOTE+" "+BOARD)[0])
        self.assertFalse(outcome(NO,BOARD)[0])
        self.assertNotIn("rule.monetary_policy",outcome(NO,BOARD)[1])
        self.assertFalse(outcome(NO,"Voting against this action: Not recorded. "+BOARD)[0])
        self.assertFalse(outcome(NO,'The clerk quoted:\n'+VOTE+'\n'+BOARD)[0])
        self.assertFalse(outcome(NO,'The appendix gave an example. '+VOTE+' '+BOARD)[0])
        raw="Voting against this action: Alice R. Jones and Bob J. Smith. "+BOARD
        self.assertTrue(outcome("Jones voted against this action.",raw)[0])
        self.assertTrue(outcome("Smith voted against this action.",raw)[0])
        self.assertFalse(outcome("Green voted against this action.",raw,nli="Supported")[0])
        self.assertFalse(outcome(NO,raw,nli="Supported")[0])

    def test_ambiguous_scope_and_conflicts_do_not_publish(self):
        raw=VOTE+" "+BOARD
        for kwargs in ({"quote":VOTE},{"extra":"The vote was rescinded."},
                       {"extra":BOARD},{"nli":"Contradicted"},{"nli":"Unassessed"},
                       {"host":"Contradicted"}):
            with self.subTest(kwargs=kwargs):
                self.assertFalse(outcome(RATE,raw,**kwargs)[0])
        self.assertFalse(outcome(NO,raw,extra="Voting against this action: Alice Jones.")[0])
        self.assertFalse(outcome(NO,raw,extra="The record was revised.")[0])

    def test_fraction_and_percentage_directions(self):
        raw=VOTE+" "+BOARD
        self.assertTrue(outcome("The adopted range had an upper bound of 4.50 percent.",raw)[0])
        self.assertFalse(outcome("The target range was left unchanged.",raw,nli="Supported")[0])


if __name__=="__main__":
    unittest.main()
