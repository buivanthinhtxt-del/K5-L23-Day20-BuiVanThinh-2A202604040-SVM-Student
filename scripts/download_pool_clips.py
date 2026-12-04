# @status: ACTIVE_SSOT
# @ttl: permanent
# @owner: phamphunguyenhung
# @created: 2026-12-04
# @expires: never
"""Download, verify, extract frames, and build contact sheets for assigned Day 20 clips."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

URL_RE = re.compile(r"https?://(?:youtu\.be/|www\.youtube\.com/watch\?v=)[^\s|,\"]+")


def clean_youtube_url(raw: str) -> str:
    m = URL_RE.search(raw)
    if not m:
        raise ValueError(f"Không tìm thấy YouTube URL trong: {raw!r}")
    return re.sub(r"[?&]t=\d+", "", m.group(0))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_video(video_path: Path) -> dict:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return {}
    info = json.loads(res.stdout)
    vstream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    return {
        "width": int(vstream.get("width") or 0),
        "height": int(vstream.get("height") or 0),
        "frames": int(vstream.get("nb_read_frames") or 0),
        "duration_sec": float(info.get("format", {}).get("duration") or 0.0),
        "codec": str(vstream.get("codec_name") or ""),
    }


def extract_frames_and_sheet(video_path: Path, frames_dir: Path, sheet_path: Path) -> int:
    frames_dir.mkdir(parents=True, exist_ok=True)
    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(video_path),
            "-start_number",
            "0",
            "-q:v",
            "2",
            str(frames_dir / "frame_%05d.jpg"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return 0
    extracted = sorted(frames_dir.glob("frame_*.jpg"))
    if extracted:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(video_path),
                "-vf",
                "scale=256:-2,drawtext=text='f%{frame_num}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6,tile=10x5",
                "-frames:v",
                "1",
                "-q:v",
                "3",
                str(sheet_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    return len(extracted)


def process_clip(
    row: dict[str, str],
    out_dir: Path,
    frames_root: Path,
    sheets_dir: Path,
    force: bool = False,
) -> dict[str, str]:
    clip_id = row["clip_id"].strip()
    out_file = out_dir / f"{clip_id}.mp4"
    frames_dir = frames_root / clip_id
    sheet_path = sheets_dir / f"{clip_id}.jpg"
    start = int(float(row["cut_start"].strip()))
    end = start + 11
    url = clean_youtube_url(row["source"])

    need_download = force or not out_file.is_file()
    if not need_download:
        meta = probe_video(out_file)
        if meta.get("frames") != 50 or meta.get("width") != 1280:
            need_download = True

    if need_download:
        with tempfile.TemporaryDirectory(prefix=f"{clip_id}_") as tmp_dir:
            tmp_tpl = str(Path(tmp_dir) / f"{clip_id}.%(ext)s")
            dl_cmd = [
                "yt-dlp",
                "--js-runtimes",
                "node",
                "--remote-components",
                "ejs:github",
                "--no-playlist",
                "--quiet",
                "--no-warnings",
                "--retries",
                "2",
                "--download-sections",
                f"*{start}-{end}",
                "-f",
                "bestvideo[height<=1080][protocol^=m3u8]/best[height<=1080][protocol^=m3u8]/bestvideo[height<=1080]",
                "-o",
                tmp_tpl,
                url,
            ]
            dl = subprocess.run(dl_cmd, capture_output=True, text=True, check=False)
            downloaded = list(Path(tmp_dir).glob(f"{clip_id}.*"))
            if dl.returncode != 0 or not downloaded:
                return {
                    "clip_id": clip_id,
                    "status": "FAILED",
                    "error": f"yt-dlp: {dl.stderr.strip()[:160]}",
                    "file_path": str(out_file),
                    "size_bytes": "0",
                    "width": "0",
                    "height": "0",
                    "frames": "0",
                    "extracted_frames": "0",
                    "duration_sec": "0",
                    "sha256": "",
                }

            ff_cmd = [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(downloaded[0]),
                "-t",
                "10",
                "-vf",
                "fps=5,scale=1280:-2",
                "-an",
                "-c:v",
                "libx264",
                "-crf",
                "20",
                str(out_file),
            ]
            ff = subprocess.run(ff_cmd, capture_output=True, text=True, check=False)
            if ff.returncode != 0:
                return {
                    "clip_id": clip_id,
                    "status": "FAILED",
                    "error": f"ffmpeg: {ff.stderr.strip()[:160]}",
                    "file_path": str(out_file),
                    "size_bytes": "0",
                    "width": "0",
                    "height": "0",
                    "frames": "0",
                    "extracted_frames": "0",
                    "duration_sec": "0",
                    "sha256": "",
                }

    meta = probe_video(out_file)
    if not out_file.is_file() or out_file.stat().st_size == 0 or meta.get("frames") != 50:
        return {
            "clip_id": clip_id,
            "status": "FAILED",
            "error": f"invalid probe: {meta}",
            "file_path": str(out_file),
            "size_bytes": str(out_file.stat().st_size if out_file.is_file() else 0),
            "width": str(meta.get("width", 0)),
            "height": str(meta.get("height", 0)),
            "frames": str(meta.get("frames", 0)),
            "extracted_frames": "0",
            "duration_sec": str(meta.get("duration_sec", 0)),
            "sha256": "",
        }

    n_extracted = extract_frames_and_sheet(out_file, frames_dir, sheet_path)
    digest = sha256_file(out_file)
    return {
        "clip_id": clip_id,
        "status": "VERIFIED_DOWNLOAD" if n_extracted == 50 else "PARTIAL",
        "error": "",
        "file_path": str(out_file),
        "size_bytes": str(out_file.stat().st_size),
        "width": str(meta["width"]),
        "height": str(meta["height"]),
        "frames": str(meta["frames"]),
        "extracted_frames": str(n_extracted),
        "duration_sec": f"{meta['duration_sec']:.2f}",
        "sha256": digest,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path("submission/clip_metadata.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/clips"))
    parser.add_argument("--frames-dir", type=Path, default=Path("workspace/official_temporal"))
    parser.add_argument("--sheets-dir", type=Path, default=Path("workspace/contact_sheets"))
    parser.add_argument("--manifest", type=Path, default=Path("workspace/manifests/clip_verification.csv"))
    parser.add_argument("--clips", nargs="*", help="Optional subset of clip_ids to download")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    for tool in ("yt-dlp", "ffmpeg", "ffprobe", "node"):
        if shutil.which(tool) is None:
            print(f"[ERROR] Missing required tool in PATH: {tool}", file=sys.stderr)
            return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if args.clips:
        wanted = set(args.clips)
        rows = [r for r in rows if r["clip_id"].strip() in wanted]

    print(f"Downloading & verifying {len(rows)} clips (workers={args.workers})...", flush=True)
    results: list[dict[str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(process_clip, r, args.out_dir, args.frames_dir, args.sheets_dir, args.force) for r in rows]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            print(
                f"[{res['status']}] {res['clip_id']} | {res['width']}x{res['height']} | "
                f"frames={res['frames']} | extracted={res['extracted_frames']} | "
                f"size={res['size_bytes']}B | {res['error']}",
                flush=True,
            )

    results.sort(key=lambda r: r["clip_id"])
    fieldnames = [
        "clip_id", "status", "file_path", "size_bytes", "width", "height",
        "frames", "extracted_frames", "duration_sec", "sha256", "error",
    ]
    with args.manifest.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(results)

    ok = sum(1 for r in results if r["status"] == "VERIFIED_DOWNLOAD")
    print(f"Done: {ok}/{len(results)} VERIFIED_DOWNLOAD. Manifest: {args.manifest}", flush=True)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
