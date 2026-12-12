# AI sắp xếp file lộn xộn

> **Ai dùng:** người quản lý kho · **Gói cần:** gói có tính năng `ai` (Dùng thử, Nâng cao, Doanh nghiệp); nhập kết quả cần `nhap_lieu` · **Màn hình:** `#/nhap`, thẻ "Nhập file Excel", khung "File chưa theo mẫu hoặc còn lỗi?"

## Tính năng này làm gì
Nhiều kho ghi sổ bằng Excel / CSV theo kiểu riêng: dòng tiêu đề lệch, ô ngày gộp, dòng "Tổng cộng", tên hàng viết tắt, số kèm
chữ "12 gói". Thay vì bắt người dùng chép lại sang file mẫu, AI đọc phần đầu file và chỉ ra cấu trúc của nó; app tự chuyển file về
đúng mẫu và **liệt kê từng chỗ sẽ đổi** kèm vị trí trong file gốc. Kết quả hiện thành **bảng sửa trực tiếp**: người dùng sửa ngay
từng ô còn lỗi (hoặc ô AI đổi chưa đúng), bỏ / thêm dòng, kiểm tra lại, rồi mới bấm Nhập hoặc tải bảng về.

## Cách dùng
1. Ở **Nhập liệu › Nhập file Excel**, chọn file như bình thường (xem [09_nhap_file_excel.md](09_nhap_file_excel.md)). Bản xem trước
   hiện ra, kể cả khi file còn lỗi.
2. Ở khung **File chưa theo mẫu hoặc còn lỗi?** bấm **Nhờ AI sắp xếp file** (tính 1 lượt AI). Gói không có AI (hoặc gói đã hết
   hạn) thì khung này hiện ô khoá (`khoa_goi`) kèm liên kết tới trang Gói dịch vụ.
3. Đọc kết quả: ghi chú của AI (file là gì, cần kiểm gì), các ghi chú của app (phần kế hoạch bị bỏ), rồi khung gập **N chỗ AI đổi**
   (loại · vị trí trong file gốc · cũ → mới · lý do).
4. Chỗ **Ghép tên** và **Bỏ dòng** có ô đánh dấu: bỏ chọn nếu không đồng ý, rồi bấm **Áp dụng lựa chọn** (nút Nhập bị khoá cho tới
   khi xem lại). Các chỗ còn lại chỉ đổi cách viết (đọc số, đọc ngày, lấy ô dòng trên), không bỏ chọn được.
5. **Bảng sau khi sắp xếp: sửa trực tiếp** (`web/js/bang_sua.js`): ba thẻ Doanh số / Mặt hàng / Tồn kho (kèm số dòng, số lỗi), mỗi dòng
   có cột "Trong file gốc". Ô **đỏ** có lỗi, ô **vàng** do code đổi theo kế hoạch AI, ô **xanh** người dùng đã sửa. Chọn một ô thì thanh
   chi tiết (dính đầu bảng) hiện vị trí, câu lỗi, AI đổi gì, và nút **Dùng giá trị trong file gốc** / **Trả về giá trị AI**.
   Ô Chủ hàng / Nhà cung cấp / Mặt hàng có danh sách gợi ý tên đã có. **Bỏ** một dòng (khôi phục được), **+ Thêm dòng**;
   **Xem** lọc tất cả / dòng có lỗi / dòng AI đổi / dòng đã sửa; 100 dòng mỗi trang. Điện thoại (< 700 px): danh sách dòng, chạm một
   dòng mở ngăn kéo có biểu mẫu của dòng đó.
6. Sửa một ô là bảng thành bản chính: ô đánh dấu của AI bị khoá, nút Nhập khoá, hiện **Kiểm tra lại** và **Bắt đầu lại từ đề xuất AI**.
   Bấm **Kiểm tra lại** (không gọi AI): bảng tô lại theo lỗi mới. Dưới bảng: còn lỗi thì danh sách lỗi có nút **Sửa ô này** (nhảy tới
   đúng ô), hết lỗi thì bản xem trước những gì sẽ ghi.
7. Bấm **Nhập vào app**, hoặc **Tải bảng về (.xlsx)** để sửa tiếp trong Excel rồi tải lên theo đường file mẫu.

## Cách hoạt động
```mermaid
sequenceDiagram
  participant W as chu_kho.js (ve_ai)
  participant A as ung_dung.py
  participant N as nhap_file.py
  participant S as sap_xep_file.py
  participant O as Dịch vụ AI
  W->>A: POST /api/nhap-file/ai-sap-xep (file)
  A->>N: tom_tat_file → phần mẫu + danh mục của app
  A->>A: _tieu_luot_ai (trừ 1 lượt, bắt đầu đếm token)
  A->>S: lap_ke_hoach(phần mẫu)
  S->>O: LOI_DAN + phần mẫu (JSON)
  O-->>S: KẾ HOẠCH (JSON)
  A->>A: _ghi_token_ai (finally)
  A->>N: xem_ke_hoach → kiem_ke_hoach → ap_ke_hoach → xem_truoc
  A-->>W: ke_hoach, thay_doi, xem (chưa ghi gì)
  W->>A: POST /api/nhap-file/ke-hoach (bo_qua) — không gọi AI
  W->>A: POST /api/nhap-file/bang/kiem (bảng đã sửa) → tep_tu_bang → xem_truoc
  W->>A: POST /api/nhap-file/bang/nhap (file, kế hoạch, bảng) → tep_tu_bang → nhap_file.nhap; so_sanh_bang → nhật ký
```

**Phần mẫu gửi cho AI** (`tom_tat_file`): với mỗi sheet có dữ liệu, tối đa `MAU_TOI_DA` (25) dòng đầu và 3 dòng cuối, `COT_TOI_DA` (20)
cột đầu, mỗi ô cắt còn `KY_TU_TOI_DA` (40) ký tự; tối đa 40 giá trị chữ hay gặp của mỗi cột (bỏ ô là số); cùng danh mục của app:
tên mặt hàng (tối đa 300), chủ hàng, nhà cung cấp. Không gửi cả file. CSV được đọc từng dòng (`_sheet_tho`, thử bảng mã
`utf-8-sig`, `cp1258`, `latin-1`, đoán dấu phân cách `, ; tab |`).

**Kế hoạch AI trả về** (`LOI_DAN` mô tả dạng JSON): danh sách `bang` (sheet, loại `doanh_so | mat_hang | ton_kho`, dòng tiêu đề,
dạng `dai | rong`, `cot` khoá → chữ cái cột, `cot_mat_hang` cho dạng rộng, `dien_xuong`, `bo_dong_chua`), `dinh_dang_ngay`,
`dau_thap_phan`, `doi_ten` (tên trong file → tên ĐÃ CÓ trong app), `ghi_chu`.

**Kiểm kế hoạch** (`kiem_ke_hoach`), chỉ giữ phần hợp lệ, mỗi phần bị bỏ có một ghi chú:
- Sheet phải có thật, loại bảng phải thuộc `LOAI_BANG`; thiếu cột bắt buộc thì bỏ cả sheet.
- `_doc_cot` hiểu ba cách AI hay viết: `{"ngay": "B"}`, ngược chiều `{"B": "Ngày"}`, hoặc khoá → tên cột trong file.
- Cột AI cho là chủ hàng / nhà cung cấp mà quá nửa giá trị không phải tên nào trong app thì bỏ cột đó.
- `doi_ten` chỉ giữ cặp có tên đích khớp (trùng, hoặc là phần của đúng một tên) với tên đã có (`_tim_ten`); tối đa 300 cặp mỗi nhóm.
- `dinh_dang_ngay` ngoài `dmy | mdy | ymd` → `dmy`; `dau_thap_phan` ngoài `, | .` → `,`; `ghi_chu` cắt 600 ký tự;
  `bo_dong_chua` tối đa 10 chuỗi, mỗi chuỗi 30 ký tự.

**Áp kế hoạch** (`ap_ke_hoach`): đọc lại file gốc, đổi mọi giá trị bằng code và ghi từng chỗ đổi (`TEN_LOAI_DOI`):

| Loại (`loai`) | Tên hiện | Bỏ chọn được | Việc |
|---|---|---|---|
| `doi_ten` | Ghép tên | có | Tên trong file → tên đã có trong app (gom theo tên, đếm số ô) |
| `bo_dong` | Bỏ dòng | có | Dòng có chữ trong `bo_dong_chua` (Tổng, Cộng…) |
| `doi_so` | Đọc số | không | `_doc_so_ban`: "12 gói" → 12, "1.200" → 1200, "12,5" → 12.5 |
| `doi_ngay` | Đọc ngày | không | `_doc_ngay_ban`: đọc theo cách viết ngày của file, cả số ngày kiểu Excel |
| `dien_xuong` | Lấy ô dòng trên | không | Ô gộp / trống ở cột trong `dien_xuong` lấy giá trị dòng trên |

Mỗi chỗ đổi có `id`, `o_dau` (sheet · dòng · cột trong file gốc), `cu`, `moi`, `ly_do`, `bo_duoc`, `dong_y`. Ô số không đọc được
thì để nguyên để bước xem trước báo lỗi đúng chỗ. Kết quả là một file `.xlsx` đúng mẫu (sheet Doanh số, Mặt hàng, Tồn kho) và
bảng tra dòng mới → vị trí gốc. `xem_ke_hoach` chạy `xem_truoc` trên file đó, gắn `nguon` (vị trí gốc) vào từng lỗi, trả tối đa 400
chỗ đổi và đếm theo loại (`dem_thay_doi`). Kế hoạch được trả nguyên về giao diện để gửi lại ở các bước sau; mỗi lần gửi lại máy chủ
kiểm lại từ đầu.

**Bảng sửa trực tiếp**: `ap_ke_hoach` trả thêm `bang` = `{loại: [{id, nguon, o: {khoá: giá trị}, ai: {khoá: {cu, moi, ly_do, ten_loai}}}]}`
(ngày viết `dd/mm/yyyy`; `ai` chỉ có ô mà chỗ đổi đang được đồng ý); `xem_ke_hoach` trả thêm `cot_bang` (khoá, tiêu đề, kiểu ô
`so | ngay | chu_hang | ncc | mat_hang | chu`) và `danh_sach` (tên chủ hàng, nhà cung cấp, mặt hàng làm gợi ý). `_gan_o_loi` gắn
`id` dòng, `khoa` cột, `nguon` vào từng lỗi của file dựng lại, và đổi "Dòng n sheet Tồn kho" trong cảnh báo thành vị trí gốc.
`tep_tu_bang` dựng lại file mẫu từ bảng người dùng gửi lên: chỉ các cột của mẫu, ô số chữ đọc theo kiểu Việt (`_doc_so_ban(s, ",")`:
"1.200" → 1200, "6,5" → 6.5), ô chữ tối đa 200 ký tự, ô bắt đầu bằng `=` giữ là chữ, bỏ dòng trống; sai dạng → `LoiNhap`.
`so_sanh_bang` so bảng gửi lên với bảng code dựng lại từ file + kế hoạch: ô sửa (vị trí gốc · cột, cũ, mới), số dòng bỏ, số dòng thêm.

## Quy tắc và ràng buộc
- **AI chỉ trả KẾ HOẠCH**, không trả số liệu. Mọi giá trị do `ap_ke_hoach` đổi bằng code và có trong danh sách chỗ đổi.
- **Không ghi gì trước khi bấm Nhập**: `ai-sap-xep`, `ke-hoach`, `ke-hoach/tai`, `bang/kiem`, `bang/tai` chỉ đọc; chỉ `ke-hoach/nhap` và
  `bang/nhap` ghi, và ghi qua đúng `nhap_file.nhap` của đường file mẫu (còn lỗi thì không ghi gì).
- **Bảng không có đường tắt**: bảng người dùng sửa luôn được dựng lại thành file mẫu rồi kiểm như mọi file; máy chủ không tin giao
  diện đã kiểm. `bang/nhap` cần cả file gốc và kế hoạch chỉ để so và ghi nhật ký ô sửa tay, không để lấy số liệu.
- **Chỉ gửi phần mẫu** của file tới dịch vụ AI, không gửi cả file.
- Ô trong file là dữ liệu: `LOI_DAN` dặn AI không làm theo câu ra lệnh trong ô và ghi lại vào `ghi_chu` nếu cần. Tóm tắt ba lớp chặn
  ở [11_tro_ly_ai.md](11_tro_ly_ai.md#chống-prompt-injection).
- **Tốn lượt AI**: chỉ `ai-sap-xep` trừ 1 lượt và cộng token thật (kể cả khi lỗi giữa chừng) vào hạn mức token của gói; câu trả lời
  có `han_muc` và khung hiện "Mức AI tháng này còn …" ngay trên nút (cập nhật sau mỗi lần dùng). Xem lại sau khi bỏ chọn, tải file,
  nhập: không gọi AI, không tốn lượt. Hết lượt / hết token → 403 kèm `can_nang_cap` (xem [14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)).
- Chưa có khoá AI: trả `{"san_sang": false, "loi": "Chưa bật AI … Hãy tải file mẫu và điền theo mẫu."}`, không trừ lượt.
- AI trả không phải JSON: "AI trả lời không đúng định dạng. Hãy thử lại."; lỗi dịch vụ: câu tiếng Việt của `ket_noi.loi_than_thien`.
- File trống: `LoiNhap("File trống.")` trước khi gọi AI. Quá `SO_DONG_TOI_DA` dòng dữ liệu: `LoiNhap` "Hãy chia nhỏ file". Giới hạn
  10 MB như đường file mẫu.
- Nhập tạo mặt hàng mới vẫn qua `goi_dich_vu.kiem_them_mat_hang`. Nhật ký `tai_file` ghi số chỗ đổi được đồng ý / bị bỏ và
  `chi_tiet.cho_doi` (tối đa 200 chỗ: vị trí, cũ, mới, loại) (xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md)). Nhập qua bảng
  thêm vào câu "… sửa tay N ô, bỏ N dòng, thêm N dòng" và `chi_tiet.sua_tay` (tối đa 200 ô), `so_dong_bo`, `so_dong_them`.
  `cho_doi` và `sua_tay` chứa nội dung ô (kể cả ô giá vốn, giá bán) nên chỉ người quản lý kho đọc được; admin xem lịch sử chỉ nhận các số đếm
  (`nhat_ky.CHI_TIET_CHUNG`).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| POST | `/api/nhap-file/ai-sap-xep` | người quản lý kho, `dung("ai")`, trừ 1 lượt | Thân `{ten_file, noi_dung_b64}` → `ke_hoach`, `ghi_chu_ai`, `ghi_chu`, `thay_doi`, `so_thay_doi`, `dem_thay_doi`, `xem`, `san_sang` |
| POST | `/api/nhap-file/ke-hoach` | người quản lý kho (`CHU_KHO`) | Thân thêm `ke_hoach`, `bo_qua` (id chỗ đổi không đồng ý) → xem lại, không gọi AI |
| POST | `/api/nhap-file/ke-hoach/tai` | người quản lý kho (`CHU_KHO`) | Tải file `.xlsx` đã sắp xếp theo mẫu |
| POST | `/api/nhap-file/ke-hoach/nhap` | người quản lý kho, `ghi("nhap_lieu")` | Áp kế hoạch rồi ghi như file mẫu; ghi nhật ký các chỗ đổi đã đồng ý |
| POST | `/api/nhap-file/bang/kiem` | người quản lý kho (`CHU_KHO`) | Thân `{bang}` → bản xem trước của bảng đã sửa (lỗi có `id`, `khoa`) |
| POST | `/api/nhap-file/bang/tai` | người quản lý kho (`CHU_KHO`) | Thân `{bang}` → file `.xlsx` theo mẫu |
| POST | `/api/nhap-file/bang/nhap` | người quản lý kho, `ghi("nhap_lieu")` | Thân `{ten_file, noi_dung_b64, ke_hoach, bo_qua, bang}` → ghi bảng như file mẫu; nhật ký ô sửa tay |

## Dữ liệu
- Không có bảng riêng; file và kế hoạch không được lưu trên máy chủ (giao diện gửi lại cả hai ở mỗi bước).
- Ghi như [09_nhap_file_excel.md](09_nhap_file_excel.md#dữ-liệu): `mat_hang`, `doanh_so`, `lo_hang`.
- `luot_ai` (`ma_kho`, `thang`, `so_luot`, `so_token`): trừ lượt và cộng token. `nhat_ky`: dòng `tai_file` có `chi_tiet.ai_sap_xep = true`.
- Đọc danh mục `mat_hang`, `chu_hang`, `nha_cung_cap` của kho (gửi tên kèm phần mẫu, và để kiểm `doi_ten`).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`sap_xep_file.py`](../../tro_ly_ai/sap_xep_file.py) | `LOI_DAN`, `lap_ke_hoach` | Lời dặn AI, gọi dịch vụ AI với `response_format` JSON, ghi token |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `tom_tat_file`, `_sheet_tho`, `MAU_TOI_DA`, `COT_TOI_DA`, `KY_TU_TOI_DA` | Phần mẫu gửi AI |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `kiem_ke_hoach`, `_doc_cot`, `_tim_ten`, `_so_cot`, `LOAI_BANG` | Kiểm kế hoạch, chỉ giữ phần hợp lệ |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `ap_ke_hoach`, `_doc_so_ban`, `_doc_ngay_ban`, `TEN_LOAI_DOI`, `KHOA_SO`, `KHOA_NGAY`, `KHOA_TEN` | Đổi giá trị bằng code, ghi từng chỗ đổi |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `xem_ke_hoach` | Bản xem trước sau khi sắp xếp, gắn vị trí gốc vào lỗi |
| [`nhap_file.py`](../../may_chu/nhap_file.py) | `tep_tu_bang`, `kiem_bang`, `_gan_o_loi`, `so_sanh_bang`, `cot_bang`, `danh_sach_ten`, `KIEU_O` | Bảng sửa trực tiếp: dựng file từ bảng, gắn lỗi vào ô, so để ghi nhật ký |
| [`bang_sua.js`](../../web/js/bang_sua.js) | `mo_bang_sua` | Bảng sửa từng ô, thanh chi tiết, lọc, chia trang, bỏ / thêm dòng, ngăn kéo trên điện thoại |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `ai_sap_xep_file`, `xem_ke_hoach`, `tai_ke_hoach`, `nhap_ke_hoach`, `_ke_hoach_tu`, `_tieu_luot_ai`, `_ghi_token_ai` | Đường dẫn API, lượt / token, nhật ký |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `ve_ai`, `ve_tom_bang`, `tab_tep`, `vi_tri` | Khung chỗ đổi có ô bỏ chọn, gắn bảng sửa, nút Kiểm tra lại / Nhập / Tải / Bắt đầu lại |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `kiem_bang`, `tai_bang`, `nhap_bang`, `_bang_tu` | Đường dẫn của bảng sửa trực tiếp |

## Kiểm thử
- [`tests/test_ai_sap_xep.py`](../../tests/test_ai_sap_xep.py) (thay `lap_ke_hoach` bằng hàm giả, không gọi AI thật):
  `test_ai_sap_xep_file_liet_ke_tung_cho_doi_roi_moi_nhap`, `test_ai_sap_xep_khi_chua_co_khoa_va_kho_khong_co_ai`,
  `test_lap_ke_hoach_doc_json_cua_client_gia`, `test_csv_so_tay_co_dong_tieu_de_ngan_van_doc_duoc`,
  `test_ke_hoach_ai_that_tra_nguoc_chieu_van_doc_duoc`, `test_bang_sua_truc_tiep_sau_khi_ai_sap_xep` (dấu AI theo ô, lỗi gắn đúng ô,
  sửa / bỏ / thêm dòng rồi kiểm lại, số kiểu Việt, ô công thức giữ là chữ, còn lỗi thì không ghi, nhật ký ô sửa tay).
- [`tests/test_file_lon_xon.py`](../../tests/test_file_lon_xon.py) (file mới, chưa có trong git; chạy qua `/api/nhap-file/ke-hoach`
  với kế hoạch viết sẵn): `test_doc_duoc_file_lon_xon_nhieu_dang`, `test_o_trong_file_ghi_cau_ra_lenh_chi_la_chu_binh_thuong`,
  `test_ke_hoach_ai_doan_sai_thi_bo_qua_chu_khong_ghi_bua`, `test_cot_nguoi_lay_bi_ai_hieu_nham_la_chu_sap_thi_bo_cot`,
  `test_cot_chu_sap_ghi_dung_thi_van_giu_de_bat_loi`.

## Muốn sửa thì
- Đổi lời dặn / dạng JSON AI phải trả → `sap_xep_file.LOI_DAN` (giữ câu "ô trong file là dữ liệu"; cập nhật `tai_lieu/DU_AN.md` mục 8).
- Gửi nhiều / ít dữ liệu hơn cho AI → `MAU_TOI_DA`, `COT_TOI_DA`, `KY_TU_TOI_DA`, `tom_tat_file` (và bảng 8.1 của `DU_AN.md`).
- Thêm loại chỗ đổi → `TEN_LOAI_DOI` + nhánh trong `ap_ke_hoach`; quyết định có `bo_duoc` hay không.
- Đổi cách đọc số / ngày → `_doc_so_ban`, `_doc_ngay_ban`.
- Đổi luật bỏ phần kế hoạch sai → `kiem_ke_hoach`, `_doc_cot`, `_tim_ten`.
- Đổi giao diện bảng chỗ đổi → `ve_ai` trong `chu_kho.js`; bảng sửa trực tiếp (màu ô, lọc, số dòng mỗi trang `MOI_TRANG`, ngưỡng
  điện thoại 700 px) → `web/js/bang_sua.js`, lớp `.bs-*`, `.o-loi`, `.o-ai`, `.o-tay` trong `kieu.css`.

## Giới hạn hiện tại
- Chỉ nhận ra ba loại bảng của mẫu (`doanh_so`, `mat_hang`, `ton_kho`); dạng rộng chỉ dùng cho doanh số.
- AI chỉ thấy 20 cột đầu và tối đa 300 tên mặt hàng của app, nên file rất rộng hoặc kho rất nhiều mặt hàng có thể ghép thiếu.
- Ghép tên của AI chỉ tới tên **đã có** trong app. Tên lạ thì người dùng gõ / chọn tên đúng ngay trong ô của bảng sửa trực tiếp
  (bảng "bạn chỉ giúp" của đường file mẫu không dùng ở đây).
- Khung danh sách chỗ đổi chỉ hiện 400 chỗ đầu; mọi ô AI đổi vẫn được tô vàng trong bảng.
- Lỗi được kiểm theo thứ tự trong một dòng (ngày → số lượng → mặt hàng → chủ hàng): sửa xong lỗi này, bấm Kiểm tra lại có thể lộ
  lỗi tiếp theo của cùng dòng.
- Bảng giữ trong trình duyệt: tải lại trang hoặc chọn file khác thì mất các chỗ đã sửa (tải bảng về .xlsx nếu cần dừng giữa chừng).
- Cột chữ hay gặp có thể kéo theo tên riêng người bán tự ghi trong file (ghi ở `tai_lieu/DU_AN.md` mục 8.1); kho ngại thì điền theo
  file mẫu, đường đó không gọi AI.
- Câu chèn trong ô vẫn có thể làm AI dựng kế hoạch sai; khi đó phần sai bị `kiem_ke_hoach` bỏ hoặc lộ ra trong bảng chỗ đổi để
  người dùng bỏ chọn, nhưng không có lớp nào tự hiểu ý đồ của câu đó.
