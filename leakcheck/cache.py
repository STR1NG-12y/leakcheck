"""解析缓存：同一份文件重复建索引时，直接复用上次解析出的正文。

慢的不是"建索引"本身，是**解析**——尤其是图片 OCR（单张 3~5 秒）。
缓存键用文件内容哈希，文件一改哈希就变，不存在"读到旧内容"的问题。
"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
from pathlib import Path

#: 解析逻辑变了就加一，旧缓存自动失效
CACHE_VERSION = "1"


def digest_of(path: Path) -> str | None:
    """文件内容 sha1；读不了就返回 None（调用方跳过缓存）。"""
    try:
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


class ParseCache:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.hits = 0
        self.misses = 0
        self._lock = threading.Lock()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.db = sqlite3.connect(str(self.path), timeout=5, check_same_thread=False)
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS parsed ("
                "  digest TEXT PRIMARY KEY,"
                "  version TEXT,"
                "  name TEXT,"
                "  chars INTEGER,"
                "  text TEXT)"
            )
            self.db.commit()
        except Exception:                       # noqa: BLE001
            self.db = None

    def get(self, digest: str | None) -> str | None:
        if not digest or self.db is None:
            return None
        try:
            with self._lock:
                row = self.db.execute(
                    "SELECT text FROM parsed WHERE digest=? AND version=?",
                    (digest, CACHE_VERSION)).fetchone()
        except Exception:                       # noqa: BLE001
            return None
        if row is None:
            self.misses += 1
            return None
        self.hits += 1
        return row[0]

    def put(self, digest: str | None, name: str, text: str) -> None:
        if not digest or self.db is None or not text:
            return
        try:
            with self._lock:
                self.db.execute(
                    "INSERT OR REPLACE INTO parsed(digest, version, name, chars, text)"
                    " VALUES(?,?,?,?,?)",
                    (digest, CACHE_VERSION, name, len(text), text))
                self.db.commit()
        except Exception:                       # noqa: BLE001
            pass

    def size_kb(self) -> float:
        try:
            return self.path.stat().st_size / 1024
        except OSError:
            return 0.0

    def close(self) -> None:
        try:
            if self.db is not None:
                self.db.close()
        except Exception:                       # noqa: BLE001
            pass
