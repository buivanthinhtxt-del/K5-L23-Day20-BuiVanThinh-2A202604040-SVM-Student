# Guideline v1 · Nhóm A048 · Road v2.0 · Ngày 04/12/2026

> **v1 so với v0:** chỉ áp các CR **đã duyệt** trong `changelog.md`. Rule có nhãn `(v1 · CR-…)` là rule đổi so với v0. CR nào bị từ chối hoặc còn chờ duyệt thì giữ câu chữ v0 tương ứng (ghi ở changelog).

> Xuất PDF khi nộp (guideline_v1.pdf). Chỉ gán phần tử đường, không gán xe, người.
> Clip áp dụng: 086, 083, 152, 158, 224, 226, 349, 092, 243 (10 s · 5 fps · 50 frame/clip · 5 đêm / 4 ngày · toàn đường đô thị HN/SG).

## 1. Lớp cốt lõi (4 lớp) và lý do

Dùng các lớp đã chọn cho cả hai vòng trên những clip phải nộp. Các lớp còn lại của Road v2.0 nằm ngoài phạm vi, **không gán**.

| Lớp | Kiểu | Thuộc tính bắt buộc | Vì sao chọn (theo clip của nhóm) |
|---|---|---|---|
| traffic_light | box (track) | `color`* ∈ {red, yellow, green, off, unknown} · `type` ∈ {vehicle, pedestrian, beacon, countdown} | Phần tử chính ở 3/9 clip (158, 349, 092); 2 clip là ban đêm nên màu đèn dễ lệch, cần đo kappa/flicker |
| traffic_sign | box (track) | `group` ∈ {prohibitory, mandatory, warning, information, supplementary, other} (nhóm QCVN 41) · `readable`* ∈ {yes, no} | Phần tử chính ở 4/9 clip (083, 243, 349, 092), lớp phổ biến nhất |
| road_curb | polyline (track) | `side` ∈ {left, right} | Phần tử chính ở 3/9 clip (152, 224, 226); kiểm độ lệch polyline |
| lane (vạch làn) | polyline (track) | `position` ∈ {L1, R1, L2, R2, other} · `style`* ∈ {solid, dashed, mixed} · `kind` ∈ {single, double} · `color` ∈ {white, yellow, other} · `visibility`* ∈ {clear, faded} | Phần tử chính ở clip 086 và có ở hầu hết clip đô thị; cặp với road_curb để đo 2 lớp polyline |

`*` = thuộc tính **mutable** (được đổi giữa các frame trong cùng track); còn lại cố định suốt track. Che khuất và ra khỏi khung dùng cờ `occluded` / `outside` có sẵn của CVAT, không tạo thêm thuộc tính. Dùng `unknown` / `readable=no` / `other` khi không xác định được, **không đoán**. Tên thuộc tính khớp `cvat/labels.json` của nhóm.

Bộ 4 lớp phủ đủ 9/9 clip, gồm 2 lớp box (F1 IoU ≥ 0,5, kappa thuộc tính) và 2 lớp polyline (độ lệch ≤ 5 px).

## 2. Năm quy tắc quan trọng nhất cho video

1. **[R-TRK-01] ID ổn định:** Khi cùng một phần tử vật lý xuất hiện liên tục, thì track phải giữ **một ID duy nhất** từ frame đầu đến frame cuối (Track mode, không tạo shape rời), đạt **ID switch = 0** trên track đó.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
2. **[R-TRK-02] Khi bị che (v1 · CR-A048-03):** Khi phần tử bị che một phần nhưng còn thấy ≥ 50%, thì box/polyline phải vẽ theo **phần nhìn thấy** và bật `occluded`; khi bị che hoàn toàn **≤ 10 frame (2 s)** và xuất hiện lại gần vị trí dự kiến, đặt `outside` trong các frame bị che (**không vẽ box đoán**) và dùng lại **cùng ID**, đạt **ID switch = 0** và **0 box** trên frame bị che hoàn toàn.
   Ví dụ dương: clip_086 biển cấm tròn, outside f19–f25, cùng ID từ f26 · ví dụ âm: vẽ box occluded=1 ở f19–f25, hoặc tách 2 track · nguồn Road v2.0 §… · v1
3. **[R-TRK-03] Kết thúc track:** Khi phần tử ra khỏi khung hình, nhỏ hơn **10 px** chiều ngắn (box) hoặc dài dưới **30 px** (polyline), hoặc bị che hoàn toàn **> 10 frame** (v1 · CR-A048-03), thì track phải đặt `outside` từ **frame đầu tiên** thỏa điều kiện, đạt lệch frame kết thúc **≤ 1 frame** giữa các annotator.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
4. **[R-TRK-04] Bắt đầu track mới:** Khi phần tử lần đầu đạt ngưỡng kích thước ở R-TRK-03, hoặc xuất hiện lại sau khi bị che > 10 frame (v1 · CR-A048-03), thì phải mở **track mới** tại đúng frame đó, với box ôm sát (lệch mép **≤ 3 px**) hoặc polyline bám mép (độ lệch **≤ 5 px**), đạt lệch frame bắt đầu **≤ 1 frame**.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0
5. **[R-LIGHT-01] Thuộc tính đổi theo thời gian:** Khi đèn đổi màu, thì thuộc tính màu của `traffic_light` phải đổi tại **frame đầu tiên** màu mới sáng rõ và **giữ ít nhất 2 frame**; không đổi theo nhấp nháy/chói đèn 1 frame; nếu ≥ 2 frame liên tiếp không nhận ra màu thì gán `unknown`. Áp dụng tương tự cho `style` của lane (đổi tại frame đầu tiên vạch đổi kiểu). Đạt **flicker = 0** trên mỗi track.
   Ví dụ dương (frame …) · ví dụ âm (frame …) · nguồn Road v2.0 §… · v0

### Quy tắc thuộc tính bổ sung ở v1

6. **[R-LANE-01] Màu vạch ban đêm (v1 · CR-A048-01):** Khi vạch sơn bị bạc màu dưới đèn đường ban đêm, thì `lane.color` phải gán theo màu nhìn rõ nhất trong track (xem ít nhất 3 frame sáng nhất); chỉ gán `other` khi không frame nào phân biệt được vàng/trắng, đạt **kappa lane.color ≥ 0,8**.
   Ví dụ dương: clip_086 vạch tim đường L1 = `yellow` (rõ ở f10–f30) · ví dụ âm: gán `white` cả track · nguồn Road v2.0 §… · v1
7. **[R-SIGN-01] Nhóm biển chỉ dẫn (v1 · CR-A048-02):** Khi biển hình chữ nhật nền xanh có chữ hoặc mũi tên chỉ hướng, thì `traffic_sign.group` phải là `information`; chỉ dùng `other` khi không xác định được hình dạng và màu nền, đạt **kappa group ≥ 0,8**.
   Ví dụ dương: clip_086 biển xanh trên cột f0–f39 = `information` · ví dụ âm: gán `other` · nguồn QCVN 41 (nhóm biển chỉ dẫn) · v1
8. **[R-SIGN-02] Ngưỡng readable (v1 · CR-A048-04):** Khi cạnh ngắn của box biển < 20 px, thì `readable` phải là `no`; khi ≥ 20 px, `readable=yes` nếu đọc được nhóm biển hoặc ít nhất một chữ/ký hiệu, và giữ giá trị ít nhất 2 frame, đạt **kappa readable ≥ 0,6**.
   Ví dụ dương: biển cấm clip_086 `no` khi < 20 px, `yes` khi ≥ 20 px · ví dụ âm: biển 15 px gán `yes` · nguồn Road v2.0 §… · v1

## 3. Ca chưa rõ (để ngỏ, ghi vào edge_cases.csv)

- Đèn ban đêm bị lóa/chói (clip 158, 349): ranh giới giữa màu "mờ nhưng đoán được" và `unknown` nằm ở đâu?
- Đèn đếm ngược gắn liền đèn tín hiệu: một box chung hay hai box (`vehicle` + `countdown`)?
- Biển báo nằm trong vùng bị làm mờ riêng tư (152, 226): có gán không?
- Vạch làn mờ/đứt hoặc bị xe máy che liên tục (086): nối polyline qua đoạn che hay cắt?
- Lề trái bị xe đỗ che phần lớn (086 f0–f16, EC-05): ngưỡng 50% khó áp cho polyline; road_curb vẽ theo phần thấy hay nội suy? (152, 224, 226 tương tự)
- Biển tam giác nhìn từ mặt sau và biển tên đường < 20 px (086 f22–f37, f45–f49, EC-06): có gán không?
