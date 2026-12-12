# AGENTS.md: đọc file này TRƯỚC mỗi lần chỉnh sửa hoặc chạy test

**Bánh Kẹo Chợ** gợi ý nhập hàng cho **kho dịch vụ giữ hàng của nhiều tiểu thương** (hàng có hạn dùng, có mùa vụ): *còn bao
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
| Từng tính năng: làm gì, API, dữ liệu, code, test, chỗ sửa | [tai_lieu/tinh_nang/](tai_lieu/tinh_nang/README.md) (23 file, mục lục ở README.md) |
| Cơ sở khoa học (tài liệu tham khảo) | [tai_lieu/NGHIEN_CUU_HANG_THUC_PHAM.md](tai_lieu/NGHIEN_CUU_HANG_THUC_PHAM.md) |
| Cách chạy cho người dùng | [README.md](README.md) |

---

## 1. Ứng dụng web

Chạy: `python -m uvicorn may_chu.ung_dung:app --port 8600`.

### 1.1 Sơ đồ tầng (tầng trên chỉ gọi tầng dưới)

```mermaid
flowchart TD
  subgraph WEB["web/ (trình duyệt)"]
    UD["js/ung_dung.js<br/>định tuyến, MENU theo vai trò + gói"] --> CKJ["js/chu_kho.js<br/>5 màn hình người quản lý kho"]
    UD --> TK["js/tai_khoan.js<br/>đăng nhập, đăng ký, mã mời, bảng giá, gói dịch vụ"]
    UD --> TLJ["js/tro_ly.js<br/>trợ lý AI nổi, thẻ đề xuất"]
    UD --> CB["js/cac_ben.js<br/>chủ hàng, admin, nhà cung cấp"]
    UD --> QTJ["js/quan_tri.js<br/>admin: tổng quan, kiểm tra cuối ngày, dữ liệu, phê duyệt, gửi thông báo"]
    UD --> LSJ["js/lich_su.js + js/chuong.js<br/>lịch sử giao dịch, chuông thông báo"]
    UD --> HD["js/huong_dan.js + huong_dan_noi_dung.js<br/>hướng dẫn từng tính năng cho mọi vai trò"]
    CKJ --> CT["js/chi_tiet.js + js/bieu_do.js"]
    CKJ --> BS["js/bang_sua.js<br/>bảng sửa trực tiếp sau khi AI sắp xếp file"]
    CKJ --> FM["js/form_mat_hang.js<br/>biểu mẫu mặt hàng theo LUAT_MAT_HANG"]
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
  API --> ND["tro_ly_ai/giai_thich.py<br/>giải thích bằng lời"]
  API --> NF["nhap_file.py<br/>file Excel mẫu, xem trước, làm theo kế hoạch AI"]
  NF --> DV
  API --> SX["tro_ly_ai/sap_xep_file.py<br/>AI đọc cấu trúc file, chỉ trả kế hoạch"]
  SX --> TL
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
  nhap --> nhap: gui_duyet / chủ sạp trả lời / kho ghi thay (từng dòng)
  nhap --> da_dat: dat_don (chỉ dòng của kho + dòng chủ sạp đồng ý; dòng chưa trả lời sang đơn nháp mới)
  da_dat --> ncc_xac_nhan: ncc_xac_nhan (qua liên kết, báo ngày giao)
  ncc_xac_nhan --> ncc_xac_nhan: xác nhận lại (đổi ngày giao)
  da_dat --> da_ve: nhan_don
  ncc_xac_nhan --> da_ve: nhan_don (tạo lô, ghi ngày về → lead time)
  nhap --> [*]: huy_don
  da_dat --> huy
  ncc_xac_nhan --> huy
```
Đơn ở `da_dat` / `ncc_xac_nhan` được tính là **hàng đang về**. Mỗi dòng của đơn nháp có `duyet`: `kho` (hàng của chủ kho) · `chua_gui` ·
`cho_duyet` · `dong_y` · `khong_dat` (`dich_vu.TEN_DUYET`). Gộp lại đơn nháp giữ nguyên các dòng đã gửi chủ sạp.

### 1.4 Muốn sửa X thì vào đâu

| Cần sửa | File / vị trí |
|---|---|
| Thêm / đổi màn hình, thứ tự menu của một vai trò | `web/js/ung_dung.js` (`MENU`, `TRANG_DAU`) + hàm `ve_*` trong `chu_kho.js` / `cac_ben.js` / `quan_tri.js` |
| Thẻ "3 câu hỏi", định dạng số / ngày, thông báo, ngăn kéo | `web/js/nen_tang.js` |
| Câu chữ tình trạng / việc nên làm / lý do / rủi ro | `may_chu/dich_vu.py` (`_loi_noi`) |
| Hướng dẫn sử dụng từng tính năng của từng bên (kho, chủ sạp, admin, nhà cung cấp), nút "? Cách dùng màn hình này" | `web/js/huong_dan_noi_dung.js` (`HUONG_DAN`, `huong_dan_cua_man_hinh`) · nút gắn ở `ung_dung.js` (`nut_hd`) |
| Sơ đồ trong trang hướng dẫn: luồng giữa các bên, app tính thế nào, sơ đồ mã nguồn | `web/js/huong_dan.js` (hằng `LAN`, `TINH`, `TANG`) |
| Màu, cỡ chữ, bố cục; hai chế độ giao diện: "gọn" (kho, admin) và "ấm" (chủ sạp, nhà cung cấp, trang công khai, `html[data-gd="am"]`) | `web/kieu.css` (biến ở `:root` và `html[data-gd="am"]`) · chọn chế độ: `dat_giao_dien` trong `web/js/ung_dung.js` |
| Khung app: thanh bên (≥ 900 px), thanh dưới đáy điện thoại (`TAB_DD`, tên ngắn `TEN_NGAN`, nút "Thêm"), biểu tượng nét SVG thay emoji | `web/js/ung_dung.js` · `web/js/bieu_tuong.js` (`bt(tên)`) |
| Logo, tên app "EOQ Bánh Kẹo Chợ", màn hình chào (một lần mỗi phiên, bấm là tắt), logo khi đang tải | `web/js/bieu_tuong.js` (`logo(cỡ, { kieu: "ve" \| "cho" })`, `TEN_APP`) · bản tĩnh `web/logo.svg` (favicon, README) · `man_chao`, `DANG_TAI` trong `ung_dung.js` |
| Chuyển động: thời lượng, đường cong, nút bấm, thông báo, ngăn kéo, chuyển màn hình, khung chờ; tắt khi máy bật giảm chuyển động | `web/kieu.css` (biến `--nhanh`, `--vua`, `--cham`, `--de-*`; mục "CHUYỂN ĐỘNG") · `bao`, `nay`, `rung`, vòng quay trên nút và chặn bấm hai lần trong `thu()` (`web/js/nen_tang.js`) |
| Công thức SS / ROP / Q* / ngày đặt muộn nhất, what-if CSL, đo CSL thực tế; trần hạn dùng / ngân sách chặn tổng lượng đặt (`dat_bi_chan`) | `tinh_toan/khuyen_nghi.py` |
| Hàng quá hạn, và phần của lô sẽ hết hạn trước khi bán kịp, không được tính là hàng bán được (tồn khả dụng, FEFO khi ghi số bán) | `khuyen_nghi.tinh` (`ton_kho`, `ton_qua_han`, `ton_se_het_han`) · `dich_vu._tru_ton`, `tinh_mat_hang` |
| "Đã N ngày chưa ghi số bán" (ngày đánh dấu hết hàng vẫn là ngày đã ghi); lô quá hạn không vào tin "bán trước" và không tính hao hụt khi loại ra | `dich_vu.chuoi_ban` (`y.attrs["ghi_cuoi"]`), `tinh_mat_hang`, `lo_sap_het_han` · `kiem_tra._kho` (luật `hao_hut`, `chi_tiet.han_su_dung` của nhật ký `sua_lo`) |
| Sửa số bán đã ghi: trừ thêm phần tăng, trả phần giảm về đúng lô đã lấy (dấu vết trừ lô `doanh_so.tru`, nhớ 45 ngày) | `dich_vu.ghi_so_ban`, `_tru_ton`, `_tra_ton`, `_dau_vet`, `NGAY_NHO_TRU` · gộp mặt hàng giữ dấu vết: `gop_mat_hang` |
| Chặn gõ nhầm số và ngày: trần một ô số lượng, sổ bán ghi tay lùi tối đa bao nhiêu ngày, lô có hạn đã qua / quá xa, ghi bán nhiều hơn tồn thì báo | `dich_vu.SO_LUONG_TOI_DA`, `NGAY_GHI_LUI`, `them_lo`, `ghi_so_ban` · `ung_dung.ghi_so_ban` (`vuot_ton`) · file: `nhap_file._so_o`, sheet Tồn kho trong `xem_truoc` |
| "Còn đủ bán N ngày" sau khi đã ghi số bán hôm nay (trừ phần đã bán khỏi nhu cầu còn lại của hôm nay) | `khuyen_nghi.tinh` (`da_ban_hom_nay`) · `dich_vu.chuoi_ban` (`y.attrs["ban_hom_nay"]`) |
| Không đổi chủ hàng / nhà cung cấp của mặt hàng còn trong đơn (cả khi sửa qua file: lỗi hiện ở bản xem trước); cảnh báo giữ chỗ nhiều hơn hàng có | `dich_vu.kiem_doi_chu_ncc` (gọi ở `luu_mat_hang` và `nhap_file` bản xem trước), `canh_bao_mat_hang` |
| Chặn chủ hàng / nhà cung cấp trùng tên (file Excel và trợ lý AI tìm theo tên) | `dich_vu._ten_chua_dung` (gọi ở `luu_chu_hang`, `luu_nha_cung_cap`) |
| Chặn xoá thứ còn được dùng: mặt hàng / nhà cung cấp còn trong đơn nháp, đơn đang về; chủ hàng còn mặt hàng hoặc đã có tài khoản; mã mời của chủ hàng đã xoá | `dich_vu.xoa_mat_hang`, `xoa_nha_cung_cap`, `xoa_chu_hang`, `_don_chua_xong` · `xac_thuc.xem_ma_moi` · dữ liệu cũ đã hỏng: `dat_don`, `nhan_don` (`khong_nhap`), `bao_khong_nhap` trong `web/js/xu_ly.js` |
| "Mua kèm" (can-order): kéo hàng sắp tới mức đặt của cùng nhà cung cấp vào đơn nháp | `khuyen_nghi.tinh` (`muc_mua_kem`, `nen_mua_kem`, `so_luong_mua_kem`) · `dich_vu.tao_don_nhap` · nhãn ở `chu_kho.js`, `cac_ben.js` |
| Mô hình dự báo, so sánh WAPE, phương sai | `tinh_toan/du_bao_ai.py` |
| Thêm ngành, ngày sự kiện, tham số mặc định | `tinh_toan/nganh.py` (`GOI`) |
| Ước lượng số ngày hàng về từ đơn đã nhận | `khuyen_nghi.uoc_luong_lead_time` · `dich_vu.lead_time_ncc` |
| Kiểm tra dữ liệu nhập, thông báo lỗi tiếng Việt | `may_chu/dich_vu.py` (`_so`, `_mat_hang_hop_le`, `LoiNhap(cau, truong)`) · file doanh số: `tinh_toan/loi.py` (`chuan_hoa_ban_hang`) |
| Luật nhập mặt hàng: khoảng hợp lệ, câu giải thích / ví dụ từng ô, cảnh báo phải xác nhận ("bán dưới giá vốn", tên gần giống…), mặt hàng cũ trái luật | `may_chu/dich_vu.py` (`LUAT_MAT_HANG`, `canh_bao_mat_hang`, `CanXacNhan`, `loi_luat_mat_hang`) · gửi giao diện qua `/api/danh-muc` · biểu mẫu `web/js/form_mat_hang.js` (`mo_form_mat_hang`) · file Excel mẫu `nhap_file.tao_file_mau` (bảng điều kiện, chú thích cột) · thẻ AI `cong_cu_ai._de_xuat(canh_bao=…)` |
| Thêm đường dẫn API, quyền của vai trò | `may_chu/ung_dung.py` (`CHU_KHO`, `XEM_KHO`, `QUAN_TRI`) |
| Đăng nhập, mật khẩu (đổi xong đăng xuất các phiên khác), khoá khi sai, phiên, đăng ký, mã mời | `may_chu/xac_thuc.py` (`SO_VONG_BAM`, `SAI_TOI_DA`, `NGAY_PHIEN`, `NGAY_MA_MOI`) |
| "Bây giờ" / "hôm nay" theo giờ Việt Nam (ngày ghi sổ, giờ nhật ký, khoá đăng nhập, hạn phiên, giờ kiểm tra cuối ngày) | `may_chu/dich_vu.py` (`bay_gio`, `GIO_VIET_NAM`, `hom_nay`, `luc_nay`) · `ung_dung._toi_gio_kiem_tra` |
| Trang đăng nhập / đăng ký / bảng giá / gói dịch vụ / đổi mật khẩu | `web/js/tai_khoan.js` |
| Giá, tính năng của từng gói, giới hạn mặt hàng / chủ hàng, lượt AI, ngày dùng thử | `may_chu/goi_dich_vu.py` (`GOI`, `TINH_NANG`, `NGAY_DUNG_THU`, `CHI_PHI_LUOT_AI`) |
| Cách đếm "chủ hàng đang gửi", kiểm giới hạn khi thêm / sửa mặt hàng, khi nhập file (cả loạt mặt hàng mới, báo từ bản xem trước) | `goi_dich_vu.py` (`chu_hang_dang_gui`, `kiem_them_mat_hang`, `kiem_them_nhieu`) · `ung_dung._kiem_them` · `nhap_file.xem_truoc`, `nhap` (`kiem_them`) |
| Câu "mức AI còn lại tháng này" hiện ngay chỗ dùng AI (bảng trợ lý, AI sắp xếp file, bản tin, soạn tin, giải thích; xám / cam / đỏ) | `goi_dich_vu.muc_dung_ai` (viết sẵn câu + `muc`) · mọi đường dẫn AI của kho trả `han_muc` (`ung_dung._han_muc`) · `web/js/nen_tang.js` (`goi` tự báo, `o_muc_ai`, `bao_muc_ai`, `lam_moi_muc_ai`, sự kiện `muc-ai`) · `web/js/tro_ly.js` (`lay_han_muc`) · `.muc-ai` trong `kieu.css` |
| Hạn mức TOKEN AI theo gói (hết token là khoá AI), đếm token thật | `goi_dich_vu.py` (`GOI[...]["token_ai"]`, `luot_ai`, `ghi_token_ai`, `CHI_PHI_TRIEU_TOKEN`) · `ket_noi.py` (`dat_lai_token`, `ghi_token`, `token_da_dung`) · `ung_dung._ghi_token_ai` |
| Đếm và chặn lượt AI | `goi_dich_vu.py` (`luot_ai`, `tieu_luot_ai`) · `ung_dung.py` (`_tieu_luot_ai`, gọi ở chat, giải thích, bản tin, soạn tin, AI sắp xếp file) |
| Trang admin Tổng quan thu nhập, Dữ liệu kho & chủ hàng | `goi_dich_vu.py` (`bao_cao_tong`, `du_lieu_khach`) · `web/js/quan_tri.js` |
| Duyệt / từ chối / khoá tài khoản bên mua, thông tin admin thấy | `may_chu/phe_duyet.py` · chặn kho chưa duyệt ở `ung_dung.tai_khoan` (`tai_khoan_tho` cho /toi, thông báo) · `quan_tri.js` (`ve_tai_khoan_kh`) · `tai_khoan.js` (`ve_cho_duyet`) |
| Nhật ký giao dịch: thêm việc mới cần ghi, ai xem được dòng nào | `may_chu/nhat_ky.py` (`TEN_HANH_DONG`, `NHOM`, `xem`) · gọi `_nk(...)` ngay sau thao tác trong `ung_dung.py` · `web/js/lich_su.js`. Không thêm hàm sửa / xoá nhật ký |
| Nhật ký: mỗi người đọc được GÌ trong một dòng (chủ sạp chỉ đọc câu riêng của mình ở dòng chung nhiều chủ hàng; admin và chủ sạp không nhận `chi_tiet` có nội dung ô giá) | `may_chu/nhat_ky.py` (`_ra`, `CHI_TIET_CHUNG`, `CAU_DONG_CHUNG`, trường `mo_ta_rieng`) · nơi dựng câu riêng: `ung_dung._nk_don` (`chi_kho` = phần chỉ kho đọc), `gui_duyet`, `ncc_xac_nhan` |
| Thông báo riêng từng vai trò (ai nhận gì), màu theo nguồn (vàng hệ thống, xanh dương chủ sạp, tím chủ kho, xanh lá admin, cam nhà cung cấp) | `may_chu/thong_bao.py` (`gui`, `gui_chu_hang`, `hoat_dong`) · nơi gửi: `ung_dung.py` (đăng ký, thanh toán, duyệt, nhập / xuất / kiểm kho / đơn → chủ sạp, yêu cầu chủ sạp → chủ kho), `kiem_tra.chay` · màu: `NGUON`, `nhan_nguon` trong `web/js/nen_tang.js`, lớp `.ng-*` trong `kieu.css` · chuông: `web/js/chuong.js` |
| Admin "Nhắc lại" một điểm kiểm tra cho kho (+ chủ sạp): ai được báo, màn hình mở khi bấm, một lần / ngày | `may_chu/kiem_tra.py` (`nhac`, `CHI_ADMIN`, `BAO_CHU_SAP`, `LIEN_KET_KHO`, mã điểm trong `_p`) · `/api/quan-tri/kiem-tra/nhac` · cột Báo kho `o_bao_kho` trong `web/js/quan_tri.js` |
| Luật kiểm tra cuối ngày (kể cả đề xuất quá ngày đặt chưa được duyệt, yêu cầu chủ sạp chưa trả lời), giờ chạy tự động | `may_chu/kiem_tra.py` (`_kho`, `_he_thong`, `bao_cao_ngay`) · việc đang chờ: `dich_vu.viec_dang_cho` · luồng chạy ở `ung_dung._kiem_tra_tu_dong` (`SMARTSTOCK_GIO_KIEM_TRA`, tắt bằng `SMARTSTOCK_KIEM_TRA_TU_DONG=0`) |
| Đường dẫn nào cần tính năng gì của gói | `may_chu/ung_dung.py` (`ghi("…")`, `dung("…")`) · menu: cột thứ 5 của `MENU` trong `web/js/ung_dung.js` |
| Thanh toán: yêu cầu mua gói, admin xác nhận, tài khoản nhận tiền; hạn mới khi gia hạn / đổi gói giữa kỳ (quy đổi theo giá), chặn hạ gói khi vượt giới hạn | `goi_dich_vu.py` (`tao_yeu_cau`, `han_moi`, `xac_nhan_thanh_toan`, `thong_tin_chuyen_khoan`) · kho mua / gia hạn: `ve_goi` (`tai_khoan.js`) · admin xác nhận: `ve_thanh_toan` (`cac_ben.js`) |
| Trợ lý AI: lời dặn, danh sách công cụ | `tro_ly_ai/tro_ly_web.py` (`HE_THONG_KHO`, `HE_THONG_QUAN_TRI`, `CONG_CU_KHO`, `CONG_CU_QUAN_TRI`) |
| Trợ lý AI: công cụ làm gì, thẻ đề xuất gọi đường dẫn nào | `may_chu/cong_cu_ai.py` (`CongCuKho`, `CongCuQuanTri`) · danh sách được phép: `DUONG_DUOC_PHEP` trong `web/js/tro_ly.js` |
| Bản tin AI: gửi AI những gì, khi nào viết lại (dấu vân tay) | `ung_dung.ban_tin` (`so_lieu`) · `cong_cu_ai.KPI_BAN_TIN`, `dau_van_tay` |
| Câu mẫu khi không có AI: bản tin, tin đặt hàng, tin nhắc gia hạn | `may_chu/cong_cu_ai.py` (`ban_tin_mau`, `tin_dat_hang_mau`, `tin_nhac_gia_han_mau`) |
| Nơi lưu, thêm bảng dữ liệu | `may_chu/kho_du_lieu.py` · tên bảng trong `du_lieu_mau.BANG` |
| Dữ liệu mẫu, tài khoản mẫu + mật khẩu demo, nâng cấp dữ liệu cũ, mã vạch mẫu, đề xuất chờ duyệt mẫu (chỉ lần chạy đầu / `--lam-lai`) | `may_chu/du_lieu_mau.py` (`DINH_DANH_DEMO`, `MAT_KHAU_DEMO`, `nang_cap`, `MA_VACH_MAU`, `vi_du_cho_duyet`) |
| File Excel mẫu (sheet, cột), đọc file theo mẫu, bản xem trước, luật ghi (doanh số nối vào sổ, tồn kho là số đếm lại) | `may_chu/nhap_file.py` (`TEN_SHEET`, `COT`, `tao_file_mau`, `xem_truoc`, `nhap`) · giao diện `tab_tep`, `ve_xem_truoc` trong `web/js/chu_kho.js` |
| AI sắp xếp file lộn xộn: lời dặn AI; kiểm kế hoạch; đổi số / ngày / tên, bỏ dòng, ghi từng chỗ đổi | `tro_ly_ai/sap_xep_file.py` (`LOI_DAN`, `lap_ke_hoach`) · `may_chu/nhap_file.py` (`tom_tat_file`, `kiem_ke_hoach`, `ap_ke_hoach`, `xem_ke_hoach`) · `ve_ai` trong `chu_kho.js` |
| Bảng sửa trực tiếp sau khi AI sắp xếp file (ô đỏ / vàng / xanh, bỏ / thêm dòng, kiểm lại, nhật ký ô sửa tay) | `web/js/bang_sua.js` (`mo_bang_sua`) · `ve_ai`, `ve_tom_bang` trong `chu_kho.js` · `nhap_file.py` (`tep_tu_bang`, `kiem_bang`, `_gan_o_loi`, `so_sanh_bang`) · `/api/nhap-file/bang/*` trong `ung_dung.py` |
| Bỏ cột AI hiểu nhầm là Chủ hàng / Nhà cung cấp (vd. cột "Người lấy") khi sắp xếp file | `may_chu/nhap_file.py` (`kiem_ke_hoach`, vòng kiểm cột tên) |
| Khớp tên mặt hàng viết thiếu dấu / thiếu phần trong ngoặc khi nhập file | `may_chu/nhap_file.py` (`_ten_long`, `_bang_ten_long`, `tim_mh`) |
| Người dùng tự chỉ "tên lạ trong file là mặt hàng nào" ở bản xem trước | `nhap_file` (`_Doc.ghep_tay`, `ten_la`, `mat_hang_chon`) · `ung_dung._ghep_ten` · `web/js/chu_kho.js` (`o_ghep_ten`) |
| Mã vạch: kiểm tra, trùng mã, tra cứu; ô quét (máy quét cầm tay, camera) | `may_chu/dich_vu.py` (`chuan_ma_vach`, `_ma_vach_hop_le`, `tim_ma_vach`) · `/api/ma-vach/{mã}` · `web/js/ma_vach.js` |
| Chủ sạp duyệt đơn: trạng thái từng dòng, gửi duyệt, trả lời, ghi thay, đặt chỉ dòng đã đồng ý | `may_chu/dich_vu.py` (`TEN_DUYET`, `tao_don_nhap`, `gui_duyet`, `quyet_dinh_dong`, `de_xuat_cho_chu_hang`, `dat_don`) · `ung_dung.py` (`/api/don-hang/gui-duyet`, `/api/don-hang/{mã}/ghi-thay`, `/api/de-xuat-dat`) · `ve_don` (`chu_kho.js`), `ve_de_xuat` (`cac_ben.js`) |
| Kho "Nhận đặt" một yêu cầu cũ khi chủ sạp đã trả lời không đặt → hỏi lại thay vì tự coi là đồng ý | `may_chu/dich_vu.py` (`nhan_yeu_cau`: `hoi_lai`, `luc_quyet_dinh` ghi ở `quyet_dinh_dong`) · `ung_dung.py` (`/api/yeu-cau/{mã}/nhan` báo chủ sạp) |
| Yêu cầu của chủ sạp gửi kho và câu trả lời của kho (nhận đặt vào đơn nháp: chẵn kiện, hai yêu cầu cùng mặt hàng thì cộng; không đặt; đã xử lý; mở lại / đóng khi dòng bị bỏ) | `may_chu/dich_vu.py` (`LOAI_YEU_CAU`, `ds_yeu_cau`, `nhan_yeu_cau`, `tra_loi_yeu_cau`, `mo_lai_yeu_cau`) · `ung_dung.py` (`/api/yeu-cau-chu-hang`, `/api/yeu-cau`) · bảng `yeu_cau_chu_hang` · `ve_yeu_cau` (`chu_kho.js`) · bảng "Yêu cầu đã gửi" (`cac_ben.js`) |
| Nút xử lý mặt hàng cần làm (ghi số bán thiếu, nhận hàng, đếm lại, thêm vào đơn nháp, báo hàng sắp hết hạn) | `may_chu/dich_vu.py` (`_viec_xu_ly`, `them_vao_don_nhap`, `lo_sap_het_han`) · `ung_dung.py` (`/api/don-hang/them-dong`, `/api/mat-hang/{mã}/bao-het-han`) · `web/js/xu_ly.js` |
| Tóm tắt sổ bán, khoảng xem biểu đồ (60 ngày / 1 năm / tất cả) | `dich_vu.chi_tiet` (`so_ban`, `NGAY_BIEU_DO`) · `web/js/chi_tiet.js` (`KHOANG`, `ve_bd`) |
| Trang chi tiết mặt hàng `#/mat-hang/<mã>` (trang không có trong menu) | `web/js/chi_tiet.js` (`ve_trang_mat_hang`, `gan_chi_tiet`) · `TRANG_AN` trong `web/js/ung_dung.js` |
| Đưa app lên Hugging Face Spaces (điểm vào, phụ thuộc, header của Space) | `trien_khai_hf/app.py` · `trien_khai_hf/requirements.txt` · `trien_khai_hf/README_space.md` |
| Trợ lý AI đề xuất sửa dữ liệu (bảng cũ → mới), gộp mặt hàng trùng | `may_chu/cong_cu_ai.py` (`de_xuat_sua_mat_hang`, `de_xuat_them_mat_hang`, `de_xuat_sua_so_ban`, `de_xuat_sua_lo`, `de_xuat_gop_mat_hang`) · `dich_vu.gop_mat_hang` · thẻ trong `web/js/tro_ly.js` |

### 1.5 Quy tắc của bản web

- Phụ thuộc: `web → may_chu → tro_ly_ai → tinh_toan`. `tinh_toan/` không import `fastapi`; `dich_vu.py` không import `fastapi`
  (kiểm thử bằng hàm thường); `ung_dung.py` không chứa công thức.
- **Cách ly dữ liệu**: tầng dịch vụ chỉ đọc / ghi qua `PhamVi(kho, ma_kho)`. Chỉ các chỗ sau được dùng kho dữ liệu trần: tài khoản
  (`xac_thuc`: đăng nhập, đăng ký, kiểm tra mã mời), quản trị (`goi_dich_vu`: khách, gia hạn, thanh toán, liên hệ, báo cáo thu nhập,
  dữ liệu kho & chủ hàng — chỉ thông tin gói, tiền dịch vụ và SỐ ĐẾM / mức hoạt động), `phe_duyet`, `thong_bao`, `nhat_ky`,
  `kiem_tra` (admin xem mọi kho để duyệt, báo và kiểm tra) và cổng nhà cung cấp (tra theo `ma_lien_ket`).
  `dich_vu._boi_canh` đọc `tai_khoan` của CHÍNH kho đó (vai trò chủ kho) để biết phần hàng của chủ kho; `dich_vu.xoa_chu_hang` cũng chỉ
  đọc `tai_khoan` của chính kho đó (chủ hàng đã có tài khoản thì không xoá); không đọc kho khác.
- Chủ hàng chỉ **xem** mặt hàng có `ma_chu_hang` của mình và chỉ **gửi yêu cầu** cho kho (`/api/yeu-cau-chu-hang`). Admin xem nhật ký và số
  lượng xuất / nhập (để kiểm tra) nhưng không bao giờ thấy giá vốn, giá bán, giá trị tồn hay mật khẩu.
- **Nhật ký lọc theo người xem lúc đọc** (`nhat_ky._ra`): dòng dính tới nhiều chủ hàng (`cac_chu_hang`) phải truyền `mo_ta_rieng`, chủ sạp
  chỉ đọc câu của mình (quên truyền thì chủ sạp nhận câu chung chung, không phải câu của cả đơn). `chi_tiet` tới admin và chủ sạp chỉ gồm
  khoá trong `nhat_ky.CHI_TIET_CHUNG`; thêm khoá vào đó chỉ khi nó không chứa giá hay tiền hàng.
- **Không để lại bản ghi mồ côi**: thứ còn được nơi khác trỏ tới (mặt hàng / nhà cung cấp trong đơn nháp, đơn đang về; chủ hàng có mặt
  hàng hoặc tài khoản) thì chặn xoá bằng `LoiNhap` nêu việc phải làm trước; thêm bảng mới trỏ tới các bản ghi này thì thêm luôn điều kiện chặn.
- **Đăng nhập (V1.2)**: hai cổng tách riêng (`/api/dang-nhap` cho quản lý kho + chủ hàng, `/api/quan-tri/dang-nhap` cho admin). Mật khẩu
  chỉ lưu dạng băm (`xac_thuc.bam_mat_khau`); không bao giờ trả `mat_khau_bam` ra API. Tài khoản mẫu có `demo: True`, bị chặn khi
  `SMARTSTOCK_DEMO=0` và không đổi được mật khẩu (`xac_thuc.doi_mat_khau`). Mỗi vai trò có mục Hướng dẫn trong menu (quản lý kho thêm 2 tab "Tìm hiểu sâu"); nhà cung cấp có khung hướng dẫn trên trang đơn.
  Thêm / đổi tính năng nào thì sửa luôn hướng dẫn của tính năng đó trong `web/js/huong_dan_noi_dung.js` (trường `man_hinh` gắn nút "?" đầu màn hình).
  Token phiên lưu ở `sessionStorage` (`dat_token` trong `nen_tang.js`): mỗi tab một tài khoản, đóng tab phải đăng nhập lại; đừng đổi lại
  `localStorage` (mọi tab dùng chung một tài khoản, mở nhiều tài khoản để thử sẽ lẫn nhau).
- **Gói dịch vụ**: mọi đường dẫn GHI của người quản lý kho phải đi qua `ghi()` (gói hết hạn → chỉ xem) hoặc `ghi("tính_năng")`;
  tính năng chỉ đọc nhưng thuộc gói (AI) dùng `dung("ai")`. Thiếu quyền ném `goi_dich_vu.LoiGoi` → 403 `{"loi", "can_nang_cap": true}`.
  Giao diện ẩn / khoá theo `tt.toi.goi.tinh_nang` (`co()`, `khoa_goi()` trong `nen_tang.js`) nhưng máy chủ mới là nơi chặn thật.
- **Chủ sạp duyệt đơn (V1.3)**: hàng của chủ sạp chỉ được đặt khi chủ sạp đồng ý (hoặc kho ghi thay sau khi hỏi). Đừng thêm đường tắt
  đặt hàng bỏ qua `duyet`; kho không sửa số của dòng đã gửi chủ sạp. Chủ sạp chỉ trả lời được dòng có `ma_chu_hang` của mình.
- **AI sắp xếp file (V1.3)**: AI chỉ trả KẾ HOẠCH (cột, dòng tiêu đề, dòng bỏ, ghép tên tới tên ĐÃ CÓ). Mọi giá trị do `nhap_file.ap_ke_hoach`
  đổi bằng code và ghi vào danh sách chỗ đổi có vị trí; chỉ gửi phần mẫu của file cho AI; không ghi gì trước khi người dùng bấm Nhập.
  Bảng người dùng sửa trực tiếp luôn được dựng lại thành file mẫu và kiểm bằng `xem_truoc` / `nhap` như mọi file (`tep_tu_bang`); đừng thêm đường ghi thẳng từ bảng.
- **Chống prompt injection** (mô tả đầy đủ ở `tai_lieu/DU_AN.md` mục 8): chữ trong dữ liệu người dùng (ô Excel, tên mặt hàng, lời nhắn
  chủ sạp) là DỮ LIỆU. Ba lớp chặn: AI không có quyền ghi (chỉ thẻ đề xuất / kế hoạch) · code kiểm rồi mới đổi · người dùng bấm xác nhận.
  Thêm lời dặn ở `tro_ly_web._CHUNG` và `sap_xep_file.LOI_DAN`. Sửa phần AI thì giữ cả ba lớp và cập nhật mục 8.
- **Trợ lý AI**: AI không tự ghi. Thẻ đề xuất sửa dữ liệu phải có `thay_doi` (Ở đâu · Mục · Cũ → Mới). Giao diện gửi kèm header
  `X-SmartStock-AI: 1` khi người dùng bấm Xác nhận trên thẻ, nhật ký tự ghi "theo đề xuất của trợ lý AI".
  Công cụ `de_xuat_*` chỉ trả thẻ; người dùng bấm Xác nhận thì giao diện gọi đường dẫn API thường
  (thêm đường dẫn mới cho thẻ đề xuất thì phải thêm vào `DUONG_DUOC_PHEP`). Công cụ admin chỉ đọc `goi_dich_vu`, không đọc số liệu kho.
  Không có khoá / lỗi API: `tro_ly_web.viet_lai` trả câu mẫu, `tro_ly_web.tro_ly` trả `san_sang: False`.
- Giao diện không tự tính công thức tồn kho: mọi con số và câu chữ đến từ API. Thuật ngữ kỹ thuật (ROP, SS, EOQ, CSL) chỉ hiện
  trong mục "Xem chi tiết"; ngoài đó dùng tên thường (mức báo đặt hàng, hàng dự phòng, mức yên tâm, số ngày hàng về).
- Người dùng nhập sai: ném `dich_vu.LoiNhap("câu tiếng Việt")` → API trả 400 `{"loi": ...}` → giao diện hiện nguyên văn.
- Ngày lưu dạng chuỗi `YYYY-MM-DD`. "Hôm nay" lấy từ `dich_vu.hom_nay()` (test đặt `SMARTSTOCK_HOM_NAY`). "Bây giờ" lấy từ
  `dich_vu.bay_gio()` (giờ Việt Nam, máy chủ có thể chạy giờ UTC); không gọi `datetime.now()` / `Timestamp.today()` trong `may_chu/`.
- Dữ liệu Bánh Kẹo Chợ ở MongoDB database `smartstock_ai` (đổi bằng `SMARTSTOCK_MONGO_URI`). Test và chạy thử dùng `KhoTep()` trong
  bộ nhớ hoặc `SMARTSTOCK_THU_MUC` tới thư mục tạm; **không** chạy `du_lieu_mau --lam-lai` trên dữ liệu thật khi chưa hỏi.
- Test máy chủ không gọi dịch vụ AI thật (client giả, hoặc thay `ket_noi.doc_cau_hinh`).
- JavaScript thuần dạng module, không thêm thư viện ngoài hay bước build. Chèn dữ liệu vào HTML luôn qua hàm `e()` (thoát ký tự).
- Sửa giao diện web thì mở app xem đúng màn hình đó, cả ở bề ngang di động (375 px).
- **Hugging Face Spaces (ZeroGPU)**: tài khoản free chỉ host Gradio Space trên ZeroGPU (CPU Basic và Docker đòi PRO), mà ZeroGPU
  bắt buộc thấy một hàm `@spaces.GPU` lúc `demo.launch()` chạy. App này không dùng GPU, nên `trien_khai_hf/app.py` cho Gradio chạy
  ở `127.0.0.1:7861` chỉ để qua bước kiểm tra đó, còn cổng 7860 (cổng Spaces mở ra ngoài) dành cho `uvicorn.run(may_chu.ung_dung.app)`.
  Đừng gắn FastAPI vào máy chủ của Gradio: Gradio 6 chặn mọi đường dẫn ở tầng middleware nên mount (kể cả chèn lên đầu `routes`) bị nuốt.
  Khoá và chuỗi MongoDB đặt ở Settings → Secrets của Space (`OPENAI_API_KEY`, `SMARTSTOCK_MONGO_URI`), KHÔNG commit.

---

---

## 2. Workflow mỗi lần chỉnh sửa (làm đúng thứ tự)

1. **Xác định chỗ sửa**: tra bảng 1.4 (ứng dụng web) hoặc 3.2 (lõi tính toán, nghiên cứu); chỉ mở file liên quan.
2. **Chạy test làm mốc**: `python -m pytest tests -q`, ghi lại số test đang qua (hiện tại: **213**).
3. **Sửa** theo quy tắc ở mục 1.5 và 4. Thay đổi nhỏ, đúng tầng; không đổi tên hàm công khai nếu không cần (test, trợ lý AI và
   giao diện gọi theo tên).
4. **Thêm / cập nhật test** cho hành vi mới: `tests/test_<module>.py`.
5. **Chạy lại toàn bộ test**: phải qua hết, số test không giảm. Chạy thêm `python -m pyflakes may_chu tinh_toan tro_ly_ai nghien_cuu tests`.
6. **Sửa giao diện thì mở app xem** đúng màn hình đó, cả ở bề ngang 375 px (chạy thử với `SMARTSTOCK_THU_MUC` tới thư mục tạm).
7. **Đổi kết quả số của phần nghiên cứu** (thuật toán, tham số mặc định, hằng như `HE_SO_CAN_ORDER`): chạy
   `python -m nghien_cuu.pipeline` (ghi `nghien_cuu/output/`) rồi cập nhật bảng kết quả trong `tai_lieu/DU_AN.md`.
8. **Cập nhật tài liệu**: thêm một dòng vào "Lịch sử chỉnh sửa" của `tai_lieu/DU_AN.md`; đổi file / thư mục thì sửa mục 1.4, 3 của
   file này; đổi cách chạy hoặc màn hình thì sửa `README.md`; đổi một tính năng thì sửa file của nó trong `tai_lieu/tinh_nang/`; đổi số test thì sửa số ở bước 2 và trong `README.md`.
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
├── tro_ly_ai/             ← TẦNG AI: ket_noi.py (khoá, client, lỗi) · tro_ly_web.py (trợ lý có công cụ) · giai_thich.py · sap_xep_file.py
├── nghien_cuu/            ← PHẦN NGHIÊN CỨU: pipeline.py (dữ liệu mô phỏng, mô phỏng lặp, độ nhạy, hình) · output/ (kết quả chính thức)
├── tests/                 ← pytest: bản web (test_may_chu, test_tai_khoan, test_goi_dich_vu, test_tro_ly_web, test_nhat_ky_kiem_tra),
│                             test_duyet_va_nhap_file, test_ai_sap_xep, test_luat_mat_hang; lõi (test_khuyen_nghi, test_loi, test_nhieu_mat_hang, test_giai_doan_2..5)
├── du_lieu_thu/           ← dữ liệu thử 8 mặt hàng cho tải lên VÀ cho test (không sửa tuỳ tiện)
├── tai_lieu/              ← DAC_TA_V1.1.md (đặc tả), DU_AN.md (hồ sơ dự án), NGHIEN_CUU_HANG_THUC_PHAM.md (tài liệu khoa học)
│   └── tinh_nang/         │  mỗi tính năng một file .md (01–23) + README.md (mục lục)
├── trien_khai_hf/         ← ĐƯA LÊN HUGGING FACE SPACES: app.py (điểm vào), requirements.txt, README_space.md (YAML header)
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
- Repo git riêng, nhánh làm việc `main`. Remote duy nhất: `origin` = https://github.com/MissioDuong/4ChuLam
  (`main` theo dõi `origin/main`, `git push` đẩy lên đây). Các remote cũ `smartstock`, `ecccc` không còn trong máy;
  trước khi push hãy xem `git remote -v` thay vì tin tên remote ghi ở đây.
- Chỉ commit / push khi người dùng yêu cầu. Trước khi commit: chạy test; `git status` không có `secrets.toml`, `.env`,
  `du_lieu_cua_toi/`; `git grep --cached -nE "sk-[A-Za-z0-9_-]{20,}"` phải rỗng. Máy này có hook `.git/hooks/pre-commit`
  tự chặn commit chứa key hoặc file bí mật (hook không nằm trong repo, máy khác cần tự cài).
- Không `push --force`, không `reset --hard` khi chưa hỏi người dùng.
