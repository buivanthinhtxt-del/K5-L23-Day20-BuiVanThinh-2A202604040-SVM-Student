# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Audit motion, static ratio, duplicate ratio, and quality score for all 7 MP4 clips in data/clips/."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import cv2
import numpy as np

CLIPS = ["clip_086", "clip_083", "clip_152", "clip_158", "clip_224", "clip_226", "clip_349"]


def audit_clip(mp4_path: Path) -> dict:
    cap = cv2.VideoCapture(str(mp4_path))
    frames: list[np.ndarray] = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()

    if len(frames) < 2:
        return {"clip_id": mp4_path.stem, "frames": len(frames), "decision": "FAILED"}

    # Global background motion: use top-half / border-strip median absolute diff + optical flow magnitude
    # (separates camera ego-motion from foreground vehicles at bottom-center)
    small_grays = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (320, 180)) for f in frames]
    bg_diffs: list[float] = []
    full_diffs: list[float] = []
    flow_mags: list[float] = []
    lap_vars: list[float] = []

    for i, g in enumerate(small_grays):
        lap_vars.append(float(cv2.Laplacian(g, cv2.CV_64F).var()))
        if i == 0:
            continue
        prev = small_grays[i - 1]
        diff = np.abs(g.astype(np.float32) - prev.astype(np.float32))
        # Upper 45% + outer 15% columns reflect static buildings/trees/sky -> camera ego-motion proxy
        bg_region = np.concatenate([diff[:80, :].ravel(), diff[80:, :48].ravel(), diff[80:, -48:].ravel()])
        bg_diffs.append(float(np.median(bg_region)))
        full_diffs.append(float(np.mean(diff)))
        # Sparse/dense flow median on background
        flow = cv2.calcOpticalFlowFarneback(prev[:100, :], g[:100, :], None, 0.5, 2, 11, 2, 5, 1.1, 0)
        mag = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
        flow_mags.append(float(np.median(mag)))

    # Static frame: background optical flow median < 0.35 px AND background median diff < 1.8
    static_flags = [(fm < 0.35 and bd < 1.8) for fm, bd in zip(flow_mags, bg_diffs)]
    static_ratio = sum(static_flags) / len(static_flags)
    dup_flags = [fd < 2.2 for fd in full_diffs]
    dup_ratio = sum(dup_flags) / len(dup_flags)
    avg_flow = float(np.mean(flow_mags))
    avg_full_diff = float(np.mean(full_diffs))
    sharpness = float(np.mean(lap_vars))

    # Internal 100-pt quality heuristic
    cam_score = min(25.0, max(0.0, (1.0 - static_ratio) * 25.0))
    img_score = min(10.0, sharpness / 60.0)
    is_overlap = mp4_path.stem == "clip_086"
    decision = "KEEP (OVERLAP)" if is_overlap else ("REPLACE_CANDIDATE" if static_ratio > 0.60 else "KEEP")

    return {
        "clip_id": mp4_path.stem,
        "frames": len(frames),
        "width": frames[0].shape[1],
        "height": frames[0].shape[0],
        "static_ratio": round(static_ratio, 3),
        "duplicate_ratio": round(dup_ratio, 3),
        "avg_bg_flow_px": round(avg_flow, 3),
        "avg_frame_diff": round(avg_full_diff, 2),
        "sharpness": round(sharpness, 1),
        "cam_score_25": round(cam_score, 1),
        "img_score_10": round(img_score, 1),
        "decision": decision,
    }


def main() -> int:
    rows = [audit_clip(Path("data/clips") / f"{cid}.mp4") for cid in CLIPS]
    out_csv = Path("workspace/manifests/clip_motion_audit.csv")
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(
            f"{r['clip_id']} | {r['frames']}f {r['width']}x{r['height']} | "
            f"static={r['static_ratio']*100:.1f}% | dup={r['duplicate_ratio']*100:.1f}% | "
            f"bg_flow={r['avg_bg_flow_px']}px | diff={r['avg_frame_diff']} | {r['decision']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
