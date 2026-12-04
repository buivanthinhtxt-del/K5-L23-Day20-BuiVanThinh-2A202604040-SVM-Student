# Guideline v0 · Nhóm NXX · Road v2.0 · Ngày 04/12/2026

> Tối đa một trang. Xuất PDF khi nộp (guideline_v0.pdf). Chỉ gán phần tử đường, không gán xe, người.
> Clip áp dụng: 086, 083, 152, 158, 224, 226, 349, 092, 243 (10 s · 5 fps · 50 frame/clip · 5 đêm / 4 ngày · toàn đường đô thị HN/SG).

## 1. Lớp cốt lõi (4 lớp) và lý do

Dùng các lớp đã chọn cho cả hai vòng trên những clip phải nộp. Các lớp còn lại của Road v2.0 nằm ngoài phạm vi, **không gán**.

| Lớp | Kiểu | Thuộc tính bắt buộc | Vì sao chọn (theo clip của nhóm) |
|---|---|---|---|
<<<<<<< HEAD
| traffic_light | box (track) | `color`* ∈ {red, yellow, green, off, unknown} · `light_type` ∈ {vehicle, pedestrian, countdown} | Phần tử chính ở 3/9 clip (158, 349, 092); 2 clip là ban đêm nên màu đèn dễ lệch, cần đo kappa/flicker |
| traffic_sign | box (track) | `sign_group` ∈ {prohibitory, warning, mandatory, information, supplementary} (nhóm QCVN 41) · `readable` ∈ {yes, no} | Phần tử chính ở 4/9 clip (083, 243, 349, 092), lớp phổ biến nhất |
| road_curb | polyline (track) | `side` ∈ {left, right} | Phần tử chính ở 3/9 clip (152, 224, 226); kiểm độ lệch polyline |
| lane (vạch làn) | polyline (track) | `line_type`* ∈ {solid, dashed, double_solid, solid_dashed} · `line_color` ∈ {white, yellow} · `visibility` ∈ {clear, faded} | Phần tử chính ở clip 086 và có ở hầu hết clip đô thị; cặp với road_curb để đo 2 lớp polyline |

`*` = thuộc tính **mutable** (được đổi giữa các frame trong cùng track); còn lại cố định suốt track. Che khuất và ra khỏi khung dùng cờ `occluded` / `outside` có sẵn của CVAT, không tạo thêm thuộc tính. Dùng `unknown` / `readable=no` khi không xác định được, **không đoán**.
=======
| traffic_light | box (track) | màu đèn (theo `cvat/labels.json`) | Phần tử chính ở 3/9 clip (158, 349, 092); 2 clip là ban đêm nên màu đèn dễ lệch, cần đo kappa/flicker |
| traffic_sign | box (track) | loại biển (theo `cvat/labels.json`) | Phần tử chính ở 4/9 clip (083, 243, 349, 092), lớp phổ biến nhất |
| road_curb | polyline (track) | — | Phần tử chính ở 3/9 clip (152, 224, 226); kiểm độ lệch polyline |
| lane (vạch làn) | polyline (track) | theo `cvat/labels.json` | Phần tử chính ở clip 086 và có ở hầu hết clip đô thị; cặp với road_curb để đo 2 lớp polyline |
>>>>>>> b950cc89fb972161235c9ca1e164f8f6fbea3877

Bộ 4 lớp phủ đủ 9/9 clip, gồm 2 lớp box (F1 IoU ≥ 0,5, kappa thuộc tính) và 2 lớp polyline (độ lệch ≤ 5 px).

## 2. Năm quy tắc quan trọng nhất cho video

1. **[R-TRK-01] ID ổn định:** Khi cùng một phần tử vật lý xuất hiện liên tục, thì track phải giữ **một ID duy nhất** từ frame đầu đến frame cuối (Track mode, không tạo shape rời), đạt **ID switch = 0** trên track đó.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
2. **[R-TRK-02] Khi bị che:** Khi phần tử bị che một phần nhưng còn thấy ≥ 50%, thì box/polyline phải vẽ theo **phần nhìn thấy** và bật `occluded`; khi bị che hoàn toàn **≤ 5 frame (1 s)**, đặt `outside` và dùng lại **cùng ID** khi xuất hiện lại, đạt **0 track bị tách** do che.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
3. **[R-TRK-03] Kết thúc track:** Khi phần tử ra khỏi khung hình, nhỏ hơn **10 px** chiều ngắn (box) hoặc dài dưới **30 px** (polyline), hoặc bị che hoàn toàn **> 5 frame**, thì track phải đặt `outside` từ **frame đầu tiên** thỏa điều kiện, đạt lệch frame kết thúc **≤ 1 frame** giữa các annotator.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
4. **[R-TRK-04] Bắt đầu track mới:** Khi phần tử lần đầu đạt ngưỡng kích thước ở R-TRK-03, hoặc xuất hiện lại sau khi bị che > 5 frame, thì phải mở **track mới** tại đúng frame đó, với box ôm sát (lệch mép **≤ 3 px**) hoặc polyline bám mép (độ lệch **≤ 5 px**), đạt lệch frame bắt đầu **≤ 1 frame**.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
<<<<<<< HEAD
5. **[R-LIGHT-01] Thuộc tính đổi theo thời gian:** Khi đèn đổi màu, thì thuộc tính màu của `traffic_light` phải đổi tại **frame đầu tiên** màu mới sáng rõ và **giữ ít nhất 2 frame**; không đổi theo nhấp nháy/chói đèn 1 frame; nếu ≥ 2 frame liên tiếp không nhận ra màu thì gán `unknown`. Áp dụng tương tự cho `line_type` của lane (đổi tại frame đầu tiên vạch đổi kiểu). Đạt **flicker = 0** trên mỗi track.
=======
5. **[R-LIGHT-01] Thuộc tính đổi theo thời gian:** Khi đèn đổi màu, thì thuộc tính màu của `traffic_light` phải đổi tại **frame đầu tiên** màu mới sáng rõ và **giữ ít nhất 2 frame**; không đổi theo nhấp nháy/chói đèn 1 frame, đạt **flicker = 0** trên track đèn.
>>>>>>> b950cc89fb972161235c9ca1e164f8f6fbea3877
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0

## 3. Ca chưa rõ (để ngỏ, ghi vào edge_cases.csv)

<<<<<<< HEAD
- Đèn ban đêm bị lóa/chói (clip 158, 349): ranh giới giữa màu "mờ nhưng đoán được" và `unknown` nằm ở đâu?
- Đèn đếm ngược gắn liền đèn tín hiệu: một box chung hay hai box (`vehicle` + `countdown`)?
=======
- Đèn ban đêm bị lóa/chói (clip 158, 349): không xác định được màu thì gán gì?
>>>>>>> b950cc89fb972161235c9ca1e164f8f6fbea3877
- Biển báo quay mặt sau, hoặc nằm trong vùng bị làm mờ riêng tư (152, 226): có gán không?
- Vạch làn mờ/đứt hoặc bị xe máy che liên tục (086): nối polyline qua đoạn che hay cắt?
- Mép vỉa hè bị xe đỗ che (152, 224, 226): road_curb vẽ theo phần thấy hay nội suy?
