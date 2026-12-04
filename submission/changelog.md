# Changelog guideline · Nhóm A048

Chỉ áp CR **đã duyệt**. Cập nhật cột Trạng thái theo phản hồi của Coach trước khi bắt đầu vòng 2.

| Mã CR | Rule ID | Thay đổi v0 → v1 | Bằng chứng (IAA v0, clip_086) | Trạng thái | Người duyệt / nơi đối chiếu |
|---|---|---|---|---|---|
| CR-A048-01 | R-LANE-01 (mới) | Thêm rule màu vạch bạc màu ban đêm: gán màu rõ nhất trong track, `other` chỉ khi không phân biệt được | α lane.color = 0,255; kappa 0,00 ở 2/3 cặp | chờ duyệt | … |
| CR-A048-02 | R-SIGN-01 (mới) | Biển chữ nhật nền xanh có chữ/mũi tên → `group=information` | α group = 0,503; kappa 0,36 ở 2/3 cặp | chờ duyệt | … |
| CR-A048-03 | R-TRK-02, R-TRK-03, R-TRK-04 | Ngưỡng che hoàn toàn để giữ ID: 5 → 10 frame; cấm vẽ box đoán khi bị che hoàn toàn | 1 ID switch; biển cấm bị che f19–f25 (7 frame) | chờ duyệt | … |
| CR-A048-04 | R-SIGN-02 (mới) | Ngưỡng `readable`: cạnh ngắn < 20 px → `no` | α readable = 0,088 | chờ duyệt | … |

**Nếu CR bị từ chối hoặc vẫn chờ duyệt khi bắt đầu vòng 2:** xóa rule tương ứng khỏi guideline v1 (với CR-03 thì đưa R-TRK-02/03/04 về ngưỡng 5 frame như v0) và gán theo v0. Nếu nhãn trong mẫu QC còn mơ hồ vì rule đó, đánh dấu `ambiguous_pending=yes`.
