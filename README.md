# SmartStock AI

Công cụ gợi ý nhập hàng cho tiểu thương và SME bán hàng có hạn dùng, có mùa vụ. Mỗi ngày cho biết: **còn bao nhiêu hàng,
có cần đặt không, đặt bao nhiêu và muộn nhất ngày nào**. Bắt đầu với bánh kẹo ở chợ truyền thống (Tết, Trung thu).

Đặc tả sản phẩm: **[tai_lieu/DAC_TA_V1.1.md](tai_lieu/DAC_TA_V1.1.md)** · Thuật toán và lịch sử: **[tai_lieu/DU_AN.md](tai_lieu/DU_AN.md)** ·
Hướng dẫn cho người sửa code: **[AGENTS.md](AGENTS.md)**

> Dữ liệu mẫu là **mô phỏng**; giá, hạn dùng và doanh số chỉ để minh hoạ. Mọi con số hiệu quả phải đo lại bằng dữ liệu thật.

## Chạy

```bash
pip install -r requirements.txt
python -m uvicorn may_chu.ung_dung:app --port 8600     # ứng dụng web: http://localhost:8600
python -m pytest tests -q                               # 112 bài kiểm thử
python -m nghien_cuu.pipeline --so-lan 1 --out <thư_mục_tạm>   # chạy thử phần mô phỏng nghiên cứu
```

Lần chạy đầu app tự nạp dữ liệu mẫu và các tài khoản mẫu (mô phỏng). Trang đăng nhập có ô "Dùng thử với tài khoản mẫu" để điền sẵn.

| Tài khoản mẫu | Mật khẩu | Là ai |
|---|---|---|
| `lan@smartstock.demo` | `demo1234` | Người quản lý kho bánh kẹo (gói Nâng cao) |
| `hung@smartstock.demo`, `mai@smartstock.demo` | `demo1234` | Chủ hàng gửi kho ở kho của cô Lan |
| `minh@smartstock.demo` | `demo1234` | Người quản lý sạp hoa (gói Cơ bản, có yêu cầu mua gói chờ duyệt) |
| `sau@smartstock.demo` | `demo1234` | Người quản lý tạp hoá (gói dùng thử đã hết hạn: chỉ xem) |
| `admin@smartstock.demo` | `admin1234` | Admin, đăng nhập ở `#/quan-tri` (không có liên kết từ trang chính) |

| Việc | Cách làm |
|---|---|
| Nơi lưu dữ liệu | MongoDB `mongodb://127.0.0.1:27017/smartstock_ai` (đổi bằng `SMARTSTOCK_MONGO_URI`). MongoDB tắt thì lưu file `du_lieu_cua_toi/smartstock.json` |
| Chạy thử không đụng dữ liệu thật | đặt `SMARTSTOCK_THU_MUC=<thư mục tạm>` trước khi chạy |
| Nạp lại dữ liệu mẫu (xoá dữ liệu SmartStock hiện có) | `python -m may_chu.du_lieu_mau --lam-lai` |
| Bật AI (trợ lý hỏi đáp và thao tác hộ, bản tin, soạn tin, nhận diện ảnh) | đặt `OPENAI_API_KEY` (và `OPENAI_MODEL` nếu muốn) trong biến môi trường hoặc `.streamlit/secrets.toml`. Chưa có khoá: app vẫn chạy đủ; bản tin và tin nhắn dùng câu mẫu, ô hỏi đáp báo cần bật AI |
| Tài khoản nhận tiền mua gói | đặt `SMARTSTOCK_NGAN_HANG`, `SMARTSTOCK_SO_TAI_KHOAN`, `SMARTSTOCK_CHU_TAI_KHOAN`. Chưa đặt: trang thanh toán báo "chưa cấu hình" nhưng vẫn ghi yêu cầu |
| Tắt tài khoản mẫu | `SMARTSTOCK_DEMO=0`: các tài khoản mẫu không đăng nhập được, trang đăng nhập không hiện ô dùng thử |

## Các bên và màn hình của từng bên

```mermaid
flowchart LR
  CK["① Người quản lý kho<br/>đăng ký, chọn gói · nhập liệu → tình trạng → khuyến nghị → đơn hàng"] -->|mã mời| CH["② Chủ hàng gửi kho<br/>chỉ xem phần của mình"]
  CK -->|liên kết của từng đơn| NCC["③ Nhà cung cấp<br/>xác nhận, báo ngày giao"]
  NCC -->|ngày giao, ngày hàng về| CK
  CK -->|yêu cầu mua gói + chuyển khoản| QT["④ Admin<br/>xác nhận thanh toán, theo dõi hạn gói"]
  QT -->|kích hoạt gói| CK
```

| Bên | Vào bằng | Màn hình |
|---|---|---|
| ① Người quản lý kho dịch vụ (khách trả tiền) | tự đăng ký (dùng thử 30 ngày), đăng nhập ở `#/dang-nhap` | ① Nhập liệu → ② Tình trạng kho (có bản tin hôm nay) → ③ Tình trạng hàng → ④ Khuyến nghị → ⑤ Đơn hàng · Chụp ảnh · Gói dịch vụ · Tài khoản · Hướng dẫn & sơ đồ · Trợ lý AI |
| ② Chủ hàng gửi kho | đăng ký bằng mã mời của người quản lý kho, đăng nhập cùng form với ① | Hàng của tôi (chỉ xem, có hướng dẫn cơ bản) · Tài khoản |
| ③ Nhà cung cấp | liên kết `#/ncc/<mã>`, không cần tài khoản | Xem đơn, xác nhận, báo ngày giao |
| ④ Admin | đăng nhập riêng ở `#/quan-tri` | Tổng quan thu nhập · Kiểm tra cuối ngày · Dữ liệu kho & chủ hàng (lọc, sắp xếp, tải CSV) · Tài khoản & phê duyệt · Khách & gia hạn · Thanh toán & liên hệ · Gửi thông báo · Lịch sử giao dịch · chuông thông báo · Trợ lý AI (chỉ dữ liệu gói) |

Kho tự đăng ký phải được admin **duyệt** mới dùng được (dùng thử 30 ngày tính từ ngày duyệt). Mọi thao tác ghi dữ liệu vào **nhật ký chỉ ghi thêm** (ai, làm gì, lúc mấy giờ); người quản lý kho xem cả kho, chủ hàng xem phần hàng của mình. Chuông thông báo riêng cho chủ kho, chủ sạp và admin, tô màu theo nguồn (vàng hệ thống, xanh dương chủ sạp, tím chủ kho, xanh lá admin, cam nhà cung cấp); chủ sạp gửi được yêu cầu cho kho; admin xem toàn bộ hoạt động của mọi kho. Mỗi ngày 21h app **kiểm tra** dữ liệu tìm điểm bất thường và gửi admin kèm báo cáo doanh số ngày (đổi giờ bằng `SMARTSTOCK_GIO_KIEM_TRA`, tắt bằng `SMARTSTOCK_KIEM_TRA_TU_DONG=0`).

Trang **Hướng dẫn & sơ đồ** chỉ có ở người quản lý kho. Chủ hàng có hướng dẫn cơ bản ngay trên màn hình của họ.

## Gói dịch vụ

Mô hình đã chốt (V1.2): **kho dịch vụ**, một kho giữ hàng cho nhiều chủ hàng (sạp); người quản lý kho trả tiền, giá theo số chủ hàng
đang gửi hàng (chủ hàng có ít nhất một mặt hàng trong kho, không tính phần hàng của chủ kho). Lý do và nguồn: `tai_lieu/DAC_TA_V1.1.md` mục 6.

| Gói | Giá | Có gì |
|---|---|---|
| Dùng thử | 0 đ, 30 ngày | Như Nâng cao, 100 lượt AI |
| Cơ bản | 199.000 đ/tháng | Tối đa 5 chủ hàng, 150 mặt hàng; nhập liệu, tình trạng, khuyến nghị, chọn mức yên tâm, bản tin, tài khoản chủ hàng; không AI |
| Nâng cao | 449.000 đ/tháng | Tối đa 20 chủ hàng, không giới hạn mặt hàng; thêm đơn hàng + cổng nhà cung cấp, trợ lý AI, nhận diện ảnh (300 lượt AI/tháng) |
| Doanh nghiệp | Liên hệ | Trên 20 chủ hàng hoặc nhiều kho, theo hợp đồng (admin gia hạn tay) |

Trả 12 tháng chỉ tính 10 tháng. Mua gói: Gói dịch vụ → chọn gói → chuyển khoản đúng nội dung `SS <mã>` → admin bấm "Đã nhận tiền".
Hết hạn: vẫn xem được, không ghi thêm được. Hết lượt AI trong tháng: bản tin và tin nhắn dùng câu mẫu. Giá là giả thuyết của đề tài, cần kiểm chứng.

## Luồng tính

```mermaid
flowchart TD
  A["Doanh số theo ngày · Số ngày hàng về · Hạn dùng theo lô · Lịch sự kiện mùa vụ"] --> B
  B["Dự báo nhu cầu + độ bất định<br/>so sánh WAPE: AI (Gradient Boosting) · thống kê mùa vụ · trung bình"] --> C
  C["Mức yên tâm (CSL) → z · Hàng dự phòng SS · Mức báo đặt hàng ROP<br/>Lượng đặt Q* = min(EOQ, trần hạn dùng, trần ngân sách) · Ngày đặt muộn nhất"] --> D
  D["Khuyến nghị bằng lời: tình trạng · việc nên làm · vì sao"] --> E
  E["Người dùng xem, sửa, xác nhận đơn"] -->|nhận hàng: ngày về thật| A
```

## Cấu trúc mã nguồn

```mermaid
flowchart TD
  W["web/ · giao diện (HTML, CSS, JS thuần)"] -->|/api + token| M["may_chu/ · FastAPI: vai trò, nghiệp vụ, lưu dữ liệu"]
  M --> AI["tro_ly_ai/ · nhận diện ảnh, giải thích (cần khoá API)"]
  M --> T["tinh_toan/ · dự báo, SS / ROP / Q*, mô phỏng"]
  AI --> T
  M --> DB[("MongoDB smartstock_ai<br/>hoặc file JSON")]
  N["nghien_cuu/ · mô phỏng cho bài thi"] --> T
  M -->|dữ liệu mẫu| N
```

| Thư mục / tệp | Nội dung |
|---|---|
| `web/` | Giao diện web di động trước: `index.html`, `kieu.css`, `js/` (mỗi nhóm màn hình một file) |
| `may_chu/` | `ung_dung.py` (đường dẫn API) · `xac_thuc.py` (tài khoản) · `goi_dich_vu.py` (gói, thanh toán, báo cáo admin) · `phe_duyet.py` · `thong_bao.py` · `nhat_ky.py` · `kiem_tra.py` · `dich_vu.py` (nghiệp vụ) · `cong_cu_ai.py` · `kho_du_lieu.py` (lưu, cách ly theo mã kho) · `du_lieu_mau.py` |
| `tinh_toan/` | `du_bao_ai.py` · `khuyen_nghi.py` · `nganh.py` · `loi.py` · `nhieu_mat_hang.py` (mô phỏng cả cửa hàng, dùng cho phần nghiên cứu) |
| `tro_ly_ai/` | `ket_noi.py` (khoá API, kết nối) · `tro_ly_web.py` (trợ lý có công cụ) · `nhan_dien.py` (ảnh, giải thích) |
| `tests/` | pytest: lõi tính toán, máy chủ (vai trò, cách ly dữ liệu, đơn hàng, gói, phê duyệt, nhật ký, kiểm tra, thông báo, trợ lý AI giả) |
| `nghien_cuu/` | `pipeline.py` (mô phỏng so sánh chính sách, độ nhạy, hình) và `output/` (kết quả chính thức cho bài thi): `python -m nghien_cuu.pipeline` |
| `tai_lieu/` | Đặc tả V1.1, hồ sơ thuật toán, tài liệu khoa học |

## Giới hạn hiện tại

- Dữ liệu mẫu là mô phỏng; chưa có dữ liệu thật của quầy hàng nào.
- Đăng nhập bằng mật khẩu do app tự lưu (đã băm PBKDF2); chưa có quên mật khẩu / xác minh email, chưa đăng nhập bằng Google / Zalo.
- Thanh toán là chuyển khoản + admin xác nhận tay; chưa nối cổng thanh toán, chưa xuất hoá đơn.
- Nhận diện ảnh chưa được đo độ chính xác trên ảnh thật; ảnh được gửi tới dịch vụ AI bên ngoài.
- Chưa xử lý: số lượng đặt tối thiểu (MOQ), chiết khấu số lượng, nhiều nhà cung cấp cho một mặt hàng, hàng thay thế.
- Giai đoạn 3 của đặc tả (bản đồ kệ 2D, chuyển hàng giữa chi nhánh, giá giảm động, hỏi đáp BI) chưa làm.
