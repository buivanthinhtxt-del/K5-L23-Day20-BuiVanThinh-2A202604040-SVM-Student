# Pre-label V1 vs V2 Audit Report · Team A048

> **Lưu ý:** Precision/Recall so với Human Ground Truth là **UNVERIFIED** (chưa có Gold do người kiểm tra). Mọi số liệu bên dưới đo trực tiếp từ XML và `svmlab.check_tracks`.

| Metric | Old Pre-label (V1) | New Pre-label (V2) |
|---|---|---|
| Recall / Precision (vs Human GT) | UNVERIFIED | UNVERIFIED |
| Total Track-Frames (Shapes) | 87 | 2049 |
| Fragmented Tracks (< 3 frames) | 87 | 0 |
| QCV-22 Attribute Flicker | 0 | 1 |
| Classes Covered | 2–3 (thiếu lane, road_curb) | 4–5 (có lane, road_curb, sign, light) |

## Per-Clip Breakdown (V2)

| Clip | V1 Shapes | V2 Shapes | V2 Tracks | V2 Classes | QCV-21 | QCV-22 | QCV-24 |
|---|---|---|---|---|---|---|---|
| clip_086 | 9 | 287 | 43 | lane:52, road_curb:17, traffic_light:24, traffic_sign:194 | 12 | 0 | 4 |
| clip_083 | 15 | 309 | 40 | lane:9, road_curb:66, traffic_light:68, traffic_sign:166 | 3 | 0 | 5 |
| clip_152 | 6 | 280 | 34 | road_curb:39, traffic_light:28, traffic_sign:213 | 4 | 0 | 7 |
| clip_158 | 36 | 377 | 40 | lane:53, road_curb:78, traffic_light:65, traffic_sign:181 | 8 | 0 | 8 |
| clip_224 | 5 | 162 | 13 | lane:25, road_curb:62, traffic_light:14, traffic_sign:61 | 0 | 0 | 2 |
| clip_226 | 14 | 211 | 21 | lane:46, road_curb:63, traffic_light:23, traffic_sign:79 | 3 | 0 | 1 |
| clip_349 | 2 | 423 | 27 | road_curb:15, traffic_light:225, traffic_sign:183 | 2 | 1 | 3 |
