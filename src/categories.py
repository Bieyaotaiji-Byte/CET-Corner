"""Writing categories shared by the library, saved filters and editing tools."""

CATEGORY_PREFIXES = {
    "万能开头": "open", "图画图表": "desc", "正反观点": "contrast", "原因剖析": "cause",
    "举例与论证": "example", "影响与利弊": "impact", "建议与对策": "solution", "万能结尾": "end",
}
CATEGORIES = tuple(CATEGORY_PREFIXES)
LEVEL_QUOTAS = {"CET4": 12, "CET6": 13}

_OLD_LABELS = {
    "现象描述与图表": "图画图表", "对比论证": "正反观点", "原因分析": "原因剖析",
    "建议措施": "建议与对策", "结尾升华": "万能结尾",
}


def category_name(value):
    return _OLD_LABELS.get(value, value)
