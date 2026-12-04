# IAA v0 · clip_086 · Nhóm A048 · 3 annotator (hung, hungtth, ngxuanviet)

> Số liệu kiểm chéo, tính bằng script riêng theo ngưỡng README: box ghép theo IoU ≥ 0,5; polyline ghép khi độ lệch ≤ 20 px; α danh nghĩa với CI 95% bootstrap 1000 lần. Số nộp bài phải lấy từ `python -m svmlab.iaa_video`. Hai bên có thể lệch nhau ở chữ số thập phân thứ hai.

## 1. Tổng quan track

| Annotator | traffic_sign | lane | road_curb | Ghi chú |
|---|---|---|---|---|
| hung | 2 track | 2 (L1 vàng, R1 trắng) | 2 (trái chỉ có từ f17) | Export **thiếu** readable/visibility/side (dùng labels.json cũ) |
| hungtth | 2 track | 2 (L1 **trắng**, R1 trắng) | 2 | Track biển chỉ dẫn bị outside 1 frame ở f16 |
| ngxuanviet | 5 track | 2 (L1 vàng, R1 trắng) | 2 | Tách biển cấm thành 2 track; thêm 2 biển mà 2 bạn kia không gán |

## 2. Theo lớp (từng cặp)

| Cặp | sign F1 | lane F1 | lane lệch (px) | curb F1 | curb lệch (px) | ID switch (sign) |
|---|---|---|---|---|---|---|
| hung~hungtth | 0,948 | 0,960 | 7,12 | 0,831 | 7,88 | 0 |
| hung~ngxuanviet | 0,825 | 0,960 | 7,80 | 0,656 | 10,08 | 1 |
| hungtth~ngxuanviet | 0,844 | 0,960 | 4,57 | 0,710 | 7,45 | 1 |

Ngưỡng polyline ≤ 5 px: chỉ cặp hungtth~ngxuanviet trên lane đạt (4,57 px). Cả 3 cặp road_curb đều trượt ngưỡng (7,45–10,08 px).

## 3. Thuộc tính

| Thuộc tính | α (CI 95%) | Kappa từng cặp | Đọc |
|---|---|---|---|
| lane.position / style / kind | 1,000 | 1,00 | tin dùng |
| road_curb.side (2 người) | 1,000 | 1,00 | tin dùng |
| traffic_sign.group | 0,503 (0,429–0,583) | 1,00 · 0,36 · 0,36 | không dùng (< 0,667) |
| lane.color | 0,255 (0,145–0,367) | 0,00 · 1,00 · 0,00 | không dùng |
| lane.visibility (2 người) | 0,254 (0,046–0,437) | 0,28 | không dùng |
| traffic_sign.readable (2 người) | 0,088 (−0,126–0,316) | 0,24 | không dùng |

Flicker (đổi thuộc tính dạng nhấp nháy 1 frame): 0 ở cả 3 người. Số lần đổi thuộc tính mutable: hung 0, hungtth 3, ngxuanviet 7.

## 4. Ba bất đồng chọn phân tích (Task 4)

1. **lane.color, f0–f49 (EC-01).** hungtth gán vạch tim đường là `white`, hai bạn còn lại gán `yellow`. Ảnh tăng tương phản ở f10–f30 cho thấy vạch màu vàng, nhưng v0 không có rule cho trường hợp vạch bạc màu ban đêm. → CR-A048-01.
2. **traffic_sign.group, f0–f40 (EC-02).** Biển chữ nhật nền xanh: hai người gán `other`, một người gán `information`. → CR-A048-02.
3. **Biển cấm bị che f19–f25 (EC-03).** Bị che 7 frame, vượt ngưỡng 5 frame của v0. Theo đúng v0 thì ngxuanviet đúng (tách track); hungtth giữ cùng ID là sai v0; hung vẽ box trong lúc bị che là sai R-TRK-02. → CR-A048-03 đề xuất nâng ngưỡng lên 10 frame.

## 5. Cảnh báo về dữ liệu

- **Export của hung không cùng bộ nhãn.** Thiếu readable/visibility/side nên kappa của 3 thuộc tính này chỉ có 2 người. Cần nạp `labels_v0.json` cho project của hung trước vòng 2.
- **XML của hungtth chứa nhãn nháp do AI tạo.** 126/684 toạ độ trùng khớp tuyệt đối với `NXX_clip_086_ai-draft.xml` (các keyframe biển chỉ dẫn f25–f39 và vạch R1 f0/f20/f30). Bản này vì vậy không hoàn toàn là bản gán độc lập. Cần ghi rõ trong memo/TEAM.md, hoặc để hungtth gán lại trước khi nộp v1.
