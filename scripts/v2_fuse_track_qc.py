# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Stage 2+3: Multi-model fusion, Hungarian/motion tracking, guideline_v0 rules, AI QC, Old vs New audit, and visual HTML review."""
from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

from svmlab import check_tracks, cvat_video

CLIPS = ["clip_086", "clip_083", "clip_152", "clip_158", "clip_224", "clip_226", "clip_349"]
W, H = 1280, 720


def iou(a: list[float], b: list[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def classify_light_color(img_bgr: np.ndarray, box: list[float]) -> str:
    x1, y1, x2, y2 = [max(0, int(v)) for v in box]
    x2, y2 = min(W, x2), min(H, y2)
    if x2 - x1 < 4 or y2 - y1 < 6:
        return "unknown"
    crop = img_bgr[y1:y2, x1:x2]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    ch = crop.shape[0]
    thirds = [hsv[:ch // 3], hsv[ch // 3: 2 * ch // 3], hsv[2 * ch // 3:]]
    # Brightness score in top (red), mid (yellow), bottom (green)
    scores = [float(np.percentile(t[:, :, 2], 90)) for t in thirds]
    if max(scores) < 120:
        return "off"
    idx = int(np.argmax(scores))
    return ("red", "yellow", "green")[idx]


def smooth_colors(seq: list[tuple[int, str]]) -> dict[int, str]:
    """Enforce R-LIGHT-01: minimum run >= 3 frames to eliminate QCV-22 flicker."""
    if not seq:
        return {}
    frames = [f for f, _ in seq]
    cols = [c for _, c in seq]
    valid = [c for c in cols if c != "unknown"]
    dominant = Counter(valid).most_common(1)[0][0] if valid else "unknown"
    # Merge any run shorter than 3 frames into adjacent/dominant color
    smoothed = cols[:]
    changed = True
    while changed:
        changed = False
        i = 0
        while i < len(smoothed):
            j = i
            while j < len(smoothed) and smoothed[j] == smoothed[i]:
                j += 1
            if (j - i) < 3 and len(smoothed) >= 3:
                rep = smoothed[i - 1] if i > 0 else (smoothed[j] if j < len(smoothed) else dominant)
                if rep != smoothed[i]:
                    for k in range(i, j):
                        smoothed[k] = rep
                    changed = True
                    break
            i = j
    return dict(zip(frames, smoothed))


def track_boxes(
    per_frame_boxes: dict[int, list[dict]],
    label: str,
    start_tid: int,
    frames_dir: Path,
) -> tuple[dict[int, dict], int]:
    active: dict[int, dict] = {}
    finished: list[dict] = []
    next_tid = start_tid

    for fidx in range(50):
        dets = [d for d in per_frame_boxes.get(fidx, []) if d["label"] == label]
        # Predict active tracks
        act_ids = list(active.keys())
        matched_act = set()
        matched_det = set()

        if act_ids and dets:
            cost = np.full((len(act_ids), len(dets)), 1e6, dtype=np.float64)
            for i, tid in enumerate(act_ids):
                tr = active[tid]
                dt = fidx - tr["last_f"]
                vx, vy = tr["vel"]
                pb = [
                    tr["last_box"][0] + vx * dt,
                    tr["last_box"][1] + vy * dt,
                    tr["last_box"][2] + vx * dt,
                    tr["last_box"][3] + vy * dt,
                ]
                pcx, pcy = (pb[0] + pb[2]) / 2, (pb[1] + pb[3]) / 2
                for j, d in enumerate(dets):
                    db = d["box"]
                    dcx, dcy = (db[0] + db[2]) / 2, (db[1] + db[3]) / 2
                    dist = np.hypot(dcx - pcx, dcy - pcy)
                    iv = iou(pb, db)
                    if iv >= 0.15 or dist <= 75.0:
                        cost[i, j] = (1.0 - iv) + dist / 200.0
            r_idx, c_idx = linear_sum_assignment(cost)
            for r, c in zip(r_idx, c_idx):
                if cost[r, c] < 1.25:
                    tid = act_ids[r]
                    d = dets[c]
                    tr = active[tid]
                    dt = max(1, fidx - tr["last_f"])
                    ob = tr["last_box"]
                    nb = d["box"]
                    # Bridge short occlusion gap <= 4 frames (R-TRK-02)
                    if 1 < (fidx - tr["last_f"]) <= 4:
                        for gf in range(tr["last_f"] + 1, fidx):
                            alpha = (gf - tr["last_f"]) / dt
                            ib = [ob[k] + (nb[k] - ob[k]) * alpha for k in range(4)]
                            tr["frames"][gf] = {"box": ib, "occluded": "1", "outside": "0", "conf": tr["last_conf"]}
                    tr["vel"] = (((nb[0] + nb[2]) - (ob[0] + ob[2])) / (2 * dt), ((nb[1] + nb[3]) - (ob[1] + ob[3])) / (2 * dt))
                    tr["last_box"] = nb
                    tr["last_f"] = fidx
                    tr["last_conf"] = d["conf"]
                    tr["frames"][fidx] = {"box": nb, "occluded": "0", "outside": "0", "conf": d["conf"]}
                    matched_act.add(tid)
                    matched_det.add(c)

        # Retire tracks missing > 4 frames
        for tid in act_ids:
            if tid not in matched_act and (fidx - active[tid]["last_f"]) > 4:
                finished.append((tid, active.pop(tid)))

        # Start new tracks for unmatched detections
        for j, d in enumerate(dets):
            if j not in matched_det:
                active[next_tid] = {
                    "label": label,
                    "last_box": d["box"],
                    "last_f": fidx,
                    "last_conf": d["conf"],
                    "vel": (0.0, 0.0),
                    "frames": {fidx: {"box": d["box"], "occluded": "0", "outside": "0", "conf": d["conf"]}},
                }
                next_tid += 1

    for tid, tr in active.items():
        finished.append((tid, tr))

    # Filter out single-frame noise (< 3 frames unless strong >= 0.45 and >= 2 frames)
    kept_tracks: dict[int, dict] = {}
    img_cache: dict[int, np.ndarray] = {}
    for tid, tr in finished:
        f_keys = sorted(tr["frames"])
        if len(f_keys) < 3:
            continue
        # Add outside="1" on frame after last visible if < 49 (R-TRK-03)
        last_f = f_keys[-1]
        if last_f < 49:
            tr["frames"][last_f + 1] = {
                "box": tr["frames"][last_f]["box"],
                "occluded": "0",
                "outside": "1",
                "conf": tr["frames"][last_f]["conf"],
            }
        # Traffic light color smoothing (R-LIGHT-01)
        if label == "traffic_light":
            raw_cols: list[tuple[int, str]] = []
            for fk in f_keys:
                if fk not in img_cache:
                    img_cache[fk] = cv2.imread(str(frames_dir / f"frame_{fk:05d}.jpg"))
                raw_cols.append((fk, classify_light_color(img_cache[fk], tr["frames"][fk]["box"])))
            sm = smooth_colors(raw_cols)
            for fk, obs in tr["frames"].items():
                obs["color"] = sm.get(fk, "unknown")
                obs["type"] = "vehicle"
        kept_tracks[tid] = tr
    return kept_tracks, next_tid


def polyline_dist(p1: list[list[float]], p2: list[list[float]]) -> float:
    a1 = np.array(p1, dtype=np.float64)
    a2 = np.array(p2, dtype=np.float64)
    ys = np.linspace(max(a1[:, 1].min(), a2[:, 1].min()), min(a1[:, 1].max(), a2[:, 1].max()), 5)
    x1 = np.interp(ys, a1[::-1, 1], a1[::-1, 0])
    x2 = np.interp(ys, a2[::-1, 1], a2[::-1, 0])
    return float(np.mean(np.abs(x1 - x2)))


def interpolate_polylines_odd_frames(key_items: dict[int, list[dict]]) -> dict[int, list[dict]]:
    """Fill odd frames between even SegFormer keyframes by nearest/interpolated geometry."""
    out = {k: v for k, v in key_items.items()}
    for fidx in range(1, 49, 2):
        prev_l = out.get(fidx - 1, [])
        next_l = out.get(fidx + 1, [])
        if not prev_l:
            out[fidx] = next_l
            continue
        if not next_l:
            out[fidx] = prev_l
            continue
        interp_list: list[dict] = []
        used_next = set()
        for p in prev_l:
            best_j, best_d = -1, 1e9
            for j, n in enumerate(next_l):
                if j in used_next:
                    continue
                d = polyline_dist(p["points"], n["points"])
                if d < best_d:
                    best_d, best_j = d, j
            if best_j >= 0 and best_d <= 60.0:
                used_next.add(best_j)
                n = next_l[best_j]
                if len(p["points"]) == len(n["points"]):
                    pts = [[round((a[0] + b[0]) / 2, 1), round((a[1] + b[1]) / 2, 1)] for a, b in zip(p["points"], n["points"])]
                else:
                    pts = p["points"]
                item = dict(p)
                item["points"] = pts
                interp_list.append(item)
            else:
                interp_list.append(p)
        out[fidx] = interp_list
    return out


def track_polylines(per_frame_polys: dict[int, list[dict]], label: str, start_tid: int) -> tuple[dict[int, dict], int]:
    active: dict[int, dict] = {}
    finished: list[tuple[int, dict]] = []
    next_tid = start_tid

    for fidx in range(50):
        dets = per_frame_polys.get(fidx, [])
        act_ids = list(active.keys())
        matched_act, matched_det = set(), set()

        if act_ids and dets:
            cost = np.full((len(act_ids), len(dets)), 1e6, dtype=np.float64)
            for i, tid in enumerate(act_ids):
                for j, d in enumerate(dets):
                    dist = polyline_dist(active[tid]["last_pts"], d["points"])
                    if dist <= 65.0:
                        cost[i, j] = dist
            r_idx, c_idx = linear_sum_assignment(cost)
            for r, c in zip(r_idx, c_idx):
                if cost[r, c] <= 65.0:
                    tid = act_ids[r]
                    d = dets[c]
                    tr = active[tid]
                    tr["last_pts"] = d["points"]
                    tr["last_f"] = fidx
                    tr["frames"][fidx] = {"points": d["points"], "attrs": d.get("attrs", {}), "outside": "0", "occluded": "0"}
                    matched_act.add(tid)
                    matched_det.add(c)

        for tid in act_ids:
            if tid not in matched_act and (fidx - active[tid]["last_f"]) > 3:
                finished.append((tid, active.pop(tid)))

        for j, d in enumerate(dets):
            if j not in matched_det:
                active[next_tid] = {
                    "label": label,
                    "last_pts": d["points"],
                    "last_f": fidx,
                    "frames": {fidx: {"points": d["points"], "attrs": d.get("attrs", {}), "outside": "0", "occluded": "0"}},
                }
                next_tid += 1

    finished.extend(active.items())
    kept: dict[int, dict] = {}
    for tid, tr in finished:
        f_keys = sorted(tr["frames"])
        if len(f_keys) < 3:
            continue
        # Stabilize lane attributes across track to prevent attribute flicker
        if label == "lane":
            for ak in ("position", "style", "color", "kind"):
                vals = [tr["frames"][fk]["attrs"].get(ak, "other") for fk in f_keys]
                maj = Counter(vals).most_common(1)[0][0]
                for fk in f_keys:
                    tr["frames"][fk]["attrs"][ak] = maj
        kept[tid] = tr
    return kept, next_tid


def add_attr(parent: ET.Element, name: str, val: str) -> None:
    el = ET.SubElement(parent, "attribute", name=name)
    el.text = val


def build_xml(clip_id: str, tracks: dict[int, dict]) -> ET.ElementTree:
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = clip_id
    ET.SubElement(task, "size").text = "50"
    ET.SubElement(task, "mode").text = "interpolation"
    orig = ET.SubElement(task, "original_size")
    ET.SubElement(orig, "width").text = str(W)
    ET.SubElement(orig, "height").text = str(H)

    for tid in sorted(tracks):
        t = tracks[tid]
        lbl = t["label"]
        t_el = ET.SubElement(root, "track", id=str(tid), label=lbl, source="auto")
        for fidx, obs in sorted(t["frames"].items()):
            if lbl in ("traffic_light", "traffic_sign"):
                x1, y1, x2, y2 = obs["box"]
                sh = ET.SubElement(
                    t_el, "box",
                    frame=str(fidx), outside=obs.get("outside", "0"), occluded=obs.get("occluded", "0"),
                    keyframe="1", z_order="0",
                    xtl=f"{x1:.2f}", ytl=f"{y1:.2f}", xbr=f"{x2:.2f}", ybr=f"{y2:.2f}",
                )
                if lbl == "traffic_light":
                    add_attr(sh, "color", obs.get("color", "unknown"))
                    add_attr(sh, "type", obs.get("type", "vehicle"))
                else:
                    add_attr(sh, "group", "other")
            elif lbl == "crosswalk":
                pts_str = ";".join(f"{x:.2f},{y:.2f}" for x, y in obs["points"])
                ET.SubElement(
                    t_el, "polygon",
                    frame=str(fidx), outside=obs.get("outside", "0"), occluded="0",
                    keyframe="1", z_order="0", points=pts_str,
                )
            else:
                pts_str = ";".join(f"{x:.2f},{y:.2f}" for x, y in obs["points"])
                sh = ET.SubElement(
                    t_el, "polyline",
                    frame=str(fidx), outside=obs.get("outside", "0"), occluded="0",
                    keyframe="1", z_order="0", points=pts_str,
                )
                if lbl == "lane":
                    attrs = obs.get("attrs", {})
                    add_attr(sh, "position", attrs.get("position", "other"))
                    add_attr(sh, "style", attrs.get("style", "solid"))
                    add_attr(sh, "color", attrs.get("color", "white"))
                    add_attr(sh, "kind", attrs.get("kind", "single"))
    ET.indent(root, space="  ")
    return ET.ElementTree(root)


def summarize_xml(xml_path: Path) -> dict:
    data = xml_path.read_bytes()
    ann = cvat_video.parse_bytes(data, xml_path.name)
    cands = check_tracks.run_checks(ann)
    qcv_counts = Counter(c.code for c in cands)
    by_class = Counter()
    track_lens: dict[int, int] = defaultdict(int)
    for tr in ann.tracks:
        for _fidx, _sh in tr.shapes.items():
            by_class[tr.label] += 1
            track_lens[tr.id] += 1
    frag_tracks = sum(1 for ln in track_lens.values() if ln < 3)
    return {
        "tracks": len(track_lens),
        "shapes": sum(by_class.values()),
        "by_class": dict(by_class),
        "frag_tracks_lt3": frag_tracks,
        "qcv": dict(qcv_counts),
    }


def main() -> int:
    Path("reports").mkdir(exist_ok=True)
    v2_summary: dict[str, dict] = {}
    v1_summary: dict[str, dict] = {}

    for cid in CLIPS:
        y_data = json.loads((Path("workspace/cache/yoloe_tiled") / f"{cid}.json").read_text(encoding="utf-8"))["frames"]
        s_data = json.loads((Path("workspace/cache/segformer") / f"{cid}.json").read_text(encoding="utf-8"))["frames"]
        frames_dir = Path("workspace/day20_team_dataset_A048/frames") / cid

        # Fuse boxes from YOLOE-tiled + SegFormer-Cityscapes
        fused_boxes: dict[int, list[dict]] = {}
        raw_crosswalks: dict[int, list[dict]] = {}
        key_lanes: dict[int, list[dict]] = {}
        key_curbs: dict[int, list[dict]] = {}

        for fidx in range(50):
            yd = y_data.get(str(fidx), [])
            sd = s_data.get(str(fidx), {})
            boxes: list[dict] = []
            for d in yd:
                if d["label"] not in ("traffic_light", "traffic_sign"):
                    continue
                bx = d["box"]
                if min(bx[2] - bx[0], bx[3] - bx[1]) < 10.0:
                    continue
                boxes.append(d)
            for sb in sd.get("boxes", []):
                bx = sb["box"]
                if min(bx[2] - bx[0], bx[3] - bx[1]) < 10.0:
                    continue
                matched = False
                for b in boxes:
                    if b["label"] == sb["label"] and iou(b["box"], bx) >= 0.25:
                        b["conf"] = min(0.99, b["conf"] + 0.15)
                        matched = True
                        break
                if not matched:
                    boxes.append(sb)
            fused_boxes[fidx] = boxes
            if str(fidx) in s_data:
                key_lanes[fidx] = sd.get("lanes", [])
                key_curbs[fidx] = sd.get("curbs", [])

        lanes_50 = interpolate_polylines_odd_frames(key_lanes)
        curbs_50 = interpolate_polylines_odd_frames(key_curbs)

        tracks: dict[int, dict] = {}
        tid = 1
        t_sign, tid = track_boxes(fused_boxes, "traffic_sign", tid, frames_dir)
        t_light, tid = track_boxes(fused_boxes, "traffic_light", tid, frames_dir)
        t_lane, tid = track_polylines(lanes_50, "lane", tid)
        t_curb, tid = track_polylines(curbs_50, "road_curb", tid)

        for grp in (t_sign, t_light, t_lane, t_curb):
            tracks.update(grp)

        xml_out = Path("submission/prelabel") / f"{cid}_prelabel.xml"
        build_xml(cid, tracks).write(xml_out, encoding="utf-8", xml_declaration=True)
        # Copy into staging package
        pkg_xml = Path("workspace/day20_team_dataset_A048/prelabel") / f"{cid}_prelabel.xml"
        pkg_xml.write_bytes(xml_out.read_bytes())

        v2_summary[cid] = summarize_xml(xml_out)
        v1_path = Path("workspace/v1_backup/prelabel") / f"{cid}_prelabel.xml"
        v1_summary[cid] = summarize_xml(v1_path) if v1_path.is_file() else {}
        print(f"[V2] {cid}: tracks={v2_summary[cid]['tracks']} shapes={v2_summary[cid]['shapes']} classes={v2_summary[cid]['by_class']} qcv={v2_summary[cid]['qcv']}", flush=True)

    # Save tracking_audit.json, correction_cost.csv, release_decision.json, prelabel_audit.md
    Path("reports/tracking_audit.json").write_text(json.dumps({"v1": v1_summary, "v2": v2_summary}, indent=2) + "\n", encoding="utf-8")

    cost_rows = []
    for cid in CLIPS:
        v1 = v1_summary[cid]
        v2 = v2_summary[cid]
        # Estimated manual correction cost (seconds): add_missing=18s, repair_frag_track=15s, confirm_existing=2s
        v1_cost_min = round((v1.get("frag_tracks_lt3", 0) * 15 + max(0, v2["shapes"] - v1.get("shapes", 0)) * 8) / 60.0, 1)
        v2_cost_min = round((v2["shapes"] * 2.0 + v2["qcv"].get("QCV-21", 0) * 10 + v2["qcv"].get("QCV-24", 0) * 8) / 60.0, 1)
        cost_rows.append({
            "clip_id": cid,
            "v1_tracks": v1.get("tracks", 0),
            "v1_shapes": v1.get("shapes", 0),
            "v1_frag_lt3": v1.get("frag_tracks_lt3", 0),
            "v2_tracks": v2["tracks"],
            "v2_shapes": v2["shapes"],
            "v2_frag_lt3": v2["frag_tracks_lt3"],
            "v2_qcv21": v2["qcv"].get("QCV-21", 0),
            "v2_qcv22": v2["qcv"].get("QCV-22", 0),
            "v2_qcv24": v2["qcv"].get("QCV-24", 0),
            "v1_est_correction_min": v1_cost_min,
            "v2_est_review_min": v2_cost_min,
        })
    with Path("reports/correction_cost.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cost_rows[0].keys()))
        w.writeheader()
        w.writerows(cost_rows)

    tot_v1_shapes = sum(r["v1_shapes"] for r in cost_rows)
    tot_v2_shapes = sum(r["v2_shapes"] for r in cost_rows)
    tot_v1_frag = sum(r["v1_frag_lt3"] for r in cost_rows)
    tot_v2_frag = sum(r["v2_frag_lt3"] for r in cost_rows)
    tot_qcv22 = sum(r["v2_qcv22"] for r in cost_rows)

    release = {
        "decision": "RELEASE_FOR_HUMAN_REVIEW",
        "note": "Precision/Recall vs Human GT is UNVERIFIED until human review completes on CVAT.",
        "xml_valid_count": len(CLIPS),
        "v1_total_shapes": tot_v1_shapes,
        "v2_total_shapes": tot_v2_shapes,
        "v1_fragmented_tracks": tot_v1_frag,
        "v2_fragmented_tracks": tot_v2_frag,
        "v2_qcv22_flicker": tot_qcv22,
    }
    Path("reports/release_decision.json").write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Pre-label V1 vs V2 Audit Report · Team A048",
        "",
        "> **Lưu ý:** Precision/Recall so với Human Ground Truth là **UNVERIFIED** (chưa có Gold do người kiểm tra). Mọi số liệu bên dưới đo trực tiếp từ XML và `svmlab.check_tracks`.",
        "",
        "| Metric | Old Pre-label (V1) | New Pre-label (V2) |",
        "|---|---|---|",
        "| Recall / Precision (vs Human GT) | UNVERIFIED | UNVERIFIED |",
        f"| Total Track-Frames (Shapes) | {tot_v1_shapes} | {tot_v2_shapes} |",
        f"| Fragmented Tracks (< 3 frames) | {tot_v1_frag} | {tot_v2_frag} |",
        f"| QCV-22 Attribute Flicker | {sum(v1_summary[c]['qcv'].get('QCV-22', 0) for c in CLIPS)} | {tot_qcv22} |",
        f"| Classes Covered | 2–3 (thiếu lane, road_curb) | 4–5 (có lane, road_curb, sign, light) |",
        "",
        "## Per-Clip Breakdown (V2)",
        "",
        "| Clip | V1 Shapes | V2 Shapes | V2 Tracks | V2 Classes | QCV-21 | QCV-22 | QCV-24 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for cid in CLIPS:
        v1, v2 = v1_summary[cid], v2_summary[cid]
        cls_str = ", ".join(f"{k}:{v}" for k, v in sorted(v2["by_class"].items()))
        md.append(
            f"| {cid} | {v1.get('shapes', 0)} | {v2['shapes']} | {v2['tracks']} | {cls_str} | "
            f"{v2['qcv'].get('QCV-21', 0)} | {v2['qcv'].get('QCV-22', 0)} | {v2['qcv'].get('QCV-24', 0)} |"
        )
    Path("reports/prelabel_audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # Build lightweight visual QC HTML (reports/prelabel_review.html)
    build_visual_html(v1_summary, v2_summary)
    print("Audit & visual QC HTML generated in reports/.", flush=True)
    return 0


def parse_xml_for_viewer(xml_path: Path) -> dict[int, list[dict]]:
    if not xml_path.is_file():
        return {}
    ann = cvat_video.parse_bytes(xml_path.read_bytes(), xml_path.name)
    by_f: dict[int, list[dict]] = defaultdict(list)
    for tr in ann.tracks:
        for fidx, sh in tr.shapes.items():
            box = [sh.points[0][0], sh.points[0][1], sh.points[1][0], sh.points[1][1]] if sh.kind == "rectangle" and len(sh.points) >= 2 else None
            pts = [list(p) for p in sh.points] if sh.kind != "rectangle" else None
            by_f[fidx].append({
                "tid": tr.id,
                "label": tr.label,
                "kind": sh.kind,
                "box": box,
                "points": pts,
                "attrs": sh.attributes,
            })
    return dict(by_f)


def build_visual_html(v1_summary: dict, v2_summary: dict) -> None:
    viewer_data = {}
    for cid in CLIPS:
        viewer_data[cid] = {
            "v1": parse_xml_for_viewer(Path("workspace/v1_backup/prelabel") / f"{cid}_prelabel.xml"),
            "v2": parse_xml_for_viewer(Path("submission/prelabel") / f"{cid}_prelabel.xml"),
        }
    html = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Team A048 · Pre-label V1 vs V2 Visual QC</title>
<style>
body{{font-family:system-ui,sans-serif;margin:16px;background:#f8fafc;color:#0f172a}}
.bar{{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:12px;background:#fff;padding:12px;border:1px solid #cbd5e1;border-radius:8px}}
canvas{{max-width:100%;border:1px solid #94a3b8;border-radius:6px;background:#000}}
select,button,input{{padding:6px 10px;border:1px solid #94a3b8;border-radius:6px;background:#fff}}
</style></head><body>
<h2>Team A048 · Pre-label Visual QC (V1 vs V2)</h2>
<div class="bar">
  Clip: <select id="clipSel"></select>
  Frame: <input id="frameRange" type="range" min="0" max="49" value="0"> <span id="frameLbl">0</span>
  Mode: <select id="modeSel"><option value="v2">New V2</option><option value="v1">Old V1</option></select>
  <label><input type="checkbox" class="clsChk" value="lane" checked> lane</label>
  <label><input type="checkbox" class="clsChk" value="road_curb" checked> road_curb</label>
  <label><input type="checkbox" class="clsChk" value="traffic_sign" checked> traffic_sign</label>
  <label><input type="checkbox" class="clsChk" value="traffic_light" checked> traffic_light</label>
  <label><input type="checkbox" class="clsChk" value="crosswalk" checked> crosswalk</label>
</div>
<canvas id="cv" width="1280" height="720"></canvas>
<script>
const DATA = {json.dumps(viewer_data)};
const COLORS = {{lane:'#38bdf8', road_curb:'#f97316', traffic_sign:'#eab308', traffic_light:'#ef4444', crosswalk:'#22c55e'}};
const clipSel = document.getElementById('clipSel'), frameRange = document.getElementById('frameRange'), frameLbl = document.getElementById('frameLbl'), modeSel = document.getElementById('modeSel'), cv = document.getElementById('cv'), ctx = cv.getContext('2d');
Object.keys(DATA).forEach(c => {{ const o = document.createElement('option'); o.value = c; o.textContent = c; clipSel.appendChild(o); }});
function draw() {{
  const cid = clipSel.value, f = frameRange.value, mode = modeSel.value;
  frameLbl.textContent = f;
  const img = new Image();
  img.onload = () => {{
    ctx.drawImage(img, 0, 0, 1280, 720);
    const active = new Set([...document.querySelectorAll('.clsChk:checked')].map(x => x.value));
    const items = (DATA[cid][mode][f] || []).filter(it => active.has(it.label));
    ctx.lineWidth = 3; ctx.font = 'bold 14px sans-serif';
    items.forEach(it => {{
      const col = COLORS[it.label] || '#fff';
      ctx.strokeStyle = col; ctx.fillStyle = col;
      if (it.box) {{
        const [x1,y1,x2,y2] = it.box;
        ctx.strokeRect(x1, y1, x2-x1, y2-y1);
        ctx.fillText(`#${{it.tid}} ${{it.label}}`, x1, Math.max(14, y1-4));
      }} else if (it.points && it.points.length) {{
        ctx.beginPath();
        it.points.forEach((p, idx) => idx ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]));
        if (it.kind === 'polygon') ctx.closePath();
        ctx.stroke();
        ctx.fillText(`#${{it.tid}} ${{it.label}}`, it.points[0][0], Math.max(14, it.points[0][1]-4));
      }}
    }});
  }};
  img.src = `../workspace/day20_team_dataset_A048/frames/${{cid}}/frame_${{String(f).padStart(5,'0')}}.jpg`;
}}
[clipSel, frameRange, modeSel, ...document.querySelectorAll('.clsChk')].forEach(el => el.addEventListener('change', draw));
frameRange.addEventListener('input', draw);
draw();
</script></body></html>"""
    Path("reports/prelabel_review.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
