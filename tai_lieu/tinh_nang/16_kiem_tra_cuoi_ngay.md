# Kiểm tra cuối ngày

> **Ai dùng:** admin (xem, chạy tay); người quản lý kho và chủ sạp nhận thông báo kết quả · **Gói cần:** không · **Màn hình:** `#/kiem-tra` (admin)

## Tính năng này làm gì
Mỗi tối app tự rà dữ liệu của mọi kho và của hệ thống để tìm chỗ bất thường hoặc vô lý: bán khi sổ đã hết hàng, lô quá hạn vẫn còn trong sổ,
kiểm kho hụt nhiều, số bán tăng vọt, ghi số ban đêm, kho ngừng ghi, chủ sạp chờ trả lời lâu, thanh toán lệch giá gói… Mỗi điểm có mức độ và
gợi ý nên làm gì. Admin nhận bản tóm tắt và báo cáo doanh số ngày; kho và chủ sạp chỉ nhận phần liên quan tới mình.

## Cách dùng
- Admin mở `#/kiem-tra` (`ve_kiem_tra` trong `web/js/quan_tri.js`): thấy giờ chạy tự động, lần chạy gần nhất, ba ô đếm theo mức (bấm để lọc),
  tóm tắt (AI viết hoặc câu mẫu), bảng "Điểm cần xem" (Mức · Kho · Chuyện gì · Nên làm · **Báo kho**), "Báo cáo doanh số ngày" (số lượng), và
  "Các ngày trước". Trên điện thoại (< 600 px) mỗi điểm hiện thành một thẻ.
- Cột **Báo kho** cho biết điểm đã tới kho chưa: "Đã báo tự động hh:mm" (nằm trong thông báo gộp, "· cả chủ sạp" nếu chủ sạp cũng được báo),
  "✓ Đã nhắc lúc hh:mm (kèm chủ sạp)", hoặc "Việc của admin, không gửi kho". Nút **Nhắc lại** gửi riêng đúng điểm đó cho kho: thông báo màu admin,
  bấm vào mở đúng màn hình cần sửa (tồn kho, đơn hàng, nhật ký…); điểm dính tới hàng / đề xuất của một chủ sạp thì báo luôn chủ sạp đó.
  Mỗi điểm nhắc được một lần mỗi ngày.
- Nút "Chạy kiểm tra ngay" chạy lại ngay; chạy lại trong cùng ngày thì thay bản cũ.
- Người quản lý kho nhận thông báo "Kiểm tra cuối ngày: N điểm cần xem trong kho" (bấm mở `#/lich-su`); chủ sạp nhận
  "Kiểm tra cuối ngày: N điểm về hàng của bạn".

## Cách hoạt động

```mermaid
flowchart TD
  T["_kiem_tra_tu_dong (luồng nền, 10 phút một lần)"] -->|"giờ >= SMARTSTOCK_GIO_KIEM_TRA và hôm nay chưa có bản"| C
  N["POST /api/quan-tri/kiem-tra/chay"] --> C["kiem_tra.chay"]
  C --> Q["quet: _he_thong + _kho (mỗi kho đã duyệt)"]
  C --> B["bao_cao_ngay: số lượng xuất / bán theo kho"]
  Q --> S["tom_tat_mau, AI viet_lai nếu có điểm"]
  S --> L["lưu bảng kiem_tra (một bản / ngày)"]
  L --> TB["thông báo: admin (kiem_tra, bao_cao) · kho · chủ sạp"]
  A["admin bấm Nhắc lại: POST /api/quan-tri/kiem-tra/nhac"] --> NH["kiem_tra.nhac: thông báo riêng cho kho (+ chủ sạp), ghi nhac, nhật ký nhac_kho"]
```

**Luật trong một kho** (`_kho`, chỉ chạy cho kho có trạng thái `da_duyet`; nhật ký xét hôm qua và hôm nay):

| `loai` | Mức | Khi nào |
|---|---|---|
| `lo_qua_han` | Cảnh báo | Lô còn số lượng > 0 mà hạn dùng trước hôm nay |
| `gia_ban_duoi_von` | Cảnh báo | Giá bán > 0 và thấp hơn giá vốn. Câu mô tả KHÔNG ghi con số (admin đọc được câu này, mà admin không được thấy giá) |
| `ban_vuot_ton` | Nghiêm trọng | Dòng nhật ký `xuat_ban` có phần tăng lớn hơn tồn CÒN HẠN trước khi ghi (khi có trừ tồn; lô quá hạn không tính, như lúc trừ tồn) |
| `hao_hut` | Cảnh báo | `sua_lo` giảm ít nhất max(5, 20 % số cũ). Không tính khi lô đã quá hạn lúc sửa (`chi_tiet.han_su_dung` ≤ ngày sửa): đó là làm đúng lời khuyên của luật `lo_qua_han` |
| `ghi_lui_ngay` | Lưu ý | Sửa số bán của ngày lùi hơn `NGAY_LUI` = 7 ngày |
| `ngoai_gio` | Lưu ý | Thao tác nhóm `hang` từ 22h tới trước 5h (`GIO_DEM`) |
| `dot_bien` | Cảnh báo | Chỉ xét khi ngày ghi gần nhất là hôm qua hoặc hôm nay (kho ngừng ghi thì không nhắc lại số cũ mỗi ngày). Số bán ngày gần nhất > 5 và > max(3 × trung vị, trung bình + 4 độ lệch chuẩn) của tối đa 28 ngày trước (cần ≥ 14 ngày) |
| `hang_dung` | Lưu ý | Còn tồn, có hơn 60 ngày số liệu, trong `NGAY_HANG_DUNG` = 14 ngày gần nhất có ít nhất 12 ngày được ghi và tổng bán bằng 0 |
| `ngung_ghi` | Cảnh báo | Ngày ghi số bán gần nhất của kho cách hôm nay hơn `NGAY_NGUNG_GHI` = 3 ngày |
| `don_tre` | Lưu ý | Đơn đang về (`dv.DON_DANG_VE`) quá ngày giao dự kiến chưa nhận |
| `de_xuat_qua_han` | Cảnh báo | Dòng đơn nháp `cho_duyet` đã tới ngày đặt muộn nhất mà chủ sạp chưa trả lời |
| `yeu_cau_cho_lau` | Lưu ý (≥ 1 ngày) / Cảnh báo (≥ 3 ngày) | Yêu cầu của chủ sạp còn `cho_xu_ly` |
| `ghi_khi_het_han` | Nghiêm trọng | Người quản lý kho có thao tác nhóm `hang` / `don` sau ngày gói hết hạn (dấu hiệu lỗi khoá theo gói) |

**Luật hệ thống** (`_he_thong`):

| `loai` | Mức | Khi nào |
|---|---|---|
| `thanh_toan_cho_lau` | Cảnh báo | Yêu cầu thanh toán chờ xác nhận hơn 2 ngày |
| `lech_tien_goi` | Nghiêm trọng | Tiền đã xác nhận khác `gdv.gia(gói, số tháng)` |
| `vuot_chu_hang` | Cảnh báo | Số chủ hàng đang gửi vượt `toi_da_chu_hang` của gói |
| `cho_duyet_lau` | Lưu ý | Kho chờ duyệt từ `phe_duyet.NGAY_CHO_LAU` = 2 ngày |
| `gan_het_luot_ai` | Lưu ý | Đã dùng ≥ 90 % lượt AI tháng |
| `trung_lien_he` | Lưu ý | Nhiều kho dùng chung một số điện thoại liên hệ |
| `sai_mat_khau` | Lưu ý | Có tài khoản bị khoá tạm vì sai mật khẩu từ hôm qua |

- Mức (`MUC`): `nghiem_trong` (Nghiêm trọng), `canh_bao` (Cảnh báo), `luu_y` (Lưu ý); `quet` sắp theo mức rồi tên kho.
- `bao_cao_ngay`: với mỗi kho có mặt hàng, tổng số lượng hôm qua, hôm nay, trung bình 28 ngày (từ 2 tới 29 ngày trước), % so với trung bình,
  số mặt hàng có ghi, 3 hàng bán chạy hôm qua. Chỉ số lượng, không có tiền.
- `chay(kho, hn, viet_lai, nguoi)`: tóm tắt mẫu `tom_tat_mau`; có điểm và có hàm AI thì `viet_lai` viết lại từ tối đa 30 điểm (AI không tự tìm điểm mới).
  Xoá bản cùng ngày, lưu bản mới, gửi admin hai thông báo (`kiem_tra`, `bao_cao`). Gửi kho một thông báo gộp (tối đa 8 điểm) các điểm không thuộc
  `CHI_ADMIN` (`thanh_toan_cho_lau`, `lech_tien_goi`, `cho_duyet_lau`, `trung_lien_he`, `gan_het_luot_ai`, `vuot_chu_hang`, `ghi_khi_het_han`,
  `sai_mat_khau`, và mọi điểm không có kho) rồi ghi `bao_tu_dong` = lúc chạy vào từng điểm đã gửi. Gửi chủ sạp chỉ các điểm có `ma_chu_hang` của
  họ thuộc `lo_qua_han`, `ban_vuot_ton`, `hao_hut`, `dot_bien`, `hang_dung` (qua `gui_chu_hang`, nguồn hệ thống), ghi `bao_chu_sap`.
- **Mã điểm** (`_p`): `ma` = 12 ký tự đầu SHA-1 của `loai|ma_kho|mo_ta`, nên chạy lại trong ngày vẫn ra mã cũ; `chay` chép `nhac` / `nhac_chu_sap`
  và `bao_tu_dong` / `bao_chu_sap` của bản cũ sang điểm cùng mã (không nhắc trùng sau khi chạy lại; kho và chủ sạp chỉ được báo các điểm
  MỚI của lần chạy lại, admin vẫn nhận tóm tắt mỗi lần chạy). `chi_admin` đánh dấu điểm không gửi kho.
- **Nhắc lại** (`nhac(kho, tk, ngay, ma, hn)`): tìm điểm trong bản của ngày đó; từ chối điểm `chi_admin`, điểm đã nhắc hôm nay ("Đã nhắc kho lúc …"),
  mã không còn ("Không tìm thấy điểm này…"). Gửi kho `tb.gui(..., nguon="quan_tri", nguoi_gui=tên admin, lien_ket=LIEN_KET_KHO[loai])`, nội dung là
  đúng câu "Chuyện gì" + "Nên làm" đã có (không thêm số tiền). Điểm thuộc `BAO_CHU_SAP` có `ma_chu_hang` thì báo chủ sạp, mở `#/hang-cua-toi`
  (`de_xuat_qua_han` kèm câu nhắc trả lời đề xuất). Ghi `nhac`, `nhac_chu_sap` vào bản kiểm tra và nhật ký `nhac_kho` (nhóm `kiem_tra`) của kho.
- **Việc đang chờ** (`dich_vu.viec_dang_cho`): yêu cầu chủ sạp chưa trả lời (kèm số ngày chờ), đề xuất đang chờ chủ sạp duyệt (đánh dấu `qua_han`),
  số dòng chưa gửi duyệt. Không do `kiem_tra` gọi, nhưng cùng nhắc những việc này ở bản tin buổi sáng (`/api/ban-tin`) và công cụ
  `tong_quan_kho` của trợ lý AI (`CongCuKho`); hai luật `de_xuat_qua_han`, `yeu_cau_cho_lau` của kiểm tra là bản báo động tương ứng.
- **Chạy tự động** (`ung_dung._kiem_tra_tu_dong`): luồng nền khởi động trong `_vong_doi` (lifespan của FastAPI), mỗi 600 giây kiểm: nếu
  `SMARTSTOCK_KIEM_TRA_TU_DONG` khác `"0"`, giờ Việt Nam hiện tại ≥ `SMARTSTOCK_GIO_KIEM_TRA` (mặc định 21; `_toi_gio_kiem_tra`) và bảng `kiem_tra` chưa có bản của hôm nay
  thì gọi `kt.chay(kho(), hn, tlw.viet_lai)`. Lỗi được ghi log, không làm chết luồng.

## Quy tắc và ràng buộc
- Luật trong code tìm từng điểm kèm số liệu; AI chỉ viết đoạn tóm tắt, không thêm điểm. Không có AI thì dùng câu mẫu (`nguon: "mau"`).
- Chỉ admin xem và chạy (`QUAN_TRI`); kho thường gọi `/api/quan-tri/kiem-tra/chay` nhận 403.
- Kho chưa duyệt / bị từ chối / bị khoá không bị quét luật kho (chỉ xuất hiện ở luật hệ thống như `cho_duyet_lau`).
- Chủ sạp chỉ được báo điểm dính tới hàng của mình; phần hàng của chính chủ kho không gửi cho "chủ sạp" (`gui_chu_hang` bỏ qua).
- Mỗi ngày một bản: chạy tay hay tự động trong ngày đều thay bản cũ; luồng tự động không chạy lại nếu hôm nay đã có bản.
- Nhắc lại: chỉ admin (`QUAN_TRI`), một lần / điểm / ngày, không gửi điểm việc của admin; kho thấy dòng "Admin nhắc kho" trong Lịch sử giao dịch.
  Bản kiểm tra cũ (trước khi có mã điểm) hiện "Bản kiểm tra cũ: chạy lại để nhắc được".

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/quan-tri/kiem-tra` | `QUAN_TRI` | `kt.xem`: bản gần nhất, 30 ngày gần nhất (ngày, đếm, lúc), tên mức; kèm `gio_tu_dong` |
| POST | `/api/quan-tri/kiem-tra/chay` | `QUAN_TRI` | Chạy ngay (`nguoi_chay` = tên admin), trả bản vừa lưu |
| POST | `/api/quan-tri/kiem-tra/nhac` | `QUAN_TRI` | Thân `{ngay, ma}`: nhắc lại một điểm cho kho (+ chủ sạp), trả `{luc, nhac_chu_sap}` |

## Dữ liệu
- Ghi bảng `kiem_tra`: `ngay`, `luc`, `nguoi_chay`, `phat_hien` (mỗi điểm: `muc`, `ten_muc`, `loai`, `ma_kho`, `ten_kho`, `doi_tuong`, `mo_ta`, `goi_y`,
  `ma_chu_hang`, `ma`, `chi_admin`, `bao_tu_dong`, `bao_chu_sap`, `nhac`, `nhac_chu_sap`), `bao_cao`, `dem`, `tom_tat`, `nguon`. Ghi `thong_bao`, `nhat_ky`.
- Đọc: `khach`, `mat_hang`, `lo_hang`, `doanh_so`, `nhat_ky`, `don_hang`, `yeu_cau_chu_hang`, `yeu_cau_thanh_toan`, `tai_khoan`, `luot_ai`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`kiem_tra.py`](../../may_chu/kiem_tra.py) | `MUC`, `THU_TU`, `GIO_DEM`, `NGAY_NGUNG_GHI`, `NGAY_HANG_DUNG`, `NGAY_LUI` | Mức, ngưỡng |
| [`kiem_tra.py`](../../may_chu/kiem_tra.py) | `_kho`, `_he_thong`, `quet`, `bao_cao_ngay`, `tom_tat_mau`, `chay`, `xem` | Luật, báo cáo, chạy, xem |
| [`kiem_tra.py`](../../may_chu/kiem_tra.py) | `CHI_ADMIN`, `BAO_CHU_SAP`, `LIEN_KET_KHO`, `nhac` | Ai được báo, màn hình mở khi bấm, nhắc lại một điểm |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `viec_dang_cho` | Việc giữa kho và chủ sạp đang chờ |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `_kiem_tra_tu_dong`, `_vong_doi`, `qt_kiem_tra`, `qt_chay_kiem_tra`, `qt_nhac_kho` | Chạy tự động, đường dẫn |
| [`tro_ly_web.py`](../../tro_ly_ai/tro_ly_web.py) | `viet_lai` | AI viết tóm tắt (câu mẫu khi không có AI) |
| [`quan_tri.js`](../../web/js/quan_tri.js) | `ve_kiem_tra`, `o_bao_kho`, `MAU_MUC` | Màn hình admin, cột Báo kho, nút Nhắc lại |
| [`kieu.css`](../../web/kieu.css) | `table.bang-kt` | Bảng thành thẻ trên điện thoại |

## Kiểm thử
`tests/test_nhat_ky_kiem_tra.py`: `test_kiem_tra_cuoi_ngay_tim_diem_bat_thuong_va_bao`, `test_luat_phi_logic_he_thong`,
`test_gia_ban_duoi_von_khong_lo_gia_cho_admin` (câu mô tả không chứa giá vốn / giá bán), `test_admin_nhac_lai_mot_diem_cho_kho_va_chu_sap`
(chỉ admin, thông báo đúng nguồn / liên kết, không có tiền, không nhắc hai lần, không gửi điểm việc admin, chạy lại vẫn nhớ, có nhật ký).
`tests/test_duyet_va_nhap_file.py`: `test_nhac_viec_dang_cho_o_kiem_tra_ban_tin_va_tro_ly`.

## Muốn sửa thì
- Thêm luật trong kho → `_kho` (dùng `P(muc, loai, mo_ta, goi_y, doi_tuong, ma_chu_hang)`); luật hệ thống → `_he_thong` (dùng `_p`).
- Luật mới có nên báo kho / chủ sạp không → `CHI_ADMIN`, `BAO_CHU_SAP`; bấm thông báo nhắc mở màn hình nào → `LIEN_KET_KHO`.
- Đổi ngưỡng → hằng đầu `kiem_tra.py`; đổi giờ chạy → biến môi trường `SMARTSTOCK_GIO_KIEM_TRA`; tắt → `SMARTSTOCK_KIEM_TRA_TU_DONG=0`.
- Đổi lời dặn AI viết tóm tắt → câu đầu của `viet_lai(...)` trong `chay`.

## Giới hạn hiện tại
- Luật nhật ký chỉ xét hôm qua và hôm nay; chạy trễ nhiều ngày sẽ bỏ sót thao tác cũ hơn.
- Luồng tự động kiểm 10 phút một lần theo **giờ Việt Nam** (`ung_dung._toi_gio_kiem_tra` → `dich_vu.bay_gio`), dù máy chủ đặt ở múi giờ nào;
  test không khởi động luồng này, chỉ kiểm `_toi_gio_kiem_tra` (`test_bay_gio_la_gio_viet_nam_dung_chung`).
- `kiem_tra` không gọi `viec_dang_cho` mà tự đọc `don_hang` và `yeu_cau_chu_hang`; đổi định nghĩa "việc đang chờ" thì sửa cả hai nơi.
