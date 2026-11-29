import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from pathlib import Path
import sys
from prepare import transcribe
from test_editorial import example
from relisten import RATE, normalized, relisten, signals
from render import render


def token(text, probability=0.2):
    return {"word": text, "probability": probability}


def row(raw, start, probability):
    return dict(raw=raw, words=[token(raw, probability)], start=start, end=start+1)


class RelistenTests(unittest.TestCase):
    def test_default_single_pass_and_explicit_opt_in(self):
        backend = Mock()
        backend.WhisperModel.return_value.transcribe.return_value = ([], SimpleNamespace(language="zh"))
        audio_module = Mock()
        modules = {"faster_whisper": backend, "faster_whisper.audio": audio_module}
        for second, off, expected in [(None, False, False), ("small", False, True), ("small", True, False)]:
            options = SimpleNamespace(model="base", offline=True, language="zh", second_model=second,
                                      no_second_pass=off, term=[], second_pass_seconds=90)
            with self.subTest(second=second, off=off), patch.dict(sys.modules, modules), patch("prepare.relisten") as retry:
                _, meta = transcribe(Path("meeting.wav"), options)
                self.assertEqual(retry.called, expected)
                self.assertEqual("second_pass" in meta, expected)

    def test_risk_requires_local_uncertainty(self):
        for word, category in [("8万元", "金额或数量"), ("Monday", "日期"), ("没有", "否定"),
                               ("Alex will", "人名线索"), ("EchoQuill", "指定词：EchoQuill")]:
            self.assertIn(category, signals([token(word)], ["EchoQuill"])[0])
            self.assertFalse(signals([token(word, 0.95)], ["EchoQuill"])[0])
        self.assertFalse(signals([token("嗯")], [])[0])
        self.assertNotEqual(normalized("1.5万元"), normalized("15万元"))
        self.assertNotEqual(normalized("-9"), normalized("9"))

    def test_crop_and_word_offsets_and_prioritized_budget(self):
        rows = [row("8万元", 0, 0.4), row("15万元", 1, 0.1), row("闲聊", 2, 0.1)]
        audio = list(range(3 * RATE))
        model = Mock()
        word = SimpleNamespace(word="五万", start=0.1, end=0.6, probability=0.9)
        model.transcribe.return_value = ([SimpleNamespace(text="五万", words=[word])], None)
        load = Mock(return_value=model)
        meta = relisten(rows, audio, "zh", "small", load, [], 1)
        load.assert_called_once_with("small")
        self.assertEqual(model.transcribe.call_args.args[0], audio[RATE:2*RATE])
        self.assertEqual(rows[0]["second_pass"]["status"], "over_budget")
        self.assertEqual(rows[1]["raw"], "15万元")
        candidate = rows[1]["second_pass"]
        self.assertEqual(candidate["status"], "disagree")
        self.assertEqual(candidate["words"][0]["start"], 1.1)
        self.assertNotIn("second_pass", rows[2])
        self.assertEqual(meta["attempted_seconds"], 1)

    def test_no_candidates_or_budget_never_loads_second_model(self):
        load = Mock()
        for raw,budget in [("闲聊", 10), ("8元", 0)]:
            relisten([row(raw, 0, 0.1)], bytes(RATE), "zh", "small", load, [], budget)
        load.assert_not_called()

    def test_unavailable_model_retains_all_first_pass_results(self):
        rows = [row("8万元", 0, 0.1), row("没有", 1, 0.2)]
        load = Mock(side_effect=OSError("offline"))
        relisten(rows, bytes(2*RATE), "zh", "small", load, [], 10)
        load.assert_called_once()
        self.assertEqual([r["second_pass"]["status"] for r in rows], ["unavailable"]*2)
        self.assertEqual(rows[0]["raw"], "8万元")

    def test_real_example_keeps_alternate_readings_in_audit(self):
        ledger = example("adaptive-asr/source.json")
        r = ledger["segments"][2]
        draft = dict(mode="meeting", title="试点", items=[dict(kind="context", text=r["raw"],
                      evidence=[dict(id=r["id"],quote=r["raw"])])])
        _, body, audit = render(ledger, draft)
        self.assertIn("原转写　"+r["raw"], audit)
        self.assertIn("复识候选　"+r["second_pass"]["text"], audit)
        self.assertNotIn(r["second_pass"]["text"], body)
