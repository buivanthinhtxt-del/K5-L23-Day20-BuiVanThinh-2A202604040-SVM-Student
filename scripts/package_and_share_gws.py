# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Create per-member ZIPs from privacy-verified dataset, upload to a shared Google Drive folder via gws, and output links."""
from __future__ import annotations

import json
import subprocess
import zipfile
from pathlib import Path

PKG_DIR = Path("workspace/day20_team_dataset_A048")
ZIPS_DIR = Path("workspace/zips")

MEMBER_BUNDLES = {
    "A048_viet.zip": ["clip_086", "clip_349", "clip_083"],
    "A048_hung.zip": ["clip_086", "clip_158", "clip_224"],
    "A048_hun.zip": ["clip_086", "clip_152", "clip_226"],
    "A048_thinh_long.zip": ["clip_086"],
}


def build_member_zip(zip_name: str, clips: list[str]) -> Path:
    out_zip = ZIPS_DIR / zip_name
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for doc in ("session.md", "clip_metadata.csv", "guideline_v0.md"):
            p = PKG_DIR / doc
            if p.is_file():
                zf.write(p, doc)
        for sub in ("manifests", "quality"):
            for p in sorted((PKG_DIR / sub).rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(PKG_DIR))
        for cid in clips:
            mp4 = PKG_DIR / "official_temporal" / f"{cid}.mp4"
            if mp4.is_file():
                zf.write(mp4, f"official_temporal/{cid}.mp4")
            xml = PKG_DIR / "prelabel" / f"{cid}_prelabel.xml"
            if xml.is_file():
                zf.write(xml, f"prelabel/{cid}_prelabel.xml")
            sheet = PKG_DIR / "contact_sheets" / f"{cid}.jpg"
            if sheet.is_file():
                zf.write(sheet, f"contact_sheets/{cid}.jpg")
            for fr in sorted((PKG_DIR / "frames" / cid).glob("*.jpg")):
                zf.write(fr, f"frames/{cid}/{fr.name}")
    return out_zip


GWS_CMD = r"C:\Users\ppnh1\AppData\Roaming\npm\gws.cmd"


def _parse_json_out(stdout: str) -> dict:
    idx = stdout.find("{")
    if idx == -1:
        raise RuntimeError(f"No JSON in gws output: {stdout!r}")
    return json.loads(stdout[idx:])


def create_folder(name: str) -> tuple[str, str]:
    body = json.dumps({"name": name, "mimeType": "application/vnd.google-apps.folder"})
    res = subprocess.run(
        [GWS_CMD, "drive", "files", "create", "--json", body, "--params", '{"fields":"id,webViewLink"}'],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"create_folder failed: {res.stdout}\n{res.stderr}")
    data = _parse_json_out(res.stdout)
    fid = data["id"]
    perm = json.dumps({"role": "reader", "type": "anyone"})
    pres = subprocess.run(
        [GWS_CMD, "drive", "permissions", "create", "--params", json.dumps({"fileId": fid}), "--json", perm],
        capture_output=True, text=True, check=False,
    )
    if pres.returncode != 0:
        raise RuntimeError(f"permissions create failed: {pres.stdout}\n{pres.stderr}")
    return fid, data["webViewLink"]


def upload_file(local_path: Path, folder_id: str) -> dict[str, str]:
    body = json.dumps({"name": local_path.name, "parents": [folder_id]})
    res = subprocess.run(
        [GWS_CMD, "drive", "files", "create", "--upload", str(local_path), "--json", body, "--params", '{"fields":"id,name,webViewLink,webContentLink"}'],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"upload_file {local_path.name} failed: {res.stdout}\n{res.stderr}")
    return _parse_json_out(res.stdout)


def main() -> int:
    ZIPS_DIR.mkdir(parents=True, exist_ok=True)
    built: list[Path] = []
    for zname, clips in MEMBER_BUNDLES.items():
        zp = build_member_zip(zname, clips)
        built.append(zp)
        print(f"Built {zp.name}: {zp.stat().st_size / (1024*1024):.2f} MB ({len(clips)} clips)", flush=True)

    full_zip = Path("workspace/day20_team_dataset_A048.zip")
    all_files = [full_zip, *built]

    folder_id, folder_link = create_folder("Day20-Team-A048-Dataset")
    print(f"Folder created & shared: {folder_link} (id={folder_id})", flush=True)

    uploaded = []
    for p in all_files:
        info = upload_file(p, folder_id)
        uploaded.append(info)
        print(f"  Uploaded {info['name']}: {info.get('webViewLink')}", flush=True)

    out_json = Path("workspace/quality/gws_drive_links.json")
    out_json.write_text(
        json.dumps({"folder_id": folder_id, "folder_link": folder_link, "files": uploaded}, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
