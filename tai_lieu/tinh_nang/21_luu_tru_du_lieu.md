# Lưu trữ dữ liệu, cách ly theo kho, dữ liệu mẫu

> **Ai dùng:** máy chủ (mọi tính năng đọc / ghi qua đây); người phát triển khi chạy thử, chạy test · **Gói cần:** không · **Màn hình:** không có màn hình riêng

## Tính năng này làm gì
Mọi dữ liệu của app nằm trong **MongoDB** (database `smartstock_ai`), hoặc trong **một file JSON** khi MongoDB không chạy và khi kiểm thử.
Hai nơi lưu có cùng 5 hàm (`tim`, `tim_mot`, `them`, `sua`, `xoa`). Lớp `PhamVi(kho, ma_kho)` bọc nơi lưu và tự gắn `ma_kho` vào mọi lệnh,
nên tầng nghiệp vụ của kho này không đọc được dữ liệu của kho khác. Lần đầu mở, nếu chưa có khách nào, app tự nạp **dữ liệu mẫu**
(mô phỏng, giả định minh hoạ) kèm tài khoản demo.

## Cách dùng
- Chạy bình thường: `python -m uvicorn may_chu.ung_dung:app --port 8600`. Máy chủ chọn nơi lưu theo thứ tự ở mục dưới.
- Chạy thử không đụng dữ liệu thật: đặt `SMARTSTOCK_THU_MUC` tới một thư mục tạm (dữ liệu ghi vào `<thư mục>/smartstock.json`).
- Cố định "hôm nay" khi thử / test: đặt `SMARTSTOCK_HOM_NAY=YYYY-MM-DD`.
- Nạp lại dữ liệu mẫu: `python -m may_chu.du_lieu_mau --lam-lai`. Lệnh này **XOÁ toàn bộ** các bảng trong `BANG` của nơi lưu đang chọn rồi nạp lại;
  thiếu `--lam-lai` thì lệnh dừng và báo. **Không chạy trên dữ liệu thật khi chưa hỏi chủ dự án**; muốn thử thì đặt `SMARTSTOCK_THU_MUC` trước.

## Cách hoạt động

```mermaid
flowchart TD
  K["ung_dung.kho() (lần đầu)"] --> M["kho_du_lieu.mo_kho()"]
  M -->|"có SMARTSTOCK_THU_MUC"| F1["KhoTep(&lt;thư mục&gt;/smartstock.json)"]
  M -->|"không"| MG["KhoMongo(SMARTSTOCK_MONGO_URI hoặc MONGO_MAC_DINH)"]
  MG -->|"không kết nối được / thiếu pymongo"| F2["KhoTep(du_lieu_cua_toi/smartstock.json)"]
  F1 & MG & F2 --> N["du_lieu_mau.nap_neu_trong()"]
  N -->|"chưa có khach"| NAP["nap() + vi_du_cho_duyet()"]
  N -->|"đã có dữ liệu"| NC["nang_cap() (không xoá gì)"]
  API["mỗi yêu cầu: ung_dung.pv(tk) = PhamVi(kho(), tk['ma_kho'])"] --> DV["dich_vu / cong_cu_ai / nhap_file"]
```

- **`KhoMongo`**: `pymongo.MongoClient(uri, serverSelectionTimeoutMS=1500)`, `ping` để kiểm tra, dùng database mặc định của chuỗi kết nối.
  Đọc bỏ trường `_id`; `sua` dùng `update_many` với `$set`.
- **`KhoTep`**: giữ mọi bảng trong bộ nhớ (một `RLock`); có `duong_dan` thì sau mỗi thay đổi ghi **cả file** ra `*.tmp` rồi `os.replace`.
  `KhoTep()` không có đường dẫn = chỉ trong bộ nhớ (test dùng cách này). `_ghi_duoc` là lưới chắn cho `json.dump`: ngày (có `strftime`) → `"YYYY-MM-DD"`,
  số numpy → số thường. Lý do: một giá trị lạ lọt vào sẽ làm hỏng mọi lệnh ghi sau đó, và lỗi chỉ lộ ra khi chạy bằng file JSON.
- **Bộ lọc** chỉ là so sánh bằng trên từng trường (`_khop`); không có truy vấn khoảng, sắp xếp hay chỉ mục.
- **`PhamVi`**: `tim`, `tim_mot`, `xoa`, `sua` thêm `ma_kho` vào bộ lọc; `them` gắn `ma_kho` vào bản ghi; `sua` bỏ trường `ma_kho` khỏi giá trị mới
  (không cho chuyển bản ghi sang kho khác). Thiếu `ma_kho` thì ném `ValueError`.
- **Ngày**: lưu dạng chuỗi `YYYY-MM-DD` (`dich_vu.chuoi_ngay`, `chuoi_ngay_hoac_none`); thời điểm ghi dùng `dich_vu.luc_nay(hn)`.
  "Hôm nay" luôn lấy từ `dich_vu.hom_nay()` = `SMARTSTOCK_HOM_NAY` nếu có, không thì ngày của máy, chuẩn về 0 giờ.

### Ai được dùng kho dữ liệu trần (không qua `PhamVi`)
Theo AGENTS.md mục 1.5: tài khoản (`xac_thuc`: đăng nhập, đăng ký, mã mời), quản trị (`goi_dich_vu`: khách, gia hạn, thanh toán, liên hệ, báo cáo, chỉ thông tin
gói, tiền dịch vụ và số đếm), `phe_duyet`, `thong_bao`, `nhat_ky`, `kiem_tra` (admin xem mọi kho) và cổng nhà cung cấp (tra theo `ma_lien_ket`).
`dich_vu._boi_canh` đọc `tai_khoan` của chính kho đó. Mọi chỗ khác chỉ làm việc qua `PhamVi`.

### Dữ liệu mẫu (`du_lieu_mau.py`)
- `nap(kho, hn)`: tài khoản admin; **Kho bánh kẹo chợ Bến Thành** (3 chủ hàng, 6 mặt hàng, khoảng 2 năm doanh số sinh bằng `nghien_cuu.pipeline.sinh_nhu_cau`,
  nhật ký 2 ngày gần nhất có vài điểm bất thường cố ý); **Sạp hoa tươi Đà Lạt** (ngành thứ hai, có yêu cầu mua gói chờ xác nhận); **Tạp hoá chị Sáu**
  (dùng thử đã hết hạn); **Kho gửi hàng chợ Kim Biên** (đang chờ admin duyệt); vài thông báo mẫu; cuối cùng `chuyen_yeu_cau_cu` và `gan_ma_vach_mau`.
- `DINH_DANH_DEMO`: mã tài khoản → email demo (`...@smartstock.demo`). Mật khẩu demo là hằng `MAT_KHAU_DEMO` (và `MAT_KHAU_ADMIN_DEMO` cho admin), lưu dạng băm
  qua `xac_thuc.bam_mat_khau`; tài khoản mẫu có `demo: True` và bị chặn khi `SMARTSTOCK_DEMO=0`. `THU_GI_DEMO` gợi ý nên thử gì với từng tài khoản.
- `MA_VACH_MAU`: mã dạng EAN-13 đầu 893 do app đặt (không phải mã thật) cho 6 mặt hàng bánh kẹo; `gan_ma_vach_mau` chỉ gán cho mặt hàng chưa có mã.
- `vi_du_cho_duyet`: gộp đơn nháp (`dv.tao_don_nhap`) rồi gửi chủ sạp duyệt (`dv.gui_duyet`) để demo có sẵn đề xuất chờ trả lời.
- `nang_cap(kho)`: dữ liệu từ bản cũ: thêm email + mật khẩu demo cho tài khoản mẫu chưa có `mat_khau_bam` (V1.1), chuyển yêu cầu của chủ sạp trong nhật ký
  thành bản ghi bảng `yeu_cau_chu_hang` (V1.3, không trùng theo `ma_nk`). Không xoá gì.
- `nap_neu_trong(kho)`: chưa có `khach` → `nap` + `vi_du_cho_duyet`, trả `True`; có rồi → `nang_cap`, trả `False`.
- `lam_lai(kho)`: xoá mọi bảng trong `BANG` rồi `nap` + `vi_du_cho_duyet` (giống lần chạy đầu).

## Quy tắc và ràng buộc
- Tầng dịch vụ chỉ đọc / ghi qua `PhamVi(kho, ma_kho)` (ngoại lệ liệt kê ở trên). Đường dẫn API lấy `PhamVi` qua `ung_dung.pv(tk)`.
- Dữ liệu thật ở database `smartstock_ai` và dự phòng `du_lieu_cua_toi/`: **không sửa, không xoá, không commit**. MongoDB trên máy còn database của dự án khác
  (ví dụ `eoq_banh_keo`): không đụng vào.
- Test và chạy thử dùng `KhoTep()` trong bộ nhớ hoặc `SMARTSTOCK_THU_MUC` tới thư mục tạm.
- Tầng dịch vụ phải tự lưu đúng kiểu (chuỗi ngày, số Python); `_ghi_duoc` chỉ là lưới chắn.
- Dữ liệu mẫu là **giả định minh hoạ**, không trình bày như số liệu thật. Không ghi mật khẩu demo vào tài liệu.
- Thêm bảng mới → thêm tên vào `du_lieu_mau.BANG` (để `--lam-lai` xoá được).

## Dữ liệu
**Bảng** (`du_lieu_mau.BANG`): `khach`, `tai_khoan`, `phien`, `chu_hang`, `nha_cung_cap`, `mat_hang`, `doanh_so`, `lo_hang`, `don_hang`, `ma_moi`,
`yeu_cau_thanh_toan`, `lien_he`, `ban_tin`, `luot_ai`, `nhat_ky`, `thong_bao`, `kiem_tra`, `yeu_cau_chu_hang`.

**Biến môi trường**
| Biến | Mặc định | Dùng ở | Ý nghĩa |
|---|---|---|---|
| `SMARTSTOCK_MONGO_URI` | `MONGO_MAC_DINH` (MongoDB máy cục bộ, database `smartstock_ai`) | `kho_du_lieu.mo_kho` | Chuỗi kết nối MongoDB (có mật khẩu thì đặt ở biến môi trường / Secrets, không commit) |
| `SMARTSTOCK_THU_MUC` | không đặt | `kho_du_lieu.mo_kho` | Có thì dùng file `smartstock.json` trong thư mục này, bỏ qua MongoDB |
| `SMARTSTOCK_HOM_NAY` | ngày của máy | `dich_vu.hom_nay` | Cố định "hôm nay" (test đặt giá trị này) |
| `SMARTSTOCK_DEMO` | `"1"` | `xac_thuc` | `"0"` chặn đăng nhập tài khoản mẫu |
| `SMARTSTOCK_GIO_KIEM_TRA` | `21` | `ung_dung._kiem_tra_tu_dong` | Giờ chạy kiểm tra cuối ngày ([16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md)) |
| `SMARTSTOCK_KIEM_TRA_TU_DONG` | `"1"` | `ung_dung._kiem_tra_tu_dong` | `"0"` tắt luồng kiểm tra tự động |
| `SMARTSTOCK_NGAN_HANG`, `SMARTSTOCK_SO_TAI_KHOAN`, `SMARTSTOCK_CHU_TAI_KHOAN` | không đặt | `goi_dich_vu` | Tài khoản nhận tiền ([14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)) |

Ngoài nhóm `SMARTSTOCK_*`: `OPENAI_API_KEY`, `OPENAI_MODEL` (`tro_ly_ai/ket_noi.py`, xem [11_tro_ly_ai.md](11_tro_ly_ai.md)) và `PORT` (`trien_khai_hf/app.py`).

**File**: `du_lieu_cua_toi/smartstock.json` (dự phòng, ngoài git), `<SMARTSTOCK_THU_MUC>/smartstock.json`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`kho_du_lieu.py`](../../may_chu/kho_du_lieu.py) | `KhoTep`, `KhoMongo`, `PhamVi`, `mo_kho`, `MONGO_MAC_DINH`, `_khop`, `_ghi_duoc` | Nơi lưu, chọn nơi lưu, cách ly theo kho |
| [`du_lieu_mau.py`](../../may_chu/du_lieu_mau.py) | `BANG`, `DINH_DANH_DEMO`, `MAT_KHAU_DEMO`, `THU_GI_DEMO`, `MA_VACH_MAU`, `nap`, `nap_neu_trong`, `nang_cap`, `chuyen_yeu_cau_cu`, `gan_ma_vach_mau`, `vi_du_cho_duyet`, `lam_lai` | Dữ liệu mẫu, nâng cấp dữ liệu cũ, lệnh `--lam-lai` |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `kho`, `pv`, `_kho` | Mở nơi lưu một lần, nạp mẫu nếu trống, `PhamVi` cho từng yêu cầu |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `hom_nay`, `chuoi_ngay`, `chuoi_ngay_hoac_none`, `luc_nay`, `doc_ngay`, `sach`, `_boi_canh` | Ngày, làm sạch kết quả trả ra API |
| [`pipeline.py`](../../nghien_cuu/pipeline.py) | `sinh_nhu_cau` | Bộ sinh doanh số mô phỏng cho dữ liệu mẫu |

## Kiểm thử
- `tests/test_may_chu.py::test_kho_nay_khong_doc_duoc_kho_khac`: kho khác trả 404 / 400; `PhamVi.sua` không chuyển được bản ghi sang kho khác.
- `tests/test_may_chu.py::test_ham_sach_va_ngay`: `dv.sach` đổi NaN → `None`, ngày → chuỗi; `doc_ngay` báo lỗi tiếng Việt.
- `tests/test_duyet_va_nhap_file.py::test_don_nhap_ghi_duoc_ra_file_json_va_van_nhan_duoc_hang`: ghi `KhoTep` ra file JSON thật sau khi thêm vào đơn nháp.
- `tests/test_duyet_va_nhap_file.py::test_lam_lai_tao_lai_de_xuat_cho_chu_sap_duyet`: sau `lam_lai` có sẵn dòng đơn chờ chủ sạp duyệt.
- `tests/test_tai_khoan.py::test_nang_cap_du_lieu_v11_them_mat_khau_demo` (nâng cấp không nạp đè), `test_tat_demo_thi_tai_khoan_mau_khong_vao_duoc` (`SMARTSTOCK_DEMO=0`).
- Các fixture `c` trong `tests/test_may_chu.py`, `test_duyet_va_nhap_file.py`, `test_goi_dich_vu.py`, … dựng `KhoTep()` + `du_lieu_mau.nap` và đặt `SMARTSTOCK_HOM_NAY`.

## Muốn sửa thì
- Thêm bảng → ghi qua `PhamVi` ở tầng dịch vụ + thêm tên vào `BANG`.
- Đổi thứ tự chọn nơi lưu, database mặc định → `mo_kho`, `MONGO_MAC_DINH`.
- Thêm kiểu dữ liệu cần ghi ra JSON → `_ghi_duoc` (nhưng ưu tiên sửa chỗ lưu ở tầng dịch vụ).
- Thêm / đổi dữ liệu mẫu, tài khoản mẫu → `nap`, `_kho_banh_keo`, `_sap_hoa`, `DINH_DANH_DEMO`, `THU_GI_DEMO`.
- Dữ liệu cũ cần chuyển đổi khi lên bản mới → thêm bước vào `nang_cap` (không xoá gì).

## Giới hạn hiện tại
- `KhoTep` ghi lại cả file sau mỗi thay đổi: chậm khi dữ liệu lớn; chỉ hợp làm dự phòng / chạy thử.
- Không có giao dịch nhiều bước (transaction) hay chỉ mục; bộ lọc chỉ so sánh bằng.
- Docstring đầu `kho_du_lieu.py` chỉ liệt kê 9 bảng; danh sách đầy đủ là `du_lieu_mau.BANG`.
