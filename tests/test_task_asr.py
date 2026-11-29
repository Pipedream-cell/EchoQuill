import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_editorial import example
from task_asr import audio_hash, plan, run


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.ledger = example("adaptive-asr/source.json")
        for row in self.ledger["segments"]:
            row.pop("second_pass", None)
        self.ledger["origin"].pop("second_pass")
        self.audio = Path(self.enter_temp()) / "sample.wav"
        self.audio.write_bytes(b"audio")
        self.ledger["origin"]["task_input"] = dict(samples=343650, first_seconds=4, sha256=audio_hash(self.audio))
        self.args = SimpleNamespace(audio=self.audio, threshold=.6, term=[], audio_ratio=.05,
                                    time_ratio=.15, model="small", offline=True)
        r = self.ledger["segments"][2]
        self.item = dict(kind="decision", text="试点范围", evidence=[dict(id=r["id"], quote=r["raw"])])
        self.draft = dict(items=[self.item])

    def enter_temp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        return temp.name

    def test_task_and_source_scope(self):
        self.assertEqual([c["id"] for c in plan(self.ledger,self.draft,.6,[])], ["S0003"])
        self.item["kind"] = "context"
        self.assertEqual(plan(self.ledger,self.draft,.6,[]), [])
        self.item["kind"] = "decision"
        self.item["evidence"][0]["quote"] = "今天"
        self.assertEqual(plan(self.ledger,self.draft,.6,[]), [])
        self.item["evidence"][0]["quote"] = "bad quote"
        with self.assertRaises(ValueError):
            plan(self.ledger,self.draft,.6,[])

    def test_duplicate_facts_one_window_and_no_load_over_budget(self):
        self.draft["items"].append(self.item.copy())
        with patch("task_asr.subprocess.run") as backend:
            run(self.ledger,self.draft,self.args)
            backend.assert_not_called()
        record = self.ledger["segments"][2]["second_pass"]
        self.assertEqual(record["status"], "over_budget")
        self.assertEqual(len(record["facts"]),2)

    def test_timeout_keeps_original(self):
        self.args.audio_ratio = 1
        with patch("task_asr.subprocess.run",side_effect=subprocess.TimeoutExpired("worker",.6)):
            run(self.ledger,self.draft,self.args)
        row = self.ledger["segments"][2]
        self.assertEqual(row["second_pass"]["status"], "time_budget")
        self.assertEqual(row["raw"], self.item["evidence"][0]["quote"])

    def test_different_audio_rejected(self):
        self.audio.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"不匹配"):
            run(self.ledger,self.draft,self.args)
