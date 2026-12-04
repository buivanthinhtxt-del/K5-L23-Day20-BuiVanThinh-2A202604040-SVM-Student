# @status: ACTIVE_SSOT
# @owner: phamphunguyenhung
# @created: 2026-12-04
"""Keyframe spec (JSON) -> interpolated tracks -> overlay check / CVAT XML / CVAT job upload.

Spec format (annotations/<clip>_spec.json):
{
  "clip": "clip_158", "job_id": 115,
  "tracks": [
    {"label": "lane", "attrs": {"position": "L1", "style": "dashed", "color": "white", "kind": "single"},
     "keyframes": {"0": [[x, y], ...], "25": [[x, y], ...]},      # polyline/polygon: point list; rectangle: [x1, y1, x2, y2]
     "end": 49,                                                    # optional: last visible frame (default = last keyframe)
     "occluded": [[12, 15]],                                       # optional: inclusive frame ranges
     "attr_keys": {"0": {"color": "red"}, "31": {"color": "green"}},  # optional: mutable attr changes (traffic_light.color)
     "note": "free text"}
  ]
}
Track spans [first keyframe .. end]. Geometry is linearly interpolated between keyframes and held
constant after the last keyframe until `end`. Polylines are resampled to a fixed number of points by
arc length so keyframes with different point counts can be interpolated (CVAT needs equal counts).

Usage:
  python scripts/keyframe_annotate.py render annotations/clip_158_spec.json --frames 0,10,20,30,40,49
  python scripts/keyframe_annotate.py xml    annotations/clip_158_spec.json
  python scripts/keyframe_annotate.py upload annotations/clip_158_spec.json   # replaces ALL annotations of the job
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "workspace/day20_team_dataset_A048/frames"
OUT = ROOT / "workspace/annot_render"
CVAT_URL = "http://localhost:8080"
CVAT_USER = (os.environ.get("CVAT_USER", ""), os.environ.get("CVAT_PASSWORD", ""))  # set in env, never commit
N_FRAMES = 50
POLY_N = 8  # resample size for polylines

SHAPE = {"lane": "polyline", "road_curb": "polyline", "stop_line": "polyline", "crosswalk": "polygon",
         "drivable": "polygon", "road_arrow": "polygon", "road_text": "polygon",
         "traffic_light": "rectangle", "traffic_sign": "rectangle"}
MUTABLE = {"traffic_light": {"color"}}
COLORS = {"lane": (0, 255, 255), "road_curb": (255, 0, 255), "stop_line": (255, 255, 255), "crosswalk": (0, 255, 0),
          "drivable": (0, 128, 255), "road_arrow": (255, 128, 0), "road_text": (255, 200, 0),
          "traffic_light": (255, 40, 40), "traffic_sign": (40, 255, 40)}


def resample(pts: list[list[float]], n: int = POLY_N) -> list[list[float]]:
    if len(pts) < 2:
        return pts * n
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg) or 1.0
    out, j, acc = [], 0, 0.0
    for k in range(n):
        t = total * k / (n - 1)
        while j < len(seg) - 1 and acc + seg[j] < t:
            acc += seg[j]
            j += 1
        r = (t - acc) / seg[j] if seg[j] else 0.0
        r = min(max(r, 0.0), 1.0)
        out.append([pts[j][0] + r * (pts[j + 1][0] - pts[j][0]), pts[j][1] + r * (pts[j + 1][1] - pts[j][1])])
    return out


def lerp(a, b, t):
    if isinstance(a, (int, float)):
        return a + (b - a) * t
    return [lerp(x, y, t) for x, y in zip(a, b)]


def expand(track: dict) -> dict[int, dict]:
    """Return {frame: {"geom", "occluded", "attrs", "key"}} for every visible frame."""
    shape = SHAPE[track["label"]]
    kfs = {int(f): g for f, g in track["keyframes"].items()}
    if shape == "polyline":
        kfs = {f: resample(g) for f, g in kfs.items()}
    elif shape == "polygon":
        counts = {len(g) for g in kfs.values()}
        if len(counts) > 1:
            raise ValueError(f"polygon keyframes need equal point counts: {track.get('note', track['label'])}")
    frames = sorted(kfs)
    start, end = frames[0], int(track.get("end", frames[-1]))
    occ = [tuple(r) for r in track.get("occluded", [])]
    akeys = {int(f): v for f, v in track.get("attr_keys", {}).items()}
    res = {}
    cur_attrs = {}
    for f in range(start, min(end, N_FRAMES - 1) + 1):
        if f in akeys:
            cur_attrs = {**cur_attrs, **akeys[f]}
        prev = max(k for k in frames if k <= f)
        nxt = [k for k in frames if k > f]
        if f in kfs or not nxt:
            g = kfs[prev]
        else:
            n = nxt[0]
            g = lerp(kfs[prev], kfs[n], (f - prev) / (n - prev))
        res[f] = {"geom": g, "occluded": any(a <= f <= b for a, b in occ),
                  "attrs": {**track.get("attrs", {}), **cur_attrs}, "key": f in kfs or f in akeys}
    return res


def load(spec_path: str) -> dict:
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    for i, t in enumerate(spec["tracks"]):
        if t["label"] not in SHAPE:
            raise ValueError(f"track {i}: unknown label {t['label']}")
        t["_frames"] = expand(t)
    return spec


def font(size=14):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def overlay(spec: dict, fr: int, labels: bool = True) -> Image.Image:
    im = Image.open(FRAMES / spec["clip"] / f"frame_{fr:05d}.jpg").convert("RGB")
    dr = ImageDraw.Draw(im)
    f14 = font(14)
    for i, t in enumerate(spec["tracks"]):
        st = t["_frames"].get(fr)
        if not st:
            continue
        c = COLORS[t["label"]]
        g = st["geom"]
        shape = SHAPE[t["label"]]
        w = 1 if st["occluded"] else 2
        if shape == "rectangle":
            dr.rectangle(g, outline=c, width=w)
            anchor = (g[0], g[3] + 1)
        elif shape == "polyline":
            dr.line([tuple(p) for p in g], fill=c, width=w)
            anchor = tuple(g[0])
        else:
            dr.polygon([tuple(p) for p in g], outline=c, width=w)
            anchor = tuple(g[0])
        if labels:
            txt = f"#{i}" + ("o" if st["occluded"] else "") + " " + " ".join(st["attrs"].values())
            dr.text(anchor, txt, fill=c, font=f14, stroke_width=2, stroke_fill=(0, 0, 0))
    dr.text((8, 8), f"f{fr}", fill=(255, 255, 0), font=font(40), stroke_width=3, stroke_fill=(0, 0, 0))
    return im


def sheet(spec: dict, frames: list[int], crop: list[int] | None, cols: int, width: int) -> Path:
    """Tile overlays of many frames into ONE image (cheap to view). crop = x1,y1,x2,y2 in source px."""
    tiles = []
    for fr in frames:
        im = overlay(spec, fr)
        if crop:
            im = im.crop(tuple(crop))
        tiles.append(im)
    tw = width // cols
    th = int(tiles[0].height * tw / tiles[0].width)
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (tw * cols, th * rows))
    for k, im in enumerate(tiles):
        out.paste(im.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
    tag = f"{frames[0]}-{frames[-1]}" + ("_crop" if crop else "")
    p = OUT / spec["clip"] / f"sheet_{tag}.jpg"
    p.parent.mkdir(parents=True, exist_ok=True)
    out.save(p, quality=85)
    return p


def boxsheet(spec: dict, idx: int, frames: list[int], pad: int, tile: int) -> Path:
    """For one rectangle track: crop box+pad on each frame, upscale to `tile` px, tile 10 per row."""
    t = spec["tracks"][idx]
    tiles = []
    for fr in frames:
        st = t["_frames"].get(fr)
        if not st:
            continue
        x1, y1, x2, y2 = st["geom"]
        im = Image.open(FRAMES / spec["clip"] / f"frame_{fr:05d}.jpg").convert("RGB")
        cx1, cy1 = max(0, int(x1) - pad), max(0, int(y1) - pad)
        cx2, cy2 = min(im.width, int(x2) + pad + 1), min(im.height, int(y2) + pad + 1)
        c = im.crop((cx1, cy1, cx2, cy2))
        s = tile / max(c.width, c.height)
        c = c.resize((max(1, int(c.width * s)), max(1, int(c.height * s))), Image.NEAREST)
        dr = ImageDraw.Draw(c)
        dr.rectangle([(x1 - cx1) * s, (y1 - cy1) * s, (x2 - cx1) * s, (y2 - cy1) * s], outline=(255, 0, 0), width=1)
        dr.text((2, 2), f"f{fr}" + ("o" if st["occluded"] else ""), fill=(255, 255, 0), font=font(14), stroke_width=2, stroke_fill=(0, 0, 0))
        tiles.append(c)
    cols = 10
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (tile * cols, tile * rows), (40, 40, 40))
    for k, c in enumerate(tiles):
        out.paste(c, ((k % cols) * tile, (k // cols) * tile))
    p = OUT / spec["clip"] / f"boxsheet_{idx}.jpg"
    p.parent.mkdir(parents=True, exist_ok=True)
    out.save(p, quality=88)
    return p


def lint(spec: dict, allowed: set[str]) -> int:
    """Rule checks that need no image viewing. Returns number of problems."""
    probs = []
    for i, t in enumerate(spec["tracks"]):
        fr = t["_frames"]
        lab, a, b = t["label"], min(fr), max(fr)
        if allowed and lab not in allowed:
            probs.append(f"#{i} label {lab} not in allowed classes {sorted(allowed)}")
        if lab == "lane":
            miss = {"position", "style", "color", "kind"} - set(t.get("attrs", {}))
            if miss:
                probs.append(f"#{i} lane missing attrs {miss}")
        if lab == "traffic_sign" and "group" not in t.get("attrs", {}):
            probs.append(f"#{i} traffic_sign missing group")
        if lab == "traffic_light":
            if "type" not in t.get("attrs", {}):
                probs.append(f"#{i} traffic_light missing type")
            if "0" not in {str(k) for k in t.get("attr_keys", {})} and str(a) not in {str(k) for k in t.get("attr_keys", {})}:
                probs.append(f"#{i} traffic_light has no color at first frame f{a} (use attr_keys)")
            # flicker: colour runs shorter than 3 frames
            cols = [fr[f]["attrs"].get("color") for f in sorted(fr)]
            run = 1
            for k in range(1, len(cols) + 1):
                if k < len(cols) and cols[k] == cols[k - 1]:
                    run += 1
                    continue
                if run < 3 and 0 < k < len(cols):
                    probs.append(f"#{i} colour run '{cols[k - 1]}' of {run} frame(s) ending f{sorted(fr)[k - 1]} (flicker)")
                run = 1
        if SHAPE[lab] == "rectangle":
            for f, st in fr.items():
                x1, y1, x2, y2 = st["geom"]
                if x2 <= x1 or y2 <= y1:
                    probs.append(f"#{i} f{f} inverted box")
            # size jump between adjacent frames (interpolation drift / missing keyframe)
            fs = sorted(fr)
            for f0, f1 in zip(fs, fs[1:]):
                g0, g1 = fr[f0]["geom"], fr[f1]["geom"]
                w0, w1 = g0[2] - g0[0], g1[2] - g1[0]
                at_edge = min(g0[0], g1[0]) < 5 or max(g0[2], g1[2]) > 1275
                if w0 > 0 and not at_edge and abs(w1 - w0) / w0 > 0.35 and abs(w1 - w0) > 6:
                    probs.append(f"#{i} width jump {w0:.0f}->{w1:.0f} px f{f0}->f{f1}")
            ends_at_edge = fr[b]["geom"][0] < 5 or fr[b]["geom"][2] > 1275 or fr[b]["geom"][1] < 5
        else:
            pts = fr[b]["geom"]
            ends_at_edge = any(x < 5 or x > 1275 or y > 715 for x, y in pts)
        if b < N_FRAMES - 1 and not ends_at_edge and not t.get("end_reason"):
            probs.append(f"#{i} {lab} ends at f{b} away from the frame edge: if it is only hidden, extend + occluded; "
                         f"else set \"end_reason\" (e.g. 'paint ends', '<8px')")
        if a > 0 and not t.get("start_reason") and lab in ("lane", "road_curb"):
            probs.append(f"#{i} {lab} starts at f{a}: was it hidden before? (set \"start_reason\" to silence)")
        if not t.get("occluded") and not t.get("never_occluded"):
            probs.append(f"#{i} no occluded ranges: confirm frame-by-frame (set \"never_occluded\": true if truly never hidden)")
    for p in probs:
        print("LINT", p)
    print(f"[lint] {len(probs)} problem(s)")
    return len(probs)


def render(spec: dict, frames: list[int], scale: float = 1.0) -> list[Path]:
    clip = spec["clip"]
    paths = []
    for fr in frames:
        im = overlay(spec, fr)
        if scale != 1.0:
            im = im.resize((int(im.width * scale), int(im.height * scale)))
        p = OUT / clip / f"f{fr:02d}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p, quality=88)
        paths.append(p)
    return paths


def grid(clip: str, fr: int, crop: list[int] | None, step: int) -> Path:
    """Frame with a labelled pixel grid; optional crop x1,y1,x2,y2 is upscaled to ~1280 px wide."""
    im = Image.open(FRAMES / clip / f"frame_{fr:05d}.jpg").convert("RGB")
    x1, y1, x2, y2 = crop or [0, 0, im.width, im.height]
    im = im.crop((x1, y1, x2, y2))
    s = 1280 / (x2 - x1) if crop else 1.0
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    f12 = font(12)
    for gx in range((x1 // step + 1) * step, x2, step):
        X = (gx - x1) * s
        dr.line([(X, 0), (X, im.height)], fill=(255, 255, 0), width=1)
        dr.text((X + 2, 2), str(gx), fill=(255, 255, 0), font=f12, stroke_width=2, stroke_fill=(0, 0, 0))
    for gy in range((y1 // step + 1) * step, y2, step):
        Y = (gy - y1) * s
        dr.line([(0, Y), (im.width, Y)], fill=(0, 255, 255), width=1)
        dr.text((2, Y + 2), str(gy), fill=(0, 255, 255), font=f12, stroke_width=2, stroke_fill=(0, 0, 0))
    suffix = "" if not crop else "_" + "_".join(map(str, crop))
    p = OUT / clip / f"grid_f{fr:02d}{suffix}.jpg"
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, quality=90)
    return p


def to_xml(spec: dict) -> Path:
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(ET.SubElement(root, "meta"), "task")
    ET.SubElement(meta, "name").text = spec["clip"]
    ET.SubElement(meta, "size").text = str(N_FRAMES)
    ET.SubElement(meta, "mode").text = "interpolation"
    for i, t in enumerate(spec["tracks"]):
        tr = ET.SubElement(root, "track", id=str(i), label=t["label"], source="manual")
        shape = SHAPE[t["label"]]
        fr = t["_frames"]
        last = max(fr)
        for f, st in sorted(fr.items()):
            g = st["geom"]
            common = dict(frame=str(f), outside="0", occluded=str(int(st["occluded"])), keyframe="1", z_order="0")
            if shape == "rectangle":
                el = ET.SubElement(tr, "box", **common, xtl=f"{g[0]:.2f}", ytl=f"{g[1]:.2f}", xbr=f"{g[2]:.2f}", ybr=f"{g[3]:.2f}")
            else:
                el = ET.SubElement(tr, shape, **common, points=";".join(f"{x:.2f},{y:.2f}" for x, y in g))
            for k, v in st["attrs"].items():
                ET.SubElement(el, "attribute", name=k).text = v
        if last < N_FRAMES - 1:
            el = tr[-1]
            closing = ET.SubElement(tr, el.tag, dict(el.attrib, frame=str(last + 1), outside="1"))
            for a in el:
                ET.SubElement(closing, "attribute", name=a.get("name")).text = a.text
    ET.indent(root, space="  ")
    p = ROOT / "workspace/annot_xml" / f"{spec['clip']}_manual.xml"
    p.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(p, encoding="utf-8", xml_declaration=True)
    return p


def upload(spec: dict) -> None:
    import requests
    key = requests.post(f"{CVAT_URL}/api/auth/login", json={"username": CVAT_USER[0], "password": CVAT_USER[1]}, timeout=15).json()["key"]
    H = {"Authorization": f"Token {key}"}
    jid = spec["job_id"]
    labels = {l["name"]: l for l in requests.get(f"{CVAT_URL}/api/labels?job_id={jid}&page_size=50", headers=H, timeout=15).json()["results"]}
    # backup current state
    import time
    bk = ROOT / "workspace/cvat_backup" / f"job_{jid}_before_upload_{time.strftime('%Y%m%d_%H%M%S')}.json"
    bk.parent.mkdir(parents=True, exist_ok=True)
    bk.write_text(requests.get(f"{CVAT_URL}/api/jobs/{jid}/annotations", headers=H, timeout=30).text, encoding="utf-8")
    tracks = []
    for t in spec["tracks"]:
        lab = labels[t["label"]]
        spec_ids = {a["name"]: a for a in lab["attributes"]}
        mut = MUTABLE.get(t["label"], set())
        fr = t["_frames"]
        shape = SHAPE[t["label"]]
        flat = lambda g: list(map(float, g)) if shape == "rectangle" else [float(c) for p in g for c in p]
        shapes = []
        for f, st in sorted(fr.items()):
            shapes.append({"type": shape, "frame": f, "occluded": st["occluded"], "outside": False, "z_order": 0,
                           "rotation": 0.0, "points": flat(st["geom"]), "keyframe": True,
                           "attributes": [{"spec_id": spec_ids[k]["id"], "value": v} for k, v in st["attrs"].items() if k in mut]})
        last = max(fr)
        if last < N_FRAMES - 1:
            shapes.append(dict(shapes[-1], frame=last + 1, outside=True))
        first_attrs = fr[min(fr)]["attrs"]
        tracks.append({"frame": min(fr), "label_id": lab["id"], "group": 0, "source": "manual", "shapes": shapes,
                       "attributes": [{"spec_id": spec_ids[k]["id"], "value": v} for k, v in first_attrs.items() if k not in mut]})
    body = {"version": 0, "tags": [], "shapes": [], "tracks": tracks}
    r = requests.put(f"{CVAT_URL}/api/jobs/{jid}/annotations", headers=H, json=body, timeout=120)
    if r.status_code not in (200, 201, 202):
        raise RuntimeError(f"upload failed {r.status_code}: {r.text[:500]}")
    got = requests.get(f"{CVAT_URL}/api/jobs/{jid}/annotations", headers=H, timeout=30).json()
    print(f"[UPLOADED] job {jid}: {len(got['tracks'])} tracks on server (sent {len(tracks)}); backup {bk}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render", "xml", "upload", "summary", "grid", "sheet", "boxsheet", "lint"])
    ap.add_argument("--cols", type=int, default=5, help="sheet: tiles per row")
    ap.add_argument("--width", type=int, default=1600, help="sheet: output width px")
    ap.add_argument("--track", type=int, default=0, help="boxsheet: track index")
    ap.add_argument("--pad", type=int, default=6, help="boxsheet: context px around box")
    ap.add_argument("--tile", type=int, default=128, help="boxsheet: tile size px")
    ap.add_argument("--allowed", default="lane,road_curb,traffic_sign,traffic_light", help="lint: allowed labels")
    ap.add_argument("spec", help="spec JSON path, or clip name for `grid`")
    ap.add_argument("--frames", default="0,10,20,30,40,49")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--crop", default="", help="grid: x1,y1,x2,y2")
    ap.add_argument("--step", type=int, default=50, help="grid spacing in source px")
    a = ap.parse_args()
    if a.cmd == "grid":
        crop = [int(v) for v in a.crop.split(",")] if a.crop else None
        for fr in [int(x) for x in a.frames.split(",")]:
            print(grid(a.spec, fr, crop, a.step))
        return 0
    spec = load(a.spec)
    fr_list = lambda: list(range(N_FRAMES)) if a.frames == "all" else [int(x) for x in a.frames.split(",")]
    if a.cmd == "sheet":
        crop = [int(v) for v in a.crop.split(",")] if a.crop else None
        print(sheet(spec, fr_list(), crop, a.cols, a.width))
        return 0
    if a.cmd == "boxsheet":
        print(boxsheet(spec, a.track, fr_list(), a.pad, a.tile))
        return 0
    if a.cmd == "lint":
        return 1 if lint(spec, set(filter(None, a.allowed.split(",")))) else 0
    if a.cmd == "render":
        frames = list(range(N_FRAMES)) if a.frames == "all" else [int(x) for x in a.frames.split(",")]
        for p in render(spec, frames, a.scale):
            print(p)
    elif a.cmd == "xml":
        print(to_xml(spec))
    elif a.cmd == "upload":
        upload(spec)
    else:
        for i, t in enumerate(spec["tracks"]):
            fr = t["_frames"]
            print(f"#{i} {t['label']:13s} f{min(fr)}-{max(fr)} kf={len(t['keyframes'])} {t.get('attrs', {})} {t.get('note', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
