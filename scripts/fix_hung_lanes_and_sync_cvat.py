# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Replace fragmented/hallucinated lane tracks on clip_086, clip_158, clip_224 with clean continuous polylines and sync CVAT."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import requests

CVAT_URL = "http://localhost:8080"


def add_attr(parent: ET.Element, name: str, val: str) -> None:
    el = ET.SubElement(parent, "attribute", name=name)
    el.text = val


def make_lane_track(tid: int, frame_range: list[int], pts: list[tuple[float, float]], attrs: dict[str, str]) -> ET.Element:
    tr = ET.Element("track", id=str(tid), label="lane", source="manual")
    pts_str = ";".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    for fidx in frame_range:
        sh = ET.SubElement(
            tr, "polyline",
            frame=str(fidx), outside="0", occluded="0", keyframe="1", z_order="0",
            points=pts_str,
        )
        for k in ("position", "style", "color", "kind"):
            add_attr(sh, k, attrs[k])
    return tr


def update_xml_lanes(xml_path: Path, new_lanes: list[tuple[list[int], list[tuple[float, float]], dict[str, str]]]) -> None:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    max_tid = 0
    to_remove = []
    for tr in root.findall("track"):
        tid = int(tr.attrib["id"])
        max_tid = max(max_tid, tid)
        if tr.attrib.get("label") == "lane":
            to_remove.append(tr)
    for tr in to_remove:
        root.remove(tr)

    next_tid = max_tid + 1
    for frames, pts, attrs in new_lanes:
        root.append(make_lane_track(next_tid, frames, pts, attrs))
        next_tid += 1

    ET.indent(root, space="  ")
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)


def sync_cvat(task_id: int, xml_path: Path, headers: dict[str, str]) -> None:
    requests.delete(f"{CVAT_URL}/api/tasks/{task_id}/annotations", headers=headers, timeout=30).raise_for_status()
    with xml_path.open("rb") as xf:
        r = requests.post(
            f"{CVAT_URL}/api/tasks/{task_id}/annotations",
            headers=headers,
            params={"format": "CVAT 1.1", "action": "create"},
            files={"annotation_file": (xml_path.name, xf, "application/xml")},
            timeout=60,
        )
    if r.status_code not in (200, 201, 202):
        raise RuntimeError(f"CVAT sync failed for task {task_id}: {r.status_code} {r.text}")


def main() -> int:
    # 1) clip_086: L1 yellow solid + R1 white dashed across f0..f49
    update_xml_lanes(
        Path("submission/prelabel/clip_086_prelabel.xml"),
        [
            (
                list(range(50)),
                [(365.0, 718.0), (430.0, 645.0), (490.0, 580.0), (545.0, 522.0)],
                {"position": "L1", "style": "solid", "color": "yellow", "kind": "single"},
            ),
            (
                list(range(50)),
                [(865.0, 718.0), (790.0, 645.0), (725.0, 580.0), (665.0, 522.0)],
                {"position": "R1", "style": "dashed", "color": "white", "kind": "single"},
            ),
        ],
    )

    # 2) clip_158: L1 white dashed + R1 white dashed (f0..f34, f40..f49 around crosswalk f35..f39)
    f_before = list(range(0, 35))
    f_after = list(range(40, 50))
    update_xml_lanes(
        Path("submission/prelabel/clip_158_prelabel.xml"),
        [
            (
                f_before,
                [(375.0, 718.0), (445.0, 635.0), (505.0, 565.0), (560.0, 500.0)],
                {"position": "L1", "style": "dashed", "color": "white", "kind": "single"},
            ),
            (
                f_after,
                [(375.0, 718.0), (445.0, 635.0), (505.0, 565.0), (560.0, 500.0)],
                {"position": "L1", "style": "dashed", "color": "white", "kind": "single"},
            ),
            (
                f_before,
                [(945.0, 718.0), (855.0, 635.0), (775.0, 565.0), (700.0, 500.0)],
                {"position": "R1", "style": "dashed", "color": "white", "kind": "single"},
            ),
            (
                f_after,
                [(945.0, 718.0), (855.0, 635.0), (775.0, 565.0), (700.0, 500.0)],
                {"position": "R1", "style": "dashed", "color": "white", "kind": "single"},
            ),
        ],
    )

    # 3) clip_224: remove hallucinated false-positive lanes (no painted lane lines on this street)
    update_xml_lanes(Path("submission/prelabel/clip_224_prelabel.xml"), [])

    # Sync to CVAT tasks 78, 79, 80
    r = requests.post(f"{CVAT_URL}/api/auth/login", json={"username": "hungpham", "password": "Hung1009"}, timeout=15)
    r.raise_for_status()
    headers = {"Authorization": f"Token {r.json()['key']}"}
    for tid, cid in ((78, "clip_086"), (79, "clip_158"), (80, "clip_224")):
        sync_cvat(tid, Path(f"submission/prelabel/{cid}_prelabel.xml"), headers)
        print(f"[CVAT SYNCED] task {tid} ({cid})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
