# Dự báo nhu cầu

> **Ai dùng:** không bấm trực tiếp; chạy ngầm mỗi khi người quản lý kho hoặc chủ sạp xem tổng quan / chi tiết · **Gói cần:** mọi gói · **Màn hình:** không có màn hình riêng; kết quả hiện ở `#/mat-hang/<mã>` (biểu đồ "Đã bán và dự báo", bảng WAPE) và trong câu "Vì sao" của thẻ ba câu

## Tính năng này làm gì
Từ sổ bán của từng mặt hàng, app đoán mỗi ngày trong 150 ngày tới sẽ bán khoảng bao nhiêu và có thể lệch bao nhiêu. App thử
nhiều cách đoán trên phần số liệu cũ mà nó chưa được học, rồi dùng cách sai ít nhất, và nói rõ đã dùng cách nào. Mặt hàng mới chưa
có số bán thì dùng ước lượng "ít nhất / thường / nhiều nhất" người bán nhập, rồi số đo dần thay thế ước lượng. Mùa Tết, Trung thu
(và ngày lễ của ngành khác) được đưa vào dự báo.

## Cách dùng
1. Ghi số bán cuối ngày ở `#/nhap` (thẻ "Hàng xuất / bán trong ngày"), hoặc nhập file ([09](09_nhap_file_excel.md)). Ngày hết hàng
   thì đánh dấu "Hôm đó hết hàng?" để app không hiểu là khách không mua.
2. Mặt hàng mới: nhập "Ngày ít nhất / Ngày thường / Ngày nhiều nhất" trong biểu mẫu mặt hàng ([03](03_mat_hang_va_trang_chi_tiet.md)).
3. Xem kết quả ở trang chi tiết: biểu đồ đã bán (xám) + dự báo 30 ngày (xanh) có khoảng dao động, dòng "Cách dự báo đang dùng",
   mục "Dự báo sai bao nhiêu? (bảng WAPE)".
4. Ngành của kho chọn lúc đăng ký (`/api/dang-ky`, trường `nganh`); ngành quyết định ngày sự kiện và tham số mặc định.

## Cách hoạt động
```mermaid
flowchart TD
  Y["chuoi_ban: sổ bán tới hết hôm qua<br/>NaN = chưa ghi hoặc hết hàng"] --> Q{"số ngày đo được<br/>< NGAY_DAY_DU (60)?"}
  Q -- có --> KD["loi.du_bao_khoi_dong<br/>mo_hinh = khoi_dong"]
  Q -- không --> N{"số ngày CÓ SỐ<br/>≥ NGAY_SO_SANH (240)?"}
  N -- có --> W["học 70 % đầu, đo WAPE trên 30 % cuối<br/>cho trung_binh, mua_vu (chỉ bánh kẹo), ai"]
  W --> C["chọn WAPE thấp nhất<br/>hệ số phương sai từ sai số ngoài mẫu"]
  N -- không --> M["mua_vu (bánh kẹo) hoặc trung_binh<br/>hệ số phương sai trên chính dữ liệu đã học"]
  C --> R["học lại trên cả chuỗi, dự báo SO_NGAY_DU_BAO ngày"]
  M --> R
```

**Chuỗi đầu vào** (`dich_vu.chuoi_ban`): ngày liên tục từ ngày ghi đầu tiên tới **hết hôm qua**; ngày không ghi và ngày đánh dấu hết hàng
là NaN (lượng bán ngày hết hàng thấp hơn nhu cầu thật nên bỏ). Chưa có ngày nào: nếu có `uoc_luong` thì chuỗi một ngày NaN, nếu không
trả `None` và mặt hàng thành màu xám "Chưa có số bán nên chưa tính được".

**Ba cách dự báo** (`du_bao_ai.du_bao`, tên hiển thị ở `TEN_MO_HINH`):
- `trung_binh`: trung bình 56 ngày cuối (bỏ NaN), sàn 0,05.
- `mua_vu` (chỉ khi `co_mua_vu`, tức ngành `banh_keo`): `loi.hoc_mua_vu` + `loi.du_bao_tu_mo_hinh`: mức nền (56 ngày ngoài mùa vụ gần
  nhất) × hệ số thứ trong tuần × hệ số Tết (cửa sổ −60…+30 ngày) × hệ số Trung thu (−45…+10 ngày). Lịch Tết / Trung thu là
  `loi.TET`, `loi.TRUNG_THU` (2018–2030).
- `ai`: `_hoc_ai`, `HistGradientBoostingRegressor` (loss Poisson, 200 vòng, learning rate 0,06, độ sâu 4) trên đặc trưng lịch
  (`dac_trung`: thứ, tháng, ngày trong năm, số ngày tới từng sự kiện của gói ngành, kẹp trong −90…+45). Vì cây không ngoại suy mức bán
  đang đổi, kết quả nhân tỷ lệ thực / dự báo của 56 ngày đo gần nhất (kẹp 0,5–2). Máy không có scikit-learn thì cách này bị bỏ qua.

**Chọn cách** (khi có ≥ 240 ngày CÓ SỐ; ngày chưa ghi và ngày hết hàng không tính, nên sổ thưa hay một dòng ghi nhầm năm không
làm lịch "đủ dài" giả): cắt tại ngày có số thứ 70 %, mỗi cách học phần đầu và dự đoán phần cuối,
WAPE = Σ|thực − dự báo| / Σ thực (`loi._wape`, bỏ NaN). Chọn WAPE nhỏ nhất; không cách nào hợp lệ thì `trung_binh`. `meta["ghi_chu"]` ghi
câu giải thích ("AI có sai số thấp nhất…", "AI không tốt hơn cách '…'…"). Dưới 240 ngày: không so sánh, `wape` rỗng.

**Phương sai**: Var = a·d̂ + b·d̂², (a, b) hồi quy bình phương sai số theo [d̂, d̂²] (`_he_so_phuong_sai`, kẹp ≥ 0; dưới 10 điểm thì
a = 1, b = 0), sàn bằng d̂ (Poisson). Lưu ở `meta["he_so_phuong_sai"]`.

**Dự báo khởi động** (dưới 60 ngày đo, `loi.du_bao_khoi_dong`): mức/ngày = (7·ước lượng thường + n·trung bình đo) / (7 + n)
(`TRONG_SO_UOC_LUONG` = 7); phương sai ngày gộp từ ((nhiều − ít)/4)² và phương sai mẫu, tối thiểu bằng mức/ngày, nhân hệ số thận trọng
1 + 3/(7 + n). Dự báo phẳng, chưa có hệ số thứ / mùa vụ. `dich_vu.tinh_mat_hang` thêm cảnh báo "Mới có N ngày số bán…".

**Gói ngành** (`nganh.GOI`): `banh_keo` (Tết, Trung thu; mặc định hạn dùng 90 ngày, số ngày hàng về 2 ± 0,7, chi phí đặt 40.000 đ, giữ hàng
25 %/năm, mức yên tâm 95 %), `hoa_tuoi` (minh hoạ: 14/2, 8/3, 20/10, 20/11; hạn 5 ngày, mức yên tâm 90 %), `van_phong_pham` (minh hoạ:
khai giảng 5/9; hạn 720 ngày). Ngày sự kiện ngành minh hoạ là dương lịch cố định 2018–2030 (`_co_dinh`). `nganh.lay` trả gói mặc định
`MAC_DINH` = `banh_keo` khi mã lạ. `su_kien_sap_toi(ma, hom_nay, trong_ngay=90)` trả các sự kiện sắp tới, gần nhất trước; tổng quan dùng
90 ngày, câu "Vì sao" dùng 60 ngày.

**Nhớ kết quả** (`dich_vu._du_bao`): khoá MD5 của (mã kho, mã mặt hàng, hôm nay, ngành, `uoc_luong`, giá trị chuỗi, ngày đầu chuỗi);
chỉ học lại khi sổ bán đổi. Dự báo lỗi (`ValueError`) thì lưu `None`.

## Quy tắc và ràng buộc
- `tinh_toan/` không import FastAPI / OpenAI / `may_chu`; dự báo là code học máy chạy trên máy chủ, không gửi gì ra dịch vụ AI ngoài.
- Ô trống trong sổ bán = chưa ghi (NaN), không phải bán 0; số âm bị chặn ở `ghi_so_ban` ("Số bán của '…' phải không nhỏ hơn 0.").
- Ngành khác bánh kẹo không dùng mô hình `mua_vu` (lịch Tết / Trung thu cứng trong `loi.py`); sự kiện của ngành chỉ vào được qua
  cách `ai` (cần ≥ 240 ngày) và câu lý do.
- Ngành minh hoạ: giao diện nhắc "gói cấu hình minh hoạ: ngày sự kiện và tham số mặc định cần người trong ngành xác nhận".
- Mã ngành khi đăng ký phải có trong `nganh.GOI` (`xac_thuc`), nếu không: "Ngành hàng không có trong danh sách." Ngành không đổi
  được trên giao diện sau khi đăng ký ([13](13_tai_khoan_va_phe_duyet.md)).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/mat-hang/{ma}/chi-tiet` | `XEM_KHO` | Trả `du_bao` (`mo_hinh`, `ten_mo_hinh`, `ghi_chu`, `wape`, `so_ngay_do`, `ngoai_mau`, `he_so_phuong_sai`) và `bieu_do.du_bao` 30 ngày (d, thấp, cao = d ± 1,28·√Var) |
| GET | `/api/tong-quan` | `XEM_KHO` | Mỗi mặt hàng có `mo_hinh`, `ten_mo_hinh`, `cau_du_bao`; `su_kien` sắp tới |
| GET | `/api/danh-muc` | `CHU_KHO` | `mac_dinh` và `nganh` (tên, ràng buộc, minh hoạ, tên sự kiện) cho biểu mẫu mặt hàng |
| GET | `/api/demo` | công khai | Danh sách ngành cho trang đăng ký |

## Dữ liệu
- Đọc: `doanh_so` (`ma_mat_hang`, `chuoi` = {"YYYY-MM-DD": số}, `het_hang` = [ngày]), `mat_hang.uoc_luong` = [ít, thường, nhiều],
  `khach.nganh`.
- Ghi: không ghi; kết quả chỉ nằm ở bộ nhớ đệm `_NHO_DU_BAO`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`du_bao_ai.py`](../../tinh_toan/du_bao_ai.py) | `du_bao`, `_hoc_ai`, `dac_trung`, `_he_so_phuong_sai`, `NGAY_SO_SANH`, `TEN_MO_HINH` | So sánh ba cách theo WAPE, phương sai |
| [`loi.py`](../../tinh_toan/loi.py) | `hoc_mua_vu`, `du_bao_tu_mo_hinh`, `du_bao_khoi_dong`, `_wape`, `TET`, `TRUNG_THU`, `NGAY_DAY_DU`, `TRONG_SO_UOC_LUONG` | Mô hình mùa vụ, dự báo khởi động |
| [`nganh.py`](../../tinh_toan/nganh.py) | `GOI`, `MAC_DINH`, `lay`, `su_kien_sap_toi` | Gói ngành |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `chuoi_ban`, `_du_bao`, `_NHO_DU_BAO`, `SO_NGAY_DU_BAO`, `goi_nganh` | Lấy chuỗi, gọi dự báo, nhớ kết quả |
| [`chi_tiet.js`](../../web/js/chi_tiet.js) | `ve_trang_mat_hang` | Bảng WAPE, dòng "Cách dự báo đang dùng" |
| [`bieu_do.js`](../../web/js/bieu_do.js) | `bieu_do_ban` | Biểu đồ đã bán + dự báo có khoảng |

## Kiểm thử
- `tests/test_khuyen_nghi.py`: `test_du_bao_so_sanh_ba_cach_va_chon_wape_thap_nhat`, `test_du_bao_nganh_khac_khong_dung_mo_hinh_tet`,
  `test_du_bao_it_du_lieu`, `test_su_kien_sap_toi`.
- `tests/test_may_chu.py`: `test_chi_tiet_what_if_va_mo_phong` (đủ ba cách trong bảng WAPE), `test_mat_hang_kiem_tra_va_bao_loi_tieng_viet`
  (mặt hàng mới dùng `khoi_dong`), `test_tong_quan_ba_cau_va_kpi` (sự kiện Tết còn 74 ngày).
- Mô hình mùa vụ của lõi: `tests/test_loi.py` (`test_he_so_tet_bat_duoc_dinh_mua_vu`, `test_du_bao_khong_am_va_dung_do_dai`),
  `tests/test_giai_doan_3.py` (`test_du_bao_bo_qua_nan`, `test_xu_huong_bat_duoc_chuoi_tang`).

## Muốn sửa thì
- Thêm cách dự báo mới → thêm vào `ung_vien` trong `du_bao_ai.du_bao` và tên vào `TEN_MO_HINH`.
- Đổi tham số Gradient Boosting hoặc đặc trưng → `_hoc_ai`, `dac_trung`.
- Đổi ngưỡng 60 / 240 ngày → `loi.NGAY_DAY_DU`, `du_bao_ai.NGAY_SO_SANH` (sửa câu chữ trong `chi_tiet.js` nói "khoảng 240 ngày").
- Thêm ngành, ngày sự kiện, tham số mặc định → `nganh.GOI`.
- Đổi cửa sổ mùa Tết / Trung thu, lịch âm → `loi.py` (`CUA_SO_TET`, `CUA_SO_TRUNG_THU`, `TET`, `TRUNG_THU`); ảnh hưởng cả phần nghiên cứu
  ([23](23_nghien_cuu_mo_phong.md)).
- Đổi số ngày dự báo → `dich_vu.SO_NGAY_DU_BAO`.

## Giới hạn hiện tại
- Dưới 240 ngày, hệ số phương sai được ước lượng trên chính dữ liệu mô hình vừa học (trong mẫu), không phải ngoài mẫu.
- Mô hình `mua_vu` chỉ biết Tết và Trung thu; ngành khác dưới 240 ngày chỉ có `trung_binh`, chưa tính ngày lễ vào d̂.
- Lịch sự kiện có sẵn tới năm 2030 (`TET`, `TRUNG_THU`, `nganh.NAM`).
- Dự báo khởi động phẳng (không có hệ số thứ / mùa vụ) cho tới khi đủ 60 ngày đo.
- Xu hướng có hãm (`hoc_mua_vu(xu_huong=True)`) có trong lõi nhưng bản web gọi mặc định (tắt).
- Ngành hoa tươi, văn phòng phẩm là minh hoạ: tham số và ngày sự kiện là giả định.
