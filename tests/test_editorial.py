import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agents/skills/echoquill/scripts"))
from render import render


def example(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8-sig"))


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.ledger = example("schedule.source.json")
        self.draft = example("brief.draft.json")

    def test_brief_preserves_action_fields_and_distinguishes_uncertain_budget(self):
        _, body, audit = render(self.ledger, self.draft)
        self.assertIn("林悦", body)
        self.assertIn("周五中午前", body)
        table_rows = [line for line in body.splitlines() if line.startswith("|")]
        self.assertFalse(any("五万" in row for row in table_rows))
        self.assertIn("一万五", body)
        self.assertIn("云桥排版系统", audit)
        self.assertIn("云桥排班系统", audit)

    def test_rejects_phantom_reference_or_fabricated_quote(self):
        for field, value in (("id", "S9999"), ("quote", "下周开放所有班级")):
            draft = copy.deepcopy(self.draft)
            draft["items"][0]["evidence"][0][field] = value
            with self.assertRaises(ValueError):
                render(self.ledger, draft)

    def test_rejects_correction_without_verified_spelling(self):
        self.draft["corrections"][0]["after"] = "云桥安排系统"
        with self.assertRaises(ValueError):
            render(self.ledger, self.draft)

    def test_plain_text_cites_paragraphs_only(self):
        _, body, audit = render(example("study.source.json"), example("study.draft.json"))
        self.assertIn("[S0001]", body)
        self.assertNotIn("00:00", audit)


if __name__ == "__main__":
    unittest.main()
