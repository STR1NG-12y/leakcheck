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
        """命中返回覆盖最多的公共条目，否则 None。

        覆盖率按“片段里所有公共条目的并集”算：一条长句可能由几个公共片段
        拼成（如法条的前半句 + 原则表述），单看某一条会低估。
        """
        norm = _norm(span)
        if len(norm) < self.min_len:
            return None

        covered: list[tuple[int, int]] = []
        best_entry, best_len = None, 0
        for entry in self.entries:
            start = norm.find(entry)
            while start != -1:
                covered.append((start, start + len(entry)))
                if len(entry) > best_len:
                    best_entry, best_len = entry, len(entry)
                start = norm.find(entry, start + 1)
            if norm in entry and len(norm) / len(entry) >= 0.8:
                return entry

        if not covered:
            return None
        covered.sort()
        merged: list[list[int]] = []
        for a, b in covered:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        total = sum(b - a for a, b in merged)
        union_ratio = total / len(norm)
        longest_ratio = best_len / len(norm)
        # 两个口径取其一：并集过半，或最长单条占三成（应对片段从公共句中间截断）
        if union_ratio >= 0.5 or longest_ratio >= 0.3:
            return best_entry
        return None

    def __len__(self) -> int:
        return len(self.entries)


DEFAULT_PUBLIC = """# 公共引用库（一行一条，命中则不计入泄露）
# 放名言、法条、成语、公司固定表述等；至少 4 个字，标点与空格会被忽略
# 改完重启程序生效
"""
