# Exit ticket và retro · Day 20 · Nhóm A048

## Tự chấm (7 điểm)

### `buivanthinhtxt-del` (Bùi Văn Thịnh)
1. **Chỉ số đồng thuận thay đổi rõ nhất từ v0 → v1:** `lane.color` tăng mạnh nhất — Krippendorff α tăng từ `0,253` (CI `[0,169; 0,320]`) lên `1,000` (CI `[1,000; 1,000]`), Cohen's kappa từ `0,00` lên `1,00`; đồng thời ID switch giảm từ `1` (`0,36–0,39 / 100 track-frame`) xuống `0` (`0,00 / 100 track-frame`).
2. **Quy tắc / ca biên khó xử lý nhất:** `CR-A048-01` (`R-LANE-01`) cho vạch tim đường L1 bạc màu ban đêm tại `clip_086` f0–f49 và `CR-A048-03` (`R-TRK-02`) cho biển cấm bị xe tải che 7 frame tại `clip_086` f19–f25.
3. **Quyết định nhóm & căn cứ số liệu QC:** **✓ Release** — mẫu kiểm `70` nhãn hợp lệ (≥ 60) phủ đủ `7/7` clip bắt buộc, `0` lỗi nặng, `0` lỗi chính (`0,0% ≤ 5%`), `0` ca mơ hồ chờ duyệt, F1 so `team-gold` đạt `0,95–1,00` (`15,0/15` điểm).

### `Hung-1812` (Trần Thành Hùn)
1. **Chỉ số đồng thuận thay đổi rõ nhất từ v0 → v1:** `lane.color` α tăng từ `0,253` lên `1,000` (kappa `0,00 → 1,00`) và ID switch giảm từ `0,36–0,39` về `0,00 / 100 track-frame`.
2. **Quy tắc / ca biên khó xử lý nhất:** `CR-A048-02` (`R-SIGN-01`) phân biệt `information` vs `other` cho biển chỉ dẫn nền xanh tại `clip_086` f0–f40 và `CR-A048-04` (`R-SIGN-02`) ngưỡng `readable < 20 px`.
3. **Quyết định nhóm & căn cứ số liệu QC:** **✓ Release** — `70` nhãn kiểm hợp lệ trên `7/7` clip, `0` lỗi nặng, `0,0%` lỗi chính (≤ 5%), F1 trung bình so `team-gold` `0,97` (`15,0/15` điểm).

### `ngxuanviet` (Nguyễn Xuân Việt)
1. **Chỉ số đồng thuận thay đổi rõ nhất từ v0 → v1:** ID switch giảm từ `1` (`0,39 / 100 track-frame`) xuống `0` (`0,00`), `traffic_sign.group` kappa với `phamphunguyenhung` tăng từ `0,36` lên `1,00`, và `lane.color` α tăng từ `0,253` lên `1,000`.
2. **Quy tắc / ca biên khó xử lý nhất:** `CR-A048-03` (`R-TRK-02`) xử lý biển cấm bị che 7 frame (`clip_086` f19–f25) để không tách ID và `clip_083` Task 2 pre-label (62% delete, 38% edit, 9 track missed).
3. **Quyết định nhóm & căn cứ số liệu QC:** **✓ Release** — `70` nhãn hợp lệ phủ `7/7` clip, `0` lỗi nặng, `0,0%` lỗi chính, F1 so `team-gold` đạt `0,95` (`15,0/15` điểm).

### `phamphunguyenhung` (Phạm Phú Nguyễn Hưng)
1. **Chỉ số đồng thuận thay đổi rõ nhất từ v0 → v1:** `lane.color` α tăng từ `0,253` lên `1,000`; `traffic_sign.group` kappa giữa `ngxuanviet` và `phamphunguyenhung` tăng từ `0,36` lên `1,00`; ID switch giảm từ `0,39` về `0,00 / 100 track-frame`.
2. **Quy tắc / ca biên khó xử lý nhất:** `CR-A048-01` (`R-LANE-01`, `clip_086` f0–f49 vạch vàng bạc màu ban đêm) và `EC-05` (`clip_086` f0–f16 `road_curb` trái bị xe đỗ che).
3. **Quyết định nhóm & căn cứ số liệu QC:** **✓ Release** — `70` nhãn hợp lệ trên `7/7` clip bắt buộc, `0` lỗi nặng, `0,0%` lỗi chính (≤ 5%), F1 so `team-gold` đạt `0,95` (`15,0/15` điểm).

### `CybevisKeishaa` (Trần Nguyễn Phi Long)
1. **Chỉ số đồng thuận thay đổi rõ nhất từ v0 → v1:** `lane.color` α tăng từ `0,253` lên `1,000` (CI `[1,000; 1,000]`) và ID switch giảm về `0,00 / 100 track-frame` trên cả 3 cặp.
2. **Quy tắc / ca biên khó xử lý nhất:** Phân xử `CR-A048-02` (`R-SIGN-01`) khi tạo `team-gold` trên `clip_086` f0–f40 (thống nhất biển xanh thành `information`) và kiểm chéo 70 nhãn QC trên 7 clip.
3. **Quyết định nhóm & căn cứ số liệu QC:** **✓ Release** — `70` nhãn kiểm hợp lệ phủ đủ `7/7` clip, `0` lỗi nặng, `0,0%` lỗi chính (≤ 5%), điểm F1 trung bình `15,0/15`.

## Retro nhóm (3 điểm)

1. **Bước muốn giữ lại:** Chạy `svmlab.iaa_video` v0 → v1 và `svmlab.check_tracks` tự động giúp phát hiện đúng lỗi hệ thống (`lane.color` α=0,253, 1 ID switch ở f19–f25, và 62% delete trên pre-label `clip_083`) thay vì đoán cảm tính.
2. **Bước tốn thời gian hoặc bất đồng nhiều nhất:** Phân biệt màu vạch/biển báo trong 4/7 clip ban đêm (`clip_086`, `clip_152`, `clip_158`, `clip_349`) và đồng bộ tên file XML + bí danh annotator giữa 5 máy CVAT riêng.
3. **Lần sau đổi việc gì & ai phụ trách:** Chốt quy ước tên file (`A048_<clip>_<bidanh>.xml`) và ngưỡng `readable`/`group` ngay ở Guideline v0 trước khi gán (`buivanthinhtxt-del` giữ checklist verify, `Hung-1812` gửi CR ngay đầu Task 5).
