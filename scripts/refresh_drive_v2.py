# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Delete old files in Drive folder 1ltmCDMNX0VhbzyuACSMQlB1Q_voE3AL7 and upload fresh cleaned V2 ZIPs."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from scripts.package_v2_and_upload_gws import (
    ALL_CLIPS,
    FOLDER_ID,
    GWS_CMD,
    MEMBERS,
    build_zip,
    make_review_first_md,
    upload_gws,
)


def list_folder_files() -> list[dict]:
    params = json.dumps({
        "q": f"'{FOLDER_ID}' in parents and trashed = false",
        "fields": "files(id,name)",
        "pageSize": 50,
    })
    res = subprocess.run([GWS_CMD, "drive", "files", "list", "--params", params], capture_output=True, text=True, check=False)
    idx = res.stdout.find("{")
    if idx == -1:
        return []
    return json.loads(res.stdout[idx:]).get("files", [])


def delete_file(file_id: str) -> None:
    params = json.dumps({"fileId": file_id})
    subprocess.run([GWS_CMD, "drive", "files", "delete", "--params", params], capture_output=True, text=True, check=False)


def main() -> int:
    old_files = list_folder_files()
    print(f"Found {len(old_files)} old files in Drive folder. Deleting...", flush=True)
    for f in old_files:
        delete_file(f["id"])
        print(f"  Deleted: {f['name']} ({f['id']})", flush=True)

    built: list[Path] = [build_zip("A048_MASTER_PRELABEL_V2.zip", ALL_CLIPS)]
    for zname, cfg in MEMBERS.items():
        built.append(build_zip(zname, cfg["clips"], make_review_first_md(zname, cfg)))

    uploaded = []
    for p in built:
        sz_mb = p.stat().st_size / (1024 * 1024)
        print(f"Uploading {p.name} ({sz_mb:.2f} MB)...", flush=True)
        info = upload_gws(p)
        uploaded.append(info)
        print(f"  Uploaded {info['name']}: {info['webViewLink']}", flush=True)

    Path("reports/gws_v2_links.json").write_text(json.dumps(uploaded, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
