# AGENTS.md: đọc file này TRƯỚC mỗi lần chỉnh sửa hoặc chạy test

**SmartStock AI** gợi ý nhập hàng cho **kho dịch vụ giữ hàng của nhiều tiểu thương** (hàng có hạn dùng, có mùa vụ): *còn bao
nhiêu, có cần đặt không, đặt bao nhiêu, muộn nhất ngày nào*. Dự án gồm:

- **Ứng dụng web** (sản phẩm): FastAPI `may_chu/` + giao diện `web/`, nhiều vai trò, lưu MongoDB. Xem **mục 1**.
- **Lõi tính toán** `tinh_toan/` (dự báo, SS / ROP / Q*, mô phỏng) và **tầng AI** `tro_ly_ai/` dùng cho ứng dụng web.
- **Phần nghiên cứu** `nghien_cuu/` (mô phỏng so sánh chính sách, số liệu và hình cho bài thi). Xem mục 3.

Bản Streamlit cũ (`app.py`, `giao_dien/`) đã bỏ ở V1.2; nếu cần xem lại thì lấy từ lịch sử git (commit `4a889b8`).

| Cần biết | Đọc ở đâu |
|---|---|
| Cách làm việc, quy tắc, sửa gì ở đâu | file này |
| Đặc tả sản phẩm, mô hình kinh doanh | [tai_lieu/DAC_TA_V1.1.md](tai_lieu/DAC_TA_V1.1.md) |
| Thuật toán, tham số, kết quả số, lịch sử chỉnh sửa | [tai_lieu/DU_AN.md](tai_lieu/DU_AN.md) |
| Cơ sở khoa học (tài liệu tham khảo) | [tai_lieu/NGHIEN_CUU_HANG_THUC_PHAM.md](tai_lieu/NGHIEN_CUU_HANG_THUC_PHAM.md) |
| Cách chạy cho người dùng | [README.md](README.md) |

---

## 1. Ứng dụng web

Chạy: `python -m uvicorn may_chu.ung_dung:app --port 8600`.

### 1.1 Sơ đồ tầng (tầng trên chỉ gọi tầng dưới)

```mermaid
flowchart TD
  subgraph WEB["web/ (trình duyệt)"]
    UD["js/ung_dung.js<br/>định tuyến, MENU theo vai trò + gói"] --> CKJ["js/chu_kho.js<br/>6 màn hình người quản lý kho"]
    UD --> TK["js/tai_khoan.js<br/>đăng nhập, đăng ký, mã mời, bảng giá, gói dịch vụ"]
    UD --> TLJ["js/tro_ly.js<br/>trợ lý AI nổi, thẻ đề xuất"]
    UD --> CB["js/cac_ben.js<br/>chủ hàng, admin, nhà cung cấp"]
    UD --> QTJ["js/quan_tri.js<br/>admin: tổng quan, kiểm tra cuối ngày, dữ liệu, phê duyệt, gửi thông báo"]
    UD --> LSJ["js/lich_su.js + js/chuong.js<br/>lịch sử giao dịch, chuông thông báo"]
    UD --> HD["js/huong_dan.js<br/>hướng dẫn (chỉ quản lý kho)"]
    CKJ --> CT["js/chi_tiet.js + js/bieu_do.js"]
    CB --> CT
    CKJ --> NT["js/nen_tang.js: goi() API, định dạng, thẻ 3 câu"]
  end
  NT -->|"/api/... + Bearer token"| API
  subgraph MC["may_chu/ (FastAPI)"]
    API["ung_dung.py<br/>đường dẫn + kiểm tra vai trò, gói"] --> XT["xac_thuc.py<br/>mật khẩu, phiên, đăng ký, mã mời"]
    API --> GDV["goi_dich_vu.py<br/>giá theo số chủ hàng, quyền theo gói, lượt AI, thanh toán, báo cáo admin"]
    API --> CC["cong_cu_ai.py<br/>công cụ AI + câu mẫu"]
    API --> NK["nhat_ky.py · thong_bao.py · phe_duyet.py · kiem_tra.py<br/>nhật ký chỉ ghi thêm, thông báo, duyệt tài khoản, kiểm tra cuối ngày"]
    API --> DV["dich_vu.py<br/>nghiệp vụ, câu chữ"]
    CC --> DV
    DV --> KDL["kho_du_lieu.py<br/>PhamVi(ma_kho) → MongoDB / file"]
    DM["du_lieu_mau.py"] --> DV
  end
  API --> ND["tro_ly_ai/nhan_dien.py<br/>ảnh, giải thích"]
  API --> TLW["tro_ly_ai/tro_ly_web.py<br/>chat có công cụ, viết lại văn bản"]
  TLW --> TL
  NC["nghien_cuu/pipeline.py<br/>mô phỏng cho bài thi"] --> LOI
  DM --> NC
  DV --> DB1["tinh_toan/du_bao_ai.py"]
  DV --> KN["tinh_toan/khuyen_nghi.py"]
  DV --> NG["tinh_toan/nganh.py"]
  DB1 --> LOI["tinh_toan/loi.py"]
  KN --> LOI
  ND --> TL["tro_ly_ai/ket_noi.py (khoá API, client, lỗi tiếng Việt)"]
```

### 1.2 Luồng một yêu cầu "tổng quan kho"

```mermaid
sequenceDiagram
  participant W as web (chu_kho.js)
  participant A as ung_dung.py
  participant D as dich_vu.py
  participant K as PhamVi(ma_kho)
  participant T as tinh_toan
  W->>A: GET /api/tong-quan (token)
  A->>A: xac_thuc.nguoi_dung → vai trò, ma_kho
  A->>D: tong_quan(PhamVi, hôm nay, chủ hàng?)
  D->>K: mặt hàng, sổ bán, lô, đơn đang về, nhà cung cấp
  D->>T: du_bao_ai.du_bao (nhớ theo nội dung sổ bán)
  D->>T: khuyen_nghi.tinh → SS, ROP, Q*, ngày đặt muộn nhất
  D-->>A: KPI + mỗi mặt hàng 3 câu (tình trạng, việc, lý do)
  A-->>W: JSON
```

### 1.3 Vòng đời đơn hàng

```mermaid
stateDiagram-v2
  [*] --> nhap: tao_don_nhap (gộp theo nhà cung cấp)
  nhap --> da_dat: dat_don (chủ kho xác nhận, sinh liên kết)
  da_dat --> ncc_xac_nhan: ncc_xac_nhan (qua liên kết, báo ngày giao)
  da_dat --> da_ve: nhan_don
  ncc_xac_nhan --> da_ve: nhan_don (tạo lô, ghi ngày về → lead time)
  nhap --> [*]: huy_don
  da_dat --> huy
  ncc_xac_nhan --> huy
```
Đơn ở `da_dat` / `ncc_xac_nhan` được tính là **hàng đang về**.

### 1.4 Muốn sửa X thì vào đâu

| Cần sửa | File / vị trí |
|---|---|
| Thêm / đổi màn hình, thứ tự menu của một vai trò | `web/js/ung_dung.js` (`MENU`, `TRANG_DAU`) + hàm `ve_*` trong `chu_kho.js` / `cac_ben.js` / `quan_tri.js` |
| Thẻ "3 câu hỏi", định dạng số / ngày, thông báo, ngăn kéo | `web/js/nen_tang.js` |
| Câu chữ tình trạng / việc nên làm / lý do / rủi ro | `may_chu/dich_vu.py` (`_loi_noi`) |
| Nội dung hướng dẫn và các sơ đồ trong app | `web/js/huong_dan.js` (hằng `BUOC`, `LAN`, `TINH`, `TANG` ở đầu file) |
| Màu, cỡ chữ, bố cục | `web/kieu.css` (biến ở `:root`) |
| Công thức SS / ROP / Q* / ngày đặt muộn nhất, what-if CSL, đo CSL thực tế | `tinh_toan/khuyen_nghi.py` |
| Mô hình dự báo, so sánh WAPE, phương sai | `tinh_toan/du_bao_ai.py` |
| Thêm ngành, ngày sự kiện, tham số mặc định | `tinh_toan/nganh.py` (`GOI`) |
| Ước lượng số ngày hàng về từ đơn đã nhận | `khuyen_nghi.uoc_luong_lead_time` · `dich_vu.lead_time_ncc` |
| Kiểm tra dữ liệu nhập, thông báo lỗi tiếng Việt | `may_chu/dich_vu.py` (`_so`, `_mat_hang_hop_le`, `LoiNhap`) · file doanh số: `tinh_toan/loi.py` (`chuan_hoa_ban_hang`) |
| Thêm đường dẫn API, quyền của vai trò | `may_chu/ung_dung.py` (`CHU_KHO`, `XEM_KHO`, `QUAN_TRI`) |
| Đăng nhập, mật khẩu, khoá khi sai, phiên, đăng ký, mã mời | `may_chu/xac_thuc.py` (`SO_VONG_BAM`, `SAI_TOI_DA`, `NGAY_PHIEN`, `NGAY_MA_MOI`) |
| Trang đăng nhập / đăng ký / bảng giá / gói dịch vụ / đổi mật khẩu | `web/js/tai_khoan.js` |
| Giá, tính năng của từng gói, giới hạn mặt hàng / chủ hàng, lượt AI, ngày dùng thử | `may_chu/goi_dich_vu.py` (`GOI`, `TINH_NANG`, `NGAY_DUNG_THU`, `CHI_PHI_LUOT_AI`) |
| Cách đếm "chủ hàng đang gửi", kiểm giới hạn khi thêm / sửa mặt hàng | `goi_dich_vu.py` (`chu_hang_dang_gui`, `kiem_them_mat_hang`) |
| Đếm và chặn lượt AI | `goi_dich_vu.py` (`luot_ai`, `tieu_luot_ai`) · `ung_dung.py` (`_tieu_luot_ai`, gọi ở chat, nhận diện, giải thích, bản tin, soạn tin) |
| Trang admin Tổng quan thu nhập, Dữ liệu kho & chủ hàng | `goi_dich_vu.py` (`bao_cao_tong`, `du_lieu_khach`) · `web/js/quan_tri.js` |
| Duyệt / từ chối / khoá tài khoản bên mua, thông tin admin thấy | `may_chu/phe_duyet.py` · chặn kho chưa duyệt ở `ung_dung.tai_khoan` (`tai_khoan_tho` cho /toi, thông báo) · `quan_tri.js` (`ve_tai_khoan_kh`) · `tai_khoan.js` (`ve_cho_duyet`) |
| Nhật ký giao dịch: thêm việc mới cần ghi, ai xem được dòng nào | `may_chu/nhat_ky.py` (`TEN_HANH_DONG`, `NHOM`, `xem`) · gọi `_nk(...)` ngay sau thao tác trong `ung_dung.py` · `web/js/lich_su.js`. Không thêm hàm sửa / xoá nhật ký |
| Thông báo riêng từng vai trò (ai nhận gì), màu theo nguồn (vàng hệ thống, xanh dương chủ sạp, tím chủ kho, xanh lá admin, cam nhà cung cấp) | `may_chu/thong_bao.py` (`gui`, `gui_chu_hang`, `hoat_dong`) · nơi gửi: `ung_dung.py` (đăng ký, thanh toán, duyệt, nhập / xuất / kiểm kho / đơn → chủ sạp, yêu cầu chủ sạp → chủ kho), `kiem_tra.chay` · màu: `NGUON`, `nhan_nguon` trong `web/js/nen_tang.js`, lớp `.ng-*` trong `kieu.css` · chuông: `web/js/chuong.js` |
| Luật kiểm tra cuối ngày, giờ chạy tự động | `may_chu/kiem_tra.py` (`_kho`, `_he_thong`, `bao_cao_ngay`) · luồng chạy ở `ung_dung._kiem_tra_tu_dong` (`SMARTSTOCK_GIO_KIEM_TRA`, tắt bằng `SMARTSTOCK_KIEM_TRA_TU_DONG=0`) |
| Đường dẫn nào cần tính năng gì của gói | `may_chu/ung_dung.py` (`ghi("…")`, `dung("…")`) · menu: cột thứ 5 của `MENU` trong `web/js/ung_dung.js` |
| Thanh toán: yêu cầu mua gói, admin xác nhận, tài khoản nhận tiền | `goi_dich_vu.py` (`tao_yeu_cau`, `xac_nhan_thanh_toan`, `thong_tin_chuyen_khoan`) · `cac_ben.js` (`ve_thanh_toan`) |
| Trợ lý AI: lời dặn, danh sách công cụ | `tro_ly_ai/tro_ly_web.py` (`HE_THONG_KHO`, `HE_THONG_QUAN_TRI`, `CONG_CU_KHO`, `CONG_CU_QUAN_TRI`) |
| Trợ lý AI: công cụ làm gì, thẻ đề xuất gọi đường dẫn nào | `may_chu/cong_cu_ai.py` (`CongCuKho`, `CongCuQuanTri`) · danh sách được phép: `DUONG_DUOC_PHEP` trong `web/js/tro_ly.js` |
| Câu mẫu khi không có AI: bản tin, tin đặt hàng, tin nhắc gia hạn | `may_chu/cong_cu_ai.py` (`ban_tin_mau`, `tin_dat_hang_mau`, `tin_nhac_gia_han_mau`) |
| Nơi lưu, thêm bảng dữ liệu | `may_chu/kho_du_lieu.py` · tên bảng trong `du_lieu_mau.BANG` |
| Dữ liệu mẫu, tài khoản mẫu + mật khẩu demo, nâng cấp dữ liệu V1.1 | `may_chu/du_lieu_mau.py` (`DINH_DANH_DEMO`, `MAT_KHAU_DEMO`, `nang_cap`) |
| Nhận diện ảnh: lời dặn, ngưỡng tự tin | `tro_ly_ai/nhan_dien.py` (`LOI_DAN`, `NGUONG_*`) |

### 1.5 Quy tắc của bản web

- Phụ thuộc: `web → may_chu → tro_ly_ai → tinh_toan`. `tinh_toan/` không import `fastapi`; `dich_vu.py` không import `fastapi`
  (kiểm thử bằng hàm thường); `ung_dung.py` không chứa công thức.
- **Cách ly dữ liệu**: tầng dịch vụ chỉ đọc / ghi qua `PhamVi(kho, ma_kho)`. Chỉ các chỗ sau được dùng kho dữ liệu trần: tài khoản
  (`xac_thuc`: đăng nhập, đăng ký, kiểm tra mã mời), quản trị (`goi_dich_vu`: khách, gia hạn, thanh toán, liên hệ, báo cáo thu nhập,
  dữ liệu kho & chủ hàng — chỉ thông tin gói, tiền dịch vụ và SỐ ĐẾM / mức hoạt động), `phe_duyet`, `thong_bao`, `nhat_ky`,
  `kiem_tra` (admin xem mọi kho để duyệt, báo và kiểm tra) và cổng nhà cung cấp (tra theo `ma_lien_ket`).
- Chủ hàng chỉ **xem** mặt hàng có `ma_chu_hang` của mình và chỉ **gửi yêu cầu** cho kho (`/api/yeu-cau-chu-hang`). Admin xem nhật ký và số
  lượng xuất / nhập (để kiểm tra) nhưng không bao giờ thấy giá vốn, giá bán, giá trị tồn hay mật khẩu.
- **Đăng nhập (V1.2)**: hai cổng tách riêng (`/api/dang-nhap` cho quản lý kho + chủ hàng, `/api/quan-tri/dang-nhap` cho admin). Mật khẩu
  chỉ lưu dạng băm (`xac_thuc.bam_mat_khau`); không bao giờ trả `mat_khau_bam` ra API. Tài khoản mẫu có `demo: True` và bị chặn khi
  `SMARTSTOCK_DEMO=0`. Hướng dẫn & sơ đồ chỉ có trong `MENU.chu_kho`.
  Token phiên lưu ở `sessionStorage` (`dat_token` trong `nen_tang.js`): mỗi tab một tài khoản, đóng tab phải đăng nhập lại; đừng đổi lại
  `localStorage` (mọi tab dùng chung một tài khoản, mở nhiều tài khoản để thử sẽ lẫn nhau).
- **Gói dịch vụ**: mọi đường dẫn GHI của người quản lý kho phải đi qua `ghi()` (gói hết hạn → chỉ xem) hoặc `ghi("tính_năng")`;
  tính năng chỉ đọc nhưng thuộc gói (AI) dùng `dung("ai")`. Thiếu quyền ném `goi_dich_vu.LoiGoi` → 403 `{"loi", "can_nang_cap": true}`.
  Giao diện ẩn / khoá theo `tt.toi.goi.tinh_nang` (`co()`, `khoa_goi()` trong `nen_tang.js`) nhưng máy chủ mới là nơi chặn thật.
- **Trợ lý AI**: AI không tự ghi. Công cụ `de_xuat_*` chỉ trả thẻ; người dùng bấm Xác nhận thì giao diện gọi đường dẫn API thường
  (thêm đường dẫn mới cho thẻ đề xuất thì phải thêm vào `DUONG_DUOC_PHEP`). Công cụ admin chỉ đọc `goi_dich_vu`, không đọc số liệu kho.
  Không có khoá / lỗi API: `tro_ly_web.viet_lai` trả câu mẫu, `tro_ly_web.tro_ly` trả `san_sang: False`.
- Giao diện không tự tính công thức tồn kho: mọi con số và câu chữ đến từ API. Thuật ngữ kỹ thuật (ROP, SS, EOQ, CSL) chỉ hiện
  trong mục "Xem chi tiết"; ngoài đó dùng tên thường (mức báo đặt hàng, hàng dự phòng, mức yên tâm, số ngày hàng về).
- Người dùng nhập sai: ném `dich_vu.LoiNhap("câu tiếng Việt")` → API trả 400 `{"loi": ...}` → giao diện hiện nguyên văn.
- Ngày lưu dạng chuỗi `YYYY-MM-DD`. "Hôm nay" lấy từ `dich_vu.hom_nay()` (test đặt `SMARTSTOCK_HOM_NAY`).
- Dữ liệu SmartStock ở MongoDB database `smartstock_ai` (đổi bằng `SMARTSTOCK_MONGO_URI`). Test và chạy thử dùng `KhoTep()` trong
  bộ nhớ hoặc `SMARTSTOCK_THU_MUC` tới thư mục tạm; **không** chạy `du_lieu_mau --lam-lai` trên dữ liệu thật khi chưa hỏi.
- Test máy chủ không gọi dịch vụ AI thật (client giả, hoặc thay `ket_noi.doc_cau_hinh`).
- JavaScript thuần dạng module, không thêm thư viện ngoài hay bước build. Chèn dữ liệu vào HTML luôn qua hàm `e()` (thoát ký tự).
- Sửa giao diện web thì mở app xem đúng màn hình đó, cả ở bề ngang di động (375 px).

---

---

## 2. Workflow mỗi lần chỉnh sửa (làm đúng thứ tự)

1. **Xác định chỗ sửa**: tra bảng 1.4 (ứng dụng web) hoặc 3.2 (lõi tính toán, nghiên cứu); chỉ mở file liên quan.
2. **Chạy test làm mốc**: `python -m pytest tests -q`, ghi lại số test đang qua (hiện tại: **112**).
3. **Sửa** theo quy tắc ở mục 1.5 và 4. Thay đổi nhỏ, đúng tầng; không đổi tên hàm công khai nếu không cần (test, trợ lý AI và
   giao diện gọi theo tên).
4. **Thêm / cập nhật test** cho hành vi mới: `tests/test_<module>.py`.
5. **Chạy lại toàn bộ test**: phải qua hết, số test không giảm. Chạy thêm `python -m pyflakes may_chu tinh_toan tro_ly_ai nghien_cuu tests`.
6. **Sửa giao diện thì mở app xem** đúng màn hình đó, cả ở bề ngang 375 px (chạy thử với `SMARTSTOCK_THU_MUC` tới thư mục tạm).
7. **Đổi kết quả số của phần nghiên cứu** (thuật toán, tham số mặc định, hằng như `HE_SO_CAN_ORDER`): chạy
   `python -m nghien_cuu.pipeline` (ghi `nghien_cuu/output/`) rồi cập nhật bảng kết quả trong `tai_lieu/DU_AN.md`.
8. **Cập nhật tài liệu**: thêm một dòng vào "Lịch sử chỉnh sửa" của `tai_lieu/DU_AN.md`; đổi file / thư mục thì sửa mục 1.4, 3 của
   file này; đổi cách chạy hoặc màn hình thì sửa `README.md`; đổi số test thì sửa số ở bước 2 và trong `README.md`.
9. **Commit / push chỉ khi người dùng yêu cầu** (mục 5).

### Checklist trước khi báo xong
- [ ] `python -m pytest tests -q` qua hết, số test không giảm
- [ ] Không vi phạm chiều phụ thuộc (mục 1.5, 4); không có khoá / bí mật trong thay đổi
- [ ] Đã mở app xem màn hình đã sửa (nếu sửa giao diện)
- [ ] Số liệu trong `tai_lieu/DU_AN.md` khớp `nghien_cuu/output/` (nếu đổi thuật toán / tham số của phần nghiên cứu)
- [ ] Đã ghi lịch sử trong `tai_lieu/DU_AN.md`; bản đồ code ở mục 3 còn đúng

## 3. Bản đồ code và lệnh

```
aie_project/
├── AGENTS.md · CLAUDE.md  ← hướng dẫn cho agent (CLAUDE.md chỉ trỏ về file này)
├── README.md              ← giới thiệu + cách chạy (cho người)
├── web/                   ← giao diện: index.html, kieu.css, js/ (mỗi nhóm màn hình một file; xem sơ đồ 1.1)
├── may_chu/               ← máy chủ FastAPI (xem sơ đồ 1.1)
├── tinh_toan/             ← LÕI TÍNH TOÁN (không phụ thuộc web)
│   ├── du_bao_ai.py       │  dự báo: Gradient Boosting vs thống kê mùa vụ vs trung bình, chọn theo WAPE ngoài mẫu; phương sai
│   ├── khuyen_nghi.py     │  SS, ROP (theo phân bố lead time rời rạc), Q*, ngày đặt muộn nhất, what-if CSL, đo CSL thực tế
│   ├── nganh.py           │  gói cấu hình ngành (lịch sự kiện, tham số mặc định)
│   ├── loi.py             │  đọc / chuẩn hoá doanh số; dự báo mùa vụ; kiểm định; chính sách và mô phỏng một mặt hàng
│   └── nhieu_mat_hang.py  │  hàng dễ hỏng, nhập gộp can-order, ràng buộc vốn / sức chứa, mô phỏng cả cửa hàng (phần nghiên cứu)
├── tro_ly_ai/             ← TẦNG AI: ket_noi.py (khoá, client, lỗi) · tro_ly_web.py (trợ lý có công cụ) · nhan_dien.py (ảnh, giải thích)
├── nghien_cuu/            ← PHẦN NGHIÊN CỨU: pipeline.py (dữ liệu mô phỏng, mô phỏng lặp, độ nhạy, hình) · output/ (kết quả chính thức)
├── tests/                 ← pytest: bản web (test_may_chu, test_tai_khoan, test_goi_dich_vu, test_tro_ly_web, test_nhat_ky_kiem_tra),
│                             lõi (test_khuyen_nghi, test_loi, test_nhieu_mat_hang, test_giai_doan_2..5)
├── du_lieu_thu/           ← dữ liệu thử 8 mặt hàng cho tải lên VÀ cho test (không sửa tuỳ tiện)
├── tai_lieu/              ← DAC_TA_V1.1.md (đặc tả), DU_AN.md (hồ sơ dự án), NGHIEN_CUU_HANG_THUC_PHAM.md (tài liệu khoa học)
├── du_lieu_cua_toi/       ← (KHÔNG có trong git) nơi lưu dự phòng dạng JSON khi MongoDB không chạy
└── .streamlit/secrets.toml ← OPENAI_API_KEY (BÍ MẬT, không có trong git; tên thư mục giữ từ bản cũ để khoá đã đặt vẫn dùng được)
```

```bash
pip install -r requirements.txt
python -m pytest tests -q                                  # toàn bộ test (~50 giây)
python -m uvicorn may_chu.ung_dung:app --port 8600         # ứng dụng web, http://localhost:8600
python -m nghien_cuu.pipeline --so-lan 1 --out <thư_mục_tạm>   # chạy thử nhanh phần nghiên cứu, KHÔNG ghi đè output/
python -m nghien_cuu.pipeline                              # chạy đầy đủ, ghi kết quả chính thức vào nghien_cuu/output/
```
Trên Windows, nếu in tiếng Việt bị lỗi mã hoá: đặt `PYTHONIOENCODING=utf-8` trước lệnh.

### 3.2 Muốn sửa X thì vào đâu (lõi tính toán, nghiên cứu)

| Cần sửa | File / vị trí |
|---|---|
| Công thức dự báo mùa vụ, bảng ngày Tết / Trung thu | `tinh_toan/loi.py` (`TET`, `TRUNG_THU`, `hoc_mua_vu`, `du_bao_nhu_cau`, `kiem_dinh_theo_mua`) |
| Đọc / kiểm tra file doanh số người dùng tải lên | `tinh_toan/loi.py` (`chuan_hoa_ban_hang`) |
| SS / ROP / EOQ dùng trong mô phỏng một mặt hàng, ngày chạm ROP | `tinh_toan/loi.py` (`chinh_sach`, `mo_phong`, `ngay_cham_diem_dat`) |
| Hạn dùng theo nhiệt độ (Q10), hư hỏng θ, tham số mặc định mặt hàng / nguồn / khu | `tinh_toan/nhieu_mat_hang.py` (`han_dung_hieu_dung`, `_MH`, `_NGUON`, `_KHU`, `COT_*`) |
| Nhập gộp, can-order, cắt theo vốn / sức chứa; mô phỏng cửa hàng, chính sách A/B/C/D | `tinh_toan/nhieu_mat_hang.py` (`dat_hang_gop`, `HE_SO_CAN_ORDER`, `mo_phong_cua_hang`, `TEN_CS`) |
| Bộ sinh doanh số mô phỏng (cũng dùng cho dữ liệu mẫu của app) | `nghien_cuu/pipeline.py` (`sinh_nhu_cau`, `du_lieu_mo_phong`) |
| Mô phỏng lặp, độ nhạy, biểu đồ PNG, tham số dòng lệnh | `nghien_cuu/pipeline.py` |

## 4. Quy ước và ràng buộc

**Chiều phụ thuộc** (bắt buộc): `web → may_chu → tro_ly_ai → tinh_toan`; `nghien_cuu → tinh_toan`; `may_chu.du_lieu_mau` được
gọi `nghien_cuu.pipeline.sinh_nhu_cau`. `tinh_toan/` không import `fastapi`, `openai`, `may_chu`, `tro_ly_ai`; import nội bộ dùng
tương đối (`from . import loi`). `tro_ly_ai/` không import `may_chu` (công cụ được truyền vào qua hàm `thuc_thi`).

**Dữ liệu**
- Không sửa `du_lieu_thu/` trừ khi được yêu cầu (test phụ thuộc). Không xoá `nghien_cuu/output/` (kết quả đã dùng trong bài thi).
- Dữ liệu thật ở MongoDB database `smartstock_ai`; dự phòng `du_lieu_cua_toi/` khi MongoDB tắt. **Không sửa, không xoá, không
  commit**. MongoDB trên máy còn database của dự án khác (vd. `eoq_banh_keo` của bản cũ): không đụng vào.
- Chạy thử phần nghiên cứu thì dùng `--out` tới thư mục tạm; chỉ ghi `nghien_cuu/output/` khi cố ý cập nhật kết quả chính thức.
- Dữ liệu mẫu và tham số mặc định là **giả định minh hoạ**; không trình bày như số liệu thật.

**Code**
- Tên biến / hàm / file: tiếng Việt không dấu, `snake_case`. Chữ hiển thị: tiếng Việt có dấu. File UTF-8.
- Chỉ dùng thư viện trong `requirements.txt`; thêm thư viện thì cập nhật file đó.
- Giữ phong cách xung quanh (dòng dài kiểu bảng cấu hình là bình thường); chú thích ngắn, giải thích *vì sao*.
- Xoá code không còn ai gọi thay vì để lại; không tạo file `.md` kế hoạch / báo cáo tạm trong dự án (ghi vào lịch sử của
  `tai_lieu/DU_AN.md`). Script thử nghiệm để ngoài thư mục dự án.
- Tài liệu ngoài phạm vi code (bản Vòng 1, PDF thuyết minh, prompt nộp ban tổ chức, kết quả giai đoạn P0–P5) nằm trong
  `../aie_project_tai_lieu_ngoai_du_an.zip`; không giải nén lại vào dự án.

## 5. Bảo mật và Git

- `.streamlit/secrets.toml` chứa OpenAI API key thật: **không đọc ra, không in, không chép** vào code, log, tài liệu, câu
  trả lời hay commit. Code chỉ lấy key qua `tro_ly_ai.ket_noi.doc_cau_hinh()`. Test **không gọi OpenAI thật** (client giả, hoặc
  thay `ket_noi.doc_cau_hinh`).
- Repo git riêng, nhánh làm việc `main`. Remote chính: `smartstock` = https://github.com/MissioDuong/4-ch-l-m-_-SmartStock-AI-B-nh-k-o-ch-
  (`main` theo dõi nhánh này, `git push` đẩy lên đây). `origin` (Ai-project-inventory) và `ecccc` là repo cũ còn bản Streamlit: không đẩy lên đó.
- Chỉ commit / push khi người dùng yêu cầu. Trước khi commit: chạy test; `git status` không có `secrets.toml`, `.env`,
  `du_lieu_cua_toi/`; `git grep --cached -nE "sk-[A-Za-z0-9_-]{20,}"` phải rỗng. Máy này có hook `.git/hooks/pre-commit`
  tự chặn commit chứa key hoặc file bí mật (hook không nằm trong repo, máy khác cần tự cài).
- Không `push --force`, không `reset --hard` khi chưa hỏi người dùng.
