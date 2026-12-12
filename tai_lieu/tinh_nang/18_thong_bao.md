# Thông báo (chuông)

> **Ai dùng:** người quản lý kho, chủ sạp, admin · **Gói cần:** không · **Màn hình:** chuông ở đầu trang (ngăn kéo), không có màn hình riêng; admin gửi ở `#/thong-bao`

## Tính năng này làm gì
Mỗi người có chuông thông báo riêng theo vai trò: kho biết chủ sạp vừa gửi yêu cầu, nhà cung cấp vừa xác nhận đơn, admin vừa duyệt hay gia hạn;
chủ sạp biết hàng của mình vừa được nhập, xuất, kiểm kho hay đặt thêm; admin biết có kho mới chờ duyệt, có tiền chờ xác nhận, kết quả kiểm tra cuối ngày.
Mỗi thông báo có màu theo người gây ra việc đó, bấm vào thì mở đúng màn hình cần làm.

## Cách dùng
- Bấm chuông (`#chuong`) để mở ngăn kéo: số chưa đọc hiện trên chuông (quá 99 thì "99+"); đầu ngăn có chú giải màu (`chu_giai_nguon`).
- Mỗi dòng: tiêu đề, nhãn nguồn có màu, nhãn loại, giờ, người gửi, nội dung. Bấm dòng có liên kết → đánh dấu đã đọc và mở màn hình đó;
  dòng không có liên kết → chỉ đánh dấu đã đọc. Nút "Đánh dấu đã đọc tất cả (N)".
- Admin có thêm khối "Cần xử lý" (tài khoản chờ duyệt, thanh toán chờ xác nhận, kho hết hạn trong 7 ngày, liên hệ chưa xử lý; mỗi mục là nút dẫn tới màn hình),
  tab "Toàn bộ hoạt động" (lọc theo màu, liên kết sang Lịch sử giao dịch), và số đỏ trên mục menu `tai-khoan-kh`, `thanh-toan`.
- Admin gửi thông báo ở `#/thong-bao` (`ve_thong_bao_qt`): chọn "Tất cả kho" hoặc một kho, tiêu đề, nội dung; bảng "Đã gửi" có số người đã đọc.
- Kho chưa được duyệt vẫn thấy thông báo của mình ngay trên màn hình chờ duyệt (`ve_cho_duyet`).

## Cách hoạt động

```mermaid
flowchart LR
  subgraph Gui["Nơi gửi"]
    U["ung_dung.py (đăng ký, thanh toán, duyệt,<br/>nhập / xuất / kiểm kho / đơn, yêu cầu chủ sạp)"]
    PD["phe_duyet.doi_trang_thai"]
    KT["kiem_tra.chay"]
    AG["thong_bao.admin_gui"]
  end
  U & PD & KT & AG -->|"gui / gui_chu_hang"| B[("bảng thong_bao")]
  B -->|"cua_toi(kho, tk)"| API["GET /api/thong-bao"] --> C["chuong.js: gan, mo"]
  C -->|"POST /api/thong-bao/da-doc"| B
```

- `gui(kho, nguoi_nhan, tieu_de, noi_dung, loai, hn, ma_kho, lien_ket, nguoi_gui="Hệ thống", nguon, ma_chu_hang)` thêm một bản ghi
  (tiêu đề cắt 150, nội dung cắt 2.000 ký tự, `da_doc: []`, `stt` để xếp cùng giây). Không truyền `nguon` thì: `nguoi_gui` = "Hệ thống" → `he_thong`,
  ngược lại → `quan_tri`.
- `gui_chu_hang(kho, ma_kho, ma_chu_hang, ..., nguoi_gui, nguon="chu_kho", lien_ket="#/lich-su")`: báo một chủ sạp; KHÔNG gửi khi `ma_chu_hang` rỗng
  hoặc là phần hàng của chính chủ kho.
- Người nhận (`nguoi_nhan`) và ai đọc được (`_cua`):

  | `nguoi_nhan` | Ai thấy |
  |---|---|
  | `quan_tri` | mọi admin |
  | `kho` (+ `ma_kho`) | người quản lý kho đó |
  | `tat_ca_kho` | mọi người quản lý kho |
  | `chu_hang` (+ `ma_kho`, `ma_chu_hang`) | đúng chủ sạp đó |

- `cua_toi` xếp mới nhất trước, trả 50 dòng, `chua_doc`, và mỗi dòng có `da_doc` (theo mã tài khoản), `nguon`, `ten_nguon`, `ten_loai`.
  Với admin, `/api/thong-bao` tính thêm `can_xu_ly` tại chỗ: `cho_duyet`, `thanh_toan_cho`, `sap_het_han` (0–7 ngày), `lien_he`.
- `danh_dau_da_doc(kho, tk, ma=None)`: thêm mã tài khoản vào `da_doc` của một thông báo hoặc tất cả của mình.
- `hoat_dong(kho, nguon, ma_kho, gioi_han=200)`: luồng cho admin, gộp nhật ký mọi kho (trừ `dang_nhap`, nguồn = vai trò người làm) với thông báo
  nguồn `he_thong` gửi admin; đếm theo nguồn rồi mới lọc.
- `admin_gui`: `doi_tuong` rỗng / `tat_ca` → `tat_ca_kho`, ngược lại một `ma_kho`; loại `chung`; ghi nhật ký `gui_thong_bao`. `da_gui` liệt kê
  thông báo loại `chung` kèm `so_da_doc`, `gui_toi`.

**Màu theo nguồn** (`NGUON` trong `thong_bao.py` và `web/js/nen_tang.js`, lớp `.ng-*` trong `web/kieu.css`):

| `nguon` | Tên | Màu | Lớp |
|---|---|---|---|
| `he_thong` | Hệ thống | vàng | `.ng-he_thong` |
| `chu_hang` | Chủ sạp | xanh dương | `.ng-chu_hang` |
| `chu_kho` | Chủ kho | tím | `.ng-chu_kho` |
| `quan_tri` | Admin | xanh lá | `.ng-quan_tri` |
| `nha_cung_cap` | Nhà cung cấp | cam | `.ng-nha_cung_cap` |

Mỗi lớp đặt biến `--ng`, `--ng-nen`, `--ng-chu`; `.nhan-mau[class*="ng-"]` tô nhãn, `.vien-ng` kẻ vạch màu bên trái dòng, `.cham` là chấm màu.
`nhan_nguon(n)` và `chu_giai_nguon()` trong `nen_tang.js` dựng nhãn và chú giải. Lịch sử giao dịch dùng cùng bảng màu theo vai trò người làm.

**Ai nhận gì** (nơi gửi):

| Người nhận | Sự việc (loại) | Nguồn | Nơi gửi |
|---|---|---|---|
| Admin | Tài khoản mới chờ duyệt (`dang_ky`) | hệ thống | `/api/dang-ky` |
| Admin | Yêu cầu thanh toán mới (`thanh_toan`), liên hệ gói Doanh nghiệp (`lien_he`) | hệ thống | `/api/goi-cua-toi/yeu-cau`, `/api/lien-he` |
| Admin | Kiểm tra cuối ngày (`kiem_tra`), báo cáo doanh số ngày (`bao_cao`) | hệ thống | `kiem_tra.chay` |
| Kho | Được duyệt / từ chối / khoá / mở khoá (`tai_khoan`) | admin | `phe_duyet.doi_trang_thai` |
| Kho | Gói được gia hạn / kích hoạt (`goi`), thanh toán bị từ chối (`thanh_toan`) | admin | `qt_gia_han`, `qt_xac_nhan`, `qt_tu_choi` |
| Kho / mọi kho | Thông báo chung (`chung`) | admin | `admin_gui` |
| Kho | Chủ sạp gửi yêu cầu (`yeu_cau`), chủ sạp trả lời đề xuất (`don`) | chủ sạp | `yeu_cau_chu_hang`, `tra_loi_de_xuat` |
| Kho | Nhà cung cấp xác nhận đơn (`don`) | nhà cung cấp | `ncc_xac_nhan` |
| Kho | Điểm cần xem sau kiểm tra cuối ngày (`kiem_tra`) | hệ thống | `kiem_tra.chay` |
| Kho | "Admin nhắc: …" một điểm của kiểm tra cuối ngày, bấm mở màn hình cần sửa (`kiem_tra`) | admin | `kiem_tra.nhac` |
| Chủ sạp | Hàng đã nhập kho, đã ghi xuất / bán, kiểm kho, sắp hết hạn (`hang`) | chủ kho | `them_lo`, `ghi_so_ban`, `sua_lo`, `bao_het_han` |
| Chủ sạp | Kho đặt thêm / nhận hàng / huỷ đơn có hàng của mình, đề nghị duyệt, ghi thay, bỏ đề xuất, hỏi lại (`don`) | chủ kho | `_nk_don`, `gui_duyet`, `ghi_thay`, `sua_don`, `nhan_yeu_cau` |
| Chủ sạp | Kho trả lời yêu cầu, bỏ hàng đã yêu cầu khỏi đơn (`yeu_cau`) | chủ kho | `_bao_tra_loi`, `_bao_mo_lai` |
| Chủ sạp | Điểm bất thường về hàng của mình (`kiem_tra`) | hệ thống | `kiem_tra.chay` |
| Chủ sạp | "Admin nhắc: …" điểm về hàng / đề xuất của mình, mở `#/hang-cua-toi` (`kiem_tra`) | admin | `kiem_tra.nhac` |

## Quy tắc và ràng buộc
- Thông báo riêng từng vai trò: chủ sạp chỉ nhận thông báo có `ma_chu_hang` của mình; thông báo của chủ sạp không lẫn sang chủ kho và ngược lại.
- Việc cần người nhận làm (duyệt đề xuất, trả lời yêu cầu) phải có `lien_ket` dẫn tới màn hình có nút (ví dụ `#/hang-cua-toi`, `#/kho`, `#/don`).
- `/api/thong-bao` và `/api/thong-bao/da-doc` dùng `tai_khoan_tho`: kho chưa duyệt vẫn đọc được (để thấy kết quả duyệt).
- Admin gửi thiếu tiêu đề hoặc nội dung (dưới 3 ký tự) → 400 "Cần nhập tiêu đề và nội dung thông báo."; kho không tồn tại → 400.
- Chèn chữ vào HTML luôn qua `e()`.

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/thong-bao` | đã đăng nhập (`tai_khoan_tho`) | Thông báo của tôi; admin thêm `can_xu_ly` |
| POST | `/api/thong-bao/da-doc` | đã đăng nhập (`tai_khoan_tho`) | `{ma}` một thông báo, rỗng = tất cả; trả `so` |
| POST | `/api/quan-tri/thong-bao` | `QUAN_TRI` | Gửi `{doi_tuong, tieu_de, noi_dung}` |
| GET | `/api/quan-tri/thong-bao/da-gui` | `QUAN_TRI` | Thông báo chung đã gửi + danh sách kho |
| GET | `/api/quan-tri/hoat-dong` | `QUAN_TRI` | Luồng hoạt động mọi kho (`nguon`, `ma_kho`) |

## Dữ liệu
Bảng `thong_bao`: `ma`, `nguoi_nhan`, `ma_kho`, `ma_chu_hang`, `tieu_de`, `noi_dung`, `loai` (khoá của `LOAI`), `lien_ket`, `luc`, `nguoi_gui`,
`nguon`, `da_doc` (danh sách mã tài khoản), `stt`. Luồng hoạt động đọc thêm `nhat_ky` (xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md)).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`thong_bao.py`](../../may_chu/thong_bao.py) | `LOAI`, `NGUON`, `gui`, `gui_chu_hang`, `_cua`, `_nguon`, `cua_toi`, `danh_dau_da_doc`, `hoat_dong`, `admin_gui`, `da_gui` | Gửi, đọc, đánh dấu, luồng admin |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `thong_bao`, `thong_bao_da_doc`, `qt_gui_thong_bao`, `qt_thong_bao_da_gui`, `qt_hoat_dong` + các chỗ gọi `tbao.gui` / `tbao.gui_chu_hang` | Đường dẫn, nơi gửi |
| [`kiem_tra.py`](../../may_chu/kiem_tra.py) · [`phe_duyet.py`](../../may_chu/phe_duyet.py) | `chay`, `nhac` · `doi_trang_thai` | Nơi gửi ngoài `ung_dung.py` |
| [`chuong.js`](../../web/js/chuong.js) | `gan`, `mo`, `ve_dem`, `ve_hoat_dong`, `MENU_DEM`, `TEN_CAN` | Chuông, ngăn kéo, số trên menu admin |
| [`nen_tang.js`](../../web/js/nen_tang.js) | `NGUON`, `nhan_nguon`, `chu_giai_nguon` | Nhãn và chú giải màu |
| [`kieu.css`](../../web/kieu.css) | `.ng-he_thong`, `.ng-chu_hang`, `.ng-chu_kho`, `.ng-quan_tri`, `.ng-nha_cung_cap`, `.vien-ng`, `.cham` | Màu theo nguồn |
| [`quan_tri.js`](../../web/js/quan_tri.js) | `ve_thong_bao_qt` | Admin gửi thông báo |

## Kiểm thử
`tests/test_nhat_ky_kiem_tra.py`: `test_admin_gui_thong_bao`, `test_thong_bao_rieng_tung_vai_tro_va_mau_theo_nguon`, `test_chu_sap_gui_yeu_cau_cho_kho`,
`test_admin_thay_toan_bo_hoat_dong_theo_mau`, `test_kiem_tra_cuoi_ngay_tim_diem_bat_thuong_va_bao`.

## Muốn sửa thì
- Báo thêm một việc → gọi `tbao.gui(...)` (kho / admin) hoặc `tbao.gui_chu_hang(...)` (chủ sạp) ngay sau thao tác trong `ung_dung.py`; chọn `loai` có trong `LOAI`
  (thêm loại mới thì thêm vào `LOAI`), đặt `nguon` đúng người gây ra việc và `lien_ket` tới màn hình có nút.
- Thêm nguồn / đổi màu → `NGUON` ở cả `thong_bao.py` và `nen_tang.js`, lớp `.ng-<nguồn>` trong `kieu.css`, `TEN_VAI` trong `nhat_ky.py`.
- Đổi số "Cần xử lý" của admin → `thong_bao` trong `ung_dung.py` và `TEN_CAN`, `MENU_DEM` trong `chuong.js`.

## Giới hạn hiện tại
- Chỉ trong app: chưa gửi email / Zalo thật (docstring `thong_bao.py`).
- Chuông chỉ tải 50 thông báo mới nhất; không xoá được thông báo; số chưa đọc chỉ cập nhật mỗi lần vẽ màn hình (`chuong.gan` gọi trong `ve()` của `ung_dung.js`), không đẩy thời gian thực.
- `tat_ca_kho` chỉ tới người quản lý kho, không tới chủ sạp.
- Luồng hoạt động admin chỉ lấy 200 dòng mới nhất.
