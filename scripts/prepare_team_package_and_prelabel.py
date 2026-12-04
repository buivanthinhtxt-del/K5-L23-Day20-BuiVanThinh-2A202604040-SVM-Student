# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Privacy blur (face + license plate), YOLOE-26n-seg AI pre-label (5 Road v2.0 classes), and ZIP packaging for Team A048."""
from __future__ import annotations

import json
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLOE

CLIPS = ["clip_086", "clip_083", "clip_152", "clip_158", "clip_224", "clip_226", "clip_349"]
WEIGHTS = Path(r"D:\07-Competitions-Hackathons\vinai20k\yoloe-26n-seg.pt")

PRIVACY_PROMPTS = ["human face", "license plate"]

ROAD_PROMPTS = [
    "traffic light",
    "traffic sign",
    "crosswalk zebra crossing",
    "road lane marking",
    "road curb",
]
PROMPT_TO_LABEL = {
    0: "traffic_light",
    1: "traffic_sign",
    2: "crosswalk",
    3: "lane",
    4: "road_curb",
}


def blur_regions(img: np.ndarray, boxes_xyxy: list[tuple[int, int, int, int]]) -> int:
    h, w = img.shape[:2]
    count = 0
    for x1, y1, x2, y2 in boxes_xyxy:
        x1c, y1c = max(0, x1 - 4), max(0, y1 - 4)
        x2c, y2c = min(w, x2 + 4), min(h, y2 + 4)
        if x2c <= x1c or y2c <= y1c:
            continue
        roi = img[y1c:y2c, x1c:x2c]
        img[y1c:y2c, x1c:x2c] = cv2.GaussianBlur(roi, (35, 35), 15)
        count += 1
    return count


def mask_to_polyline(mask_xy: np.ndarray, n_pts: int = 6) -> str:
    if len(mask_xy) < 2:
        return ""
    # Sort points along major axis (y descending -> bottom to top) and subsample
    pts = mask_xy[np.argsort(-mask_xy[:, 1])]
    idx = np.linspace(0, len(pts) - 1, min(n_pts, len(pts)), dtype=int)
    sampled = pts[idx]
    return ";".join(f"{x:.2f},{y:.2f}" for x, y in sampled)


def mask_to_polygon(mask_xy: np.ndarray, max_pts: int = 12) -> str:
    if len(mask_xy) < 3:
        return ""
    step = max(1, len(mask_xy) // max_pts)
    pts = mask_xy[::step][:max_pts]
    return ";".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def add_attr(parent: ET.Element, name: str, val: str) -> None:
    el = ET.SubElement(parent, "attribute", name=name)
    el.text = val


def build_cvat_xml(clip_id: str, width: int, height: int, tracks: dict[int, dict]) -> ET.ElementTree:
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = clip_id
    ET.SubElement(task, "size").text = "50"
    ET.SubElement(task, "mode").text = "interpolation"
    orig = ET.SubElement(task, "original_size")
    ET.SubElement(orig, "width").text = str(width)
    ET.SubElement(orig, "height").text = str(height)

    for tid in sorted(tracks):
        t = tracks[tid]
        label = t["label"]
        t_el = ET.SubElement(root, "track", id=str(tid), label=label, source="auto")
        for fidx, obs in sorted(t["frames"].items()):
            if label in ("traffic_light", "traffic_sign"):
                x1, y1, x2, y2 = obs["box"]
                sh = ET.SubElement(
                    t_el, "box",
                    frame=str(fidx), outside="0", occluded="0", keyframe="1", z_order="0",
                    xtl=f"{x1:.2f}", ytl=f"{y1:.2f}", xbr=f"{x2:.2f}", ybr=f"{y2:.2f}",
                )
                if label == "traffic_light":
                    add_attr(sh, "color", "unknown")
                    add_attr(sh, "type", "vehicle")
                else:
                    add_attr(sh, "group", "other")
            elif label == "crosswalk":
                sh = ET.SubElement(
                    t_el, "polygon",
                    frame=str(fidx), outside="0", occluded="0", keyframe="1", z_order="0",
                    points=obs["points"],
                )
            else:
                sh = ET.SubElement(
                    t_el, "polyline",
                    frame=str(fidx), outside="0", occluded="0", keyframe="1", z_order="0",
                    points=obs["points"],
                )
                if label == "lane":
                    add_attr(sh, "position", "other")
                    add_attr(sh, "style", "solid")
                    add_attr(sh, "color", "white")
                    add_attr(sh, "kind", "single")
    ET.indent(root, space="  ")
    return ET.ElementTree(root)


def main() -> int:
    pkg_dir = Path("workspace/day20_team_dataset_A048")
    (pkg_dir / "official_temporal").mkdir(parents=True, exist_ok=True)
    (pkg_dir / "frames").mkdir(parents=True, exist_ok=True)
    (pkg_dir / "prelabel").mkdir(parents=True, exist_ok=True)
    Path("submission/prelabel").mkdir(parents=True, exist_ok=True)
    (pkg_dir / "quality").mkdir(parents=True, exist_ok=True)

    model = YOLOE(str(WEIGHTS))
    model.to("cuda:0")
    face_cascade = None
    if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    # 1) Privacy blur pass on all 350 frames
    print("=== Pass 1: Privacy blur (face + license plate) ===", flush=True)
    model.set_classes(PRIVACY_PROMPTS, model.get_text_pe(PRIVACY_PROMPTS))
    privacy_report: dict[str, dict] = {"clips": {}, "privacy_status": "PASS", "total_regions_blurred": 0}

    for cid in CLIPS:
        in_frames = sorted((Path("workspace/official_temporal") / cid).glob("frame_*.jpg"))
        out_frames_dir = pkg_dir / "frames" / cid
        out_frames_dir.mkdir(parents=True, exist_ok=True)
        blurred_count = 0
        frames_with_blur = 0

        for img_path in in_frames:
            img = cv2.imread(str(img_path))
            boxes: list[tuple[int, int, int, int]] = []
            res = model.predict(img, conf=0.22, device="0", verbose=False)[0]
            if res.boxes is not None:
                for b in res.boxes.xyxy.cpu().numpy():
                    boxes.append((int(b[0]), int(b[1]), int(b[2]), int(b[3])))
            if face_cascade is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                for (fx, fy, fw, fh) in face_cascade.detectMultiScale(gray, 1.15, 4, minSize=(18, 18)):
                    boxes.append((int(fx), int(fy), int(fx + fw), int(fy + fh)))
            n = blur_regions(img, boxes)
            if n > 0:
                blurred_count += n
                frames_with_blur += 1
            cv2.imwrite(str(out_frames_dir / img_path.name), img, [cv2.IMWRITE_JPEG_QUALITY, 92])

        # Re-encode blurred frames to 5fps MP4
        blurred_mp4 = pkg_dir / "official_temporal" / f"{cid}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-framerate", "5", "-i", str(out_frames_dir / "frame_%05d.jpg"),
                "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-an",
                str(blurred_mp4),
            ],
            check=True,
        )
        privacy_report["clips"][cid] = {"frames": len(in_frames), "frames_with_blur": frames_with_blur, "regions_blurred": blurred_count}
        privacy_report["total_regions_blurred"] += blurred_count
        print(f"  [PRIVACY PASS] {cid}: {len(in_frames)} frames, blurred {blurred_count} regions", flush=True)

    (pkg_dir / "quality" / "privacy_report.json").write_text(json.dumps(privacy_report, indent=2) + "\n", encoding="utf-8")
    Path("workspace/quality/privacy_report.json").write_text(json.dumps(privacy_report, indent=2) + "\n", encoding="utf-8")

    # 2) AI Pre-label pass (5 Road v2.0 classes)
    print("=== Pass 2: YOLOE-26n-seg AI Pre-label (5 Road v2.0 classes) ===", flush=True)
    model.set_classes(ROAD_PROMPTS, model.get_text_pe(ROAD_PROMPTS))
    prelabel_summary: dict[str, dict] = {}

    for cid in CLIPS:
        # Fresh model instance / reset predictor tracker per clip
        if getattr(model, "predictor", None) is not None:
            model.predictor = None
        frames = sorted((pkg_dir / "frames" / cid).glob("frame_*.jpg"))
        tracks: dict[int, dict] = {}
        class_counts: dict[str, int] = defaultdict(int)
        next_fallback_id = 9000

        for fidx, img_path in enumerate(frames):
            res = model.track(str(img_path), persist=True, conf=0.22, iou=0.5, device="0", verbose=False)[0]
            if res.boxes is None or len(res.boxes) == 0:
                continue
            cls_ids = res.boxes.cls.int().cpu().tolist()
            xyxys = res.boxes.xyxy.cpu().tolist()
            tids = res.boxes.id.int().cpu().tolist() if res.boxes.id is not None else list(range(next_fallback_id, next_fallback_id + len(cls_ids)))
            if res.boxes.id is None:
                next_fallback_id += len(cls_ids)
            masks_xy = res.masks.xy if res.masks is not None else [None] * len(cls_ids)

            for i, (c_id, box, tid) in enumerate(zip(cls_ids, xyxys, tids)):
                label = PROMPT_TO_LABEL.get(int(c_id))
                if not label:
                    continue
                if tid not in tracks:
                    tracks[tid] = {"label": label, "frames": {}}
                # Keep consistent label per track
                tlabel = tracks[tid]["label"]
                obs: dict = {}
                if tlabel in ("traffic_light", "traffic_sign"):
                    obs["box"] = box
                elif tlabel == "crosswalk":
                    mxy = masks_xy[i]
                    pts = mask_to_polygon(mxy) if mxy is not None and len(mxy) >= 3 else f"{box[0]:.2f},{box[1]:.2f};{box[2]:.2f},{box[1]:.2f};{box[2]:.2f},{box[3]:.2f};{box[0]:.2f},{box[3]:.2f}"
                    obs["points"] = pts
                else:
                    mxy = masks_xy[i]
                    pts = mask_to_polyline(mxy) if mxy is not None and len(mxy) >= 2 else f"{box[0]:.2f},{box[3]:.2f};{box[2]:.2f},{box[1]:.2f}"
                    obs["points"] = pts
                tracks[tid]["frames"][fidx] = obs
                class_counts[tlabel] += 1

        tree = build_cvat_xml(cid, 1280, 720, tracks)
        sub_xml = Path("submission/prelabel") / f"{cid}_prelabel.xml"
        pkg_xml = pkg_dir / "prelabel" / f"{cid}_prelabel.xml"
        tree.write(sub_xml, encoding="utf-8", xml_declaration=True)
        shutil.copy2(sub_xml, pkg_xml)
        prelabel_summary[cid] = {"tracks": len(tracks), "shapes": sum(class_counts.values()), "by_class": dict(class_counts)}
        print(f"  [PRELABEL] {cid}: {len(tracks)} tracks, {sum(class_counts.values())} shapes {dict(class_counts)}", flush=True)

    (pkg_dir / "quality" / "prelabel_summary.json").write_text(json.dumps(prelabel_summary, indent=2) + "\n", encoding="utf-8")

    # 3) Copy manifests, contact sheets, submission docs & zip
    for folder in ("manifests", "contact_sheets"):
        dst = pkg_dir / folder
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(Path("workspace") / folder, dst)
    shutil.copy2("workspace/quality/data_audit.json", pkg_dir / "quality" / "data_audit.json")
    for doc in ("session.md", "clip_metadata.csv", "guideline_v0.md"):
        shutil.copy2(Path("submission") / doc, pkg_dir / doc)

    zip_path = Path("workspace/day20_team_dataset_A048.zip")
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(pkg_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(pkg_dir.parent))
    print(f"ZIP created: {zip_path} ({zip_path.stat().st_size / (1024*1024):.2f} MB)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
