"""Load offline sentence libraries and select from the active study filters."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from . import is_nonempty_text
from .categories import CATEGORIES, CATEGORY_PREFIXES, LEVEL_QUOTAS, category_name
from .config import Config
from .paths import bundled_data_path, user_data_dir


_SLOT = re.compile(r"\[([^\[\]\r\n]+)\]")
_HAN = re.compile(r"[\u3400-\u9fff]")
_POSITIONS = {"opening", "body", "ending"}


@dataclass(frozen=True)
class Example:
    topic: str
    en: str
    zh: str


@dataclass(frozen=True)
class Sentence:
    id: str
    level: str
    category: str
    en: str
    zh: str
    template: str
    tip: str
    topics: Sequence[str]
    highlights: Sequence[str]
    position: str = ""
    score: int = 4
    pattern_name: str = ""
    template_zh: str = ""
    examples: Sequence[Example] = ()

    def __post_init__(self):
        # Old nine-field constructors and personal libraries remain usable.
        if not self.position:
            placement = {"万能开头": "opening", "图画图表": "opening", "万能结尾": "ending"}
            object.__setattr__(self, "position", placement.get(category_name(self.category), "body"))
        if not self.pattern_name:
            object.__setattr__(self, "pattern_name", "自定义句式")
        if not self.template_zh:
            object.__setattr__(self, "template_zh", "例句译文参考 · " + self.zh)
        if not self.examples:
            topic = self.topics[0] if self.topics else "原句"
            object.__setattr__(self, "examples", (Example(topic, self.en, self.zh),))


def _read_examples(rows, number):
    if not isinstance(rows, list):
        raise ValueError(f"第 {number} 条的 examples 必须是范例数组")
    examples = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not all(is_nonempty_text(row.get(k)) for k in ("topic", "en", "zh")):
            raise ValueError(f"第 {number} 条范例 {i} 缺少有效的话题、英文或译文")
        examples.append(Example(row["topic"], row["en"], row["zh"]))
    return examples


def _fits_skeleton(fixed, text):
    """Match the fixed pieces in order, leaving a nonempty fill for each slot."""
    if not text.startswith(fixed[0]) or not text.endswith(fixed[-1]):
        return False
    cursor = len(fixed[0])
    for phrase in fixed[1:-1]:
        start = text.find(phrase, cursor + 1)
        if start < 0:
            return False
        cursor = start + len(phrase)
    return cursor < len(text) - len(fixed[-1])


def _sentence(row: object, number: int, builtin: bool) -> Sentence:
    if not isinstance(row, dict):
        raise ValueError(f"第 {number} 条必须是 JSON 对象")
    fields = {}
    for name in ("id", "level", "category", "en", "zh", "template", "tip"):
        value = row.get(name)
        if not is_nonempty_text(value):
            raise ValueError(f"第 {number} 条的 {name} 必须是非空文本")
        fields[name] = value
    for name in ("topics", "highlights"):
        value = row.get(name)
        if not isinstance(value, list) or not value or not all(
            is_nonempty_text(item) for item in value
        ):
            raise ValueError(f"第 {number} 条的 {name} 必须是非空文本数组")
        fields[name] = tuple(value)
    for phrase in fields["highlights"]:
        if phrase not in fields["en"]:
            raise ValueError(f"第 {number} 条的高亮短语与英文原文不符：{phrase}")
    if not builtin:
        fields["category"] = category_name(fields["category"])
    for name in ("position", "pattern_name", "template_zh"):
        if builtin or name in row:
            value = row.get(name)
            if not is_nonempty_text(value) or (name == "position" and value not in _POSITIONS):
                raise ValueError(f"第 {number} 条的 {name} 格式不正确")
            fields[name] = value
    if builtin or "score" in row:
        score = row.get("score")
        if type(score) is not int or score not in (4, 5):
            raise ValueError(f"第 {number} 条的 score 必须是整数 4 或 5")
        fields["score"] = score
    examples = _read_examples(row.get("examples", []), number)
    primary = (fields["en"], fields["zh"])
    if builtin:
        if len(examples) < 2 or len({e.topic for e in examples}) != len(examples):
            raise ValueError(f"第 {number} 条需要至少两个不同话题的原创范例")
        if (examples[0].en, examples[0].zh) != primary:
            raise ValueError(f"第 {number} 条的第一则范例须与 en、zh 一致")
        template = fields["template"]
        slots = _SLOT.findall(template)
        remainder = _SLOT.sub("", template)
        if not slots or any(not _HAN.search(s) for s in slots) or "[" in remainder or "]" in remainder:
            raise ValueError(f"第 {number} 条的 template 需要成对的中文描述槽位")
        if set(slots) != set(_SLOT.findall(fields["template_zh"])):
            raise ValueError(f"第 {number} 条的中英骨架需要对应的槽位名称")
        fixed = _SLOT.split(template)[::2]
        if any(not _fits_skeleton(fixed, e.en) for e in examples):
            raise ValueError(f"第 {number} 条的范例未按完整骨架填入槽位")
        for phrase in fields["highlights"]:
            if phrase not in template or any(phrase not in e.en for e in examples):
                raise ValueError(f"第 {number} 条的骨架或范例缺少共同的高亮短语：{phrase}")
    elif examples and (examples[0].en, examples[0].zh) != primary:
        # A custom file may list only additional applications. Keep its original
        # example available without displaying it twice.
        original = next((e for e in examples if (e.en, e.zh) == primary), None)
        if original:
            examples.remove(original)
        examples.insert(0, original or Example(fields["topics"][0], *primary))
    fields["examples"] = tuple(examples)
    return Sentence(**fields)


def read_rows(path: Path) -> list:
    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("文件不是有效的 UTF-8 JSON") from exc
    if not isinstance(rows, list):
        raise ValueError("句库顶层必须是 JSON 数组")
    return rows


def validate_rows(rows: list, *, builtin: bool) -> list[Sentence]:
    sentences = []
    ids = set()
    for number, row in enumerate(rows, start=1):
        sentence = _sentence(row, number, builtin)
        if sentence.id in ids:
            raise ValueError(f"第 {number} 条的 id 重复：{sentence.id}")
        if builtin:
            if sentence.level not in LEVEL_QUOTAS or sentence.category not in CATEGORY_PREFIXES:
                raise ValueError(f"第 {number} 条的等级或分类不在内置范围内")
            prefix = f"{sentence.level.lower()}-{CATEGORY_PREFIXES[sentence.category]}-"
            if not re.fullmatch(prefix + r"[0-9]{3}", sentence.id) or sentence.id.endswith("-000"):
                raise ValueError(f"第 {number} 条的 id 应使用 {prefix} 加三位正整数")
        ids.add(sentence.id)
        sentences.append(sentence)
    if builtin:
        counts = Counter((s.level, s.category) for s in sentences)
        for level, quota in LEVEL_QUOTAS.items():
            for category in CATEGORIES:
                count = counts[level, category]
                if count != quota:
                    raise ValueError(f"{level} · {category} 应有 {quota} 条，实际 {count} 条")
        skeletons, applications = {}, {}
        for sentence in sentences:
            skeleton = " ".join(_SLOT.sub("[]", sentence.template).casefold().split())
            if skeleton in skeletons:
                raise ValueError(f"{sentence.id} 与 {skeletons[skeleton]} 的句式骨架重复")
            skeletons[skeleton] = sentence.id
            for example in sentence.examples:
                key = " ".join(example.en.casefold().split())
                if key in applications:
                    raise ValueError(f"{sentence.id} 与 {applications[key]} 共享重复的英文范例")
                applications[key] = sentence.id
    return sentences


def read_library(path: Path, *, builtin: bool) -> list[Sentence]:
    return validate_rows(read_rows(path), builtin=builtin)


def load_sentences(
    builtin_path: Path | None = None, custom_path: Path | None = None,
) -> tuple[list[Sentence], list[str]]:
    builtin_path = Path(builtin_path) if builtin_path is not None else bundled_data_path()
    custom_path = Path(custom_path) if custom_path is not None else user_data_dir() / "custom_sentences.json"
    sentences = {}
    warnings = []
    for path, builtin in ((builtin_path, True), (custom_path, False)):
        try:
            library = read_library(path, builtin=builtin)
        except FileNotFoundError:
            if builtin:
                warnings.append(f"找不到内置句库：{path.name}")
        except (OSError, ValueError) as exc:
            kind = "内置" if builtin else "自定义"
            warnings.append(f"{kind}句库未载入（{path.name}）：{exc}")
        else:
            sentences.update((sentence.id, sentence) for sentence in library)
    return list(sentences.values()), warnings


def _candidates(sentences: Sequence[Sentence], config: Config) -> tuple[list[Sentence], str]:
    pool = [
        s for s in sentences
        if (config.level is None or config.level == s.level)
        and (config.category is None or category_name(config.category) == category_name(s.category))
    ]
    if not pool:
        return [], "当前筛选范围内没有句子。" if sentences else "句库为空，请检查句库后重新加载。"
    messages = []
    if config.favorites_only:
        favorite_ids = set(config.favorites)
        favorite_pool = [s for s in pool if s.id in favorite_ids]
        if favorite_pool:
            pool = favorite_pool
        else:
            messages.append("当前筛选下没有收藏，暂时显示该范围内的句子。")
    mastered = set(config.mastered)
    unmastered = [s for s in pool if s.id not in mastered]
    if not unmastered:
        messages.append("当前范围内的句子已全部掌握，进入复习。")
    return unmastered or pool, "".join(messages)


def select_daily(
    sentences: Sequence[Sentence], config: Config, day: date | str,
) -> tuple[Sentence | None, str]:
    pool, warning = _candidates(sentences, config)
    if not pool:
        return None, warning
    # A stable shuffle interleaves categories. The calendar ordinal advances one
    # slot per local date, including across leap days and year boundaries.
    pool.sort(key=lambda s: sha256(s.id.encode("utf-8")).digest())
    calendar_day = date.fromisoformat(day) if isinstance(day, str) else day
    return pool[calendar_day.toordinal() % len(pool)], warning


def select_next(
    sentences: Sequence[Sentence], config: Config, current_id: str | None,
) -> tuple[Sentence | None, str]:
    pool, warning = _candidates(sentences, config)
    if not pool:
        return None, warning
    if len(pool) > 1:
        pool = [s for s in pool if s.id != current_id]
    last_seen = {sid: index for index, sid in enumerate(config.recent)}
    return min(pool, key=lambda s: (last_seen.get(s.id, -1), s.id)), warning
