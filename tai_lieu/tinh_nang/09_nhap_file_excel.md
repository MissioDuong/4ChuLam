# Nhập file Excel theo mẫu

> **Ai dùng:** người quản lý kho · **Gói cần:** mọi gói còn hạn (tính năng `nhap_lieu`) · **Màn hình:** `#/nhap`, thẻ "Nhập file Excel"

## Tính năng này làm gì
Kho tải về một file Excel mẫu làm riêng cho kho mình (đã điền sẵn hàng đang có), điền số xuất / bán, danh mục hàng và số đếm
tồn kho rồi tải lên. App đọc từng ô và cho xem trước sẽ tạo, sửa, ghi những gì; lỗi chỉ rõ sheet, dòng, cột. Chỉ khi bấm
"Nhập vào app" thì mới ghi. Tên hàng viết thiếu dấu hay thiếu phần trong ngoặc vẫn được hiểu; tên viết tắt mà app không đoán
được thì người dùng tự chọn "tên này là mặt hàng nào" ngay trên bản xem trước.

## Cách dùng
1. Vào **Nhập liệu › Nhập file Excel**, bấm **Tải file mẫu (.xlsx)**. File có các sheet Hướng dẫn, Doanh số, Mặt hàng (điền sẵn
   hàng đang có), Tồn kho và một sheet Danh sách ẩn làm ô chọn chủ hàng / nhà cung cấp. Cuối sheet Hướng dẫn có bảng **"Các cột của sheet
   Mặt hàng"** (Cột · Bắt buộc · Điều kiện hợp lệ · Ý nghĩa và ví dụ); rê chuột vào tiêu đề từng cột ở sheet Mặt hàng cũng hiện điều kiện đó.
2. Điền file, rồi chọn file ở ô **Tải file đã điền lên** (`.xlsx`, `.xls`, `.csv`, tối đa 10 MB).
3. Đọc bản xem trước: bảng "Tạo … mặt hàng mới", "Sửa … mặt hàng" (Ở đâu · Mục · Cũ → Mới), "Ghi số xuất / bán", "Thay tồn kho",
   cùng các cảnh báo (vàng). Có lỗi thì bảng lỗi hiện vị trí; sửa trong file rồi chọn lại file.
4. Nếu có bảng **"App chưa hiểu … tên — bạn chỉ giúp"**: chọn mặt hàng tương ứng cho từng tên lạ, bấm **Áp dụng**; app xem trước lại.
5. Hết lỗi thì bấm **Nhập vào app**. Kết quả tóm tắt số mặt hàng mới / sửa, số ngày số bán, số lô; chi tiết ở Lịch sử giao dịch.
6. File không theo mẫu hoặc còn lỗi: nút **Nhờ AI sắp xếp file** ngay bên dưới, xem [10_ai_sap_xep_file.md](10_ai_sap_xep_file.md).

## Cách hoạt động
Không lưu file giữa hai bước: giao diện gửi lại nguyên file (base64) ở cả bước xem trước và bước nhập; bước nhập đọc lại file và
lập lại kế hoạch, nên kết quả ghi luôn khớp bản xem trước của cùng file. Mọi luật có thể làm bước ghi dừng giữa chừng phải nằm ở bản xem trước: đổi chủ hàng / nhà cung cấp của mặt hàng còn trong đơn (`dich_vu.kiem_doi_chu_ncc`), tên cột không hợp lệ của file doanh số kiểu cũ (`_ke_hoach_cu`; `tai_len_doanh_so` cũng kiểm hết tên trước khi ghi cột nào).

```mermaid
flowchart TD
  F["File tải lên (base64)"] --> T["_tep_tai_len: ≤ 10 MB, không rỗng"]
  T --> D["_doc_sheet: đọc mọi sheet (pandas)"]
  D --> M{"dang_mau: có sheet tên Doanh số / Mặt hàng / Tồn kho?"}
  M -- không --> C["_ke_hoach_cu: chỉ xem trước số bán<br/>(nhập qua nhap → dich_vu.tai_len_doanh_so)"]
  M -- có --> K["_ke_hoach_mau: _Doc đọc từng sheet,<br/>tìm dòng tiêu đề, kiểm từng ô"]
  K --> TM["tim_mh: tên chính xác → ghép tay → khoá dễ khớp → tên lạ"]
  K --> X["xem: loi, canh_bao, mat_hang_moi, mat_hang_sua,<br/>doanh_so, ton_kho, ten_la, mat_hang_chon"]
  X --> Q{"Người dùng bấm Nhập vào app"}
  Q --> N["nhap: lập lại kế hoạch; còn lỗi → LoiNhap, không ghi gì"]
  N --> W["luu_mat_hang · nối sổ bán (doanh_so) · thay lô (lo_hang)"]
```

**Đọc sheet và cột.** Tên sheet và tên cột so theo `khoa()` (bỏ dấu, chỉ giữ chữ và số). `_tieu_de` tìm dòng tiêu đề trong 10 dòng
đầu, nhận cả tên khác được chấp nhận trong `COT` (ví dụ "SL", "qty", "Tên hàng"). Thiếu cột bắt buộc (có dấu `*`) thì báo
"Thiếu cột … Đừng đổi tên cột của file mẫu."

**Luật ghi của từng sheet.**
- **Doanh số**: mỗi dòng là lượng một mặt hàng xuất / bán trong một ngày; nhiều dòng cùng ngày cùng mặt hàng được cộng lại. Số mới
  **nối vào sổ bán** đã có (`chuoi.update`); ngày đã có số khác thì bị ghi đè, bản xem trước đếm ở cột "Ghi đè ngày đã có số".
  Cột "Hết hàng" ghi `x` (hoặc 1, có, yes, het… theo `_CO`) đánh dấu ngày hết hàng giữa chừng. Nhập file **không trừ tồn kho**:
  bản xem trước luôn có cảnh báo nhắc đếm lại tồn hoặc điền sheet Tồn kho.
- **Mặt hàng**: tên trùng hàng đã có thì chỉ sửa ô có ghi, ô trống giữ nguyên; tên mới thì tạo mặt hàng mới (bắt buộc Chủ hàng,
  Nhà cung cấp, Giá vốn). Kiểm bằng `dich_vu._mat_hang_hop_le`, cùng luật với khi sửa trên màn hình. Ba ô "Bán ít nhất / thường /
  nhiều nhất" phải đủ cả ba (ước lượng ban đầu cho hàng mới).
- **Tồn kho**: là **số đếm lại**. Mặt hàng có dòng ở sheet này thì mọi lô cũ bị xoá và thay bằng các lô trong file (lô số lượng 0
  không được tạo). Hạn sử dụng trống = ngày nhập + hạn dùng của mặt hàng (hoặc mặc định của ngành); ngày nhập trống = hôm nay.
  Lô đã quá hạn mà còn hàng thì có cảnh báo.

**Khớp tên mặt hàng** (trong `tim_mh`, dùng cho sheet Doanh số và Tồn kho):
1. Tên trùng sau khi bỏ dấu (`_ten`) với mặt hàng đã có hoặc mặt hàng sắp tạo ở sheet Mặt hàng.
2. Tên người dùng đã chỉ ở bản xem trước (`_Doc.ghep_tay`).
3. Khoá dễ khớp (`_ten_long`: bỏ dấu, bỏ phần trong ngoặc, bỏ ký tự không phải chữ số; `_khoa_long` thêm từng vế nếu tên có `/`).
   `_bang_ten_long` bỏ những khoá trỏ tới hai mặt hàng khác nhau; `_tim_ten_gan` chỉ trả về khi đúng một mặt hàng ứng với tên.
   Khớp theo bước 2 hoặc 3 luôn kèm cảnh báo "Tên '…' trong file được hiểu là '…'" (mỗi tên một lần).
4. Không khớp: thêm vào `ten_la` (đếm số dòng) và báo lỗi "Mặt hàng '…' chưa có trong app. Chọn ở bảng dưới…".

**Người dùng tự chỉ tên lạ.** Bản xem trước trả `ten_la` (tên lạ, số dòng) và `mat_hang_chon` (tên mọi mặt hàng đã có). `o_ghep_ten`
vẽ bảng chọn; bấm Áp dụng thì giao diện gửi `ghep_ten` = {tên trong file: tên mặt hàng} kèm file. Máy chủ lọc qua
`ung_dung._ghep_ten`, rồi `_Doc` chỉ giữ cặp nào có tên đích là mặt hàng đã có.

## Quy tắc và ràng buộc
- Tải file mẫu và xem trước: vai trò người quản lý kho (`CHU_KHO`). Nhập: `ghi("nhap_lieu")`, nên gói hết hạn chỉ còn xem.
- Cách ly dữ liệu: mọi đọc / ghi đi qua `PhamVi` của kho đang đăng nhập; file mẫu chỉ chứa mặt hàng, chủ hàng, nhà cung cấp của kho đó.
- Ô số lượng lớn hơn `dich_vu.SO_LUONG_TOI_DA` (1.000.000) là lỗi "… có gõ thừa số 0 không?". Sheet Tồn kho: hạn sử dụng xa hơn 10 năm và
  ngày nhập chưa tới là lỗi; lô đã quá hạn chỉ là cảnh báo (file tồn kho là số đếm lại, hàng quá hạn có thật trên kệ).
- Giới hạn gói tính cho CẢ file (`goi_dich_vu.kiem_them_nhieu`, truyền vào qua `kiem_them`): bản xem trước thêm một lỗi và
  `can_nang_cap: true` khi số mặt hàng mới / chủ hàng mới vượt gói; `nhap` kiểm lại trước khi ghi dòng đầu tiên nên vượt thì 403 và không
  có gì được tạo. Áp dụng cho cả file không theo mẫu (giới hạn mặt hàng / chủ hàng của gói, xem
  [14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)).
- Chủ hàng, nhà cung cấp phải có sẵn trong app (ô chọn chỉ là gợi ý; gõ tên khác vẫn được kiểm khi nhập). Ở sheet Doanh số / Tồn
  kho, nếu ghi cột Chủ hàng thì phải đúng chủ của mặt hàng đó, sai thì báo "'…' là hàng của …, không phải '…'".
- Mã vạch lặp trong file với cùng chủ hàng thì báo lỗi (xem [12_ma_vach.md](12_ma_vach.md)).
- Sheet Mặt hàng dùng chung luật với form (`dich_vu.LUAT_MAT_HANG`, [03](03_mat_hang_va_trang_chi_tiet.md)): lỗi chặn được gắn đúng ô của cột
  gây lỗi (`_COT_CUA_TRUONG`: Chủ hàng → `ma_chu_hang`, Nhà cung cấp → `ma_ncc`, ước lượng → cột "Bán ít nhất"); cảnh báo của
  `canh_bao_mat_hang` (bán dưới giá vốn, tên gần giống…) hiện thành "Dòng n sheet Mặt hàng (cột X): …" trong bản xem trước nhưng không chặn
  nhập (đã đọc trước khi bấm Nhập nên `nhap` gọi `luu_mat_hang(..., bo_qua_canh_bao=True)`). Bảng sửa trực tiếp đổi vị trí của cả hai về ô gốc.
- Ngày chưa tới, ngày không đọc được, số âm hoặc không phải số, thiếu số lượng ("ghi 0 nếu…") đều là lỗi có vị trí.
- Một sheet quá `SO_DONG_TOI_DA` (20.000) dòng: lỗi "Hãy chia nhỏ file". File quá 10 MB: `LoiNhap` ở máy chủ (`TEP_TOI_DA_MB`) và
  chặn trước ở trình duyệt.
- File không có thay đổi nào so với dữ liệu đang có: báo lỗi "File không có gì khác…" để không nhập rỗng.
- Dòng Doanh số có ngày cách nay hơn `dich_vu.NGAY_BIEU_DO` (3 năm): một cảnh báo gộp nêu số dòng và ngày sớm nhất (hay là gõ nhầm năm);
  không chặn nhập.
- Mặt hàng có dưới `loi.NGAY_DAY_DU` (60) ngày số bán sau khi nhập: cảnh báo app sẽ trộn ước lượng ban đầu với số đo
  (xem [02_du_bao_nhu_cau.md](02_du_bao_nhu_cau.md)).
- Nhập mà còn lỗi: `LoiNhap("File còn … lỗi, chưa nhập. Lỗi đầu tiên: …")` → 400, không ghi gì.
- Nhật ký: mỗi lần nhập ghi `tai_file`; nếu người dùng tự chỉ tên lạ thì ghi thêm một dòng "… chỉ rõ: '…' là …"
  (xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md)).
- File doanh số kiểu cũ (CSV, một sheet dạng dài / rộng): chỉ đọc được số bán; mặt hàng mới nhận giá, hạn dùng mặc định và gán cho
  chủ hàng đầu tiên (bản xem trước cảnh báo rõ).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/nhap-file/mau` | người quản lý kho (`CHU_KHO`) | Tải file `.xlsx` mẫu riêng của kho |
| POST | `/api/nhap-file/xem-truoc` | người quản lý kho (`CHU_KHO`) | Thân `{ten_file, noi_dung_b64, ghep_ten}` → bản xem trước, `co_the_nhap`. Không ghi gì |
| POST | `/api/nhap-file/nhap` | người quản lý kho, `ghi("nhap_lieu")` | Cùng thân → ghi; trả số mặt hàng mới / sửa, số ngày, số lô, cảnh báo |

## Dữ liệu
| Bảng | Đọc / ghi | Trường chính |
|---|---|---|
| `mat_hang` | đọc, ghi (tạo / sửa qua `luu_mat_hang`) | `ma`, `ten`, `ma_chu_hang`, `ma_ncc`, `don_vi`, `gia_von`, `gia_ban`, `han_dung_ngay`, `quy_cach`, `ma_vach`, `uoc_luong` |
| `doanh_so` | đọc, ghi (`_so_ban_doc`, `_so_ban_ghi`) | `ma_mat_hang`, `chuoi` {ngày: số}, `het_hang` [ngày] |
| `lo_hang` | xoá rồi thêm lô của mặt hàng có dòng Tồn kho | `ma`, `ma_mat_hang`, `so_luong`, `han_su_dung`, `ngay_nhap` |
| `chu_hang`, `nha_cung_cap` | chỉ đọc | `ma`, `ten` |
| `nhat_ky` | ghi thêm (`hanh_dong = "tai_file"`) | mô tả, `chi_tiet` |

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `TEN_SHEET`, `COT`, `TEN_TRUONG`, `SO_DONG_TOI_DA` | Tên sheet, cột (khoá, tiêu đề, tên khác, bắt buộc), giới hạn dòng |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `tao_file_mau`, `_dieu_kien`, `_TRUONG_CUA_COT` | Tạo file mẫu riêng của kho (openpyxl, ô chọn, sheet ẩn, bảng điều kiện từng cột, chú thích tiêu đề) |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `khoa`, `_tieu_de`, `_doc_sheet`, `dang_mau`, `_Doc` | Đọc sheet, tìm dòng tiêu đề, giữ lỗi kèm vị trí |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `_ten_long`, `_khoa_long`, `_bang_ten_long`, `_tim_ten_gan` | Khớp tên viết thiếu dấu / thiếu phần trong ngoặc |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `_ke_hoach_mau` (hàm con `tim_mh`), `_ke_hoach_cu` | Lập kế hoạch ghi + bản xem trước |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `xem_truoc`, `nhap` | Hai bước công khai: xem trước, ghi |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `file_mau`, `xem_truoc_file`, `nhap_file`, `_tep_tai_len`, `_ghep_ten`, `TEP_TOI_DA_MB` | Đường dẫn API, kiểm file, lọc `ghep_ten`, nhật ký |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `_mat_hang_hop_le`, `luu_mat_hang`, `tai_len_doanh_so` | Luật mặt hàng dùng chung, ghi mặt hàng, nhập file kiểu cũ |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `tab_tep`, `ve_xem_truoc`, `o_ghep_ten`, `vi_tri` | Thẻ Nhập file Excel, bản xem trước, bảng chỉ tên lạ |

## Kiểm thử
- [`tests/test_duyet_va_nhap_file.py`](../../tests/test_duyet_va_nhap_file.py): `test_file_mau_nhieu_sheet_xem_truoc_roi_moi_nhap`,
  `test_file_mau_bao_loi_dung_vi_tri`, `test_file_qua_lon_bi_tu_choi`,
  `test_ten_mat_hang_viet_thieu_dau_hoac_thieu_phan_trong_ngoac_van_khop`, `test_nguoi_dung_tu_chi_ten_viet_tat_la_mat_hang_nao`.
- [`tests/test_may_chu.py`](../../tests/test_may_chu.py): `test_tai_file_doanh_so` (đường file kiểu cũ).
- [`tests/test_file_lon_xon.py`](../../tests/test_file_lon_xon.py) (file mới, chưa có trong git): bộ file sổ tay lộn xộn đi qua kế
  hoạch rồi qua đúng luật đọc của file mẫu; chi tiết ở [10_ai_sap_xep_file.md](10_ai_sap_xep_file.md).

## Muốn sửa thì
- Thêm / đổi cột, tên khác được chấp nhận của cột → `COT`; tên sheet → `TEN_SHEET` (file mẫu và bộ đọc dùng chung).
- Đổi nội dung sheet Hướng dẫn, độ rộng cột, ô chọn trong file mẫu → `tao_file_mau`.
- Đổi luật ghi (nối sổ bán, thay lô, sửa ô có ghi) → `_ke_hoach_mau` (lập kế hoạch) và `nhap` (ghi).
- Đổi cách khớp tên dễ khớp → `_ten_long`, `_khoa_long`, `_bang_ten_long`; thứ tự ưu tiên khớp → `tim_mh`.
- Đổi giới hạn cặp tên người dùng chỉ (200 cặp) → `ung_dung._ghep_ten`.
- Đổi giao diện bản xem trước → `ve_xem_truoc`, `o_ghep_ten` trong `chu_kho.js`; nhớ sửa hướng dẫn tương ứng
  ([19_huong_dan_su_dung.md](19_huong_dan_su_dung.md)).

## Giới hạn hiện tại
- Tên lạ chỉ chỉ được tới mặt hàng **đã có** trong app (`mat_hang_chon` lấy từ danh mục hiện tại); hàng mới tạo trong cùng file
  không nằm trong danh sách chọn.
- Ghép tay chỉ áp dụng cho sheet Doanh số và Tồn kho (tên ở sheet Mặt hàng trùng thì sửa, khác thì tạo mới).
- Số bán nhập từ file không trừ tồn kho; người dùng phải đếm lại tồn hoặc điền sheet Tồn kho.
- Bảng lỗi trên giao diện chỉ hiện 200 lỗi đầu.
- Cảnh báo khớp tên theo khoá dễ khớp chỉ là cảnh báo, không chặn nhập: người dùng cần đọc kỹ trước khi bấm Nhập.
