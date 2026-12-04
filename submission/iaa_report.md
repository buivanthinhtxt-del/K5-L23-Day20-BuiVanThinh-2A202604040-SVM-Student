# Báo cáo đồng thuận (IAA) · v0 và v1

## IAA v0

- File: A048_clip_086_hungtth.xml, A048_clip_086_ngxuanviet.xml, A048_clip_086_phamphunguyenhung.xml
- Frame dùng: tất cả 50
- Ghép box/polygon khi IoU ≥ 0,50; polyline khi lệch ≤ 20 px

### hungtth ↔ ngxuanviet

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

### hungtth ↔ phamphunguyenhung

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 98 | 2 | 2 | 0,98 | 0,98 | 0,98 | 6,4 | 0,45 |
| road_curb | polyline | 82 | 1 | 18 | 0,99 | 0,82 | 0,90 | 7,4 | 0,35 |
| traffic_sign | rectangle | 82 | 9 | 0 | 0,90 | 1,00 | 0,95 | — | — |

F1 gộp (micro): **0,94**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 98 | 1,00 | tốt (≥ 0,8) |
| lane.color | 98 | 0,00 | cần sửa quy tắc (< 0,6) |
| traffic_sign.group | 82 | 1,00 | tốt (≥ 0,8) |

ID switch: **0** trên 262 track-frame đã khớp → **0,00 / 100 track-frame**

### ngxuanviet ↔ phamphunguyenhung

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 100 | 0 | 0 | 1,00 | 1,00 | 1,00 | 7,1 | 0,33 |
| road_curb | polyline | 81 | 2 | 19 | 0,98 | 0,81 | 0,89 | 6,0 | 0,57 |
| traffic_sign | rectangle | 78 | 13 | 20 | 0,86 | 0,80 | 0,83 | — | — |

F1 gộp (micro): **0,91**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 100 | 1,00 | tốt (≥ 0,8) |
| lane.color | 100 | 1,00 | tốt (≥ 0,8) |
| traffic_sign.group | 78 | 0,36 | cần sửa quy tắc (< 0,6) |

ID switch: **1** trên 259 track-frame đã khớp → **0,39 / 100 track-frame**

### Krippendorff α (nominal, gộp mọi annotator)

| Thuộc tính | Số đơn vị | Số annotator | % thô | α | CI 95% (bootstrap, seed 20) | Đọc |
|---|---|---|---|---|---|---|
| traffic_light.color | 0 | 3 | — | — | — | không xác định (thiếu dữ liệu hoặc mọi người cùng một giá trị) |
| lane.style | 100 | 3 | 100,0% | 1,000 | [1,000; 1,000] | tin dùng (≥ 0,800) |
| lane.color | 100 | 3 | 66,7% | 0,253 | [0,169; 0,314] | không dùng (< 0,667) |
| traffic_sign.group | 83 | 3 | 70,9% | 0,515 | [0,427; 0,585] | không dùng (< 0,667) |

α có thể thấp dù % thô cao khi một giá trị áp đảo (vd. phần lớn đèn đỏ).
CI bootstrap lấy mẫu lại theo track-frame trong clip này. Các frame liền nhau có thể phụ thuộc nhau.

### Flicker (thuộc tính đổi giữa frame liền kề mà không phải đổi thật)

| Annotator | Flicker | Track-frame | Track có flicker |
|---|---|---|---|
| hungtth | 0 | 282 | — |
| ngxuanviet | 0 | 298 | — |
| phamphunguyenhung | 0 | 274 | — |

Đổi thật được ước lượng bằng cách bỏ đoạn ngắn hơn `--min-run` frame; nếu có file `--real-changes`, dùng file đó.

### Tệp đầu vào (SHA-256)

- `A048_clip_086_hungtth.xml` · `40aa6cc05d721112c307628a270671dbd90603b87f99c05786c4498de8ab81f2`
- `A048_clip_086_ngxuanviet.xml` · `bdabf62708b28831378140daa2fa03063e24b3623ac9f3582c7283fb2fd5aa86`
- `A048_clip_086_phamphunguyenhung.xml` · `b416deaeb7294239c5f3b1aa0cf73987948e37c7366661b8a2647f4cda50f954`

## IAA v1

- File: A048_clip_086_hungtth.xml, A048_clip_086_ngxuanviet.xml, A048_clip_086_phamphunguyenhung.xml
- Frame dùng: tất cả 50
- Ghép box/polygon khi IoU ≥ 0,50; polyline khi lệch ≤ 20 px

### hungtth ↔ ngxuanviet

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 99 | 1 | 1 | 0,99 | 0,99 | 0,99 | 3,8 | 0,80 |
| road_curb | polyline | 100 | 0 | 0 | 1,00 | 1,00 | 1,00 | 3,4 | 0,77 |
| traffic_sign | rectangle | 76 | 22 | 6 | 0,78 | 0,93 | 0,84 | — | — |

F1 gộp (micro): **0,95**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 99 | 1,00 | tốt (≥ 0,8) |
| lane.color | 99 | 1,00 | tốt (≥ 0,8) |
| traffic_sign.group | 76 | 0,36 | cần sửa quy tắc (< 0,6) |

ID switch: **0** trên 275 track-frame đã khớp → **0,00 / 100 track-frame**

### hungtth ↔ phamphunguyenhung

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 99 | 1 | 1 | 0,99 | 0,99 | 0,99 | 6,5 | 0,44 |
| road_curb | polyline | 82 | 1 | 18 | 0,99 | 0,82 | 0,90 | 7,4 | 0,35 |
| traffic_sign | rectangle | 82 | 9 | 0 | 0,90 | 1,00 | 0,95 | — | — |

F1 gộp (micro): **0,95**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 99 | 1,00 | tốt (≥ 0,8) |
| lane.color | 99 | 1,00 | tốt (≥ 0,8) |
| traffic_sign.group | 82 | 0,34 | cần sửa quy tắc (< 0,6) |

ID switch: **0** trên 263 track-frame đã khớp → **0,00 / 100 track-frame**

### ngxuanviet ↔ phamphunguyenhung

| Lớp | Kiểu | TP | FP | FN | Precision | Recall | F1 | Lệch TB (px) | ≤ 5 px |
|---|---|---|---|---|---|---|---|---|---|
| lane | polyline | 99 | 1 | 1 | 0,99 | 0,99 | 0,99 | 6,6 | 0,39 |
| road_curb | polyline | 79 | 4 | 21 | 0,95 | 0,79 | 0,86 | 6,4 | 0,54 |
| traffic_sign | rectangle | 78 | 13 | 20 | 0,86 | 0,80 | 0,83 | — | — |

F1 gộp (micro): **0,90**

| Thuộc tính | Số cặp | Kappa | Đọc |
|---|---|---|---|
| traffic_light.color | 0 | — | không xác định (không có cặp hoặc mọi cặp cùng một giá trị) |
| lane.style | 99 | 1,00 | tốt (≥ 0,8) |
| lane.color | 99 | 1,00 | tốt (≥ 0,8) |
| traffic_sign.group | 78 | 1,00 | tốt (≥ 0,8) |

ID switch: **0** trên 256 track-frame đã khớp → **0,00 / 100 track-frame**

### Krippendorff α (nominal, gộp mọi annotator)

| Thuộc tính | Số đơn vị | Số annotator | % thô | α | CI 95% (bootstrap, seed 20) | Đọc |
|---|---|---|---|---|---|---|
| traffic_light.color | 0 | 3 | — | — | — | không xác định (thiếu dữ liệu hoặc mọi người cùng một giá trị) |
| lane.style | 100 | 3 | 100,0% | 1,000 | [1,000; 1,000] | tin dùng (≥ 0,800) |
| lane.color | 100 | 3 | 100,0% | 1,000 | [1,000; 1,000] | tin dùng (≥ 0,800) |
| traffic_sign.group | 83 | 3 | 69,2% | 0,465 | [0,380; 0,527] | không dùng (< 0,667) |

α có thể thấp dù % thô cao khi một giá trị áp đảo (vd. phần lớn đèn đỏ).
CI bootstrap lấy mẫu lại theo track-frame trong clip này. Các frame liền nhau có thể phụ thuộc nhau.

### Flicker (thuộc tính đổi giữa frame liền kề mà không phải đổi thật)

| Annotator | Flicker | Track-frame | Track có flicker |
|---|---|---|---|
| hungtth | 0 | 282 | — |
| ngxuanviet | 0 | 298 | — |
| phamphunguyenhung | 0 | 274 | — |

Đổi thật được ước lượng bằng cách bỏ đoạn ngắn hơn `--min-run` frame; nếu có file `--real-changes`, dùng file đó.

### Tệp đầu vào (SHA-256)

- `A048_clip_086_hungtth.xml` · `acd2673b542575d652a25c9108407ff459a2afa5e19677aa2b87d3ef04b02c40`
- `A048_clip_086_ngxuanviet.xml` · `577248727f01bfd762cb3da3c9459a3b7d4988f535245f355348f345a34077bd`
- `A048_clip_086_phamphunguyenhung.xml` · `bd8bf8d16cbef2b58d75230f25a7fa62def52bc26cb23a402a71682554d4820f`

## Phân tích bất đồng

1. **Bất đồng 1 — `lane.color` (`clip_086`, f0–f49, vạch tim đường L1):** Ở v0, `hungtth` (`#1`) gán `white` trong khi `phamphunguyenhung` (`#0`) và `ngxuanviet` (`#5`) gán `yellow` do đèn đường ban đêm làm bạc màu → `α = 0,253` (`CI [0,169; 0,320]`), `kappa = 0,00` ở 2/3 cặp. Sau `CR-A048-01` (`R-LANE-01`), v1 đạt **`α = 1,000`** (`CI [1,000; 1,000]`), **`kappa = 1,00`** ở cả 3/3 cặp.
2. **Bất đồng 2 — Tách ID biển báo bị che (`clip_086`, f19–f25, `traffic_sign` `prohibitory`):** Ở v0, `ngxuanviet` tách thành `#0` (f0–18) và `#1` (f26–49) khi biển bị xe tải che 7 frame → `1 ID switch` (`0,36–0,39 / 100 track-frame`). Sau `CR-A048-03` (`R-TRK-02/03/04` nâng ngưỡng giữ ID lên `≤ 10 frame`), v1 giảm về **`0 ID switch` (`0,00 / 100 track-frame`)** ở cả 3/3 cặp.
3. **Bất đồng 3 — `traffic_sign.group` (`clip_086`, f0–f40, biển chỉ dẫn nền xanh):** Ở v0, `α = 0,515` (`kappa = 0,36` với `ngxuanviet`). Sang v1, `ngxuanviet ↔ phamphunguyenhung` đạt **`kappa = 1,00`**, còn `hungtth` vẫn giữ `other` ở 1 biển nên `α = 0,465`; khi phân xử `team-gold` đã thống nhất về `information` theo `CR-A048-02` (`R-SIGN-01`). Riêng `traffic_light.color` có `0` cặp vì `clip_086` thực tế không có đèn tín hiệu giao thông.
