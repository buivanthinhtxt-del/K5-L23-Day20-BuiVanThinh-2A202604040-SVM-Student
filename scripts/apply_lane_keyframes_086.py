# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""clip_086 (CVAT task 78): lanes follow the real markings via hand-read keyframes (bottom/top x at y=718/525), linearly interpolated per frame."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import requests

U = "http://localhost:8080"; TID = 78
KF = [0, 10, 20, 30, 40, 49]
LEFT_B = [165, 175, 185, 195, 258, 345]; LEFT_T = [548, 548, 548, 544, 546, 540]      # yellow solid
RIGHT_B = [909, 899, 889, 942, 965, 985]; RIGHT_T = [677, 667, 658, 710, 732, 753]   # white dashed
YB, YT, N = 718.0, 525.0, 6


def line(xb: float, xt: float) -> list[float]:
    t = np.linspace(0, 1, N)
    return [round(float(v), 2) for p in zip(xb + (xt - xb) * t, YB + (YT - YB) * t) for v in p]


def main() -> None:
    h = {"Authorization": "Token " + requests.post(U + "/api/auth/login", json={"username": "hungpham", "password": "Hung1009"}).json()["key"]}
    a = requests.get(f"{U}/api/tasks/{TID}/annotations", headers=h).json()
    Path("workspace/v1_backup/before_smooth/task78_before_lanes.json").write_text(json.dumps(a), encoding="utf-8")
    fr = np.arange(50)
    cur = {"left": (np.interp(fr, KF, LEFT_B), np.interp(fr, KF, LEFT_T)), "right": (np.interp(fr, KF, RIGHT_B), np.interp(fr, KF, RIGHT_T))}
    for t in a["tracks"]:
        sh = t["shapes"]
        if sh[0]["type"] != "polyline" or len(sh) != 50:
            continue
        side = "left" if sh[0]["points"][0] < 500 else "right"
        for s in sh:
            s["points"] = line(cur[side][0][s["frame"]], cur[side][1][s["frame"]])
    for t in a["tracks"]:
        t.pop("id", None); t.pop("elements", None)
        for s in t["shapes"]:
            s.pop("id", None)
    requests.delete(f"{U}/api/tasks/{TID}/annotations", headers=h).raise_for_status()
    r = requests.put(f"{U}/api/tasks/{TID}/annotations", headers=h, json={"tags": a["tags"], "shapes": a["shapes"], "tracks": a["tracks"]})
    print(r.status_code)


if __name__ == "__main__":
    main()
