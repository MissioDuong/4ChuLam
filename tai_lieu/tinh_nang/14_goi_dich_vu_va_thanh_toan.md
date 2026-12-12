# Gói dịch vụ và thanh toán

> **Ai dùng:** người quản lý kho (mua / gia hạn), admin (xác nhận tiền), khách chưa đăng nhập (xem bảng giá) · **Gói cần:** không · **Màn hình:** `#/bang-gia` (công khai), `#/goi` (người quản lý kho), `#/thanh-toan` (admin)

## Tính năng này làm gì
Kho trả tiền theo gói. Gói quyết định kho dùng được những phần nào (đơn hàng, cổng nhà cung cấp, trợ lý AI), tối đa bao nhiêu chủ hàng
gửi hàng và bao nhiêu mặt hàng. Hết hạn thì vẫn xem được số liệu nhưng không ghi thêm được. Mua gói bằng chuyển khoản: kho tạo yêu cầu,
chuyển tiền đúng nội dung, admin thấy tiền về thì bấm xác nhận và gói được kích hoạt.

## Cách dùng
- **Xem bảng giá** (`#/bang-gia`, `ve_bang_gia`): công tắc "Trả theo tháng" / "Trả 12 tháng · tặng 2 tháng"; gói Doanh nghiệp có nút "Gửi liên hệ".
- **Mua / gia hạn** (`#/goi`, `ve_goi` trong `web/js/tai_khoan.js`): xem gói hiện tại, ngày hết hạn, số chủ hàng đang gửi, lượt và token AI tháng này;
  chọn gói và số tháng, bấm "Chọn gói này" / "Gia hạn". App hiện thẻ chuyển khoản (`the_chuyen_khoan`): ngân hàng, số tài khoản, số tiền,
  nội dung `SS <mã>`, có nút Chép và nút "Huỷ yêu cầu này".
- **Admin xác nhận** (`#/thanh-toan`, `ve_thanh_toan` trong `web/js/cac_ben.js`): bảng "Chờ xác nhận" có nút "Đã nhận tiền" / "Từ chối" (hỏi lý do),
  bảng liên hệ gói Doanh nghiệp (nút "Đã liên hệ"), lịch sử thanh toán.
- **Khi thiếu quyền**: mục menu cần tính năng có biểu tượng khoá; màn hình hiện khối mời nâng cấp (`khoa_goi`); lỗi 403 có `can_nang_cap`
  thì giao diện thêm liên kết "Xem gói dịch vụ →".

## Cách hoạt động

```mermaid
sequenceDiagram
  participant K as Kho (ve_goi)
  participant A as ung_dung.py
  participant G as goi_dich_vu.py
  participant Q as Admin (ve_thanh_toan)
  K->>A: POST /api/goi-cua-toi/yeu-cau {goi, so_thang}
  A->>G: tao_yeu_cau → huỷ yêu cầu cũ còn chờ, tạo mã, số tiền, "SS <mã>"
  A-->>Q: thông báo "Yêu cầu thanh toán mới"
  K->>K: chuyển khoản ngoài app
  Q->>A: POST /api/quan-tri/thanh-toan/{ma}/xac-nhan
  A->>G: xac_nhan_thanh_toan → _dat_goi (đặt gói, lùi ngày hết hạn)
  A-->>K: nhật ký + thông báo "Gói ... đã được kích hoạt"
```

**Các gói** (`goi_dich_vu.GOI`; giá là giả thuyết của đề tài):

| Mã | Tên | Giá / tháng | Chủ hàng gửi tối đa | Mặt hàng tối đa | Lượt AI / tháng | Token AI / tháng | Tính năng |
|---|---|---|---|---|---|---|---|
| `dung_thu` | Dùng thử | 0 (không mua được) | 20 | không giới hạn | 100 | 600.000 | tất cả |
| `co_ban` | Cơ bản | 199.000 | 5 | 150 | 0 | 0 | `nhap_lieu`, `khuyen_nghi`, `muc_yen_tam`, `ban_tin`, `chu_hang` |
| `nang_cao` | Nâng cao | 449.000 | 20 | không giới hạn | 300 | 2.000.000 | tất cả |
| `doanh_nghiep` | Doanh nghiệp | liên hệ (không mua được) | không giới hạn | không giới hạn | không giới hạn | không giới hạn | tất cả |

- `TINH_NANG` có 8 mã: `nhap_lieu`, `khuyen_nghi`, `muc_yen_tam`, `ban_tin`, `chu_hang`, `don_hang`, `cong_ncc`, `ai`.
- `gia(ma_goi, so_thang)`: 12 tháng chỉ tính 10 tháng. Số tháng mua được: `THANG_HOP_LE` = (1, 3, 6, 12). Dùng thử `NGAY_DUNG_THU` = 30 ngày,
  tính lại từ ngày admin duyệt (xem [13_tai_khoan_va_phe_duyet.md](13_tai_khoan_va_phe_duyet.md)).
- **Hết hạn**: `con_ngay` = ngày hết hạn trừ hôm nay; `het_han` khi `con_ngay < 0` (vẫn dùng được hết ngày hết hạn).
  `thong_tin` trả `tinh_nang: []` khi hết hạn, nên giao diện khoá mọi tính năng.
- **Chặn ở máy chủ** (`ung_dung.py`): `ghi()` gọi `kiem_ghi` (chỉ cần gói còn hạn); `ghi("tính_năng")` gọi `kiem_quyen` (còn hạn và gói có tính năng);
  `dung("ai")` là `ghi("ai")` cho thao tác chỉ đọc. Thiếu quyền ném `LoiGoi` (lớp con của `dv.LoiNhap`); bộ bắt lỗi `_loi_goi` trả
  403 `{"loi": ..., "can_nang_cap": true}`. Đường dẫn chỉ xem (`XEM_KHO`, `CHU_KHO`) không xét gói, nên gói hết hạn vẫn xem được.
- **Chủ hàng đang gửi** (`chu_hang_dang_gui`): chủ hàng có ít nhất một mặt hàng trong kho, trừ phần hàng của chính chủ kho
  (`ma_chu_hang_cua_chu_kho`). Chủ hàng rút hết hàng thì thôi bị tính.
- **Giới hạn khi thêm / sửa mặt hàng** (`kiem_them_mat_hang`): thêm mới vượt `toi_da_mat_hang` thì chặn; gán mặt hàng cho một chủ hàng mới
  khi số chủ hàng đang gửi đã bằng `toi_da_chu_hang` thì chặn (bỏ qua chính mặt hàng đang sửa). Gọi ở `POST/PUT /api/mat-hang`.
  Nhập file dùng `kiem_them_nhieu` (cùng luật, tính cho cả loạt mặt hàng mới của file trước khi ghi): ở mọi đường xem trước và nhập của
  `/api/nhap-file/...`.
- **Lượt và token AI** (bảng `luot_ai`, theo `ma_kho` + tháng `YYYY-MM`):
  - `ung_dung._tieu_luot_ai` chỉ trừ khi AI dùng được (có khoá); gọi `gdv.tieu_luot_ai` rồi `ket_noi.dat_lai_token()`; `_ghi_token_ai` ghi xong
    cũng đặt lại bộ đếm.
    Gọi ở `/api/ai/chat`, `/api/ai/giai-thich`, `/api/ban-tin`, `/api/don-hang/{ma}/soan-tin`, `/api/nhap-file/ai-sap-xep`.
  - `tieu_luot_ai` ném `LoiGoi` khi hết token (kiểm trước) hoặc hết lượt. Bản tin và soạn tin khi đó trả câu mẫu kèm `loi`;
    chat trả `san_sang: False`; giải thích và AI sắp xếp file trả 403.
  - `ung_dung._ghi_token_ai` (trong `finally`) cộng số token thật (`ket_noi.token_da_dung()`) bằng `gdv.ghi_token_ai`.
  - `muc_dung_ai` viết sẵn câu cho bảng trợ lý, `muc`: `khong_co` · `du` · `sap_het` (còn ≤ 20 %) · `het` (mở lại đầu tháng sau).
    Trả trong `han_muc` của `/api/ai/trang-thai`, `/api/ai/chat` và mọi đường dẫn AI khác của kho (`ung_dung._han_muc`); giao diện hiện
    ngay chỗ vừa dùng AI (`o_muc_ai`, `bao_muc_ai` trong `web/js/nen_tang.js`) và trong khung trợ lý (`lay_han_muc`).
  - Chi phí ước tính cho admin: `CHI_PHI_TRIEU_TOKEN` = 8.000 đ / 1 triệu token; nếu chưa có token thì dùng `CHI_PHI_LUOT_AI` = 30 đ / lượt.
- **Thanh toán**: `tao_yeu_cau` chỉ nhận gói `mua_duoc`, huỷ yêu cầu còn chờ của kho, tạo mã, `so_tien = gia(...)`, `noi_dung_ck = "SS <mã>"`.
  `xac_nhan_thanh_toan` ghi `loai`: `mua_moi` (đang dùng thử), `gia_han` (cùng gói), `doi_goi`. Hạn mới do `han_moi` tính (`_dat_goi` và
  admin gia hạn tay đều gọi): đang dùng thử → từ hôm nay; cùng gói → nối tiếp ngày hết hạn cũ (đã hết hạn thì từ hôm nay); ĐỔI GÓI giữa kỳ →
  số ngày còn lại của gói cũ được quy đổi theo giá (ngày × giá cũ ÷ giá mới, vd. còn 30 ngày gói 199k sang gói 449k thành 13 ngày) rồi
  cộng số tháng vừa mua. `tao_yeu_cau` lưu sẵn `han_du_kien` (hạn nếu được xác nhận hôm nay) để thẻ chuyển khoản nói trước cho kho, và
  CHẶN hạ gói khi kho đang có nhiều mặt hàng / chủ hàng đang gửi hơn giới hạn của gói định mua. `tu_choi_thanh_toan` lưu lý do.
- **Tài khoản nhận tiền** (`thong_tin_chuyen_khoan`): đọc biến môi trường `SMARTSTOCK_NGAN_HANG`, `SMARTSTOCK_SO_TAI_KHOAN`,
  `SMARTSTOCK_CHU_TAI_KHOAN`; `da_cau_hinh` khi có ngân hàng và số tài khoản. Chưa cấu hình thì thẻ chuyển khoản báo "chưa cấu hình tài khoản
  nhận tiền", yêu cầu vẫn được ghi. Code không chứa số tài khoản nào.

## Quy tắc và ràng buộc
- Gói hết hạn: mọi đường dẫn GHI của người quản lý kho bị chặn, trừ mua gói (`/api/goi-cua-toi/...` dùng `CHU_KHO`) và đổi mật khẩu.
  Câu báo: "Gói … đã hết hạn ngày …: bạn vẫn xem được số liệu nhưng chưa ghi thêm được. Hãy gia hạn ở trang Gói dịch vụ."
- Thiếu tính năng: "Gói … chưa có: …. Nâng lên gói … ở trang Gói dịch vụ để dùng." (gói cần là gói rẻ nhất có tính năng đó).
- Giao diện ẩn / khoá theo `tt.toi.goi.tinh_nang` (`co()`, `khoa_goi()` trong `nen_tang.js`; cột thứ 5 của `MENU` trong `ung_dung.js`),
  nhưng máy chủ mới là nơi chặn thật.
- Mỗi kho chỉ có một yêu cầu chờ; app không giữ tiền, không nối cổng thanh toán.
- Admin dùng trợ lý AI riêng (`/api/quan-tri/ai/chat`), không tính lượt theo gói.
- Nhật ký: `yeu_cau_mua_goi`, `huy_yeu_cau`, `xac_nhan_thanh_toan`, `tu_choi_thanh_toan`, `gia_han_tay` (nhóm `goi`).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/goi` | công khai | Bảng giá (`bang_gia`), `TINH_NANG`, ngày dùng thử, số tháng hợp lệ |
| POST | `/api/lien-he` | công khai | Liên hệ gói Doanh nghiệp (`gui_lien_he`), báo admin |
| GET | `/api/goi-cua-toi` | `CHU_KHO` | Gói hiện tại + `luot_ai` + `so_chu_hang`, 10 yêu cầu gần nhất, thông tin chuyển khoản |
| POST | `/api/goi-cua-toi/yeu-cau` | `CHU_KHO` | Tạo yêu cầu mua / gia hạn, báo admin |
| POST | `/api/goi-cua-toi/yeu-cau/{ma}/huy` | `CHU_KHO` | Huỷ yêu cầu đang chờ |
| GET | `/api/ai/trang-thai` | đã đăng nhập, đã duyệt | AI sẵn sàng?, `co_trong_goi`, `han_muc` |
| GET | `/api/quan-tri/thanh-toan` | `QUAN_TRI` | Yêu cầu (trừ đã huỷ) + liên hệ |
| POST | `/api/quan-tri/thanh-toan/{ma}/xac-nhan` | `QUAN_TRI` | Đã nhận tiền: đặt gói, gia hạn, báo kho |
| POST | `/api/quan-tri/thanh-toan/{ma}/tu-choi` | `QUAN_TRI` | Từ chối kèm lý do, báo kho |
| POST | `/api/quan-tri/lien-he/{ma}/da-xu-ly` | `QUAN_TRI` | Đánh dấu đã liên hệ |
| POST | `/api/quan-tri/khach/{ma_kho}/gia-han` | `QUAN_TRI` | Gia hạn tay 1–36 tháng, đổi gói tuỳ chọn (xem [15_quan_tri_admin.md](15_quan_tri_admin.md)) |

Đường dẫn ghi theo gói: `ghi()` (CRUD mặt hàng / nhà cung cấp / chủ hàng, gộp mặt hàng, trả lời yêu cầu chủ sạp, báo hết hạn),
`ghi("nhap_lieu")` (số bán, tải doanh số, nhập file, lô hàng), `ghi("don_hang")` (mọi thao tác ghi đơn hàng), `ghi("chu_hang")` (tạo mã mời),
`dung("ai")` (chat, giải thích, AI sắp xếp file).

## Dữ liệu
- `khach`: `ma_kho`, `ten`, `goi`, `ngay_bat_dau`, `ngay_het_han`, `da_nhac`, `nganh`, `trang_thai_duyet`…
- `yeu_cau_thanh_toan` (theo kho): `ma`, `goi`, `so_thang`, `so_tien`, `noi_dung_ck`, `trang_thai` (`cho_xac_nhan`, `da_xac_nhan`, `tu_choi`, `huy`),
  `ngay_tao`, `luc_tao`, `ngay_xu_ly`, `ly_do`, `loai`.
- `luot_ai`: `ma_kho`, `thang`, `so_luot`, `so_token`.
- `lien_he`: `ma`, `ten`, `lien_he`, `loi_nhan`, `ngay`, `da_xu_ly`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `GOI`, `TINH_NANG`, `NGAY_DUNG_THU`, `NGAY_SAP_HET`, `THANG_HOP_LE`, `gia`, `bang_gia` | Gói, giá |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `LoiGoi`, `con_ngay`, `het_han`, `co_quyen`, `kiem_ghi`, `kiem_quyen`, `thong_tin` | Quyền theo gói |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `ma_chu_hang_cua_chu_kho`, `chu_hang_dang_gui`, `kiem_them_mat_hang`, `kiem_them_nhieu` | Đếm chủ hàng, giới hạn |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `luot_ai`, `tieu_luot_ai`, `ghi_token_ai`, `muc_dung_ai`, `CHI_PHI_LUOT_AI`, `CHI_PHI_TRIEU_TOKEN` | Lượt và token AI |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `thong_tin_chuyen_khoan`, `tao_yeu_cau`, `yeu_cau_cua_toi`, `huy_yeu_cau`, `xac_nhan_thanh_toan`, `tu_choi_thanh_toan`, `_dat_goi`, `ds_yeu_cau`, `gui_lien_he` | Thanh toán |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `ghi`, `dung`, `_loi_goi`, `_tieu_luot_ai`, `_ghi_token_ai` | Chặn theo gói, đếm AI |
| [`ket_noi.py`](../../tro_ly_ai/ket_noi.py) | `dat_lai_token`, `ghi_token`, `token_da_dung` | Đếm token thật của một lượt |
| [`tai_khoan.js`](../../web/js/tai_khoan.js) | `ve_bang_gia`, `ve_goi`, `the_goi`, `the_chuyen_khoan` | Bảng giá, mua gói |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_thanh_toan` | Admin xác nhận / từ chối thanh toán, liên hệ |
| [`nen_tang.js`](../../web/js/nen_tang.js) | `co`, `khoa_goi` | Ẩn / khoá giao diện theo gói |
| [`tro_ly.js`](../../web/js/tro_ly.js) | `lay_han_muc` | Câu mức AI còn lại |

## Kiểm thử
`tests/test_goi_dich_vu.py`: `test_bang_gia_da_chot`, `test_quyen_theo_goi_va_het_han`, `test_gioi_han_150_mat_hang_goi_co_ban`,
`test_gioi_han_chu_hang_dang_gui_va_chu_hang_thoi_vu`, `test_luot_ai_theo_thang`, `test_goi_co_ban_bi_khoa_don_hang_va_ai`,
`test_het_han_chi_xem_nhung_van_mua_goi_duoc`, `test_mua_goi_admin_xac_nhan_thi_gia_han`, `test_het_luot_ai_thi_dung_cau_mau`,
`test_dung_thu_het_han_mua_thi_tinh_tu_hom_nay_va_tu_choi`, `test_lien_he_doanh_nghiep_va_admin_doi_goi`.
`tests/test_may_chu.py`: `test_het_token_ai_thi_khoa_moi_tinh_nang_ai`.

## Muốn sửa thì
- Đổi giá, giới hạn, lượt / token AI, tính năng của gói → `GOI` (và `_CO_BAN`) trong `goi_dich_vu.py`; cập nhật `test_bang_gia_da_chot`.
- Thêm tính năng mới thuộc gói → thêm mã vào `TINH_NANG`, gắn `ghi("mã")` / `dung("mã")` ở đường dẫn, cột thứ 5 của `MENU` hoặc `co("mã")` ở giao diện.
- Đổi cách đếm chủ hàng → `chu_hang_dang_gui`; đổi luật giới hạn → `kiem_them_mat_hang`.
- Đổi câu mức AI → `muc_dung_ai`; thêm chỗ gọi AI mới → gọi `_tieu_luot_ai` trước, `_ghi_token_ai` trong `finally`, trả `han_muc=_han_muc(tk)`
  và đặt `${o_muc_ai()}` cạnh nút trên giao diện.
- Đổi cách tính hạn mới khi xác nhận tiền → `_dat_goi`; tài khoản nhận tiền → biến môi trường, không sửa code.

## Giới hạn hiện tại
- Không nối cổng thanh toán: admin tự đối chiếu sao kê rồi bấm xác nhận. Đổi gói giữa kỳ không hoàn tiền: số ngày còn lại được quy đổi theo giá sang gói mới (`han_moi`); số ngày dùng thử còn lại thì bỏ.
- `khuyen_nghi`, `muc_yen_tam`, `ban_tin`, `cong_ncc` có trong `TINH_NANG` nhưng không có đường dẫn nào gọi `ghi("…")` / `dung("…")` với các mã này;
  cổng nhà cung cấp chỉ có khi có đơn đã đặt (cần `don_hang`). Bản tin và soạn tin dùng `CHU_KHO` và tự xét `co_quyen(..., "ai")` bên trong.
- Lượt AI chỉ bị trừ khi máy chủ có khoá AI; không có khoá thì mọi chỗ dùng câu mẫu và không tính lượt.
- Giá là giả thuyết cần kiểm chứng (docstring `goi_dich_vu.py`, ghi chú trên trang bảng giá).
