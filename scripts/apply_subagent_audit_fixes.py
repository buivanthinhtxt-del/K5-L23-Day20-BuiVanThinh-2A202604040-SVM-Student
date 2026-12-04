# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Apply surgical DELETE / MERGE / FIX audit findings from the clip subagents to submission/prelabel/*.xml and sync CVAT task 79."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
import requests

CVAT_URL = "http://localhost:8080"


def clean_occluded_flicker(tr: ET.Element) -> None:
    """Remove spurious single-frame alternating occluded='1' toggles."""
    shapes = sorted(tr, key=lambda s: int(s.attrib["frame"]))
    for i, s in enumerate(shapes):
        if s.attrib.get("outside") == "1":
            continue
        prev_occ = shapes[i - 1].attrib.get("occluded") == "1" if i > 0 else False
        next_occ = shapes[i + 1].attrib.get("occluded") == "1" if i + 1 < len(shapes) else False
        if s.attrib.get("occluded") == "1" and not prev_occ and not next_occ:
            s.attrib["occluded"] = "0"


def set_attr(tr: ET.Element, name: str, val: str) -> None:
    for sh in tr:
        for a in sh.findall("attribute"):
            if a.attrib.get("name") == name:
                a.text = val


def merge_tracks(root: ET.Element, keep_id: int, merge_ids: list[int]) -> ET.Element | None:
    by_id = {int(t.attrib["id"]): t for t in root.findall("track")}
    keep = by_id.get(keep_id)
    if keep is None:
        return None
    existing_frames = {int(s.attrib["frame"]): s for s in keep}
    # Remove trailing outside=1 if merging later frames
    for f, s in list(existing_frames.items()):
        if s.attrib.get("outside") == "1":
            keep.remove(s)
            del existing_frames[f]
    for mid in merge_ids:
        mtr = by_id.get(mid)
        if mtr is None:
            continue
        for s in list(mtr):
            f = int(s.attrib["frame"])
            if f not in existing_frames and s.attrib.get("outside") != "1":
                keep.append(s)
                existing_frames[f] = s
        root.remove(mtr)
    # Re-sort shapes by frame
    shapes = sorted(list(keep), key=lambda s: int(s.attrib["frame"]))
    for s in list(keep):
        keep.remove(s)
    for s in shapes:
        keep.append(s)
    return keep


def apply_fixes(cid: str, deletes: set[int], merges: list[tuple[int, list[int]]], attr_fixes: dict[int, dict[str, str]]) -> tuple[int, int]:
    p = Path(f"submission/prelabel/{cid}_prelabel.xml")
    tree = ET.parse(p)
    root = tree.getroot()
    before = len(root.findall("track"))
    for tr in list(root.findall("track")):
        if int(tr.attrib["id"]) in deletes:
            root.remove(tr)
    for keep_id, mids in merges:
        merge_tracks(root, keep_id, mids)
    for tr in root.findall("track"):
        tid = int(tr.attrib["id"])
        clean_occluded_flicker(tr)
        if tid in attr_fixes:
            for k, v in attr_fixes[tid].items():
                set_attr(tr, k, v)
    ET.indent(root, space="  ")
    tree.write(p, encoding="utf-8", xml_declaration=True)
    after = len(root.findall("track"))
    return before, after


def main() -> int:
    specs = {
        "clip_349": (
            {41, 43, 44, 45, 25, 6, 10, 30, 24, 36, 5, 7, 11, 23, 29, 3, 14, 12},
            [(20, [26, 35])],
            {},
        ),
        "clip_226": (
            {2, 23, 25, 27, 30, 32, 37, 38},
            [(11, [15]), (39, [41, 43]), (40, [42, 46]), (47, [49])],
            {11: {"group": "prohibitory"}, 8: {"group": "prohibitory"}, 35: {"style": "solid"}},
        ),
        "clip_152": (
            {1, 3, 8, 9, 12, 15, 17, 18, 26, 29, 30, 31, 35, 36, 41, 42, 50, 51, 57, 58, 62, 63, 65, 66, 67},
            [(6, [16]), (69, [71, 72])],
            {6: {"group": "prohibitory"}, 34: {"group": "information"}, 37: {"group": "supplementary"}},
        ),
        "clip_158": (
            {93, 94, 95, 96, 3, 4, 6, 15, 16, 17, 18, 19, 20, 24, 38, 39, 40, 48, 51, 56, 58, 59, 61, 63},
            [(82, [83, 92]), (80, [84, 89, 90])],
            {10: {"group": "information"}, 29: {"group": "prohibitory"}, 52: {"color": "red"}},
        ),
        "clip_083": (
            {49, 51, 52, 53, 54, 55, 57, 59, 60, 61, 62, 67, 2, 3, 4, 5, 6, 12, 13, 15, 17, 28, 29, 34, 42, 71, 72},
            [(1, [10]), (30, [40]), (74, [75, 76]), (22, [19])],
            {30: {"group": "prohibitory"}, 39: {"group": "prohibitory"}, 70: {"style": "dashed"}},
        ),
    }
    for cid, (dels, mgs, attrs) in specs.items():
        b, a = apply_fixes(cid, dels, mgs, attrs)
        print(f"[CLEANED] {cid}: {b} -> {a} tracks", flush=True)

    # Sync cleaned clip_158 to CVAT task 79
    r = requests.post(f"{CVAT_URL}/api/auth/login", json={"username": "hungpham", "password": "Hung1009"}, timeout=15)
    h = {"Authorization": f"Token {r.json()['key']}"}
    requests.delete(f"{CVAT_URL}/api/tasks/79/annotations", headers=h, timeout=30).raise_for_status()
    p158 = Path("submission/prelabel/clip_158_prelabel.xml")
    with p158.open("rb") as xf:
        ar = requests.post(
            f"{CVAT_URL}/api/tasks/79/annotations",
            headers=h, params={"format": "CVAT 1.1", "action": "create"},
            files={"annotation_file": (p158.name, xf, "application/xml")}, timeout=60,
        )
    print(f"[CVAT SYNCED] task 79 (clip_158): status={ar.status_code}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
