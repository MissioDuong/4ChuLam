# Đơn hàng và mua kèm

> **Ai dùng:** người quản lý kho (chủ kho) · **Gói cần:** tính năng `don_hang` (Dùng thử, Nâng cao, Doanh nghiệp; gói Cơ bản không có) · **Màn hình:** `#/don` (Đơn hàng); nút "Gộp thành đơn nháp" ở `#/khuyen-nghi`; khối "Hàng đang về" ở `#/kho`

## Tính năng này làm gì
Gom các mặt hàng app gợi ý nên đặt thành **đơn nháp, mỗi nhà cung cấp một đơn**, để người quản lý kho xem, sửa số rồi mới đặt.
Nhà cung cấp nào đã có chuyến hàng thì app kéo thêm các mặt hàng **sắp** tới lúc phải đặt của chính nhà cung cấp đó ("mua kèm"),
đỡ một lần đặt và một lần giao. Hàng đã đặt được tính là "đang về" cho tới khi kho ghi đã nhận; ngày đặt và ngày về của mỗi
đơn được dùng để app tự học **số ngày hàng về** của từng nhà cung cấp.

## Cách dùng
1. Ở **Khuyến nghị đặt hàng** (`#/khuyen-nghi`) bấm **Gộp thành đơn nháp theo nhà cung cấp →**. App chuyển sang màn hình Đơn hàng.
   Muốn thêm từng mặt hàng: bấm nút **Thêm … vào đơn nháp** trên thẻ mặt hàng (nút xử lý `dat_ngay`, xem [01_tong_quan_va_khuyen_nghi.md](01_tong_quan_va_khuyen_nghi.md)).
2. Ở **Đơn hàng** (`#/don`), mỗi đơn nháp là một thẻ theo nhà cung cấp. Dòng hàng của kho và dòng chưa gửi chủ sạp sửa số được
   trong ô; bấm **Lưu số lượng đã sửa** (nhập 0 để bỏ dòng). Dòng có nhãn "mua kèm" là dòng đi nhờ chuyến.
3. Hàng của chủ sạp phải được chủ sạp đồng ý trước (xem [06_chu_sap_duyet_don.md](06_chu_sap_duyet_don.md)).
4. Bấm **Đặt n dòng đã duyệt**: giao diện lưu số trong ô rồi đặt. Dòng chưa được duyệt ở lại thành đơn nháp mới; dòng chủ sạp
   không đặt bị bỏ. Bấm **Bỏ đơn nháp** để xoá cả đơn nháp.
5. Đơn đã đặt hiện ở mục **Đang về**: **Chép tin nhắn gửi Zalo**, **✦ AI soạn tin** (gói có AI), **Chép liên kết cho nhà cung cấp**,
   **Xem như nhà cung cấp ↗** (xem [08_cong_nha_cung_cap.md](08_cong_nha_cung_cap.md)). Đơn quá ngày giao hiện nhãn đỏ "Trễ hẹn".
6. Khi hàng về: chọn **Hàng về ngày** (từ ngày đặt tới hôm nay) rồi bấm **Đã nhận đủ hàng**. Hàng vào tồn kho thành lô mới.
   Hoặc bấm nút **Ghi đã nhận hàng** trên thẻ mặt hàng khi đơn tới hẹn (ghi ngày về là hôm nay). Bấm **Huỷ đơn** nếu không giao nữa.
7. Mục **Lịch sử** (thu gọn) liệt kê đơn đã về / đã huỷ và số ngày từ đặt tới về: đây là nguồn số đo "số ngày hàng về".

## Cách hoạt động

```mermaid
stateDiagram-v2
  [*] --> nhap: tao_don_nhap (gộp theo nhà cung cấp) / them_vao_don_nhap
  nhap --> nhap: sua_don, gui_duyet, chủ sạp trả lời / kho ghi thay
  nhap --> da_dat: dat_don (dòng kho + dòng đồng ý; dòng chưa trả lời sang đơn nháp mới)
  da_dat --> ncc_xac_nhan: ncc_xac_nhan (liên kết, báo ngày giao)
  ncc_xac_nhan --> ncc_xac_nhan: nhà cung cấp đổi ngày giao
  da_dat --> da_ve: nhan_don
  ncc_xac_nhan --> da_ve: nhan_don (tạo lô, ghi ngày về)
  nhap --> [*]: huy_don (xoá đơn nháp)
  da_dat --> huy: huy_don
  ncc_xac_nhan --> huy: huy_don
```

Tên trạng thái hiển thị lấy từ `dich_vu.TEN_TRANG_THAI_DON`. `DON_DANG_VE = ("da_dat", "ncc_xac_nhan")` là các đơn được tính là hàng đang về.

**Gộp đơn nháp** (`dich_vu.tao_don_nhap`):
1. Giữ lại các dòng đã gửi chủ sạp (`duyet` thuộc `DA_GUI_DUYET`) trong các đơn nháp hiện có, để quyết định của chủ sạp không mất.
2. Với mỗi mặt hàng trong `tong_quan` có dữ liệu, `nen_dat` và có nhà cung cấp: tạo dòng với `so_luong = so_luong_dat`, `don_gia = gia_von`,
   `dat_muon_nhat`, `ly_do` (câu "vì sao"), `duyet = "kho"` nếu là hàng của chủ kho (`goi_dich_vu.ma_chu_hang_cua_chu_kho`), ngược lại `"chua_gui"`.
3. **Mua kèm**: chỉ với nhà cung cấp đã có dòng ở bước 1–2, thêm mặt hàng có `nen_mua_kem` và `so_luong_mua_kem > 0`, đánh dấu `mua_kem: True`,
   `ly_do` bắt đầu bằng "Mua kèm chuyến này: …".
4. Xoá MỌI đơn nháp cũ rồi tạo lại, mỗi nhà cung cấp một đơn. Trả về số đơn nháp.

**Ngưỡng mua kèm** (`khuyen_nghi.tinh`, theo can-order của phần nghiên cứu `nhieu_mat_hang.HE_SO_CAN_ORDER = 0.5`):
- `T* = round(Q / nhu cầu dự báo trung bình 30 ngày đầu)` (số ngày một lượt hàng Q bán hết).
- `muc_mua_kem = ROP + tổng nhu cầu dự báo từ ngày L tới ngày L + ceil(0.5 × T*)`.
- `nen_mua_kem = (chưa nen_dat) và (hàng khả dụng ≤ muc_mua_kem)`.
- `so_luong_mua_kem = max(quy cách, làm tròn xuống theo quy cách (nhu cầu L + T* ngày + SS − hàng khả dụng))`, không quá `Q`.

**Hàng đang về** (`dich_vu._boi_canh`): mỗi dòng của đơn `da_dat` / `ncc_xac_nhan` thành cặp (số ngày còn tới `ngay_giao_du_kien`, số lượng),
truyền vào `khuyen_nghi.tinh`; hàng khả dụng = tồn kho + hàng đang về − giữ chỗ. Vì vậy đặt xong, mặt hàng thường không còn "nên đặt".

**Đặt đơn** (`dich_vu.dat_don`): ngày giao dự kiến = hôm nay + `max(1, round(lead_time_ncc(...)["tb"]))`; sinh `ma_lien_ket = secrets.token_urlsafe(16)`.

**Số ngày hàng về** (`dich_vu.lead_time_ncc` → `khuyen_nghi.uoc_luong_lead_time`): lấy `(ngay_ve − ngay_dat)` của các đơn `da_ve` của nhà cung cấp.
- Chưa có lần giao nào: dùng `lead_time_ngay`, `do_lech_lead_time` khai ở nhà cung cấp (`nguon = "mac_dinh"`).
- Dưới `LAN_GIAO_TOI_THIEU = 5` lần: trung bình co về mặc định `(5 × mặc định + tổng các lần) / (5 + n)`, độ lệch giữ mặc định (`"co_ve_mac_dinh"`).
- Từ 5 lần: trung bình đo được, độ lệch trộn `sqrt((5 × dl_md² + (n − 1) × phương sai) / (5 + n − 1))` (`"so_do"`).
Kết quả hiện trong trang chi tiết mặt hàng (`lead_time` của `dich_vu.chi_tiet`), xem [03_mat_hang_va_trang_chi_tiet.md](03_mat_hang_va_trang_chi_tiet.md).

**Nhận hàng** (`dich_vu.nhan_don`): mỗi dòng thành một lô `lo_hang` với `ngay_nhap = ngày về`, `han_su_dung = ngày về + han_dung_ngay` của mặt hàng
(xem [04_ton_kho_lo_va_han_dung.md](04_ton_kho_lo_va_han_dung.md)); đơn sang `da_ve`. Hàm trả về các dòng KHÔNG nhập kho được vì mặt hàng
không còn trong danh mục (chỉ gặp ở dữ liệu cũ; nay mặt hàng còn trong đơn chưa xong thì không xoá được): API trả tên các dòng đó ở
`khong_nhap`, giao diện báo đỏ "Chưa nhập kho được: …" (`xu_ly.js` `bao_khong_nhap`) và nhật ký của kho ghi kèm.

**Giữ đơn khỏi mồ côi**: mặt hàng còn nằm trong đơn nháp / đơn đang về thì chưa xoá được (`dich_vu.xoa_mat_hang`,
[03](03_mat_hang_va_trang_chi_tiet.md)); nhà cung cấp còn đơn nháp / đơn đang về cũng vậy (`xoa_nha_cung_cap`, dùng chung `_don_chua_xong`).

## Quy tắc và ràng buộc
- Mọi đường dẫn ghi đơn đi qua `ghi("don_hang")`: gói hết hạn hoặc thiếu tính năng → 403 `{"loi", "can_nang_cap": true}`. Giao diện ẩn
  màn hình bằng `co("don_hang")` (cột thứ 5 của `MENU`) và các nút xử lý cần đơn hàng (`CAN_GOI_DON` trong `xu_ly.js`).
- Gộp lại đơn nháp tính lại từ đầu các dòng chưa gửi chủ sạp: số kho đã sửa trên dòng `kho` / `chua_gui` bị thay bằng số gợi ý mới.
- `sua_don`: số âm hoặc không phải số → `LoiNhap`; dòng đã gửi chủ sạp không đổi số được ("… đã gửi chủ sạp duyệt nên kho không sửa số được;
  chủ sạp sửa khi trả lời."), nhưng bỏ cả dòng (0) thì được. Bỏ hết dòng thì đơn nháp bị xoá. Số kho tự sửa phải chia hết cho quy cách
  ("… nhập theo kiện 10 gói: hãy nhập số chia hết cho 10 (vd. 430).") và không quá `SO_LUONG_TOI_DA`; dòng không đổi số thì không kiểm.
- Mặt hàng còn nằm trong đơn nháp / đơn đang về thì chưa đổi được chủ hàng hay nhà cung cấp (`luu_mat_hang`): dòng đơn mang sẵn người
  duyệt và nằm trong đơn của nhà cung cấp cũ.
- `them_vao_don_nhap`: "'…' đã có trong đơn nháp. Xem ở màn hình Đơn hàng." nếu mặt hàng đã có; "Chưa có số lượng gợi ý cho '…'" nếu chưa có số.
- `dat_don` không còn dòng đặt được → "Chưa có dòng nào đặt được: hàng của chủ sạp cần chủ sạp đồng ý trước. …". Đặt hai lần → 400
  ("Đơn đang ở trạng thái '…' nên không làm được việc này.", từ `dich_vu._don`). Đơn nháp cũ mà nhà cung cấp đã bị xoá → 400 "Nhà cung
  cấp của đơn nháp này không còn trong danh mục. Hãy bỏ đơn nháp này rồi gộp lại đơn ở màn hình Khuyến nghị." (trước đây: lỗi 500).
- `nhan_don`: "Ngày hàng về phải từ ngày đặt đến hôm nay."; chỉ nhận đơn đang về.
- Xoá nhà cung cấp (400, không ghi nhật ký): "Không tìm thấy nhà cung cấp."; "Còn mặt hàng nhập từ nhà cung cấp này. Hãy đổi nhà cung cấp
  cho các mặt hàng đó trước."; "Nhà cung cấp này còn đơn nháp hoặc đơn đang về. Vào Đơn hàng để nhận hàng hoặc huỷ các đơn đó trước."
- `huy_don`: đơn nháp bị xoá hẳn; đơn đang về chuyển `huy` (vẫn còn trong lịch sử). Dòng đến từ yêu cầu của chủ sạp bị bỏ / huỷ thì yêu cầu
  quay lại "chờ kho trả lời" (`mo_lai_yeu_cau`, xem [07_yeu_cau_chu_sap.md](07_yeu_cau_chu_sap.md)).
- Mỗi thao tác ghi nhật ký (`tao_don_nhap`, `sua_don`, `dat_don`, `nhan_don`, `huy_don`) kèm các chủ hàng có hàng trong đơn; khi đặt / nhận / huỷ,
  mỗi chủ sạp nhận thông báo chỉ gồm dòng hàng của mình (`ung_dung._nk_don`). Nhật ký cũng vậy: kho đọc cả đơn, còn mỗi chủ sạp chỉ đọc câu
  riêng gồm dòng hàng của mình (`mo_ta_rieng`); phần chỉ kho cần biết (số dòng chủ sạp khác không đặt, dòng chưa nhập kho được) đi qua
  `chi_kho`. Xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md), [18_thong_bao.md](18_thong_bao.md).
- Kiểm tra cuối ngày báo đơn quá ngày giao chưa nhận (`don_tre`, xem [16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md)).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/don-hang` | chủ kho (`CHU_KHO`, không kiểm gói) | Danh sách đơn (`ds_don`), mỗi dòng thêm `duyet`, `ten_duyet`, `co_tai_khoan`; đơn có `tong_tien`, `tre_hen` |
| POST | `/api/don-hang/tao-nhap` | `ghi("don_hang")` | Gộp đơn nháp, trả `{so_don}` |
| POST | `/api/don-hang/them-dong` | `ghi("don_hang")` | Thêm một mặt hàng (`ma_mat_hang`) vào đơn nháp của nhà cung cấp |
| PUT | `/api/don-hang/{ma}` | `ghi("don_hang")` | Sửa số đơn nháp: `{"so_luong": {ma_mat_hang: số}}`, 0 = bỏ dòng |
| POST | `/api/don-hang/{ma}/dat` | `ghi("don_hang")` | Đặt đơn; trả `ngay_giao_du_kien`, `ma_lien_ket`, `so_dong_cho`, `dong_bo` |
| POST | `/api/don-hang/{ma}/nhan` | `ghi("don_hang")` | Ghi hàng về: `{"ngay_ve": "YYYY-MM-DD"}` (trống = hôm nay); trả `{ok, khong_nhap: [tên dòng chưa nhập kho được]}` |
| POST | `/api/don-hang/{ma}/huy` | `ghi("don_hang")` | Xoá đơn nháp / huỷ đơn đang về |
| POST | `/api/don-hang/{ma}/soan-tin` | `CHU_KHO`; AI chỉ khi gói có `ai` | Tin nhắn đặt hàng: câu mẫu `cong_cu_ai.tin_dat_hang_mau`, AI viết lại nếu có |

## Dữ liệu
- `don_hang`: `ma`, `ma_kho`, `ma_ncc`, `trang_thai`, `ngay_tao`, `ngay_dat`, `ngay_giao_du_kien`, `ngay_ve`, `ma_lien_ket`, `ghi_chu_ncc`, `dong[]`.
- Mỗi phần tử `dong`: `ma_mat_hang`, `ten`, `don_vi`, `so_luong`, `so_luong_de_xuat`, `don_gia`, `ma_chu_hang`, `ten_chu_hang`, `duyet`,
  `lan_truoc_khong_dat`, `dat_muon_nhat` (chuỗi ngày), `ly_do`, `mua_kem` (nếu có), `ma_yeu_cau` (nếu từ yêu cầu chủ sạp) và các trường duyệt ở 06.
- Đọc `nha_cung_cap` (`lead_time_ngay`, `do_lech_lead_time`), `mat_hang`; ghi `lo_hang` khi nhận hàng.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `tao_don_nhap`, `them_vao_don_nhap`, `sua_don`, `dat_don`, `nhan_don`, `huy_don`, `ds_don`, `_don`, `_don_chua_xong`, `xoa_nha_cung_cap` | Nghiệp vụ đơn hàng, chặn xoá thứ còn nằm trong đơn chưa xong |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `DON_DANG_VE`, `TEN_TRANG_THAI_DON`, `lead_time_ncc`, `_boi_canh` | Hàng đang về, số ngày hàng về |
| [`khuyen_nghi.py`](../../tinh_toan/khuyen_nghi.py) | `uoc_luong_lead_time`, `LAN_GIAO_TOI_THIEU`, `tinh` (`muc_mua_kem`, `nen_mua_kem`, `so_luong_mua_kem`) | Công thức |
| [`nhieu_mat_hang.py`](../../tinh_toan/nhieu_mat_hang.py) | `HE_SO_CAN_ORDER` | Hệ số mua kèm dùng chung với nghiên cứu |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `don_hang`, `tao_don_nhap`, `them_dong_don`, `sua_don`, `dat_don`, `nhan_don`, `huy_don`, `soan_tin`, `_nk_don`, `_bao_mo_lai` | Đường dẫn, nhật ký, thông báo |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `ve_don`, `tin_nhan`, `lien_ket_ncc`, `ve_khuyen_nghi` (nút `#gop`), khối "Hàng đang về" trong `ve_kho` | Giao diện |
| [`xu_ly.js`](../../web/js/xu_ly.js) | `CAN_GOI_DON`, `lam` (`dat_ngay`, `nhan_hang`, `mo_don`), `bao_khong_nhap` | Nút xử lý trên thẻ mặt hàng, câu báo dòng chưa nhập kho được |

## Kiểm thử
- `tests/test_may_chu.py`: `test_vong_doi_don_hang_va_cong_nha_cung_cap` (gộp, sửa, đặt, không đặt hai lần, hàng đang về, nhận hàng, thêm một số đo lead time),
  `test_khong_xoa_duoc_thu_con_nam_trong_don_chua_xong` (mặt hàng, nhà cung cấp), `test_du_lieu_cu_da_hong_khong_lam_sap_dat_don_va_nhan_don`.
- `tests/test_nhat_ky_kiem_tra.py`: `test_chu_sap_chi_doc_phan_cua_minh_trong_dong_nhat_ky_chung`.
- `tests/test_duyet_va_nhap_file.py`: `test_don_nhap_keo_theo_hang_sap_toi_muc_dat_cua_cung_nha_cung_cap` (mua kèm),
  `test_dong_chua_duyet_o_lai_dong_khong_dat_bi_bo_va_kho_ghi_thay`, `test_don_nhap_ghi_duoc_ra_file_json_va_van_nhan_duoc_hang`.
- `tests/test_khuyen_nghi.py`: `test_lead_time_it_lan_giao_thi_co_ve_mac_dinh`, `test_hang_dang_ve_va_giu_cho_tinh_vao_vi_the`.
- `tests/test_goi_dich_vu.py`: `test_goi_co_ban_bi_khoa_don_hang_va_ai`. Phần nghiên cứu: `tests/test_giai_doan_5.py::test_he_so_can_order_0_it_mua_kem_hon`.

## Muốn sửa thì
- Đổi cách gộp, dòng nào vào đơn nháp → `dich_vu.tao_don_nhap`.
- Đổi ngưỡng / số lượng mua kèm → `khuyen_nghi.tinh` (đổi `HE_SO_CAN_ORDER` thì chạy lại `python -m nghien_cuu.pipeline`, xem AGENTS.md bước 7).
- Đổi cách ước lượng số ngày hàng về → `khuyen_nghi.uoc_luong_lead_time`, `LAN_GIAO_TOI_THIEU`; nguồn số đo → `dich_vu.lead_time_ncc`.
- Đổi ngày giao dự kiến khi đặt → `dich_vu.dat_don`. Đổi cách tạo lô khi nhận → `dich_vu.nhan_don`.
- Đổi nút, bảng, câu trên màn hình → `ve_don` trong `chu_kho.js`; nhớ sửa hướng dẫn trong `huong_dan_noi_dung.js`.

## Giới hạn hiện tại
- "Đã nhận đủ hàng" tạo lô đúng bằng số đã đặt cho mọi dòng; không ghi nhận thiếu từng dòng. Thiếu thì sửa số lô sau ở Nhập liệu › Tồn kho theo lô.
- Hạn dùng của lô mới tính từ ngày về + `han_dung_ngay`, không nhập hạn in trên bao bì khi nhận.
- App không tự gửi đơn cho nhà cung cấp: kho chép tin nhắn / liên kết rồi gửi qua Zalo. Huỷ đơn cũng không tự báo nhà cung cấp.
- `GET /api/don-hang` chỉ kiểm vai trò, không kiểm gói; việc ẩn màn hình với gói Cơ bản do giao diện làm.
