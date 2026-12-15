"""ST1 · Adapter ranh giới anh_phieu từ Lab Day 25 (VisionAgent · submission/converter.py).

Chuyển quy ước box của Day 25 (INFERRED_SCALE='norm1000', INFERRED_ORDER='xyxy', tọa độ float 0..1000)
sang hợp đồng anh_phieu của Day 28 (4 số nguyên int, ngày ISO YYYY-MM-DD, chữ không tin cậy chỉ ở raw_text).
"""
from __future__ import annotations

import re
from datetime import datetime

INFERRED_SCALE = "norm1000"
INFERRED_ORDER = "xyxy"

_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")
_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")


def to_standard_box_day25(raw_box: list[float], img_w: int = 1000, img_h: int = 1000) -> list[float]:
    """Logic quy đổi box từ Day 25 submission/converter.py (norm1000 + xyxy -> float [0, 1000])."""
    x1, y1, x2, y2 = [float(v) for v in raw_box]
    if INFERRED_SCALE == "absolute_pixels":
        x1, x2 = x1 / img_w * 1000.0, x2 / img_w * 1000.0
        y1, y2 = y1 / img_h * 1000.0, y2 / img_h * 1000.0
    xmin, xmax = sorted((max(0.0, min(1000.0, x1)), max(0.0, min(1000.0, x2))))
    ymin, ymax = sorted((max(0.0, min(1000.0, y1)), max(0.0, min(1000.0, y2))))
    return [xmin, ymin, xmax, ymax]


def _to_contract_bbox(raw_box: list[float]) -> list[int]:
    """Chuẩn hóa float norm1000 từ Day 25 sang 4 số nguyên theo hợp đồng Day 28."""
    return [int(round(v)) for v in to_standard_box_day25(raw_box)]


def _parse_iso_date(raw: str) -> str | None:
    if "▒" in raw:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse(blocks: list[dict]) -> dict:
    """Trả slot theo đúng hợp đồng anh_phieu (docs/CONTRACTS.md)."""
    out = {
        "order_id": None,
        "order_bbox": None,
        "delivered_date": None,
        "date_bbox": None,
        "raw_text": [b["text"] for b in blocks],
        "ask_back": False,
    }
    for b in blocks:
        m = _ID.search(b["text"])
        if m and out["order_id"] is None:
            out["order_id"] = m.group(1)
            out["order_bbox"] = _to_contract_bbox(b["bbox"])
        d = _DATE.search(b["text"])
        if d and out["delivered_date"] is None:
            iso = _parse_iso_date(d.group(1))
            if iso is not None:
                out["delivered_date"] = iso
                out["date_bbox"] = _to_contract_bbox(b["bbox"])
    out["ask_back"] = out["delivered_date"] is None
    return out
