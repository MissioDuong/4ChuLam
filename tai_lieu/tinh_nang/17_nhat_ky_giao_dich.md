# Nhật ký giao dịch (Lịch sử giao dịch)

> **Ai dùng:** người quản lý kho, chủ hàng (chủ sạp), admin · **Gói cần:** không (xem được cả khi gói hết hạn) · **Màn hình:** `#/lich-su`

## Tính năng này làm gì
Mọi thao tác ghi dữ liệu đều để lại một dòng: ai làm, làm gì, lúc mấy giờ, với hàng của ai, bao nhiêu. Nhật ký chỉ ghi thêm: không ai sửa
hay xoá được một dòng đã ghi, kể cả admin. Người quản lý kho xem cả kho, chủ sạp chỉ xem dòng dính tới hàng của mình (và trong một đơn gộp
hàng nhiều người thì chỉ đọc được dòng hàng của mình), admin xem mọi kho để kiểm tra nhưng không nhận nội dung có giá.
Thao tác do người dùng bấm xác nhận trên thẻ đề xuất của trợ lý AI được ghi rõ nguồn.

## Cách dùng
- Mở `#/lich-su` (`ve` trong `web/js/lich_su.js`). Tiêu đề là "Lịch sử giao dịch"; với chủ sạp là "Lịch sử hàng của tôi".
- Lọc: Từ ngày / Đến ngày (mặc định 7 ngày gần nhất), Loại việc (`NHOM`), Kho (chỉ admin), Người làm, ô Tìm (mặt hàng, nội dung, người làm),
  và hàng nút lọc theo vai trò người làm (mỗi nút có chấm màu và số dòng).
- Bảng: Thời gian · (Kho, với admin) · Người làm + nhãn vai trò có màu · Việc · Chi tiết. Dòng xuất / bán có thêm "Sổ trước khi ghi".
  Với chủ sạp, dòng "Gửi chủ sạp duyệt đơn" có liên kết sang `#/hang-cua-toi` để trả lời.
- Nút "Tải CSV" tải các dòng đang hiện (`tai_csv`, file `banh-keo-cho-lich-su.csv`).
- Admin mở lịch sử của một kho từ nút "Lịch sử giao dịch" ở màn hình Tài khoản & phê duyệt (`loc_kho`).

## Cách hoạt động

```mermaid
flowchart LR
  T["Thao tác ghi trong ung_dung.py"] -->|"_nk(tk, hanh_dong, mo_ta, ...)"| G["nhat_ky.ghi"]
  H["header X-SmartStock-AI: 1"] -->|"middleware đặt _TU_AI"| T
  P["phe_duyet, thong_bao.admin_gui,<br/>qt_gia_han, qt_xac_nhan, qt_tu_choi, ncc_xac_nhan"] -->|"nk.ghi trực tiếp"| G
  G --> B[("bảng nhat_ky")]
  B --> X["nhat_ky.xem(kho, tk, ...) theo quyền"] --> L["/api/lich-su → lich_su.js"]
  B --> HD["thong_bao.hoat_dong (luồng hoạt động admin)"]
```

- `nhat_ky.ghi(kho, ma_kho, ai, hanh_dong, mo_ta, hn, luc_ghi=None, **them)` thêm một bản ghi: `ma`, `ma_kho`, `luc` (`YYYY-MM-DDTHH:MM:SS`),
  `ngay`, `ma_tai_khoan`, `ten_nguoi`, `vai_tro`, `hanh_dong`, `mo_ta`, `ma_mat_hang`, `ten_mat_hang`, `ma_chu_hang`, `cac_chu_hang` (đơn có
  hàng của nhiều chủ sạp), `mo_ta_rieng` (`{mã chủ hàng: câu chỉ nói về hàng của người đó}`), `so_luong`, `chi_tiet`, `stt`
  (`time.time_ns()`, để xếp các dòng cùng giây). Trường lạ trong `them` bị bỏ qua.
  `luc_ghi` chỉ dùng cho dữ liệu mẫu. `ai` là `nhat_ky.nguoi(tk)` hoặc `{"ten_nguoi", "vai_tro"}` cho nhà cung cấp / hệ thống.
- `ung_dung._nk(tk, hanh_dong, mo_ta, **them)` ghi cho tài khoản đang đăng nhập. Middleware `_khong_giu_ban_cu` đặt `_TU_AI` khi request có header
  `X-SmartStock-AI: 1` (giao diện gửi kèm khi người dùng bấm Xác nhận trên thẻ đề xuất, `goi(..., { tu_ai: true })` trong `nen_tang.js`);
  khi đó `mo_ta` được nối thêm "· theo đề xuất của trợ lý AI, <tên> bấm xác nhận".
- Các thao tác ghi gọi `_nk` ngay sau khi làm: đăng nhập, đăng ký, CRUD mặt hàng / nhà cung cấp / chủ hàng, gộp mặt hàng, mã mời, ghi số bán,
  tải / nhập file, lô hàng, đơn hàng, gửi duyệt, ghi thay, trả lời đề xuất, yêu cầu chủ sạp và trả lời, báo hết hạn, mua / huỷ yêu cầu gói.
  Các việc admin và nhà cung cấp gọi `nk.ghi` trực tiếp (không đi qua `_nk`).
- `nhat_ky.xem(kho, tk, tu, den, nhom, ma_kho, gioi_han=1000, vai_tro)`:
  - admin: mọi dòng (lọc `ma_kho` nếu có); người quản lý kho: dòng có `ma_kho` của mình; chủ sạp: thêm điều kiện `ma_chu_hang` của mình hoặc nằm trong `cac_chu_hang`.
  - lọc `tu` / `den` theo `ngay`, `nhom` theo `NHOM`; đếm `dem_vai` theo vai trò TRƯỚC khi lọc `vai_tro`; xếp `luc`, `stt` giảm dần; cắt `gioi_han` dòng.
  - mỗi dòng thêm `ten_hanh_dong`, `ten_vai`, `ten_kho`, `nhom` (`"khac"` nếu không thuộc nhóm nào). Trả kèm `tong`, `nhom` (`TEN_NHOM`), `vai` (`TEN_VAI`).
- **Lọc theo người xem lúc ĐỌC** (`nhat_ky._ra`; dòng đã lưu không đổi):

  | Người xem | `mo_ta` | `cac_chu_hang` | `chi_tiet` |
  |---|---|---|---|
  | người quản lý kho | câu đầy đủ của cả đơn | đủ | đủ |
  | chủ sạp | câu riêng của mình trong `mo_ta_rieng`; dòng cũ chưa có câu riêng mà dính tới chủ hàng khác thì thay bằng `CAU_DONG_CHUNG` | chỉ còn mã của mình | chỉ khoá trong `CHI_TIET_CHUNG` |
  | admin | câu đầy đủ (không có giá) | đủ | chỉ khoá trong `CHI_TIET_CHUNG` |

  `mo_ta_rieng` không bao giờ được trả ra nguyên bảng. `CHI_TIET_CHUNG` là danh sách CHO PHÉP (số lượng, mã, trạng thái, số đếm) và chỉ nhận
  giá trị đơn; khoá khác như `cho_doi` / `sua_tay` của file do AI sắp xếp (từng ô cũ → mới, có cả ô giá vốn, giá bán) chỉ người quản lý kho thấy.
- `ung_dung._nk_don` dựng câu riêng cho từng chủ hàng có hàng trong đơn (chỉ dòng hàng của người đó) và nhận `chi_kho` cho phần chỉ kho đọc
  (số dòng chủ sạp khác không đặt, dòng chưa nhập kho được); `gui_duyet` và `ncc_xac_nhan` cũng truyền `mo_ta_rieng`. `_nk` nối câu "theo đề
  xuất của trợ lý AI" vào cả các câu riêng.
- Nhóm việc (`NHOM`, tên ở `TEN_NHOM`): `hang` (Hàng vào / ra), `don` (Đơn hàng), `yeu_cau` (Yêu cầu của chủ sạp), `danh_muc` (Danh mục),
  `tai_khoan` (Tài khoản), `goi` (Gói & thanh toán), `kiem_tra` (Kiểm tra cuối ngày: `nhac_kho`, admin nhắc lại một điểm cho kho,
  [16](16_kiem_tra_cuoi_ngay.md)). Tên từng việc ở `TEN_HANH_DONG`.
- Vai trò người làm (`TEN_VAI`), cùng bảng màu với thông báo: `chu_kho` tím, `chu_hang` xanh dương, `he_thong` vàng, `quan_tri` xanh lá,
  `nha_cung_cap` cam (lớp `.ng-*`, xem [18_thong_bao.md](18_thong_bao.md)).

## Quy tắc và ràng buộc
- **Chỉ ghi thêm**: `nhat_ky.py` không có hàm sửa hay xoá; không thêm hàm như vậy (`AGENTS.md` mục 1.4).
- Thêm việc mới cần ghi: thêm mã vào `TEN_HANH_DONG` và một nhóm trong `NHOM`, gọi `_nk(...)` ngay sau thao tác.
- Muốn chủ sạp thấy dòng: truyền `ma_chu_hang=` (một chủ sạp) hoặc `cac_chu_hang=` (đơn nhiều chủ sạp). Dòng không có hai trường này
  (ví dụ đăng nhập) chủ sạp không thấy.
- Dòng có `cac_chu_hang` thì PHẢI truyền `mo_ta_rieng` (câu riêng cho từng chủ hàng): chủ sạp này không được đọc tên hàng, số lượng hay tên
  của chủ sạp khác. Quên truyền thì chủ sạp chỉ nhận câu chung chung `CAU_DONG_CHUNG` (mặc định là che, không phải lộ).
- Admin thấy số lượng xuất / nhập để kiểm tra; mô tả nhật ký không ghi giá vốn, giá bán, và `chi_tiet` tới admin chỉ còn các khoá trong
  `CHI_TIET_CHUNG`. Thêm khoá `chi_tiet` mới mà admin / chủ sạp cần đọc thì thêm vào `CHI_TIET_CHUNG`, và chỉ khi nó không chứa giá hay tiền hàng.
- `/api/lich-su` dùng `tai_khoan`: tài khoản của kho chưa duyệt / bị khoá không xem được. Tham số `ma_kho` chỉ có tác dụng với admin.
- Kiểm tra cuối ngày đọc nhật ký hôm qua và hôm nay để tìm bán vượt tồn, hao hụt, ghi lùi ngày, thao tác ban đêm, ghi khi gói hết hạn
  (xem [16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md)).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/lich-su?tu=&den=&nhom=&ma_kho=&vai_tro=` | đã đăng nhập, kho đã duyệt (`tai_khoan`) | Nhật ký theo quyền (`nk.xem`) |
| GET | `/api/quan-tri/hoat-dong?nguon=&ma_kho=` | `QUAN_TRI` | Luồng hoạt động: nhật ký (trừ đăng nhập) + thông báo hệ thống gửi admin |
| GET | `/api/quan-tri/thong-bao/da-gui` | `QUAN_TRI` | Giao diện lịch sử của admin lấy danh sách kho để lọc |

## Dữ liệu
Bảng `nhat_ky` (trường ở trên). `chi_tiet` tuỳ việc, ví dụ `xuat_ban`: `ngay_ban`, `cu`, `moi`, `tang`, `ton_truoc`, `nguoi_lay`, `tru_ton`;
`sua_lo`: `cu`, `moi`; đơn hàng: `ma_don`; nhập file do AI sắp xếp: `ai_sap_xep`, `so_cho_doi`, `cho_doi` (danh sách ô cũ → mới: chỉ người
quản lý kho nhận, xem bảng lọc theo người xem ở trên).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`nhat_ky.py`](../../may_chu/nhat_ky.py) | `TEN_HANH_DONG`, `NHOM`, `TEN_NHOM`, `TEN_VAI`, `CHI_TIET_CHUNG`, `CAU_DONG_CHUNG`, `nguoi`, `luc`, `ghi`, `_ra`, `xem` | Ghi và đọc nhật ký, lọc theo người xem |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `_nk`, `_TU_AI`, `_khong_giu_ban_cu`, `_nk_don`, `lich_su` | Ghi cho tài khoản đang đăng nhập, đánh dấu nguồn AI, đường dẫn |
| [`thong_bao.py`](../../may_chu/thong_bao.py) | `hoat_dong` | Luồng hoạt động admin dựng từ nhật ký |
| [`lich_su.js`](../../web/js/lich_su.js) | `ve`, `loc_kho`, `tai_csv` | Màn hình Lịch sử giao dịch |
| [`nen_tang.js`](../../web/js/nen_tang.js) | `goi` (tham số `tu_ai`), `NGUON`, `nhan_nguon` | Header AI, nhãn màu vai trò |

## Kiểm thử
`tests/test_nhat_ky_kiem_tra.py`: `test_ghi_xuat_ban_vao_nhat_ky_va_chu_hang_chi_thay_hang_minh`, `test_nhat_ky_kiem_kho_va_nha_cung_cap`,
`test_admin_thay_toan_bo_hoat_dong_theo_mau`, `test_chu_sap_chi_doc_phan_cua_minh_trong_dong_nhat_ky_chung` (đơn gộp ba chủ hàng: kho đọc
đủ, mỗi chủ sạp chỉ đọc dòng của mình, dòng cũ thành `CAU_DONG_CHUNG`), `test_admin_xem_nhat_ky_khong_nhan_chi_tiet_co_gia`.
`tests/test_ai_sap_xep.py`: `test_ai_de_xuat_sua_du_lieu_co_bang_cu_moi` (header `X-SmartStock-AI` → "theo đề xuất của trợ lý AI"), test
nhập file do AI sắp xếp (kho nhận `cho_doi`, admin chỉ nhận số đếm). `tests/test_duyet_va_nhap_file.py`:
`test_nhac_viec_dang_cho_o_kiem_tra_ban_tin_va_tro_ly`.

## Muốn sửa thì
- Ghi thêm một việc → `TEN_HANH_DONG` + `NHOM` trong `nhat_ky.py`, gọi `_nk(...)` trong `ung_dung.py` ngay sau thao tác.
- Đổi ai xem được dòng nào → `nhat_ky.xem`; đổi mỗi người đọc được GÌ trong một dòng → `nhat_ky._ra`, `CHI_TIET_CHUNG`.
- Đổi cột, bộ lọc, CSV → `web/js/lich_su.js`.
- Đổi câu đánh dấu thao tác từ AI → `_nk` trong `ung_dung.py`.

## Giới hạn hiện tại
- Mỗi lần tải tối đa 1.000 dòng mới nhất (`gioi_han`); giao diện báo khi bị cắt và mời thu hẹp ngày. Lọc "Người làm" và ô Tìm chạy trên các dòng đã tải.
- Các việc ghi trực tiếp bằng `nk.ghi` (admin, nhà cung cấp) không đi qua `_nk` nên không mang dấu "theo đề xuất của trợ lý AI".
- Thông báo chung admin gửi cho tất cả kho được ghi với `ma_kho` rỗng nên chỉ admin thấy trong lịch sử.
- "Chỉ ghi thêm" được giữ bằng code (không có hàm sửa / xoá); lớp lưu trữ không tự chặn việc sửa bảng `nhat_ky` từ bên ngoài app.
