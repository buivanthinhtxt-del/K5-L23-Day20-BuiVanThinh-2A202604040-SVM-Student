# So với team-gold và quyết định

Team-gold: `A048_clip_086_team-gold.xml`

| Annotator | F1 (micro) | Điểm F1 /15 | ID switch | IDsw/100 track-frame |
|---|---|---|---|---|
| A048_clip_086_hungtth | 1,00 | 15,0 | 0 | 0,00 |
| A048_clip_086_ngxuanviet | 0,95 | 15,0 | 0 | 0,00 |
| A048_clip_086_phamphunguyenhung | 0,95 | 15,0 | 0 | 0,00 |

F1 theo lớp:

| Annotator | Lớp | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| A048_clip_086_hungtth | lane | 100 | 0 | 0 | 1,00 |
| A048_clip_086_hungtth | road_curb | 100 | 0 | 0 | 1,00 |
| A048_clip_086_hungtth | traffic_sign | 82 | 0 | 0 | 1,00 |
| A048_clip_086_ngxuanviet | lane | 99 | 1 | 1 | 0,99 |
| A048_clip_086_ngxuanviet | road_curb | 100 | 0 | 0 | 1,00 |
| A048_clip_086_ngxuanviet | traffic_sign | 76 | 22 | 6 | 0,84 |
| A048_clip_086_phamphunguyenhung | lane | 99 | 1 | 1 | 0,99 |
| A048_clip_086_phamphunguyenhung | road_curb | 82 | 1 | 18 | 0,90 |
| A048_clip_086_phamphunguyenhung | traffic_sign | 82 | 9 | 0 | 0,95 |

Kappa thuộc tính trên cặp khớp với gold (n = số cặp):

| Annotator | Thuộc tính | n | kappa |
|---|---|---|---|
| A048_clip_086_hungtth | lane.style | 100 | 1,00 |
| A048_clip_086_hungtth | lane.color | 100 | 1,00 |
| A048_clip_086_hungtth | traffic_sign.group | 82 | 0,34 |
| A048_clip_086_ngxuanviet | lane.style | 99 | 1,00 |
| A048_clip_086_ngxuanviet | lane.color | 99 | 1,00 |
| A048_clip_086_ngxuanviet | traffic_sign.group | 76 | 1,00 |
| A048_clip_086_phamphunguyenhung | lane.style | 99 | 1,00 |
| A048_clip_086_phamphunguyenhung | lane.color | 99 | 1,00 |
| A048_clip_086_phamphunguyenhung | traffic_sign.group | 82 | 1,00 |

## Phiếu QC 2

Mẫu kiểm: 70 nhãn (≥ 60) · lỗi nặng: 0 · lỗi chính: 0 (0,0%) · lỗi nhẹ: 0 · ca mơ hồ chờ duyệt: 0

**Quyết định: ✓ Release** — lý do: 0 lỗi nặng, lỗi chính 0,0% ≤ 5%, không còn ca mơ hồ chờ.

| Clip | Nhãn đã kiểm | Nhãn trong XML | Trạng thái mẫu |
|---|---:|---:|---|
| clip_086 | 10 | 282 | Đã lấy mẫu |
| clip_083 | 10 | 314 | Đã lấy mẫu |
| clip_152 | 10 | 201 | Đã lấy mẫu |
| clip_158 | 10 | 417 | Đã lấy mẫu |
| clip_224 | 10 | 230 | Đã lấy mẫu |
| clip_226 | 10 | 203 | Đã lấy mẫu |
| clip_349 | 10 | 700 | Đã lấy mẫu |

Chép số liệu vào memo 5 dòng (templates/decision.md). Rủi ro còn lại lấy từ thẻ metadata clip.

## Tệp đầu vào (SHA-256)

- `A048_clip_083_ngxuanviet.xml` · `6a3d5fc222741aa49e507ac76f5a62f840456fababb508b9fce5bdb77130603d`
- `A048_clip_086_hungtth.xml` · `acd2673b542575d652a25c9108407ff459a2afa5e19677aa2b87d3ef04b02c40`
- `A048_clip_086_ngxuanviet.xml` · `577248727f01bfd762cb3da3c9459a3b7d4988f535245f355348f345a34077bd`
- `A048_clip_086_phamphunguyenhung.xml` · `bd8bf8d16cbef2b58d75230f25a7fa62def52bc26cb23a402a71682554d4820f`
- `A048_clip_086_team-gold.xml` · `f7710bf3848064420bf71292ae165af743b8e7bada981817df8be043ddc5c763`
- `A048_clip_152_hungtth.xml` · `6e9e6971db7352e35a0f778a09dc8e349fd96b94baf71984b748bd2ee78b106d`
- `A048_clip_158_phamphunguyenhung.xml` · `bcb9dcddec79e7960d93082a984843358d9f98f0484f8dd13f4bef34b260796a`
- `A048_clip_224_phamphunguyenhung.xml` · `1ea3a0808ab7531da0743ccdd149396c1d67f9ed575947a5422efb587d12770a`
- `A048_clip_226_long.xml` · `1582224b4bfc7363c5b08c4a84c55e190126f9a21d7aa264b667e85265d5dea3`
- `A048_clip_349_ngxuanviet.xml` · `00c1c15ee05ebc69c1c53dd3ad4772f6da3c1f3d924a790236c56945ca3e6da7`
- `qc2_sheet.csv` · `e28f4a00ffab392b915f9ffe5da028da6a5faa0c61e9f4974a5e2a3ecdd9df0e`
