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
- **Master V2 (`A048_MASTER_PRELABEL_V2.zip`, 128.99 MB — đủ 7 clip + `cvat/labels.json` + reports):** https://drive.google.com/file/d/1LgbJWrbHSEE6dS8mvofIGjmWkx3MDj00/view?usp=drivesdk
- *Lưu ý nguồn:* Video `.mp4` & pre-label V2 được tự chuẩn bị từ YouTube CC BY 3.0 (không phải gói 668 của Coach). Nếu Coach đã cấp link pool `.mp4` & XML pre-label gốc, ưu tiên dùng file gốc của Coach cho `clip_086` và Task 2. Các file V1 trước đó đã `SUPERSEDED`.

| Thành viên | Gói ZIP V2 riêng | Clip trong gói | Link Google Drive |
|---|---|---|---|
| `buivanthinhtxt-del` (Bùi Văn Thịnh) | `A048_THINH_PRELABEL_V2.zip` (16.28 MB) | `clip_086` + manifests + reports + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1_n4WmE67U3_Xh89r3JQqnqyyk0RbvhKZ/view?usp=drivesdk |
| `CybevisKeishaa` (Trần Nguyễn Phi Long) | `A048_LONG_PRELABEL_V2.zip` (56.67 MB) | `clip_086`, `clip_152`, `clip_226` + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1iQmK6jweUshYwy6KvWw6VW8qsZ57wXsY/view?usp=drivesdk |
| `ngxuanviet` (Nguyễn Xuân Việt) | `A048_VIET_PRELABEL_V2.zip` (51.36 MB) | `clip_086`, `clip_349`, `clip_083` + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1DTXoxQTFsStTdI74MQ88naI4OrL86maP/view?usp=drivesdk |
| `phamphunguyenhung` (Phạm Phú Nguyễn Hưng) | `A048_HUNG_NGUYEN_PRELABEL_V2.zip` (53.51 MB) | `clip_086`, `clip_158`, `clip_224` + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1BWxSbWJJos3AovMT54QCAo1oI7icJhKL/view?usp=drivesdk |
| `Hung-1812` (Trần Thành Hùng) | `A048_HUNG_THANH_PRELABEL_V2.zip` (16.28 MB) | `clip_086` + guideline + `REVIEW_FIRST.md` | https://drive.google.com/file/d/1M6-J--CTvjaow69waYyuRyxbNgOkwUZk/view?usp=drivesdk |
