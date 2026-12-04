# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Phase A: Source discovery for submission/clip_metadata.csv -> workspace/data/source_inventory.csv."""
from __future__ import annotations

import concurrent.futures
import csv
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

YT_ID_RE = re.compile(r"(?:youtu\.be/|youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})")


def extract_video_id(source: str) -> str:
    m = YT_ID_RE.search(source)
    return m.group(1) if m else ""


def probe_video(vid: str, clip_ids: list[str]) -> dict[str, str]:
    url = f"https://www.youtube.com/watch?v={vid}"
    res = subprocess.run(
        ["yt-dlp", "--dump-single-json", "--skip-download", "--no-playlist", url],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return {
            "video_id": vid,
            "url": url,
            "title": "",
            "uploader": "",
            "license": "",
            "duration_sec": "",
            "fps": "",
            "resolution": "",
            "access_status": f"BLOCKED: {res.stderr.strip()[:160]}",
            "clips_using": ";".join(clip_ids),
        }
    d = json.loads(res.stdout)
    return {
        "video_id": vid,
        "url": url,
        "title": str(d.get("title") or ""),
        "uploader": str(d.get("uploader") or ""),
        "license": str(d.get("license") or ""),
        "duration_sec": str(d.get("duration") or ""),
        "fps": str(d.get("fps") or ""),
        "resolution": f"{d.get('width')}x{d.get('height')}",
        "access_status": "OK",
        "clips_using": ";".join(clip_ids),
    }


def main() -> int:
    csv_path = Path("submission/clip_metadata.csv")
    out_path = Path("workspace/data/source_inventory.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    by_vid: dict[str, list[str]] = defaultdict(list)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            vid = extract_video_id(row["source"])
            if vid:
                by_vid[vid].append(row["clip_id"].strip())

    print(f"Found {len(by_vid)} unique YouTube videos across 30 clips. Probing...")
    rows: list[dict[str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(probe_video, vid, cids) for vid, cids in sorted(by_vid.items())]
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            rows.append(r)
            print(f"  [{r['access_status']}] {r['video_id']} | dur={r['duration_sec']}s | {r['resolution']} | {r['title'][:50]}", flush=True)

    rows.sort(key=lambda r: r["video_id"])
    fieldnames = [
        "video_id", "url", "title", "uploader", "license",
        "duration_sec", "fps", "resolution", "access_status", "clips_using",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} sources to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
