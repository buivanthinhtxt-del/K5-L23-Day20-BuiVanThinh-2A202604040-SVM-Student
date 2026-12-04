# Exit ticket và retro · Day 20

Nếu Coach thu trong repo, sao chép mẫu vào `submission/exit_ticket_retro.md`. Mỗi thành viên điền phần tự chấm dưới tên tài khoản GitHub của mình. Nhóm trả lời retro một lần. Nếu Coach phát form, dùng câu hỏi và nơi nộp do Coach cung cấp.

## Tự chấm (7 điểm)

### `phamphunguyenhung`
1. **Chỉ số đồng thuận nào thay đổi rõ nhất từ v0 sang v1? Ghi cả hai giá trị.**
   - Ở vòng `v0` (`clip_086`, 3 annotator `phamphunguyenhung`, `hungtth`, `ngxuanviet`), hai chỉ số thấp nhất là `lane.color` (`α = 0,253`, CI 95% `[0,169; 0,320]`; kappa `0,00` ở 2/3 cặp) và `traffic_sign.group` (`α = 0,515`, CI 95% `[0,434; 0,593]`; kappa `0,36` ở 2/3 cặp).
   - Ở vòng `v1`, `phamphunguyenhung` đã cập nhật `clip_086` (`track #5` `traffic_sign` f0–f41 sang `group=information`, giữ `L1` `color=yellow`); số liệu `v1` toàn nhóm sẽ được cập nhật ngay khi `hungtth`, `ngxuanviet` và `team-gold` đẩy đủ XML `v1` (`[chờ iaa_report.md v1]`).
2. **Quy tắc hoặc ca biên nào khó xử lý nhất? Ghi Rule ID hoặc CR ID và một clip/frame minh họa.**
   - Ca biên `EC-01` (`CR-A048-01`, `R-LANE-01` / `R-A048-05`) trên `clip_086` f0–f49: vạch liền tim đường phân chia 2 chiều xe ngược chiều bị ánh đèn đường ban đêm làm bạc màu nên dễ nhầm giữa `yellow` và `white`; ngoài ra có `EC-02` (`CR-A048-02`, `R-SIGN-01` / `R-A048-04`) trên `clip_086` f0–f40 (biển chỉ dẫn chữ nhật nền xanh/trắng: `information` vs `other`).
3. **Nhóm quyết định Release, Hold hay Rework? Dẫn cỡ mẫu và số liệu QC giải thích quyết định.**
   - Hiện tại đã trích mẫu sơ bộ **30 nhãn** trên 3 clip `v1` của `phamphunguyenhung` (`clip_086`: 10 nhãn, `0` ứng viên QCV; `clip_158`: 10 nhãn, `5` ứng viên `QCV-21` chờ xác nhận CVAT; `clip_224`: 10 nhãn, `5` ứng viên `QCV-23` chờ xác nhận CVAT) trong `submission/qc2_sheet.csv`. Quyết định cuối (`✓ Release`, `⏸ Hold`, hay `↻ Rework`) sẽ chốt sau khi đủ ≥ 60 nhãn trên cả 7 clip bắt buộc và chạy `gold_compare` (`[chờ gold_report.md]`).

## Retro nhóm (3 điểm)

1. **Bước nào trong quy trình nhóm muốn giữ lại? Vì sao?**
   - Giữ bước chạy tự động `svmlab.iaa_video` và `svmlab.check_tracks` ngay sau vòng `v0` trên `clip_086`, vì giúp phát hiện ngay bằng số liệu cụ thể (`α lane.color = 0,253`, `α traffic_sign.group = 0,515`, `1 ID switch` của `ngxuanviet`, độ lệch polyline TB `6,0–7,4 px`) để viết CR có căn cứ thay vì tranh luận cảm tính.
2. **Bước nào khiến nhóm mất thời gian hoặc bất đồng nhiều nhất? Nêu một tình huống cụ thể.**
   - Mất thời gian nhất là thống nhất thuộc tính ở cảnh ban đêm (`clip_086` f0–f49: `lane.color` `yellow` vs `white` và `traffic_sign.group` `information` vs `other` ở `f0–f40`) và xử lý khác biệt schema giữa `cvat/labels_v0.json` với `cvat/labels.json` chuẩn `Road v2.0`.
3. **Lần sau nhóm sẽ đổi việc gì và ai sẽ phụ trách?**
   - Lần sau sẽ khóa 1 file `cvat/labels.json` duy nhất trước khi mở task CVAT (`buivanthinhtxt-del` kiểm schema bằng `selftest.py`), thống nhất quy ước bí danh (`<team>_<clip>_<github_user>.xml`) từ đầu, và chốt guideline ngắn gọn kèm ảnh mẫu cho cảnh ban đêm trước khi gán vòng 1 (`Hung-1812` phụ trách).
