# Hướng dẫn sử dụng trong app

> **Ai dùng:** người quản lý kho, chủ sạp (chủ hàng), admin; nhà cung cấp thấy khung hướng dẫn trên trang đơn · **Gói cần:** không (mọi gói, kể cả gói hết hạn) · **Màn hình:** `#/huong-dan`, `#/huong-dan/<mã tính năng>`

## Tính năng này làm gì
Mỗi vai trò có mục **Hướng dẫn** trong menu, liệt kê từng tính năng mà vai trò đó dùng được: để làm gì, làm từng bước thế nào,
lưu ý gì. Ở đầu mỗi màn hình có nút **"? Cách dùng màn hình này"** mở thẳng phần hướng dẫn của màn hình đó. Người quản lý kho có
thêm hai tab "Tìm hiểu sâu" (app tính thế nào, sơ đồ mã nguồn). Nhà cung cấp không có tài khoản nên khung hướng dẫn nằm ngay trên
trang đơn của họ.

## Cách dùng
1. Bấm **Hướng dẫn & sơ đồ** (quản lý kho) hoặc **Hướng dẫn sử dụng** (chủ sạp, admin) ở nhóm menu "Trợ giúp".
   Trên điện thoại: chủ sạp có sẵn ô "Hướng dẫn" ở thanh dưới đáy; vai trò khác mở qua nút "Thêm".
2. Tab **Cách dùng từng tính năng**: bấm một tính năng ở cột trái để xem mục đích, các bước, lưu ý; nút **Mở màn hình này →**
   chuyển sang màn hình tương ứng, nút **Tính năng kế tiếp** đi lần lượt. Trên màn hình hẹp (< 760 px) trang tự cuộn tới phần nội dung.
3. Tab **Luồng giữa các bên**: mỗi hàng là một bên (① quản lý kho, ② chủ sạp, ③ nhà cung cấp, ④ admin), bấm một ô để xem bên đó làm gì ở bước đó.
4. Chỉ quản lý kho: tab **Tìm hiểu sâu: app tính thế nào** (9 bước từ dữ liệu vào tới người duyệt) và **Tìm hiểu sâu: sơ đồ mã nguồn**
   (các tầng `web/` → `may_chu/` → … → nơi lưu dữ liệu, bấm một file để xem nó làm gì).
5. Ở bất kỳ màn hình nào có nút **? Cách dùng màn hình này** (góc phải phía trên nội dung): bấm để mở `#/huong-dan/<mã>`.
6. Nhà cung cấp: trên trang `#/ncc/<liên kết>`, mở khung gập **Hướng dẫn cho nhà cung cấp**.

## Cách hoạt động
Nội dung là **dữ liệu tĩnh** trong `huong_dan_noi_dung.js`; `huong_dan.js` chỉ vẽ; `ung_dung.js` gắn nút "?" theo trường `man_hinh`.

```mermaid
flowchart LR
  ND["huong_dan_noi_dung.js<br/>HUONG_DAN[vai trò] → nhóm → mục"] --> HD["huong_dan.js · ve()<br/>tab dung / ben / tinh / ma"]
  ND --> UD["ung_dung.js · ve()<br/>huong_dan_cua_man_hinh(vai trò, mã trang) → nut_hd"]
  ND --> NCC["cac_ben.js · ve_nha_cung_cap<br/>HUONG_DAN.nha_cung_cap"]
  UD -->|"#/huong-dan/&lt;ma&gt;"| HD
  SD["huong_dan.js: LAN, TINH, TANG, MUI_TANG"] --> HD
```

- **Cấu trúc một mục** trong `HUONG_DAN.chu_kho`, `HUONG_DAN.chu_hang`, `HUONG_DAN.quan_tri`: `{ nhom, muc: [...] }`, mỗi mục có
  `ma` (dùng trong `#/huong-dan/<ma>`), `ten`, `ngan` (mô tả một dòng), `man_hinh` (danh sách mã trang dùng hướng dẫn này, có thể rỗng),
  `mo` (trang mở khi bấm "Mở màn hình này"), `muc_dich`, `buoc` (mảng bước, được phép có `<b>`), `luu_y` (không bắt buộc).
  `HUONG_DAN.nha_cung_cap` khác: chỉ là mảng câu.
- **Nút "?"**: trong `ve()` của `ung_dung.js`, `huong_dan_cua_man_hinh(tt.toi.vai_tro, mã trang)` duyệt các nhóm của vai trò, trả mục đầu
  tiên có `man_hinh` chứa mã trang (hoặc `null`). Trang ẩn `#/mat-hang/<mã>` tra theo chính mã `mat-hang` (mục `chi-tiet` của kho,
  `chi-tiet-ch` của chủ sạp). Có mục thì `nut_hd` chèn liên kết `.nut-hd` vào khối `.hang-hd` phía trên `#noi_dung`.
- **Trang hướng dẫn** (`huong_dan.ve`): chọn danh sách tab theo vai trò (`TAB_KHO` 4 tab cho `chu_kho`, `TAB_KHAC` 2 tab cho vai trò khác),
  trạng thái lưu trong `tt_hd` (tab đang mở, mục đang chọn, vai trò). Đổi vai trò thì về tab đầu. Khi hash là `#/huong-dan/<mã>` và
  khác lần trước, trang mở tab `dung` và chọn đúng mục; mã không tìm thấy thì hiện mục đầu tiên.
- **Ba bộ sơ đồ** trong `huong_dan.js`: `LAN` (4 bên, mỗi bên một chuỗi bước `[tên, mô tả]`), `TINH` (9 bước: Dữ liệu vào → Dự báo nhu cầu →
  Mức yên tâm → z → Hàng dự phòng (SS) → Mức báo đặt hàng (ROP) → Lượng đặt Q* → Ngày đặt muộn nhất → Khuyến nghị bằng lời → Người duyệt),
  `TANG` (các tầng mã nguồn, mỗi tầng một danh sách file) và `MUI_TANG` (chữ trên mũi tên giữa các tầng). Hàm vẽ: `ve_dung`, `ve_ben`,
  `ve_tinh`, `ve_ma`; ô sơ đồ dựng bằng `o_sd`, nối bằng `noi`.
- **Chủ sạp** còn có khung gập "Hướng dẫn cơ bản" ở đầu trang Hàng của tôi (`cac_ben.js`, lớp `.hd-co-ban`): mở sẵn lần đầu, đóng / mở
  một lần thì nhớ bằng `localStorage` khoá `ss_da_xem_hd`. Nội dung khung này viết thẳng trong `cac_ben.js`, không lấy từ `HUONG_DAN`.

## Quy tắc và ràng buộc
- **Thêm hoặc đổi một tính năng thì sửa luôn hướng dẫn của tính năng đó** trong `huong_dan_noi_dung.js`; màn hình mới thì đặt
  `man_hinh` để nút "?" hiện ra (AGENTS.md mục 1.5).
- Hướng dẫn chỉ liệt kê tính năng vai trò đó dùng được ("chỉ các tính năng bạn dùng được"). Tab "Tìm hiểu sâu" chỉ cho `chu_kho`.
- Một mã trang chỉ nên xuất hiện trong `man_hinh` của **một** mục mỗi vai trò: hàm tra trả mục đầu tiên khớp.
- `buoc`, `TINH[...][2]` và `HUONG_DAN.nha_cung_cap` được chèn vào HTML **không qua `e()`** để giữ thẻ `<b>`: chỉ chứa chữ tĩnh do người
  phát triển viết, không bao giờ đưa dữ liệu người dùng vào đây. Các trường còn lại (`ten`, `ngan`, `muc_dich`, `luu_y`, nội dung `LAN`, `TANG`) đi qua `e()`.
- Thuật ngữ kỹ thuật (ROP, SS, EOQ, CSL) được phép xuất hiện trong tab "Tìm hiểu sâu" (vai trò của mục "Xem chi tiết"); phần "Cách dùng"
  dùng tên thường.
- Trang hướng dẫn không gọi API; mở được cả khi gói hết hạn hoặc thiếu tính năng.

## API
Không có đường dẫn API riêng. Trang chỉ đọc `tt.toi.vai_tro`, `tt.toi.ten_vai_tro` đã lấy từ `GET /api/toi`.
Trang nhà cung cấp lấy đơn qua `GET /api/ncc/<liên kết>` (xem [08_cong_nha_cung_cap.md](08_cong_nha_cung_cap.md)).

## Dữ liệu
- Không đọc / ghi bảng nào. Nội dung nằm trong file JS.
- `localStorage["ss_da_xem_hd"]`: chủ sạp đã mở / đóng khung "Hướng dẫn cơ bản".

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`huong_dan_noi_dung.js`](../../web/js/huong_dan_noi_dung.js) | `HUONG_DAN`, `huong_dan_cua_man_hinh` | Nội dung theo vai trò và tính năng; tra mục theo mã trang |
| [`huong_dan.js`](../../web/js/huong_dan.js) | `ve`, `ve_dung`, `ve_ben`, `ve_tinh`, `ve_ma`, `LAN`, `TINH`, `TANG`, `MUI_TANG`, `TAB_KHO`, `TAB_KHAC`, `tt_hd` | Vẽ trang hướng dẫn và các sơ đồ |
| [`ung_dung.js`](../../web/js/ung_dung.js) | `MENU` (mục `huong-dan`), `TAB_DD`, `TEN_NGAN`, `nut_hd` trong `ve()` | Mục menu Trợ giúp, nút "? Cách dùng màn hình này" |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_nha_cung_cap`, `ve_chu_hang` (khối `.hd-co-ban`) | Khung hướng dẫn nhà cung cấp, hướng dẫn cơ bản của chủ sạp |
| [`kieu.css`](../../web/kieu.css) | `.nut-hd`, `.hang-hd`, `.hd-lo`, `.hd-ds`, `.hd-nhom`, `.so-do`, `.nut-sd`, `.lan`, `.tang` | Kiểu nút "?", danh sách tính năng, sơ đồ |

## Kiểm thử
Không có test tự động cho phần này (JavaScript thuần, bộ test pytest chỉ kiểm phía máy chủ). Kiểm bằng cách mở app
(AGENTS.md mục 2 bước 6): đăng nhập từng vai trò, bấm nút "?" trên từng màn hình trong menu, xem đúng mục được chọn, xem cả ở bề ngang 375 px.

## Muốn sửa thì
- Đổi câu chữ, bước, lưu ý của một tính năng → mục tương ứng trong `HUONG_DAN` (`huong_dan_noi_dung.js`).
- Thêm màn hình mới vào menu → thêm mục (hoặc thêm mã trang vào `man_hinh` của mục có sẵn) để nút "?" hiện.
- Đổi sơ đồ luồng các bên / cách tính / mã nguồn → `LAN`, `TINH`, `TANG`, `MUI_TANG` trong `huong_dan.js`.
- Thêm / bớt tab → `TAB_KHO`, `TAB_KHAC` và bảng hàm vẽ trong `huong_dan.ve`.
- Hướng dẫn cho nhà cung cấp → `HUONG_DAN.nha_cung_cap`; hướng dẫn cơ bản của chủ sạp → khối `.hd-co-ban` trong `cac_ben.js`.

## Giới hạn hiện tại
- Nhiều mục có `man_hinh: []` (ví dụ `thiet-lap`, `ton-kho`, `xu-ly`, `nhap-file`, `ma-vach`, `tro-ly-ai`): chỉ mở được từ trang hướng dẫn,
  không gắn với nút "?" nào.
- Hướng dẫn cơ bản của chủ sạp viết riêng trong `cac_ben.js`, có thể lệch với `HUONG_DAN.chu_hang` nếu chỉ sửa một nơi.
- Chú thích đầu `ung_dung.js` còn ghi "Hướng dẫn & sơ đồ" chỉ có ở người quản lý kho, trong khi `MENU` đã cho cả ba vai trò mục Hướng dẫn.
- Sơ đồ `TANG` là mô tả viết tay, không tự cập nhật khi thêm / đổi file; ví dụ ô `js/chu_kho.js` ghi "Năm màn hình của chủ kho".
