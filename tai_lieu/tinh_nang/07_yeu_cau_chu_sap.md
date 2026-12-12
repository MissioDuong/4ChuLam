# Yêu cầu của chủ sạp và màn hình "Hàng của tôi"

> **Ai dùng:** chủ sạp / chủ hàng (xem hàng của mình, gửi yêu cầu) và người quản lý kho (trả lời) · **Gói cần:** gửi yêu cầu không kiểm gói; kho trả lời cần gói còn hạn (`ghi()`); "Nhận đặt" chỉ thêm vào đơn nháp khi gói có `don_hang` · **Màn hình:** `#/hang-cua-toi` (chủ sạp); khối "Yêu cầu của chủ sạp" ở `#/kho` và `#/don` (kho)

## Tính năng này làm gì
Chủ sạp gửi hàng ở kho có một trang riêng chỉ thấy **hàng của mình**: còn bao nhiêu, có nên nhập thêm không, lô nào sắp hết hạn.
Khi cần, chủ sạp gửi yêu cầu cho kho: **cần nhập thêm**, **số tồn chưa đúng** hoặc **việc khác**. Kho nhận chuông ngay và trả lời:
**nhận đặt** (đưa vào đơn nháp), **không đặt** hoặc **đã xử lý**, kèm lời nhắn. Câu trả lời hiện ở bảng "Yêu cầu đã gửi" và chuông của chủ sạp.

## Cách dùng
**Chủ sạp** (`#/hang-cua-toi`, trang đầu sau khi đăng nhập):
1. Đầu trang là đề xuất nhập hàng kho gửi (xem [06_chu_sap_duyet_don.md](06_chu_sap_duyet_don.md)), rồi bốn số: **Mặt hàng của tôi**,
   **Nên nhập thêm**, **Tiền vốn nằm trong kho**, **Có thể mất vì hết hạn**.
2. Mỗi mặt hàng một thẻ "3 câu" (tình trạng, việc nên làm, vì sao) với nút **Xem chi tiết** (mở `#/mat-hang/<mã>`, xem
   [03_mat_hang_va_trang_chi_tiet.md](03_mat_hang_va_trang_chi_tiet.md)) và **Báo kho**. Ô quét mã vạch mở nhanh mặt hàng (xem [12_ma_vach.md](12_ma_vach.md)).
3. Gửi yêu cầu ở khung **Gửi yêu cầu cho kho**: chọn **Việc**, **Mặt hàng** (hoặc quét mã / bấm **Báo kho** trên thẻ để điền sẵn),
   **Số lượng (nếu có)**, **Ghi chú**, rồi bấm **Gửi cho kho**.
4. Bảng **Yêu cầu đã gửi** (15 yêu cầu gần nhất) cho biết kho đã trả lời gì: "Chờ kho trả lời", "Kho đã nhận đặt" (kèm số), "Kho không đặt", "Kho đã xử lý", và lời nhắn.
5. Mọi lần hàng của mình được nhập, xuất, kiểm kho có ở **Lịch sử hàng của tôi** (`#/lich-su`, xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md)).

**Người quản lý kho** (chuông "…: cần nhập thêm" mở `#/kho`):
1. Khối **Yêu cầu của chủ sạp chờ bạn trả lời (n)** ở đầu Tình trạng kho (và ở đầu màn hình Đơn hàng).
2. Yêu cầu "Cần nhập thêm" có mặt hàng: sửa **Số lượng nhận đặt** nếu cần, ghi **Nhắn chủ sạp (tuỳ chọn)**, bấm
   **Nhận đặt (thêm vào đơn nháp)** hoặc **Không đặt**. Sau đó vào Đơn hàng để đặt với nhà cung cấp.
3. Yêu cầu khác: bấm **Đã xử lý** hoặc **Không làm**. Mục thu gọn **Đã trả lời gần đây** (ở Tình trạng kho) liệt kê 8 yêu cầu đã trả lời.

## Cách hoạt động

```mermaid
stateDiagram-v2
  [*] --> cho_xu_ly: chủ sạp gửi (/api/yeu-cau-chu-hang)
  cho_xu_ly --> da_nhan: nhan_yeu_cau (chỉ "nhap_them" có mặt hàng)
  cho_xu_ly --> tu_choi: tra_loi_yeu_cau
  cho_xu_ly --> da_xu_ly: tra_loi_yeu_cau
  da_nhan --> cho_xu_ly: mo_lai_yeu_cau (kho bỏ dòng / huỷ đơn)
```

- Loại (`dich_vu.LOAI_YEU_CAU`): `nhap_them` "Cần nhập thêm", `sai_ton` "Số tồn chưa đúng", `khac` "Việc khác". Trạng thái (`TEN_TT_YEU_CAU`):
  `cho_xu_ly` "Chờ kho trả lời", `da_nhan` "Kho đã nhận đặt", `tu_choi` "Kho không đặt", `da_xu_ly` "Kho đã xử lý".
- **Gửi** (`ung_dung.yeu_cau_chu_hang`): kiểm mặt hàng thuộc chủ sạp, ghi nhật ký `yeu_cau_chu_hang` trước, rồi tạo bản ghi `yeu_cau_chu_hang`
  (mã `ych-…`, nối với dòng nhật ký qua `ma_nk`), báo chuông của kho (nguồn chủ sạp, liên kết `#/kho`).
- **Danh sách** (`dich_vu.ds_yeu_cau`): chủ sạp chỉ lấy của mình; xếp "chờ trả lời" trước, rồi mới nhất trước; tối đa 50.
- **Nhận đặt** (`dich_vu.nhan_yeu_cau`): số lượng mặc định là số chủ sạp xin. Nếu gói có `don_hang` (`goi_dich_vu.co_quyen`), thêm dòng vào đơn nháp của
  nhà cung cấp mặt hàng (thay dòng cũ cùng mặt hàng nếu có, hoặc tạo đơn nháp mới) với `duyet = "dong_y"` (chính chủ sạp xin nhập),
  `ma_yeu_cau`, `ly_do` "Chủ sạp yêu cầu nhập thêm…". Gói không có `don_hang`: chỉ ghi đã nhận, kho tự đặt ngoài app.
  Số nhận đặt phải chia hết cho quy cách ("… nhập theo kiện 10 đv: hãy nhận đặt số chia hết cho 10 (vd. 20)."). Dòng cũ cùng mặt hàng là
  của một yêu cầu KHÁC đã nhận (`ma_yeu_cau`, đang `dong_y`) thì số lượng được CỘNG (không đè), mã yêu cầu cũ giữ ở `yeu_cau_gop`. Dòng chủ sạp đã đồng ý từ đề xuất của app cũng được cộng (đồng ý 400 rồi xin thêm 20 là 420). Chủ sạp không nhận `viec_xu_ly` ở `/api/tong-quan` và trang chi tiết (đó là việc của kho).
- **Hỏi lại**: nếu dòng cũ của mặt hàng đang là `khong_dat` và chủ sạp trả lời "không đặt" SAU lúc gửi yêu cầu (so `luc_quyet_dinh` với `luc`),
  dòng mới vào ở `cho_duyet` thay vì `dong_y`, kết quả có `hoi_lai_chu_sap: true` và chủ sạp nhận chuông "Kho hỏi lại: đặt hay không đặt?".
- **Trả lời khác** (`dich_vu.tra_loi_yeu_cau`): `tu_choi` hoặc `da_xu_ly`, ghi `ngay_xu_ly`, `tra_loi`.
  Mỗi lần trả lời ghi nhật ký `xu_ly_yeu_cau` và báo chuông chủ sạp (liên kết `#/hang-cua-toi`) qua `ung_dung._bao_tra_loi`.
- **Mở lại** (`dich_vu.mo_lai_yeu_cau`): dòng có `ma_yeu_cau` bị bỏ khỏi đơn nháp (`sua_don` số 0) hoặc đơn bị huỷ (`huy_don`) → yêu cầu `da_nhan`
  quay về `cho_xu_ly`, `tra_loi` "Kho đã bỏ khỏi đơn ngày …, sẽ trả lời lại"; chủ sạp nhận chuông "Kho đã bỏ hàng bạn yêu cầu khỏi đơn".
- **Việc đang chờ** (`dich_vu.viec_dang_cho`): yêu cầu chưa trả lời kèm số ngày chờ, dùng cho bản tin và trợ lý AI; kiểm tra cuối ngày báo
  `yeu_cau_cho_lau` từ 1 ngày (lưu ý), từ 3 ngày (cảnh báo). Xem [16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md).

**Chủ hàng chỉ thấy hàng của mình**: `ung_dung._chi_cua_toi` trả `ma_chu_hang` của tài khoản chủ hàng; `/api/tong-quan` gọi
`dich_vu.tong_quan(..., ma_chu_hang)` chỉ lấy mặt hàng đó; `/api/mat-hang/{ma}/chi-tiet` trả 404 cho hàng người khác; `/api/ma-vach/{mã}`,
`/api/de-xuat-dat`, `/api/yeu-cau` cũng lọc theo chủ hàng. Các đường dẫn chỉ dành cho kho (`CHU_KHO`: danh mục, lô hàng, đơn hàng…) trả 403.

## Quy tắc và ràng buộc
- Chỉ vai trò chủ hàng gửi được (`can("chu_hang")`); kho gửi → 403. Kho nhận / trả lời (`ghi()`); chủ sạp gọi → 403.
- Mặt hàng không phải của mình: "Chỉ gửi yêu cầu cho mặt hàng của bạn." Không chọn mặt hàng và ghi chú dưới 3 ký tự:
  "Hãy chọn mặt hàng hoặc ghi rõ nội dung yêu cầu." Loại không hợp lệ được coi là `khac`. Ghi chú cắt ở 300 ký tự; số lượng (nếu có) ≥ 0.
- Nhận đặt yêu cầu không phải "nhập thêm" một mặt hàng: "Chỉ yêu cầu nhập thêm một mặt hàng cụ thể mới nhận đặt được. Việc khác thì bấm Đã xử lý."
  Mặt hàng đã bị xoá: "Mặt hàng trong yêu cầu không còn trong kho." Số nhận đặt phải ≥ 0,001.
- Trả lời lần hai: "Yêu cầu này đã được trả lời (…)." Trạng thái trả lời sai: "Chỉ chọn Không đặt hoặc Đã xử lý." Lời nhắn của kho tối đa 200 ký tự.
- Yêu cầu gửi trước V1.3 chỉ có trong nhật ký được chuyển thành bản ghi "chờ kho trả lời" khi nâng cấp dữ liệu (`du_lieu_mau.chuyen_yeu_cau_cu`, không trùng nhờ `ma_nk`).
- Chủ sạp thấy giá vốn và tiền của chính hàng mình (bốn số đầu trang, ước tính tiền khi chỉnh số); admin không thấy các số này.

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| POST | `/api/yeu-cau-chu-hang` | chủ hàng | Gửi `{loai, ma_mat_hang?, so_luong?, noi_dung?}`, trả `{ok, ma}` |
| GET | `/api/yeu-cau` | kho + chủ hàng (`XEM_KHO`) | Danh sách yêu cầu (chủ hàng: của mình) |
| POST | `/api/yeu-cau/{ma}/nhan` | chủ kho, `ghi()` | Nhận đặt `{so_luong?, tra_loi?}`; trả thêm `vao_don_nhap`, `hoi_lai_chu_sap` |
| POST | `/api/yeu-cau/{ma}/tra-loi` | chủ kho, `ghi()` | `{trang_thai: "tu_choi" \| "da_xu_ly", tra_loi?}` |
| GET | `/api/tong-quan` | kho + chủ hàng | Chủ hàng: chỉ hàng của mình |
| GET | `/api/mat-hang/{ma}/chi-tiet` | kho + chủ hàng | Chủ hàng: 404 nếu không phải hàng của mình |

## Dữ liệu
- Bảng `yeu_cau_chu_hang`: `ma`, `ma_kho`, `ma_nk`, `ma_chu_hang`, `loai`, `ma_mat_hang`, `ten_mat_hang`, `so_luong`, `noi_dung`, `mo_ta`, `nguoi_gui`,
  `luc`, `ngay`, `trang_thai`; khi trả lời thêm `so_luong_nhan`, `ma_don`, `ngay_xu_ly`, `tra_loi`.
- Ghi `don_hang` (dòng có `ma_yeu_cau`) khi nhận đặt; ghi `nhat_ky` (`yeu_cau_chu_hang`, `xu_ly_yeu_cau`, nhóm "yeu_cau") và `thong_bao`.

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `LOAI_YEU_CAU`, `TEN_TT_YEU_CAU`, `ds_yeu_cau`, `_yeu_cau_cho`, `nhan_yeu_cau`, `tra_loi_yeu_cau`, `mo_lai_yeu_cau`, `viec_dang_cho` | Nghiệp vụ |
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `tong_quan` (`ma_chu_hang`) | Lọc hàng theo chủ hàng |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `yeu_cau_chu_hang`, `ds_yeu_cau`, `nhan_yeu_cau`, `tra_loi_yeu_cau`, `_bao_tra_loi`, `_bao_mo_lai`, `_chi_cua_toi` | Đường dẫn, quyền, chuông |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `ve_yeu_cau`, `gan_yeu_cau`, `MAU_YC` (dùng trong `ve_kho`, `ve_don`) | Kho trả lời |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_chu_hang` (form `#f_yc`, bảng "Yêu cầu đã gửi", ô quét `quet_ch`, `quet_yc`) | Màn hình chủ sạp |
| [`cong_cu_ai.py`](../../may_chu/cong_cu_ai.py) | `CongCuKho.yeu_cau_chu_sap`, `de_xuat_nhan_yeu_cau`, `de_xuat_tra_loi_yeu_cau` | Trợ lý AI đọc và đề xuất trả lời (thẻ gọi `/yeu-cau/{ma}/nhan \| tra-loi`), xem [11_tro_ly_ai.md](11_tro_ly_ai.md) |
| [`kiem_tra.py`](../../may_chu/kiem_tra.py) | `_kho` (loại `yeu_cau_cho_lau`) | Cảnh báo yêu cầu chờ lâu |

## Kiểm thử
- `tests/test_nhat_ky_kiem_tra.py`: `test_chu_sap_gui_yeu_cau_cho_kho` (không gửi cho hàng người khác, thiếu nội dung, kho bị 403, chuông kho, lịch sử),
  `test_ghi_xuat_ban_vao_nhat_ky_va_chu_hang_chi_thay_hang_minh`.
- `tests/test_duyet_va_nhap_file.py`: `test_kho_tra_loi_yeu_cau_cua_chu_sap`, `test_bo_dong_tu_yeu_cau_thi_mo_lai_va_nho_lan_khong_dat`,
  `test_nhan_yeu_cau_khong_xoa_cau_khong_dat_cua_chu_sap`, `test_nhac_viec_dang_cho_o_kiem_tra_ban_tin_va_tro_ly`.
- `tests/test_may_chu.py`: `test_chu_hang_chi_thay_hang_cua_minh`.

## Muốn sửa thì
- Thêm loại yêu cầu → `LOAI_YEU_CAU` (và `<select name="loai">` trong `ve_chu_hang`).
- Đổi việc "Nhận đặt" làm gì với đơn nháp → `dich_vu.nhan_yeu_cau`; đổi luật mở lại → `dich_vu.mo_lai_yeu_cau`.
- Đổi câu chuông → `ung_dung.yeu_cau_chu_hang`, `ung_dung._bao_tra_loi`, `ung_dung.nhan_yeu_cau`.
- Đổi bố cục trang chủ sạp → `ve_chu_hang` trong `cac_ben.js`; khối trả lời của kho → `ve_yeu_cau` trong `chu_kho.js`.

## Giới hạn hiện tại
- Chủ sạp không sửa hay rút lại yêu cầu đã gửi (không có đường dẫn).
- Dòng đơn bị bỏ / đơn bị huỷ: mở lại mọi yêu cầu của dòng (`ma_yeu_cau` và `yeu_cau_gop`). Riêng dòng chủ sạp đã trả lời "không đặt" thì
  yêu cầu được ĐÓNG (`tu_choi`, "Không đặt, theo câu trả lời 'không đặt' của bạn…"), không mở lại để kho khỏi phải trả lời lần nữa.
- "Số tồn chưa đúng" chỉ là lời báo: kho tự đếm lại / sửa lô rồi bấm Đã xử lý, app không tự sửa tồn.
- Gửi yêu cầu không kiểm gói hay hạn gói của kho; danh sách chỉ trả 50 yêu cầu (chủ sạp thấy 15 trên màn hình).
