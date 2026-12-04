# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Create CVAT tasks on localhost:8080 for clip_086, clip_158, clip_224, upload MP4s, and import V2 prelabel XMLs."""
from __future__ import annotations

import json
import time
from pathlib import Path

import requests

CVAT_URL = "http://localhost:8080"
CLIPS = ["clip_086", "clip_158", "clip_224"]


def login() -> dict[str, str]:
    r = requests.post(f"{CVAT_URL}/api/auth/login", json={"username": "hungpham", "password": "Hung1009"}, timeout=15)
    r.raise_for_status()
    return {"Authorization": f"Token {r.json()['key']}"}


def wait_request(headers: dict[str, str], rq_id: str) -> None:
    for _ in range(90):
        r = requests.get(f"{CVAT_URL}/api/requests/{rq_id}", headers=headers, timeout=15)
        r.raise_for_status()
        st = r.json().get("status")
        if st == "finished":
            return
        if st == "failed":
            raise RuntimeError(f"CVAT request {rq_id} failed: {r.text}")
        time.sleep(1.0)
    raise TimeoutError(f"CVAT request {rq_id} timed out")


def main() -> int:
    headers = login()
    labels = json.loads(Path("cvat/labels.json").read_text(encoding="utf-8"))
    existing = {t["name"]: t["id"] for t in requests.get(f"{CVAT_URL}/api/tasks?page_size=50", headers=headers, timeout=15).json().get("results", [])}

    created_urls: list[str] = []
    for cid in CLIPS:
        if cid in existing:
            tid = existing[cid]
            print(f"[EXISTS] {cid} -> task_id={tid}", flush=True)
        else:
            tr = requests.post(f"{CVAT_URL}/api/tasks", headers=headers, json={"name": cid, "labels": labels}, timeout=15)
            tr.raise_for_status()
            tid = tr.json()["id"]
            print(f"[CREATED] {cid} -> task_id={tid}", flush=True)

            mp4_path = Path(f"workspace/day20_team_dataset_A048/official_temporal/{cid}.mp4")
            with mp4_path.open("rb") as f:
                dr = requests.post(
                    f"{CVAT_URL}/api/tasks/{tid}/data",
                    headers=headers,
                    data={"image_quality": 90, "use_zip_chunks": "true", "use_cache": "true"},
                    files={"client_files[0]": (mp4_path.name, f, "video/mp4")},
                    timeout=60,
                )
            dr.raise_for_status()
            rq_id = dr.json().get("rq_id")
            if rq_id:
                wait_request(headers, rq_id)
            else:
                time.sleep(3)
            print(f"  [DATA OK] {cid} uploaded", flush=True)

        # Import V2 pre-label XML
        xml_path = Path(f"submission/prelabel/{cid}_prelabel.xml")
        with xml_path.open("rb") as xf:
            ar = requests.post(
                f"{CVAT_URL}/api/tasks/{tid}/annotations",
                headers=headers,
                params={"format": "CVAT 1.1", "action": "create"},
                files={"annotation_file": (xml_path.name, xf, "application/xml")},
                timeout=60,
            )
        if ar.status_code == 202:
            rq_id = ar.json().get("rq_id")
            if rq_id:
                wait_request(headers, rq_id)
        elif ar.status_code not in (200, 201):
            raise RuntimeError(f"Annotation upload failed ({ar.status_code}): {ar.text}")
        print(f"  [PRELABEL V2 IMPORTED] {cid}", flush=True)

        jobs = requests.get(f"{CVAT_URL}/api/jobs?task_id={tid}", headers=headers, timeout=15).json().get("results", [])
        if jobs:
            jid = jobs[0]["id"]
            url = f"{CVAT_URL}/tasks/{tid}/jobs/{jid}"
        else:
            url = f"{CVAT_URL}/tasks/{tid}"
        created_urls.append(url)
        print(f"  [JOB URL] {url}", flush=True)

    Path("workspace/quality/hung_cvat_urls.json").write_text(json.dumps(created_urls, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
