import unittest

from test_editorial import example
from render import render
from verify import form


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.source = example("budget-timeline/source.json")
        self.draft = example("budget-timeline/draft.json")

    def result(self):
        _, body, audit = render(self.source, self.draft)
        return body, audit

    def events(self, *events):
        # Fictional remarks label themselves, so tests isolate the replay rules.
        self.draft["items"] = []
        self.source["segments"] = []
        for n, name in enumerate(events, 1):
            key = f"S{n:04d}"
            raw = "预算事项：" + name
            self.source["segments"].append(dict(id=key, start=None, end=None, raw=raw))
            self.draft["items"].append(dict(kind="decision_event", decision_id="D1", event=name,
                                            text=raw, evidence=[dict(id=key, quote=raw)]))
        for item in self.draft["items"]:
            item["review"] = form(self.source, self.draft, item)
            for fact in item["review"]["facts"]:
                fact.update(status="Supported", sources=[item["evidence"][0]["id"]], reason="发言明确标注操作与议题")

    def test_budget_uses_source_order_and_preserves_conflict(self):
        self.draft["items"].reverse()
        body, audit = self.result()
        self.assertIn("¥90,000", body)
        for old in ("100,000", "80,000"):
            self.assertNotIn(old, body)
        positions = [audit.index(label) for label in ("初始提议", "方案修订", "产生分歧", "已批准")]
        self.assertEqual(sorted(positions), positions)
        self.assertIn("[时间线](核对记录.md#timeline-D1)", body)
        self.assertIn('id="timeline-D1"', audit)

    def test_each_lifecycle_outcome(self):
        for events, state in [
                (["propose"], "PROPOSED"), (["propose", "revise"], "DISCUSSING"),
                (["propose", "defer"], "DEFERRED"), (["propose", "reject"], "REJECTED"),
                (["defer", "discuss", "approve"], "APPROVED"),
                (["approve", "revoke"], "REVOKED"), (["approve", "supersede"], "SUPERSEDED")]:
            with self.subTest(events=events):
                self.events(*events)
                self.draft["items"].reverse()
                body, audit = self.result()
                self.assertIn(f"（{state}）", body)
                self.assertIn("[S0001](#S0001)", audit)
                if events[-1] in ("revoke", "supersede"):
                    self.assertNotIn("已批准", body)
                    self.assertIn("已批准", audit)

    def test_terminal_states_cannot_be_overwritten(self):
        for final in ("reject", "revoke", "supersede"):
            self.events("propose", final, "approve")
            with self.assertRaisesRegex(ValueError, "不能从"):
                self.result()

    def test_unreviewed_event_blocks_only_its_topic(self):
        self.events("approve", "revoke", "approve")
        other = self.draft["items"][-1]
        other["decision_id"] = "D2"
        other["review"] = form(self.source, self.draft, other)
        for fact in other["review"]["facts"]:
            fact.update(status="Supported", reason="另一独立预算事项", sources=["S0003"])
        del self.draft["items"][1]["review"]
        body, _ = self.result()
        self.assertIn("D1 · 事件待核", body)
        self.assertIn("D2 · 已批准", body)

    def test_changed_event_and_bad_citation(self):
        self.draft["items"][-1]["event"] = "defer"
        body, _ = self.result()
        self.assertNotIn("¥90,000", body)
        self.draft["items"][-1]["evidence"][0]["quote"] = "已批准10万元"
        with self.assertRaisesRegex(ValueError, "原文中找到"):
            self.result()

    def test_removing_revocation_expires_approval(self):
        self.events("approve", "revoke")
        self.draft["items"].pop()
        body, _ = self.result()
        self.assertIn("事件待核", body)
        self.assertNotIn("已批准", body)

    def test_duplicate_event_position(self):
        self.draft["items"].append(self.draft["items"][-1])
        with self.assertRaisesRegex(ValueError, "同一原文位置"):
            self.result()
