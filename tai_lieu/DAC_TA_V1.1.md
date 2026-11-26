# BÁNH KẸO CHỢ - KIẾN TRÚC HỆ THỐNG & ĐẶC TẢ SẢN PHẨM (V1.2)

## Công cụ gợi ý nhập hàng bằng AI cho kho dịch vụ giữ hàng của nhiều tiểu thương, hàng có hạn dùng và có mùa vụ

> **Trạng thái tài liệu:** bản V1.2, chốt mô hình **kho dịch vụ (cách B)** ngày 25/11/2026. Tên file giữ `DAC_TA_V1.1.md` để các liên kết cũ không gãy. Các mục đánh dấu **[cần xác nhận]** là giả định chưa kiểm chứng với khách hàng thật. Mọi con số về hiệu quả trong tài liệu này là **chỉ số cần đo**, không phải kết quả đã đạt.

### Những điểm thay đổi so với V1.0

| # | Thay đổi | Lý do |
|---|---|---|
| 1 | Đổi khách hàng mục tiêu từ "chuỗi 3–20 chi nhánh" sang "tiểu thương và SME 1–3 điểm bán", bắt đầu bằng bánh kẹo ở chợ truyền thống | Khớp với đề tài và với khách có thể thật sự dùng; chuỗi nhiều chi nhánh chuyển sang giai đoạn sau |
| 2 | Thêm mô-đun **dự báo nhu cầu theo mùa vụ** và nối vào công thức SS, ROP, EOQ | V1.0 chỉ dùng nhu cầu trung bình, thiếu phần "AI dự báo" |
| 3 | Bỏ các con số hiệu quả không có nguồn (giảm lãng phí, tăng lợi nhuận, ROI 13 lần); thay bằng bảng chỉ số cần đo | Tránh khẳng định không kiểm chứng được |
| 4 | Điều chỉnh khung giá theo khả năng chi trả của tiểu thương | Mức giá V1.0 hợp với chuỗi hơn là sạp nhỏ |
| 5 | Chia phạm vi thành 3 giai đoạn (MVP, mở rộng, nâng cao) | V1.0 có quá nhiều mô-đun cho một bản đầu |
| 6 | Sửa chi tiết kỹ thuật: tần suất quét, hàm giá giảm, ước lượng lead time, nguồn dữ liệu đầu vào | Xem mục 2 và 3 |
| 7 | Sửa tính năng chụp ảnh: **nhận diện mặt hàng** để tra tồn kho và khuyến nghị, không dùng để đếm hàng | Làm rõ đúng mục đích |
| 8 | Thêm CSL có thể chọn và đo thực tế, tách riêng với fill rate | Giúp người dùng hiểu đánh đổi giữa rủi ro hết hàng và chi phí giữ hàng |
| 9 | Thêm mục khoảng trống nghiên cứu và mục giới hạn | Cần cho bài thi và để trung thực về điều chưa làm |

### Những điểm thay đổi ở V1.2: chốt cách B (kho dịch vụ)

Bản đánh giá mô hình kinh doanh (25/11/2026) chỉ ra sáu chỗ chưa hợp lý khi khách là từng chủ sạp tự trả tiền. V1.2 chốt **cách B**: người trả tiền là **người quản lý một kho dịch vụ** giữ hàng cho nhiều chủ hàng (sạp). Bảng dưới là cách mỗi chỗ được sửa; nguồn số liệu ở mục 10.

| # | Chỗ chưa hợp lý | Điều chỉnh ở V1.2 | Đã làm trong app |
|---|---|---|---|
| 1 | Chủ sạp không quen ghi số bán mỗi tối, bỏ ghi thì khuyến nghị sai | Người ghi là **nhân viên kho**, vì kho vốn phải ghi phiếu nhập, phiếu xuất cho từng chủ hàng. Ghi số là việc vận hành của kho, không phụ thuộc thói quen của chủ sạp | Màn hình Nhập liệu ghi "hàng xuất / bán trong ngày" theo **phiếu của từng chủ hàng**; admin theo dõi số ngày có ghi trong 30 ngày của từng kho, từng chủ hàng |
| 2 | Lợi ích một sạp (~2,3 triệu đồng/năm, mô phỏng) gần bằng phí gói | Một gói phục vụ tới 5 hoặc 20 chủ hàng. Với 15 chủ hàng, mỗi người chỉ cần tiết kiệm khoảng 30.000 đồng/tháng là kho hoà vốn tiền phần mềm (mục 6.3). Kho bán lại thành dịch vụ "báo tồn, nhắc nhập, báo sắp hết hạn" cho chủ hàng | Giá theo số chủ hàng đang gửi (mục 6) |
| 3 | Thu theo tháng không khớp nhu cầu theo mùa | Tiền thuê kho là khoản thu đều hằng tháng, hợp đồng kho thường từ 1 năm, nên thu phần mềm theo tháng khớp với dòng tiền của kho. Mùa vụ nằm ở **số chủ hàng**: chỉ tính chủ hàng đang có hàng trong kho, chủ hàng thời vụ rút hết hàng thì tự thôi bị tính | Đếm "chủ hàng đang gửi" tự động; trả năm vẫn được giảm 2 tháng |
| 4 | Phạm vi rộng, tính năng chủ hàng lệch với khách cũ | Tính năng chủ hàng thành **lõi** (có ở mọi gói). Cổng nhà cung cấp, gộp đơn, AI ở gói Nâng cao. Gói Doanh nghiệp chỉ nhận liên hệ, chưa làm tính năng riêng. Trợ lý AI cho admin giữ ở mức đọc số liệu gói, không mở rộng thêm | Gói Cơ bản có tài khoản chủ hàng; mục 3.1 tách "phải có / để sau" |
| 5 | Chi phí gọi AI chưa tính | Mỗi gói có **hạn mức lượt AI mỗi tháng** (Cơ bản 0, dùng thử 100, Nâng cao 300); giữ mô hình rẻ (gpt-4o-mini, ~30 đồng/lượt, 300 lượt ≈ 9.000 đồng, khoảng 2% giá gói). Hết lượt thì dùng câu mẫu, app vẫn chạy | Đếm lượt theo kho theo tháng; admin xem lượt và chi phí ước tính |
| 6 | Chưa có dữ liệu và khách thật | Dùng thử kéo dài 30 ngày để đủ một vòng nhập hàng; kế hoạch chạy thử ở 1–2 kho thật với chỉ số đạt / không đạt ghi sẵn (mục 7.1). Admin có trang đo mức dùng thật | Trang admin "Dữ liệu kho & chủ hàng" có cột ghi số bán, lượt AI, đã trả |

---


### Những điểm thay đổi ở V1.3 (26/11/2026)

| # | Thay đổi | Lý do | Đã làm trong app |
|---|---|---|---|
| 1 | **Chủ sạp duyệt đề xuất nhập hàng của mình** | Hàng và tiền là của chủ sạp; kho chỉ giữ hàng và gom đơn. Trước đây kho đặt thay mà không hỏi | Kho gộp đơn nháp, sửa số, gửi duyệt; chủ sạp Đồng ý (sửa số) / Không đặt; kho chỉ đặt dòng đã đồng ý; chủ sạp chưa có tài khoản thì kho ghi thay |
| 2 | **File Excel mẫu nhiều sheet, xem trước rồi mới nhập** | File doanh số cũ không có cột chủ hàng: mặt hàng mới bị gán cho chủ hàng đầu tiên với giá mặc định | Sheet Doanh số, Mặt hàng (điền sẵn), Tồn kho; lỗi chỉ rõ sheet · dòng · cột; không cần đủ 60 ngày mỗi lần nhập |
| 3 | **AI sắp xếp file lộn xộn và đề xuất sửa dữ liệu, luôn hỏi trước** | Kho có sổ Excel tự ghi; cần AI làm được việc, không chỉ phân tích | AI chỉ trả kế hoạch, code đổi và liệt kê từng chỗ đổi kèm vị trí; thẻ đề xuất sửa có bảng cũ → mới; nhật ký ghi nguồn AI |
| 4 | **Quét mã vạch thay cho chụp ảnh nhận diện** | Mã vạch chính xác, miễn phí, không gửi ảnh ra ngoài; chụp ảnh chưa đo được độ chính xác | Trường mã vạch; ô quét nhận máy quét cầm tay (mọi máy) và camera nếu trình duyệt có bộ đọc mã |
| 5 | Chi tiết mặt hàng là **trang riêng** (`#/mat-hang/<mã>`) thay cho ngăn kéo trượt | Đọc thoải mái trên màn hình rộng, gửi được liên kết | Có nút Quay lại, menu vẫn tô sáng màn hình đang đứng |
## 1. TỔNG QUAN & ĐỊNH VỊ

### 1.1 Mục tiêu chính

> **Giúp một kho dịch vụ và các chủ hàng gửi trong kho biết mỗi ngày: hàng của ai còn bao nhiêu, có cần nhập không, nhập bao nhiêu và muộn nhất ngày nào. Trước Tết và Trung thu, cho biết mỗi mặt hàng nên nhập bao nhiêu. Nhờ đó ít hết hàng, ít hàng hết hạn nằm trong kho và ít tiền vốn của chủ hàng bị kẹt.**

AI chỉ là phương tiện: dự báo nhu cầu theo mùa vụ và độ bất định, rồi nối thẳng vào quyết định đặt hàng. Người dùng không cần hiểu mô hình để dùng kết quả.

### 1.2 Khách hàng mục tiêu (ICP): cách B, kho dịch vụ

**Ba vai trong một kho:**

| Vai | Là ai | Quan hệ với dịch vụ |
|---|---|---|
| **Người quản lý kho dịch vụ** (khách trả tiền) | Chủ hoặc người vận hành một kho nhỏ gần chợ truyền thống, chợ đầu mối, nhận giữ hàng cho nhiều tiểu thương; hoặc kho ký gửi cho người bán hàng | Đăng ký, chọn gói theo số chủ hàng, trả tiền; nhân viên kho ghi nhập, xuất |
| **Chủ hàng (sạp)** (người hưởng lợi, không trả tiền trực tiếp) | Tiểu thương gửi hàng trong kho, bán ở sạp hoặc bán online | Được mời bằng mã; chỉ xem phần hàng của mình, nhận khuyến nghị nhập |
| Nhà cung cấp | Đại lý, nhà phân phối | Nhận liên kết đơn hàng, không cần tài khoản (gói Nâng cao) |

* **Nhóm chính (giai đoạn 1):** kho giữ hàng bánh kẹo, thực phẩm khô có hạn dùng cho **3–20 chủ hàng**, cao điểm trước Tết và Trung thu. **[cần xác nhận bằng khảo sát: số kho như vậy ở TP.HCM, mỗi kho bao nhiêu chủ hàng]**
* **Bối cảnh thị trường (tham khảo, mục 10):** kho cho thuê ở TP.HCM thường báo giá theo m², m³ hoặc pallet, theo ngày hoặc tháng [1][2]. Giá kho xây sẵn năm 2025 khoảng 5 USD/m²/tháng (CBRE), tức khoảng 130.000 đồng [1]; tin đăng kho nhỏ trong thành phố cũng quanh 130.000 đồng/m²/tháng, hợp đồng thường từ 1 năm [2]. Phần mềm kho cho đơn vị giữ hàng hộ (3PL) phải biết **chủ sở hữu của từng hàng hoá** và thường tính phí theo thời gian lưu, khối lượng xử lý, số đơn [3]; giá các phần mềm này phần lớn không công khai, phải xin báo giá [3][4].
* **Vì sao chọn người quản lý kho thay vì từng chủ sạp:** kho vốn phải ghi phiếu nhập, xuất cho từng chủ hàng nên có sẵn số liệu; một hợp đồng phục vụ nhiều chủ hàng; tiền phần mềm nằm trong chi phí vận hành kho và có thể cộng vào phí gửi hàng.
* **Nhóm mở rộng (giai đoạn 2):** kho ký gửi cho người bán online có hàng hạn dùng hoặc theo mùa (thực phẩm khô, hoa, văn phòng phẩm mùa khai giảng); mỗi ngành dùng một **gói cấu hình ngành** (mục 3.4). Tiểu thương tự giữ kho vẫn dùng được (coi như kho chỉ có phần hàng của chủ kho), nhưng không phải nhóm bán hàng chính.
* **Nhóm sau cùng (giai đoạn 3):** doanh nghiệp nhiều kho, chuỗi nhiều chi nhánh (gói Doanh nghiệp, mục 3.5).

### 1.3 Vấn đề cần giải quyết

Người bán nhỏ phải tự đoán lượng nhập, nhất là trước mùa cao điểm:

1. **Nhập thiếu:** hết hàng đúng lúc đắt khách, mất doanh thu.
2. **Nhập thừa:** hàng tồn lâu, hết hạn (ví dụ bánh trung thu sau rằm), tiền vốn nằm kho.
3. **Quyết định theo cảm tính hoặc sổ tay:** không tính được hàng đang về, thời gian giao hàng thay đổi, hay độ biến động của doanh số.

Riêng với kho dịch vụ (cách B) còn ba vấn đề:

4. **Chủ hàng hỏi tồn qua điện thoại, Zalo:** nhân viên kho phải tra sổ trả lời từng người; dễ lệch số và tranh cãi.
5. **Hàng hết hạn của chủ hàng nằm trong kho:** chiếm chỗ, phải huỷ, và kho thường bị trách vì không báo sớm.
6. **Kho không biết chủ hàng nào sắp nhập thêm:** khó xếp chỗ trước mùa cao điểm.

### 1.4 Khác biệt so với phần mềm bán hàng và quản lý kho thông thường

| Tiêu chí | Phần mềm bán hàng/kho thông thường (nhìn chung) | Bánh Kẹo Chợ |
|---|---|---|
| Việc chính | Ghi nhập, bán, tồn; hoá đơn; báo cáo | **Quyết định nhập hàng**: bao nhiêu, khi nào |
| Cách báo cần nhập | Thường báo khi tồn dưới mức tối thiểu do người dùng tự đặt | Mức báo tính từ dự báo bán, số ngày hàng về, độ biến động, mức yên tâm chọn |
| Mùa vụ (Tết, Trung thu) | Không phải trọng tâm | Dự báo có đặc trưng mùa vụ |
| Hạn dùng | Quản lý lô và cảnh báo sắp hết hạn | Giới hạn lượng đặt theo hạn dùng, nên không nhập quá lượng bán kịp |
| Cách dùng | Thay thế sổ sách và máy bán hàng | **Đứng cạnh** phần mềm bán hàng: nhập được file doanh số xuất từ các phần mềm đó; hoặc ghi nhanh số bán cuối ngày |

*Lưu ý: bảng trên mô tả xu hướng chung. Trước khi dùng câu "chưa có ai làm", cần kiểm tra trực tiếp từng sản phẩm.*

**Câu định vị:** *Dành cho kho nhỏ giữ hàng cho nhiều tiểu thương bánh kẹo, thực phẩm khô, Bánh Kẹo Chợ cho mỗi chủ hàng thấy hàng của mình và biết nên nhập bao nhiêu, muộn nhất ngày nào, có tính hạn dùng và mùa Tết, Trung thu. Khác với phần mềm kho chỉ ghi nhập xuất và phần mềm bán hàng chỉ báo khi tồn dưới mức tự đặt, kho dùng Bánh Kẹo Chợ bán thêm được dịch vụ "báo tồn, nhắc nhập, báo sắp hết hạn" cho chủ hàng.*

### 1.5 Khoảng trống nghiên cứu

Trong các tài liệu đã khảo sát, các hạn chế sau lặp lại và là cơ sở cho đề tài. Đây là nhận định thận trọng, chưa phải khảo sát toàn diện.

| Khoảng trống | Cách Bánh Kẹo Chợ xử lý |
|---|---|
| Nhiều mô hình AI cho tồn kho cần dữ liệu lớn và sạch | Chạy được với 1–2 năm doanh số; kiểm tra dữ liệu và báo lỗi bằng tiếng Việt |
| Mô hình "hộp đen", người quản lý khó tin | Mỗi khuyến nghị kèm lý do ngắn; công thức đặt ở mục "Xem chi tiết" |
| Dự báo và quyết định tồn kho thường tách rời, sai số dự báo lan sang tồn kho | Nối dự báo vào EOQ, SS, ROP; đưa cả độ bất định (phương sai) vào SS |
| Dự báo một con số, bỏ qua độ bất định | Mô hình phương sai Var = a·d̂ + b·d̂², ước lượng ngoài mẫu |
| Hàng có hạn dùng và có mùa vụ ít được tính chung trong một công cụ nhỏ | Trần lượng đặt theo hạn dùng, FIFO, đặc trưng Tết và Trung thu |
| Ít công cụ thiết kế cho người bán nhỏ và không rành công nghệ ở thị trường Việt Nam | Giao diện theo 3 câu hỏi, thuật ngữ thường, quét mã vạch, AI sắp xếp sổ Excel tự ghi |

Việc cần làm thêm: tìm nghiên cứu tiếng Việt về quản lý tồn kho của hộ kinh doanh để khẳng định khoảng trống chắc hơn.

### 1.6 Chỉ số thành công (cần đo, chưa có giá trị)

| Chỉ số | Cách đo |
|---|---|
| Số lần hết hàng | Mô phỏng và thử nghiệm thực tế |
| Lượng hàng hết hạn hoặc bị huỷ | Mô phỏng và thử nghiệm thực tế |
| Vốn nằm trong tồn kho | Giá trị tồn trung bình |
| CSL thực tế (tỷ lệ chu kỳ không hết hàng) | Mô phỏng, so với CSL mục tiêu |
| Fill rate (tỷ lệ nhu cầu được đáp ứng) | Mô phỏng và thực tế |
| Sai số dự báo (WAPE) so với trung bình đơn giản | Bảng WAPE trong app |
| Kho có ghi số đều (từ 20/30 ngày) | Trang admin "Dữ liệu kho & chủ hàng" |
| Tỷ lệ dùng thử chuyển sang trả phí; tỷ lệ giữ chân 90 ngày | Trang admin "Tổng quan thu nhập" |
| Chủ hàng có tài khoản trên tổng số chủ hàng đang gửi | Trang admin "Dữ liệu kho & chủ hàng" |

---

## 2. LÕI TÍNH TOÁN SCM & AI

```
   [Doanh số theo ngày] + [Lead time thực tế] + [Hạn dùng theo lô] + [Lịch sự kiện mùa vụ]
                                   │
                                   ▼
                    [Mô hình dự báo nhu cầu (AI) + phương sai]
                                   │
                                   ▼
        [Tính CSL → z, SS, ROP, EOQ động có trần hạn dùng, ngày đặt muộn nhất]
                                   │
                                   ▼
            [Khuyến nghị hằng ngày: đặt bao nhiêu, muộn nhất ngày nào, vì sao]
                                   │
                                   ▼
                   [Người dùng xem, sửa, xác nhận (human-in-the-loop)]
```

### 2.1 Dự báo nhu cầu theo mùa vụ (mô-đun mới)

* Mô hình: Gradient Boosting trên đặc trưng lịch (thứ, tháng, ngày trong năm, số ngày tới Tết, số ngày tới Trung thu). Với ngành khác, sự kiện mùa vụ lấy từ gói cấu hình ngành.
* Đầu ra: dự báo nhu cầu theo ngày $\hat d_t$ và phương sai sai số $\widehat{Var}_t$.

$$
\widehat{Var}_t = a \cdot \hat d_t + b \cdot \hat d_t^{\,2}, \qquad \widehat{Var}_t \ge \hat d_t
$$

Hệ số $a, b$ ước lượng ngoài mẫu (học trên khoảng 70% đầu, kiểm tra trên 30% cuối khi đủ dữ liệu); sàn phương sai bằng phương sai Poisson để tránh coi nhu cầu quá ổn định.

* Đánh giá: so sánh WAPE của mô hình với trung bình đơn giản, hiển thị cho người dùng. Nếu mô hình không tốt hơn, app phải nói rõ và có thể quay về trung bình.
* Dữ liệu tối thiểu: cảnh báo khi dưới 365 ngày, từ chối khi dưới 60 ngày.
* **Hiệu chỉnh nhu cầu khi hết hàng:** ngày doanh số bằng 0 do hết hàng không được coi là không có nhu cầu. Cờ đánh dấu ngày hết hàng khi nhập dữ liệu (ghi số bán cuối ngày, hoặc cột `het_hang` trong file); những ngày này bị loại khi huấn luyện. **[đã cài đặt ở bản web]**

### 2.2 Mức phục vụ mục tiêu (CSL) và hệ số an toàn

CSL là xác suất không bị hết hàng trong một chu kỳ đặt hàng.

$$
z_{CSL} = \Phi^{-1}(\mathrm{CSL})
$$

* Giá trị tham khảo: CSL 90% → $z \approx 1{,}28$; 95% → $z \approx 1{,}645$; 98% → $z \approx 2{,}05$.
* Với tiểu thương: mặc định 95%, có **thanh trượt what-if 90% / 95% / 99%** cho từng mặt hàng, hiện ngay SS, ROP và chi phí giữ SS mỗi năm.
* Có thể gợi ý CSL theo nhóm ABC (nhóm A cao hơn, nhóm C thấp hơn) như tuỳ chọn nâng cao.
* **CSL thực tế** đo từ mô phỏng và hiển thị cạnh CSL mục tiêu. **Tách rõ với fill rate** (tỷ lệ nhu cầu được đáp ứng): hai chỉ số này khác nhau.

### 2.3 Tồn kho an toàn (SS)

**Quy ước thời gian (V1.2):** kho ghi số bán cuối ngày rồi mới quyết định đặt; đơn đặt cuối ngày $t$ với lead time $k$ ngày thì hàng về **đầu** ngày $t+k$, trước giờ bán. Lead time là số ngày nguyên: $k = \text{round}(N(L, \sigma_{LT}))$, không dưới 1, với $L$ là lead time trung bình và $\sigma_{LT}$ là độ lệch chuẩn đo được. Vì chỉ xét mỗi ngày một lần, lúc chạm mức báo thì vị thế thường đã hụt dưới mức đó một phần $U$.

ROP là phân vị của nhu cầu cần phủ trước khi hàng về, trộn theo xác suất $p_k$ của từng lead time:

$$
\sum_k p_k \, P\!\left(U + D_{k-1} > ROP\right) = 1 - CSL, \qquad \mu_L = \sum_k p_k \, E\!\left[U + D_{k-1}\right], \qquad SS = ROP - \mu_L
$$

$D_{k-1}$ là nhu cầu $k-1$ ngày tới (kỳ vọng $\sum \hat d_t$, phương sai $\sum \widehat{Var}_t$); $U$ lấy theo phần dư cân bằng của nhu cầu một ngày $X$: $E[U] = E[X^2]/2E[X]$, $E[U^2] = E[X^3]/3E[X]$. Mỗi nhánh $U + D_{k-1}$ xấp xỉ **log-chuẩn** cùng kỳ vọng và phương sai, vì nhu cầu thật lệch phải. ROP tìm bằng chia đôi (`khuyen_nghi.nguong_dat`).

*Vì sao đổi (25/11/2026):* công thức cũ $SS = z\sqrt{\sum \widehat{Var}_t + (\mu_L/L)^2\sigma_{LT}^2}$ coi lead time là biến liên tục chuẩn. Khi lead time thật chỉ là 1, 2 hoặc 3 ngày, đuôi 99 % do các lần về chậm quyết định và xấp xỉ chuẩn đánh giá thấp nó. Đo trên giả lập 300 lần × 90 ngày cho 6 mặt hàng mẫu, mục tiêu 99 % chỉ đạt 97,7–99,1 %. Với công thức mới, 90 / 95 / 99 % đo được khoảng 91–93 / 95–96 / 99,2–99,8 %, tức là đạt hoặc nhỉnh hơn mục tiêu.

**Ước lượng lead time từng nhà cung cấp:**
* Ghi ngày đặt và ngày hàng về mỗi lần.
* Nếu có ít lần giao (ví dụ dưới 5 lần), **không** dùng độ lệch chuẩn vừa tính; dùng giá trị mặc định của ngành hoặc kết hợp giữa giá trị mặc định và số đo (co về mặc định).
* Hiển thị số lần giao đã dùng để ước lượng.

### 2.4 Điểm đặt hàng lại (ROP) và vị thế tồn kho

$$
ROP = \sum_{t=1}^{L} \hat d_t + SS, \qquad I_{\text{avail}} = I_{\text{on-hand}} + I_{\text{on-order}} - I_{\text{reserved}}
$$

Đặt hàng khi $I_{\text{avail}} \le ROP$. Số đơn vị Q cần đặt là số nguyên $n \ge 1$ nhỏ nhất sao cho $I_{\text{avail}} + n \cdot Q^* > ROP$.

Ghi chú vận hành: tồn kho tổng (vị thế) tăng ngay khi đặt, còn tồn kho thực chỉ tăng sau khi hàng về.

**Ngày đặt muộn nhất:** dự phóng tồn kho thực nếu không đặt thêm, tìm ngày tồn kho chạm SS, rồi trừ đi lead time.

### 2.5 Lượng đặt hợp lý (EOQ động, có trần theo hạn dùng và ngân sách)

$$
D_{\text{annual}} = \frac{365}{30} \sum_{t=1}^{30} \hat d_t, \qquad EOQ_{\text{standard}} = \sqrt{\frac{2 \cdot D_{\text{annual}} \cdot S}{H}}
$$

$$
Q^* = \min\left(EOQ_{\text{standard}}, \; \alpha \cdot \bar d \cdot T_{\text{shelf}}, \; Q_{\text{cash}}\right)
$$

* $S$: chi phí đặt hàng mỗi lần. $H$: chi phí giữ hàng mỗi đơn vị mỗi năm (tính theo tỷ lệ giữ hàng nhân giá vốn).
* $\alpha$: hệ số hạn dùng. App hiện tại dùng 0,6; cho phép cấu hình trong khoảng 0,5 đến 0,85 tuỳ mặt hàng.
* $Q_{\text{cash}}$: lượng tối đa theo ngân sách người dùng nhập (tuỳ chọn).
* Ràng buộc thực tế chưa có trong code: số lượng đặt tối thiểu (MOQ), chiết khấu số lượng, quy cách đóng gói. **[roadmap]**

### 2.6 Quy trình khuyến nghị (có người duyệt)

1. **Kiểm tra theo ngày:** mỗi ngày (và khi người dùng cập nhật tồn kho) hệ thống so $I_{\text{avail}}$ với ROP. Quét mỗi 15 phút như V1.0 là không cần thiết với tiểu thương.
2. **Tạo khuyến nghị:** mặt hàng chạm ROP được đưa vào danh sách "nên đặt", kèm số lượng $Q^*$, ngày đặt muộn nhất và lý do ngắn.
3. **Gộp theo nhà cung cấp:** các mặt hàng cùng nhà cung cấp được gom vào một đơn nháp để đạt MOQ và tiết kiệm vận chuyển (giai đoạn 2).
4. **Người dùng xem, sửa, xác nhận.** Hệ thống không tự gửi đơn trong giai đoạn 1.
5. **Gửi đơn:** giai đoạn 2, gửi qua Zalo hoặc email; khi nhà cung cấp xác nhận thì ghi ngày hàng về để cập nhật lead time.

---

## 3. CÁC MÔ-ĐUN VÀ GIAI ĐOẠN TRIỂN KHAI

### 3.1 Tổng quan theo giai đoạn

| Giai đoạn | Mô-đun | Mục tiêu |
|---|---|---|
| **1. MVP (cách B)** | Lưu dữ liệu; tài khoản; nhập liệu theo phiếu từng chủ hàng; **tài khoản chủ hàng chỉ thấy hàng của mình**; tình trạng hàng và kho; khuyến nghị đặt hàng; CSL và SS what-if; gói dịch vụ, gia hạn, trang admin đo mức dùng | Dùng được cho một kho dịch vụ có vài chủ hàng; chứng minh lõi EOQ + dự báo và đo khách có dùng thật |
| **2. Mở rộng** | Gói cấu hình ngành; gộp đơn theo nhà cung cấp; cổng nhà cung cấp; trợ lý AI có hạn mức (sửa dữ liệu có hỏi trước, sắp xếp file) | Mở sang ngành khác; tăng giá trị gói Nâng cao |
| **3. Nâng cao** | Bản đồ kệ 2D và FEFO; chuyển hàng giữa chi nhánh; giá giảm động; nhật ký kiểm toán có ảnh; hỏi đáp BI bằng ngôn ngữ tự nhiên | Dành cho cửa hàng nhiều chi nhánh |

**Để sau, chưa làm thêm cho tới khi có kho chạy thử:** tính năng riêng của gói Doanh nghiệp (nhiều kho), mở rộng trợ lý AI cho admin, tích hợp phần mềm bán hàng. Ưu tiên trước mắt là làm việc nhập liệu của nhân viên kho nhanh hơn (nhập theo phiếu, chụp phiếu xuất, đọc số bằng giọng nói).

### 3.2 Mô-đun 1: Nhập liệu và chuẩn hoá dữ liệu (giai đoạn 1)

* **Nhiều cách nhập, để người không có POS vẫn dùng được:**
  * Ghi nhanh số bán từng mặt hàng cuối ngày (mất vài phút).
  * Tải file CSV hoặc Excel doanh số (dạng dài hoặc dạng rộng); nhập được file xuất từ phần mềm bán hàng.
  * Ảnh phiếu giao hàng hoặc hoá đơn đọc bằng mô hình thị giác. **[giai đoạn 2]**
* **Kiểm tra và báo lỗi bằng tiếng Việt:** thiếu cột, ngày sai, số âm, tên mặt hàng không khớp; điền ngày thiếu bằng 0 kèm cảnh báo.
* **Chuẩn hoá tên mặt hàng:** gom các cách gọi khác nhau về một mã. **[giai đoạn 2]**
* **Dữ liệu cần theo từng mặt hàng:** giá vốn, giá bán, hạn dùng, chi phí đặt hàng, tỷ lệ giữ hàng, lead time và độ lệch, mức phục vụ.
* Phân loại ABC-XYZ động như tuỳ chọn nâng cao.

### 3.3 Mô-đun 2: Quét mã vạch tra mặt hàng (V1.3, thay cho chụp ảnh nhận diện)

**Mục đích:** tìm đúng mặt hàng trong một giây khi ghi phiếu xuất, đếm lại kho hay tra tình trạng, không phải nhớ tên.

**Luồng sử dụng:** gán mã cho mặt hàng (biểu mẫu mặt hàng hoặc cột Mã vạch trong file mẫu) → bấm vào ô quét, quét bằng máy quét cầm tay
(máy quét tự gõ mã và Enter) hoặc bằng camera nếu trình duyệt có bộ đọc mã → ở Tình trạng hàng: mở trang mặt hàng; ở Hàng xuất / bán:
cộng 1 vào dòng mặt hàng đó; ở Tồn kho theo lô: chọn mặt hàng để thêm lô. Một mã thuộc nhiều chủ hàng thì app hỏi chọn.

**Vì sao bỏ chụp ảnh nhận diện:** chưa có số đo độ chính xác trên ảnh thật, mỗi lần chụp tốn một lượt AI và ảnh phải gửi ra dịch vụ bên ngoài;
mã vạch chính xác và miễn phí.

**Giới hạn:** hàng rời, hàng tự làm (bánh pía lò, mứt cân ký, hoa) thường không có mã, vẫn tìm theo tên. Mã EAN chỉ cho biết loại hàng, không
có hạn dùng hay số lô. Camera chưa chạy trên iPhone và Chrome trên Windows ở bản không dùng thư viện ngoài; dùng máy quét cầm tay.

### 3.4 Mô-đun 3: Gói cấu hình ngành (giai đoạn 2)

Lõi EOQ, SS, ROP, FIFO giữ nguyên; mỗi ngành chỉ thay một gói gồm:

| Phần | Nội dung | Ví dụ |
|---|---|---|
| Lịch sự kiện | Ngày mùa vụ, sinh ra đặc trưng "số ngày tới sự kiện" | Bánh kẹo: Tết, Trung thu. Hoa: 8/3, 20/10. Văn phòng phẩm: khai giảng |
| Tham số mặc định | Hạn dùng, lead time, chi phí đặt, tỷ lệ giữ hàng, CSL | Hoa tươi có hạn dùng rất ngắn |
| Ràng buộc đặc thù | Quy tắc thêm | MOQ, chiết khấu số lượng |

Giữ bánh kẹo làm ngành chính được chứng minh sâu; thêm **một** ngành thứ hai làm minh hoạ, ghi rõ dữ liệu mô phỏng nếu chưa có dữ liệu thật. Bảng ngày Tết và Trung thu cho các năm xa (trước 2023 và sau 2027) cần đối chiếu lại trước khi dùng.

### 3.5 Mô-đun nâng cao (giai đoạn 3, từ V1.0, rút gọn)

* **Bản đồ kệ 2D và FEFO:** tô màu theo phần trăm hạn dùng còn lại (xanh trên 50%, vàng 20–50%, đỏ dưới 20%) để đưa hàng sắp hết hạn ra trước.
* **Chuyển hàng giữa chi nhánh:** chỉ chuyển khi chi phí vận chuyển thấp hơn thiệt hại dự kiến nếu giảm giá hoặc huỷ.

$$
\text{Chuyển hàng nếu: } C_{\text{transit}} < \Delta \text{Loss}_{\text{markdown}}
$$

* **Giá giảm động cho hàng sắp hết hạn:** chọn giá $p$ trong khoảng cho phép để tối đa số tiền thu hồi ròng.

$$
\max_{p_{\min} \le p \le p_0} \; \left[ p \cdot Q(p, t) - C_{\text{disposal}} \cdot \max\left(0, \; I_{\text{batch}} - Q(p, t)\right) \right]
$$

  * $p_0$: giá hiện hành; $p_{\min}$: giá sàn (không thấp hơn mức thu hồi tối thiểu và biên lợi nhuận mục tiêu do chủ cửa hàng đặt). Giá vốn đã chi nên không nằm trong hàm mục tiêu, nhưng phải có giá sàn để tránh bán dưới mức chấp nhận được.
  * $Q(p, t)$ cần ước lượng từ dữ liệu; khi chưa đủ dữ liệu thì dùng các mức giảm giá bậc thang cố định.
* **Nhật ký kiểm toán:** mọi điều chỉnh tồn kho ghi lý do, thời gian, người thực hiện, có ảnh xác minh.
* **Hỏi đáp BI bằng ngôn ngữ tự nhiên:** hỏi bằng tiếng Việt về số liệu vận hành; số liệu phải lấy từ công cụ tính, không để mô hình tự tính nhẩm.

---

## 4. GIAO DIỆN & HÀNH TRÌNH NGƯỜI DÙNG

### 4.1 Nguyên tắc giao diện cho người không rành công nghệ

**Màn hình đầu tiên chỉ trả lời 3 câu hỏi cho mỗi mặt hàng:**

1. **Tình trạng bây giờ:** màu xanh, cam, đỏ kèm một câu, ví dụ "Còn đủ bán khoảng 5 ngày".
2. **Việc nên làm:** ví dụ "Nên đặt 120 hộp, đặt chậm nhất ngày 18/01".
3. **Lý do trong một dòng:** ví dụ "Tết sắp tới, hàng về mất 2–3 ngày".

**Thêm 3 thông tin có tiền hoặc rủi ro cụ thể:**

* Hàng nào sắp hết hạn và số tiền có thể mất.
* Nếu không đặt thì khả năng hết hàng là bao nhiêu, nói bằng lời ("trong 20 lần chỉ khoảng 1 lần hết hàng") thay vì "CSL 95%".
* Dự báo bán vài ngày tới dưới dạng khoảng ("khoảng 18–26 hộp mỗi ngày"), kèm câu "dự báo có thể sai".

**Đổi thuật ngữ sang tiếng thường:**

| Thuật ngữ kỹ thuật | Tên hiển thị cho tiểu thương |
|---|---|
| ROP | Mức báo đặt hàng |
| SS (tồn kho an toàn) | Hàng dự phòng |
| EOQ | Lượng đặt hợp lý mỗi lần |
| CSL | Mức yên tâm không hết hàng |
| Lead time | Số ngày hàng về |

Công thức, bảng WAPE, tham số mô hình và biểu đồ mô phỏng đặt trong mục "Xem chi tiết" dành cho người muốn kiểm tra.

### 4.2 Danh sách màn hình

| Màn hình | Ai dùng | Nội dung |
|---|---|---|
| Tạo tài khoản và đăng nhập | Người quản lý kho, chủ hàng (một form); admin (trang riêng) | Email / SĐT + mật khẩu băm (V1.2); người quản lý kho tự đăng ký, chủ hàng đăng ký bằng mã mời |
| Bảng giá, Gói dịch vụ | Mọi người / người quản lý kho | Xem giá; mua hoặc gia hạn gói bằng chuyển khoản (V1.2) |
| Nhập liệu | Người quản lý kho, nhân viên kho | Ghi hàng xuất / bán trong ngày theo phiếu của từng chủ hàng, tải file, nhập tồn kho theo lô và hàng đang về, nhập thông số mặt hàng, mời chủ hàng |
| Tình trạng kho | Người dùng chính | Tổng quan: số mặt hàng, giá trị tồn, hàng sắp hết, hàng sắp hết hạn |
| Tình trạng hàng | Người dùng chính | Từng mặt hàng: tồn, đang về, hạn dùng, màu trạng thái, ngày bán hết dự kiến |
| **Khuyến nghị đặt hàng** | Người dùng chính | Đặt bao nhiêu, muộn nhất ngày nào, vì sao; thanh trượt mức yên tâm |
| Quét mã vạch | Người dùng chính | Mục 3.3: ô quét ở Tình trạng hàng, Hàng xuất / bán, Tồn kho theo lô |
| Trang chi tiết mặt hàng | Người dùng chính, chủ hàng | Trang riêng `#/mat-hang/<mã>`: mức yên tâm, biểu đồ đã bán và dự báo, công thức, lô hàng |
| Hàng của tôi | Chủ hàng gửi kho | Xem phần hàng của mình trong kho; **duyệt đề xuất nhập hàng** (Đồng ý / Sửa số / Không đặt); gửi yêu cầu cho kho; hướng dẫn cơ bản |
| Tổng quan thu nhập (admin) | Admin | Doanh thu định kỳ mỗi tháng, đã thu theo tháng (biểu đồ 12 tháng), theo gói, gia hạn và giữ chân, dùng thử chuyển trả phí, lượt AI và chi phí ước tính |
| Dữ liệu kho & chủ hàng (admin) | Admin | Hai bảng lọc và sắp xếp theo cột: theo kho (người quản lý kho) và theo chủ hàng (sạp); số chủ hàng, mặt hàng, lô, lô sắp hết hạn, số ngày có ghi trong 30 ngày, lượt AI, tiền đã trả; tải CSV. Chỉ có số đếm, không có số bán hay tiền hàng |
| Khách & gia hạn, Thanh toán (admin) | Admin | Hạn gói từng kho, soạn tin nhắc, gia hạn tay; xác nhận chuyển khoản; liên hệ gói Doanh nghiệp |
| Tài khoản & phê duyệt (admin) | Admin | Thông tin bên mua: người đăng ký, email / SĐT đăng nhập, SĐT liên hệ, địa chỉ kho, số chủ hàng dự kiến, ngày đăng ký, lần đăng nhập cuối, các tài khoản trong kho; duyệt, từ chối (có lý do), khoá, mở khoá. Không bao giờ hiện mật khẩu |
| Kiểm tra cuối ngày (admin) | Admin | Mỗi ngày 21h (hoặc bấm chạy): danh sách điểm bất thường theo 3 mức, tóm tắt do AI viết từ danh sách đó, báo cáo doanh số ngày theo kho (số lượng) |
| Chuông thông báo (riêng từng vai trò, màu theo nguồn) | Admin, chủ kho, chủ sạp | Màu: vàng = hệ thống, xanh dương = chủ sạp, tím = chủ kho, xanh lá = admin, cam = nhà cung cấp. **Chủ sạp:** hàng của mình đã nhập, đã xuất (kèm người lấy hàng), kiểm kho, kho đã đặt thêm / đơn huỷ, điểm bất thường về hàng mình. **Chủ kho:** yêu cầu của chủ sạp, nhà cung cấp xác nhận đơn, duyệt / gói / thanh toán, kiểm tra cuối ngày, thông báo của admin. **Admin:** đăng ký mới, thanh toán, liên hệ, kiểm tra, báo cáo doanh số, và tab *Toàn bộ hoạt động* (mọi việc của mọi kho, lọc theo màu) |
| Gửi yêu cầu cho kho | Chủ sạp | Cần nhập thêm / số tồn chưa đúng / việc khác, chọn mặt hàng của mình, số lượng, ghi chú; chủ kho nhận ở chuông, lưu trong lịch sử của cả hai bên |
| Gửi thông báo (admin) | Admin | Gửi cho mọi kho hoặc một kho, xem lại số người đã đọc |
| Lịch sử giao dịch | Người quản lý kho (cả kho), chủ hàng (hàng của mình), admin (mọi kho) | Mỗi dòng tô màu theo vai trò người làm, lọc theo vai trò. Ai làm gì, lúc mấy giờ: xuất / bán (kèm người lấy hàng, số tồn trước khi ghi), nhập lô, kiểm kho, đặt / nhận / huỷ đơn, nhà cung cấp xác nhận, danh mục, đăng nhập, thanh toán, duyệt; lọc theo ngày, loại, người; tải CSV |

### 4.3 Các giao diện triển khai

| Giao diện | Dành cho | Giai đoạn |
|---|---|---|
| Ứng dụng web (di động trước) | Tiểu thương, người trông hàng | 1 |
| Dashboard quản trị | Nhóm vận hành dịch vụ | 2 |
| Cổng nhà cung cấp (liên kết, không cần cài đặt) | Nhà cung cấp xác nhận đơn, giá, ngày giao | 2 |
| Trang giới thiệu và dùng thử | Khách tiềm năng | 2 |

---

## 5. VAI TRÒ, QUYỀN & DỮ LIỆU NHIỀU NGƯỜI DÙNG

**Đã chốt (V1.2): cách B, kho dịch vụ.** Một kho giữ hàng cho nhiều chủ hàng; người quản lý kho trả tiền, chủ hàng được mời vào xem phần hàng của mình.

| Vai trò | Là ai | Thấy và làm được gì |
|---|---|---|
| Admin (bên bán dịch vụ) | Nhóm vận hành Bánh Kẹo Chợ, đăng nhập ở đường dẫn riêng | Thu nhập bán dịch vụ, gia hạn, xác nhận thanh toán; **duyệt / khoá tài khoản bên mua** và xem thông tin đăng ký; dữ liệu từng kho và từng chủ hàng ở mức số đếm và mức hoạt động; **nhật ký giao dịch và báo cáo doanh số ngày (số lượng)** để kiểm tra cuối ngày. Không xem giá vốn, giá bán, giá trị tồn của khách; không thấy mật khẩu |
| Người quản lý kho dịch vụ | Khách trả tiền | Nhập liệu cho mọi chủ hàng, xem cả kho, khuyến nghị, đơn hàng, mời chủ hàng, mua gói |
| Chủ hàng (sạp) | Tiểu thương gửi hàng trong kho | Chỉ xem phần hàng của mình và khuyến nghị nhập; muốn nhập thêm thì báo kho. Tài khoản tạo bằng mã mời (dùng một lần, hết hạn sau 7 ngày) |
| Nhà cung cấp | Đại lý, nhà phân phối | Qua liên kết: xác nhận đơn và ngày giao, không cần tài khoản |

**Mô hình dữ liệu:**

* Mỗi bản ghi gắn **mã kho**; một kho không đọc được dữ liệu của kho khác (lớp `PhamVi`).
* Mỗi mặt hàng gắn **mã chủ hàng**; chủ hàng chỉ thấy mặt hàng của mình. Phần hàng của chính chủ kho là một chủ hàng riêng và không tính vào số chủ hàng của gói.
* **Chủ hàng đang gửi** = chủ hàng có ít nhất một mặt hàng trong kho. Đây là số dùng để so với giới hạn của gói.
* **Phê duyệt:** kho tự đăng ký ở trạng thái chờ duyệt (đăng nhập được nhưng chỉ thấy lời báo); admin duyệt thì dùng được và 30 ngày dùng thử tính từ ngày duyệt; từ chối hoặc khoá phải ghi lý do, khách thấy lý do. Chủ hàng theo trạng thái của kho.
* **Nhật ký giao dịch (minh bạch):** mọi thao tác ghi dữ liệu được ghi một dòng: thời điểm (giờ:phút:giây), tài khoản, vai trò, việc, mặt hàng, chủ hàng, số lượng, chi tiết (vd. số tồn trong sổ trước khi ghi, người lấy hàng). Nhật ký **chỉ ghi thêm**: không có chức năng sửa hay xoá, kể cả admin. Nhà cung cấp xác nhận qua liên kết cũng được ghi với tên nhà cung cấp.
* **Kiểm tra cuối ngày:** luật trong code tìm điểm bất thường (bán khi sổ hết hàng, lô quá hạn còn trong sổ, kiểm kho hụt nhiều, số bán tăng vọt, ghi lùi ngày, thao tác 22h–5h, kho ngừng ghi, đơn quá hẹn, giá bán dưới giá vốn, ghi dữ liệu khi gói đã hết hạn, thanh toán lệch giá gói, thanh toán chờ lâu, vượt giới hạn chủ hàng, chờ duyệt lâu, trùng số liên hệ, sai mật khẩu nhiều lần, gần hết lượt AI). AI chỉ viết tóm tắt từ danh sách, không tự tìm hay tự tính. Kho có điểm bất thường được báo qua chuông.
* Mật khẩu chỉ lưu dạng băm PBKDF2-SHA256 có muối, khoá 5 phút sau 5 lần sai, phiên 30 ngày. Có thể thay bằng Google / Zalo sau mà không đổi phần còn lại (chỉ sửa `xac_thuc.dang_nhap`).

**Gia hạn dịch vụ:** người quản lý kho tạo yêu cầu mua gói và chuyển khoản; admin xác nhận đã nhận tiền thì gói được kích hoạt. Mỗi lần xác nhận được ghi loại: mua mới (từ dùng thử), gia hạn, đổi gói, để đo chuyển đổi và giữ chân. Chưa nối cổng thanh toán.

---

## 6. MÔ HÌNH THƯƠNG MẠI (CÁCH B, GIẢ THUYẾT CẦN KIỂM CHỨNG)

### 6.1 Ai trả, tính theo gì

* **Người trả:** người quản lý kho dịch vụ. Chủ hàng không trả trực tiếp cho Bánh Kẹo Chợ; kho tự quyết có cộng vào phí gửi hàng hay không.
* **Đơn vị tính:** số **chủ hàng đang gửi hàng**, giống cách phần mềm kho cho 3PL tính theo khách gửi và khối lượng [3]. Chủ hàng thời vụ (chỉ gửi trước Tết, Trung thu) rút hết hàng thì không còn bị tính, nên kho không phải trả cho chỗ trống ngoài mùa.
* **Chu kỳ:** theo tháng, hoặc trả 12 tháng được tính 10 tháng. Thu theo tháng khớp với tiền thuê kho mà kho thu đều hằng tháng; hợp đồng thuê kho thường từ 1 năm [2].

### 6.2 Bảng giá (đã có trong app)

| Gói | Dành cho | Nội dung | Giá |
|---|---|---|---|
| Dùng thử | Mọi kho | Đủ tính năng Nâng cao, tối đa 20 chủ hàng, 100 lượt AI | Miễn phí **30 ngày** (đủ một vòng nhập hàng để so trước và sau) |
| Cơ bản | Kho nhỏ | Tối đa **5 chủ hàng** gửi, 150 mặt hàng; nhập liệu, tình trạng hàng, khuyến nghị, CSL what-if, bản tin, **tài khoản chủ hàng**; không có AI | **199.000 đ/tháng** (1.990.000 đ/năm) |
| Nâng cao | Kho dịch vụ | Tối đa **20 chủ hàng**, không giới hạn mặt hàng; thêm gộp đơn theo nhà cung cấp, chủ sạp duyệt đơn, cổng nhà cung cấp, trợ lý AI (sửa dữ liệu có hỏi trước, sắp xếp file) (**300 lượt AI/tháng**) | **449.000 đ/tháng** (4.490.000 đ/năm) |
| Doanh nghiệp | Trên 20 chủ hàng hoặc nhiều kho | Hợp đồng riêng, tích hợp phần mềm bán hàng | Liên hệ |

**So với thị trường:** phần mềm bán hàng phổ biến cho một cửa hàng có giá tham khảo 270.000–490.000 đ/tháng tuỳ gói [5][6]; phần mềm kho cho 3PL thường không công khai giá [3][4]. Giá gói Cơ bản thấp hơn phần mềm bán hàng một cửa hàng, dù phục vụ nhiều chủ hàng.

### 6.3 Kinh tế đơn vị (ví dụ minh hoạ, không phải số đo)

| Khoản | Cách tính | Kết quả |
|---|---|---|
| Tiền thuê kho mà kho thu | 15 chủ hàng × 20 m² × ~130.000 đ/m²/tháng [1][2] | ~39 triệu đ/tháng |
| Phí Bánh Kẹo Chợ (Nâng cao) | 449.000 đ | ~1,2% tiền thuê kho thu được; ~30.000 đ mỗi chủ hàng mỗi tháng |
| Ngưỡng hoà vốn cho kho | Tổng tiết kiệm của các chủ hàng ≥ phí gói | Mỗi chủ hàng tiết kiệm ~30.000 đ/tháng là đủ. Mô phỏng của dự án cho một sạp 6 mặt hàng là ~2,3 triệu đ/năm (~190.000 đ/tháng); con số này **vẫn là mô phỏng** |
| Chi phí AI của Bánh Kẹo Chợ | 300 lượt × ~30 đ/lượt (gpt-4o-mini: 0,15 USD / 1 triệu token vào, 0,60 USD / 1 triệu token ra [7]; ~5.000 token vào + 500 token ra mỗi lượt) | ~9.000 đ/tháng, khoảng 2% giá gói. Nếu đổi sang mô hình đắt hơn ~17 lần (gpt-4o) thì ~150.000 đ, tức 1/3 giá gói: phải giữ mô hình rẻ và hạn mức lượt |

Hằng số chi phí mỗi lượt (`CHI_PHI_LUOT_AI = 30` trong `may_chu/goi_dich_vu.py`) là ước tính; số thật lấy từ trang thanh toán của OpenAI sau khi chạy thử.

### 6.4 Cách tiếp cận thị trường

1. **Chẩn đoán miễn phí cho một kho:** kho đưa khoảng 90 ngày phiếu xuất và tồn kho (CSV, Excel hoặc ảnh sổ); app cho biết hàng sắp hết hạn và hàng sắp hết theo từng chủ hàng. Báo cáo ghi rõ đây là ước tính.
2. **Dùng thử 30 ngày** trên một kho thật, đo theo mục 7.1.
3. **Bán qua quan hệ chợ:** ban quản lý chợ, hội tiểu thương, nhà phân phối giao hàng tới nhiều kho. Hướng "nhà phân phối mua cho các sạp" để giai đoạn sau, khi đã có số đo.

---

## 7. ĐO HIỆU QUẢ VÀ KIỂM CHỨNG

V1.0 đưa các con số lợi ích và ROI cụ thể không có nguồn. V1.1 bỏ chúng. Hiệu quả được báo cáo từ hai nguồn:

1. **Mô phỏng nội bộ:** so ba chính sách (kinh nghiệm, EOQ cổ điển, AI + EOQ động) trên cùng nhiễu nhu cầu và lead time; nhiều lần chạy; báo chi phí, hết hàng, hết hạn, CSL thực tế, fill rate. Dữ liệu mô phỏng có cấu trúc lịch giống đặc trưng đầu vào của mô hình, nên lợi thế của AI có thể bị đánh giá cao hơn thực tế.
2. **Thử nghiệm thực tế:** trên một hoặc vài điểm bán, so với giai đoạn trước.

**Công thức lợi ích ròng** (điền số đo được, không điền số giả định):

$$
\text{Lợi ích ròng} = \text{Tiết kiệm (giảm hao hụt + giảm mất doanh thu do hết hàng)} - \text{Phí phần mềm}
$$

$$
\text{ROI ròng} = \frac{\text{Lợi ích ròng}}{\text{Phí phần mềm}}
$$

Lưu ý: ROI ròng tính trên lợi ích đã trừ phí. Không dùng tỷ lệ giữa tiết kiệm gộp và phí rồi gọi là lợi ích ròng.

**Bảng cần điền sau khi đo:**

| Chỉ số | Cách làm cũ (đo được) | Bánh Kẹo Chợ (đo được) | Nguồn số liệu |
|---|---|---|---|
| Hàng hết hạn hoặc huỷ | chưa đo | chưa đo | mô phỏng / thử nghiệm |
| Số lần hết hàng | chưa đo | chưa đo | mô phỏng / thử nghiệm |
| Vốn tồn kho trung bình | chưa đo | chưa đo | mô phỏng / thử nghiệm |
| CSL thực tế so với mục tiêu | chưa đo | chưa đo | mô phỏng |

### 7.1 Kế hoạch chạy thử ở kho thật (đạt / không đạt ghi trước)

| Bước | Việc | Ngưỡng đạt (giả thuyết, cần chốt với giảng viên hoặc nhà đầu tư) |
|---|---|---|
| Phỏng vấn | 10–15 kho nhỏ gần chợ và 10 chủ hàng: có trả tiền không, trả bao nhiêu, ai ghi phiếu | Ít nhất 5 kho nói sẽ dùng thử, 3 kho chấp nhận mức giá |
| Dùng thử 30 ngày | 1–2 kho, mỗi kho từ 3 chủ hàng | Kho ghi số từ 20/30 ngày; ít nhất một nửa chủ hàng đăng nhập mỗi tuần |
| Kết quả | So 30 ngày trước và trong khi dùng: số lần hết hàng, lượng hàng huỷ do hết hạn, số cuộc gọi hỏi tồn | Giảm được ít nhất một trong ba chỉ số; kho đồng ý trả tiền tháng tiếp theo |

Các chỉ số ghi số, đăng nhập, chuyển đổi và giữ chân đọc trực tiếp ở hai trang admin mới.

---

## 8. GIỚI HẠN & RỦI RO

* **Dữ liệu mô phỏng:** dữ liệu hiện có là mô phỏng; tham số giá và hạn dùng là giả định minh hoạ. Cần dữ liệu thật của ít nhất một quầy hàng để kiểm chứng.
* **Mô hình dự báo:** AI không luôn tốt hơn phương pháp đơn giản; app phải báo WAPE và quay về trung bình khi AI không tốt hơn.
* **Nhận diện ảnh:** chưa có số đo độ chính xác; ảnh gửi ra dịch vụ bên ngoài nên cần thông báo và có chi phí theo lượt.
* **Sổ tồn kho:** khuyến nghị chỉ đúng khi tồn kho nhập đúng. Bản web đã lưu dữ liệu (MongoDB hoặc file JSON) giữa các lần chạy.
* **Ngày mùa vụ:** bảng ngày Tết và Trung thu ở các năm xa cần đối chiếu; ngày của ngành khác phải do ngành đó cung cấp.
* **Chưa xử lý:** MOQ, chiết khấu số lượng, nhiều nhà cung cấp cho cùng mặt hàng, hàng thay thế.
* **Quyền riêng tư:** dữ liệu kinh doanh là dữ liệu nhạy cảm đối với tiểu thương; cần chính sách xuất và xoá dữ liệu, cách ly dữ liệu giữa người dùng. Từ V1.2 admin xem được nhật ký và số lượng xuất / nhập để kiểm tra, nên điều khoản sử dụng phải nói rõ điều này và khách đồng ý khi đăng ký (chưa làm màn hình điều khoản).
* **Chatbot:** nội dung hội thoại và kết quả công cụ được gửi tới dịch vụ AI bên ngoài; khoá API không được đưa lên kho mã nguồn. Chi phí gọi API do Bánh Kẹo Chợ trả, giới hạn bằng hạn mức lượt mỗi gói (mục 6.3).
* **Thị trường kho dịch vụ nhỏ chưa được đo:** chưa có số liệu công khai về số kho nhỏ giữ hàng cho tiểu thương và số chủ hàng mỗi kho; phần lớn giá kho, giá phần mềm kho phải xin báo giá. Phải phỏng vấn trước khi tin vào quy mô thị trường.
* **Người hưởng lợi khác người trả tiền:** chủ hàng được lợi nhưng kho trả tiền; nếu kho không bán lại được giá trị cho chủ hàng thì kho sẽ thấy đây là chi phí. Cần đo xem chủ hàng có đăng nhập và có nhập theo khuyến nghị không.
* **Phạm vi:** làm quá nhiều tính năng làm loãng trọng tâm; ưu tiên chiều sâu ở EOQ, SS, CSL, khuyến nghị đặt hàng và việc nhập liệu của nhân viên kho.

---

## 9. LỘ TRÌNH ĐỀ XUẤT

1. **CSL và SS:** hiển thị CSL, thanh trượt what-if, đo CSL thực tế. *Qua bước khi:* kiểm thử z đúng, SS không giảm khi CSL tăng, có số đo từ mô phỏng.
2. **Lưu dữ liệu, rồi tài khoản:** cơ sở dữ liệu cho doanh số, tham số, tồn kho, lệnh đặt; đăng nhập bằng dịch vụ có sẵn. *Qua bước khi:* người dùng A không thấy dữ liệu của B.
3. **Tình trạng hàng, tình trạng kho, khuyến nghị đặt hàng** trên giao diện thuật ngữ thường. *Qua bước khi:* một người không rành công nghệ làm theo được mà không cần hướng dẫn.
4. **Quét mã vạch** (V1.3, thay cho chụp ảnh nhận diện). *Qua bước khi:* ở kho chạy thử, đo thời gian ghi một phiếu xuất bằng máy quét so với chọn tay.
5. **Gói cấu hình ngành** và ngành thứ hai minh hoạ. *Qua bước khi:* kết quả bánh kẹo không đổi sau khi tách cấu hình; ngành thứ hai chạy hết luồng và có bảng WAPE.
6. **Dashboard quản trị, gia hạn, tài khoản chủ hàng, cổng nhà cung cấp.** Đã làm ở V1.2 (cách B).
7. **Chạy thử ở 1–2 kho thật** theo mục 7.1. *Qua bước khi:* đạt các ngưỡng đã ghi trước; nếu không đạt thì xem lại mô hình (ví dụ hướng bán qua nhà phân phối) trước khi làm thêm tính năng.
8. **Giai đoạn 3** theo nhu cầu thật của khách.

---

## 10. NGUỒN THAM KHẢO (tra ngày 25/11/2026)

Các số dưới đây là tham khảo thị trường để đặt giá giả thuyết, không phải số đo của dự án. Trước khi đưa vào bài thi, hãy mở lại từng liên kết để kiểm tra con số và ngày đăng.

1. Thư viện Pháp luật, "Giá thuê kho xưởng phía Nam có xu hướng tiếp tục tăng?" (dẫn số liệu CBRE: giá thuê kho xây sẵn năm 2025 khoảng 5,0 USD/m²/tháng). https://thuvienphapluat.vn/phap-luat-nha-dat/gia-thue-kho-xuong-phia-nam-co-xu-huong-tiep-tuc-tang-6176.html
2. Muaban.net, tin cho thuê kho nhỏ ở TP.HCM (giá theo m², m³, pallet; hợp đồng thường từ 1 năm). https://muaban.net/bat-dong-san/cho-thue-nha-xuong-nha-kho-ho-chi-minh?area=0-250 và https://muaban.net/bat-dong-san/cho-thue-nha-xuong-nha-kho-quan-tan-phu-ho-chi-minh/kho-dien-tich-nho-lon-co-o-ke-de-hang-si-le-tmdt-quan-ly-theo-barcodes-id68532744
3. Lark, "10 hệ thống kho 3PL" (biết chủ sở hữu từng hàng hoá; tính phí theo thời gian lưu, xử lý, số đơn; nhiều hãng không công khai giá). https://www.larksuite.com/vi_vn/blog/3pl-warehouse-system
4. Boxme, eFEX: dịch vụ lưu kho, giá lưu kho theo m³ mỗi ngày phải liên hệ. https://boxme.asia và https://efex.vn/en/pricing
5. Quasa, so sánh Sapo và KiotViet (KiotViet: gói Hỗ trợ 270.000 đ, Chuyên nghiệp 330.000 đ, Cao cấp 490.000 đ mỗi tháng). https://quasa.io/vi/media/sapo-hay-kiotviet-ban-da-kenh-co-the-dang-them-phi-hon-gia-goi-re
6. MISA eShop, bảng giá phần mềm quản lý bán hàng cho hộ kinh doanh. https://www.misaeshop.vn/?p=24283
7. OpenAI, bảng giá API (gpt-4o-mini: 0,15 USD / 1 triệu token vào, 0,60 USD / 1 triệu token ra). https://developers.openai.com/api/docs/pricing
