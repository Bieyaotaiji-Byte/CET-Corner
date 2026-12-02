from datetime import date, timedelta
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import Config
from src.data_loader import load_sentences, select_daily, select_next


GROUPS = [
    ("open", "万能开头"), ("desc", "图画图表"), ("contrast", "正反观点"), ("cause", "原因剖析"),
    ("example", "举例与论证"), ("impact", "影响与利弊"), ("solution", "建议与对策"), ("end", "万能结尾"),
]


def sample_library():
    rows = []
    for level, quota in (("CET4", 12), ("CET6", 13)):
        for prefix, category in GROUPS:
            for number in range(1, quota + 1):
                label = f"Exercise {len(rows) + 1}"
                en = f"{label} shows why regular practice matters."
                rows.append({
                    "id": f"{level.lower()}-{prefix}-{number:03}", "level": level,
                    "category": category, "en": en, "zh": "这个练习说明了坚持练习的重要性。",
                    "highlights": ["shows why"], "template": f"{label} shows why [做法] matters.",
                    "template_zh": "这个练习说明了[做法]的重要性。", "pattern_name": "解释意义",
                    "position": "body", "score": 4, "topics": ["学习成长", "环境保护"],
                    "tip": "用具体事例说明其重要性。", "examples": [
                        {"topic": "学习成长", "en": en, "zh": "这个练习说明了坚持练习的重要性。"},
                        {"topic": "环境保护", "en": f"{label} shows why recycling matters.",
                         "zh": "这个练习说明了回收利用的重要性。"},
                    ],
                })
    return rows


class LibraryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.builtin = self.root / "builtin.json"
        self.custom = self.root / "custom.json"
        self.rows = sample_library()
        self.write(self.builtin, self.rows)
        self.sentences, warnings = load_sentences(self.builtin, self.custom)
        self.assertEqual(warnings, [])
        self.assertEqual(len(self.sentences), 200)

    @staticmethod
    def write(path, rows):
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8-sig")

    def test_override_by_id_and_extend_custom_level(self):
        self.write(self.custom, [
            dict(self.rows[0], tip="自定义点拨"),
            dict(self.rows[1], id="ielts-essay", level="IELTS", category="政策"),
        ])
        sentences, warnings = load_sentences(self.builtin, self.custom)
        self.assertEqual(warnings, [])
        self.assertEqual(len(sentences), 201)
        by_id = {sentence.id: sentence for sentence in sentences}
        self.assertEqual(by_id[self.rows[0]["id"]].tip, "自定义点拨")
        selected, warning = select_daily(sentences, Config(level="IELTS", category="政策"), date.today())
        self.assertEqual((selected.id, warning), ("ielts-essay", ""))

    def test_invalid_custom_file_leaves_builtin_intact_with_warning(self):
        for invalid in (None, [self.rows[0], {}], [self.rows[0]] * 2,
                        [dict(self.rows[0], highlights=["Shows why"])],
                        [dict(self.rows[0], topics="练习")]):
            with self.subTest(invalid=invalid):
                self.write(self.custom, invalid)
                sentences, warnings = load_sentences(self.builtin, self.custom)
                self.assertEqual(sentences, self.sentences)
                self.assertTrue(warnings)
        self.custom.write_bytes(b"{")
        self.assertTrue(load_sentences(self.builtin, self.custom)[1])

    def test_missing_builtin_can_still_use_user_library(self):
        self.builtin.unlink()
        self.write(self.custom, [dict(self.rows[1], id="my-sentence")])
        sentences, warnings = load_sentences(self.builtin, self.custom)
        self.assertEqual([s.id for s in sentences], ["my-sentence"])
        self.assertTrue(warnings)

    def test_extra_custom_examples_preserve_the_original_and_its_translation(self):
        row = dict(self.rows[0], id="extension", examples=[self.rows[0]["examples"][1]])
        self.write(self.custom, [row])
        bank, warnings = load_sentences(self.builtin, self.custom)
        self.assertFalse(warnings)
        example = next(s for s in bank if s.id == "extension")
        self.assertEqual([e.en for e in example.examples], [row["en"], row["examples"][0]["en"]])

    def test_legacy_custom_row_supplies_a_usable_single_example(self):
        old = {k: v for k, v in self.rows[0].items()
               if k not in {"examples", "position", "score", "pattern_name", "template_zh"}}
        old.update(id="personal", category="结尾升华", template="[Subject] matters.")
        self.write(self.custom, [old])
        bank, warnings = load_sentences(self.builtin, self.custom)
        self.assertFalse(warnings)
        row = next(s for s in bank if s.id == "personal")
        self.assertEqual((row.position, row.category, row.score), ("ending", "万能结尾", 4))
        self.assertEqual((row.examples[0].en, row.examples[0].zh), (old["en"], old["zh"]))
        self.assertIn(old["zh"], row.template_zh)
        self.assertTrue(row.pattern_name)

    def test_invalid_unicode_escape_in_custom_id_does_not_break_daily_selection(self):
        self.custom.write_text(json.dumps([dict(self.rows[0], id="\ud800")]), encoding="ascii")
        sentences, warnings = load_sentences(self.builtin, self.custom)
        selected, _ = select_daily(sentences, Config(), date(2028, 1, 1))
        self.assertIn(selected, self.sentences)
        self.assertTrue(warnings)

    def test_daily_order_survives_reordering_and_year_or_leap_day_boundaries(self):
        candidates = self.sentences[:5]
        for start in (date(2027, 12, 31), date(2028, 2, 28)):
            picks = [select_daily(candidates, Config(), start + timedelta(days=n))[0].id for n in range(5)]
            self.assertEqual(len(set(picks)), 5)
            restarted, warning = select_daily(candidates[::-1], Config(recent=picks), start)
            self.assertEqual((restarted.id, warning), (picks[0], ""))

    def test_iso_calendar_date_selects_same_sentence_as_local_date(self):
        expected = select_daily(self.sentences, Config(), date(2028, 2, 29))
        self.assertEqual(select_daily(self.sentences, Config(), "2028-02-29"), expected)

    def test_switch_exhausts_eligible_pool_before_reuse_across_multiple_cycles(self):
        config = Config(level="CET4", category="万能开头", mastered=["cet4-open-003"])
        candidates = self.sentences[:5]
        current, _ = select_daily(candidates, config, date(2026, 1, 1))
        shown = []
        for _ in range(13):
            shown.append(current.id)
            config.recent = [sid for sid in config.recent if sid != current.id] + [current.id]
            current, warning = select_next(candidates, config, current.id)
            self.assertEqual(warning, "")
        for start in range(10):
            self.assertEqual(set(shown[start:start + 4]),
                             {"cet4-open-001", "cet4-open-002", "cet4-open-004", "cet4-open-005"})

    def test_favorites_mastered_and_empty_filter_states(self):
        subset = self.sentences[:3]
        first, second, third = (s.id for s in subset)
        for choose in (lambda c: select_daily(subset, c, date(2026, 3, 2)),
                       lambda c: select_next(subset, c, None)):
            selected, warning = choose(Config(favorites_only=True, favorites=[first, third], mastered=[first]))
            self.assertEqual((selected.id, warning), (third, ""))
            selected, warning = choose(Config(favorites_only=True, favorites=["deleted"], mastered=[first, third]))
            self.assertEqual(selected.id, second)
            self.assertTrue(warning)
            selected, warning = choose(Config(favorites_only=True, favorites=[first], mastered=[first]))
            self.assertEqual(selected.id, first)
            self.assertTrue(warning)
            selected, warning = choose(Config(level="CET6", category="万能开头"))
            self.assertIsNone(selected)
            self.assertTrue(warning)

    def test_validator_process_exit_status_and_per_group_quota(self):
        validator = Path(__file__).resolve().parents[1] / "scripts" / "validate_data.py"

        def exit_code(rows):
            self.write(self.builtin, rows)
            result = subprocess.run([sys.executable, str(validator), str(self.builtin)],
                                    cwd=self.root, capture_output=True, check=False)
            return result.returncode

        self.assertEqual(exit_code(self.rows), 0)
        bad_first_rows = [
            dict(self.rows[0], id=self.rows[1]["id"]), dict(self.rows[0], id="cet6-open-001"),
            dict(self.rows[0], highlights=["practice"]), dict(self.rows[0], tip=" "),
            dict(self.rows[0], id="cet4-open-1"), dict(self.rows[0], topics=[]),
            dict(self.rows[0], id="cet4-cause-099", category="原因剖析"),
            dict(self.rows[0], score=True), dict(self.rows[0], score=3),
            dict(self.rows[0], position="intro"), dict(self.rows[0], pattern_name=""),
            dict(self.rows[0], examples=[]), dict(self.rows[0], template_zh=""),
            dict(self.rows[0], template_zh="用[其他内容]填空。"),
            dict(self.rows[0], template=self.rows[0]["template"].replace("matters", "helps")),
            dict(self.rows[0], template="No slots."), dict(self.rows[0], template="Use [noun]."),
            dict(self.rows[0], template=self.rows[1]["template"]),
        ]
        for first in bad_first_rows:
            with self.subTest(first=first):
                self.assertNotEqual(exit_code([first, *self.rows[1:]]), 0)

    def test_packs_merge_only_after_all_eight_pass_validation(self):
        packs = self.root / "packs"
        packs.mkdir()
        for i, (_, category) in enumerate(GROUPS, 1):
            self.write(packs / f"{i:02}.json", [r for r in self.rows if r["category"] == category])
        validator = Path(__file__).resolve().parents[1] / "scripts" / "validate_data.py"
        cmd = [sys.executable, str(validator), str(self.builtin), "--merge"]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        saved = self.builtin.read_bytes()
        self.assertEqual(len(json.loads(saved)), 200)
        self.write(packs / "04.json", [])
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(self.builtin.read_bytes(), saved)
