# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Apply Agent 04 (Visual Sign) + Agent 08 (Temporal/Duplicate) exact visual coordinates to clip_086 and clip_158, render overlays, and sync CVAT."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import requests

CVAT_URL = "http://localhost:8080"


def interp_boxes(kfs: dict[int, list[float]], f_start: int, f_end: int) -> dict[int, list[float]]:
    keys = sorted(kfs)
    out: dict[int, list[float]] = {}
    for f in range(f_start, f_end + 1):
        if f in kfs:
            out[f] = kfs[f]
            continue
        prev_k = max([k for k in keys if k < f], default=keys[0])
        next_k = min([k for k in keys if k > f], default=keys[-1])
        if prev_k == next_k:
            out[f] = kfs[prev_k]
        else:
            a = (f - prev_k) / (next_k - prev_k)
            out[f] = [round(kfs[prev_k][i] + (kfs[next_k][i] - kfs[prev_k][i]) * a, 1) for i in range(4)]
    return out


def make_box_track(tid: int, label: str, frames_boxes: dict[int, list[float]], attrs: dict[str, str], outside_at: int | None = None, occluded_frames: set[int] | None = None) -> ET.Element:
    tr = ET.Element("track", id=str(tid), label=label, source="manual")
    occluded_frames = occluded_frames or set()
    last_bx = None
    for f in sorted(frames_boxes):
        bx = frames_boxes[f]
        last_bx = bx
        sh = ET.SubElement(
            tr, "box", frame=str(f), outside="0",
            occluded="1" if f in occluded_frames else "0",
            keyframe="1", z_order="0",
            xtl=f"{bx[0]:.2f}", ytl=f"{bx[1]:.2f}", xbr=f"{bx[2]:.2f}", ybr=f"{bx[3]:.2f}",
        )
        for k, v in attrs.items():
            el = ET.SubElement(sh, "attribute", name=k)
            el.text = v
    if outside_at is not None and last_bx is not None:
        sh = ET.SubElement(
            tr, "box", frame=str(outside_at), outside="1", occluded="0", keyframe="1", z_order="0",
            xtl=f"{last_bx[0]:.2f}", ytl=f"{last_bx[1]:.2f}", xbr=f"{last_bx[2]:.2f}", ybr=f"{last_bx[3]:.2f}",
        )
        for k, v in attrs.items():
            el = ET.SubElement(sh, "attribute", name=k)
            el.text = v
    return tr


def fix_clip_086() -> None:
    p = Path("submission/prelabel/clip_086_prelabel.xml")
    tree = ET.parse(p)
    root = tree.getroot()
    # Keep #90 (road_curb), #96 (lane L1), #97 (lane R1); replace traffic_sign tracks with Agent 04 visual coordinates
    for tr in list(root.findall("track")):
        if tr.attrib.get("label") == "traffic_sign":
            root.remove(tr)

    # 1) #11 information sign f0..14 (outside@15, 6f truck occlusion) & f21..38 (outside@39)
    info_kfs = {0: [802, 435, 843, 460], 2: [808, 434, 850, 459], 4: [815, 433, 858, 459], 5: [820, 429, 862, 459], 7: [828, 428, 873, 457], 14: [868, 420, 918, 452]}
    root.append(make_box_track(11, "traffic_sign", interp_boxes(info_kfs, 0, 14), {"group": "information"}, outside_at=15))

    info_kfs2 = {21: [903, 410, 965, 448], 30: [1010, 392, 1088, 436], 36: [1109, 360, 1208, 427], 38: [1165, 345, 1280, 422]}
    root.append(make_box_track(12, "traffic_sign", interp_boxes(info_kfs2, 21, 38), {"group": "information"}, outside_at=39))

    # 2) P.131a prohibitory sign f0..14 (outside@15) & f26..49
    p131_early = {0: [759, 448, 771, 462], 8: [773, 445, 787, 460], 10: [777, 443, 793, 459], 14: [787, 438, 804, 456]}
    root.append(make_box_track(35, "traffic_sign", interp_boxes(p131_early, 0, 14), {"group": "prohibitory"}, outside_at=15))

    p131_late = {26: [832, 430, 854, 448], 30: [842, 428, 862, 446], 36: [886, 412, 906, 430], 38: [905, 409, 930, 435], 39: [913, 404, 940, 433], 45: [1014, 381, 1054, 418], 48: [1095, 368, 1143, 412], 49: [1133, 360, 1185, 409]}
    root.append(make_box_track(36, "traffic_sign", interp_boxes(p131_late, 26, 49), {"group": "prohibitory"}, occluded_frames={36}))

    ET.indent(root, space="  ")
    tree.write(p, encoding="utf-8", xml_declaration=True)


def fix_clip_158() -> None:
    p = Path("submission/prelabel/clip_158_prelabel.xml")
    tree = ET.parse(p)
    root = tree.getroot()
    for tr in list(root.findall("track")):
        if tr.attrib.get("label") == "traffic_sign":
            root.remove(tr)

    # 1) #10 Pedestrian crossing I.423a/b f0..39 (outside@40)
    ped_kfs = {0: [738, 425, 752, 439], 10: [740, 420, 756, 437], 20: [768, 405, 788, 428], 30: [835, 378, 865, 412], 36: [965, 325, 1015, 380], 39: [1203, 252, 1280, 353]}
    root.append(make_box_track(10, "traffic_sign", interp_boxes(ped_kfs, 0, 39), {"group": "information"}, outside_at=40))

    # 2) #29 One-way I.407a f14..49
    oneway_kfs = {14: [705, 431, 718, 442], 20: [704, 429, 717, 440], 30: [722, 421, 736, 434], 36: [742, 413, 758, 428], 45: [784, 406, 807, 429], 46: [791, 405, 814, 428], 48: [805, 400, 830, 424], 49: [813, 397, 841, 423]}
    root.append(make_box_track(29, "traffic_sign", interp_boxes(oneway_kfs, 14, 49), {"group": "information"}))

    # 3) #30 P.130 prohibitory above I.407a f10..49
    p130_kfs = {10: [708, 421, 720, 432], 14: [704, 419, 718, 431], 20: [703, 417, 717, 430], 30: [720, 409, 735, 422], 36: [740, 400, 757, 414], 45: [781, 385, 806, 407], 46: [788, 382, 814, 405], 48: [803, 376, 830, 400], 49: [811, 372, 840, 398]}
    root.append(make_box_track(30, "traffic_sign", interp_boxes(p130_kfs, 10, 49), {"group": "prohibitory"}))

    ET.indent(root, space="  ")
    tree.write(p, encoding="utf-8", xml_declaration=True)


def sync_cvat(task_id: int, xml_path: Path, headers: dict[str, str]) -> int:
    requests.delete(f"{CVAT_URL}/api/tasks/{task_id}/annotations", headers=headers, timeout=30).raise_for_status()
    with xml_path.open("rb") as xf:
        r = requests.post(
            f"{CVAT_URL}/api/tasks/{task_id}/annotations",
            headers=headers, params={"format": "CVAT 1.1", "action": "create"},
            files={"annotation_file": (xml_path.name, xf, "application/xml")}, timeout=60,
        )
    return r.status_code


def main() -> int:
    fix_clip_086()
    fix_clip_158()
    r = requests.post(f"{CVAT_URL}/api/auth/login", json={"username": "hungpham", "password": "Hung1009"}, timeout=15)
    h = {"Authorization": f"Token {r.json()['key']}"}
    print("Sync clip_086 (task 78):", sync_cvat(78, Path("submission/prelabel/clip_086_prelabel.xml"), h))
    print("Sync clip_158 (task 79):", sync_cvat(79, Path("submission/prelabel/clip_158_prelabel.xml"), h))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
