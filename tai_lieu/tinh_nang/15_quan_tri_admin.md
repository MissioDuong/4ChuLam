# Quản trị (admin)

> **Ai dùng:** admin (nhóm vận hành, bên bán dịch vụ) · **Gói cần:** không · **Màn hình:** `#/tong-quan`, `#/kiem-tra`, `#/du-lieu`, `#/tai-khoan-kh`, `#/khach`, `#/thanh-toan`, `#/thong-bao`, `#/lich-su`

## Tính năng này làm gì
Admin theo dõi việc bán dịch vụ: thu được bao nhiêu tiền, kho nào sắp hết hạn, kho nào có dùng app thật hay không, ai đang chờ duyệt
hay chờ xác nhận tiền. Admin duyệt tài khoản, gia hạn tay, xác nhận thanh toán và gửi thông báo cho các kho. Admin chỉ thấy số đếm và
tiền dịch vụ, không thấy giá vốn, giá bán, giá trị tồn hay mật khẩu của khách.

## Cách dùng
Đăng nhập ở `#/quan-tri` (xem [13_tai_khoan_va_phe_duyet.md](13_tai_khoan_va_phe_duyet.md)). Menu admin (`MENU.quan_tri` trong `web/js/ung_dung.js`):

| Nhóm | Màn hình | Hàm vẽ | Làm gì |
|---|---|---|---|
| Quản lý tổng | Tổng quan thu nhập `#/tong-quan` | `quan_tri.ve_tong_quan` | Doanh thu định kỳ, đã thu theo tháng (biểu đồ 12 tháng + bảng), theo gói, gia hạn và giữ chân, chi phí AI |
| | Kiểm tra cuối ngày `#/kiem-tra` | `quan_tri.ve_kiem_tra` | Xem [16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md) |
| | Dữ liệu kho & chủ hàng `#/du-lieu` | `quan_tri.ve_du_lieu` | Hai tab "Theo kho" / "Theo chủ hàng", tìm, lọc theo gói / hạn gói / kho, sắp xếp theo cột, tải CSV |
| Vận hành dịch vụ | Tài khoản & phê duyệt `#/tai-khoan-kh` | `quan_tri.ve_tai_khoan_kh` | Duyệt / từ chối / khoá / mở khoá (xem [13_tai_khoan_va_phe_duyet.md](13_tai_khoan_va_phe_duyet.md)) |
| | Khách & gia hạn `#/khach` | `cac_ben.ve_quan_tri` | Danh sách khách xếp theo ngày còn lại, gia hạn tay (chọn gói + số tháng), "Soạn tin nhắc", "Đã nhắc" |
| | Thanh toán & liên hệ `#/thanh-toan` | `cac_ben.ve_thanh_toan` | Xác nhận / từ chối chuyển khoản, liên hệ gói Doanh nghiệp (xem [14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)) |
| | Gửi thông báo `#/thong-bao` | `quan_tri.ve_thong_bao_qt` | Gửi tới tất cả kho hoặc một kho, xem lại thông báo đã gửi và số người đã đọc |
| | Lịch sử giao dịch `#/lich-su` | `lich_su.ve` | Nhật ký mọi kho, lọc theo kho (xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md)) |

Trên điện thoại, thanh dưới đáy có 4 mục: Tổng quan, Kiểm tra, Phê duyệt, Thanh toán (`TAB_DD.quan_tri`). Chuông của admin có khối
"Cần xử lý" và tab "Toàn bộ hoạt động" (xem [18_thong_bao.md](18_thong_bao.md)); số tài khoản chờ duyệt và thanh toán chờ hiện trên menu.
Admin còn có trợ lý AI riêng chỉ đọc thông tin gói (xem [11_tro_ly_ai.md](11_tro_ly_ai.md)).

## Cách hoạt động
- **Tổng quan thu nhập** (`goi_dich_vu.bao_cao_tong`): chỉ cộng tiền của yêu cầu `da_xac_nhan` có `ngay_xu_ly`.
  - `thu_nhap`: `mrr` (mỗi kho trả phí còn hạn, không tính dùng thử: số tiền lần trả gần nhất chia số tháng nếu cùng gói, không thì `gia_thang`),
    `arr` = `mrr` × 12, `thang_nay`, `thang_truoc`, `nam_nay`, `tong`, `theo_thang` (12 tháng), `theo_goi`, `arpa`, `so_khach_tra_phi`,
    `cho_xac_nhan` (tổng tiền yêu cầu còn chờ, không cộng vào doanh thu).
  - `gia_han`: số lần theo `TEN_LOAI_TT` (mua mới từ dùng thử, gia hạn, đổi gói), `sap_het` (0–`NGAY_SAP_HET` = 14 ngày), `het_han_30`, `da_nhac`,
    giữ chân 90 ngày (`gia_han_90_ngay`, `de_mat_90_ngay`, `ty_le_giu_chan`), `dung_thu_dang_chay`, `ty_le_chuyen_doi` (dùng thử → trả phí).
  - `ai`: tổng lượt, tổng token tháng này, `chi_phi_uoc_tinh` (token × `CHI_PHI_TRIEU_TOKEN`, chưa có token thì lượt × `CHI_PHI_LUOT_AI`), lượt theo kho.
- **Dữ liệu kho & chủ hàng** (`goi_dich_vu.du_lieu_khach`): mỗi kho một dòng (gói, hạn, chủ hàng đang gửi / tối đa, chủ hàng có tài khoản, số mặt hàng,
  số lô còn hàng, lô hết hạn trong 7 ngày, số ngày có ghi số bán trong 30 ngày qua, ngày ghi gần nhất, lượt AI, tiền đã trả); mỗi chủ hàng một dòng
  (có phải phần hàng của chủ kho, có tài khoản, còn gửi hàng, số mặt hàng, lô, mức ghi số bán). `_hoat_dong` chỉ đếm NGÀY có ghi, không đọc số lượng.
  Giao diện tô "Ghi đều" (≥ 20/30), "Ghi thưa" (≥ 8/30), "Gần như bỏ" (`muc_dung` trong `quan_tri.js`).
- **Khách & gia hạn**: `/api/quan-tri/khach` trả `gdv.ds_khach` (gói, hạn, trạng thái `con_han` / `sap_het` / `het_han`, số tài khoản, số mặt hàng, `da_nhac`)
  và `gdv.thong_ke` (số khách, còn hạn, theo gói, doanh thu gói ước tính, đã thu tháng này, yêu cầu chờ, liên hệ chưa xử lý).
  Gia hạn tay (`gdv.gia_han`): 1–36 tháng, tính từ ngày hết hạn cũ hoặc hôm nay nếu đã hết, đổi gói tuỳ chọn; ghi nhật ký `gia_han_tay`, báo kho.
  "Soạn tin nhắc" gọi `tlw.viet_lai` với câu mẫu `cong_cu_ai.tin_nhac_gia_han_mau` (không có AI thì trả câu mẫu); giao diện mở ngăn kéo để chép (`mo_tin`).
- **Gửi thông báo**: `thong_bao.admin_gui` (chi tiết ở [18_thong_bao.md](18_thong_bao.md)).

## Quy tắc và ràng buộc
- Mọi đường dẫn `/api/quan-tri/...` (trừ đăng nhập) dùng `QUAN_TRI` = `can("quan_tri")`; vai trò khác nhận 403.
- `goi_dich_vu` và các phần admin đọc kho dữ liệu trần (không qua `PhamVi`) nhưng chỉ lấy thông tin gói, tiền dịch vụ và số đếm / mức hoạt động
  (quy tắc cách ly ở `AGENTS.md` mục 1.5). Màn hình Dữ liệu và Khách có hộp "Quyền riêng tư" nói rõ điều này.
- Admin xem được số lượng xuất / nhập trong nhật ký và báo cáo doanh số ngày (để kiểm tra), không xem giá vốn, giá bán, giá trị tồn.
- Admin không thấy mật khẩu, kể cả dạng băm (`phe_duyet._tk_ra`).
- Lỗi nhập: gia hạn ngoài 1–36 tháng, gói không hợp lệ, kho không tồn tại → 400 với câu tiếng Việt (`dv.LoiNhap`).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/quan-tri/tong-quan` | `QUAN_TRI` | `bao_cao_tong` |
| GET | `/api/quan-tri/du-lieu` | `QUAN_TRI` | `du_lieu_khach` |
| GET | `/api/quan-tri/khach` | `QUAN_TRI` | `ds_khach`, `thong_ke`, danh sách gói, nơi lưu |
| POST | `/api/quan-tri/khach/{ma_kho}/gia-han` | `QUAN_TRI` | Gia hạn tay `{so_thang, goi}` |
| POST | `/api/quan-tri/khach/{ma_kho}/da-nhac` | `QUAN_TRI` | Ghi ngày đã nhắc gia hạn |
| POST | `/api/quan-tri/khach/{ma_kho}/soan-nhac` | `QUAN_TRI` | Soạn tin nhắc gia hạn (AI hoặc câu mẫu) |
| GET | `/api/quan-tri/tai-khoan` | `QUAN_TRI` | Tài khoản bên mua (xem file 13) |
| POST | `/api/quan-tri/tai-khoan/{ma_kho}/{viec}` | `QUAN_TRI` | Duyệt / từ chối / khoá / mở khoá |
| GET | `/api/quan-tri/thanh-toan` | `QUAN_TRI` | Yêu cầu thanh toán + liên hệ |
| POST | `/api/quan-tri/thanh-toan/{ma}/xac-nhan` · `/tu-choi` | `QUAN_TRI` | Xử lý thanh toán (xem file 14) |
| POST | `/api/quan-tri/lien-he/{ma}/da-xu-ly` | `QUAN_TRI` | Đánh dấu đã liên hệ |
| POST | `/api/quan-tri/thong-bao` | `QUAN_TRI` | Gửi thông báo |
| GET | `/api/quan-tri/thong-bao/da-gui` | `QUAN_TRI` | Thông báo đã gửi + danh sách kho |
| GET | `/api/quan-tri/hoat-dong` | `QUAN_TRI` | Luồng hoạt động mọi kho, lọc `nguon`, `ma_kho` |
| GET | `/api/quan-tri/kiem-tra` · POST `/api/quan-tri/kiem-tra/chay` | `QUAN_TRI` | Kiểm tra cuối ngày (xem file 16) |
| POST | `/api/quan-tri/ai/chat` | `QUAN_TRI` | Trợ lý AI của admin (`CongCuQuanTri`) |

## Dữ liệu
Đọc: `khach`, `tai_khoan`, `chu_hang`, `mat_hang` (mã, chủ hàng), `lo_hang` (số lượng > 0, hạn dùng), `doanh_so` (chỉ các ngày có ghi),
`yeu_cau_thanh_toan`, `luot_ai`, `lien_he`, `thong_bao`, `nhat_ky`. Ghi: `khach` (`goi`, `ngay_het_han`, `da_nhac`, trạng thái duyệt),
`yeu_cau_thanh_toan`, `lien_he.da_xu_ly`, `thong_bao`, `nhat_ky`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `bao_cao_tong`, `TEN_LOAI_TT`, `_da_thu`, `_thang_lui`, `du_lieu_khach`, `_hoat_dong` | Tổng quan thu nhập, dữ liệu kho & chủ hàng |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `ds_khach`, `thong_ke`, `gia_han`, `ghi_da_nhac`, `ds_yeu_cau`, `ds_lien_he`, `xu_ly_lien_he` | Khách, gia hạn, thanh toán, liên hệ |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `QUAN_TRI`, `qt_*` (`qt_tong_quan`, `qt_du_lieu`, `qt_khach`, `qt_gia_han`, `qt_soan_nhac`, `qt_gui_thong_bao`…) | Đường dẫn admin |
| [`cong_cu_ai.py`](../../may_chu/cong_cu_ai.py) | `CongCuQuanTri`, `tin_nhac_gia_han_mau` | Công cụ AI của admin, câu mẫu nhắc gia hạn |
| [`quan_tri.js`](../../web/js/quan_tri.js) | `ve_tong_quan`, `ve_du_lieu`, `ve_kiem_tra`, `ve_tai_khoan_kh`, `ve_thong_bao_qt`, `COT`, `CSV`, `muc_dung` | Màn hình admin |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_quan_tri`, `ve_thanh_toan`, `mo_tin` | Khách & gia hạn, thanh toán |
| [`ung_dung.js`](../../web/js/ung_dung.js) | `MENU.quan_tri`, `TAB_DD`, `TRANG_DAU` | Menu admin |

## Kiểm thử
`tests/test_goi_dich_vu.py`: `test_bao_cao_tong_va_du_lieu_admin_tren_du_lieu_mau`, `test_mua_goi_admin_xac_nhan_thi_gia_han`,
`test_lien_he_doanh_nghiep_va_admin_doi_goi`. `tests/test_may_chu.py`: `test_quan_tri_chi_thay_goi_va_gia_han`, `test_chua_dang_nhap_va_sai_vai_tro`.
`tests/test_nhat_ky_kiem_tra.py`: `test_admin_gui_thong_bao`, `test_admin_thay_toan_bo_hoat_dong_theo_mau`.
`tests/test_tro_ly_web.py`: `test_admin_chi_co_cong_cu_ve_goi`.

## Muốn sửa thì
- Thêm chỉ số thu nhập / gia hạn → `bao_cao_tong` rồi hiện ở `ve_tong_quan`.
- Thêm cột cho bảng dữ liệu → `du_lieu_khach` (chỉ số đếm, không số tiền hàng) + `COT` và `CSV` trong `quan_tri.js`.
- Đổi ngưỡng "sắp hết hạn" → `NGAY_SAP_HET`; ngưỡng "ghi đều / thưa" → `muc_dung` trong `quan_tri.js`.
- Thêm màn hình admin → `MENU.quan_tri` trong `ung_dung.js` + hàm `ve_*` trong `quan_tri.js` + đường dẫn dùng `QUAN_TRI`.

## Giới hạn hiện tại
- Thẻ chi phí AI ở Tổng quan ghi kèm "đ/lượt" dù con số chính tính theo token khi đã có token.
- Thông báo chỉ hiện trong app (chưa gửi email / Zalo); tin nhắc gia hạn phải tự chép sang Zalo.
- Lịch sử giao dịch của admin tải tối đa 1.000 dòng mới nhất mỗi lần (`nhat_ky.xem`, `gioi_han`).
