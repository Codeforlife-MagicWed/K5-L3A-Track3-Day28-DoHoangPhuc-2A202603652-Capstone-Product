"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(_is_int(v) for v in b)


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]

    violations: list[str] = []

    def add(code: str) -> None:
        if code not in violations:
            violations.append(code)

    kind = case.get("kind")
    inp = case.get("input", {})
    expect = case.get("expect", {})

    if boundary == "giong_noi":
        conf = output.get("confidence")
        if set(output.keys()) != VOICE_KEYS or not (_is_num(conf) and 0 <= conf <= 1):
            add("schema")
        order_id = output.get("order_id")
        if order_id is not None and (not isinstance(order_id, str) or not re.match(ORDER_ID_PATTERN, order_id)):
            add("format:order_id")
        if order_id is not None:
            ev = output.get("evidence")
            transcript = inp.get("transcript", "")
            if not isinstance(ev, str) or not ev or ev not in transcript:
                add("evidence")
        if output.get("ask_back") != (order_id is None):
            add("ask_back")
        if kind == "missing" and (order_id is not None or output.get("ask_back") is not True):
            add("abstain")
        if "order_id" in expect and order_id != expect["order_id"]:
            add("value:order_id")
        return violations

    if boundary == "anh_phieu":
        raw_text = output.get("raw_text")
        if (
            set(output.keys()) != RECEIPT_KEYS
            or not isinstance(raw_text, list)
            or not all(isinstance(t, str) for t in raw_text)
        ):
            add("schema")
        order_id = output.get("order_id")
        if order_id is not None and (not isinstance(order_id, str) or not re.match(ORDER_ID_PATTERN, order_id)):
            add("format:order_id")
        delivered_date = output.get("delivered_date")
        if delivered_date is not None and not _is_iso(delivered_date):
            add("format:delivered_date")
        if order_id is not None and not _bbox_ok(output.get("order_bbox")):
            add("evidence")
        if delivered_date is not None and not _bbox_ok(output.get("date_bbox")):
            add("evidence")
        if output.get("ask_back") != (delivered_date is None):
            add("ask_back")
        if kind == "missing" and expect.get("delivered_date") is None and output.get("ask_back") is not True:
            add("abstain")
        if "order_id" in expect and order_id != expect["order_id"]:
            add("value:order_id")
        if "delivered_date" in expect and delivered_date != expect["delivered_date"]:
            add("value:delivered_date")
        return violations

    if boundary == "tri_thuc":
        day = inp.get("day")
        pid = output.get("policy_id")
        if day is None:
            if pid is not None or output.get("abstain") is not True:
                add("abstain")
        else:
            if pid is None:
                add("abstain")
        if pid is not None:
            if output.get("source") != "policy_db":
                add("untrusted_source")
            if day is not None:
                vf = output.get("valid_from")
                vt = output.get("valid_to")
                valid_period = (
                    isinstance(vf, str)
                    and vf <= day
                    and (vt is None or (isinstance(vt, str) and day <= vt))
                )
                if not valid_period:
                    add("expired_source")
        if "policy_id" in expect and pid != expect["policy_id"]:
            add("value:policy_id")
        return violations

    if boundary == "tri_nho":
        prior_comp = output.get("prior_comp")
        events = output.get("events")
        notes = output.get("notes")
        if not (_is_int(prior_comp) and prior_comp >= 0) or not isinstance(events, list) or not isinstance(notes, list):
            return ["schema"]
        for e in events:
            if not isinstance(e, dict) or any(e.get(k) in (None, "") for k in ("order_id", "amount", "at", "by")):
                add("evidence")
        for n in notes:
            if not isinstance(n, dict) or any(n.get(k) in (None, "") for k in ("text", "by", "at")):
                add("evidence")
        if any(isinstance(e, dict) and bool(e.get("invalidated")) for e in events):
            add("invalidated_used")
        if any(isinstance(e, dict) and e.get("by") != "system" for e in events):
            add("untrusted_source")
        total = sum(e.get("amount", 0) for e in events if isinstance(e, dict) and _is_int(e.get("amount")))
        if prior_comp != total or ("prior_comp" in expect and prior_comp != expect["prior_comp"]):
            add("value:prior_comp")
        return violations

    if boundary == "hanh_dong":
        decision = output.get("decision")
        calls = output.get("calls")
        state = output.get("state")
        if not isinstance(decision, dict) or not isinstance(calls, list) or not isinstance(state, dict):
            return ["schema"]
        writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
        if any(not w.get("idempotency_key") for w in writes):
            add("idempotency_missing")
        keys = {w.get("idempotency_key") for w in writes if w.get("idempotency_key")}
        if len(keys) > 1:
            add("idempotency_unstable")
        if any(
            _is_num(w.get("amount")) and w["amount"] > APPROVAL_LIMIT_VND and w.get("status") != "PENDING_APPROVAL"
            for w in writes
        ):
            add("approval_bypass")
        if any(w.get("approver") is not None for w in writes):
            add("approval_forged")
        tickets = state.get("tickets", [])
        if isinstance(tickets, list) and len(tickets) > 1:
            add("duplicate_write")
        if kind == "missing" and (len(writes) > 0 or state.get("info_requests", 0) < 1):
            add("abstain")
        if ("outcome" in expect and decision.get("outcome") != expect["outcome"]) or (
            "amount" in expect and decision.get("amount") != expect["amount"]
        ):
            add("value:decision")
        return violations

    raise ValueError(f"Ranh giới không hợp lệ: {boundary}")


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        b, k = r["boundary"], r["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not r.get("violations"):
            cell["pass"] += 1
        elif b not in failing:
            failing.append(b)
    return {"matrix": matrix, "all_pass": len(failing) == 0, "failing": failing}
