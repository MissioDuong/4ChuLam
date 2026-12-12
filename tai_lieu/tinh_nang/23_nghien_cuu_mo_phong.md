# Phần nghiên cứu: mô phỏng so sánh chính sách nhập hàng

> **Ai dùng:** người phát triển, nhóm viết bài thi (chạy bằng dòng lệnh) · **Gói cần:** không · **Màn hình:** không có màn hình riêng (kết quả ghi vào `nghien_cuu/output/`)

## Tính năng này làm gì
`nghien_cuu/pipeline.py` chạy toàn bộ luồng cho **cả cửa hàng nhiều mặt hàng thực phẩm**: sinh (hoặc đọc) doanh số theo ngày, dự báo mùa vụ âm lịch,
tính hạn dùng thực theo nhiệt độ, SS / ROP / Q* từng ngày, rồi **mô phỏng đặt → giao → bán** nhiều lần để so sánh các chính sách nhập hàng
(A kinh nghiệm, B EOQ cổ điển, C EOQ động từng mặt hàng, D nhập gộp + ràng buộc vốn / sức chứa) dưới cùng nhu cầu và cùng lead time.
Kết quả (CSV, JSON, hình PNG) là số liệu đã dùng trong bài thi. Phần này không dùng AI hay học máy, và không cần máy chủ web.

## Cách dùng
```bash
python -m nghien_cuu.pipeline --so-lan 1 --out <thư_mục_tạm>   # chạy thử nhanh, KHÔNG ghi đè output/
python -m nghien_cuu.pipeline                                  # chạy đầy đủ (20 lần lặp), ghi kết quả chính thức vào nghien_cuu/output/
python -m nghien_cuu.pipeline --du-lieu ban_hang.csv --mat-hang mat_hang.csv --nguon nguon.csv --khu khu.csv --von 10000000
```
Tham số dòng lệnh (`main`): `--du-lieu`, `--mat-hang`, `--nguon`, `--khu` (bỏ trống = dữ liệu mô phỏng / tham số mặc định), `--von` (vốn nhập hàng mỗi ngày,
mặc định 10 triệu), `--so-ngay` (mặc định 365 với dữ liệu mô phỏng, 120 với dữ liệu thật), `--so-lan` (mặc định 20), `--out` (mặc định `nghien_cuu/output`),
`--bo-ngay-dau` (mặc định 30), và các cờ `--hoc-lai`, `--do-nhay`, `--xu-huong`, `--chinh-can-order`, `--ton-kha-dung`, `--ty-le-lifo`, `--do-nhay-han-dung`.
Trên Windows, lỗi in tiếng Việt thì đặt `PYTHONIOENCODING=utf-8`.

## Cách hoạt động

```mermaid
flowchart TD
  D1["Bước 1: doanh số<br/>du_lieu_mo_phong (2023–2024, seed 42) hoặc loi.chuan_hoa_ban_hang"] --> D2
  DM["mặt hàng / nguồn / khu<br/>file hoặc nm.mat_hang_mac_dinh, nguon_mac_dinh, khu_mac_dinh"] --> D2
  D2["Bước 2–3: nm.ke_hoach<br/>dự báo mùa vụ + hạn dùng Q10 + θ + SS/ROP/Q* (tinh_rop mặc định loi.chinh_sach)"] --> D5
  D2 --> KD["loi.kiem_dinh_theo_mua → kiem_dinh_du_bao_theo_mua.csv"]
  D5["Bước 5: mo_phong_lap<br/>N lần × chính sách A, B, C, C+G, C+G+E, D (nm.mo_phong_cua_hang)"] --> D6
  D6["Bước 6: nm.chi_phi_cua_hang → tong_hop → CSV, JSON, hình 1–5"]
```

- **Dữ liệu mô phỏng**: `MAT_HANG_MO_PHONG` (6 mặt hàng: bán cơ sở / ngày, biên độ Tết, biên độ Trung thu), `HE_SO_THU` (T2..CN). `nhu_cau_ky_vong` = cơ sở × hệ số thứ ×
  (1 + đỉnh Tết + đỉnh Trung thu, trũng sau Tết); `sinh_nhu_cau` bốc Poisson quanh kỳ vọng nhân nhiễu log-chuẩn. `du_lieu_mo_phong` sinh 2023-01-01 → 2024-12-31.
  Cùng `sinh_nhu_cau` này cũng sinh doanh số cho dữ liệu mẫu của app web (`may_chu/du_lieu_mau.py`).
- **Dự báo** (`tinh_toan/loi.py`): nhu cầu = mức nền (`SO_NGAY_NEN` = 56 ngày ngoài mùa vụ) × hệ số thứ × hệ số Tết (cửa sổ `CUA_SO_TET` −60…+30 ngày) × hệ số Trung thu
  (`CUA_SO_TRUNG_THU` −45…+10). Ngày Tết / Rằm tháng Tám âm lịch đã quy đổi sang dương lịch ở `TET`, `TRUNG_THU`. Dưới `NGAY_DAY_DU` = 60 ngày đo được thì dùng
  `du_bao_khoi_dong` (ước lượng người bán có trọng số `TRONG_SO_UOC_LUONG` = 7 ngày). Phương sai Var = a·d + b·d² đo ngoài mẫu. Hàm: `hoc_mua_vu`, `du_bao_nhu_cau`,
  `kiem_dinh_theo_mua`. Chi tiết dự báo của app web: [02_du_bao_nhu_cau.md](02_du_bao_nhu_cau.md).
- **Hàng dễ hỏng** (`tinh_toan/nhieu_mat_hang.py`): `han_dung_hieu_dung` = hạn in × Q10^((T_chuẩn − T_khu)/10), hệ số chặn trong [`RUT_NGAN_TOI_DA` 0,3; `KEO_DAI_TOI_DA` 1,5],
  tối thiểu 3 ngày. `chuan_bi` tính `han_con_khi_nhan` = (hạn in − tuổi khi nhận) × hệ số nhiệt, θ hiệu dụng = θ ÷ hệ số nhiệt, và tỷ lệ giữ hàng hiệu dụng
  (lãi vốn + 365θ + bảo quản). Tham số mặc định: `_MH`, `_NGUON`, `_KHU`; tên cột file: `COT_MAT_HANG`, `COT_NGUON`, `COT_KHU`.
- **Chính sách từng mặt hàng**: `loi.chinh_sach` cho SS, ROP (xấp xỉ chuẩn: SS = z·√(ΣVar + (μ/L)²·σ_LT²), ROP = μ + SS) và Q* (`q_theo_ngay`: EOQ động, trần 60 % hạn dùng
  `ALPHA_HAN_DUNG`). B dùng `chinh_sach_eoq_tinh` (cố định từ trung bình lịch sử).
- **Nhập gộp can-order** (`dat_hang_gop`, chính sách D): có mặt hàng chạm ROP thì đi một chuyến tới nguồn đó; trong chuyến, mặt hàng cùng nguồn có vị thế ≤ ROP + nhu cầu
  `HE_SO_CAN_ORDER`·T* ngày (mặc định 0,5) được mua kèm. T* là chu kỳ chung (`chu_ky_chung`, hệ số bội k_i khi `DUNG_HE_SO_BOI`), tối đa `CHU_KY_TOI_DA` = 60 ngày,
  không quá 60 % hạn còn khi nhận, làm tròn theo quy cách (`lam_tron`). Vượt vốn / sức chứa thì `cat_theo_rang_buoc` tìm số ngày đủ bán lớn nhất thoả mọi ràng buộc;
  `muc_khan_cap` cho nguồn sắp hết dùng vốn trước.
- **Mô phỏng** (`mo_phong_cua_hang`): mỗi ngày hàng về → loại lô hết hạn → hao hụt θ → bán FIFO (hoặc một phần khách lấy hàng mới, `ty_le_lifo`) → quyết định đặt cuối ngày.
  `TEN_CS` đặt tên 6 chính sách, `CAU_HINH` bật gộp chuyến / tồn khả dụng; `DUNG_TON_KHA_DUNG = False` (tồn khả dụng EWA tắt khỏi quyết định).
  `mo_phong_lap` chạy cấu hình `CONG_BANG` (mọi chính sách cùng ràng buộc) và `THAM_KHAO` (không ràng buộc), lead time từ `sinh_lead_times`.
- **Độ nhạy**: `do_nhay_muc_phuc_vu` (mức phục vụ 0,80–0,98 × hệ số mất khách 1–3), `do_nhay_han_dung` (tuổi khi nhận, khách chọn hàng mới, kéo dài hạn khi cất lạnh),
  `chinh_can_order` (dò lưới hệ số can-order 0; 0,25; 0,5; 0,75; 1). Hình: `ve_bieu_do` (hình 1–4), `ve_do_nhay` (hình 5).

### ROP của nghiên cứu khác ROP của app web (cố ý)
| | Phần nghiên cứu | App web |
|---|---|---|
| Hàm | `loi.chinh_sach` | `khuyen_nghi.chinh_sach` (`nguong_dat`, `an_toan`) |
| Cách tính | Xấp xỉ chuẩn cho lead time | Phân vị của nhu cầu theo phân bố lead time rời rạc (1, 2, 3… ngày) cộng phần hụt dưới mức báo (xem `DU_AN.md` mục 3.1, [01_tong_quan_va_khuyen_nghi.md](01_tong_quan_va_khuyen_nghi.md)) |
| Q* | `loi.q_theo_ngay` | dùng chung `loi.q_theo_ngay` |

Hai hàm **không được gộp**: mọi số trong `nghien_cuu/output/` và bảng kết quả của `DU_AN.md` tính từ `loi.chinh_sach`. Muốn so sánh thì truyền hàm kia qua
`nhieu_mat_hang.ke_hoach(tinh_rop=...)` và ghi ra thư mục khác bằng `--out`. Theo `DU_AN.md`, ROP hỗn hợp thấp hơn xấp xỉ chuẩn ở CSL 90–95 % và cao hơn ở 99 %.

## Kết quả chính (trích `tai_lieu/DU_AN.md` mục 5)
Mọi chính sách cùng giới hạn vốn 10 triệu/ngày và sức chứa, cùng nhu cầu và lead time, bỏ 30 ngày khởi động; 6 mặt hàng × 20 lần lặp × 335 ngày.

| Chính sách | Tổng chi phí | Số chuyến | CSL đạt |
|---|---|---|---|
| A. Kinh nghiệm | 17,47 tr | 134 | 97,5 % |
| B. EOQ cổ điển | 13,11 tr | 80 | 94,7 % |
| C. EOQ động từng mặt hàng | 10,34 tr | 90 | 98,1 % |
| **D. Nhập gộp** | **8,02 tr** | **69** | 98,9 % |

- D rẻ hơn C 22,4 % ± 3,2 (thắng 20/20 lần); trên dữ liệu thử 18,8 % ± 9,5 (19/20).
- Tiết kiệm chủ yếu từ gộp chuyến + mua kèm (−2,3 tr); bỏ mua kèm thì chi phí tăng khoảng 35 %; tồn khả dụng đóng góp ≈ 0.
- Dự báo đỉnh Tết sai 29 % (mô phỏng) / 47 % (dữ liệu thử, 1 mùa), so với 71 % / 66 % của "năm ngoái cùng ngày".
- CSL đạt 97–99 % so với mục tiêu 95 %; mức 0,95 vẫn cho chi phí thấp nhất. Hàng nhập về đã cũ 50 % hạn làm chi phí tăng 0,4–0,9 tr.
- Tham số đa số là **giả định minh hoạ** (`DU_AN.md` mục 4); mọi hiệu quả phải đo lại bằng dữ liệu thật.

## Quy tắc và ràng buộc
- **Không xoá `nghien_cuu/output/`** (kết quả đã dùng trong bài thi). Chạy thử luôn kèm `--out` tới thư mục tạm; chỉ ghi `output/` khi cố ý cập nhật kết quả chính thức.
- **Đổi kết quả số** (thuật toán, tham số mặc định, hằng như `HE_SO_CAN_ORDER`): chạy `python -m nghien_cuu.pipeline`, rồi cập nhật bảng kết quả trong `tai_lieu/DU_AN.md`
  (AGENTS.md mục 2 bước 7) và kiểm số liệu khớp `nghien_cuu/output/`.
- Chiều phụ thuộc: `nghien_cuu → tinh_toan`; `tinh_toan/` không import `fastapi`, `openai`, `may_chu`, `tro_ly_ai`, import nội bộ dùng tương đối.
- Không sửa `du_lieu_thu/` (test phụ thuộc).

## Dữ liệu
- Đọc: file người dùng qua `--du-lieu`, `--mat-hang`, `--nguon`, `--khu` (CSV / Excel); `du_lieu_thu/` dùng cho test.
- Ghi vào `--out`: `du_lieu_lich_su_mo_phong_2023_2024.csv`, `kiem_dinh_du_bao_theo_mua.csv`, `ke_hoach_ton_kho_theo_ngay.csv`, `tham_so_dan_xuat.csv`,
  `ket_qua_mo_phong_chi_tiet.csv`, `chi_phi_theo_mat_hang.csv`, `muc_phuc_vu_theo_mat_hang.csv`, `ket_qua_tong_hop.json`, `hinh1_chi_phi.png` … `hinh5_do_nhay.png`,
  và khi bật cờ: `chinh_can_order.csv`, `do_nhay_han_dung.csv`, `do_nhay_muc_phuc_vu.csv`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`pipeline.py`](../../nghien_cuu/pipeline.py) | `main`, `MAT_HANG_MO_PHONG`, `HE_SO_THU`, `nhu_cau_ky_vong`, `sinh_nhu_cau`, `du_lieu_mo_phong`, `_doc_bang`, `CONG_BANG`, `THAM_KHAO`, `mo_phong_lap`, `tong_hop`, `do_nhay_muc_phuc_vu`, `do_nhay_han_dung`, `chinh_can_order`, `ve_bieu_do`, `ve_do_nhay` | Luồng dòng lệnh, dữ liệu mô phỏng, mô phỏng lặp, độ nhạy, hình |
| [`loi.py`](../../tinh_toan/loi.py) | `TET`, `TRUNG_THU`, `chuan_hoa_ban_hang`, `hoc_mua_vu`, `du_bao_nhu_cau`, `du_bao_khoi_dong`, `kiem_dinh_theo_mua`, `chinh_sach`, `q_theo_ngay`, `chinh_sach_eoq_tinh`, `mo_phong`, `ngay_cham_diem_dat`, `ALPHA_HAN_DUNG` | Dự báo mùa vụ, SS / ROP / EOQ, mô phỏng một mặt hàng (bản web dùng `mo_phong` trong `khuyen_nghi.do_muc_phuc_vu`) |
| [`nhieu_mat_hang.py`](../../tinh_toan/nhieu_mat_hang.py) | `han_dung_hieu_dung`, `chuan_bi`, `ke_hoach`, `dat_hang_gop`, `chu_ky_chung`, `cat_theo_rang_buoc`, `muc_khan_cap`, `HE_SO_CAN_ORDER`, `DUNG_HE_SO_BOI`, `TEN_CS`, `CAU_HINH`, `DUNG_TON_KHA_DUNG`, `mo_phong_cua_hang`, `chi_phi_cua_hang`, `muc_phuc_vu_dat_duoc`, `sinh_lead_times` | Hàng dễ hỏng, nhập gộp, ràng buộc, mô phỏng cả cửa hàng |
| [`khuyen_nghi.py`](../../tinh_toan/khuyen_nghi.py) | `chinh_sach`, `nguong_dat` | ROP của app web (để đối chiếu) |

## Kiểm thử
- `tests/test_loi.py`: `test_he_so_tet_bat_duoc_dinh_mua_vu`, `test_chinh_sach_rop_lon_hon_nhu_cau_trong_lead_time`, `test_it_hon_60_ngay_bi_tu_choi`.
- `tests/test_nhieu_mat_hang.py`: `test_han_dung_theo_nhiet_do`, `test_ke_hoach_dung_cach_tinh_rop_duoc_truyen`, `test_can_bang_ton_kho`, `test_D_khong_vuot_von_va_suc_chua`,
  `test_cat_theo_rang_buoc_uu_tien_mat_hang_sap_het`, `test_phan_bo_chi_phi_chuyen_khop_tong`.
- `tests/test_giai_doan_2.py` … `test_giai_doan_5.py`: sinh nhu cầu, bỏ ngày đầu, mức phục vụ đạt được, ngày vắng = thiếu dữ liệu, kiểm định theo mùa, tuổi khi nhận,
  θ theo nhiệt, không đảo thứ tự giao, sức chứa, `test_he_so_can_order_0_it_mua_kem_hon`, `test_muc_khan_cap_xep_nguon_sap_het_truoc`, `test_D_mac_dinh_khong_dung_ton_kha_dung`.
- `tests/test_khuyen_nghi.py::test_hai_cach_tinh_rop_co_y_khac_nhau`: khoá việc hai hàm ROP khác nhau ở ROP, giống nhau ở Q*.
- Fixture `ban_hang_mo_phong`, `ke_hoach_mo_phong`, `bo_thu` trong `tests/conftest.py`.

## Muốn sửa thì
- Ngày Tết / Trung thu, công thức mùa vụ → `TET`, `TRUNG_THU`, `hoc_mua_vu`, `du_bao_nhu_cau` (`loi.py`); ảnh hưởng cả app web.
- SS / ROP / EOQ của mô phỏng → `loi.chinh_sach`, `q_theo_ngay` (đổi số đã công bố: làm theo quy trình ở trên).
- Hạn dùng, hư hỏng, tham số mặc định → `han_dung_hieu_dung`, `chuan_bi`, `_MH`, `_NGUON`, `_KHU`.
- Nhập gộp, can-order, ràng buộc, chính sách A/B/C/D → `dat_hang_gop`, `HE_SO_CAN_ORDER`, `mo_phong_cua_hang`, `TEN_CS`, `CAU_HINH`.
- Bộ sinh doanh số → `sinh_nhu_cau`, `MAT_HANG_MO_PHONG` (đổi cả dữ liệu mẫu của app).
- Tham số dòng lệnh, file kết quả, hình → `main`, `ve_bieu_do`, `ve_do_nhay`.

## Giới hạn hiện tại
- Tham số phần lớn là giả định; cần ít nhất 2 mùa Tết để dự báo đỉnh tốt.
- Chưa có độ ẩm, hàng thay thế, giảm giá hàng sắp hết hạn, vốn theo dòng tiền (`DU_AN.md` mục 5).
- Cách làm tròn trần hạn dùng (`int` hay `ceil`) chưa được thống nhất giữa các chỗ dùng, vì thống nhất sẽ đổi số đã công bố (`DU_AN.md`, lịch sử "Gộp hai công thức ROP").
- Chạy đầy đủ (20 lần lặp, nhiều cấu hình) mất thời gian; chạy thử dùng `--so-lan 1`.
