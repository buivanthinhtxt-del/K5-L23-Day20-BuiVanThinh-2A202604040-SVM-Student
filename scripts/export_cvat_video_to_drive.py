# @status: ACTIVE_SSOT
# @owner: phamphunguyenhung
# @created: 2026-12-04
"""Export CVAT jobs as "CVAT for video 1.1" ZIPs (annotations only) and upload them to a Drive folder via gws.

Usage (creds in env, never in code):
  CVAT_USER=... CVAT_PASSWORD=... python scripts/export_cvat_video_to_drive.py 114:clip_086 115:clip_158 116:clip_224 \
      --annotator hung --folder 1ltmCDMNX0VhbzyuACSMQlB1Q_voE3AL7 [--no-upload]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

import requests

CVAT_URL = "http://localhost:8080"
OUT = Path("workspace/cvat_export_video11")
FMT = "CVAT for video 1.1"


def login() -> dict[str, str]:
    r = requests.post(f"{CVAT_URL}/api/auth/login",
                      json={"username": os.environ["CVAT_USER"], "password": os.environ["CVAT_PASSWORD"]}, timeout=15)
    r.raise_for_status()
    return {"Authorization": f"Token {r.json()['key']}"}


def export_job(H: dict, jid: int, dest: Path) -> None:
    r = requests.post(f"{CVAT_URL}/api/jobs/{jid}/dataset/export", headers=H,
                      params={"format": FMT, "save_images": "false"}, timeout=30)
    r.raise_for_status()
    rq = r.json()["rq_id"]
    for _ in range(120):
        st = requests.get(f"{CVAT_URL}/api/requests/{rq}", headers=H, timeout=15).json()
        if st["status"] == "finished":
            with requests.get(st["result_url"], headers=H, stream=True, timeout=120) as d:
                d.raise_for_status()
                with dest.open("wb") as f:
                    shutil.copyfileobj(d.raw, f)
            return
        if st["status"] == "failed":
            raise RuntimeError(f"export job {jid} failed: {st}")
        time.sleep(1)
    raise TimeoutError(f"export job {jid}")


def scrub_zip(p: Path) -> None:
    """Remove owner/assignee/e-mail/job URLs from annotations.xml (lab's svmlab.cvat_video.scrub_export)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from svmlab.cvat_video import scrub_export
    tmp = p.with_suffix(".xml")
    with zipfile.ZipFile(p) as z:
        tmp.write_bytes(z.read("annotations.xml"))
    scrub_export(tmp)
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp, "annotations.xml")
    tmp.unlink()


def check_zip(p: Path) -> str:
    with zipfile.ZipFile(p) as z:
        xml = z.read("annotations.xml").decode("utf-8")
    assert "@" not in xml.split("</meta>")[0] and "<owner>" not in xml, "private metadata left in XML"
    n_tracks = xml.count("<track ")
    assert "<mode>interpolation</mode>" in xml or "<track " in xml, "not a video export"
    return f"{n_tracks} tracks, {len(xml) // 1024} KB xml"


def upload(p: Path, folder: str) -> dict:
    gws = shutil.which("gws.cmd") or shutil.which("gws") or "gws"
    res = subprocess.run([gws, "drive", "files", "create", "--upload", str(p),
                          "--json", json.dumps({"name": p.name, "parents": [folder]}),
                          "--params", '{"fields":"id,name,size,webViewLink"}'],
                         capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"gws upload failed {p.name}: {res.stdout}\n{res.stderr}")
    return json.loads(res.stdout[res.stdout.find("{"):])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+", help="job_id:clip")
    ap.add_argument("--team", default="A048")
    ap.add_argument("--annotator", required=True)
    ap.add_argument("--folder", required=True)
    ap.add_argument("--no-upload", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    H = login()
    links = []
    for item in a.jobs:
        jid, clip = item.split(":")
        p = OUT / f"{a.team}_{clip}_{a.annotator}_cvat_video_1.1.zip"
        export_job(H, int(jid), p)
        scrub_zip(p)
        print(f"[EXPORTED] job {jid} -> {p} ({p.stat().st_size} B; {check_zip(p)})", flush=True)
        if not a.no_upload:
            info = upload(p, a.folder)
            links.append(info)
            print(f"  [DRIVE] {info['name']} {info['webViewLink']}", flush=True)
    if links:
        (OUT / "drive_links.json").write_text(json.dumps(links, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
