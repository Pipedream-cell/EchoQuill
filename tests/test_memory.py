import sqlite3
import unittest

from test_editorial import example
from memory import ingest, query
from verify import form


def data(day):
    stem = f"project-memory/2026-11-{day}/"
    return example(stem+"source.json"), example(stem+"review.json")


class ProjectMemoryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def load(self, *days):
        for day in days:
            ingest(self.db, "M"+str(day), f"2026-11-{day}", *data(day))

    def test_no_follow_up_is_unknown_and_as_of_excludes_future(self):
        self.load(20,23,27)
        tasks = {r["id"]:r for r in query(self.db,"tasks",unresolved=True)}
        self.assertEqual({k:v["status"] for k,v in tasks.items()}, {"T-API":"UNKNOWN","T-FRONT":"IN_PROGRESS"})
        self.assertEqual(query(self.db,"tasks",owner="王明")[0]["status"],"COMPLETED")
        self.assertEqual(query(self.db,"tasks",owner="王明",as_of="2026-11-23")[0]["status"],"IN_PROGRESS")
        self.assertEqual(query(self.db,"tasks",until="2026-11-22",unresolved=True),[])
        self.assertEqual(tasks["T-API"]["history"][0]["evidence"][0]["quote"],"李华需要提交接口文档。")

    def test_change_queries_return_old_and_new_meeting_evidence(self):
        self.load(20,23,27)
        changes = query(self.db,"changes",since="2026-11-23",until="2026-11-27")
        self.assertEqual([c["after"]["state"] for c in changes],["SUPERSEDED","REVOKED"])
        self.assertEqual(changes[0]["before"]["meeting"],"M20")
        self.assertEqual(changes[0]["after"]["meeting"],"M23")
        self.assertEqual(changes[0]["after"]["successor"],"D-BUDGET-8")
        self.assertEqual(len(query(self.db,"changes",as_of="2026-11-23")),1)

    def test_retry_and_failed_replacement_leave_history_intact(self):
        self.load(20,23,27)
        ledger,draft=data(20)
        self.assertEqual(ingest(self.db,"M20","2026-11-20",ledger,draft),"already_imported")
        prior=query(self.db,"tasks")
        draft["items"].pop(0)
        with self.assertRaisesRegex(ValueError,"--replace"):
            ingest(self.db,"M20","2026-11-20",ledger,draft)
        with self.assertRaisesRegex(ValueError,"T-DB"):
            ingest(self.db,"M20","2026-11-20",ledger,draft,replace=True)
        self.assertEqual(query(self.db,"tasks"),prior)

    def test_unverified_link_and_dangling_target_rejected(self):
        self.load(20)
        ledger,draft=data(23)
        item=draft["items"][-1]
        item["replaces"]="D-FAKE"
        with self.assertRaisesRegex(ValueError,"复核"):
            ingest(self.db,"M23","2026-11-23",ledger,draft)
        item["review"]=form(ledger,draft,item)
        for f in item["review"]["facts"]:
            f.update(status="Supported",reason="test",sources=["S0003"])
        with self.assertRaisesRegex(ValueError,"D-FAKE"):
            ingest(self.db,"M23","2026-11-23",ledger,draft)
        self.assertEqual(query(self.db,"tasks")[0]["status"],"UNKNOWN")

    def test_legacy_meetings_stay_independent(self):
        ledger,draft=example("team-review/asr.json"),example("team-review/draft.json")
        ingest(self.db,"demo1","2026-11-20",ledger,draft)
        ingest(self.db,"demo2","2026-11-22",ledger,draft)
        tasks=query(self.db,"tasks")
        self.assertEqual(len(tasks),2)
        self.assertNotEqual(tasks[0]["id"],tasks[1]["id"])
        self.assertEqual(tasks[0]["history"][0]["evidence"][0]["start"],11.18)
