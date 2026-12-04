# Báo cáo đồng thuận (IAA)

- File: A048_clip_086_phamphunguyenhung.xml, A048_clip_086_hungtth.xml, A048_clip_086_ngxuanviet.xml
- Frame dùng: tất cả 50
- Ghép box/polygon khi IoU ≥ 0,50; polyline khi lệch ≤ 20 px

## phamphunguyenhung ↔ hungtth

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 98 | 2 | 2 | 0,98 | 0,98 | 0,98 | 6,4 | 0,45 |
| road_curb | polyline | 82 | 18 | 1 | 0,82 | 0,99 | 0,90 | 7,4 | 0,35 |
| traffic_sign | rectangle | 82 | 0 | 9 | 1,00 | 0,90 | 0,95 | — | — |

F1 gộp (micro): **0,94**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 98 | 1,00 | tốt (≥ 0,8) |
| lane.color | 98 | 0,00 | cần sửa quy tắc (< 0,6) |
| traffic_sign.group | 82 | 1,00 | tốt (≥ 0,8) |

ID switch: **0** trên 262 track-frame đã khớp → **0,00 / 100 track-frame**

## phamphunguyenhung ↔ ngxuanviet

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 100 | 0 | 0 | 1,00 | 1,00 | 1,00 | 7,1 | 0,33 |
| road_curb | polyline | 81 | 19 | 2 | 0,81 | 0,98 | 0,89 | 6,0 | 0,57 |
| traffic_sign | rectangle | 78 | 20 | 13 | 0,80 | 0,86 | 0,83 | — | — |

F1 gộp (micro): **0,91**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 100 | 1,00 | tốt (≥ 0,8) |
| lane.color | 100 | 1,00 | tốt (≥ 0,8) |
| traffic_sign.group | 78 | 0,36 | cần sửa quy tắc (< 0,6) |

ID switch: **1** trên 259 track-frame đã khớp → **0,39 / 100 track-frame**

## hungtth ↔ ngxuanviet

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 99 | 1 | 1 | 0,99 | 0,99 | 0,99 | 4,3 | 0,73 |
| road_curb | polyline | 100 | 0 | 0 | 1,00 | 1,00 | 1,00 | 3,3 | 0,78 |
| traffic_sign | rectangle | 76 | 22 | 6 | 0,78 | 0,93 | 0,84 | — | — |

F1 gộp (micro): **0,95**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 99 | 1,00 | tốt (≥ 0,8) |
| lane.color | 99 | 0,00 | cần sửa quy tắc (< 0,6) |
| traffic_sign.group | 76 | 0,36 | cần sửa quy tắc (< 0,6) |

ID switch: **1** trên 275 track-frame đã khớp → **0,36 / 100 track-frame**

## Krippendorff α (nominal, gộp mọi annotator)

| Thuộc tính | Số đơn vị | Số annotator | % thô | α | CI 95% (bootstrap, seed 20) | Đọc |
|---|---|---|---|---|---|---|
| traffic_light.color | 0 | 3 | — | — | — | không xác định (thiếu dữ liệu hoặc mọi người cùng một giá trị) |
| lane.style | 100 | 3 | 100,0% | 1,000 | [1,000; 1,000] | tin dùng (≥ 0,800) |
| lane.color | 100 | 3 | 66,7% | 0,253 | [0,169; 0,320] | không dùng (< 0,667) |
| traffic_sign.group | 83 | 3 | 70,9% | 0,515 | [0,434; 0,593] | không dùng (< 0,667) |

α có thể thấp dù % thô cao khi một giá trị áp đảo (vd. phần lớn đèn đỏ).
CI bootstrap lấy mẫu lại theo track-frame trong clip này. Các frame liền nhau có thể phụ thuộc nhau.

## Flicker (thuộc tính đổi giữa frame liền kề mà không phải đổi thật)

| Annotator | Flicker | Track-frame | Track có flicker |
|---|---|---|---|
| phamphunguyenhung | 0 | 274 | — |
| hungtth | 0 | 282 | — |
| ngxuanviet | 0 | 298 | — |

Đổi thật được ước lượng bằng cách bỏ đoạn ngắn hơn `--min-run` frame; nếu có file `--real-changes`, dùng file đó.
