import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".agents/skills/echoquill/scripts"))
from css_agenda_import import FORMAT, parse, imported_agenda
from css_workflow_evidence import css_workflow_scope
from prepare import prepare
from render import render
from verify import form

TITLE="<title>Cascading Style Sheets (CSS) Working Group Teleconference — 1 Jan</title>"
HEADER=("An editorial agenda <github-bot> OK, I'll post this discussion to "
        "w3c/csswg-drafts#4321")
ACTION="chair: We need to take it back to the issue then"
CLAIM="Discussion of issue #4321 was sent back to the issue tracker."
REST="Remaining discussion of issue #4321 was sent back to the issue tracker."


def fragment(note, anchor="topic-a"):
    text=note.replace("&","&amp;").replace("<github-bot>","&lt;github-bot&gt;")
    heading, body = text.split(" &lt;github-bot&gt;", 1)
    return f'<section><h3 id="{anchor}">{heading}</h3><p>&lt;github-bot&gt;{body}</p></section>'


def ledger_for(raw, following=""):
    html=TITLE+'<main id="meeting">'+fragment(raw)+(fragment(following,"topic-b") if following else "")+'</main>'
    rows=parse(html)
    for i,row in enumerate(rows,1): row["id"]=f"S{i}"
    return dict(source="test",version=1,origin=dict(engine=FORMAT),segments=rows)


def item_for(ledger,text):
    row=ledger["segments"][0]
    return dict(kind="context",text=text,evidence=[dict(id=row["id"],quote=row["raw"])])


class HtmlAgenda(unittest.TestCase):
    def test_prepare_saved_html_keeps_only_real_agenda_sections(self):
        html=TITLE+'<main id="meeting">'+fragment(HEADER+" "+ACTION)+'''
          <section><h2 id="ResolutionSummary">Summary of resolutions</h2>
          <p>Do not duplicate decisions in this list</p></section></main>'''
        with TemporaryDirectory() as d:
            p=Path(d)/"minutes.html"
            p.write_text(html,encoding="utf-8")
            result=prepare(p,SimpleNamespace(w3c_css_agenda=True,reference=[]))
        self.assertEqual(len(result["segments"]),1)
        self.assertEqual(result["origin"]["engine"],FORMAT)
        self.assertEqual(imported_agenda(result,0)["anchor"],"topic-a")

    def test_truncated_plain_or_modified_source_is_not_a_complete_agenda(self):
        raw=HEADER+" "+ACTION
        with self.assertRaises(ValueError):
            parse(TITLE+'<main id="meeting">'+fragment(raw))
        l=ledger_for(raw)
        self.assertIsNotNone(css_workflow_scope(l,item_for(l,CLAIM)).finding())
        l["segments"][0]["raw"]+=" The chair continues."
        self.assertIsNone(css_workflow_scope(l,item_for(l,CLAIM)))
        l=ledger_for(raw)
        l["origin"]["engine"]="text"
        self.assertIsNone(css_workflow_scope(l,item_for(l,CLAIM)))

    def test_subdecision_not_whole_issue(self):
        raw=(HEADER+" chair: objections? RESOLUTION: The default value is normal. "
             "chair: This is not going to resolve today. Take it back to the issue and write out alternatives.")
        l=ledger_for(raw)
        self.assertIsNone(css_workflow_scope(l,item_for(l,CLAIM)))
        self.assertIsNotNone(css_workflow_scope(l,item_for(l,REST)).finding())

    def test_proposal_is_not_counted_as_prior_decision(self):
        raw=HEADER+" PROPOSED RESOLUTION: Set the initial value. "+ACTION
        l=ledger_for(raw)
        self.assertIsNotNone(css_workflow_scope(l,item_for(l,CLAIM)).finding())
        self.assertIsNone(css_workflow_scope(l,item_for(l,REST)))

    def test_hypothetical_or_question_is_not_a_handoff(self):
        for act in ("chair: if we agree, we need to take it back to the issue then",
                    "chair: We need to take it back to the issue?",
                    "chair: Could we go back to the issue?",
                    "chair: We do not need to take it back to the issue.",
                    "chair: Alice said we need to take it back to the issue then"):
            with self.subTest(act=act):
                l=ledger_for(HEADER+" "+act)
                self.assertIsNone(css_workflow_scope(l,item_for(l,CLAIM)))

    def test_imported_context_still_checks_uncited_later_reversal(self):
        tail=("Other agenda <github-bot> OK, I'll post this discussion to w3c/csswg-drafts#6543. "
              "chair: as for #4321, we rescind the handoff.")
        l=ledger_for(HEADER+" "+ACTION,tail)
        self.assertIsNotNone(imported_agenda(l,0))
        scope=css_workflow_scope(l,item_for(l,CLAIM))
        self.assertIsNotNone(scope)
        self.assertIsNone(scope.finding())
        self.assertEqual(scope.conflicts[0][0],"temporal.css_scope")
        self.assertEqual(scope.conflicts[0][-1],["S2"])

    def test_only_overflow_retries_using_verbatim_scope(self):
        raw=HEADER+" member: An introduction. "+ACTION
        l=ledger_for(raw)
        it=item_for(l,CLAIM)
        d=dict(title="test",mode="meeting",items=[it],corrections=[])
        it["review"]=form(l,d,it)
        for f in it["review"]["facts"]:
            f.update(status="Supported",sources=["S1"],reason="fixture")
        with patch.dict(os.environ,ECHOQUILL_NLI_MODEL="fixture"),patch("nli.model") as m:
            m.return_value.predict.side_effect=[("Insufficient","neutral"),
                ("Unassessed","NLI input exceeds the model context"),("Insufficient","bounded")]
            _,body,audit=render(l,d)
            replay=m.return_value.predict.call_args_list[-1].args[0]
        self.assertIn(HEADER,replay)
        self.assertIn(ACTION.removesuffix(" then"),replay)
        self.assertIn(f"- {CLAIM}",body)
        self.assertIn("evidence.css_window",audit)
        with patch.dict(os.environ,ECHOQUILL_NLI_MODEL="fixture"),patch("nli.model") as m:
            m.return_value.predict.side_effect=[("Insufficient","neutral"),
                ("Contradicted","strong contradiction")]
            _,body,_=render(l,d)
        self.assertNotIn(f"- {CLAIM}",body)


if __name__=="__main__":
    unittest.main()
