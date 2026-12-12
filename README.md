# EOQ Bánh Kẹo Chợ

<img src="web/logo.svg" alt="Logo EOQ Bánh Kẹo Chợ" width="96">


Phần mềm AI giúp **kho giữ hàng cho tiểu thương ở chợ** và **các chủ sạp gửi hàng trong kho** quyết định nhập hàng thực phẩm có hạn
dùng, có mùa vụ. Mỗi ngày, mỗi mặt hàng trả lời 4 câu: **còn bao nhiêu, có cần đặt không, đặt bao nhiêu, muộn nhất ngày nào**.
Bắt đầu với bánh kẹo ở chợ truyền thống (mùa Tết, Trung thu).

## Tóm tắt cho Ban tổ chức

| | |
|---|---|
| **Bài toán** | Tiểu thương nhập hàng theo cảm tính: hết hàng đúng mùa cao điểm, hoặc ôm hàng tới hết hạn. Hàng có hạn dùng và mùa vụ (Tết, Trung thu) nên "đặt lại như tháng trước" không đúng. Kho giữ hàng hộ không biết chủ sạp nào sắp cần nhập để chuẩn bị chỗ |
| **Ai dùng** | ① **Người quản lý kho dịch vụ** (khách trả tiền, ghi phiếu xuất / nhập hằng ngày) · ② **Chủ sạp** gửi hàng trong kho (xem hàng của mình, **quyết định** có nhập hay không) · ③ **Nhà cung cấp** (xác nhận đơn qua liên kết) · ④ **Admin** vận hành dịch vụ |
| **Cách làm** | **Lõi tính toán minh bạch**, kiểm tra lại được bằng Excel: dự báo nhu cầu theo mùa vụ âm lịch kèm độ bất định → hàng dự phòng, mức báo đặt hàng, lượng đặt tối ưu có trần hạn dùng và ngân sách → ngày đặt chậm nhất. Người dùng chọn **mức yên tâm** (vd 95 %: trong 20 lần nhập chấp nhận hết hàng khoảng 1 lần), app tính phải giữ bao nhiêu dự phòng và tốn bao nhiêu tiền |
| **AI ở đâu** | (1) **Dự báo**: Gradient Boosting so với mô hình mùa vụ và trung bình trên dữ liệu chưa học, chọn cách sai ít nhất (WAPE); AI không tốt hơn thì không dùng. (2) **Trợ lý làm việc hộ, luôn hỏi trước**: hỏi đáp, sửa dữ liệu, trả lời yêu cầu của chủ sạp, mỗi thao tác là một thẻ có bảng *Ở đâu · Cũ → Mới*, người dùng bấm Xác nhận mới ghi. (3) **Sắp xếp sổ Excel tự ghi** (tiêu đề lệch, ô gộp, "12 gói", dòng tổng, tên viết tắt) thành file đúng mẫu, liệt kê từng chỗ đổi. **AI không tự tính số**: mọi con số do công thức tính |
| **Luồng chính** | Kho ghi số xuất mỗi tối (có quét mã vạch, nhập file Excel) → app gợi ý từng mặt hàng kèm **nút xử lý** đúng nguyên nhân → kho gộp đơn nháp → **chủ sạp duyệt** hàng của mình (Đồng ý / Sửa số / Không đặt) → kho đặt các dòng đã đồng ý → nhà cung cấp báo ngày giao → nhận hàng, số ngày giao thật quay lại làm dự báo lần sau chính xác hơn. Chủ sạp cũng gửi yêu cầu cho kho và nhận câu trả lời trên app |
| **Kết quả (mô phỏng)** | 6 mặt hàng × 20 lần lặp × 335 ngày, cùng giới hạn vốn và sức chứa: chính sách **nhập gộp theo nguồn hàng** tốn **8,02 triệu**, so với 17,47 triệu (nhập theo kinh nghiệm) và 10,34 triệu (EOQ từng mặt hàng): **rẻ hơn 22,4 % ± 3,2** so với EOQ từng mặt hàng (20/20 lần), mức không hết hàng 98,9 %. Đây là kết quả của phần nghiên cứu (`nghien_cuu/`); ứng dụng web hiện gộp đơn theo nhà cung cấp nhưng **chưa áp dụng phần "mua kèm"** của chính sách này. Chi tiết: [tai_lieu/DU_AN.md](tai_lieu/DU_AN.md) mục 5 |
| **Mô hình kinh doanh** | Kho dịch vụ trả tiền theo số chủ sạp đang gửi hàng: dùng thử 30 ngày · Cơ bản 199.000 đ/tháng (5 chủ sạp) · Nâng cao 449.000 đ/tháng (20 chủ sạp, có AI) · Doanh nghiệp theo hợp đồng. Kho bán lại thành dịch vụ "báo tồn, nhắc nhập, báo sắp hết hạn" cho chủ sạp |
| **Đã làm được** | Ứng dụng web chạy được trên điện thoại, 4 vai trò, đăng nhập và cách ly dữ liệu từng kho, gói dịch vụ và thanh toán chuyển khoản, nhật ký chỉ ghi thêm, kiểm tra bất thường mỗi tối, hướng dẫn sử dụng cho từng bên. 132 bài kiểm thử tự động |
| **Chưa kiểm chứng (nói thẳng)** | Dữ liệu và kết quả trên là **mô phỏng**, chưa chạy ở kho thật; tham số (giá, hạn dùng, chi phí) là giả định. AI sắp xếp file mới thử với OpenAI thật trên 2 file mẫu tự tạo (đọc đúng cả hai sau khi sửa). Giá gói là giả thuyết cần khảo sát |

Đặc tả sản phẩm: **[tai_lieu/DAC_TA_V1.1.md](tai_lieu/DAC_TA_V1.1.md)** · Thuật toán, kết quả và lịch sử: **[tai_lieu/DU_AN.md](tai_lieu/DU_AN.md)** ·
Tài liệu từng tính năng: **[tai_lieu/tinh_nang/](tai_lieu/tinh_nang/README.md)** · Hướng dẫn cho người sửa code: **[AGENTS.md](AGENTS.md)**

> Dữ liệu mẫu là **mô phỏng**; giá, hạn dùng và doanh số chỉ để minh hoạ. Mọi con số hiệu quả phải đo lại bằng dữ liệu thật.

## Chạy

```bash
pip install -r requirements.txt
python -m uvicorn may_chu.ung_dung:app --port 8600     # ứng dụng web: http://localhost:8600
python -m pytest tests -q                               # 153 bài kiểm thử
python -m nghien_cuu.pipeline --so-lan 1 --out <thư_mục_tạm>   # chạy thử phần mô phỏng nghiên cứu
```

Lần chạy đầu app tự nạp dữ liệu mẫu và các tài khoản mẫu (mô phỏng). Trang đăng nhập có ô "Dùng thử với tài khoản mẫu" để điền sẵn;
mỗi tài khoản ghi rõ đang ở gói nào (còn / hết hạn / chờ duyệt) và nên thử gì, kèm bảng các gói và tài khoản để thử từng gói.

| Tài khoản mẫu | Mật khẩu | Gói dịch vụ | Thử gì |
|---|---|---|---|
| `lan@smartstock.demo` | `demo1234` | **Nâng cao** (còn hạn) | Người quản lý kho bánh kẹo: đủ tính năng, gộp đơn theo nhà cung cấp, chủ sạp duyệt đơn, trợ lý AI |
| `hung@smartstock.demo`, `mai@smartstock.demo` | `demo1234` | Nâng cao (theo kho cô Lan) | Chủ hàng gửi kho: xem hàng của mình, duyệt đề xuất nhập hàng, gửi yêu cầu |
| `minh@smartstock.demo` | `demo1234` | **Cơ bản** (sắp hết hạn) | Người quản lý sạp hoa: AI, gộp đơn bị khoá kèm nút nâng cấp; có yêu cầu mua gói chờ admin xác nhận |
| `sau@smartstock.demo` | `demo1234` | **Dùng thử đã hết hạn** | Người quản lý tạp hoá: chỉ xem, mọi thao tác ghi bị chặn; thử mua / gia hạn gói |
| `tam@smartstock.demo` | `demo1234` | **Dùng thử, chờ duyệt** | Kho vừa đăng ký: chỉ thấy lời báo chờ duyệt cho tới khi admin duyệt |
| `admin@smartstock.demo` | `admin1234` | — | Admin, đăng nhập ở `#/quan-tri` (không có liên kết từ trang chính): duyệt tài khoản, xác nhận thanh toán, gia hạn tay gói **Doanh nghiệp** |

Gói **Dùng thử** còn hạn: bấm "Đăng ký dùng thử" để tạo tài khoản mới (cần admin duyệt). Gói **Doanh nghiệp** không có tài khoản mẫu
riêng; admin đổi gói / gia hạn tay cho một kho ở màn hình Khách & gia hạn.

| Việc | Cách làm |
|---|---|
| Nơi lưu dữ liệu | MongoDB `mongodb://127.0.0.1:27017/smartstock_ai` (đổi bằng `SMARTSTOCK_MONGO_URI`). MongoDB tắt thì lưu file `du_lieu_cua_toi/smartstock.json` |
| Chạy thử không đụng dữ liệu thật | đặt `SMARTSTOCK_THU_MUC=<thư mục tạm>` trước khi chạy |
| Nạp lại dữ liệu mẫu (xoá dữ liệu Bánh Kẹo Chợ hiện có) | `python -m may_chu.du_lieu_mau --lam-lai` |
| Bật AI (trợ lý hỏi đáp, sửa dữ liệu có hỏi trước, sắp xếp file lộn xộn, bản tin, soạn tin) | đặt `OPENAI_API_KEY` (và `OPENAI_MODEL` nếu muốn) trong biến môi trường hoặc `.streamlit/secrets.toml`. Chưa có khoá: app vẫn chạy đủ; bản tin và tin nhắn dùng câu mẫu, ô hỏi đáp báo cần bật AI |
| Tài khoản nhận tiền mua gói | đặt `SMARTSTOCK_NGAN_HANG`, `SMARTSTOCK_SO_TAI_KHOAN`, `SMARTSTOCK_CHU_TAI_KHOAN`. Chưa đặt: trang thanh toán báo "chưa cấu hình" nhưng vẫn ghi yêu cầu |
| Tắt tài khoản mẫu | `SMARTSTOCK_DEMO=0`: các tài khoản mẫu không đăng nhập được, trang đăng nhập không hiện ô dùng thử |

## Các bên và màn hình của từng bên

```mermaid
flowchart LR
  CK["① Người quản lý kho<br/>đăng ký, chọn gói · nhập liệu → tình trạng → khuyến nghị → đơn hàng"] -->|mã mời| CH["② Chủ hàng gửi kho<br/>xem phần của mình, duyệt đề xuất nhập hàng"]
  CK -->|đề xuất nhập hàng của sạp| CH
  CH -->|đồng ý · sửa số · không đặt| CK
  CK -->|liên kết của từng đơn| NCC["③ Nhà cung cấp<br/>xác nhận, báo ngày giao"]
  NCC -->|ngày giao, ngày hàng về| CK
  CK -->|yêu cầu mua gói + chuyển khoản| QT["④ Admin<br/>xác nhận thanh toán, theo dõi hạn gói"]
  QT -->|kích hoạt gói| CK
```

| Bên | Vào bằng | Màn hình |
|---|---|---|
| ① Người quản lý kho dịch vụ (khách trả tiền) | tự đăng ký (dùng thử 30 ngày), đăng nhập ở `#/dang-nhap` | ① Nhập liệu (có file Excel mẫu, quét mã vạch) → ② Tình trạng kho (có bản tin hôm nay) → ③ Tình trạng hàng → ④ Khuyến nghị → ⑤ Đơn hàng (gửi chủ sạp duyệt) · Trang chi tiết mặt hàng · Lịch sử · Gói dịch vụ · Tài khoản · Hướng dẫn & sơ đồ · Trợ lý AI |
| ② Chủ hàng gửi kho | đăng ký bằng mã mời của người quản lý kho, đăng nhập cùng form với ① | Hàng của tôi (xem hàng của mình, **duyệt đề xuất nhập hàng**, gửi yêu cầu cho kho, quét mã vạch, có hướng dẫn cơ bản) · Lịch sử · Tài khoản |
| ③ Nhà cung cấp | liên kết `#/ncc/<mã>`, không cần tài khoản | Xem đơn, xác nhận, báo ngày giao |
| ④ Admin | đăng nhập riêng ở `#/quan-tri` | Tổng quan thu nhập · Kiểm tra cuối ngày · Dữ liệu kho & chủ hàng (lọc, sắp xếp, tải CSV) · Tài khoản & phê duyệt · Khách & gia hạn · Thanh toán & liên hệ · Gửi thông báo · Lịch sử giao dịch · chuông thông báo · Trợ lý AI (chỉ dữ liệu gói) |

**Ai quyết định nhập hàng (V1.3):** hàng của chủ sạp nào thì chủ sạp đó quyết định. Kho gộp đơn nháp, xem và sửa số, rồi bấm **Gửi chủ sạp
duyệt**; chủ sạp nhận chuông và trả lời Đồng ý (sửa số được) / Không đặt. Kho chỉ đặt được hàng của chính kho và các dòng chủ sạp đã đồng ý;
dòng chưa trả lời ở lại đơn nháp. Chủ sạp chưa có tài khoản thì kho gọi điện rồi bấm **Ghi thay** (nhật ký ghi rõ "kho ghi thay").
Ngược lại, chủ sạp tự gửi **yêu cầu cho kho** (cần nhập thêm, số tồn sai, việc khác) thì kho trả lời ngay ở đầu Tình trạng kho:
**Nhận đặt** (thêm vào đơn nháp), **Không đặt** hoặc **Đã xử lý**, kèm lời nhắn; chủ sạp thấy câu trả lời ở Hàng của tôi.

**Mặt hàng cần xử lý:** mỗi mặt hàng có nút "việc cần làm" theo đúng nguyên nhân: ghi số bán còn thiếu, ghi đã nhận hàng, đếm lại tồn kho /
loại hàng quá hạn, thêm vào đơn nháp (rồi gửi chủ sạp duyệt), xem đơn đang về, báo chủ sạp bán trước hàng sắp hết hạn. Nút có ở
Tình trạng kho, Khuyến nghị, cột "Việc cần làm" của Tình trạng hàng và trang chi tiết mặt hàng.

**Nhập file Excel (V1.3):** Nhập liệu › Nhập file Excel › **Tải file mẫu** (riêng cho từng kho: sheet Doanh số, Mặt hàng điền sẵn hàng đang có,
Tồn kho, ô chọn chủ hàng / nhà cung cấp). Tải lên thì app **xem trước** mọi thứ sẽ ghi, lỗi ghi rõ sheet · dòng · cột; bấm Nhập mới ghi.
File lộn xộn (dòng tiêu đề lệch, ô gộp, "12 gói", dòng tổng, tên viết tắt) thì bấm **Nhờ AI sắp xếp file**: AI chỉ chỉ ra cấu trúc, app
đổi bằng code và liệt kê từng chỗ đổi kèm vị trí; kết quả hiện thành bảng sửa trực tiếp (ô đỏ có lỗi, ô vàng AI đổi, ô xanh bạn sửa),
người dùng sửa ngay trên bảng, kiểm tra lại rồi mới nhập hoặc tải bảng về.

Kho tự đăng ký phải được admin **duyệt** mới dùng được (dùng thử 30 ngày tính từ ngày duyệt). Mọi thao tác ghi dữ liệu vào **nhật ký chỉ ghi thêm** (ai, làm gì, lúc mấy giờ); người quản lý kho xem cả kho, chủ hàng xem phần hàng của mình. Chuông thông báo riêng cho chủ kho, chủ sạp và admin, tô màu theo nguồn (vàng hệ thống, xanh dương chủ sạp, tím chủ kho, xanh lá admin, cam nhà cung cấp); chủ sạp gửi được yêu cầu cho kho; admin xem toàn bộ hoạt động của mọi kho. Mỗi ngày 21h app **kiểm tra** dữ liệu tìm điểm bất thường và gửi admin kèm báo cáo doanh số ngày (đổi giờ bằng `SMARTSTOCK_GIO_KIEM_TRA`, tắt bằng `SMARTSTOCK_KIEM_TRA_TU_DONG=0`).

**Hướng dẫn sử dụng:** người quản lý kho, chủ sạp và admin đều có mục Hướng dẫn trong menu, mỗi tính năng một thẻ (dùng để làm gì, các bước, lưu ý, nút mở màn hình); đầu mỗi màn hình có nút **? Cách dùng màn hình này**. Quản lý kho có thêm phần "Tìm hiểu sâu" (app tính thế nào, sơ đồ mã nguồn). Nhà cung cấp có khung hướng dẫn ngay trên trang xác nhận đơn.

## Gói dịch vụ

Mô hình đã chốt (V1.2): **kho dịch vụ**, một kho giữ hàng cho nhiều chủ hàng (sạp); người quản lý kho trả tiền, giá theo số chủ hàng
đang gửi hàng (chủ hàng có ít nhất một mặt hàng trong kho, không tính phần hàng của chủ kho). Lý do và nguồn: `tai_lieu/DAC_TA_V1.1.md` mục 6.

| Gói | Giá | Có gì |
|---|---|---|
| Dùng thử | 0 đ, 30 ngày | Như Nâng cao, 100 lượt AI |
| Cơ bản | 199.000 đ/tháng | Tối đa 5 chủ hàng, 150 mặt hàng; nhập liệu, tình trạng, khuyến nghị, chọn mức yên tâm, bản tin, tài khoản chủ hàng; không AI |
| Nâng cao | 449.000 đ/tháng | Tối đa 20 chủ hàng, không giới hạn mặt hàng; thêm đơn hàng + chủ sạp duyệt + cổng nhà cung cấp, trợ lý AI (sửa dữ liệu có hỏi trước, sắp xếp file) (300 lượt AI/tháng) |
| Doanh nghiệp | Liên hệ | Trên 20 chủ hàng hoặc nhiều kho, theo hợp đồng (admin gia hạn tay) |

Trả 12 tháng chỉ tính 10 tháng. Mua gói: Gói dịch vụ → chọn gói → chuyển khoản đúng nội dung `SS <mã>` → admin bấm "Đã nhận tiền".
Hết hạn: vẫn xem được, không ghi thêm được. Hết lượt AI trong tháng: bản tin và tin nhắn dùng câu mẫu. Giá là giả thuyết của đề tài, cần kiểm chứng.

## Luồng tính

```mermaid
flowchart TD
  A["Doanh số theo ngày · Số ngày hàng về · Hạn dùng theo lô · Lịch sự kiện mùa vụ"] --> B
  B["Dự báo nhu cầu + độ bất định<br/>so sánh WAPE: AI (Gradient Boosting) · thống kê mùa vụ · trung bình"] --> C
  C["Mức yên tâm (CSL, người dùng chọn) → Mức báo đặt hàng ROP · Hàng dự phòng SS<br/>Lượng đặt Q* = min(EOQ, trần hạn dùng, trần ngân sách) · Ngày đặt muộn nhất"] --> D
  D["Khuyến nghị bằng lời: tình trạng · việc nên làm · vì sao"] --> E
  E["Kho xem, sửa → chủ sạp duyệt hàng của mình → kho đặt các dòng đã đồng ý"] -->|nhận hàng: ngày về thật| A
```

**Mức yên tâm** là mục tiêu người dùng chọn (mặc định bánh kẹo 95 %: trong 20 lần nhập hàng chấp nhận hết khoảng 1 lần), không tự tính
ra từ dữ liệu. App dùng dự báo bán, sai số dự báo và số ngày hàng về thật để tính phải giữ bao nhiêu dự phòng cho đạt mục tiêu đó.
Chi tiết: [tai_lieu/DU_AN.md mục 3.1](tai_lieu/DU_AN.md).

## Cấu trúc mã nguồn

```mermaid
flowchart TD
  W["web/ · giao diện (HTML, CSS, JS thuần)"] -->|/api + token| M["may_chu/ · FastAPI: vai trò, nghiệp vụ, lưu dữ liệu"]
  M --> AI["tro_ly_ai/ · trợ lý, giải thích, sắp xếp file (cần khoá API)"]
  M --> T["tinh_toan/ · dự báo, SS / ROP / Q*, mô phỏng"]
  AI --> T
  M --> DB[("MongoDB smartstock_ai<br/>hoặc file JSON")]
  N["nghien_cuu/ · mô phỏng cho bài thi"] --> T
  M -->|dữ liệu mẫu| N
```

| Thư mục / tệp | Nội dung |
|---|---|
| `web/` | Giao diện web di động trước: `index.html`, `kieu.css`, `js/` (mỗi nhóm màn hình một file) |
| `may_chu/` | `ung_dung.py` (đường dẫn API) · `nhap_file.py` (file Excel mẫu, xem trước, AI sắp xếp file) · `xac_thuc.py` (tài khoản) · `goi_dich_vu.py` (gói, thanh toán, báo cáo admin) · `phe_duyet.py` · `thong_bao.py` · `nhat_ky.py` · `kiem_tra.py` · `dich_vu.py` (nghiệp vụ) · `cong_cu_ai.py` · `kho_du_lieu.py` (lưu, cách ly theo mã kho) · `du_lieu_mau.py` |
| `tinh_toan/` | `du_bao_ai.py` · `khuyen_nghi.py` · `nganh.py` · `loi.py` · `nhieu_mat_hang.py` (mô phỏng cả cửa hàng, dùng cho phần nghiên cứu) |
| `tro_ly_ai/` | `ket_noi.py` (khoá API, kết nối) · `tro_ly_web.py` (trợ lý có công cụ) · `giai_thich.py` (giải thích bằng lời) · `sap_xep_file.py` (AI đọc cấu trúc file lộn xộn) |
| `tests/` | pytest: lõi tính toán, máy chủ (vai trò, cách ly dữ liệu, đơn hàng, gói, phê duyệt, nhật ký, kiểm tra, thông báo, trợ lý AI giả) |
| `nghien_cuu/` | `pipeline.py` (mô phỏng so sánh chính sách, độ nhạy, hình) và `output/` (kết quả chính thức cho bài thi): `python -m nghien_cuu.pipeline` |
| `tai_lieu/` | Đặc tả V1.1, hồ sơ thuật toán, tài liệu khoa học, `tinh_nang/` (mỗi tính năng một file .md) |

## Giới hạn hiện tại

- Dữ liệu mẫu là mô phỏng; chưa có dữ liệu thật của quầy hàng nào.
- Đăng nhập bằng mật khẩu do app tự lưu (đã băm PBKDF2); chưa có quên mật khẩu / xác minh email, chưa đăng nhập bằng Google / Zalo.
- Thanh toán là chuyển khoản + admin xác nhận tay; chưa nối cổng thanh toán, chưa xuất hoá đơn.
- Quét bằng camera chỉ chạy trên trình duyệt có sẵn bộ đọc mã (Chrome trên Android); máy khác dùng máy quét cầm tay USB / Bluetooth.
- AI sắp xếp file gửi phần đầu file (khoảng 25 dòng) và các tên hay gặp tới dịch vụ AI bên ngoài; chưa đo trên file thật của kho.
- Tính năng chụp ảnh nhận diện mặt hàng đã bỏ ở V1.3 (thay bằng mã vạch).
- Chưa xử lý: số lượng đặt tối thiểu (MOQ), chiết khấu số lượng, nhiều nhà cung cấp cho một mặt hàng, hàng thay thế.
- Giai đoạn 3 của đặc tả (bản đồ kệ 2D, chuyển hàng giữa chi nhánh, giá giảm động, hỏi đáp BI) chưa làm.
