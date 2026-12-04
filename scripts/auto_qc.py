# @status: ACTIVE_SSOT
# @ttl: permanent
# @owner: solo-factory
# @created: 2026-12-04
# @expires: never
"""Automated QC Engine cho Solo Road Annotation Factory (Day 20).

Tai su dung truc tiep cac module chinh thuc trong `svmlab` (khong sua doi thuat toan
cham diem chinh thuc) de:
1. Quet hang loat XML CVAT for video 1.1: QCV-21..24 + kiem tra bien toa do / hinh hoc suy bien.
2. Xep hang frame can uu tien kiem tra (Frame Review Ranking).
3. Khai thac bat dong (Disagreement Mining) giua 2+ ban XML tren cung overlap clip.
4. Sinh danh sach ung vien Phieu QC 2 (`qc2_sheet.csv`) rai deu dau/giua/cuoi clip (muc tieu 60-100 nhan)
   de con nguoi mo CVAT xac nhan.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from svmlab import check_tracks, geometry, matching, taxonomy
from svmlab.cvat_video import CvatFormatError, Shape, Track, Video, load


@dataclass
class GeoIssue:
    code: str
    severity: str
    track: int
    label: str
    frame: int
    detail: str


def check_geometry_bounds(v: Video) -> list[GeoIssue]:
    """Kiem tra toa do vuot khung anh, box/polygon suy bien, hoac lop ngoai Road v2.0."""
    issues: list[GeoIssue] = []
    allowed = set(taxonomy.LABELS)
    forbidden = set(taxonomy.FORBIDDEN_LABELS)
    for t in v.tracks:
        if t.label in forbidden:
            f0 = t.frames[0] if t.frames else 0
            issues.append(GeoIssue("GEO-CLASS", "chính", t.id, t.label, f0,
                                   f"Lop cam '{t.label}' (chi gan phan tu duong)"))
        elif t.label not in allowed:
            f0 = t.frames[0] if t.frames else 0
            issues.append(GeoIssue("GEO-CLASS", "chính", t.id, t.label, f0,
                                   f"Lop ngoai taxonomy Road v2.0: '{t.label}'"))

        for f, s in t.shapes.items():
            if s.kind == "rectangle":
                if len(s.points) < 2:
                    issues.append(GeoIssue("GEO-DEGEN", "chính", t.id, t.label, f, "Box thieu diem"))
                    continue
                (x1, y1), (x2, y2) = s.points[0], s.points[1]
                if x2 - x1 <= 1.0 or y2 - y1 <= 1.0:
                    issues.append(GeoIssue("GEO-DEGEN", "nhẹ", t.id, t.label, f,
                                           f"Box qua nho ({x2-x1:.1f}x{y2-y1:.1f} px)"))
            elif s.kind == "polyline" and len(s.points) < 2:
                issues.append(GeoIssue("GEO-DEGEN", "chính", t.id, t.label, f, "Polyline < 2 diem"))
            elif s.kind == "polygon" and len(s.points) < 3:
                issues.append(GeoIssue("GEO-DEGEN", "chính", t.id, t.label, f, "Polygon < 3 diem"))

            if v.width > 0 and v.height > 0:
                oob = [
                    (x, y) for (x, y) in s.points
                    if x < -2.0 or y < -2.0 or x > v.width + 2.0 or y > v.height + 2.0
                ]
                if oob:
                    issues.append(GeoIssue("GEO-OOB", "nhẹ", t.id, t.label, f,
                                           f"{len(oob)} diem vuot khung {v.width}x{v.height}"))
    return issues


def rank_frames(v: Video, findings: list[check_tracks.Finding], geo_issues: list[GeoIssue]) -> list[dict]:
    """Xep hang cac frame can uu tien mo CVAT kiem tra."""
    scores: dict[int, dict] = {}
    for f in findings:
        entry = scores.setdefault(f.frame, {"frame": f.frame, "score": 0, "issues": []})
        w = 3 if f.severity == "chính" else 1
        entry["score"] += w
        entry["issues"].append({"code": f.code, "severity": f.severity, "track": f.track, "label": f.label, "detail": f.detail})
    for g in geo_issues:
        entry = scores.setdefault(g.frame, {"frame": g.frame, "score": 0, "issues": []})
        w = 3 if g.severity == "chính" else 1
        entry["score"] += w
        entry["issues"].append({"code": g.code, "severity": g.severity, "track": g.track, "label": g.label, "detail": g.detail})
    return sorted(scores.values(), key=lambda x: (-x["score"], x["frame"]))


def mine_disagreements(xml_paths: list[Path], iou: float = 0.5, polyline_px: float = 20.0) -> list[dict]:
    """Tim frame va track bat dong giua >= 2 ban XML tren cung overlap clip."""
    if len(xml_paths) < 2:
        return []
    videos = [(p.stem, load(p)) for p in xml_paths]
    disagreements: list[dict] = []

    for i in range(len(videos)):
        for j in range(i + 1, len(videos)):
            name_a, va = videos[i]
            name_b, vb = videos[j]
            pair_res = matching.compare(va, vb, iou_thr=iou, poly_px=polyline_px)

            matched_a: set[tuple[int, int]] = set()
            matched_b: set[tuple[int, int]] = set()
            for m in pair_res.matches:
                matched_a.add((m.frame, m.track_a))
                matched_b.add((m.frame, m.track_b))
                for attr in taxonomy.mutable_attributes(m.label) + [
                    a for a in ("style", "color", "group") if a in m.shape_a.attributes or a in m.shape_b.attributes
                ]:
                    va_attr = m.shape_a.attributes.get(attr, "")
                    vb_attr = m.shape_b.attributes.get(attr, "")
                    if va_attr and vb_attr and va_attr != vb_attr:
                        disagreements.append({
                            "frame": m.frame, "pair": f"{name_a} vs {name_b}", "type": "attribute_mismatch",
                            "label": m.label, "track_a": m.track_a, "track_b": m.track_b,
                            "detail": f"{m.label}.{attr}: {name_a}='{va_attr}' vs {name_b}='{vb_attr}'"
                        })

            for t in va.tracks:
                for f in t.frames:
                    if (f, t.id) not in matched_a:
                        disagreements.append({
                            "frame": f, "pair": f"{name_a} vs {name_b}", "type": "missing_in_b",
                            "label": t.label, "track_a": t.id, "track_b": None,
                            "detail": f"{name_a} co #{t.id} ({t.label}) nhung {name_b} khong khop"
                        })
            for t in vb.tracks:
                for f in t.frames:
                    if (f, t.id) not in matched_b:
                        disagreements.append({
                            "frame": f, "pair": f"{name_a} vs {name_b}", "type": "missing_in_a",
                            "label": t.label, "track_a": None, "track_b": t.id,
                            "detail": f"{name_b} co #{t.id} ({t.label}) nhung {name_a} khong khop"
                        })
    return sorted(disagreements, key=lambda d: (d["frame"], d["label"], d["type"]))


def infer_clip_id(xml_path: Path, v: Video) -> str:
    if v.source_clip:
        return v.source_clip
    parts = xml_path.stem.split("_")
    for idx, part in enumerate(parts):
        if part.startswith("clip") and idx + 1 < len(parts):
            return f"{part}_{parts[idx + 1]}"
        if part.startswith("clip"):
            return part
    return xml_path.stem


def generate_qc2_candidates(
    videos: list[tuple[Path, Video, list[check_tracks.Finding]]],
    target_samples: int = 80,
) -> list[dict]:
    """Tao danh sach ung vien QC rai deu dau/giua/cuoi clip, uu tien kem cac ca nghi ngo."""
    if not videos:
        return []
    per_clip = max(1, (target_samples + len(videos) - 1) // len(videos))
    rows: list[dict] = []
    idx = 1

    for path, v, findings in videos:
        clip = infer_clip_id(path, v)
        finding_map: dict[tuple[int, int], check_tracks.Finding] = {}
        for f in findings:
            finding_map.setdefault((f.frame, f.track), f)

        # Lay mau rai deu dau/giua/cuoi + cac frame co finding
        all_labels: list[tuple[int, Track]] = []
        for t in v.tracks:
            for fr in t.frames:
                all_labels.append((fr, t))
        if not all_labels:
            continue

        all_labels.sort(key=lambda x: (x[0], x[1].id))
        chosen: list[tuple[int, Track]] = []
        seen_keys: set[tuple[int, int]] = set()

        # Uu tien dua toi da 50% so mau cua clip la cac ca co finding de reviewer kiem tra
        for fr, t in all_labels:
            if (fr, t.id) in finding_map and len(chosen) < max(1, per_clip // 2):
                chosen.append((fr, t))
                seen_keys.add((fr, t.id))

        # Bo sung deu theo buoc nhay tren toan clip
        step = max(1, len(all_labels) // max(1, per_clip))
        for pos in range(0, len(all_labels), step):
            if len(chosen) >= per_clip:
                break
            fr, t = all_labels[pos]
            if (fr, t.id) not in seen_keys:
                chosen.append((fr, t))
                seen_keys.add((fr, t.id))

        # Neu van thieu, lay them tu dau danh sach
        for fr, t in all_labels:
            if len(chosen) >= per_clip:
                break
            if (fr, t.id) not in seen_keys:
                chosen.append((fr, t))
                seen_keys.add((fr, t.id))

        for fr, t in sorted(chosen, key=lambda x: (x[0], x[1].id)):
            cand = finding_map.get((fr, t.id))
            rows.append({
                "label_id": f"QC-{idx:03d}",
                "clip": clip,
                "frame": fr,
                "track_id": t.id,
                "label": t.label,
                "qc_code": cand.code if cand else "",
                "severity": cand.severity if cand else "",
                "rule_id": "",
                "ambiguous_pending": "no",
                "note": f"[AUTO-CANDIDATE - CAN XAC NHAN CVAT] {cand.detail}" if cand else "[AUTO-SAMPLE]",
            })
            idx += 1

    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Automated QC Engine cho Solo Road Annotation Factory (Day 20).")
    ap.add_argument("files", nargs="+", help="Cac file CVAT for video 1.1 XML can kiem tra")
    ap.add_argument("--compare", action="store_true", help="Khai thac bat dong giua cac file (cung overlap clip)")
    ap.add_argument("--json", help="Ghi bao cao JSON tong hop")
    ap.add_argument("--qc2-out", help="Xuat file CSV ung vien Phieu QC 2")
    ap.add_argument("--target-samples", type=int, default=80, help="So mau muc tieu cho Phieu QC 2 (mac dinh 80)")
    args = ap.parse_args(argv)

    xml_paths = [Path(f) for f in args.files]
    loaded: list[tuple[Path, Video, list[check_tracks.Finding]]] = []
    report_files: list[dict] = []

    for p in xml_paths:
        try:
            v = load(p)
        except CvatFormatError as exc:
            print(f"[LOI] {p}: {exc}", file=sys.stderr)
            return 2
        findings = check_tracks.run_checks(v)
        geo = check_geometry_bounds(v)
        ranked = rank_frames(v, findings, geo)
        loaded.append((p, v, findings))
        report_files.append({
            "file": p.name,
            "clip": infer_clip_id(p, v),
            "tracks": len(v.tracks),
            "track_frames": v.track_frames(),
            "n_frames": v.n_frames,
            "qcv_counts": {c: sum(f.code == c for f in findings) for c in check_tracks.SEVERITY},
            "geo_issues_count": len(geo),
            "findings": [asdict(f) | {"severity": f.severity} for f in findings],
            "geo_issues": [asdict(g) for g in geo],
            "top_frames_to_review": ranked[:15],
        })

    disagreements = mine_disagreements(xml_paths) if args.compare and len(xml_paths) >= 2 else []

    if args.qc2_out:
        rows = generate_qc2_candidates(loaded, target_samples=args.target_samples)
        out_path = Path(args.qc2_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["label_id", "clip", "frame", "track_id", "label", "qc_code", "severity", "rule_id", "ambiguous_pending", "note"],
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"Da ghi {len(rows)} ung vien QC2 vao {out_path}")

    summary = {
        "files": report_files,
        "disagreements_count": len(disagreements),
        "disagreements": disagreements[:100],
    }

    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Da ghi JSON tong hop vao {args.json}")
    else:
        for rf in report_files:
            print(f"- {rf['file']} ({rf['clip']}): {rf['tracks']} tracks, {rf['track_frames']} track-frames | "
                  f"QCV={rf['qcv_counts']} | Geo={rf['geo_issues_count']}")
        if disagreements:
            print(f"- Disagreements mined: {len(disagreements)} (top 5 frames: "
                  f"{sorted({d['frame'] for d in disagreements})[:5]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
