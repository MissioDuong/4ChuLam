# Mã vạch

> **Ai dùng:** người quản lý kho và chủ sạp / chủ hàng · **Gói cần:** tra mã không kiểm gói; gán mã cho mặt hàng là thao tác ghi (`ghi()`, gói còn hạn) · **Màn hình:** không có màn hình riêng; ô quét ở `#/hang` (Tình trạng hàng), `#/nhap` (tab "Hàng xuất / bán trong ngày" và "Tồn kho theo lô"), `#/hang-cua-toi` (chủ sạp)

## Tính năng này làm gì
Mỗi mặt hàng có thể gắn một mã vạch (mã in trên gói hàng). Ở các ô quét, người dùng bắn máy quét cầm tay, quét bằng camera điện thoại
hoặc gõ mã rồi Enter: app tìm đúng mặt hàng để mở trang chi tiết, chọn sẵn trong biểu mẫu, hoặc cộng 1 vào số xuất / bán.
Cùng một loại kẹo có thể của nhiều chủ sạp, nên một mã có thể ra nhiều mặt hàng: app hỏi chọn đúng hàng của ai.

## Cách dùng
- **Gán mã**: Nhập liệu › Mặt hàng, ô **Mã vạch (tuỳ chọn: bấm vào ô rồi quét)**; hoặc cột "Mã vạch" trong file Excel mẫu
  (xem [09_nhap_file_excel.md](09_nhap_file_excel.md)); hoặc thẻ đề xuất sửa / thêm mặt hàng của trợ lý AI (xem [11_tro_ly_ai.md](11_tro_ly_ai.md)).
- **Tình trạng hàng** (`#/hang`): quét để mở `#/mat-hang/<mã>`.
- **Nhập liệu › Hàng xuất / bán trong ngày**: "Quét mã từng gói chủ hàng lấy ra: mỗi lần quét cộng 1" vào ô số của dòng đó; dòng vừa quét sáng lên.
  Hàng của chủ hàng khác phiếu đang chọn: app nhắc chọn đúng phiếu rồi quét lại.
- **Nhập liệu › Tồn kho theo lô**: quét để chọn mặt hàng trong biểu mẫu thêm lô.
- **Chủ sạp** (`#/hang-cua-toi`): một ô quét để mở nhanh mặt hàng của mình, một ô trong khung "Gửi yêu cầu cho kho" để chọn mặt hàng.
- Mã thuộc nhiều mặt hàng: dưới ô quét hiện các nút "tên mặt hàng · tên chủ hàng" để chọn. Không có mặt hàng nào: báo
  "Chưa có mặt hàng nào mang mã … Gán mã vạch ở Nhập liệu › Mặt hàng."

## Cách hoạt động
- **Chuẩn hoá** (`dich_vu.chuan_ma_vach`): `None` / NaN → chuỗi rỗng; số nguyên hoặc số thực có phần thập phân 0 (Excel đọc EAN-13 thành
  `8934563138165.0`) → chuỗi số nguyên; còn lại bỏ khoảng trắng.
- **Kiểm tra khi lưu mặt hàng** (`dich_vu._ma_vach_hop_le`, gọi trong `_mat_hang_hop_le`): mã là tuỳ chọn; nếu có phải khớp `[0-9A-Za-z.\-]{4,64}`;
  không trùng với mặt hàng khác **của cùng chủ hàng** (khác chủ hàng thì được trùng).
- **Tra cứu** (`dich_vu.tim_ma_vach`): chuẩn hoá mã, lấy mọi mặt hàng có `ma_vach` đó; chủ hàng chỉ nhận hàng của mình. Mỗi kết quả có
  `ma`, `ten`, `don_vi`, `ma_chu_hang`, `ten_chu_hang`, xếp theo tên.
- **Ô quét** (`web/js/ma_vach.js`): `o_quet(id, gợi_ý)` vẽ ô nhập; `gan_quet(el, id, khi_thay)` bắt phím Enter (máy quét cầm tay USB /
  Bluetooth gõ mã rồi Enter, chạy trên mọi máy), gọi `/api/ma-vach/<mã>` rồi trả danh sách mặt hàng; `hoi_chon` hiện nút chọn khi nhiều kết quả.
- **Camera**: nút **Quét bằng camera** chỉ hiện khi trình duyệt có `BarcodeDetector` và `getUserMedia` (`co_camera`). `mo_camera` mở camera sau,
  dò các định dạng `ean_13`, `ean_8`, `upc_a`, `upc_e`, `code_128`, `code_39`, `itf`, `qr_code` mà trình duyệt hỗ trợ, thử lại mỗi 200 ms, thấy mã
  thì tắt camera và tra mã. Lỗi mở camera: "Không mở được camera (…). Dùng máy quét cầm tay hoặc gõ mã vào ô."
- **Nhập file**: cột `ma_vach` (tên khác được nhận: `barcode`, `ean`, `mavachean`) đi qua `chuan_ma_vach` và cùng luật kiểm tra; trong một file,
  mã lặp lại cho cùng chủ hàng báo "Mã vạch … lặp với dòng … của cùng chủ hàng." (`nhap_file.py`).
- **Gộp mặt hàng trùng** (`dich_vu.gop_mat_hang`): mặt hàng giữ lại chưa có mã thì nhận mã của mặt hàng bị gộp.
- **Mã vạch mẫu** (`du_lieu_mau.MA_VACH_MAU`, gán bằng `gan_ma_vach_mau` trong `nap`): 6 mặt hàng của kho mẫu `kho-ben-thanh` có mã dạng EAN-13
  đầu `893` do app đặt (không phải mã thật của sản phẩm nào), để thử máy quét khi demo. Chỉ có ở lần nạp dữ liệu mẫu đầu tiên / `--lam-lai`.

## Quy tắc và ràng buộc
- Mã sai dạng: "Mã vạch '…' không hợp lệ: chỉ gồm chữ số hoặc chữ cái, từ 4 đến 64 ký tự." Trùng: "Mã vạch … đã dùng cho '…' của cùng chủ hàng."
- Cách ly: tra mã chỉ trong kho của tài khoản (`PhamVi`); chủ hàng không thấy mặt hàng người khác dù cùng mã.
- Giao diện không tự khớp mã: mọi kết quả đến từ API.

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/ma-vach/{ma}` | kho + chủ hàng (`XEM_KHO`) | Trả `{ma_vach (đã chuẩn hoá), mat_hang: [...]}`; không có thì danh sách rỗng |
| PUT / POST | `/api/mat-hang/{ma}`, `/api/mat-hang` | chủ kho, `ghi()` | Lưu trường `ma_vach` cùng mặt hàng (xem [03_mat_hang_va_trang_chi_tiet.md](03_mat_hang_va_trang_chi_tiet.md)) |

## Dữ liệu
- `mat_hang.ma_vach`: chuỗi đã chuẩn hoá, hoặc `None`. Đọc `chu_hang` (`ten`) để hiện tên chủ hàng khi trùng mã.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `chuan_ma_vach`, `_ma_vach_hop_le`, `tim_ma_vach`, `_mat_hang_hop_le`, `gop_mat_hang` | Chuẩn hoá, kiểm tra, tra cứu |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `tra_ma_vach` | Đường dẫn `/api/ma-vach/{ma}` |
| [`ma_vach.js`](../../web/js/ma_vach.js) | `co_camera`, `o_quet`, `gan_quet`, `hoi_chon`, `mo_camera` | Ô quét, camera, chọn khi trùng |
| [`chu_kho.js`](../../web/js/chu_kho.js) | ô `quet_hang` (`ve_hang`), `quet_ban`, `quet_lo`, ô "Mã vạch" trong biểu mẫu mặt hàng | Chỗ dùng của kho |
| [`cac_ben.js`](../../web/js/cac_ben.js) | ô `quet_ch`, `quet_yc` trong `ve_chu_hang` | Chỗ dùng của chủ sạp |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `COT` (cột `ma_vach`), kiểm mã lặp trong file | Nhập từ Excel |
| [`du_lieu_mau.py`](../../may_chu/du_lieu_mau.py) | `MA_VACH_MAU`, `gan_ma_vach_mau` | Mã mẫu để demo |
| [`kieu.css`](../../web/kieu.css) | `.o-quet`, `.chon-quet`, `tr.vua-quet`, `.lop-cam`, `.hop-cam` | Kiểu ô quét và khung camera |

## Kiểm thử
- `tests/test_may_chu.py::test_ai_trang_thai_khi_chua_co_khoa_va_tra_ma_vach`: gán mã, tra ra đúng mặt hàng kèm tên chủ hàng, mã không có → rỗng,
  trùng mã trong cùng chủ hàng → 400 "đã dùng", mã quá ngắn → 400.
- `tests/test_duyet_va_nhap_file.py::test_file_mau_nhieu_sheet_xem_truoc_roi_moi_nhap`: mã vạch nhập từ file; chủ sạp khác tra mã thì không thấy hàng.
- `tests/test_duyet_va_nhap_file.py::test_nhac_viec_dang_cho_o_kiem_tra_ban_tin_va_tro_ly`: mặt hàng mẫu có `MA_VACH_MAU` và tra ra đúng.

## Muốn sửa thì
- Đổi luật mã hợp lệ / luật trùng → `dich_vu._ma_vach_hop_le`; cách chuẩn hoá → `dich_vu.chuan_ma_vach`.
- Thêm định dạng camera → mảng `muon` trong `mo_camera` (`ma_vach.js`).
- Thêm ô quét ở màn hình mới → `o_quet` + `gan_quet` (+ `hoi_chon` khi nhiều kết quả); nhớ sửa hướng dẫn trong `huong_dan_noi_dung.js`.

## Giới hạn hiện tại
- Quét bằng camera cần `BarcodeDetector` (Chrome trên Android có; iPhone và Chrome trên Windows thường chưa có, theo chú thích trong `ma_vach.js`);
  không dùng thư viện ngoài nên máy không có bộ đọc chỉ dùng được máy quét cầm tay hoặc gõ tay.
- Mỗi mặt hàng chỉ một mã vạch; không kiểm số kiểm tra (check digit) của EAN.
