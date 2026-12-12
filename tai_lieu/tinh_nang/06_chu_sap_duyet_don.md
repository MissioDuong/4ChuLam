# Chủ sạp duyệt đơn nhập hàng

> **Ai dùng:** người quản lý kho (gửi duyệt, nhắc, ghi thay) và chủ sạp / chủ hàng (trả lời) · **Gói cần:** phía kho cần `don_hang`; phía chủ sạp không kiểm gói · **Màn hình:** `#/don` (kho), `#/hang-cua-toi` (chủ sạp)

## Tính năng này làm gì
Hàng của chủ sạp nào thì **chủ sạp đó quyết định** có nhập hay không. App đề xuất số lượng, kho gửi đề xuất cho từng chủ sạp; chủ sạp
bấm **Đồng ý** (sửa số nếu muốn) hoặc **Không đặt** (kèm lý do). Kho chỉ đặt được hàng của chính kho và các dòng chủ sạp đã đồng ý.
Chủ sạp chưa có tài khoản thì kho gọi điện hỏi rồi **ghi thay**.

## Cách dùng
**Người quản lý kho** (`#/don`):
1. Gộp đơn nháp (xem [05_don_hang_va_mua_kem.md](05_don_hang_va_mua_kem.md)). Dòng hàng của chủ sạp có nhãn "Chưa gửi chủ sạp"; sửa số trước nếu cần.
2. Bấm **Gửi chủ sạp duyệt (n dòng)**. Nếu có chủ sạp chưa có tài khoản, app báo tên để gọi điện.
3. Dòng chờ quá ngày đặt chậm nhất hiện khung đỏ ở đầu. Bấm **Nhắc chủ sạp chưa trả lời (n dòng)** để gửi lại chuông.
4. Chủ sạp trả lời qua điện thoại: bấm **Ghi thay: đồng ý** (hỏi số lượng) hoặc **Ghi thay: không đặt** (hỏi lý do) trên dòng đó.
5. Bấm **Đặt n dòng đã duyệt**. Dòng chưa trả lời ở lại đơn nháp; dòng "Chủ sạp không đặt" (gạch ngang) bị bỏ.

Nút **Gửi chủ sạp duyệt** / **Nhắc chủ sạp duyệt** cũng có trên thẻ mặt hàng cần đặt (`_viec_xu_ly`: `gui_duyet`, `nhac_duyet`).

**Chủ sạp** (`#/hang-cua-toi`, chuông "Kho đề nghị nhập thêm hàng của bạn, chờ bạn duyệt" mở thẳng tới đây):
1. Khối **Kho đề xuất nhập hàng · chờ bạn duyệt** ở đầu trang: mỗi dòng một thẻ, có số kho đề xuất, ngày đặt chậm nhất, lý do,
   nhà cung cấp và nhãn "mua kèm chuyến này" nếu có.
2. Chỉnh số bằng nút − / +, thanh kéo, hoặc nút nhanh **Ít nhất**, **Kho đề xuất**, **Tối đa bán kịp hạn**. App hiện ước tính tiền
   và cảnh báo khi số quá ít (dễ hết hàng), quá nhiều (dễ hết hạn), không chia hết quy cách, hoặc bằng 0.
3. Bấm **Đồng ý với số này** (đã đồng ý thì nút thành **Lưu số mới**) hoặc ghi lý do rồi bấm **Không đặt**.
   Đổi ý được tới khi kho đặt hàng. Thẻ mặt hàng có nút **Trả lời đề xuất nhập …** cuộn tới đúng đề xuất.

## Cách hoạt động

```mermaid
stateDiagram-v2
  [*] --> kho: hàng của chủ kho
  [*] --> chua_gui: hàng của chủ sạp (tao_don_nhap, them_vao_don_nhap)
  chua_gui --> cho_duyet: gui_duyet
  cho_duyet --> dong_y: chủ sạp đồng ý / kho ghi thay
  cho_duyet --> khong_dat: chủ sạp không đặt / kho ghi thay
  dong_y --> khong_dat: đổi ý trước khi đặt
  khong_dat --> dong_y: đổi ý trước khi đặt
  kho --> da_dat: dat_don
  dong_y --> da_dat: dat_don
  khong_dat --> bo: dat_don bỏ dòng
  chua_gui --> nhap_moi: dat_don, sang đơn nháp mới
  cho_duyet --> nhap_moi: dat_don, sang đơn nháp mới
```

Trạng thái `duyet` của mỗi dòng đơn nháp (`dich_vu.TEN_DUYET`):

| Mã | Tên hiển thị | Ý nghĩa |
|---|---|---|
| `kho` | Hàng của kho | Hàng của chủ kho, không cần duyệt. Dòng không có `duyet` (đơn tạo trước V1.3) cũng coi là `kho` (`duyet_cua`). |
| `chua_gui` | Chưa gửi chủ sạp | App đề xuất, kho đang xem / sửa |
| `cho_duyet` | Chờ chủ sạp duyệt | Đã gửi, chờ trả lời |
| `dong_y` | Chủ sạp đồng ý | Đặt được (số có thể đã được chủ sạp sửa) |
| `khong_dat` | Chủ sạp không đặt | Bị bỏ khi kho đặt đơn |

`DA_GUI_DUYET = ("cho_duyet", "dong_y", "khong_dat")`: các dòng này được giữ nguyên khi gộp lại đơn nháp và kho không đổi số được.

- **Gửi duyệt** (`dich_vu.gui_duyet`): mọi dòng `chua_gui` trong các đơn nháp → `cho_duyet` + `ngay_gui_duyet`; trả về `{mã chủ hàng: [dòng]}`.
  `nhac=True` chỉ lấy các dòng `cho_duyet` để nhắc lại, không đổi gì. Đường dẫn gửi một thông báo cho từng chủ sạp (liên kết `#/hang-cua-toi`)
  và trả `chua_co_tai_khoan` (chủ sạp chưa có tài khoản chủ hàng trong kho).
- **Đề xuất cho chủ sạp** (`dich_vu.de_xuat_cho_chu_hang`): các dòng trong đơn nháp có `ma_chu_hang` của mình và `duyet` thuộc `DA_GUI_DUYET`,
  kèm `ten_ncc`, `ten_duyet`, `tre` (đã tới `dat_muon_nhat`) và `muc` để chỉnh số. Xếp dòng chờ trả lời trước, rồi theo ngày đặt chậm nhất.
- **Khoảng chỉnh số** (`dich_vu._khoang_so_luong`, tính ở máy chủ): `buoc` = quy cách đóng gói; `toi_thieu` = lượng ít nhất để hàng khả dụng
  vượt mức báo đặt hàng, làm tròn lên theo quy cách; `tran_han_dung` = lượng bán kịp trước hạn dùng, làm tròn xuống;
  `toi_da = max(quy cách, làm tròn lên (max(2 × đề xuất, 1,25 × trần hạn dùng, 1,5 × tối thiểu)))`. Mặt hàng chưa có dữ liệu: chỉ có `buoc`, `toi_da`.
- **Trả lời** (`dich_vu.quyet_dinh_dong`): `dong_y` ghi `so_luong` (trống = giữ số hiện tại; số tự nhập, kể cả khi kho
  ghi thay, phải ≤ `toi_da` của `_khoang_so_luong` và chia hết cho `buoc`, sai thì `LoiNhap` nêu mức cho phép) và xoá `tu_choi_gan_nhat` của mặt hàng;
  `khong_dat` ghi `ly_do_chu_hang` (tối đa 200 ký tự) và lưu `mat_hang.tu_choi_gan_nhat = {ngay, ly_do, so_luong, ghi_thay}`.
  Cả hai ghi `ghi_thay`, `ngay_quyet_dinh`, `luc_quyet_dinh`.
- **Nhớ lần không đặt**: trong `NGAY_NHO_TU_CHOI = 14` ngày, đề xuất mới cho mặt hàng đó mang `lan_truoc_khong_dat` (`dich_vu.lan_khong_dat`);
  cả kho và chủ sạp đều thấy câu "Lần trước … bạn không đặt …".
- **Đặt** (`dich_vu.dat_don`): chỉ gửi dòng `kho` + `dong_y`; dòng `chua_gui` / `cho_duyet` thành đơn nháp mới; dòng `khong_dat` bị bỏ và liệt kê trong `dong_bo`.
- Dòng đến từ yêu cầu "cần nhập thêm" của chính chủ sạp vào ở trạng thái `dong_y` (xem [07_yeu_cau_chu_sap.md](07_yeu_cau_chu_sap.md)).

## Quy tắc và ràng buộc
- Chủ sạp chỉ trả lời được dòng có `ma_chu_hang` của mình: "Bạn chỉ trả lời được đề xuất cho hàng của mình." Kho gọi
  `/api/de-xuat-dat/tra-loi` bị 403; kho dùng đường ghi thay.
- Chỉ trả lời dòng đã gửi: "Dòng này chưa được kho gửi để duyệt." Quyết định khác hai giá trị: "Chỉ chọn Đồng ý hoặc Không đặt."
- Đơn đã đặt / huỷ: "Không tìm thấy dòng hàng này trong đơn chờ đặt (có thể kho vừa đặt hoặc huỷ)." hoặc lỗi trạng thái đơn từ `_don`.
- Số lượng khi đồng ý phải là số ≥ 0,001 (`_so`). Máy chủ không chặn số quá lớn; cảnh báo quá ít / quá nhiều chỉ ở giao diện.
- Không có gì để gửi: "Không có dòng hàng nào của chủ sạp cần gửi duyệt. Bấm Gộp đơn nháp ở màn hình Khuyến nghị trước."; nhắc mà không có dòng chờ:
  "Không có dòng nào đang chờ chủ sạp trả lời."
- Kho không sửa số dòng đã gửi (`sua_don`), chỉ bỏ cả dòng; chủ sạp được báo "Kho đã bỏ một đề xuất nhập hàng của bạn". Ghi thay "đồng ý"
  thì kho nhập số theo lời chủ sạp. Không có đường đặt hàng nào bỏ qua `duyet` (AGENTS.md mục 1.5).
- Thông báo: gửi / nhắc / ghi thay → chuông chủ sạp; chủ sạp trả lời → chuông kho (nguồn chủ sạp, liên kết `#/don`). Nhật ký: `gui_duyet`,
  `tra_loi_de_xuat`, `ghi_thay_duyet` (nhóm "don"). Xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md), [18_thong_bao.md](18_thong_bao.md).
- Kiểm tra cuối ngày cảnh báo `de_xuat_qua_han` (đã tới ngày đặt chậm nhất mà chủ sạp chưa trả lời); bản tin buổi sáng nhắc số dòng chưa gửi /
  đang chờ qua `dich_vu.viec_dang_cho`. Xem [16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| POST | `/api/don-hang/gui-duyet` | `ghi("don_hang")` | Gửi dòng chưa gửi; `{"nhac": true}` để nhắc. Trả `so_chu_hang`, `so_dong`, `chua_co_tai_khoan` |
| POST | `/api/don-hang/{ma}/ghi-thay` | `ghi("don_hang")` | Kho ghi thay: `{ma_mat_hang, quyet_dinh, so_luong?, ly_do?}` |
| GET | `/api/de-xuat-dat` | chủ hàng (`can("chu_hang")`) | Đề xuất đã gửi cho mình, kèm `muc` |
| POST | `/api/de-xuat-dat/tra-loi` | chủ hàng | Trả lời: `{ma_don, ma_mat_hang, quyet_dinh, so_luong?, ly_do?}` |
| GET | `/api/don-hang` | chủ kho | Mỗi dòng có `duyet`, `ten_duyet`, `co_tai_khoan` |

## Dữ liệu
- `don_hang.dong[]`: `duyet`, `so_luong`, `so_luong_de_xuat`, `ngay_gui_duyet`, `ly_do_chu_hang`, `ghi_thay`, `ngay_quyet_dinh`, `luc_quyet_dinh`,
  `lan_truoc_khong_dat`, `dat_muon_nhat`, `ma_chu_hang`, `ten_chu_hang`.
- `mat_hang.tu_choi_gan_nhat`: lần không đặt gần nhất (`ngay`, `ly_do`, `so_luong`, `ghi_thay`), hoặc `None` khi chủ sạp đồng ý.
- Đọc `tai_khoan` (vai trò `chu_hang`) để biết chủ sạp nào đã có tài khoản; `tai_khoan` vai trò `chu_kho` để biết phần hàng của kho.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `TEN_DUYET`, `DA_GUI_DUYET`, `duyet_cua`, `NGAY_NHO_TU_CHOI`, `lan_khong_dat` | Trạng thái duyệt |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `gui_duyet`, `quyet_dinh_dong`, `de_xuat_cho_chu_hang`, `_khoang_so_luong`, `dat_don`, `sua_don`, `viec_dang_cho` | Nghiệp vụ |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `gui_duyet`, `ghi_thay`, `de_xuat_dat`, `tra_loi_de_xuat` | Đường dẫn, nhật ký, chuông |
| [`goi_dich_vu.py`](../../may_chu/goi_dich_vu.py) | `ma_chu_hang_cua_chu_kho` | Phần hàng của chủ kho (`duyet = "kho"`) |
| [`kiem_tra.py`](../../may_chu/kiem_tra.py) | `_kho` (loại `de_xuat_qua_han`) | Cảnh báo cuối ngày |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `ve_don` (`o_duyet`, `nut_ghi_thay`, `#gui_duyet`, `#nhac_duyet`) | Màn hình kho |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_de_xuat`, `o_chinh_so`, `gan_chinh_so`, `ve_chu_hang` | Màn hình chủ sạp |
| [`du_lieu_mau.py`](../../may_chu/du_lieu_mau.py) | `vi_du_cho_duyet` | Lần chạy đầu và `--lam-lai` có sẵn đề xuất chờ duyệt để demo |

## Kiểm thử
`tests/test_duyet_va_nhap_file.py`:
- `test_chu_sap_duyet_hang_cua_minh_kho_chi_dat_dong_da_dong_y`: gửi, nhắc, không duyệt hộ người khác, kho bị 403 ở cổng chủ sạp, đổi ý, gộp lại vẫn giữ quyết định, chỉ đặt dòng đã duyệt.
- `test_dong_chua_duyet_o_lai_dong_khong_dat_bi_bo_va_kho_ghi_thay`: dòng chưa gửi sang đơn nháp mới, không ghi thay dòng chưa gửi, ghi thay không đặt.
- `test_de_xuat_co_khoang_chinh_so_cho_chu_sap`: `muc` chia hết quy cách, chủ sạp kéo tăng số.
- `test_bo_dong_tu_yeu_cau_thi_mo_lai_va_nho_lan_khong_dat`: đề xuất lần sau mang `lan_truoc_khong_dat`.
- `test_nhac_viec_dang_cho_o_kiem_tra_ban_tin_va_tro_ly`: `vi_du_cho_duyet`, bản tin và kiểm tra cuối ngày nhắc đề xuất đang chờ.
Thêm: `tests/test_may_chu.py::test_vong_doi_don_hang_va_cong_nha_cung_cap` (gửi duyệt + ghi thay trước khi đặt).

## Muốn sửa thì
- Thêm / đổi trạng thái duyệt hoặc tên hiển thị → `TEN_DUYET`, `DA_GUI_DUYET` (và `MAU_DUYET` trong `ve_don`, `MAU_DX` trong `cac_ben.js`).
- Đổi luật đặt dòng nào → `dich_vu.dat_don`; đổi luật trả lời → `dich_vu.quyet_dinh_dong`.
- Đổi các mốc trên thanh kéo của chủ sạp → `dich_vu._khoang_so_luong`; câu cảnh báo → `gan_chinh_so` trong `cac_ben.js`.
- Đổi số ngày nhớ lần không đặt → `NGAY_NHO_TU_CHOI`.
- Đổi câu chuông gửi chủ sạp → `ung_dung.gui_duyet`, `ung_dung.ghi_thay`.

## Giới hạn hiện tại
- Không có hạn trả lời tự động: dòng chờ mãi tới khi chủ sạp trả lời, kho ghi thay hoặc bỏ; chỉ có cảnh báo cuối ngày và nút nhắc.
- Chủ sạp không xem được các dòng của mình đã đặt trong đơn đang về ở khối này (khối chỉ lấy đơn nháp); họ biết qua chuông và Lịch sử.
- Trả lời từng dòng một, không có "đồng ý tất cả".
