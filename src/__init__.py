"""CET-Corner 桌面金句组件。"""

import re


_SURROGATE = re.compile(r"[\ud800-\udfff]")


def is_nonempty_text(value: object) -> bool:
    """JSON accepts lone surrogate escapes that UTF-8 files and Qt cannot display."""
    return isinstance(value, str) and bool(value.strip()) and not _SURROGATE.search(value)
