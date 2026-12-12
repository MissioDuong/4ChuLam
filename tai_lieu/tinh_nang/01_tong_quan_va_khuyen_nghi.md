# Tổng quan kho và khuyến nghị nhập hàng

> **Ai dùng:** người quản lý kho (đủ màn hình), chủ sạp (chỉ hàng của mình, ở `#/hang-cua-toi`) · **Gói cần:** mọi gói (`khuyen_nghi`, `muc_yen_tam` có trong cả Cơ bản và Nâng cao); xem được cả khi gói đã hết hạn, lưu mức yên tâm thì cần gói còn hạn · **Màn hình:** `#/kho` (Tình trạng kho), `#/hang` (Tình trạng hàng), `#/khuyen-nghi` (Khuyến nghị đặt hàng), `#/mat-hang/<mã>` (mức yên tâm, xem [03](03_mat_hang_va_trang_chi_tiet.md))

## Tính năng này làm gì
Mỗi sáng app trả lời cho từng mặt hàng: còn bao nhiêu, có cần đặt không, đặt bao nhiêu và muộn nhất ngày nào. Mỗi mặt hàng hiện
thành một thẻ ba câu: **Tình trạng**, **Việc nên làm**, **Vì sao**, kèm cảnh báo (sổ thiếu ngày, hàng quá hạn, hàng có thể hết hạn).
Đầu màn hình có bốn con số tóm tắt cả kho: bao nhiêu mặt hàng nên đặt hôm nay, bao nhiêu mặt hàng đã hết hoặc dưới mức dự phòng,
tiền có thể mất vì hết hạn, tiền vốn đang nằm trong kho. Người dùng tự chọn "mức yên tâm không hết hàng" cho từng mặt hàng.

## Cách dùng
1. **Tình trạng kho** (`#/kho`, trang đầu của người quản lý kho): xem 4 con số, danh sách "Việc cần làm hôm nay" (mặt hàng đỏ, cam,
   hoặc có câu hết hạn), yêu cầu của chủ sạp, hàng đang về (gói có `don_hang`) và bản tin. Mỗi dòng có nút xử lý (xem
   [04](04_ton_kho_lo_va_han_dung.md)) và nút "Xem chi tiết và chọn mức yên tâm".
2. **Tình trạng hàng** (`#/hang`): bảng mọi mặt hàng, lọc theo màu và theo chủ hàng, quét mã vạch để mở một mặt hàng
   ([12](12_ma_vach.md)). Bấm một dòng để mở trang chi tiết.
3. **Khuyến nghị đặt hàng** (`#/khuyen-nghi`): hai nhóm "Nên đặt" và "Chưa cần đặt", mỗi mặt hàng một thẻ ba câu; tổng tiền hàng theo
   gợi ý; nút "Gộp thành đơn nháp theo nhà cung cấp" (gói có `don_hang`, xem [05](05_don_hang_va_mua_kem.md)).
4. **Chọn mức yên tâm**: ở trang chi tiết bấm thử 90 % / 95 % / 99 %, xem hàng dự phòng, mức báo đặt hàng, tiền giữ dự phòng mỗi năm
   và kết quả kiểm tra trên giả lập; bấm "Dùng mức … cho mặt hàng này" để lưu (chỉ người quản lý kho).

## Cách hoạt động
```mermaid
flowchart LR
  A["GET /api/tong-quan"] --> B["dich_vu._boi_canh<br/>NCC, số ngày hàng về, lô, đơn đang về, đơn nháp"]
  B --> C["mỗi mặt hàng: tinh_mat_hang"]
  C --> D["_du_bao → du_bao_ai.du_bao<br/>(nhớ theo nội dung sổ bán)"]
  D --> E["khuyen_nghi.tinh<br/>SS, ROP, Q*, ngày đặt muộn nhất"]
  E --> F["_loi_noi: 3 câu + rủi ro<br/>_viec_xu_ly: nút"]
  F --> G["KPI + sắp xếp đỏ → cam → xám → xanh"]
```

**Đầu vào mỗi mặt hàng** (`dich_vu._tham_so`): số ngày hàng về trung bình L và độ lệch σ_LT của nhà cung cấp (đo từ các đơn đã về,
`lead_time_ncc` → `khuyen_nghi.uoc_luong_lead_time`; dưới `LAN_GIAO_TOI_THIEU` = 5 lần giao thì trung bình co về số đã nhập, độ lệch
giữ số đã nhập), mức yên tâm `muc_phuc_vu`, tỷ lệ giữ hàng năm, giá vốn, chi phí mỗi lần đặt, hạn dùng, quy cách. Dự báo d̂ và phương sai
Var cho 150 ngày (`SO_NGAY_DU_BAO`), xem [02](02_du_bao_nhu_cau.md).

**Hàng dự phòng (SS) và mức báo đặt hàng (ROP)** (`an_toan`, `nguong_dat`; giải thích đầy đủ ở `tai_lieu/DU_AN.md` mục 3.1):
- Số ngày hàng về k = round(N(L, σ_LT)), không dưới 1 ngày, xác suất p_k (`phan_bo_lead_time`).
- Phần hụt dưới ROP lúc đặt U (chỉ xét mỗi ngày một lần): E[U] = E[X²] / 2E[X], E[U²] = E[X³] / 3E[X], X là nhu cầu một ngày.
- Với mỗi k, nhu cầu cần phủ U + D_(k−1) xấp xỉ log-chuẩn cùng kỳ vọng và phương sai.
- **ROP** = r sao cho Σ_k p_k · P(U + D_(k−1) > r) = 1 − CSL, tìm bằng chia đôi 60 vòng.
- μ_L = Σ_k p_k · E[U + D_(k−1)]; **SS = ROP − μ_L**; σ_L chỉ để hiển thị.
- Chi phí giữ dự phòng mỗi năm = SS × H, H = tỷ lệ giữ hàng năm × giá vốn.

**Có nên đặt**: hàng khả dụng I = tồn còn hạn + hàng đang về − hàng khách đặt giữ (`giu_cho`); `nen_dat` khi I ≤ ROP.
Lô đã quá hạn không tính vào tồn (`ton_qua_han` trả riêng). Phần của lô đang có sẽ hết hạn trước khi bán kịp theo dự báo (`ton_se_het_han`) cũng bị trừ khỏi hàng khả dụng: lô 100 còn 1 ngày hạn, bán 20 / ngày thì chỉ 20 là hàng thật.
Tổng lượng đặt (n × Q*) không vượt trần hạn dùng / trần ngân sách; khi bị cắt, `dat_bi_chan` = `han_dung` | `ngan_sach` và câu lý do nói rõ lượng này chưa đủ tới mức báo đặt hàng.

**Lượng đặt Q\*** (`luong_dat`): Q* = min(EOQ, trần hạn dùng, trần ngân sách), làm tròn **xuống** theo quy cách, tối thiểu một quy cách.
- EOQ = √(2·D·S / H), D = 365/30 × tổng d̂ của 30 ngày tới.
- Trần hạn dùng = lượng dự báo bán trong ⌈α × hạn dùng⌉ ngày, α mặc định `ALPHA_MAC_DINH` = 0,6 (khoảng `ALPHA_KHOANG` 0,5–0,85).
- Trần ngân sách = ngân sách mỗi lần đặt ÷ giá vốn (nếu có nhập).
- `rang_buoc` cho biết ràng buộc nào đang chặn (`eoq` / `han_dung` / `ngan_sach`).
- Số lượng đặt = n × Q*, n nhỏ nhất sao cho I + n·Q* > ROP.

**Ngày đặt muộn nhất**: `du_phong_ton` dự phóng tồn thực từng ngày nếu không đặt thêm (bán lô gần hết hạn trước, loại lô quá hạn,
cộng hàng đang về đúng ngày về). t_SS = ngày đầu tiên tồn ≤ SS; ngày đặt muộn nhất = hôm nay + max(0, t_SS − L).

**Các số phụ**: `so_ngay_du_ban` (ngày đầu tiên thiếu hàng trong dự phóng), `so_ngay_toi_muc_bao` (`loi.ngay_cham_diem_dat`),
`xac_suat_het_hang` nếu hôm nay không đặt = 1 − Φ((I − μ₁)/σ₁) với μ₁ = tổng d̂ của L + 1 ngày, σ₁² = tổng Var + (μ₁/(L+1))²·σ_LT²;
`ban_7_ngay` = khoảng d̂ ± 1,28·√Var trung bình 7 ngày; `luong_co_the_het_han`, `tien_co_the_mat` từ dự phóng.
Các trường mua kèm (`muc_mua_kem`, `nen_mua_kem`, `so_luong_mua_kem`) xem [05](05_don_hang_va_mua_kem.md).

**Màu** (`khuyen_nghi.tinh`): `do` khi tồn ≤ 0 hoặc tồn < SS mà không có hàng đang về; `cam` khi nên đặt; còn lại `xanh`.
Mặt hàng chưa có số bán và chưa có ước lượng: `xam`, `co_du_lieu: False`.

**Ba câu** (`dich_vu._loi_noi`): tình trạng ("Đã hết hàng…", "Chỉ còn … dưới mức hàng dự phòng…", "Còn đủ bán khoảng N ngày…");
việc ("Nên đặt X, đặt ngay hôm nay / đặt chậm nhất ngày dd/mm", "Chưa cần đặt. Dự kiến cần đặt khoảng ngày …"); lý do (sự kiện mùa vụ
trong 60 ngày tới hoặc mức bán mỗi ngày, số ngày hàng về, ràng buộc hạn dùng / ngân sách). Kèm `cau_rui_ro` (k = round(xác suất hết hàng × 20):
"trong 20 lần thì khoảng k lần…"), `cau_het_han`, `cau_du_bao`.

**KPI** (`dich_vu.tong_quan`): `so_mat_hang` (mọi mặt hàng), còn lại chỉ tính mặt hàng có dữ liệu: `gia_tri_ton`, `so_can_dat`,
`so_nguy_cap` (màu đỏ), `so_sap_het_han` (có lô còn ≤ max(3, 20 % hạn dùng) ngày), `tien_co_the_mat`, `tien_can_dat`.
Kèm `nganh` và `su_kien` (sự kiện trong 90 ngày tới).

**What-if và đo CSL trên giả lập** (`dich_vu.chi_tiet`): `what_if` tính SS / ROP cho `CSL_WHAT_IF` = (0,90; 0,95; 0,99); mỗi mức chạy
`do_muc_phuc_vu` 60 lần × khoảng 90 ngày: nhu cầu bốc ngẫu nhiên quanh dự báo, số ngày hàng về ngẫu nhiên, đặt đúng quy tắc của app;
trả `csl_thuc_te` (tỷ lệ chu kỳ nhập không hết hàng), `fill_rate`, `so_chu_ky`, `sai_so` (±95 % gần đúng). Dự báo được nối thêm mức
trung bình khi hạn dùng dài (`loi.can_them_ngay`). Phần này chỉ kiểm tra công thức, không phải số đo ở kho thật.

## Quy tắc và ràng buộc
- Chủ sạp gọi `/api/tong-quan` chỉ nhận mặt hàng có `ma_chu_hang` của mình (`_chi_cua_toi`); chi tiết hàng người khác trả 404.
  Nút xử lý chỉ vẽ cho người quản lý kho (`nut_xu_ly` trong `xu_ly.js`).
- Mọi đọc / ghi qua `PhamVi(kho, ma_kho)`; kho này không đọc được mặt hàng kho khác (404).
- Giao diện không tự tính: mọi con số và câu chữ đến từ API. Thuật ngữ ROP / SS / EOQ / CSL chỉ hiện trong mục "Xem chi tiết".
- Ngành minh hoạ (`minh_hoa: True`) hiện lời nhắc "gói cấu hình minh hoạ" trên màn hình.
- Số bán của hôm nay chưa vào dự báo: sổ bán chỉ đọc tới hết hôm qua (`chuoi_ban`), "hôm nay" là `dv.hom_nay()`.
- Lưu mức yên tâm đi qua `PUT /api/mat-hang/{ma}` nên phải nằm trong 0,5–0,999 (`LoiNhap` "Mức yên tâm không hết hàng phải từ 0.5 đến 0.999.").
- `do_muc_phuc_vu` trả `None` khi khung giả lập dưới 14 ngày; giao diện hiện "Chưa đo được".

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/tong-quan` | `XEM_KHO` (quản lý kho, chủ sạp); không kiểm gói | KPI, sự kiện, danh sách mặt hàng kèm 3 câu, `viec_xu_ly` |
| GET | `/api/mat-hang/{ma}/chi-tiet?csl=` | `XEM_KHO`; chủ sạp chỉ hàng của mình | Kết quả với CSL thử, `what_if`, `mo_phong`, dự báo, biểu đồ |
| PUT | `/api/mat-hang/{ma}` | `ghi()` (gói còn hạn) | Lưu `muc_phuc_vu` mới (và các thông số khác, xem [03](03_mat_hang_va_trang_chi_tiet.md)) |
| POST | `/api/don-hang/tao-nhap` | `ghi("don_hang")` | Gộp mặt hàng nên đặt thành đơn nháp ([05](05_don_hang_va_mua_kem.md)) |
| GET | `/api/ban-tin` | `CHU_KHO` | Bản tin trên `#/kho` ([11](11_tro_ly_ai.md)) |

## Dữ liệu
- Đọc: `mat_hang` (`muc_phuc_vu`, `gia_von`, `chi_phi_dat_hang`, `ty_le_giu_hang_nam`, `han_dung_ngay`, `quy_cach`, `alpha`, `ngan_sach`,
  `giu_cho`, `uoc_luong`, `ma_ncc`, `ma_chu_hang`), `doanh_so` (`chuoi`, `het_hang`), `lo_hang` (`so_luong`, `han_su_dung`),
  `don_hang` (`trang_thai` `da_dat` / `ncc_xac_nhan` → hàng đang về theo `ngay_giao_du_kien`; `da_ve` → đo số ngày hàng về; `nhap` → nút),
  `nha_cung_cap` (`lead_time_ngay`, `do_lech_lead_time`), `chu_hang`, `khach.nganh`, `tai_khoan` của chủ kho (phần hàng của kho).
- Ghi: không ghi gì khi xem. Bộ nhớ đệm dự báo `_NHO_DU_BAO` ở RAM.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`khuyen_nghi.py`](../../tinh_toan/khuyen_nghi.py) | `tinh`, `an_toan`, `nguong_dat`, `phan_bo_lead_time`, `luong_dat`, `du_phong_ton`, `what_if`, `do_muc_phuc_vu`, `chinh_sach`, `uoc_luong_lead_time`, `CSL_WHAT_IF`, `ALPHA_MAC_DINH` | Công thức SS / ROP / Q*, ngày đặt muộn nhất, giả lập CSL |
| [`loi.py`](../../tinh_toan/loi.py) | `ngay_cham_diem_dat`, `q_theo_ngay`, `can_them_ngay`, `mo_phong` | Dùng chung với phần nghiên cứu |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `tong_quan`, `tinh_mat_hang`, `_boi_canh`, `_tham_so`, `_loi_noi`, `_viec_xu_ly`, `chi_tiet`, `lead_time_ncc`, `SO_NGAY_DU_BAO` | Nối dữ liệu với lõi, viết câu chữ |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `tong_quan`, `chi_tiet`, `_chi_cua_toi`, `XEM_KHO` | Đường dẫn và quyền |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `ve_kho`, `ve_hang`, `ve_khuyen_nghi` | Ba màn hình của người quản lý kho |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_chu_hang` | Màn hình "Hàng của tôi" của chủ sạp |
| [`nen_tang.js`](../../web/js/nen_tang.js) | `the_ba_cau`, `the_viec`, `nhan_mau` | Thẻ ba câu, dòng việc cần làm |
| [`chi_tiet.js`](../../web/js/chi_tiet.js) | `ve_trang_mat_hang`, `cong_thuc` | Mức yên tâm, công thức với số thật |

## Kiểm thử
- `tests/test_khuyen_nghi.py`: `test_z_dung_va_ss_khong_giam_khi_csl_tang`, `test_hai_cach_tinh_rop_co_y_khac_nhau`,
  `test_phan_bo_lead_time_la_so_ngay_nguyen`, `test_rop_la_phan_vi_cua_nhu_cau_truoc_khi_hang_ve`, `test_csl_do_tren_gia_lap_dat_muc_tieu`,
  `test_dat_khi_cham_rop_va_n_nho_nhat`, `test_hang_dang_ve_va_giu_cho_tinh_vao_vi_the`, `test_luong_dat_bi_chan_boi_han_dung_ngan_sach_va_quy_cach`,
  `test_ngay_dat_muon_nhat_la_ngay_cham_ss_tru_lead_time`, `test_lo_sap_het_han_bi_loai_va_tinh_tien_mat`, `test_trang_thai_mau`,
  `test_lead_time_it_lan_giao_thi_co_ve_mac_dinh`, `test_do_muc_phuc_vu_tach_csl_va_fill_rate`.
- `tests/test_may_chu.py`: `test_tong_quan_ba_cau_va_kpi`, `test_chu_hang_chi_thay_hang_cua_minh`, `test_kho_nay_khong_doc_duoc_kho_khac`,
  `test_chi_tiet_what_if_va_mo_phong`, `test_hang_qua_han_khong_duoc_tinh_la_hang_ban_duoc`.

## Muốn sửa thì
- Đổi công thức SS / ROP / Q* / ngày đặt muộn nhất → `khuyen_nghi.tinh`, `an_toan`, `nguong_dat`, `luong_dat` (giữ `loi.chinh_sach` của
  nghiên cứu nguyên vẹn, xem `test_hai_cach_tinh_rop_co_y_khac_nhau`).
- Đổi các mức thử 90 / 95 / 99 % → `CSL_WHAT_IF`; số lần giả lập → `SO_LAN_MP` trong `dich_vu.chi_tiet`.
- Đổi câu chữ tình trạng / việc / lý do / rủi ro → `dich_vu._loi_noi`; màu → cuối `khuyen_nghi.tinh`.
- Thêm KPI → `dich_vu.tong_quan` rồi vẽ ở `ve_kho` (`chu_kho.js`) và `ve_chu_hang` (`cac_ben.js`).
- Đổi ngưỡng "sắp hết hạn" (20 % hạn dùng, ít nhất 3 ngày) → `tinh_mat_hang` và `lo_sap_het_han` (hai chỗ phải giống nhau).

## Giới hạn hiện tại
- CSL đo trên giả lập sinh nhu cầu từ chính dự báo, nên không phát hiện được dự báo sai có hệ thống; mức yên tâm thật phải đo trên số bán thật.
- `/api/tong-quan` và `?csl=` không kiểm tính năng `khuyen_nghi` / `muc_yen_tam` của gói (hiện cả hai gói bán đều có hai tính năng này).
- Tham số `csl` của `/chi-tiet` không được kiểm khoảng ở API (chỉ ô lưu mức yên tâm mới kiểm 0,5–0,999).
- Dự báo tính lại khi sổ bán đổi; bộ nhớ đệm `_NHO_DU_BAO` bị xoá hết khi vượt 500 mục, mỗi lần mở chi tiết vẫn chạy giả lập 3 mức × 60 lần.
- Số ngày hàng về chỉ học từ đơn đã nhận trong app (`don_hang` trạng thái `da_ve`); hàng nhập ngoài đơn (thêm lô tay) không được đo.
