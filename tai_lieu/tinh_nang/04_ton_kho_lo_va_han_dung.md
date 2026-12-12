# Tồn kho theo lô, số bán và hạn dùng

> **Ai dùng:** người quản lý kho (ghi, đếm lại, bấm nút xử lý); chủ sạp nhận thông báo và xem lô của mình ở trang chi tiết · **Gói cần:** tính năng `nhap_lieu` (có ở mọi gói) cho ghi số bán và lô; báo hàng sắp hết hạn chỉ cần gói còn hạn; các nút liên quan đơn hàng cần `don_hang` · **Màn hình:** `#/nhap` (thẻ "Hàng xuất / bán trong ngày", "Tồn kho theo lô"), nút xử lý trên `#/kho`, `#/hang`, `#/khuyen-nghi`, `#/mat-hang/<mã>`

## Tính năng này làm gì
Kho ghi mỗi ngày mỗi chủ sạp lấy ra bao nhiêu hàng (như phiếu xuất kho); app tự trừ tồn, lấy lô gần hết hạn trước. Tồn kho được giữ
theo từng lô có hạn dùng riêng, nên app biết lô nào sắp hết hạn để báo chủ sạp bán trước, và không coi hàng đã quá hạn là hàng còn
bán được. Khi số trong sổ lệch với hàng thật, kho đếm lại và sửa từng lô. Mỗi mặt hàng cần làm gì thì có nút bấm làm ngay (ghi số bán
còn thiếu, nhận hàng, đếm lại, thêm vào đơn nháp, báo hàng sắp hết hạn).

## Cách dùng
1. **Ghi số bán cuối ngày** (`#/nhap` → "Hàng xuất / bán trong ngày"): chọn ngày (không quá hôm nay), chọn phiếu của một chủ hàng hoặc
   tất cả, điền số đã xuất / bán, đánh dấu "Hôm đó hết hàng?" nếu có, tuỳ chọn tên người lấy hàng, giữ tick "Tự trừ tồn kho (lấy lô gần
   hết hạn trước)", bấm Lưu. Ô quét mã vạch: mỗi lần quét cộng 1 vào dòng đó ([12](12_ma_vach.md)). Ô để trống là chưa ghi, không phải 0.
2. **Thêm lô** (`#/nhap` → "Tồn kho theo lô"): chọn mặt hàng (hoặc quét mã), số lượng, hạn sử dụng (để trống thì tính từ hôm nay cộng hạn
   dùng của mặt hàng). Hàng nhận từ đơn ở màn hình Đơn hàng được tự thêm lô ([05](05_don_hang_va_mua_kem.md)).
3. **Đếm lại**: trong bảng "Các lô đang có" sửa số rồi bấm "Lưu số đếm lại" (0 = xoá lô); hoặc nút "Đếm lại tồn kho" / "Loại hàng quá hạn,
   đếm lại tồn" trên thẻ mặt hàng mở ngăn kéo: sửa từng lô, nút đổi thành "Loại bỏ lô" (có hỏi lại) khi nhập 0, thêm lô nếu sổ thiếu.
4. **Báo hàng sắp hết hạn**: nút "Báo chủ sạp bán trước hàng sắp hết hạn", nhập lời nhắn thêm (tuỳ chọn); chủ sạp nhận thông báo có liên
   kết tới trang chi tiết mặt hàng.
5. **Các nút xử lý khác**: "Ghi số bán N ngày còn thiếu" mở đúng ngày và phiếu chủ hàng; "Ghi đã nhận hàng…" hỏi xác nhận rồi nhập kho
   cả đơn với ngày hôm nay; "Thêm X vào đơn nháp", "Gửi chủ sạp duyệt", "Nhắc chủ sạp duyệt", "Đặt đơn nháp với nhà cung cấp"
   ([05](05_don_hang_va_mua_kem.md), [06](06_chu_sap_duyet_don.md)).

## Cách hoạt động
**Ghi số bán** (`dich_vu.ghi_so_ban`): với mỗi dòng có số, lưu `doanh_so.chuoi[ngày] = số`, cập nhật `het_hang`; nếu `tru_ton` thì trừ
**phần chênh lệch** so với số đã ghi trước đó cho cùng ngày (ghi lại 30 → 20 thì trả lại 10). Mỗi dòng đổi được trả về danh sách
`thay_doi` để `ung_dung.ghi_so_ban` ghi nhật ký `xuat_ban` (kèm `ton_truoc`, `nguoi_lay`) và gửi mỗi chủ sạp một thông báo cho phiếu của mình.

**Dấu vết trừ lô** (`doanh_so.tru[ngày]`, đọc bằng `_dau_vet`): mỗi lần trừ tồn, app ghi lại số bán ngày đó đã lấy ở lô nào bao nhiêu
(`[{ma, han_su_dung, ngay_nhap, so_luong}]`). Nhờ đó khi số bán bị sửa GIẢM, hàng về đúng chỗ và chỉ trả đúng phần đã thật sự trừ.
Dấu vết chỉ giữ `NGAY_NHO_TRU` = 45 ngày gần nhất (và ngày đang ghi). Ngày chưa có dấu vết (ghi trước khi có tính năng này, nhập từ file,
đã quá 45 ngày) được coi như đã trừ đủ số bán, không rõ lô.

**Trừ tồn FEFO** (`_tru_ton`, sửa TĂNG) và **trả tồn** (`_tra_ton`, sửa GIẢM):
```mermaid
flowchart LR
  A["chênh lệch > 0"] --> B["lo_cua: lô còn số lượng,<br/>xếp theo han_su_dung tăng dần"]
  B --> C{"lô đã quá hạn<br/>(han_su_dung ≤ hôm nay)?"}
  C -- có --> D["bỏ qua, giữ nguyên trong sổ"]
  C -- không --> E["lấy min(lô, còn phải trừ)<br/>sua_lo (0 → xoá lô)<br/>ghi vào dấu vết"]
  E --> F{"còn phải trừ?"}
  F -- có --> B
  F -- không --> G["xong"]
  H["chênh lệch < 0"] --> I["lượng trả = min(phần giảm,<br/>đã trừ thật − số bán mới)"]
  I --> J["đi ngược dấu vết:<br/>lô lấy sau cùng trả trước"]
  J --> K{"biết lô?"}
  K -- "có, lô còn" --> L["cộng lại vào đúng lô đó"]
  K -- "có, lô đã bị xoá vì bán hết" --> M["dựng lại lô với mã và hạn dùng cũ"]
  K -- "không rõ lô" --> N["lô CÒN HẠN gần hết hạn nhất;<br/>không có thì tạo lô mới<br/>(hạn = hôm nay + hạn dùng)"]
```
Bán vượt tồn còn hạn thì chỉ trừ được phần đang có, và dấu vết chỉ ghi phần đã trừ thật. Vì vậy gõ nhầm 140 khi kho còn 14 rồi sửa lại
14 thì không có gì để trả (trước đây: sinh ra tồn ảo). Hàng trả về không bao giờ bị cộng vào một lô quá hạn chỉ vì lô đó đứng đầu danh
sách (trước đây: hàng trả về thành hàng không bán được, hoặc mất hẳn khi không còn lô nào). Ghi với `tru_ton = false` không đổi lô và
không đổi dấu vết.

**Hàng quá hạn không phải hàng bán được**: lô có `han_su_dung` ≤ hôm nay
- không tính vào `ton_kho`, `gia_tri_ton`, hàng khả dụng (`dich_vu.tinh_mat_hang`, `khuyen_nghi.tinh` tách `ton_qua_han`);
- bị loại ngay ngày 0 trong `khuyen_nghi.du_phong_ton` (hai chỗ phải tính giống nhau);
- không bị `_tru_ton` trừ vào (trừ vào là app tự ghi nhận đã bán hàng hỏng);
- sinh cảnh báo "Có N … đã quá hạn dùng trong sổ tồn kho: hãy kiểm tra và loại ra." và nút `dem_lai` "Loại hàng quá hạn, đếm lại tồn".

**Sắp hết hạn**: lô còn 0 < số ngày ≤ max(3, 20 % hạn dùng) (`tinh_mat_hang`: `so_lo_sap_het_han`, `luong_sap_het_han`; KPI
`so_sap_het_han`). `luong_co_the_het_han` / `tien_co_the_mat` lấy từ dự phóng bán FEFO theo dự báo ([01](01_tong_quan_va_khuyen_nghi.md));
từ 0,5 đơn vị trở lên thì có câu `cau_het_han`. `lo_sap_het_han` (dùng cho nút báo) dùng đúng điều kiện đó: lô đã quá hạn không vào tin "nên bày bán trước".

**Ngày đã ghi**: ngày đánh dấu "hết hàng" là NaN trong chuỗi dự báo nhưng vẫn là ngày đã ghi. `chuoi_ban` gắn `y.attrs["ghi_cuoi"]`
(ngày cuối có trong sổ), `tinh_mat_hang` tính `so_ngay_chua_ghi` và nút "Ghi số bán N ngày còn thiếu" từ mốc đó.

**Nút xử lý** (`dich_vu._viec_xu_ly`, theo thứ tự quan trọng; giao diện chỉ vẽ nút và gọi API, `xu_ly.js` `lam`):

| `ma` | Khi nào | Giao diện làm gì |
|---|---|---|
| `ghi_so_ban` | sổ thiếu ≥ 2 ngày (`so_ngay_chua_ghi`, tính tới hôm qua) | mở `#/nhap/ban/<ngày>/<mã chủ hàng>` |
| `nhan_hang` | đơn đang về có `ngay_giao_du_kien` ≤ hôm nay (lấy đơn đầu tiên) | hỏi xác nhận, `POST /api/don-hang/{ma}/nhan` |
| `dem_lai` | có hàng quá hạn, hoặc màu đỏ, hoặc sổ thiếu ≥ 2 ngày | ngăn kéo `dem_lai` |
| `dat_ngay` / `gui_duyet` / `nhac_duyet` / `mo_don` | nên đặt, theo trạng thái dòng trong đơn nháp (chưa có / `chua_gui` / `cho_duyet` / `kho`, `dong_y`) | `POST /api/don-hang/them-dong`, `/api/don-hang/gui-duyet`, hoặc mở `#/don` |
| `mo_don` | hết hàng nhưng có hàng đang về (chưa tới hẹn) | mở `#/don` |
| `bao_het_han` | có lô sắp hết hạn hoặc lượng có thể hết hạn ≥ 0,5, và hàng không phải của chủ kho | hỏi lời nhắn, `POST /api/mat-hang/{ma}/bao-het-han` |

Nút cần gói `don_hang` (`CAN_GOI_DON`) bị ẩn khi gói không có. Số nút hiện: 1 ở bảng `#/hang`, 2 ở `#/kho`, 6 ở trang chi tiết, 4 ở `#/khuyen-nghi`.

## Quy tắc và ràng buộc
- Ghi số bán, thêm / sửa lô: `ghi("nhap_lieu")`; báo hết hạn: `ghi()`. Gói hết hạn → 403. Xem `/api/so-ban`, `/api/lo-hang`: chỉ `CHU_KHO`.
- Nút xử lý chỉ hiện với vai trò `chu_kho` (`nut_xu_ly`); API vẫn trả `viec_xu_ly` cho chủ sạp nhưng chủ sạp không có quyền gọi các đường dẫn đó.
- Câu lỗi (400): "Không ghi số bán cho ngày chưa tới.", "Số bán của '…' phải không nhỏ hơn 0.", "Cần chọn mặt hàng.",
  "Số lượng phải không nhỏ hơn 0.001.", "Hạn sử dụng '…' không hợp lệ. Dùng dạng năm-tháng-ngày…", "Không tìm thấy lô hàng.",
  "'…' không có lô còn hạn nào sắp hết hạn. Lô đã quá hạn thì loại ra ở Đếm lại tồn kho, không báo bán.", "'…' đã có trong đơn nháp. Xem ở màn hình Đơn hàng."
- Đánh dấu hết hàng làm ngày đó thành thiếu dữ liệu trong dự báo ([02](02_du_bao_nhu_cau.md)).
- Mọi thao tác ghi nhật ký: `xuat_ban`, `nhap_lo`, `sua_lo` (chi tiết cũ / mới), `bao_het_han` ([17](17_nhat_ky_giao_dich.md)); chủ sạp
  được báo: "Kho đã ghi xuất / bán hàng của bạn ngày …", "Hàng của bạn đã nhập kho", "Kiểm kho hàng của bạn", "Hàng sắp hết hạn: …"
  ([18](18_thong_bao.md)). Chủ sạp chỉ nhận dòng hàng của mình.
- Nhập file theo mẫu ghi tồn kho như số đếm lại, doanh số nối vào sổ ([09](09_nhap_file_excel.md)).
- **Chặn gõ nhầm** (rà cuối V1.4): một ô số lượng (số bán một ngày, một lô, một dòng đơn, yêu cầu của chủ sạp) không quá
  `SO_LUONG_TOI_DA` = 1.000.000 · thêm lô bằng tay không nhận hạn sử dụng đã qua hoặc xa hơn 10 năm ("Hạn sử dụng … đã qua …");
  file Tồn kho vẫn nhận lô quá hạn (là số đếm lại, có cảnh báo) nhưng không nhận hạn xa hơn 10 năm hay ngày nhập chưa tới ·
  sổ bán ghi tay có trừ tồn chỉ nhận ngày trong `NGAY_GHI_LUI` = 180 ngày (số bán cũ hơn: nhập file, hoặc bỏ tick "Tự trừ tồn kho").
- Ghi nhiều hơn tồn còn hạn: vẫn ghi (tồn về 0), `POST /api/so-ban` trả `vuot_ton` = [{ten, don_vi, ban, ton}] và giao diện báo đỏ ngay;
  thẻ đề xuất ghi số bán của trợ lý AI có cảnh báo cùng nội dung. Kiểm tra cuối ngày vẫn báo admin như trước.
- "Còn đủ bán N ngày": phần đã ghi bán HÔM NAY được trừ khỏi nhu cầu còn lại của hôm nay (`khuyen_nghi.tinh(da_ban_hom_nay=…)`,
  lấy từ `chuoi_ban` → `y.attrs["ban_hom_nay"]`), nên ghi số bán buổi tối không làm số ngày tụt thêm một ngày.
- Báo chủ sạp hàng sắp hết hạn: mỗi mặt hàng một lần mỗi ngày ("Hôm nay đã báo chủ sạp … rồi").

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/so-ban?ngay=` | `CHU_KHO` | Mọi mặt hàng (xếp theo chủ hàng) với số đã ghi ngày đó, `het_hang`, `ton_kho` |
| POST | `/api/so-ban` | `ghi("nhap_lieu")` | `{ngay, dong:[{ma, so_luong, het_hang}], tru_ton, nguoi_lay}` → `{so_dong}` |
| GET | `/api/lo-hang` | `CHU_KHO` | Các lô còn số lượng, kèm `ten`, `don_vi`, `con_ngay` |
| POST | `/api/lo-hang` | `ghi("nhap_lieu")` | Thêm lô `{ma_mat_hang, so_luong, han_su_dung?}` |
| PUT | `/api/lo-hang/{ma}` | `ghi("nhap_lieu")` | Sửa số lượng (≤ 0 thì xoá lô) |
| POST | `/api/mat-hang/{ma}/bao-het-han` | `ghi()` | Báo chủ sạp các lô sắp hết hạn `{loi_nhan?}` → `{so_lo}` |
| POST | `/api/don-hang/them-dong` | `ghi("don_hang")` | Nút "Thêm vào đơn nháp" `{ma_mat_hang}` |
| POST | `/api/don-hang/{ma}/nhan` | `ghi("don_hang")` | Nút "Ghi đã nhận hàng" |

## Dữ liệu
- `lo_hang`: `ma` (`lo-…`), `ma_mat_hang`, `so_luong`, `han_su_dung`, `ngay_nhap`, `ma_kho`.
- `doanh_so`: `ma_mat_hang`, `chuoi` ({"YYYY-MM-DD": số}), `het_hang` ([ngày]), `tru` ({"YYYY-MM-DD": [{`ma` lô, `han_su_dung`,
  `ngay_nhap`, `so_luong`}]}: dấu vết trừ lô, chỉ 45 ngày gần nhất; sổ cũ chưa có trường này vẫn đọc được).
- Đọc thêm: `mat_hang` (`han_dung_ngay`, `don_vi`, `ma_chu_hang`), `don_hang` (đơn đang về, đơn nháp), `tai_khoan` của chủ kho.
- Ghi thêm: `nhat_ky`, `thong_bao` (qua `nhat_ky.ghi`, `thong_bao.gui_chu_hang`).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `ghi_so_ban`, `so_ban_ngay`, `_tru_ton`, `_tra_ton`, `_dau_vet`, `NGAY_NHO_TRU`, `lo_cua`, `them_lo`, `sua_lo`, `lo_sap_het_han`, `_viec_xu_ly`, `tinh_mat_hang`, `chuoi_ban`, `them_vao_don_nhap` | Sổ bán, lô, FEFO, trả tồn theo dấu vết, nút xử lý |
| [`khuyen_nghi.py`](../../tinh_toan/khuyen_nghi.py) | `tinh` (`ton_kho`, `ton_qua_han`), `du_phong_ton` | Loại hàng quá hạn khỏi vị thế, dự phóng hết hạn |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `so_ban`, `ghi_so_ban`, `lo_hang`, `them_lo`, `sua_lo`, `bao_het_han`, `them_dong_don` | Đường dẫn, nhật ký, thông báo |
| [`xu_ly.js`](../../web/js/xu_ly.js) | `nut_xu_ly`, `gan_xu_ly`, `lam`, `dem_lai`, `CAN_GOI_DON` | Vẽ nút, ngăn kéo đếm lại |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `ve_nhap`, `tab_ban`, `tab_ton`, `TAB_NHAP` | Màn hình Nhập liệu |

## Kiểm thử
- `tests/test_may_chu.py`: `test_ghi_so_ban_tru_ton_theo_chenh_lech`, `test_hang_qua_han_khong_duoc_tinh_la_hang_ban_duoc`,
  `test_sua_so_ban_giam_thi_hang_ve_dung_lo` (không cộng vào lô quá hạn, dựng lại lô đã bán hết, gõ nhầm số lớn không sinh tồn ảo, ngày
  chưa có dấu vết, ghi không trừ tồn, bỏ dấu vết cũ), `test_gop_mat_hang_giu_dau_vet_tru_lo`,
  `test_ngay_danh_dau_het_hang_la_ngay_da_ghi`, `test_lo_qua_han_khong_bao_ban_truoc_va_khong_tinh_hao_hut`.
- `tests/test_duyet_va_nhap_file.py`: `test_viec_xu_ly_theo_nguyen_nhan_canh_bao` (thứ tự nút, thêm vào đơn nháp, báo hết hạn, nhận hàng),
  `test_don_nhap_ghi_duoc_ra_file_json_va_van_nhan_duoc_hang`.
- `tests/test_khuyen_nghi.py`: `test_lo_sap_het_han_bi_loai_va_tinh_tien_mat`.
- `tests/test_nhat_ky_kiem_tra.py`: `test_ghi_xuat_ban_vao_nhat_ky_va_chu_hang_chi_thay_hang_minh`, `test_nhat_ky_kiem_kho_va_nha_cung_cap`,
  `test_thong_bao_rieng_tung_vai_tro_va_mau_theo_nguon`.

## Muốn sửa thì
- Đổi thứ tự lấy lô khi trừ tồn → `dich_vu._tru_ton` (giữ đồng bộ với `khuyen_nghi.du_phong_ton`).
- Đổi nơi hàng trở về khi sửa giảm số bán → `dich_vu._tra_ton`; đổi số ngày nhớ dấu vết → `NGAY_NHO_TRU`. Chỗ nào khác ghi thẳng `doanh_so`
  (gộp mặt hàng, nhập file) phải giữ trường `tru` qua `_so_ban_ghi`.
- Đổi ngưỡng "sắp hết hạn" → `tinh_mat_hang` và `lo_sap_het_han` (cùng công thức max(3, 0,2 × hạn dùng)).
- Thêm loại nút xử lý → `dich_vu._viec_xu_ly` (dữ liệu nút) + `lam` trong `xu_ly.js` (gọi API); nút mới cần gói `don_hang` thì thêm vào `CAN_GOI_DON`.
- Đổi câu cảnh báo quá hạn / thiếu số bán → `canh_bao` trong `tinh_mat_hang`.
- Đổi nội dung thông báo cho chủ sạp → các đường dẫn tương ứng trong `ung_dung.py`.

## Giới hạn hiện tại
- Bán vượt tồn còn hạn: app báo ngay sau khi lưu, nhưng phần dư không ghi nhận ở đâu (kho cần đếm lại).
- Sửa giảm số bán của ngày chưa có dấu vết trừ lô (ghi từ bản cũ, nhập từ file, quá 45 ngày): app không biết lô gốc nên trả về lô còn hạn
  gần hết hạn nhất, không có thì tạo lô mới với hạn tính từ hôm nay; hạn dùng của phần hàng đó có thể lệch với thực tế.
- Đếm lại một lô (sửa số, loại bỏ lô) không đổi dấu vết: sau khi đã đếm lại mà còn sửa giảm số bán cũ thì app vẫn trả hàng về lô theo dấu
  vết. Số đếm lại đã đúng thực tế thì bỏ tick "Tự trừ tồn kho" khi sửa số bán.
- Danh sách `/api/lo-hang` liệt kê cả lô đã quá hạn (có nhãn "quá hạn"). Cột "Tồn còn hạn" ở màn hình ghi số bán (`so_ban_ngay`) chỉ tính
  hàng còn hạn, lô quá hạn hiện riêng (`qua_han`).
- Ở thẻ "Tồn kho theo lô", nhập 0 rồi "Lưu số đếm lại" xoá lô ngay, không hỏi lại như ngăn kéo đếm lại.
- `sua_lo` với số ≤ 0 không báo lỗi khi mã lô không tồn tại.
- Không có hàm ghi nhận hàng hỏng / huỷ riêng: hàng quá hạn được loại bằng cách đếm lại (sửa lô về 0).
