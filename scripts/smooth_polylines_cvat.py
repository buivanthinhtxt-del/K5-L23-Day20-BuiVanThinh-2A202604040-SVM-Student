# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Backup then temporally smooth polyline tracks (road_curb/lane) of CVAT tasks 78/79/80; drop duplicate tracks."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import requests

U = "http://localhost:8080"
N = 6          # points per resampled polyline
SIGMA = 2.0    # frames
DRY = "--dry" in sys.argv


def resample(p: np.ndarray, n: int) -> np.ndarray:
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if d[-1] == 0:
        return np.repeat(p[:1], n, axis=0)
    t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def smooth_track(shapes: list[dict]) -> None:
    sh = [s for s in shapes if s["type"] == "polyline" and not s["outside"]]
    sh.sort(key=lambda s: s["frame"])
    if len(sh) < 3:
        return
    X = np.stack([resample(np.array(s["points"]).reshape(-1, 2), N) for s in sh])  # (T,N,2)
    fr = np.array([s["frame"] for s in sh], float)
    # median filter (width 5) kills outliers, then gaussian over frame distance
    med = np.stack([np.median(X[max(0, i - 2):i + 3], axis=0) for i in range(len(sh))])
    out = np.empty_like(med)
    for i in range(len(sh)):
        w = np.exp(-0.5 * ((fr - fr[i]) / SIGMA) ** 2)
        out[i] = (med * w[:, None, None]).sum(0) / w.sum()
    for s, P in zip(sh, out):
        s["points"] = [round(float(v), 2) for v in P.reshape(-1)]


def main() -> None:
    r = requests.post(U + "/api/auth/login", json={"username": "hungpham", "password": "Hung1009"}, timeout=15)
    h = {"Authorization": "Token " + r.json()["key"]}
    for tid in (78, 79, 80):
        L = {l["id"]: l["name"] for l in requests.get(f"{U}/api/labels?task_id={tid}&page_size=50", headers=h).json()["results"]}
        a = requests.get(f"{U}/api/tasks/{tid}/annotations", headers=h).json()
        Path(f"workspace/v1_backup/before_smooth/task{tid}.json").write_text(json.dumps(a), encoding="utf-8")
        # duplicate polylines: same label & mean point distance < 3px on shared frames
        drop = set()
        pl = [t for t in a["tracks"] if t["shapes"][0]["type"] == "polyline"]
        for i, t1 in enumerate(pl):
            for t2 in pl[i + 1:]:
                if L[t1["label_id"]] != L[t2["label_id"]] or t2["id"] in drop or t1["id"] in drop:
                    continue
                m1 = {s["frame"]: s for s in t1["shapes"] if not s["outside"]}
                m2 = {s["frame"]: s for s in t2["shapes"] if not s["outside"]}
                com = set(m1) & set(m2)
                if len(com) > 5 and all(len(m1[f]["points"]) == len(m2[f]["points"]) and np.abs(np.array(m1[f]["points"]) - m2[f]["points"]).max() < 3 for f in com):
                    drop.add(t2["id"]); print(f"task {tid}: duplicate track {t2['id']} == {t1['id']}")
        for t in a["tracks"]:
            if t["shapes"][0]["type"] == "polyline" and t["id"] not in drop:
                smooth_track(t["shapes"])
        tracks = [t for t in a["tracks"] if t["id"] not in drop]
        if DRY:
            continue
        for t in tracks:
            t.pop("id", None)
            t.pop("elements", None)
            for s in t["shapes"]:
                s.pop("id", None)
        body = {"tags": a["tags"], "shapes": a["shapes"], "tracks": tracks}
        requests.delete(f"{U}/api/tasks/{tid}/annotations", headers=h, timeout=30).raise_for_status()
        rr = requests.put(f"{U}/api/tasks/{tid}/annotations", headers=h, json=body, timeout=60)
        if rr.status_code >= 400:
            print("PUT failed", rr.text[:300], "-> restoring backup")
            old = json.loads(Path(f"workspace/v1_backup/before_smooth/task{tid}.json").read_text(encoding="utf-8"))
            for t in old["tracks"]:
                t.pop("id", None)
                for s in t["shapes"]:
                    s.pop("id", None)
            requests.put(f"{U}/api/tasks/{tid}/annotations", headers=h, json={"tags": old["tags"], "shapes": old["shapes"], "tracks": old["tracks"]}, timeout=60)
            raise SystemExit(1)
        print(f"task {tid}: updated, {len(tracks)} tracks")


if __name__ == "__main__":
    main()
