# Nhóm Day 20

- Level học: L2
- Hình thức: nhóm
- Mã nhóm hoặc mã cá nhân Coach cấp: A048
- Làm cá nhân: không áp dụng

| Tài khoản GitHub | Vai vòng 1 → vòng 2 | Phần việc hoặc tệp phụ trách |
|---|---|---|
| `buivanthinhtxt-del` (Bùi Văn Thịnh - Nhóm trưởng) | Data Lead + Slide | Quản lý repo, `session.md`, `clip_metadata.csv`, chạy script (`check_tracks`, `iaa_video`, `gold_compare`, `verify`), `present.pdf` |
| `Hung-1812` (Trần Thành Hùn) | Guideline Owner | `guideline_v0.pdf`, `guideline_v1.pdf`, `changelog.md`, gửi CR ở Task 5, cập nhật `cr_ids.txt` / `cr_form.csv` |
| `ngxuanviet` (Nguyễn Xuân Việt) | Annotator 1 (`viet`) → QC chéo | Task 2 Pre-label (`clip_349` + `prelabel_report.md`), gán `clip_086` (v0, v1), `clip_349`, `clip_083` |
| `phamphunguyenhung` (Phạm Phú Nguyễn Hưng) | Annotator 2 (`hung`) → QC chéo | Gán `clip_086` (v0, v1), `clip_158`, `clip_224`; tổng hợp `edge_cases.csv` |
| `CybevisKeishaa` (Trần Nguyễn Phi Long) | Annotator 3 (`long`) → Reviewer / QA Lead | Gán `clip_086` (v0, v1), `clip_152`, `clip_226`; phân xử `A048_clip_086_team-gold.xml`, chốt `qc2_sheet.csv` và `decision.md` |

Nếu lớp yêu cầu đối chiếu MSSV, điền thông tin đó qua kênh nộp của lớp (không ghi vào repo public).

## Bộ dữ liệu Pre-label V2 (Google Drive — Nhóm A048, mỗi thành viên 1 ZIP riêng)

- **Folder chung:** https://drive.google.com/drive/folders/1ltmCDMNX0VhbzyuACSMQlB1Q_voE3AL7
- **Master V2 (`A048_MASTER_PRELABEL_V2.zip`, 128.97 MB — đủ 7 clip + `cvat/labels.json` + reports):** https://drive.google.com/file/d/1N1W0Cun1yAhEj-sx5ycCspDZlNqyOc4Y/view?usp=drivesdk
- *Lưu ý nguồn:* Nhóm tự cắt 7 clip từ `submission/clip_metadata.csv` và tự chạy AI pre-label V2 (`submission/prelabel/*_prelabel.xml`) làm baseline chính thức cho Task 2 (`prelabel_acceptance`) và import CVAT. Các file V1 trước đó đã `SUPERSEDED`.

| Thành viên | Gói ZIP V2 riêng | Clip trong gói | Link Google Drive |
|---|---|---|---|
| `buivanthinhtxt-del` (Bùi Văn Thịnh) | `A048_THINH_PRELABEL_V2.zip` (16.27 MB) | `clip_086` + manifests + reports + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1zv9My3f-bfSu_DFCZ2ehKEtQbfKGYjDa/view?usp=drivesdk |
| `CybevisKeishaa` (Trần Nguyễn Phi Long) | `A048_LONG_PRELABEL_V2.zip` (56.67 MB) | `clip_086`, `clip_152`, `clip_226` + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1XcuTHVvDKxutA-6TwCxKlWBFN_INvzKU/view?usp=drivesdk |
| `ngxuanviet` (Nguyễn Xuân Việt) | `A048_VIET_PRELABEL_V2.zip` (51.35 MB) | `clip_086`, `clip_349`, `clip_083` + `REVIEW_FIRST.md` | https://drive.google.com/file/d/14Zm3gevKKceGZC24U3IXokJHm3GrIac7/view?usp=drivesdk |
| `phamphunguyenhung` (Phạm Phú Nguyễn Hưng) | `A048_HUNG_NGUYEN_PRELABEL_V2.zip` (53.50 MB) | `clip_086`, `clip_158`, `clip_224` + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1bMCTT-MT4r68wJH2d-CO5A9Anxlt13Sk/view?usp=drivesdk |
| `Hung-1812` (Trần Thành Hùng) | `A048_HUNG_THANH_PRELABEL_V2.zip` (16.27 MB) | `clip_086` + guideline + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1RmItUBpDgN1hO076ERor8DMZ0QcMNK6o/view?usp=drivesdk |
