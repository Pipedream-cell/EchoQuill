import copy
import unittest
from test_editorial import example
from render import render
from speakers import activity, attribution, confirm


class SpeakerTests(unittest.TestCase):
    def setUp(self):
        self.turns = [dict(start=1.,end=3.,speaker="Speaker 01"),
                      dict(start=2.,end=4.,speaker="Speaker 02"),
                      dict(start=4.,end=5.,speaker="Speaker 01")]
        self.timeline = activity(self.turns)

    def test_overlap_change_gaps_and_boundaries(self):
        for start,end,status in [(0,.5,"unknown"),(0,1.1,"unknown"),(1,2,"single"),
                                 (2,3,"overlap"),(3,5,"change"),(4,5,"single"),(4,4,"unknown")]:
            with self.subTest(start=start,end=end):
                self.assertEqual(attribution(start,end,*self.timeline)["status"],status)
        self.assertEqual(attribution(2,3,*self.timeline)["speakers"],["Speaker 01","Speaker 02"])

    def test_repeated_cluster_turns_remain_one_speaker(self):
        turns = [dict(start=0,end=2,speaker="Speaker 01"),dict(start=1,end=3,speaker="Speaker 01")]
        self.assertEqual(attribution(0,3,*activity(turns)), {"status":"single","speakers":["Speaker 01"]})

    def test_mapping_requires_existing_label_and_preserves_source(self):
        ledger = example("team-review/asr.json")
        ledger["origin"]["diarization"] = dict(turns=self.turns,confirmed_names={})
        rows = copy.deepcopy(ledger["segments"])
        with self.assertRaises(ValueError):
            confirm(ledger,["Speaker 01=示例甲","Speaker 99=示例乙"])
        self.assertFalse(ledger["origin"]["diarization"]["confirmed_names"])
        confirm(ledger,["Speaker 01=示例甲"])
        self.assertEqual(ledger["segments"],rows)
        self.assertEqual(ledger["origin"]["diarization"]["confirmed_names"],{"Speaker 01":"示例甲"})

    def test_untranscribed_turn_and_uncertain_segment_visible_in_log(self):
        ledger = example("team-review/asr.json")
        ledger["origin"]["diarization"] = dict(turns=self.turns,confirmed_names={})
        ledger["segments"][0]["attribution"] = attribution(1,3,*self.timeline)
        body,audit = render(ledger,example("team-review/draft.json"))[1:]
        self.assertIn("多人重叠",audit)
        self.assertIn("00:00:04.000–00:00:05.000",audit)
        self.assertNotIn("Speaker 01",body)
