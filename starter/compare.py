"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

from math import comb, isfinite


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    out = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for cid in before:
        if cid not in after:
            continue
        b, a = bool(before[cid]), bool(after[cid])
        if b and a:
            out["both_pass"] += 1
        elif not b and not a:
            out["both_fail"] += 1
        elif not b and a:
            out["fixed"] += 1
        else:
            out["broken"] += 1
    return out


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n = fixed + broken
    if n == 0:
        return 1.0
    k = min(fixed, broken)
    tail = sum(comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    b, a, f = sha_before.strip(), sha_after.strip(), frozen_sha.strip()
    return bool(f) and b == a == f


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    cb = before["case_pass_hat_k"]
    ca = after["case_pass_hat_k"]
    paired = paired_table(cb, ca)
    p_val = mcnemar_exact_p(paired["fixed"], paired["broken"])
    regressed = sorted(c for c in cb if c in ca and cb[c] and not ca[c])
    delta = round(after["pass_hat_k"] - before["pass_hat_k"], 4)
    cb_cost, ca_cost = before.get("cost_per_solved_vnd"), after.get("cost_per_solved_vnd")
    if isinstance(cb_cost, (int, float)) and isinstance(ca_cost, (int, float)) and isfinite(cb_cost) and isfinite(ca_cost):
        delta_cost = round(ca_cost - cb_cost, 4)
    else:
        delta_cost = None
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": round(p_val, 6),
        "delta_pass_hat_k": delta,
        "delta_cost_per_solved_vnd": delta_cost,
        "regressed_cases": regressed,
    }
