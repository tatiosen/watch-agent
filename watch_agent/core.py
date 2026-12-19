"""Local catalog and explicitly scoped, editable preference memory."""
import json
import sqlite3
from pathlib import Path


class Store:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY, group_id TEXT NOT NULL, user_id TEXT NOT NULL,
            kind TEXT NOT NULL, content TEXT NOT NULL,
            UNIQUE(group_id, user_id, kind, content))""")
        self.db.commit()

    def add(self, group_id: str, user_id: str, kind: str, content: str) -> str:
        if kind not in {"like", "dislike", "dealbreaker", "watched"}:
            raise ValueError("Invalid memory kind")
        if not content.strip() or not user_id.strip():
            raise ValueError("User and content must not be empty")
        self.db.execute("INSERT OR IGNORE INTO memories (group_id,user_id,kind,content) VALUES (?,?,?,?)",
                        (group_id, user_id, kind, content.strip()))
        self.db.commit()
        return "Saved."

    def list(self, group_id: str, user_id: str | None = None) -> list[dict]:
        sql = "SELECT id,user_id,kind,content FROM memories WHERE group_id=?"
        args = [group_id]
        if user_id is not None:
            sql += " AND user_id=?"
            args.append(user_id)
        rows = self.db.execute(sql + " ORDER BY id", args).fetchall()
        return [dict(zip(("id", "user_id", "kind", "content"), row)) for row in rows]

    def delete(self, group_id: str, user_id: str, memory_id: int) -> bool:
        cur = self.db.execute("DELETE FROM memories WHERE group_id=? AND user_id=? AND id=?",
                              (group_id, user_id, memory_id))
        self.db.commit()
        return cur.rowcount > 0


class Catalog:
    def __init__(self, path: Path):
          self.titles = json.loads(path.read_text(encoding="utf-8"))

    def search(self, query: str = "", kind: str = "any", max_minutes: int = 0,
               min_rating: float = 0) -> list[dict]:
        if kind not in {"any", "movie", "series"}:
            raise ValueError("kind must be any, movie, or series")
        if max_minutes < 0 or not 0 <= min_rating <= 10:
            raise ValueError("Invalid time or rating filter")
        words = query.casefold().split()
        result = []
        for item in self.titles:
            if kind != "any" and item["kind"] != kind:
                continue
            minutes = item.get("runtime_minutes")
            rating = item.get("rating")
            if max_minutes and (minutes is None or minutes > max_minutes):
                continue
            if min_rating and (rating is None or rating < min_rating):
                continue
            haystack = " ".join([item["title"], item["description"], *item["tags"]]).casefold()
            if words and not any(word in haystack for word in words):
                continue
            result.append(item)
        return result
