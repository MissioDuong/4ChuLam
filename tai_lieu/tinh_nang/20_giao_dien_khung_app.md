# Khung giao diện web (định tuyến, menu, logo, chuyển động, tiện ích nền tảng)

> **Ai dùng:** mọi vai trò (người quản lý kho, chủ sạp, admin, nhà cung cấp, khách chưa đăng nhập) · **Gói cần:** không; mục menu cần tính năng của gói thì hiện khoá · **Màn hình:** khung bao quanh mọi màn hình (`#/...`)

## Tính năng này làm gì
Giao diện là **một trang HTML** (`web/index.html`) chạy JavaScript thuần dạng module, không có bước build. `ung_dung.js` đọc phần
sau dấu `#` để chọn màn hình, vẽ khung (thanh bên trên máy tính, thanh dưới đáy trên điện thoại, thanh trên), menu theo vai trò và gói.
`nen_tang.js` cho mọi màn hình cùng một cách gọi API, định dạng số / ngày, thông báo, ngăn kéo và thẻ "3 câu hỏi".
`bieu_tuong.js` vẽ logo và biểu tượng nét SVG; `kieu.css` giữ màu, cỡ chữ, hai chế độ giao diện và chuyển động.

## Cách dùng
- Chưa đăng nhập: `#/dang-nhap` (quản lý kho + chủ hàng), `#/dang-ky`, `#/dang-ky/<mã mời>`, `#/bang-gia`, `#/quan-tri` (đăng nhập admin).
  Không cần đăng nhập: `#/ncc/<liên kết>` (cổng nhà cung cấp).
- Đã đăng nhập: bấm mục ở thanh bên (màn hình ≥ 900 px) hoặc ô ở thanh dưới đáy (< 900 px); các màn hình còn lại nằm trong nút **Thêm**
  (ngăn kéo trượt từ dưới lên, có cả nút Đăng xuất). Nhóm "Làm hằng ngày, theo thứ tự" của quản lý kho hiện số bước 1–5.
- Mục có biểu tượng khoá: gói hiện tại không có tính năng đó; mở ra sẽ thấy lời mời xem trang Gói dịch vụ.
- Gói của kho còn ≤ 14 ngày hoặc đã hết hạn: khung hiện dải cảnh báo kèm liên kết `#/goi`.
- Lần đầu mở app trong một tab: màn hình chào (logo vẽ dần) hiện khoảng 1,2 giây; bấm hoặc nhấn phím bất kỳ là tắt.
- Phím Esc đóng ngăn kéo đang mở.

## Cách hoạt động

```mermaid
flowchart TD
  H["hashchange / mở trang"] --> V["ung_dung.ve()"]
  V --> N{"#/ncc/&lt;lk&gt;?"} -->|có| NCC["cac_ben.ve_nha_cung_cap (giao diện ấm)"]
  V --> T{"có token, chưa có tt.toi?"} -->|có| TOI["goi('/toi')"]
  V --> C{"chưa đăng nhập?"} -->|có| TK["tai_khoan: đăng nhập / đăng ký / bảng giá"]
  V --> D{"kho chưa được duyệt?"} -->|có| CD["tai_khoan.ve_cho_duyet"]
  V --> M["MENU[vai trò] / TRANG_AN → hàm vẽ"]
  M --> K["khung: thanh bên + thanh trên + nut_hd + #noi_dung (DANG_TAI)"]
  K --> F["await hàm vẽ(#noi_dung) → vao_man()"]
  F -->|lỗi 401| X["xoá token, vẽ lại (về đăng nhập)"]
```

- **`MENU`**: mỗi vai trò (`chu_kho`, `chu_hang`, `quan_tri`) là danh sách nhóm `{ nhom, thu_tu?, muc }`; mỗi mục là mảng
  `[mã trang, tên, tên biểu tượng, hàm vẽ, tính năng cần có trong gói]`. Cột thứ 5 hiện chỉ dùng cho `["don", ..., "don_hang"]`:
  mục bị đánh dấu khoá khi `tt.toi.goi.tinh_nang` không chứa tính năng đó. Máy chủ mới là nơi chặn thật (xem [14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)).
- **`TRANG_DAU`**: trang đầu sau đăng nhập (`kho`, `hang-cua-toi`, `tong-quan`). Mã trang lạ hoặc trang công khai khi đã đăng nhập → về trang đầu;
  quản lý kho mở `#/bang-gia` → chuyển sang `#/goi`.
- **`TRANG_AN`**: trang không có trong menu, dạng `[mã trang, mục menu được tô sáng, hàm vẽ(el, tham số)]`; hiện có `mat-hang` cho
  `chu_kho` và `chu_hang` (`ve_trang_mat_hang`, xem [03_mat_hang_va_trang_chi_tiet.md](03_mat_hang_va_trang_chi_tiet.md)). Trang thường lưu `tt.quay_lai` để trang chi tiết có nút "Quay lại".
- **Thanh dưới đáy**: `TAB_DD` chọn tối đa 4 mã trang mỗi vai trò, `TEN_NGAN` cho tên ngắn vừa ô; phần còn lại vào nút "Thêm" (`mo_ngan(..., { duoi: true })`).
  Thanh bên và thanh dưới là hai khối HTML cùng vẽ; CSS ẩn một trong hai theo bề ngang (`@media (min-width: 900px)`, lớp `.chi-dd`, `.chi-mt`).
- **Hai chế độ giao diện**: `dat_giao_dien(vai_tro)` xoá `data-gd` cho `chu_kho`, `quan_tri` (chế độ **gọn**: chữ 15px, nền xám nhạt) và đặt
  `html[data-gd="am"]` cho các trường hợp còn lại: chủ sạp, nhà cung cấp, trang công khai (chế độ **ấm**: chữ 17px, nền kem, nút 52px). Biến màu, bo góc,
  cỡ nút ở `:root` và `html[data-gd="am"]` trong `kieu.css`.
- **Biểu tượng**: `bt(tên, co = 20)` trả `<svg>` nét 24×24 theo bảng `NET`, màu theo chữ, `aria-hidden`; tên lạ thì dùng hình `hoi`. Nút chỉ có biểu tượng
  phải tự thêm `aria-label`.
- **Logo**: `logo(co, { kieu, chi_tiet, nhan })` (viên kẹo + mũi tên đi lên); `kieu` là `""` (đứng yên), `"ve"` (vẽ dần một lần) hoặc `"cho"` (lặp khi đang tải);
  mỗi lần gọi đặt id dải màu riêng để nhiều logo trên một trang không đè nhau. `TEN_APP = "EOQ Bánh Kẹo Chợ"` dùng cho tiêu đề tab và thương hiệu.
  `web/logo.svg` là bản tĩnh cùng hình (favicon trong `index.html`).
- **Màn hình chào** `man_chao()`: chỉ một lần mỗi tab (`sessionStorage` khoá `ss_da_chao`), bỏ qua khi máy bật giảm chuyển động; không chặn app tải phía sau.
- **Đang tải**: `DANG_TAI` = logo kiểu `cho` + chữ "Đang tải…" + khung xám chờ (`.khung-cho`); được đặt vào `#noi_dung` trước khi hàm vẽ chạy.
  Vẽ xong, `vao_man()` thêm lớp `.vao` (trượt nhẹ, các thẻ / dòng hiện lần lượt) rồi bỏ sau 700 ms.
- **Tải lại khi có bản mới**: máy chủ gắn header `X-SmartStock-Ban` (12 ký tự băm từ tên và thời điểm sửa các file trong `web/`) vào mọi phản hồi `/api/`; `goi()` so với giá trị đầu tiên, khác thì hiện
  thanh "App vừa được cập nhật" kèm nút Tải lại (không tự tải lại). File tĩnh luôn có `Cache-Control: no-cache`.
- **Quay lại tab** (sự kiện `focus`): quản lý kho đọc lại `/toi`; chỉ vẽ lại khi gói, hạn hoặc tính năng đổi (admin vừa kích hoạt). Không so số lượt AI: vẽ lại sẽ xoá việc đang làm dở như bảng sửa sau khi AI sắp xếp file.
- **Thuộc tính `hidden`**: `kieu.css` có `[hidden] { display: none !important; }` vì lớp `.nut` đặt `display`, nếu không nút ẩn vẫn hiện.

### Tiện ích trong `nen_tang.js`
| Nhóm | Hàm / hằng | Việc |
|---|---|---|
| Phiên, API | `tt`, `goi(duong, { method, body, tu_ai })`, `dat_token`, `tai_ve`, `doc_tep_b64` | Gọi `/api` kèm `Authorization: Bearer`; `tu_ai` thêm header `X-SmartStock-AI: 1`; lỗi ném `Error` có `ma` (mã HTTP) và `can_nang_cap`. Token lưu `sessionStorage` khoá `ss_token` |
| Gói | `co(tinh_nang)`, `khoa_goi(viec, goi)` | Ẩn / khoá phần giao diện theo `tt.toi.goi.tinh_nang` |
| Định dạng | `e`, `chu_ai`, `so`, `tien`, `pt`, `ngay`, `ngay_ngan` | Thoát ký tự HTML; chữ AI (chỉ đổi `**đậm**` và gạch đầu dòng); số kiểu `vi-VN`; ngày `YYYY-MM-DD` → `dd/mm/yyyy` |
| Nhãn màu | `NGUON`, `nhan_nguon`, `chu_giai_nguon`, `TEN_MAU`, `nhan_mau` | Màu theo nguồn thông báo; nhãn đỏ / cam / xanh / xám kèm chữ |
| Phản hồi | `bao(noi_dung, loi)`, `nay(el, huong)`, `rung(el)`, `giam_chuyen_dong()` | Thông báo trượt lên (thành công 3,5 s, lỗi 6 s; rê chuột thì giữ); nảy số vừa đổi; rung khi thao tác không được |
| Chạy việc | `thu(viec, thanh_cong)` | Chạy hàm bất đồng bộ; lỗi → `bao(..., true)` thay vì im lặng; nút vừa bấm hiện vòng quay (`.dang-gui`) nếu chờ quá 300 ms |
| Ngăn kéo | `mo_ngan(html, { duoi })`, `dong_ngan()` | Ngăn kéo trong `#lop_phu` (bên phải, hoặc từ dưới lên khi `duoi`); Esc / bấm nền / nút Đóng để đóng |
| Thẻ | `the_ba_cau(m, { nut })`, `the_viec(m, { nut })`, `doc_bieu_mau(form)` | Thẻ "3 câu hỏi" (Tình trạng · Việc nên làm · Vì sao) và dòng "Việc cần làm"; đọc form thành object |

### Chuyển động (`kieu.css`, mục "CHUYỂN ĐỘNG")
Biến ở `:root`: thời lượng `--nhanh` 120ms, `--vua` 200ms, `--cham` 300ms, `--ra` 150ms, `--cach` 40ms (độ trễ giữa các thẻ);
đường cong `--de-chuan`, `--de-vao`, `--de-ra`, `--de-noi`. Chỉ đổi `transform` / `opacity`. Khi máy bật `prefers-reduced-motion: reduce`:
mọi animation / transition còn 1ms, không lặp; màn hình chào không hiện; `nay`, `rung` không chạy.

## Quy tắc và ràng buộc
- JavaScript thuần dạng module, **không thêm thư viện ngoài hay bước build**.
- Chèn dữ liệu vào HTML **luôn qua `e()`**; chữ AI qua `chu_ai()` (đã thoát ký tự trước).
- Giao diện **không tự tính công thức tồn kho**: mọi con số, câu chữ đến từ API qua `goi()`.
- Thuật ngữ kỹ thuật (ROP, SS, EOQ, CSL) chỉ hiện trong mục "Xem chi tiết"; ngoài đó dùng tên thường.
- Token ở `sessionStorage` (mỗi tab một tài khoản); đừng đổi về `localStorage`. `nen_tang.js` còn xoá khoá `ss_token` cũ ở `localStorage`.
- Màu trạng thái luôn đi kèm chữ (`nhan_mau`), không chỉ dựa vào màu.
- Sửa giao diện thì mở app xem đúng màn hình đó, cả ở bề ngang **375 px** (AGENTS.md mục 1.5, mục 2 bước 6).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/toi` | đã đăng nhập | Thông tin tài khoản, vai trò, kho, gói (`tt.toi`) |
| POST | `/api/dang-xuat` | đã đăng nhập | Đăng xuất |
| GET | `/` và file tĩnh | mọi người | `index.html`, `kieu.css`, `js/*.js`, `logo.svg` (mount `StaticFiles` ở cuối `ung_dung.py`) |

## Dữ liệu
- `sessionStorage`: `ss_token` (phiên), `ss_da_chao` (đã chào). `localStorage`: `ss_da_xem_hd` (chủ sạp đã xem hướng dẫn cơ bản).
- Header phản hồi `X-SmartStock-Ban`; header yêu cầu `Authorization`, `X-SmartStock-AI`.
- Phông Be Vietnam Pro tải từ Google Fonts trong `index.html` (có phông dự phòng của hệ thống).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`index.html`](../../web/index.html) | `#goc`, `#lop_phu`, `#thong_bao` | Trang duy nhất, ba vùng gắn nội dung |
| [`ung_dung.js`](../../web/js/ung_dung.js) | `MENU`, `TAB_DD`, `TEN_NGAN`, `TRANG_AN`, `TRANG_DAU`, `CONG_KHAI`, `dat_giao_dien`, `DANG_TAI`, `vao_man`, `ve`, `di_toi`, `lam_moi_toi`, `man_chao` | Định tuyến, khung, menu theo vai trò + gói |
| [`nen_tang.js`](../../web/js/nen_tang.js) | xem bảng trên | Tiện ích dùng chung |
| [`bieu_tuong.js`](../../web/js/bieu_tuong.js) | `bt`, `NET`, `logo`, `TEN_APP` | Biểu tượng nét SVG, logo |
| [`logo.svg`](../../web/logo.svg) | | Logo tĩnh (favicon, README) |
| [`kieu.css`](../../web/kieu.css) | `:root`, `html[data-gd="am"]`, `.tab-duoi`, `.menu`, `.chi-dd`, `.chi-mt`, `#man_chao`, `.logo-ve`, `.logo-cho`, `.khung-cho`, `.vao`, `.rung`, `.dang-gui` | Kiểu, hai chế độ, chuyển động |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `_khong_giu_ban_cu`, `_ban_giao_dien`, `BAN_GIAO_DIEN`, `THU_MUC_WEB`, `trang_chu` | Phục vụ file tĩnh, header phiên bản giao diện |

## Kiểm thử
- `tests/test_duyet_va_nhap_file.py::test_chu_sap_duyet_hang_cua_minh_kho_chi_dat_dong_da_dong_y` kiểm header `X-SmartStock-Ban` dài 12 ký tự.
- Phần JavaScript không có test tự động: kiểm bằng cách mở app ở bề ngang máy tính và 375 px, với từng vai trò (AGENTS.md mục 2 bước 6).

## Muốn sửa thì
- Thêm / đổi màn hình, thứ tự menu → `MENU` (+ `TRANG_DAU` nếu đổi trang đầu) và hàm `ve_*` của màn hình đó; thêm hướng dẫn trong `huong_dan_noi_dung.js` ([19_huong_dan_su_dung.md](19_huong_dan_su_dung.md)).
- Khoá một mục theo gói → cột thứ 5 của mục trong `MENU`, và chặn thật ở máy chủ bằng `ghi("…")` / `dung("…")`.
- Đổi ô thanh dưới đáy → `TAB_DD`, `TEN_NGAN`.
- Thêm biểu tượng → một đường nét mới trong `NET` (`bieu_tuong.js`).
- Đổi màu, cỡ chữ → biến ở `:root` / `html[data-gd="am"]`; đổi vai trò dùng chế độ nào → `dat_giao_dien`.
- Đổi tốc độ chuyển động → `--nhanh`, `--vua`, `--cham`, `--de-*`; thời gian thông báo → `bao` trong `nen_tang.js`.

## Giới hạn hiện tại
- Không có test tự động cho giao diện.
- Phông chữ phụ thuộc Google Fonts; không có mạng thì dùng phông hệ thống.
- Chỉ mục `don` dùng cột thứ 5 của `MENU`; tính năng gói khác được khoá bên trong màn hình bằng `co()` / `khoa_goi()` (ví dụ `co("ai")` ở trang chi tiết).
- `khoa_goi()` còn dùng ký tự emoji khoá trong chữ, khác với quy ước dùng biểu tượng nét SVG.
