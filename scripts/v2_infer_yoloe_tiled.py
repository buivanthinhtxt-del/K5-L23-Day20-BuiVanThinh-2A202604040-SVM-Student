# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Stage 1A (GPU): Multi-scale + 2x2 Tiled SAHI-style YOLOE-26n-seg inference for traffic_sign, traffic_light, crosswalk."""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLOE

CLIPS = ["clip_086", "clip_083", "clip_152", "clip_158", "clip_224", "clip_226", "clip_349"]
WEIGHTS = Path(r"D:\07-Competitions-Hackathons\vinai20k\yoloe-26n-seg.pt")
PROMPTS = ["traffic light", "traffic sign", "crosswalk zebra crossing"]
CLS_MAP = {0: "traffic_light", 1: "traffic_sign", 2: "crosswalk"}

# 2x2 overlapping tiles for 1280x720 (catches small/distant signs & lights)
TILES = [
    (0, 0, 720, 420),
    (560, 0, 1280, 420),
    (0, 300, 720, 720),
    (560, 300, 1280, 720),
]


def iou_xyxy(a: list[float], b: list[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def class_nms(dets: list[dict], iou_thr: float = 0.50) -> list[dict]:
    out: list[dict] = []
    by_cls: dict[str, list[dict]] = {}
    for d in dets:
        by_cls.setdefault(d["label"], []).append(d)
    for label, group in by_cls.items():
        group.sort(key=lambda x: x["conf"], reverse=True)
        kept: list[dict] = []
        for cand in group:
            if all(iou_xyxy(cand["box"], k["box"]) < iou_thr for k in kept):
                kept.append(cand)
        out.extend(kept)
    return out


def main() -> int:
    cache_dir = Path("workspace/cache/yoloe_tiled")
    cache_dir.mkdir(parents=True, exist_ok=True)
    model = YOLOE(str(WEIGHTS))
    model.to("cuda:0")
    model.set_classes(PROMPTS, model.get_text_pe(PROMPTS))

    for cid in CLIPS:
        out_json = cache_dir / f"{cid}.json"
        if out_json.is_file():
            print(f"[CACHE HIT] {cid}", flush=True)
            continue
        frames = sorted((Path("workspace/day20_team_dataset_A048/frames") / cid).glob("frame_*.jpg"))
        clip_data: dict[str, list[dict]] = {}
        total_dets = 0

        for fidx, img_path in enumerate(frames):
            img = cv2.imread(str(img_path))
            dets: list[dict] = []

            # Full-frame inference at high res
            res_full = model.predict(img, imgsz=1280, conf=0.18, device="0", verbose=False)[0]
            if res_full.boxes is not None:
                masks_xy = res_full.masks.xy if res_full.masks is not None else [None] * len(res_full.boxes)
                for i, (c, cf, bx) in enumerate(zip(
                    res_full.boxes.cls.int().cpu().tolist(),
                    res_full.boxes.conf.float().cpu().tolist(),
                    res_full.boxes.xyxy.cpu().tolist(),
                )):
                    lbl = CLS_MAP.get(int(c))
                    if not lbl:
                        continue
                    item = {"label": lbl, "conf": round(float(cf), 4), "box": [round(v, 2) for v in bx], "src": "yoloe_full"}
                    if lbl == "crosswalk" and masks_xy[i] is not None and len(masks_xy[i]) >= 3:
                        step = max(1, len(masks_xy[i]) // 12)
                        item["poly"] = [[round(float(x), 1), round(float(y), 1)] for x, y in masks_xy[i][::step][:12]]
                    dets.append(item)

            # 2x2 tiled inference for small traffic_sign & traffic_light
            for tx1, ty1, tx2, ty2 in TILES:
                crop = img[ty1:ty2, tx1:tx2]
                res_t = model.predict(crop, imgsz=736, conf=0.20, device="0", verbose=False)[0]
                if res_t.boxes is None:
                    continue
                for c, cf, bx in zip(
                    res_t.boxes.cls.int().cpu().tolist(),
                    res_t.boxes.conf.float().cpu().tolist(),
                    res_t.boxes.xyxy.cpu().tolist(),
                ):
                    lbl = CLS_MAP.get(int(c))
                    if lbl not in ("traffic_light", "traffic_sign"):
                        continue
                    gbox = [bx[0] + tx1, bx[1] + ty1, bx[2] + tx1, bx[3] + ty1]
                    # Filter tiny noise (< 8x8 px per guideline R-TRK-03)
                    if (gbox[2] - gbox[0]) < 8 or (gbox[3] - gbox[1]) < 8:
                        continue
                    dets.append({"label": lbl, "conf": round(float(cf), 4), "box": [round(v, 2) for v in gbox], "src": "yoloe_tile"})

            merged = class_nms(dets, iou_thr=0.50)
            clip_data[str(fidx)] = merged
            total_dets += len(merged)

        out_json.write_text(json.dumps({"clip_id": cid, "frames": clip_data}, indent=1), encoding="utf-8")
        print(f"[YOLOE-TILED] {cid}: {len(frames)} frames, {total_dets} detections", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
