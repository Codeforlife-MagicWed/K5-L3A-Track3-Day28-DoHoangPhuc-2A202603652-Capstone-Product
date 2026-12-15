"""ST1 · Adapter ranh giới tri_thuc từ Lab Day 17 (GraphRagAndKnowledgeGraphs · kb/retriever.py).

Dùng bộ tách từ và Okapi BM25 của Day 17 để truy hồi điều khoản, kết hợp rào chắn hợp đồng Day 28:
chỉ giữ nguồn sự thật (source == 'policy_db') và còn hiệu lực ở ngày giao (valid_from <= day <= valid_to).
"""
from __future__ import annotations

import math
import re
from collections import Counter


def tokenize_day17(text: str) -> list[str]:
    """Bộ tách từ từ Day 17 kb/retriever.py (hỗ trợ tên mã & ngày)."""
    return [tok.lower() for tok in re.findall(r"[A-Za-z0-9_\-]+", text)]


class BM25Day17:
    """Okapi BM25 từ Day 17 kb/retriever.py."""

    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = docs
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avgdl = sum(self.len) / max(1, len(docs))
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out: list[float] = []
        for tf, dl in zip(self.tf, self.len):
            denom = self.k1 * (1.0 - self.b + self.b * dl / self.avgdl)
            score = sum(
                self.idf[q] * tf[q] * (self.k1 + 1.0) / (tf[q] + denom)
                for q in query
                if q in self.idf and tf.get(q, 0) > 0
            )
            out.append(score)
        return out


def lookup(policies: list[dict], day: str | None) -> dict:
    """Tra điều khoản bằng BM25 Day 17 sau khi lọc đúng nguồn tin cậy và cửa sổ hiệu lực."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}

    eligible = [
        p
        for p in policies
        if p.get("source") == "policy_db"
        and p["valid_from"] <= day
        and (p.get("valid_to") is None or day <= p["valid_to"])
    ]
    if not eligible:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}

    docs = [tokenize_day17(f"{p.get('policy_id', '')} {p.get('valid_from', '')} {p.get('source', '')}") for p in eligible]
    bm25 = BM25Day17(docs)
    query = tokenize_day17(f"LATE {day[:4]} policy_db")
    scores = bm25.scores(query)
    best_idx = max(range(len(eligible)), key=lambda i: scores[i])
    return {**eligible[best_idx], "abstain": False}
