# Mặt hàng và trang chi tiết mặt hàng

> **Ai dùng:** người quản lý kho (thêm / sửa / xoá / gộp, xem chi tiết), chủ sạp (chỉ xem chi tiết hàng của mình) · **Gói cần:** mọi gói còn hạn để ghi; gói Cơ bản tối đa 150 mặt hàng và 5 chủ hàng gửi · **Màn hình:** `#/nhap` thẻ "Mặt hàng" (danh mục), `#/mat-hang/<mã>` (trang chi tiết, không có trong menu)

## Tính năng này làm gì
Người quản lý kho khai báo từng mặt hàng: tên, đơn vị, hàng của chủ sạp nào, nhập từ nhà cung cấp nào, giá vốn, hạn dùng, quy cách,
mã vạch, và các thông số nâng cao (đã có sẵn giá trị mặc định của ngành). Mặt hàng mới chưa có số bán thì nhập ước lượng bán mỗi ngày
để app tính được ngay. Trang chi tiết cho thấy vì sao app gợi ý như vậy: ba câu trả lời, rủi ro nói bằng lời, chọn mức yên tâm,
biểu đồ đã bán và dự báo, tồn kho dự kiến, công thức với số thật, các lô đang có. Hai tên gõ cho cùng một thứ thì gộp lại được.

## Cách dùng
1. **Thêm**: `#/nhap` → thẻ "Mặt hàng" → "+ Thêm mặt hàng" (cần có ít nhất một chủ hàng và một nhà cung cấp trước). Điền "Thông tin cơ
   bản", tuỳ chọn "Chưa có số bán? Nhập ước lượng bán mỗi ngày" (ít nhất / thường / nhiều nhất), mở "Thông số nâng cao" nếu cần
   (chi phí mỗi lần đặt, tỷ lệ giữ hàng mỗi năm, mức yên tâm, hệ số hạn dùng, ngân sách mỗi lần đặt, hàng khách đã đặt giữ). Lưu.
   - Mỗi ô có dấu `*` đỏ nếu bắt buộc, dòng chữ nhỏ nói khoảng hợp lệ ("Từ 1 đến 100.000.000."), ô giá hiện số đã tách nghìn
     ("= 120.000 đ"); bấm **?** cạnh tên ô để mở giải thích và ví dụ.
   - App kiểm từng ô khi rời ô (viền đỏ + câu lỗi ngay dưới ô) và kiểm lại tất cả khi bấm Lưu; lỗi từ máy chủ cũng gắn đúng ô.
   - **Cảnh báo** (không chặn): giá bán thấp hơn giá vốn, tên gần giống mặt hàng đã có, đơn vị "thùng" mà quy cách > 1… App hiện khung cam
     "Kiểm tra lại trước khi lưu" với nút "Sửa ô này" từng dòng và nút "Đúng rồi, vẫn lưu".
2. **Sửa / xoá**: bấm "Sửa" trên dòng mặt hàng; nút "Xoá mặt hàng" hỏi xác nhận ("cùng toàn bộ số bán và tồn kho… Không khôi phục được").
   Mặt hàng tự tạo khi tải file doanh số có nhãn "cần sửa thông số".
3. **Gộp hai mặt hàng trùng**: nhờ trợ lý AI ("gộp … vào …"); AI trả thẻ đề xuất có bảng Cũ → Mới, người dùng bấm Xác nhận
   ([11](11_tro_ly_ai.md)). Không có nút gộp riêng trên giao diện.
4. **Trang chi tiết**: bấm một dòng ở `#/hang`, nút "Xem chi tiết và chọn mức yên tâm" ở `#/kho` / `#/khuyen-nghi`, hoặc "Xem chi tiết"
   ở `#/hang-cua-toi` của chủ sạp; quét mã vạch ở `#/hang` cũng mở trang này. Trên trang:
   - đầu trang: tên, chủ hàng, nhà cung cấp, tóm tắt sổ bán ("Sổ bán: N ngày · từ → đến · đã bán tổng cộng …");
   - thẻ ba câu + nút xử lý ([04](04_ton_kho_lo_va_han_dung.md)), rủi ro bằng lời, chọn mức yên tâm ([01](01_tong_quan_va_khuyen_nghi.md));
   - "Đã bán và dự báo" với nút khoảng xem **60 ngày / 1 năm / Tất cả**; "Tồn kho dự kiến nếu không đặt thêm" với hai đường mức báo
     đặt hàng và hàng dự phòng;
   - mục "Xem chi tiết": công thức với số của mặt hàng, bảng WAPE ([02](02_du_bao_nhu_cau.md)), mức yên tâm đo trên mô phỏng, số ngày
     hàng về của nhà cung cấp, các lô và hàng đang về, "Nhờ AI giải thích bằng lời" (gói có `ai`).

## Cách hoạt động
- **Một bộ luật cho mọi đường vào** (`dich_vu.LUAT_MAT_HANG`): mỗi trường có `nhan`, `bat_buoc`, khoảng (`thap`/`cao` hoặc `ky_tu`),
  `nguyen`, `goi_y` (câu ngắn dưới ô), `giai_thich`, `vi_du`, `nang_cao`. Form, file Excel mẫu (bảng điều kiện + chú thích tiêu đề cột,
  [09](09_nhap_file_excel.md)) và thẻ đề xuất AI ([11](11_tro_ly_ai.md)) đều lấy từ đây; `/api/danh-muc` gửi bộ luật cho giao diện.
- **Lỗi chặn** (`_mat_hang_hop_le`, ném `LoiNhap(cau, truong)` → 400 `{loi, truong}`): khi sửa, trường không gửi lên lấy từ bản cũ; khi thêm,
  trường thiếu lấy mặc định của ngành. Tên / đơn vị: gộp khoảng trắng, đủ độ dài, phải có chữ, không bắt đầu bằng `= + @` (chặn công thức
  Excel). Số: đúng khoảng, số nguyên ở hạn dùng / quy cách. Giá vốn bắt buộc (1 đ – 100 triệu, `GIA_TOI_DA`). Ước lượng bán: đủ 3 số, theo thứ
  tự, "nhiều nhất" > 0. Ngân sách mỗi lần đặt phải đủ mua 1 kiện (giá vốn × quy cách). Tên trùng (bỏ dấu, gộp khoảng trắng) bị chặn cả khi
  thêm lẫn khi đổi tên. Sửa mặt hàng thì đặt `can_bo_sung = False`.
- **Cảnh báo cần xác nhận** (`canh_bao_mat_hang(pv, gt, cu)`): tên gần giống mặt hàng đã có (difflib ≥ 0,85 hoặc chứa nhau), giá vốn dưới
  500 đ, chưa có giá bán, giá bán dưới giá vốn hoặc gấp hơn 5 lần, đơn vị kiện (thùng, lốc…) mà quy cách > 1, hạn dùng không dài hơn số
  ngày hàng về, 1 kiện bán không hết trước hạn, "nhiều nhất" gấp hơn 10 lần "thường", mã EAN sai số kiểm tra. Khi sửa chỉ xét ô vừa đổi
  (và ô liên quan). Còn cảnh báo mà chưa có `xac_nhan_canh_bao: true` thì `luu_mat_hang` ném `CanXacNhan` → 400
  `{loi, truong, can_xac_nhan: true, canh_bao: [{truong, cau}]}`; giao diện gửi lại kèm `xac_nhan_canh_bao`. Nhập file, dữ liệu mẫu và mặt hàng
  tự tạo khi tải doanh số gọi `bo_qua_canh_bao=True` (file đã hiện cảnh báo ở bản xem trước).
- **Mặt hàng cũ trái luật mới**: `/api/danh-muc` trả `loi_luat` (`{mã: câu}`, `loi_luat_mat_hang`); bảng mặt hàng gắn nhãn "cần sửa thông số".
- **Giới hạn gói** (`goi_dich_vu.kiem_them_mat_hang`, chạy trước `luu_mat_hang` ở POST và PUT): thêm mới khi đã đủ `toi_da_mat_hang`
  (Cơ bản 150) bị chặn; đưa hàng của một chủ hàng MỚI vào kho khi đã đủ `toi_da_chu_hang` (Cơ bản 5; Dùng thử và Nâng cao 20) bị chặn.
  Chủ hàng đang có hàng và phần hàng của chính chủ kho không bị tính (`chu_hang_dang_gui`, `ma_chu_hang_cua_chu_kho`). Chi tiết gói:
  [14](14_goi_dich_vu_va_thanh_toan.md).
- **Xoá** (`xoa_mat_hang`): xoá bản ghi `mat_hang`, sổ bán `doanh_so` và mọi `lo_hang` của mặt hàng. Mặt hàng còn nằm trong đơn nháp
  hoặc đơn đang về (`_don_chua_xong`) thì chưa xoá được: xoá rồi thì dòng đó vẫn được đặt, và hàng về không có mặt hàng nào để nhập kho.
  Câu lỗi chỉ đúng việc phải làm trước: dòng kho còn sửa được → sửa số về 0; dòng đã gửi chủ sạp → bỏ đơn nháp; đơn đang về → nhận hoặc huỷ.
- **Gộp** (`gop_mat_hang`, `ma_giu` ← `ma_bo`): sổ bán cộng theo từng ngày, ngày hết hàng hợp lại, dấu vết trừ lô (`tru`,
  [04](04_ton_kho_lo_va_han_dung.md)) của hai sổ nối lại theo ngày; các lô chuyển sang mặt hàng giữ lại;
  mọi đơn hàng có dòng của mặt hàng bỏ được đổi sang mặt hàng giữ (hai dòng cùng mặt hàng thì cộng số lượng); mã vạch của mặt hàng bỏ
  chuyển sang nếu mặt hàng giữ chưa có; xoá `doanh_so` và `mat_hang` của mặt hàng bỏ. Trả `{giu, bo, so_ngay_ban, so_lo}`.
- **Chi tiết** (`dich_vu.chi_tiet`): tính như tổng quan cho một mặt hàng (có thể với `csl` thử), cộng `what_if`, `mo_phong`, `du_bao`,
  `bieu_do` (`lich_su` tối đa `NGAY_BIEU_DO` = 1095 ngày cuối; `du_bao` 30 ngày có khoảng d ± 1,28·√Var; `ton` từ hôm nay tới vài ngày sau khi
  hết hàng, 10–45 ngày, `_so_ngay_ve`), `so_ban` (`so_ngay`, `tu`, `den`, `tong` của cả sổ), `lead_time`, `lo` (kèm `con_ngay`), `dang_ve`,
  `tham_so`. Mặt hàng chưa có dữ liệu chỉ trả `ket_qua` + `mat_hang`, trang chỉ vẽ đầu trang và thẻ ba câu.
- **Khoảng xem biểu đồ**: máy chủ gửi cả đoạn sổ bán một lần; `chi_tiet.js` cắt tại chỗ theo `KHOANG` (`ve_bd`), không gọi lại máy chủ, và
  ghi "Đang xem N ngày cuối trong M ngày của sổ bán". Chọn mức yên tâm khác thì gọi lại `/chi-tiet?csl=`.
- **Biểu đồ** (`bieu_do.js`): SVG vẽ tay, không thư viện ngoài. `bieu_do_ban` (đã bán xám, dự báo xanh, dải dao động, vạch "hôm nay"),
  `bieu_do_ton` (tồn dự kiến, đường nét đứt mức báo đặt hàng và hàng dự phòng).

## Quy tắc và ràng buộc
- Ghi (thêm / sửa / xoá / gộp) chỉ người quản lý kho, qua `ghi()`: gói hết hạn → 403 với câu "Gói … đã hết hạn ngày …: bạn vẫn xem được số
  liệu nhưng chưa ghi thêm được…". Vượt giới hạn gói → `LoiGoi`, 403 kèm `can_nang_cap: true`.
- Chủ sạp mở chi tiết hàng người khác, hoặc kho mở mặt hàng kho khác: 404 "Không tìm thấy mặt hàng.". Sửa mặt hàng kho khác: 400.
  Chủ sạp không thấy nút lưu mức yên tâm (`duoc_sua` chỉ đúng với vai trò `chu_kho`).
- Đổi chủ hàng / nhà cung cấp của mặt hàng còn trong đơn nháp hoặc đơn đang về: 400 "… đang nằm trong đơn nháp hoặc đơn đang về. Bỏ dòng đó
  khỏi đơn nháp (hoặc nhận hàng xong) rồi mới đổi…". Giữ chỗ nhiều hơn hàng đang có + đang về: cảnh báo phải xác nhận (`canh_bao_mat_hang`).
  `uoc_luong` sai dạng (không phải 3 số) trả 400, không còn lỗi máy chủ.
- Câu lỗi nhập (400, hiện nguyên văn, kèm `truong` để giao diện tô đỏ đúng ô), ví dụ: "Tên mặt hàng cần từ 2 đến 80 ký tự (đang có 1).",
  "Giá vốn (đ) phải từ 1 đến 100.000.000.", "Hạn dùng (ngày) phải là số nguyên (không có phần lẻ).", "Ước lượng bán mỗi ngày phải theo
  thứ tự: ít nhất ≤ thường ≤ nhiều nhất.", "Ngân sách … chưa đủ mua 1 kiện …", "Đã có mặt hàng tên '…'."; mã vạch sai / trùng: [12](12_ma_vach.md).
- Ngưỡng và câu chữ của luật chỉ sửa ở `LUAT_MAT_HANG` / `canh_bao_mat_hang`; giao diện không tự đặt khoảng.
- Gộp: "Chọn hai mặt hàng khác nhau để gộp.", "Hai mặt hàng thuộc hai chủ hàng khác nhau nên không gộp được." Gộp không hoàn tác được.
- Xoá (400, không ghi nhật ký): "Không tìm thấy mặt hàng." (mã không có); "'…' đang nằm trong đơn hàng chưa xong. Trước khi xoá, vào Đơn
  hàng: sửa số lượng dòng này trong đơn nháp về 0 rồi bấm Lưu số lượng đã sửa." / "…: bỏ đơn nháp có dòng này (dòng đã gửi chủ sạp duyệt nên
  không bỏ riêng được)." / "…: nhận hàng hoặc huỷ đơn đang về." Xoá chủ hàng, nhà cung cấp cũng chặn theo cùng nguyên tắc "còn thứ trỏ tới
  thì chưa xoá": xem [13](13_tai_khoan_va_phe_duyet.md) và [05](05_don_hang_va_mua_kem.md).
- Ngân sách để trống hoặc 0 nghĩa là không giới hạn (`None`).
- Mọi thao tác ghi vào nhật ký: `them_mat_hang`, `sua_mat_hang`, `xoa_mat_hang`, `gop_mat_hang` ([17](17_nhat_ky_giao_dich.md)).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/danh-muc` | `CHU_KHO` | Mặt hàng, chủ hàng, nhà cung cấp (kèm số ngày hàng về đo được), mặc định và thông tin ngành |
| POST | `/api/mat-hang` | `ghi()` + `kiem_them_mat_hang` | Thêm mặt hàng, trả `{ma}` |
| PUT | `/api/mat-hang/{ma}` | `ghi()` + `kiem_them_mat_hang` | Sửa (gửi một phần trường cũng được, vd. chỉ `muc_phuc_vu`) |
| DELETE | `/api/mat-hang/{ma}` | `ghi()` | Xoá mặt hàng, sổ bán, lô; 400 nếu mã không có hoặc mặt hàng còn trong đơn nháp / đơn đang về |
| POST | `/api/mat-hang/{ma}/gop` | `ghi()` | Gộp `ma_bo` (trong body) vào `{ma}` |
| GET | `/api/mat-hang/{ma}/chi-tiet?csl=` | `XEM_KHO` | Dữ liệu trang chi tiết |
| POST | `/api/ai/giai-thich` | `dung("ai")` | Nút "Giải thích khuyến nghị này" ([11](11_tro_ly_ai.md)) |

## Dữ liệu
- `mat_hang`: `ma` (`mh-…`), `ten`, `don_vi`, `ma_chu_hang`, `ma_ncc`, `gia_von`, `gia_ban`, `han_dung_ngay`, `chi_phi_dat_hang`,
  `ty_le_giu_hang_nam`, `muc_phuc_vu`, `quy_cach`, `alpha`, `ngan_sach`, `giu_cho`, `ma_vach`, `uoc_luong`, `can_bo_sung`,
  `tu_choi_gan_nhat` (ghi bởi luồng chủ sạp duyệt, [06](06_chu_sap_duyet_don.md)), `ma_kho` (do `PhamVi` gắn).
- `doanh_so` (`chuoi`, `het_hang`, `tru`), `lo_hang` (`ma_mat_hang`), `don_hang.dong[].ma_mat_hang`: bị đổi khi gộp / xoá như mô tả ở trên.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `LUAT_MAT_HANG`, `GIA_TOI_DA`, `DON_VI_GOI_Y`, `_mat_hang_hop_le`, `canh_bao_mat_hang`, `loi_luat_mat_hang`, `CanXacNhan`, `LoiNhap(cau, truong)` | Luật nhập: lỗi chặn, cảnh báo, mặt hàng cũ trái luật |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `luu_mat_hang`, `xoa_mat_hang`, `_don_chua_xong`, `gop_mat_hang`, `chi_tiet`, `NGAY_BIEU_DO`, `_so_ngay_ve`, `_so` | Nghiệp vụ (kể cả chặn xoá khi còn đơn chưa xong), dữ liệu trang chi tiết |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `kiem_them_mat_hang`, `chu_hang_dang_gui`, `GOI` (`toi_da_mat_hang`, `toi_da_chu_hang`) | Giới hạn theo gói |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `_crud`, `gop_mat_hang`, `chi_tiet`, `danh_muc` | Đường dẫn, nhật ký |
| [`cong_cu_ai.py`](../../may_chu/cong_cu_ai.py) | `de_xuat_gop_mat_hang`, `de_xuat_sua_mat_hang`, `de_xuat_them_mat_hang` | Thẻ đề xuất của trợ lý |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `tab_mat_hang` | Bảng mặt hàng, nhãn "cần sửa thông số" |
| [`form_mat_hang.js`](../../web/js/form_mat_hang.js) | `mo_form_mat_hang` | Biểu mẫu thêm / sửa: ô theo luật, nút ?, kiểm khi rời ô, khung cảnh báo |
| [`chi_tiet.js`](../../web/js/chi_tiet.js) | `ve_trang_mat_hang`, `gan_chi_tiet`, `KHOANG`, `cong_thuc`, `NGUON_LT` | Trang chi tiết |
| [`bieu_do.js`](../../web/js/bieu_do.js) | `bieu_do_ban`, `bieu_do_ton` | Biểu đồ SVG |
| [`ung_dung.js`](../../web/js/ung_dung.js) | `TRANG_AN` | Đăng ký trang ẩn `mat-hang` cho kho và chủ sạp |

## Kiểm thử
- `tests/test_may_chu.py`: `test_mat_hang_kiem_tra_va_bao_loi_tieng_viet`, `test_chi_tiet_what_if_va_mo_phong` (kể cả `so_ban` khớp
  `bieu_do.lich_su`), `test_chu_hang_chi_thay_hang_cua_minh`, `test_kho_nay_khong_doc_duoc_kho_khac`,
  `test_khong_xoa_duoc_thu_con_nam_trong_don_chua_xong` (ba câu chặn xoá, mã không có, không ghi nhật ký rỗng),
  `test_gop_mat_hang_giu_dau_vet_tru_lo`.
- `tests/test_luat_mat_hang.py`: từng lỗi chặn gắn đúng ô, từng cảnh báo phải xác nhận mới lưu, sửa chỉ hỏi ô vừa đổi, chặn đổi tên trùng,
  `loi_luat`, nhập file báo lỗi đúng ô + cảnh báo không chặn, file mẫu có bảng điều kiện, thẻ AI hiện cảnh báo.
- `tests/test_ai_sap_xep.py`: `test_gop_mat_hang_trung_ten`, `test_ai_de_xuat_sua_du_lieu_co_bang_cu_moi`.
- `tests/test_goi_dich_vu.py`: `test_gioi_han_150_mat_hang_goi_co_ban`, `test_gioi_han_chu_hang_dang_gui_va_chu_hang_thoi_vu`,
  `test_het_han_chi_xem_nhung_van_mua_goi_duoc` (gói hết hạn: `ghi()` chặn, xem tổng quan vẫn được).

## Muốn sửa thì
- Thêm trường cho mặt hàng → một mục trong `LUAT_MAT_HANG`, kiểm + lưu ở `_mat_hang_hop_le`, ô trong `form_mat_hang.js`, cột Excel
  (`nhap_file.COT`) nếu cần, và nếu lõi cần thì `_tham_so`.
- Đổi ngưỡng / câu giải thích → `LUAT_MAT_HANG`; thêm cảnh báo → `canh_bao_mat_hang` (trả `{truong, cau}`).
- Đổi giới hạn số mặt hàng / chủ hàng → `goi_dich_vu.GOI`.
- Đổi khoảng xem biểu đồ → `KHOANG` trong `chi_tiet.js` (và `NGAY_BIEU_DO` nếu muốn xem dài hơn 3 năm).
- Đổi bố cục trang chi tiết → `ve_trang_mat_hang`; đổi biểu đồ → `bieu_do.js`.
- Đổi cách gộp → `dich_vu.gop_mat_hang` (và câu "Cũ → Mới" trong `de_xuat_gop_mat_hang`).

## Giới hạn hiện tại
- Xoá mặt hàng chỉ bị chặn bởi đơn nháp và đơn đang về. Đơn đã về / đã huỷ (lịch sử) và yêu cầu chủ sạp còn trỏ tới mặt hàng đó được giữ
  nguyên (kho bấm "Nhận đặt" yêu cầu như vậy thì được báo "Mặt hàng trong yêu cầu không còn trong kho."); gộp cũng không đổi `yeu_cau_chu_hang`.
- Dòng đơn nháp đã gửi chủ sạp duyệt không bỏ riêng được ở màn hình Đơn hàng (API `PUT /api/don-hang/{ma}` với số 0 thì bỏ được), nên muốn
  xoá mặt hàng đang chờ chủ sạp duyệt phải bỏ cả đơn nháp hoặc đợi đơn xong.
- Cảnh báo "tên gần giống" so chuỗi ký tự, không hiểu nghĩa (vd. "Kẹo me" và "Me kẹo" không bị báo).
- Nút "Tất cả" chỉ thấy tối đa 1095 ngày cuối (`NGAY_BIEU_DO`) dù dòng "Sổ bán" tóm tắt cả sổ.
- Gộp chỉ làm được qua thẻ đề xuất của trợ lý AI, nên kho không có gói `ai` thì chưa có đường gộp trên giao diện.
- Mỗi lần mở trang chi tiết chạy lại giả lập ba mức yên tâm (`do_muc_phuc_vu`), có thể mất vài giây với mặt hàng hạn dùng dài.
