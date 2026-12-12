# Cổng nhà cung cấp

> **Ai dùng:** nhà cung cấp (không cần tài khoản); người quản lý kho gửi liên kết · **Gói cần:** liên kết chỉ sinh khi kho đặt đơn (cần `don_hang`); đường dẫn của cổng không kiểm gói · **Màn hình:** `#/ncc/<ma_lien_ket>` (trang công khai, không cần đăng nhập)

## Tính năng này làm gì
Khi kho đặt một đơn, app tạo một **liên kết riêng cho đúng đơn đó**. Kho gửi liên kết qua Zalo; nhà cung cấp mở ra là thấy danh sách hàng
và số lượng cần giao, chọn **ngày giao được**, ghi lời nhắn nếu cần (thiếu hàng, đổi mẫu…) rồi bấm xác nhận. Kho nhận chuông ngay, và
ngày giao này được dùng để tính hàng đang về, nên app không gợi ý đặt trùng. Nhà cung cấp không thấy giá vốn hay tồn kho của khách.

## Cách dùng
**Người quản lý kho** (mục **Đang về** ở `#/don`, xem [05_don_hang_va_mua_kem.md](05_don_hang_va_mua_kem.md)):
1. **Chép tin nhắn gửi Zalo**: tin soạn sẵn gồm danh sách hàng, số lượng và liên kết.
2. **✦ AI soạn tin** (gói có AI): AI viết lại tin cho tự nhiên, giữ nguyên hàng, số lượng và liên kết; không có AI thì trả câu mẫu.
3. **Chép liên kết cho nhà cung cấp**: chỉ chép đường dẫn `…/#/ncc/<ma_lien_ket>`.
4. **Xem như nhà cung cấp ↗**: mở cổng ở tab mới để xem đúng những gì nhà cung cấp thấy.

**Nhà cung cấp** (mở liên kết):
1. Trang "Cổng nhà cung cấp" ghi "Đơn đặt hàng gửi <tên nhà cung cấp>", từ khách nào, đặt ngày nào. Khung thu gọn **Hướng dẫn cho nhà cung cấp**
   lấy nội dung từ `HUONG_DAN.nha_cung_cap` (xem [19_huong_dan_su_dung.md](19_huong_dan_su_dung.md)).
2. Bảng **Hàng cần giao**: tên mặt hàng, số lượng, đơn vị, cùng nhãn trạng thái đơn.
3. Chọn **Ngày giao được** (không sớm hơn ngày đặt), ghi **Lời nhắn (thiếu hàng, đổi mẫu…)**, bấm **Xác nhận nhận đơn**.
4. Đổi ngày giao: mở lại liên kết, chọn ngày mới, bấm **Cập nhật ngày giao**.
5. Đơn đã về: trang báo "Hàng đã được nhận ngày …"; đơn đã huỷ: "Đơn này đã đóng, không cần làm gì thêm."

## Cách hoạt động

```mermaid
sequenceDiagram
  participant K as Kho (chu_kho.js)
  participant A as ung_dung.py
  participant D as dich_vu.py
  participant N as Nhà cung cấp (cac_ben.ve_nha_cung_cap)
  K->>A: POST /api/don-hang/{ma}/dat
  A->>D: dat_don → ma_lien_ket = secrets.token_urlsafe(16)
  K-->>N: gửi liên kết #/ncc/<ma_lien_ket> qua Zalo
  N->>A: GET /api/ncc/{ma_lien_ket} (không token)
  A->>D: don_cho_ncc(kho, ma_lien_ket)
  D-->>N: tên khách, tên NCC, trạng thái, ngày, dòng (tên, đơn vị, số lượng)
  N->>A: POST /api/ncc/{ma_lien_ket}/xac-nhan {ngay_giao, ghi_chu}
  A->>D: ncc_xac_nhan → trạng thái ncc_xac_nhan, ngay_giao_du_kien, ghi_chu_ncc
  A->>A: nhật ký "ncc_xac_nhan" + chuông kho (nguồn nhà cung cấp, #/don)
  A-->>N: đơn sau khi cập nhật
```

- **Định tuyến**: `web/js/ung_dung.js` xử lý `#/ncc/<liên kết>` trước bước kiểm tra đăng nhập: gọi `dat_giao_dien()` không có vai trò (giao diện "ấm")
  rồi `cac_ben.ve_nha_cung_cap(goc, ma_lien_ket)`. Trang có nút **Về trang đầu**.
- **Liên kết là chìa khoá** (`dich_vu.don_cho_ncc`): tìm `don_hang` theo `ma_lien_ket` trên kho dữ liệu trần (không qua `PhamVi`), đọc tên khách từ
  `khach` và tên nhà cung cấp theo `ma_kho` của chính đơn đó. Kết quả chỉ có: `ten_khach`, `ten_ncc`, `trang_thai`, `ten_trang_thai`, `ngay_dat`,
  `ngay_giao_du_kien`, `ngay_ve`, `ghi_chu_ncc`, `dong` (mỗi dòng `ten`, `don_vi`, `so_luong`). Không có `don_gia`, chủ hàng hay tồn kho.
- **Xác nhận** (`dich_vu.ncc_xac_nhan`): chỉ khi đơn đang về (`DON_DANG_VE`); ghi `trang_thai = "ncc_xac_nhan"`, `ngay_giao_du_kien`, `ghi_chu_ncc`.
  Xác nhận lại nhiều lần được (đổi ngày) cho tới khi kho ghi đã nhận.
- **Ảnh hưởng tới khuyến nghị**: `ngay_giao_du_kien` mới đổi số ngày tới khi hàng về trong `dich_vu._boi_canh` (hàng đang về). Đơn quá ngày giao
  mà chưa nhận hiện nhãn "Trễ hẹn" (`tre_hen` trong `ds_don`), nút "Ghi đã nhận hàng (đơn trễ hẹn)" trên thẻ mặt hàng và cảnh báo `don_tre` cuối ngày.
- **Nhật ký**: `ung_dung.ncc_xac_nhan` ghi `nk.ghi(...)` với người làm là `{"ten_nguoi": tên nhà cung cấp, "vai_tro": "nha_cung_cap"}` (không có
  `ma_tai_khoan`), kèm các chủ hàng có hàng trong đơn để họ thấy trong lịch sử. Xem [17_nhat_ky_giao_dich.md](17_nhat_ky_giao_dich.md).

## Quy tắc và ràng buộc
- Cổng nhà cung cấp là một trong các chỗ được dùng kho dữ liệu trần, tra theo `ma_lien_ket` (AGENTS.md mục 1.5).
- Liên kết sai, hoặc đơn nháp (chưa có liên kết): "Liên kết không đúng hoặc đơn đã bị xoá." (400).
- Đơn không còn chờ (đã về, đã huỷ): "Đơn này không còn chờ xác nhận."
- Ngày giao trước ngày đặt: "Ngày giao không thể trước ngày đặt."; ngày sai dạng: "Ngày giao '…' không hợp lệ. Dùng dạng năm-tháng-ngày, ví dụ 2026-11-24."
- Lời nhắn cắt ở 300 ký tự. Ngày giao do nhà cung cấp chọn có thể muộn bao nhiêu cũng được; không có giới hạn trên.
- Tin nhắn soạn (`/api/don-hang/{ma}/soan-tin`) chỉ cho đơn đang về: "Chỉ soạn tin cho đơn đã đặt (đang về)." Lượt AI được trừ theo gói (xem
  [11_tro_ly_ai.md](11_tro_ly_ai.md), [14_goi_dich_vu_va_thanh_toan.md](14_goi_dich_vu_va_thanh_toan.md)).

## API
| Phương thức | Đường dẫn | Ai / gói | Việc |
|---|---|---|---|
| GET | `/api/ncc/{ma_lien_ket}` | ai có liên kết, không đăng nhập | Xem đơn (`don_cho_ncc`) |
| POST | `/api/ncc/{ma_lien_ket}/xac-nhan` | ai có liên kết, không đăng nhập | `{ngay_giao, ghi_chu?}`; trả đơn đã cập nhật |
| POST | `/api/don-hang/{ma}/soan-tin` | chủ kho (`CHU_KHO`); AI khi gói có `ai` | Tin nhắn đặt hàng kèm liên kết `<gốc>/#/ncc/<ma_lien_ket>` |
| POST | `/api/don-hang/{ma}/dat` | `ghi("don_hang")` | Sinh `ma_lien_ket` khi đặt đơn |

## Dữ liệu
- `don_hang`: đọc `ma_lien_ket`, `ma_kho`, `ma_ncc`, `trang_thai`, `ngay_dat`, `ngay_giao_du_kien`, `ngay_ve`, `dong`; ghi `trang_thai`, `ngay_giao_du_kien`, `ghi_chu_ncc`.
- Đọc `khach` (`ten`), `nha_cung_cap` (`ten`), `mat_hang` (`ma_chu_hang`, để biết chủ hàng nào có hàng trong đơn); ghi `nhat_ky`, `thong_bao`.
- Dữ liệu mẫu có sẵn một đơn đang về với liên kết `demo-ncc-dau-moi` (`du_lieu_mau.nap`).

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`dich_vu.py`](../../may_chu/dich_vu.py) | `don_cho_ncc`, `ncc_xac_nhan`, `dat_don` (sinh `ma_lien_ket`), `DON_DANG_VE` | Nghiệp vụ |
| [`ung_dung.py`](../../may_chu/ung_dung.py) | `ncc_xem`, `ncc_xac_nhan`, `soan_tin`, `_goc_url` | Đường dẫn, nhật ký, chuông |
| [`cong_cu_ai.py`](../../may_chu/cong_cu_ai.py) | `tin_dat_hang_mau`, `CongCuKho.soan_tin_dat_hang` | Câu mẫu tin đặt hàng; công cụ của trợ lý |
| [`tro_ly_web.py`](../../tro_ly_ai/tro_ly_web.py) | `viet_lai` | AI viết lại tin, lỗi / không khoá thì trả câu mẫu |
| [`cac_ben.js`](../../web/js/cac_ben.js) | `ve_nha_cung_cap`, `mo_tin` | Trang cổng; ngăn kéo tin nhắn soạn sẵn |
| [`chu_kho.js`](../../web/js/chu_kho.js) | `tin_nhan`, `lien_ket_ncc`, `chep`, nút `tin` / `ai_tin` / `lk` trong `ve_don` | Kho chép tin, chép liên kết |
| [`ung_dung.js`](../../web/js/ung_dung.js) | định tuyến `trang === "ncc"`, `dat_giao_dien` | Mở cổng không cần đăng nhập |
| [`huong_dan_noi_dung.js`](../../web/js/huong_dan_noi_dung.js) | `HUONG_DAN.nha_cung_cap` | Khung hướng dẫn trên trang đơn |

## Kiểm thử
- `tests/test_may_chu.py::test_vong_doi_don_hang_va_cong_nha_cung_cap`: cổng mở không cần đăng nhập, không lộ `don_gia`, liên kết sai → 400,
  ngày giao trước ngày đặt → 400, xác nhận đổi trạng thái và ngày giao.
- `tests/test_nhat_ky_kiem_tra.py::test_nhat_ky_kiem_kho_va_nha_cung_cap`: xác nhận qua `demo-ncc-dau-moi` ghi nhật ký vai trò `nha_cung_cap`, `ma_tai_khoan` rỗng.
- `tests/test_tro_ly_web.py::test_api_ban_tin_chat_va_soan_tin`: soạn tin đặt hàng (client AI giả).

## Muốn sửa thì
- Thêm / bớt thông tin nhà cung cấp thấy → `dich_vu.don_cho_ncc` (giữ nguyên: không lộ giá vốn, tồn kho).
- Đổi luật xác nhận (ví dụ cho nhà cung cấp báo thiếu từng dòng) → `dich_vu.ncc_xac_nhan` + `ve_nha_cung_cap`.
- Đổi chuông / nhật ký khi xác nhận → `ung_dung.ncc_xac_nhan`.
- Đổi câu tin nhắn → `tin_nhan` (`chu_kho.js`, nút "Chép tin nhắn") và `cong_cu_ai.tin_dat_hang_mau` (nút AI).
- Đổi hướng dẫn trên trang → `HUONG_DAN.nha_cung_cap`.

## Giới hạn hiện tại
- Liên kết không hết hạn và không thu hồi được; ai có liên kết đều xác nhận / đổi ngày được. Đơn đã huỷ hoặc đã về vẫn mở xem được.
- Nhà cung cấp chỉ báo ngày giao và lời nhắn: không sửa số lượng, không từ chối đơn trong app.
- Tính năng `cong_ncc` có trong `goi_dich_vu.TINH_NANG` nhưng không đường dẫn nào kiểm nó (không có `ghi("cong_ncc")`); cổng có hay không thực tế
  phụ thuộc gói có `don_hang` để đặt đơn.
- Tin nhắn ở nút "Chép tin nhắn gửi Zalo" được ghép trong trình duyệt (`tin_nhan`), khác câu mẫu của máy chủ (`tin_dat_hang_mau`).
