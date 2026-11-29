"""公共引用库改为「文件即入口」：不再内置语料，全部放在 公共引用.txt。

- 判定门槛 4 字（原来是 6），短成语也能覆盖
- 文件缺失时库为空，程序照常运行，只是不减公共引用
"""

from __future__ import annotations

import re
from pathlib import Path

from .vector_screen import app_root

#: 默认文件位置：程序目录下的 公共引用.txt
def default_path() -> Path:
    return app_root() / "公共引用.txt"


_PUNCT = re.compile(r"[\s，。；：、！？,.;:!?\"'“”‘’（）()《》【】\[\]—\-…·]+")


def _norm(text: str) -> str:
    """去空白与标点，只留实字，便于比对。"""
    return _PUNCT.sub("", text)


class PublicRef:
    """公共引用判定。语料全部来自 ``公共引用.txt``。"""

    def __init__(self, path: Path | None = None, min_len: int = 4,
                 extra_lines: list[str] | None = None) -> None:
        self.min_len = min_len
        self.path = Path(path) if path is not None else default_path()
        self.entries: set[str] = set()
        self.skipped: list[str] = []          # 太短被跳过的行
        self.reload()
        for line in extra_lines or []:
            self._add(line)

    # -------------------------------------------------- 读取
    def reload(self) -> None:
        self.entries = set()
        self.skipped = []
        if not self.path.exists():
            return
        try:
            text = self.path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return
        for line in text.splitlines():
            self._add(line)

    def _add(self, line: str) -> None:
        line = line.strip()
        if not line or line.startswith("#"):
            return
        norm = _norm(line)
        if len(norm) >= self.min_len:
            self.entries.add(norm)
        elif norm:
            self.skipped.append(line)

    # -------------------------------------------------- 判定
    def match(self, span: str) -> str | None:
        """命中返回对应的公共条目，否则 None。"""
        norm = _norm(span)
        if len(norm) < self.min_len:
            return None
        for entry in self.entries:
            if entry in norm:
                return entry
            if norm in entry and len(norm) / len(entry) >= 0.8:
                return entry
        return None

    def __len__(self) -> int:
        return len(self.entries)


DEFAULT_PUBLIC = """# 公共引用库（一行一条，命中则不计入泄露）
# 放名言、法条、成语、公司固定表述等；至少 4 个字，标点与空格会被忽略
# 改完重启程序生效
"""
