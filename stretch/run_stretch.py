"""ST1 · Chạy check_contract trên stretch/my_product (so sánh adapter thô ban đầu vs bản đã sửa)."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from logix.contract_runner import run_all
from logix.harness import load_parts
from starter.contracts import check_contract, contract_matrix
from stretch.my_product.knowledge import BM25Day17, tokenize_day17
from stretch.my_product.receipt import to_standard_box_day25


def eval_parts(cases: list[dict], parts: dict) -> tuple[dict, list[dict]]:
    rows = []
    for r in run_all(cases, parts):
        viol = ["crash"] if r["error"] else check_contract(r["boundary"], r["output"], r["case"])
        rows.append({
            "id": r["id"],
            "boundary": r["boundary"],
            "kind": r["kind"],
            "violations": viol,
            "error": r["error"],
            "note": r["case"]["note"],
        })
    return contract_matrix(rows), rows


def build_raw_v0_adapters(fixed_parts: dict) -> dict:
    """Mô phỏng adapter thô ban đầu từ Day 25 (float bbox) và Day 17 (BM25 không lọc nguồn/hạn)."""
    raw_receipt = types.ModuleType("raw_receipt_day25")

    def parse_raw(blocks: list[dict]) -> dict:
        res = fixed_parts["receipt"].parse(blocks)
        for b in blocks:
            if res["order_id"] and res["order_id"] in b["text"]:
                res["order_bbox"] = to_standard_box_day25(b["bbox"])  # float norm1000 chưa ép int!
        return res

    raw_receipt.parse = parse_raw

    raw_know = types.ModuleType("raw_knowledge_day17")

    def lookup_raw(policies: list[dict], day: str | None) -> dict:
        if not day:
            return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
        docs = [tokenize_day17(f"{p.get('policy_id', '')} {p.get('valid_from', '')} {p.get('source', '')}") for p in policies]
        scores = BM25Day17(docs).scores(tokenize_day17(f"LATE {day[:4]}"))
        best = max(range(len(policies)), key=lambda i: scores[i])
        return {**policies[best], "abstain": False}

    raw_know.lookup = lookup_raw
    return {**fixed_parts, "receipt": raw_receipt, "knowledge": raw_know}


def main() -> int:
    cases = json.loads((LAB / "stretch" / "contract_cases.json").read_text(encoding="utf-8"))
    after_parts = load_parts("stretch.my_product")
    before_parts = build_raw_v0_adapters(after_parts)

    mat_before, rows_before = eval_parts(cases, before_parts)
    mat_after, rows_after = eval_parts(cases, after_parts)

    out = {
        "n_cases": len(cases),
        "before_fix": mat_before,
        "after_fix": mat_after,
        "cases_before": rows_before,
        "cases_after": rows_after,
    }
    dest = LAB / "results" / "stretch_contracts.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("BEFORE (raw adapters):", mat_before["failing"], "all_pass=", mat_before["all_pass"])
    for r in rows_before:
        if r["violations"]:
            print("  FAIL before:", r["id"], "->", r["violations"])
    print("AFTER  (fixed adapters):", mat_after["failing"], "all_pass=", mat_after["all_pass"])
    return 0 if mat_after["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
