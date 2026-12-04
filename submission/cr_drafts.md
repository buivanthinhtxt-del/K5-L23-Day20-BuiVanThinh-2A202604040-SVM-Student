# Đề xuất thay đổi (CR) · Nhóm A048 · clip_086 · từ số liệu IAA v0

Gửi qua form Coach cung cấp. Sau khi Coach phản hồi, ghi trạng thái từng CR là `đã duyệt`, `chờ duyệt` hoặc `từ chối`.

## CR-A048-01 · Màu vạch tim đường ban đêm

- **Rule ID:** R-LANE-01 (rule mới)
- **Bằng chứng:** clip_086 f0–f49, lane L1 (hung #0, hungtth #1, ngxuanviet #5). α lane.color = 0,255 (CI 95% 0,145–0,367). Kappa hung~hungtth = 0,00, hungtth~ngxuanviet = 0,00
- **Quy tắc hiện tại:** v0 không có rule về màu vạch. Chỉ có câu chung "dùng `other` khi không xác định được".
- **Câu chữ đề nghị:** `[R-LANE-01] Khi vạch sơn bị bạc màu dưới đèn đường ban đêm, thì lane.color phải gán theo màu nhìn rõ nhất trong track (xem ít nhất 3 frame sáng nhất); chỉ gán other khi không frame nào phân biệt được vàng/trắng, đạt kappa lane.color ≥ 0,8.`

## CR-A048-02 · Nhóm của biển chỉ dẫn chữ nhật nền xanh

- **Rule ID:** R-SIGN-01 (rule mới)
- **Bằng chứng:** clip_086 f0–f40, biển xanh trên cột (hung #5, hungtth #0, ngxuanviet #2). α traffic_sign.group = 0,503 (CI 95% 0,429–0,583). Kappa hung~ngxuanviet = 0,355
- **Quy tắc hiện tại:** v0 chỉ liệt kê các giá trị của `group`, không quy định cách xếp biển chữ nhật có chữ.
- **Câu chữ đề nghị:** `[R-SIGN-01] Khi biển hình chữ nhật nền xanh có chữ hoặc mũi tên chỉ hướng, thì traffic_sign.group phải là information; chỉ dùng other khi không xác định được hình dạng và màu nền, đạt kappa group ≥ 0,8.`

## CR-A048-03 · Ngưỡng che hoàn toàn trước khi tách track

- **Rule ID:** R-TRK-02, R-TRK-03
- **Bằng chứng:** clip_086 f19–f25, biển cấm tròn nhỏ bị xe tải che 7 frame. ngxuanviet tách 2 track (#0, #1), hungtth giữ 1 ID (#5), hung vẽ box trong lúc bị che (#4, occluded=1). Kết quả: 1 ID switch, track đo được không ổn định.
- **Quy tắc hiện tại:** "Che hoàn toàn ≤ 5 frame (1 s) thì đặt outside và giữ ID; > 5 frame thì kết thúc track."
- **Câu chữ đề nghị:** `[R-TRK-02] Khi phần tử bị che hoàn toàn ≤ 10 frame (2 s) và xuất hiện lại gần vị trí dự kiến, thì track phải đặt outside trong các frame bị che (không vẽ box đoán) và dùng lại cùng ID, đạt ID switch = 0 và 0 box trên frame bị che hoàn toàn.` (Sửa R-TRK-03 và R-TRK-04 từ "> 5 frame" thành "> 10 frame".)

## CR-A048-04 · Ngưỡng đo cho thuộc tính readable (tùy chọn, CR thứ 4)

- **Rule ID:** R-SIGN-02 (rule mới)
- **Bằng chứng:** clip_086 f0–f40. α traffic_sign.readable = 0,088 (CI 95% −0,126–0,316), thấp nhất trong các thuộc tính.
- **Quy tắc hiện tại:** "Dùng readable=no khi không xác định được", không có ngưỡng kích thước.
- **Câu chữ đề nghị:** `[R-SIGN-02] Khi cạnh ngắn của box biển < 20 px, thì readable phải là no; khi ≥ 20 px, readable=yes nếu đọc được nhóm biển hoặc ít nhất một chữ/ký hiệu, và giữ giá trị ít nhất 2 frame, đạt kappa readable ≥ 0,6.`
