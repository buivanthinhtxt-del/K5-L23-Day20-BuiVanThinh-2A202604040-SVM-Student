# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Stage 1B (CPU): SegFormer-Lane-Marking + SegFormer-b2-Cityscapes for lane, road_curb, and second-opinion sign/light."""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import SegformerForSemanticSegmentation, SegformerImageProcessor

CLIPS = ["clip_086", "clip_083", "clip_152", "clip_158", "clip_224", "clip_226", "clip_349"]
W, H = 1280, 720


def fit_polyline_from_mask(mask: np.ndarray, n_pts: int = 6) -> list[list[float]]:
    ys, xs = np.where(mask > 0)
    if len(ys) < 25:
        return []
    y_min, y_max = int(ys.min()), int(ys.max())
    if (y_max - y_min) < 40:
        return []
    edges = np.linspace(y_max, y_min, n_pts)
    pts: list[list[float]] = []
    band = max(6.0, (y_max - y_min) / (n_pts * 1.5))
    for yt in edges:
        sel = np.abs(ys - yt) <= band
        if np.any(sel):
            pts.append([round(float(np.median(xs[sel])), 1), round(float(yt), 1)])
    return pts if len(pts) >= 3 else []


def infer_lane_attrs(img_bgr: np.ndarray, comp_mask: np.ndarray, pts: list[list[float]]) -> dict[str, str]:
    x_bottom = pts[0][0]
    dx = x_bottom - (W / 2.0)
    if -300 <= dx < 0:
        pos = "L1"
    elif 0 <= dx <= 300:
        pos = "R1"
    elif dx < -300:
        pos = "L2"
    elif dx > 300:
        pos = "R2"
    else:
        pos = "other"

    ys, xs = np.where(comp_mask > 0)
    y_span = max(1, int(ys.max()) - int(ys.min()) + 1)
    y_cov = len(np.unique(ys)) / y_span
    style = "solid" if y_cov >= 0.72 else "dashed"

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    vals = hsv[ys, xs]
    yellow_ratio = float(np.mean((vals[:, 0] >= 14) & (vals[:, 0] <= 38) & (vals[:, 1] >= 65)))
    color = "yellow" if yellow_ratio >= 0.30 else "white"
    return {"position": pos, "style": style, "color": color, "kind": "single"}


def extract_lanes(img_bgr: np.ndarray, lane_mask: np.ndarray) -> list[dict]:
    m = lane_mask.copy()
    m[:275, :] = 0
    m[695:, :] = 0
    num, labels, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    out: list[dict] = []
    for k in range(1, num):
        area = int(stats[k, cv2.CC_STAT_AREA])
        bh = int(stats[k, cv2.CC_STAT_HEIGHT])
        if area < 300 or bh < 45:
            continue
        comp = (labels == k).astype(np.uint8)
        pts = fit_polyline_from_mask(comp, n_pts=6)
        if not pts:
            continue
        attrs = infer_lane_attrs(img_bgr, comp, pts)
        out.append({"label": "lane", "points": pts, "attrs": attrs, "area": area})
    return out


def extract_curbs(city_mask: np.ndarray) -> list[dict]:
    road = (city_mask == 0).astype(np.uint8)
    side = ((city_mask == 1) | (city_mask == 9)).astype(np.uint8)
    if np.sum(road) < 5000 or np.sum(side) < 2000:
        return []
    dil_road = cv2.dilate(road, np.ones((7, 7), np.uint8), iterations=1)
    boundary = (dil_road & side).astype(np.uint8)
    boundary[:300, :] = 0
    boundary[695:, :] = 0

    out: list[dict] = []
    for side_name, x1, x2 in (("left", 0, W // 2), ("right", W // 2, W)):
        sub = np.zeros_like(boundary)
        sub[:, x1:x2] = boundary[:, x1:x2]
        if int(np.sum(sub)) < 120:
            continue
        pts = fit_polyline_from_mask(sub, n_pts=6)
        if pts:
            out.append({"label": "road_curb", "points": pts, "side": side_name})
    return out


def extract_city_boxes(city_mask: np.ndarray) -> list[dict]:
    out: list[dict] = []
    for cls_id, lbl in ((6, "traffic_light"), (7, "traffic_sign")):
        m = (city_mask == cls_id).astype(np.uint8)
        num, _, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        for k in range(1, num):
            x, y, w, h, area = [int(v) for v in stats[k]]
            if w < 8 or h < 8 or area < 64:
                continue
            out.append({"label": lbl, "conf": 0.45, "box": [float(x), float(y), float(x + w), float(y + h)], "src": "segformer_city"})
    return out


def main() -> int:
    cache_dir = Path("workspace/cache/segformer")
    cache_dir.mkdir(parents=True, exist_ok=True)
    proc = SegformerImageProcessor(size={"height": 384, "width": 640})
    m_lane = SegformerForSemanticSegmentation.from_pretrained("8bits-ai/SegFormer-Lane-Marking", local_files_only=True).eval()
    m_city = SegformerForSemanticSegmentation.from_pretrained("nvidia/segformer-b2-finetuned-cityscapes-1024-1024", local_files_only=True).eval()

    key_indices = sorted(set(list(range(0, 50, 2)) + [49]))

    for cid in CLIPS:
        out_json = cache_dir / f"{cid}.json"
        if out_json.is_file():
            print(f"[CACHE HIT] {cid}", flush=True)
            continue
        frames = sorted((Path("workspace/day20_team_dataset_A048/frames") / cid).glob("frame_*.jpg"))
        clip_res: dict[str, dict] = {}

        # Process keyframes in batches of 4 on CPU
        for bstart in range(0, len(key_indices), 4):
            batch_idx = key_indices[bstart:bstart + 4]
            pil_imgs = [Image.open(frames[i]) for i in batch_idx]
            bgr_imgs = [cv2.imread(str(frames[i])) for i in batch_idx]
            inp = proc(images=pil_imgs, return_tensors="pt")
            with torch.inference_mode():
                l_logits = m_lane(**inp).logits
                c_logits = m_city(**inp).logits
                l_masks = torch.nn.functional.interpolate(l_logits, size=(H, W), mode="nearest").argmax(dim=1).cpu().numpy()
                c_masks = torch.nn.functional.interpolate(c_logits, size=(H, W), mode="nearest").argmax(dim=1).cpu().numpy()

            for k, fidx in enumerate(batch_idx):
                lanes = extract_lanes(bgr_imgs[k], (l_masks[k] == 1).astype(np.uint8))
                curbs = extract_curbs(c_masks[k])
                cboxes = extract_city_boxes(c_masks[k])
                clip_res[str(fidx)] = {"lanes": lanes, "curbs": curbs, "boxes": cboxes}

        out_json.write_text(json.dumps({"clip_id": cid, "frames": clip_res}, indent=1), encoding="utf-8")
        n_l = sum(len(v["lanes"]) for v in clip_res.values())
        n_c = sum(len(v["curbs"]) for v in clip_res.values())
        n_b = sum(len(v["boxes"]) for v in clip_res.values())
        print(f"[SEGFORMER] {cid}: {len(key_indices)} keyframes | lanes={n_l} | curbs={n_c} | boxes={n_b}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
