# Tài liệu từng tính năng

Mỗi file mô tả một tính năng của **EOQ Bánh Kẹo Chợ**: làm gì, cách dùng, cách hoạt động, quy tắc, API, dữ liệu, code, test và
chỗ cần sửa. Các file theo cùng một khung mục để dễ tra. Quy trình chỉnh sửa và bản đồ code chung vẫn ở [`AGENTS.md`](../../AGENTS.md);
thuật toán, tham số và lịch sử ở [`DU_AN.md`](../DU_AN.md).

Khi thêm hoặc đổi một tính năng, sửa luôn file tương ứng ở đây (cùng lúc với hướng dẫn trong `web/js/huong_dan_noi_dung.js`).

## Nghiệp vụ kho

| # | Tính năng | Tóm tắt |
|---|---|---|
| 01 | [Tổng quan kho và khuyến nghị nhập](01_tong_quan_va_khuyen_nghi.md) | Màn hình tổng quan, thẻ 3 câu, hàng dự phòng, mức báo đặt hàng, lượng đặt, ngày đặt muộn nhất, thử mức yên tâm |
| 02 | [Dự báo nhu cầu](02_du_bao_nhu_cau.md) | Chọn mô hình theo WAPE, phương sai, gói ngành, ngày sự kiện |
| 03 | [Mặt hàng và trang chi tiết](03_mat_hang_va_trang_chi_tiet.md) | Thêm / sửa / xoá mặt hàng, trang `#/mat-hang/<mã>`, biểu đồ, gộp mặt hàng trùng |
| 04 | [Tồn kho, lô và hạn dùng](04_ton_kho_lo_va_han_dung.md) | Lô, ghi số bán, nhập, kiểm kho, FEFO, hàng quá hạn, nút xử lý việc cần làm |
| 05 | [Đơn hàng và mua kèm](05_don_hang_va_mua_kem.md) | Đơn nháp theo nhà cung cấp, mua kèm, đặt, nhận hàng, số ngày hàng về |
| 06 | [Chủ sạp duyệt đơn](06_chu_sap_duyet_don.md) | Trạng thái duyệt từng dòng, gửi duyệt, ghi thay, chỉ đặt dòng đã đồng ý |
| 07 | [Yêu cầu của chủ sạp](07_yeu_cau_chu_sap.md) | Chủ sạp gửi yêu cầu, kho trả lời; chủ sạp xem hàng của mình |
| 08 | [Cổng nhà cung cấp](08_cong_nha_cung_cap.md) | Nhà cung cấp xem đơn qua liên kết, xác nhận, báo ngày giao |
| 12 | [Mã vạch](12_ma_vach.md) | Kiểm tra, trùng mã, tra cứu, ô quét bằng máy quét hoặc camera |

## Nhập dữ liệu và AI

| # | Tính năng | Tóm tắt |
|---|---|---|
| 09 | [Nhập file Excel](09_nhap_file_excel.md) | File mẫu, xem trước, luật ghi, khớp tên viết khác, tự chỉ tên lạ |
| 10 | [AI sắp xếp file lộn xộn](10_ai_sap_xep_file.md) | AI chỉ trả kế hoạch, code kiểm và áp, ghi từng chỗ đổi; bảng sửa trực tiếp từng ô |
| 11 | [Trợ lý AI](11_tro_ly_ai.md) | Chat có công cụ, thẻ đề xuất sửa dữ liệu, giải thích, câu mẫu khi không có AI, chống prompt injection |

## Tài khoản, gói và quản trị

| # | Tính năng | Tóm tắt |
|---|---|---|
| 13 | [Tài khoản và phê duyệt](13_tai_khoan_va_phe_duyet.md) | Hai cổng đăng nhập, mật khẩu, phiên, đăng ký, mã mời, duyệt tài khoản |
| 14 | [Gói dịch vụ và thanh toán](14_goi_dich_vu_va_thanh_toan.md) | Giá, quyền theo gói, giới hạn, lượt và token AI, yêu cầu thanh toán |
| 15 | [Quản trị (admin)](15_quan_tri_admin.md) | Tổng quan thu nhập, dữ liệu kho và chủ hàng, gửi thông báo |
| 16 | [Kiểm tra cuối ngày](16_kiem_tra_cuoi_ngay.md) | Luật kiểm tra, việc đang chờ, chạy tự động |
| 17 | [Nhật ký giao dịch](17_nhat_ky_giao_dich.md) | Nhật ký chỉ ghi thêm, ai xem được dòng nào |
| 18 | [Thông báo](18_thong_bao.md) | Ai nhận gì, màu theo nguồn, chuông thông báo |

## Giao diện, hạ tầng và nghiên cứu

| # | Tính năng | Tóm tắt |
|---|---|---|
| 19 | [Hướng dẫn sử dụng](19_huong_dan_su_dung.md) | Trang hướng dẫn mọi vai trò, nút "? Cách dùng màn hình này", sơ đồ |
| 20 | [Giao diện và khung app](20_giao_dien_khung_app.md) | Menu theo vai trò, thanh bên / thanh đáy, logo, hai chế độ, chuyển động, tiện ích nền tảng |
| 21 | [Lưu trữ dữ liệu](21_luu_tru_du_lieu.md) | MongoDB / file, cách ly theo kho, biến môi trường, dữ liệu mẫu |
| 22 | [Triển khai Hugging Face Spaces](22_trien_khai_hugging_face.md) | Điểm vào ZeroGPU, cổng, Secrets |
| 23 | [Nghiên cứu và mô phỏng](23_nghien_cuu_mo_phong.md) | Pipeline mô phỏng, chính sách A/B/C/D, kết quả cho bài thi |
