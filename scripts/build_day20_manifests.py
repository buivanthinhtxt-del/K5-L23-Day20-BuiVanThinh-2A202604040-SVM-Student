# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Generate frame_manifest.csv, assignment.csv, and data_audit.json from verified local clips/frames."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

YT_ID_RE = re.compile(r"(?:youtu\.be/|youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    meta_rows = {
        r["clip_id"].strip(): r
        for r in csv.DictReader(Path("submission/clip_metadata.csv").open("r", encoding="utf-8-sig"))
    }
    inv_rows = {
        r["video_id"].strip(): r
        for r in csv.DictReader(Path("workspace/data/source_inventory.csv").open("r", encoding="utf-8-sig"))
    }
    ver_rows = list(csv.DictReader(Path("workspace/manifests/clip_verification.csv").open("r", encoding="utf-8-sig")))

    frame_manifest_path = Path("workspace/manifests/frame_manifest.csv")
    frame_rows: list[dict[str, str]] = []

    for vr in ver_rows:
        cid = vr["clip_id"]
        mr = meta_rows[cid]
        m = YT_ID_RE.search(mr["source"])
        vid = m.group(1) if m else ""
        ir = inv_rows.get(vid, {})
        seg_start = int(float(mr["cut_start"]))
        seg_end = seg_start + 10
        frames_dir = Path("workspace/official_temporal") / cid
        for idx, img in enumerate(sorted(frames_dir.glob("frame_*.jpg"))):
            local_ts = idx * 0.2
            frame_rows.append({
                "dataset_type": "official_temporal",
                "clip_id": cid,
                "frame_id": f"{idx:05d}",
                "source_video_id": vid,
                "source_url": ir.get("url", ""),
                "source_duration_sec": ir.get("duration_sec", ""),
                "segment_start_sec": str(seg_start),
                "segment_end_sec": str(seg_end),
                "source_timestamp_sec": f"{seg_start + local_ts:.1f}",
                "local_timestamp_sec": f"{local_ts:.1f}",
                "delta_previous_frame_sec": "0.0" if idx == 0 else "0.2",
                "image_path": str(img),
                "width": vr["width"],
                "height": vr["height"],
                "sha256": sha256_file(img),
                "day_night": mr.get("day_night", ""),
                "weather": mr.get("weather", ""),
                "privacy_status": "UNBLURRED_YOUTUBE_SOURCE_REVIEW_REQUIRED",
                "qc_status": vr["status"],
            })

    with frame_manifest_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(frame_rows[0].keys()))
        w.writeheader()
        w.writerows(frame_rows)

    assignment_rows = [
        {"member": "Bui Van Thinh (buivanthinhtxt-del)", "role": "Data Lead + Slide", "clip_id": "clip_086", "frame_range": "0-49", "frames": "50", "task": "Repo + script + present.pdf", "reviewer": "Tran Thanh Hung", "status": "READY"},
        {"member": "Tran Nguyen Phi Long", "role": "Guideline Owner", "clip_id": "clip_086", "frame_range": "0-49", "frames": "50", "task": "Guideline v0/v1 + CR + changelog", "reviewer": "Bui Van Thinh", "status": "READY"},
        {"member": "Nguyen Xuan Viet", "role": "Annotator 1 (viet) -> QC cheo", "clip_id": "clip_086;clip_349;clip_083", "frame_range": "0-49", "frames": "150", "task": "Pre-label clip_349 + gán độc lập overlap + 2 clip riêng", "reviewer": "Pham Phu Nguyen Hung", "status": "READY"},
        {"member": "Pham Phu Nguyen Hung (phamphunguyenhung)", "role": "Annotator 2 (hung) -> QC cheo", "clip_id": "clip_086;clip_158;clip_224", "frame_range": "0-49", "frames": "150", "task": "Gán độc lập overlap + 2 clip riêng + edge_cases.csv", "reviewer": "Nguyen Xuan Viet", "status": "READY"},
        {"member": "Tran Thanh Hung", "role": "Annotator 3 (hun) -> QA Lead", "clip_id": "clip_086;clip_152;clip_226", "frame_range": "0-49", "frames": "150", "task": "Gán độc lập overlap + 2 clip riêng + team-gold + qc2_sheet + decision", "reviewer": "Bui Van Thinh", "status": "READY"},
    ]
    assign_path = Path("workspace/manifests/assignment.csv")
    with assign_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(assignment_rows[0].keys()))
        w.writeheader()
        w.writerows(assignment_rows)

    audit = {
        "team": "A048",
        "session_code": "D20-AI20k",
        "official_clips_expected": 7,
        "official_clips_verified": sum(1 for r in ver_rows if r["status"] == "VERIFIED_DOWNLOAD"),
        "total_official_frames": len(frame_rows),
        "contact_sheets": len(list(Path("workspace/contact_sheets").glob("*.jpg"))),
        "privacy_gate": "REVIEW_REQUIRED (downloaded directly from YouTube CC BY 3.0; verify face/plate blur before external sharing)",
        "data_ready_local": sum(1 for r in ver_rows if r["status"] == "VERIFIED_DOWNLOAD") == 7 and len(frame_rows) == 350,
    }
    audit_path = Path("workspace/quality/data_audit.json")
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
