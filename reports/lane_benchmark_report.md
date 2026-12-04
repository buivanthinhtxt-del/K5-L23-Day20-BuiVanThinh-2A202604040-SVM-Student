---
status: ACTIVE_SSOT
ttl: 30d
owner: phamphunguyenhung
created: 2026-12-04
expires: 2027-01-03
---

# Báo cáo Benchmark Pipeline Pre-label `lane` (Day 20 · Nhóm A048)

## 1. Mục tiêu & Điều kiện thực nghiệm
- Đánh giá thay thế pipeline pre-label `lane` cũ (`submission/prelabel/*_prelabel.xml`) bằng các model Lane Detection chuyên dụng + bộ kiểm chứng hình học/thuộc tính (`Agent 2`).
- Tập kiểm thử nội bộ: **25 frame đại diện** trên 7 clip (`clip_083`, `clip_086`, `clip_152`, `clip_158`, `clip_224`, `clip_226`, `clip_349`), tổng **19 GT lane polylines**, bao phủ ban đêm, lóa đèn, đường cong, xe che khuất và đường không vạch kẻ (`workspace/lane_pipeline/benchmark/gt_25frames.json`).
- Khớp nhãn theo chuẩn `svmlab` (Hungarian polyline deviation `<= 20.0 px`, good `<= 5.0 px`).

## 2. Phần cứng & Khả năng chạy model
- **GPU**: Quadro P1000 (`sm_61`, 4096 MiB VRAM). Do `torch 2.11.0+cu128` chỉ build kernel cho `sm_75..sm_120`, toàn bộ inference thực nghiệm chạy trên **CPU / CPU-ONNX** (**0 MiB VRAM**):
  - `CLRerNet` (`clrernet_culane_dla34_ema.pth`): **373.7 ms/frame** (350 frames, 302 lanes thô).
  - `UFLDv2` (`ufldv2_culane_res34_320x1600.onnx`): **354.1 ms/frame** (350 frames, 217 lanes thô).
- **RVLD / Temporal-LaneATT / OMR**: Đã clone source vào `workspace/lane_pipeline/models/`, nhưng link Google Drive bị giới hạn băng thông (60–300 kB/s, riêng Temporal-LaneATT 3.22 GB) nên chưa tải hoàn tất weights để chạy inference.

## 3. Kết quả Benchmark

| Pipeline / Model | TP | FP | FN | Precision | Recall | F1 | FP/frame | Mean Err (px) | Attr Acc | +Add / -Del / ~Fix | Total Ops | Est. Fix (s/fr) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `Current_Old_Prelabel_XML` | 4 | 8 | 15 | 33.3% | 21.1% | 25.8% | 0.32 | 9.42 | 93.8% | +15 / -8 / ~3 | 26 | 6.24s |
| `raw_clrernet (s>=0.0)` | 6 | 18 | 13 | 25.0% | 31.6% | 27.9% | 0.72 | 10.92 | N/A | +13 / -18 / ~4 | 35 | 6.96s |
| `raw_clrernet (s>=0.7)` | 3 | 6 | 16 | 33.3% | 15.8% | 21.4% | 0.24 | 8.89 | N/A | +16 / -6 / ~1 | 23 | 6.00s |
| `raw_ufldv2_onnx (s>=0.0)` | 5 | 19 | 14 | 20.8% | 26.3% | 23.3% | 0.76 | 9.61 | N/A | +14 / -19 / ~4 | 37 | 7.40s |
| `CLRerNet + Agent2_Verified` | 1 | 2 | 18 | 33.3% | 5.3% | 9.1% | **0.08** | 10.34 | 75.0% | +18 / -2 / ~1 | **21** | 6.16s |
| `UFLDv2_ONNX + Agent2_Verified` | 0 | 1 | 19 | 0.0% | 0.0% | 0.0% | 0.04 | N/A | N/A | +19 / -1 / ~0 | 20 | 6.20s |

## 4. Kết luận & Quyết định kỹ thuật
- **Không tự động release / không ghi đè CVAT**: Chưa đạt ngưỡng mục tiêu `Precision >= 95%` (cao nhất đạt `33.3%`).
- **Nguyên nhân gốc (Domain Gap)**: Weights pretrained trên CULane sinh nhiều false-positive trên đường đô thị VN ban đêm, lóa đèn hoặc đường không vạch (`FP/frame` thô 0.72–0.76). Khi áp dụng bộ lọc hình học/pixel/occlusion (`Agent 2`), `FP/frame` giảm **9x** (`0.72 -> 0.08`) và tổng thao tác giảm nhẹ (`26 -> 21`), nhưng recall giảm còn `5.3%` (bỏ sót 18/19 GT lanes).
- **Hướng xử lý tiếp theo**: Dùng kết quả này làm bằng chứng cho báo cáo Day 20; giữ nguyên dữ liệu CVAT hiện tại; nếu tinh chỉnh tiếp có thể nới ngưỡng `PixelVerifier` kết hợp chạy GPU trên Colab/Kaggle cho RVLD & Temporal-LaneATT.

## 5. Đường dẫn Source & Artifacts
- Inference runners: `workspace/lane_pipeline/run_clrernet.py`, `workspace/lane_pipeline/run_ufldv2.py`
- Verification module (5/5 unit tests pass): `workspace/lane_pipeline/verify/verify_lanes.py`
- Benchmark scripts & data: `workspace/lane_pipeline/benchmark/build_gt.py`, `workspace/lane_pipeline/benchmark/eval_benchmark.py`, `workspace/lane_pipeline/benchmark/benchmark_report.md`, `workspace/lane_pipeline/benchmark/benchmark_results.json`
- Contact sheets so sánh: `workspace/lane_pipeline/benchmark/contact_sheets/`
