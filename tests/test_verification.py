import unittest
from test_editorial import example
from render import render
from verify import form


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.ledger = example("schedule.source.json")
        self.draft = example("brief.draft.json")
        self.draft["items"] = [self.draft["items"][-1]]
        self.item = self.draft["items"][0]
        self.draft["corrections"] = []
        self.item["review"] = form(self.ledger, self.draft, self.item)

    def test_each_unresolved_verdict_withholds_the_whole_action(self):
        for verdict in ("Ambiguous", "Insufficient", "Contradicted"):
            facts = self.item["review"]["facts"]
            for fact in facts:
                fact.update(status="Supported", reason="本段明确分配发送任务", sources=["S0004"])
            facts[-1]["status"] = verdict
            _, body, audit = render(self.ledger, self.draft)
            self.assertNotIn(self.item["text"], body)
            self.assertIn(verdict + " · due", audit)

    def test_real_quote_without_review_and_incomplete_review(self):
        self.item["review"]["facts"] = []
        self.assertIn("未完整覆盖", render(self.ledger, self.draft)[2])
        del self.item["review"]
        self.assertNotIn(self.item["owner"], render(self.ledger, self.draft)[1])

    def test_changed_evidence_context_and_changed_owner_expire_review(self):
        draft = example("brief.draft.json")
        draft["items"] = [draft["items"][-1]]
        self.assertIn("向教务组发送", render(self.ledger, draft)[1])
        draft["items"][0]["owner"] = "小李"
        self.assertNotIn("向教务组发送", render(self.ledger, draft)[1])
        draft["items"][0]["owner"] = "林悦"
        self.ledger["segments"][-1]["raw"] += "行动取消。"
        self.assertNotIn("向教务组发送", render(self.ledger, draft)[1])

    def test_correct_only_the_conflicting_deliverable(self):
        source = "王明，你先在周五之前提交初稿，最终版本下周三再决定。"
        self.ledger["segments"] = [dict(raw=source, id="S0001", start=None, end=None)]
        self.item.update(kind="action", owner="王明", due="周五", text="王明需要在周五之前提交最终版本。",
                         evidence=[dict(id="S0001", quote=source)])
        self.draft["mode"] = "meeting"
        _, body, audit = render(self.ledger, self.draft)
        self.assertIn("王明需要在周五之前提交初稿。", body)
        self.assertNotIn("最终版本", body)
        for result in ("Supported · owner", "Supported · due", "Contradicted · deliverable"):
            self.assertIn(result, audit)
        self.item["due"] = "下周三"
        _, body, audit = render(self.ledger, self.draft)
        self.assertNotIn("提交初稿", body)
        self.assertIn("Contradicted · due", audit)
