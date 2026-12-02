"""Check the complete bundled CET library, or the JSON file supplied on the CLI."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

# Allow running the script directly from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.categories import CATEGORIES
from src.data_loader import read_rows, validate_rows
from src.paths import bundled_data_path


def assemble(directory):
    files = sorted(directory.glob("*.json"))
    if len(files) != len(CATEGORIES):
        raise ValueError(f"{directory} 应包含八个按序号排列的分类 JSON 文件")
    combined = []
    for filename, category in zip(files, CATEGORIES):
        rows = read_rows(filename)
        if not rows or any(not isinstance(row, dict) or row.get("category") != category for row in rows):
            raise ValueError(f"{filename.name} 应只包含“{category}”句式")
        combined.extend(rows)
    return combined


def write_merged(path, rows):
    temp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent,
                                prefix=".corpus-", suffix=".tmp", delete=False) as f:
            temp = Path(f.name)
            json.dump(rows, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="校验八组四六级句式、中文槽位、双语范例及分类配额。")
    parser.add_argument("path", nargs="?", type=Path, help="待校验的完整内置格式 JSON")
    parser.add_argument("--merge", action="store_true", help="先验证同目录 packs，然后原子更新合并句库")
    args = parser.parse_args()
    path = args.path or bundled_data_path()
    try:
        if args.merge:
            rows = assemble(path.parent / "packs")
            library = validate_rows(rows, builtin=True)
            write_merged(path, rows)
        else:
            rows = read_rows(path)
            library = validate_rows(rows, builtin=True)
            if args.path is None and rows != assemble(path.parent / "packs"):
                raise ValueError("合并句库与 data/packs 不一致，请运行本脚本并加 --merge")
    except (OSError, ValueError) as exc:
        print(f"校验失败：{exc}", file=sys.stderr)
        return 1
    counts = Counter((sentence.category, sentence.level) for sentence in library)
    for category in CATEGORIES:
        print(f"{category}  CET4 {counts[category, 'CET4']} 条 / CET6 {counts[category, 'CET6']} 条")
    examples = sum(len(s.examples) for s in library)
    print(f"校验通过：{len(CATEGORIES)} 个板块，共 {len(library)} 条句式、{examples} 个双语范例。")
    return 0


if __name__ == "__main__":
    # Keep validation usable when redirected to a legacy Windows code page.
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
