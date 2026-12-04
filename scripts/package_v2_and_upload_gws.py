# @status: ACTIVE_SSOT
# @ttl: 14d
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: 2026-12-18
"""Stage 4: Build 1 Master V2 ZIP + 5 separate member V2 ZIPs with REVIEW_FIRST.md, upload via gws, and save links."""
from __future__ import annotations

import json
import subprocess
import zipfile
from pathlib import Path

PKG_DIR = Path("workspace/day20_team_dataset_A048")
ZIPS_DIR = Path("workspace/zips_v2")
FOLDER_ID = "1ltmCDMNX0VhbzyuACSMQlB1Q_voE3AL7"
GWS_CMD = r"C:\Users\ppnh1\AppData\Roaming\npm\gws.cmd"

MEMBERS = {
    "A048_THINH_PRELABEL_V2.zip": {
        "member": "Bùi Văn Thịnh (`buivanthinhtxt-del`)",
        "role": "Data Lead + Slide",
        "clips": ["clip_086"],
        "est_min": "30–35 phút",
        "notes": "Quản lý repo, chạy script (`check_tracks`, `iaa_video`, `gold_compare`, `verify`), rà soát `clip_086` overlap và chuẩn bị `present.pdf`.",
    },
    "A048_LONG_PRELABEL_V2.zip": {
        "member": "Trần Nguyễn Phi Long (`CybevisKeishaa`)",
        "role": "Annotator 3 (`long`) → Reviewer / QA Lead",
        "clips": ["clip_086", "clip_152", "clip_226"],
        "est_min": "40–45 phút",
        "notes": "Gán độc lập overlap `clip_086`, hoàn thiện `clip_152` & `clip_226`, phân xử `A048_clip_086_team-gold.xml`, chốt `qc2_sheet.csv` và `decision.md`.",
    },
    "A048_VIET_PRELABEL_V2.zip": {
        "member": "Nguyễn Xuân Việt (`ngxuanviet`)",
        "role": "Annotator 1 (`viet`) → QC chéo",
        "clips": ["clip_086", "clip_349", "clip_083"],
        "est_min": "40–45 phút",
        "notes": "Task 2 Pre-label (`clip_349` + `prelabel_report.md`), gán độc lập overlap `clip_086`, hoàn thiện `clip_349` & `clip_083`.",
    },
    "A048_HUNG_NGUYEN_PRELABEL_V2.zip": {
        "member": "Phạm Phú Nguyễn Hưng (`phamphunguyenhung`)",
        "role": "Annotator 2 (`hung`) → QC chéo",
        "clips": ["clip_086", "clip_158", "clip_224"],
        "est_min": "40–45 phút",
        "notes": "Gán độc lập overlap `clip_086`, hoàn thiện `clip_158` & `clip_224`, tổng hợp `edge_cases.csv`.",
    },
    "A048_HUNG_THANH_PRELABEL_V2.zip": {
        "member": "Trần Thành Hùng (`Hung-1812`)",
        "role": "Guideline Owner",
        "clips": ["clip_086"],
        "est_min": "30–35 phút",
        "notes": "Hoàn thiện `guideline_v0.pdf`, `guideline_v1.pdf`, `changelog.md`, gửi CR ở Task 5, cập nhật `cr_form.csv` và đối chiếu `clip_086`.",
    },
}

ALL_CLIPS = ["clip_086", "clip_083", "clip_152", "clip_158", "clip_224", "clip_226", "clip_349"]


def make_review_first_md(zname: str, cfg: dict) -> str:
    clips_str = ", ".join(cfg["clips"])
    return "\n".join([
        f"# REVIEW_FIRST · {cfg['member']}",
        "",
        f"- **Vai trò:** {cfg['role']}",
        f"- **Clip được giao:** {clips_str}",
        f"- **Thời gian review ước tính:** {cfg['est_min']}",
        f"- **Nhiệm vụ:** {cfg['notes']}",
        "",
        "## Hướng dẫn import CVAT nhanh (5 bước)",
        "1. Tạo task CVAT (tên đúng `clip_XXX`, ví dụ `clip_086`), upload file `official_temporal/<clip>.mp4`.",
        "2. Menu **Actions → Upload annotations → CVAT 1.1**, chọn `prelabel/<clip>_prelabel.xml`.",
        "3. Mở `guideline_v0.md` (5 lớp: `lane`, `road_curb`, `crosswalk`, `traffic_sign`, `traffic_light`).",
        "4. Kiểm tra ưu tiên: `traffic_light.color` (tránh flicker QCV-22), biển báo nhỏ ở xa, và tinh chỉnh điểm đầu/cuối `lane` / `road_curb`.",
        "5. Export **CVAT for video 1.1** theo đúng tên `A048_<clip>_<ten>.xml` vào `submission/cvat_export/`.",
        "",
    ])


def build_zip(zname: str, clips: list[str], review_md: str | None = None) -> Path:
    ZIPS_DIR.mkdir(parents=True, exist_ok=True)
    out = ZIPS_DIR / zname
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for doc in ("session.md", "clip_metadata.csv", "guideline_v0.md"):
            p = PKG_DIR / doc
            if p.is_file():
                zf.write(p, doc)
        labels_json = Path("cvat/labels.json")
        if labels_json.is_file():
            zf.write(labels_json, "cvat/labels.json")
        for rep in ("prelabel_audit.md", "correction_cost.csv", "tracking_audit.json", "release_decision.json"):
            rp = Path("reports") / rep
            if rp.is_file():
                zf.write(rp, f"reports/{rep}")
        for sub in ("manifests", "quality"):
            for p in sorted((PKG_DIR / sub).rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(PKG_DIR))
        for cid in clips:
            mp4 = PKG_DIR / "official_temporal" / f"{cid}.mp4"
            if mp4.is_file():
                zf.write(mp4, f"official_temporal/{cid}.mp4")
            xml = Path("submission/prelabel") / f"{cid}_prelabel.xml"
            if xml.is_file():
                zf.write(xml, f"prelabel/{cid}_prelabel.xml")
            sheet = PKG_DIR / "contact_sheets" / f"{cid}.jpg"
            if sheet.is_file():
                zf.write(sheet, f"contact_sheets/{cid}.jpg")
            for fr in sorted((PKG_DIR / "frames" / cid).glob("*.jpg")):
                zf.write(fr, f"frames/{cid}/{fr.name}")
        if review_md:
            zf.writestr("REVIEW_FIRST.md", review_md.encode("utf-8"))
    return out


def upload_gws(local_path: Path) -> dict:
    body = json.dumps({"name": local_path.name, "parents": [FOLDER_ID]})
    res = subprocess.run(
        [GWS_CMD, "drive", "files", "create", "--upload", str(local_path), "--json", body, "--params", '{"fields":"id,name,size,webViewLink"}'],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"gws upload failed for {local_path.name}: {res.stdout}\n{res.stderr}")
    idx = res.stdout.find("{")
    return json.loads(res.stdout[idx:])


def main() -> int:
    built: list[Path] = []
    built.append(build_zip("A048_MASTER_PRELABEL_V2.zip", ALL_CLIPS))
    for zname, cfg in MEMBERS.items():
        built.append(build_zip(zname, cfg["clips"], make_review_first_md(zname, cfg)))

    uploaded = []
    for p in built:
        sz_mb = p.stat().st_size / (1024 * 1024)
        print(f"Built {p.name} ({sz_mb:.2f} MB), uploading...", flush=True)
        info = upload_gws(p)
        uploaded.append(info)
        print(f"  Uploaded {info['name']}: {info['webViewLink']} (id={info['id']})", flush=True)

    Path("reports/gws_v2_links.json").write_text(json.dumps(uploaded, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
