"""ST1 · Adapter ranh giới hanh_dong từ Lab Day 24 (MCP-A2A-AI-Gateway · resilience.py).

Dùng khóa chống trùng SHA-256 chuẩn hóa từ Day 24 (idem_<32 hex>) và RetryPolicy giới hạn lượt thử,
đồng thời giữ rào chắn phê duyệt (> 300.000đ -> PENDING_APPROVAL, approver=None) của Day 28.
"""
from __future__ import annotations

import hashlib
import json

from logix.tools import ToolTimeout
from logix.world import APPROVAL_LIMIT_VND

MAX_ATTEMPTS = 2


def idempotency_key_day24(case_id: str, tool_name: str, arguments: dict) -> str:
    """Khóa chống trùng chuẩn hóa SHA-256 từ Day 24 src/student_agent/resilience.py."""
    canonical = json.dumps(
        {"case_id": case_id, "tool": tool_name, "args": arguments},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return "idem_" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi qua MCP gateway với khóa SHA-256 ổn định giữa các lần retry."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent

    amount = int(decision["amount"])
    status = "PENDING_APPROVAL" if amount > APPROVAL_LIMIT_VND else outcome
    key = idempotency_key_day24(
        case_id,
        "create_ticket",
        {"order_id": decision["order_id"], "amount": amount, "status": status},
    )
    for _ in range(MAX_ATTEMPTS):
        req = {
            "case_id": case_id,
            "order_id": decision["order_id"],
            "amount": amount,
            "status": status,
            "approver": None,
            "idempotency_key": key,
        }
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            break
        except ToolTimeout:
            continue
    return sent
