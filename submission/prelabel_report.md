# Báo cáo pre-label

- Model: Pre-label V2 (A048)
- Pre-label: A048_clip_083_model.xml (8 track)
- Đã sửa: A048_clip_083_review.xml (12 track)
- Đã review: 8/8 track pre-label

| Accept | Edit | Delete | Missed |
|---|---|---|---|
| 0 (0%) | 3 (38%) | 5 (62%) | 9 |

Tỉ lệ accept / edit / delete tính trên số track pre-label đã review.
Missed là số track chỉ có trong bản đã sửa. Số này phản ánh các track bỏ sót mà nhóm đã bổ sung.

## Model bỏ sót (dài nhất trước, chọn tối đa 3 điểm cho báo cáo)

| Track | Lớp | Frame | Số frame |
|---|---|---|---|
| #4 | traffic_sign | f0–f49 | 50 |
| #5 | traffic_sign | f0–f49 | 50 |
| #10 | lane | f0–f29 | 30 |
| #11 | lane | f0–f29 | 30 |
| #9 | traffic_sign | f21–f42 | 22 |
| #2 | lane | f0–f20 | 21 |
| #6 | traffic_sign | f35–f49 | 15 |
| #7 | road_curb | f44–f49 | 6 |
| #8 | road_curb | f44–f49 | 6 |

## Chi tiết theo track

| Trạng thái | Track model | Track đã sửa | Lớp | Lý do sửa |
|---|---|---|---|---|
| edit | 1 | 3 | traffic_sign | vòng đời, hình, thuộc tính, occluded |
| edit | 73 | 1 | road_curb | vòng đời, hình, thuộc tính, occluded |
| edit | 74 | 0 | road_curb | vòng đời, hình, thuộc tính, occluded |
| delete | 8 | — | traffic_sign | — |
| delete | 22 | — | traffic_sign | — |
| delete | 30 | — | traffic_sign | — |
| delete | 39 | — | traffic_sign | — |
| delete | 70 | — | lane | — |

## Giải thích 3 ví dụ track bị model bỏ sót (Missed)

1. **`#4 traffic_sign` (`clip_083`, f0–f49, 50 frame):** Biển báo giao thông nằm ở lề đường phía xa bị bóng cây và ánh sáng ngược che một phần nên model Pre-label V2 không phát hiện suốt 50 frame; annotator bổ sung đầy đủ.
2. **`#5 traffic_sign` (`clip_083`, f0–f49, 50 frame):** Biển báo phụ/hướng dẫn đặt sát cụm biển chính bị trùng vùng (NMS loại bỏ nhầm) khiến model bỏ sót cả 50 frame.
3. **`#10 lane` (`clip_083`, f0–f29, 30 frame):** Vạch kẻ làn bị mờ và bị xe máy lưu thông đông đúc che khuất cục bộ, detector V2 bỏ sót (tổng cộng 5/8 track pre-label rác phải xóa = 62% delete, 3/8 phải sửa = 38% edit, 0% accept).
