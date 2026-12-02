"""多锚点事实重合：表格被改写成散文时，靠数字/期限对齐发现泄露。"""

from __future__ import annotations

from .vector_screen import anchors, is_year


def _distinctive(values: set[str]) -> set[str]:
    """去掉像年份的 4 位数字（与 shared_anchors 同一口径）。"""
    return {v for v in values if not is_year(v)}


def find_anchor_docs(payload: str, docs: list[tuple[str, str]],
                     min_shared: int = 5) -> list[tuple[str, list[str]]]:
    """返回 [(文档名, 共享锚点)]，按共享数量降序。

    ``docs`` 是 ``(名称, 原文)`` 列表。阈值 5：三四个数字仍可能是巧合
    （同一批日期、同一档金额），五个以上才当作同一次抄写。
    """
    p = _distinctive(anchors(payload))
    if len(p) < min_shared:
        return []
    out: list[tuple[str, list[str]]] = []
    for name, text in docs:
        shared = p & _distinctive(anchors(text))
        if len(shared) >= min_shared:
            out.append((name, sorted(shared)))
    out.sort(key=lambda x: -len(x[1]))
    return out
