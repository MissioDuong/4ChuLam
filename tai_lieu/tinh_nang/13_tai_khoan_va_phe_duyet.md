# Tài khoản, đăng nhập và phê duyệt

> **Ai dùng:** người quản lý kho, chủ hàng (chủ sạp), admin · **Gói cần:** không (mời chủ hàng cần tính năng `chu_hang`, có ở mọi gói còn hạn) · **Màn hình:** `#/dang-nhap`, `#/quan-tri`, `#/dang-ky`, `#/dang-ky/<mã mời>`, `#/tai-khoan`, `#/tai-khoan-kh` (admin)

## Tính năng này làm gì
Mỗi người vào app bằng email hoặc số điện thoại và mật khẩu. Người quản lý kho tự đăng ký một kho mới; nhóm vận hành (admin)
duyệt rồi kho mới dùng được. Chủ hàng gửi kho tạo tài khoản bằng mã mời do người quản lý kho đưa, và chỉ xem phần hàng của mình.
Admin đăng nhập ở một trang riêng, có thể duyệt, từ chối, khoá hoặc mở khoá kho.

## Cách dùng
- **Người quản lý kho / chủ hàng**: mở `#/dang-nhap`, nhập email hoặc số điện thoại + mật khẩu. App tự mở trang đầu theo vai trò
  (`TRANG_DAU` trong `web/js/ung_dung.js`: kho → `#/kho`, chủ hàng → `#/hang-cua-toi`, admin → `#/tong-quan`).
- **Đăng ký kho** (`#/dang-ky`): điền họ tên, tên kho, địa chỉ, số điện thoại liên hệ, số chủ hàng dự kiến, ngành, email / SĐT, mật khẩu.
  Sau khi gửi, người dùng vào app nhưng chỉ thấy màn hình "Đang chờ duyệt" (`ve_cho_duyet`), kèm thông báo và nút "Kiểm tra lại".
- **Mời chủ hàng**: người quản lý kho tạo mã mời cho một chủ hàng đã có trong danh mục (màn hình Nhập liệu `#/nhap`, tab chủ hàng,
  hàm `tab_chu_hang` trong `chu_kho.js`),
  gửi mã 8 ký tự cho chủ hàng. Chủ hàng mở `#/dang-ky/ma` (hoặc `#/dang-ky/<mã>`), app kiểm mã ngay khi gõ đủ 8 ký tự và báo tên kho, tên chủ hàng.
- **Admin**: đăng nhập ở `#/quan-tri` (không có liên kết từ trang user). Màn hình "Tài khoản & phê duyệt" (`#/tai-khoan-kh`, hàm
  `ve_tai_khoan_kh`) lọc theo trạng thái, có nút Duyệt / Từ chối / Duyệt lại / Khoá tài khoản / Mở khoá và nút mở Lịch sử giao dịch của kho.
  Từ chối và khoá hỏi lý do (khách sẽ thấy).
- **Đổi mật khẩu**: màn hình `#/tai-khoan` (`ve_tai_khoan`), mọi vai trò. Tài khoản mẫu (`demo: True`) không đổi được: màn hình chỉ hiện câu giải thích thay cho biểu mẫu, máy chủ trả 400.
- **Tài khoản mẫu**: trang đăng nhập liệt kê tài khoản mẫu (không có admin) kèm gói, gợi ý thử gì; bấm một tài khoản để điền sẵn.

## Cách hoạt động

```mermaid
sequenceDiagram
  participant W as web (tai_khoan.js)
  participant A as ung_dung.py
  participant X as xac_thuc.py
  participant P as phe_duyet.py
  W->>A: POST /api/dang-nhap {dinh_danh, mat_khau}
  A->>X: dang_nhap(kho, ..., cong="user")
  X->>X: chuan_dinh_danh → tìm tai_khoan → kiểm khoá → kiem_mat_khau → đúng cổng?
  X-->>A: (token, tài khoản) · thêm bản ghi "phien"
  A->>A: _nk(... "dang_nhap") ghi nhật ký
  A-->>W: {token, tai_khoan: _thong_tin(tk)}
  W->>W: dat_token(token) → sessionStorage "ss_token"
  W->>A: GET /api/... (Bearer token)
  A->>X: nguoi_dung(token) (tai_khoan_tho)
  A->>P: cau_chan(khach) (tai_khoan) → 403 nếu kho chưa duyệt / bị khoá
```

- **Mật khẩu**: `bam_mat_khau` dùng PBKDF2-SHA256 (thư viện chuẩn) với muối ngẫu nhiên 16 byte, `SO_VONG_BAM` = 200.000 vòng, lưu
  dạng `pbkdf2_sha256$<vòng>$<muối>$<băm>` ở trường `mat_khau_bam`. `kiem_mat_khau` so bằng `hmac.compare_digest`.
  Mật khẩu mới phải dài từ `MAT_KHAU_TOI_THIEU` = 8 đến 128 ký tự.
- **Định danh**: `chuan_dinh_danh` đưa email về chữ thường; số điện thoại chỉ giữ chữ số, đổi đầu `84` thành `0`, phải 10–11 số bắt đầu bằng 0.
- **Khoá khi sai**: mỗi lần sai tăng `sai_lien_tiep`; tới `SAI_TOI_DA` = 5 thì đặt `khoa_den` = bây giờ + `PHUT_KHOA` = 5 phút.
  Đăng nhập đúng đặt lại `sai_lien_tiep` = 0, xoá `khoa_den`, ghi `lan_dang_nhap_cuoi`.
- **Hai cổng**: `dang_nhap(..., cong)`; cổng `user` chỉ nhận `chu_kho` / `chu_hang`, cổng `quan_tri` chỉ nhận admin. Kiểm cổng sau khi mật khẩu đúng.
- **Phiên**: token `secrets.token_urlsafe(24)` lưu trong bảng `phien`, hết hạn sau `NGAY_PHIEN` = 30 ngày. `nguoi_dung` xoá phiên đã hết hạn.
  Giao diện giữ token ở `sessionStorage` (khoá `ss_token`, hàm `dat_token` trong `web/js/nen_tang.js`): mỗi tab một tài khoản, đóng tab phải đăng nhập lại.
  `nen_tang.js` còn xoá khoá `ss_token` cũ trong `localStorage` của bản trước.
- **Đăng ký kho** (`dang_ky_quan_ly_kho`): tạo bản ghi `khach` (gói `dung_thu`, `trang_thai_duyet: "cho_duyet"`), một bản ghi `chu_hang`
  "<tên kho> (chủ kho)" cho phần hàng của chính chủ kho, và tài khoản `chu_kho`. API ghi nhật ký `dang_ky`, gửi thông báo cho admin
  ("Tài khoản mới chờ duyệt"), rồi đăng nhập luôn.
- **Mã mời** (`tao_ma_moi`): 8 ký tự từ bảng chữ bỏ O/0, I/1; mã cũ chưa dùng của cùng chủ hàng bị thay; hết hạn sau `NGAY_MA_MOI` = 7 ngày;
  báo lỗi nếu chủ hàng đã có tài khoản. `dang_ky_chu_hang` kiểm mã (`xem_ma_moi`), kiểm gói của kho có `chu_hang` (`gdv.kiem_quyen`),
  tạo tài khoản `chu_hang` gắn `ma_chu_hang`, đánh dấu mã `da_dung`.
- **Xoá chủ hàng** (`dich_vu.xoa_chu_hang`, DELETE `/api/chu-hang/{ma}`): chỉ xoá được chủ hàng không còn gì gắn với họ. Còn mặt hàng →
  "Chủ hàng này còn mặt hàng trong kho. …"; đã có tài khoản xem hàng → "… đã có tài khoản xem hàng nên không xoá được: lịch sử và tài khoản
  của họ gắn với tên này. …" (không để lại tài khoản trỏ tới chủ hàng không tồn tại); phần hàng của chính kho (gắn tài khoản quản lý kho) →
  "… là phần hàng của chính kho … nên không xoá được." (giao diện ẩn nút Xoá ở dòng này). Xoá được thì mã mời chưa dùng của họ bị thu hồi
  luôn; `xem_ma_moi` cũng từ chối mã trỏ tới chủ hàng không còn (dữ liệu cũ), nên không ai đăng ký được tài khoản cho chủ hàng đã xoá.
- **Phê duyệt** (`phe_duyet.doi_trang_thai`): bảng chuyển trạng thái hợp lệ

  | Việc | Từ trạng thái | Sang |
  |---|---|---|
  | `duyet` | `cho_duyet`, `tu_choi` | `da_duyet` (ghi `ngay_duyet`; gói `dung_thu` tính lại `NGAY_DUNG_THU` ngày từ hôm nay) |
  | `tu_choi` | `cho_duyet` | `tu_choi` (bắt buộc lý do ≥ 3 ký tự) |
  | `khoa` | `da_duyet` | `khoa` (bắt buộc lý do) |
  | `mo_khoa` | `khoa` | `da_duyet` |

  Mỗi lần đổi: ghi nhật ký (`duyet_tai_khoan`, `tu_choi_tai_khoan`, `khoa_tai_khoan`, `mo_khoa_tai_khoan`) và gửi thông báo loại `tai_khoan` cho kho.
  Kho cũ không có trường `trang_thai_duyet` được coi là đã duyệt (`phe_duyet.trang_thai`). Chủ hàng theo trạng thái của kho mình.

## Quy tắc và ràng buộc
- Vai trò (`xac_thuc.TEN_VAI_TRO`): `quan_tri` (Admin), `chu_kho` (Người quản lý kho), `chu_hang` (Chủ hàng gửi kho). Nhà cung cấp không có
  tài khoản (vào bằng liên kết đơn, xem [08_cong_nha_cung_cap.md](08_cong_nha_cung_cap.md)). Admin chỉ có trong dữ liệu mẫu / do người vận hành tạo.
- Sai định danh hay mật khẩu đều trả một câu chung "Email / số điện thoại hoặc mật khẩu chưa đúng." để không lộ tài khoản có tồn tại không.
  Đang bị khoá: "Bạn nhập sai quá nhiều lần. Hãy thử lại sau 5 phút." Sai cổng: câu chỉ đường sang cổng kia.
- Đổi mật khẩu: mật khẩu mới phải khác mật khẩu hiện tại ("Mật khẩu mới phải khác mật khẩu hiện tại."). Câu chặn tài khoản bị từ chối / khoá
  (`phe_duyet.cau_chan`) tự thêm dấu chấm sau lý do admin gõ.
- Hai lớp kiểm trong `ung_dung.py`: `tai_khoan_tho` (đã đăng nhập, chưa xét duyệt) dùng cho `/api/toi`, `/api/thong-bao`,
  `/api/thong-bao/da-doc`, `/api/doi-mat-khau`; `tai_khoan` thêm `phe_duyet.cau_chan` và trả 403 kèm câu báo nếu kho chưa dùng được.
  `can(...)` / `CHU_KHO`, `XEM_KHO`, `QUAN_TRI` xây trên `tai_khoan`; sai vai trò trả 403 "Tài khoản của bạn không có quyền làm việc này."
- Không bao giờ trả `mat_khau_bam` ra API: `_thong_tin` và `phe_duyet._tk_ra` chỉ chọn trường an toàn; admin chỉ thấy cờ `dang_bi_khoa_mat_khau`.
- Tài khoản mẫu có `demo: True`; khi `SMARTSTOCK_DEMO=0` (`che_do_demo()`), đăng nhập và phiên của chúng bị từ chối, `/api/demo` trả danh sách rỗng
  và không trả mật khẩu mẫu. Mật khẩu mẫu đặt ở `may_chu/du_lieu_mau.py` (không chép vào tài liệu).
- Trùng email / SĐT khi đăng ký: "Email / số điện thoại này đã có tài khoản. Hãy đăng nhập."
- Đổi mật khẩu cần mật khẩu hiện tại đúng; đổi xong mọi phiên khác của tài khoản bị đăng xuất (giữ phiên đang dùng để đổi, `token_giu`).
  Admin thấy "đang bị khoá vì sai mật khẩu" chỉ khi `khoa_den` còn ở tương lai. Tài khoản mẫu bị `xac_thuc.doi_mat_khau` từ chối (kể cả admin mẫu): mật khẩu mẫu in sẵn ở
  trang đăng nhập, một người đổi là mọi người dùng thử mất lối vào (test `test_tai_khoan_mau_khong_doi_duoc_mat_khau`).
- Mốc thời gian của tài khoản (`khoa_den`, `het_han` của phiên, `lan_dang_nhap_cuoi`) lấy từ `xac_thuc.bay_gio` = `dich_vu.bay_gio`: giờ Việt Nam.

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/demo` | công khai | Tài khoản mẫu (không có admin), bảng gói, ngành, nơi lưu, `ngay_dung_thu` |
| POST | `/api/dang-nhap` | công khai | Đăng nhập cổng user |
| POST | `/api/quan-tri/dang-nhap` | công khai | Đăng nhập cổng admin |
| POST | `/api/dang-ky` | công khai | Đăng ký người quản lý kho (chờ duyệt), trả token |
| GET | `/api/ma-moi/{ma}/kiem-tra` | công khai | Kiểm mã mời, trả tên kho, tên chủ hàng |
| POST | `/api/dang-ky-chu-hang` | công khai | Chủ hàng đăng ký bằng mã mời, trả token |
| GET | `/api/toi` | đã đăng nhập (`tai_khoan_tho`) | Thông tin tài khoản, kho, gói, trạng thái duyệt |
| POST | `/api/doi-mat-khau` | đã đăng nhập (`tai_khoan_tho`) | Đổi mật khẩu |
| POST | `/api/dang-xuat` | token trong header | Xoá phiên |
| GET | `/api/ma-moi` | `CHU_KHO` | Mã mời còn hiệu lực |
| POST | `/api/ma-moi` | `ghi("chu_hang")` | Tạo mã mời |
| DELETE | `/api/ma-moi/{ma}` | `CHU_KHO` | Thu hồi mã mời |
| GET | `/api/quan-tri/tai-khoan` | `QUAN_TRI` | Danh sách kho bên mua + tài khoản trong kho (`phe_duyet.ds_tai_khoan`) |
| POST | `/api/quan-tri/tai-khoan/{ma_kho}/{viec}` | `QUAN_TRI` | `duyet` · `tu-choi` · `khoa` · `mo-khoa` (dấu `-` đổi thành `_`), body `{ly_do}` |

## Dữ liệu
- `tai_khoan`: `ma`, `ten`, `vai_tro`, `ma_kho`, `ma_chu_hang`, `dinh_danh`, `mat_khau_bam`, `demo`, `sai_lien_tiep`, `khoa_den`, `lan_dang_nhap_cuoi`.
- `phien`: `token`, `ma_tai_khoan`, `het_han`.
- `ma_moi` (theo kho): `ma`, `ma_chu_hang`, `ten_chu_hang`, `da_dung`, `ngay_tao`, `het_han`, `ma_tai_khoan` (sau khi dùng).
- `khach`: `trang_thai_duyet`, `ly_do_duyet`, `ngay_duyet`, `ngay_dang_ky`, `dia_chi`, `sdt_lien_he`, `so_chu_hang_du_kien`, cùng các trường gói
  (xem [14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)).
- Ghi thêm vào `nhat_ky` ([17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md)) và `thong_bao` ([18_thong_bao.md](18_thong_bao.md)).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`xac_thuc.py`](../../may_chu/xac_thuc.py) | `SO_VONG_BAM`, `SAI_TOI_DA`, `PHUT_KHOA`, `NGAY_PHIEN`, `NGAY_MA_MOI`, `MAT_KHAU_TOI_THIEU`, `TEN_VAI_TRO` | Hằng số bảo mật, vai trò |
| [`xac_thuc.py`](../../may_chu/xac_thuc.py) | `bam_mat_khau`, `kiem_mat_khau`, `chuan_dinh_danh`, `dang_nhap`, `nguoi_dung`, `dang_xuat`, `doi_mat_khau` | Mật khẩu, đăng nhập, phiên |
| [`xac_thuc.py`](../../may_chu/xac_thuc.py) | `dang_ky_quan_ly_kho`, `tao_ma_moi`, `ds_ma_moi`, `thu_hoi_ma_moi`, `xem_ma_moi`, `dang_ky_chu_hang`, `ds_tai_khoan_demo`, `che_do_demo` | Đăng ký, mã mời, tài khoản mẫu |
| [`phe_duyet.py`](../../may_chu/phe_duyet.py) | `TEN_TRANG_THAI`, `NGAY_CHO_LAU`, `trang_thai`, `cau_chan`, `ds_tai_khoan`, `doi_trang_thai` | Phê duyệt kho bên mua |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `tai_khoan_tho`, `tai_khoan`, `can`, `CHU_KHO`, `XEM_KHO`, `QUAN_TRI`, `_thong_tin`, `_dang_nhap` | Kiểm tài khoản, vai trò, duyệt cho mỗi đường dẫn |
| [`tai_khoan.js`](../../web/js/tai_khoan.js) | `ve_dang_nhap`, `ve_dang_nhap_admin`, `ve_dang_ky`, `ve_dang_ky_moi`, `ve_cho_duyet`, `ve_tai_khoan` | Giao diện đăng nhập, đăng ký, chờ duyệt, đổi mật khẩu |
| [`quan_tri.js`](../../web/js/quan_tri.js) | `ve_tai_khoan_kh` | Admin duyệt / từ chối / khoá |
| [`nen_tang.js`](../../web/js/nen_tang.js) | `tt`, `dat_token`, `goi` | Giữ token theo tab, gửi header `Authorization: Bearer` |
| [`ung_dung.js`](../../web/js/ung_dung.js) | `TRANG_DAU`, `CONG_KHAI`, `ve` | Chọn trang theo vai trò, chặn kho chưa duyệt bằng `ve_cho_duyet` |

## Kiểm thử
`tests/test_tai_khoan.py`: `test_bam_mat_khau_khong_luu_chu_va_kiem_dung`, `test_chuan_dinh_danh_email_va_so_dien_thoai`,
`test_hai_cong_dang_nhap_tach_rieng`, `test_sai_mat_khau_cau_chung_va_khoa_sau_5_lan`, `test_tat_demo_thi_tai_khoan_mau_khong_vao_duoc`,
`test_trang_demo_ghi_goi_dich_vu_tung_tai_khoan`, `test_phien_het_han_va_dang_xuat`, `test_dang_ky_quan_ly_kho_tao_kho_dung_thu`,
`test_dang_ky_cho_duyet_admin_thay_thong_tin_roi_duyet`, `test_ma_moi_chu_hang_dung_mot_lan_dung_kho`, `test_ma_moi_het_han_thu_hoi_va_goi_co_ban`,
`test_doi_mat_khau`, `test_nang_cap_du_lieu_v11_them_mat_khau_demo`. `tests/test_may_chu.py`: `test_chua_dang_nhap_va_sai_vai_tro`,
`test_xoa_chu_hang_thu_hoi_ma_moi_va_khong_xoa_nguoi_co_tai_khoan`.

## Muốn sửa thì
- Đổi số vòng băm, số lần sai, thời gian khoá, thời hạn phiên / mã mời → hằng đầu `xac_thuc.py`.
- Thêm trường khi đăng ký → `dang_ky_quan_ly_kho` + form trong `ve_dang_ky`; muốn admin thấy thì thêm vào `phe_duyet.ds_tai_khoan` và `ve_tai_khoan_kh`.
- Thêm trạng thái / việc phê duyệt → `TEN_TRANG_THAI`, bảng `hop_le` trong `doi_trang_thai`, `cau_chan`, nút trong `ve_tai_khoan_kh`, `nhat_ky.TEN_HANH_DONG`.
- Đổi trang đầu của một vai trò → `TRANG_DAU` trong `web/js/ung_dung.js`.
- Đường dẫn nào cần đăng nhập / vai trò nào → tham số `Depends(...)` của hàm trong `ung_dung.py`.

## Giới hạn hiện tại
- `sai_lien_tiep` chỉ về 0 khi đăng nhập đúng; hết 5 phút khoá mà nhập sai tiếp thì bị khoá lại ngay.
- Không có "quên mật khẩu" qua email / SMS.
- Không có đăng ký admin qua web; tài khoản admin chỉ có trong dữ liệu mẫu hoặc do người vận hành tạo.
- `dang_ky_chu_hang` không xét trạng thái duyệt của kho; chủ hàng của kho chưa duyệt vẫn tạo được tài khoản nhưng bị `tai_khoan` chặn khi dùng.
- Chưa có chức năng xoá / khoá tài khoản xem hàng của một chủ hàng: chủ hàng đã có tài khoản thì không xoá được khỏi danh mục, chỉ để nguyên
  (chủ hàng không có mặt hàng không tính vào giới hạn của gói).
- Số "1 ngày làm việc" trong câu chờ duyệt là lời hứa vận hành; code chỉ cảnh báo admin khi kho chờ từ `NGAY_CHO_LAU` = 2 ngày
  (xem [16_kiem_tra_cuoi_ngay.md](16_kiem_tra_cuoi_ngay.md)).
