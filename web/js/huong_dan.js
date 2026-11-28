// HƯỚNG DẪN SỬ DỤNG cho từng bên (V1.3): người quản lý kho, chủ sạp, admin đều có mục "Hướng dẫn" trong menu; nhà cung cấp có khung
// hướng dẫn ngay trên trang đơn. Nội dung theo từng tính năng nằm ở huong_dan_noi_dung.js; file này chỉ vẽ.
//   1. Cách dùng từng tính năng   (theo vai trò; liên kết #/huong-dan/<mã tính năng> mở thẳng một tính năng)
//   2. Luồng giữa các bên         (quản lý kho, chủ sạp, nhà cung cấp, admin)
//   3. Tìm hiểu sâu (chỉ quản lý kho): app tính thế nào, sơ đồ mã nguồn
import { e, tt } from "./nen_tang.js";
import { HUONG_DAN } from "./huong_dan_noi_dung.js";

// ---------------------------------------------------------------- 2. luồng giữa các bên
const LAN = [
  { ten: "① Người quản lý kho", phu: "người dùng chính, trả tiền dịch vụ", nut: [
    ["Đăng ký, chọn gói", "Tự đăng ký và chờ admin duyệt; dùng thử 30 ngày tính từ ngày duyệt. Sau đó chọn gói theo số chủ hàng đang gửi hàng và chuyển khoản."],
    ["Nhập liệu", "Ghi hàng xuất / bán mỗi tối theo phiếu từng chủ hàng (có thể quét mã), cập nhật tồn kho theo lô, hoặc nhập file Excel mẫu."],
    ["Khuyến nghị và xử lý", "Mỗi mặt hàng: đặt bao nhiêu, muộn nhất ngày nào, vì sao; mặt hàng có cảnh báo kèm nút xử lý đúng nguyên nhân."],
    ["Gửi chủ sạp duyệt", "Gộp đơn nháp theo nhà cung cấp, sửa số, gửi chủ sạp duyệt hàng của họ; chủ sạp chưa có tài khoản thì gọi điện rồi ghi thay."],
    ["Đặt đơn", "Chỉ đặt hàng của kho và dòng chủ sạp đã đồng ý; gửi tin nhắn có liên kết cho nhà cung cấp. App không tự gửi đơn."],
    ["Nhận hàng", "Ghi ngày hàng về: tạo lô tồn kho mới, báo chủ sạp, thêm một số đo “số ngày hàng về” cho nhà cung cấp."]] },
  { ten: "② Chủ sạp", phu: "gửi hàng trong kho", nut: [
    ["Nhận mã mời", "Kho tạo mã mời; chủ sạp mở trang đăng nhập › “có mã mời” để tạo tài khoản."],
    ["Xem hàng của mình", "Chỉ thấy mặt hàng của mình: tồn kho, màu trạng thái, gợi ý nhập thêm, lô sắp hết hạn; quét mã để mở nhanh."],
    ["Duyệt đề xuất", "Kho đề nghị nhập thêm: chủ sạp Đồng ý (sửa số được) hoặc Không đặt. Kho chỉ đặt những dòng được đồng ý."],
    ["Gửi yêu cầu cho kho", "Cần nhập thêm, số tồn sai, việc khác: kho trả lời nhận đặt, không đặt hoặc đã xử lý, kèm lời nhắn."]] },
  { ten: "③ Nhà cung cấp", phu: "vào bằng liên kết, không cần tài khoản", nut: [
    ["Nhận liên kết đơn", "Mỗi liên kết chỉ mở đúng một đơn, không lộ giá vốn hay tồn kho của bên mua."],
    ["Xác nhận, báo ngày giao", "Chọn ngày giao được, để lại lời nhắn; kho nhận thông báo và ngày dự kiến hàng về được cập nhật."],
    ["Giao hàng", "Khi kho ghi “đã nhận”, vòng lặp khép lại và quay về bước nhập liệu."]] },
  { ten: "④ Admin", phu: "nhóm vận hành dịch vụ", nut: [
    ["Duyệt kho mới", "Xem thông tin đăng ký rồi duyệt, từ chối hoặc khoá tài khoản."],
    ["Xác nhận thanh toán", "Thấy tiền chuyển khoản về đúng nội dung thì bấm “Đã nhận tiền”: gói của kho được kích hoạt ngay."],
    ["Theo dõi và kiểm tra", "Hạn gói, nhắc gia hạn, mức dùng thật của từng kho, kiểm tra cuối ngày lúc 21h. Admin không thấy giá vốn, giá bán hay tiền hàng của khách."]] },
];

// ---------------------------------------------------------------- 3. app tính thế nào
const TINH = [
  ["Dữ liệu vào", "4 nguồn", "<b>Doanh số theo ngày</b> (ghi tay hoặc file), <b>số ngày hàng về</b> của từng nhà cung cấp (đo từ đơn đã nhận), <b>hạn dùng theo lô</b>, và <b>lịch sự kiện mùa vụ</b> của ngành (bánh kẹo: Tết, Trung thu). Ngày hết hàng được đánh dấu để không bị hiểu là bán 0."],
  ["Dự báo nhu cầu", "AI + độ bất định", "So sánh ba cách trên 30% dữ liệu cuối mà mô hình chưa học: Gradient Boosting trên đặc trưng lịch, thống kê mùa vụ, và trung bình đơn giản. Dùng cách có sai số (WAPE) thấp nhất và nói rõ đang dùng cách nào. Cùng lúc ước lượng độ dao động: Var = a·d̂ + b·d̂², không thấp hơn mức Poisson. Dưới 60 ngày số liệu: dùng ước lượng của người bán trộn với số đã đo."],
  ["Mức yên tâm → z", "CSL", "Mức yên tâm (CSL) là xác suất không hết hàng trong một chu kỳ đặt hàng. z = Φ⁻¹(CSL): 90% → 1,28; 95% → 1,645; 99% → 2,33. Mặc định 95%, đổi được cho từng mặt hàng."],
  ["Hàng dự phòng (SS)", "", "SS = z × √( tổng độ dao động nhu cầu trong lúc chờ hàng + (nhu cầu mỗi ngày)² × độ dao động của số ngày hàng về ). Hàng về càng thất thường, dự phòng càng lớn."],
  ["Mức báo đặt hàng (ROP)", "", "ROP = nhu cầu dự báo trong lúc chờ hàng + SS. So với <b>hàng khả dụng</b> = tồn thực + hàng đang về − hàng khách đã đặt giữ. Khả dụng ≤ ROP thì nên đặt."],
  ["Lượng đặt Q*", "có trần", "Q* = số nhỏ nhất trong ba số: EOQ = √(2·D·S/H) (cân bằng chi phí đặt và chi phí giữ), <b>trần hạn dùng</b> (chỉ nhập lượng bán kịp trong 60% hạn dùng), và <b>trần ngân sách</b> nếu bạn nhập. Làm tròn theo quy cách đóng gói."],
  ["Ngày đặt muộn nhất", "", "Dự phóng tồn kho thực từng ngày nếu không đặt thêm (bán lô gần hết hạn trước, loại hàng quá hạn), tìm ngày tồn kho chạm mức dự phòng, rồi lùi lại số ngày hàng về."],
  ["Khuyến nghị bằng lời", "3 câu", "Con số được đổi thành ba câu: tình trạng, việc nên làm, lý do; kèm rủi ro nói bằng lời (“trong 20 lần khoảng 1 lần hết hàng”) và số tiền có thể mất vì hết hạn. Thuật ngữ kỹ thuật chỉ xuất hiện trong mục “Xem chi tiết”."],
  ["Người duyệt", "bạn quyết định", "Người dùng xem, sửa số lượng rồi mới xác nhận đơn. Sau khi nhận hàng, ngày về thật quay lại làm dữ liệu vào cho lần tính sau."],
];

// ---------------------------------------------------------------- 4. sơ đồ mã nguồn
const TANG = [
  { ten: "web/  ·  giao diện chạy trong trình duyệt", phu: "HTML + CSS + JavaScript thuần, không cần bước build", tep: [
    ["index.html · kieu.css", "Trang duy nhất và toàn bộ kiểu dáng (màu, thẻ, bảng, sơ đồ). Sửa màu hay cỡ chữ: vào các biến đầu file kieu.css."],
    ["js/ung_dung.js", "Điểm vào: định tuyến #/trang (trang công khai, đăng nhập user, đăng nhập admin ở #/quan-tri), khung trang (thanh bên trên máy tính, thanh dưới đáy trên điện thoại), MENU theo vai trò và theo gói, chọn giao diện gọn / ấm. Thêm một màn hình: thêm một dòng vào MENU."],
    ["js/bieu_tuong.js", "Logo EOQ Bánh Kẹo Chợ (đứng yên, vẽ dần, lặp khi đang tải) và biểu tượng nét SVG dùng ở menu, thanh trên, thanh dưới đáy."],
    ["js/tai_khoan.js", "Đăng nhập, đăng ký, đăng ký bằng mã mời, bảng giá công khai, màn hình Gói dịch vụ (mua / gia hạn bằng chuyển khoản), đổi mật khẩu."],
    ["js/tro_ly.js", "Trợ lý AI nổi ở góc: hỏi đáp, thẻ đề xuất có nút Xác nhận (chỉ gọi các đường dẫn API được phép)."],
    ["js/nen_tang.js", "Dùng chung: goi() gọi API kèm token, định dạng số / tiền / ngày, thông báo, ngăn kéo, thẻ 3 câu hỏi."],
    ["js/chu_kho.js", "Năm màn hình của chủ kho: nhập liệu (6 thẻ con, có nhập file Excel xem trước), tình trạng kho, tình trạng hàng, khuyến nghị, đơn hàng."],
    ["js/ma_vach.js", "Ô quét mã vạch: máy quét cầm tay (mọi máy) và camera nếu trình duyệt có sẵn bộ đọc mã."],
    ["js/chi_tiet.js", "Trang chi tiết một mặt hàng (#/mat-hang/mã): chọn mức yên tâm, biểu đồ, công thức với số thật, bảng WAPE, mô phỏng."],
    ["js/cac_ben.js", "Màn hình của chủ hàng (có hướng dẫn cơ bản), của admin (khách, thanh toán), và cổng nhà cung cấp."],
    ["js/bieu_do.js", "Hai biểu đồ SVG vẽ tay: đã bán + dự báo, và tồn kho dự kiến."],
    ["js/huong_dan.js", "Chính trang này: nội dung hướng dẫn và các sơ đồ đều là dữ liệu ở đầu file."]] },
  { ten: "may_chu/  ·  máy chủ API (FastAPI)", phu: "mỗi yêu cầu: token → tài khoản → phạm vi một kho → dịch vụ → JSON", tep: [
    ["ung_dung.py", "Khai báo đường dẫn /api/..., kiểm tra vai trò và gói dịch vụ (tính năng, hết hạn chỉ xem), phục vụ thư mục web/. Không chứa công thức."],
    ["xac_thuc.py", "Tài khoản: mật khẩu băm PBKDF2, khoá 5 phút sau 5 lần sai, hai cổng đăng nhập (user / admin), đăng ký, mã mời chủ hàng, phiên 30 ngày."],
    ["goi_dich_vu.py", "Bảng giá theo số chủ hàng, tính năng từng gói, lượt AI, yêu cầu mua gói → admin xác nhận → gia hạn; báo cáo thu nhập và dữ liệu kho cho admin."],
    ["phe_duyet.py · thong_bao.py", "Duyệt / từ chối / khoá tài khoản bên mua; thông báo riêng từng vai trò, tô màu theo nguồn."],
    ["nhat_ky.py · kiem_tra.py", "Nhật ký giao dịch chỉ ghi thêm (ai, làm gì, lúc nào); kiểm tra cuối ngày tìm điểm bất thường và báo cáo doanh số."],
    ["dich_vu.py", "Nghiệp vụ: danh mục, mã vạch, sổ bán, lô hàng, tính khuyến nghị cho từng mặt hàng, câu chữ hiển thị, đơn hàng."],
    ["nhap_file.py", "File Excel mẫu riêng của kho; đọc file, xem trước từng thay đổi (lỗi có sheet, dòng, cột) rồi mới ghi."],
    ["cong_cu_ai.py", "Công cụ cho trợ lý AI (đọc số liệu, tạo thẻ đề xuất) và câu mẫu dự phòng: bản tin, tin đặt hàng, tin nhắc gia hạn."],
    ["kho_du_lieu.py", "Lưu dữ liệu (MongoDB hoặc file JSON) và lớp PhamVi tự gắn mã kho vào mọi lệnh: khách này không đọc được dữ liệu khách khác."],
    ["du_lieu_mau.py", "Dữ liệu mẫu mô phỏng cho bốn khách và các tài khoản demo."]] },
  { ten: "tro_ly_ai/  ·  phần dùng AI bên ngoài", phu: "cần khoá API; AI không tự tính số", tep: [
    ["giai_thich.py", "Giải thích khuyến nghị bằng lời, chỉ từ các con số app đã tính."],
    ["tro_ly_web.py", "Trợ lý của bản web: vòng gọi công cụ cho người quản lý kho và admin, viết lại bản tin / tin nhắn. Không tự tính số, không tự ghi."],
    ["ket_noi.py", "Đọc khoá API và mô hình, tạo kết nối, đổi lỗi API thành câu tiếng Việt."]] },
  { ten: "tinh_toan/  ·  lõi tính toán", phu: "numpy / pandas / scikit-learn, không phụ thuộc web, kiểm thử được riêng", tep: [
    ["du_bao_ai.py", "Dự báo theo mùa vụ: Gradient Boosting, so sánh WAPE ngoài mẫu với mô hình mùa vụ và trung bình, ước lượng phương sai."],
    ["khuyen_nghi.py", "SS, ROP, Q* có trần hạn dùng và ngân sách, ngày đặt muộn nhất, what-if mức yên tâm, đo CSL thực tế và fill rate bằng mô phỏng, ước lượng số ngày hàng về."],
    ["nganh.py", "Gói cấu hình ngành: lịch sự kiện, tham số mặc định, ràng buộc. Thêm ngành mới: thêm một mục vào GOI."],
    ["loi.py", "Lõi gốc: đọc và kiểm tra file doanh số, mô hình thống kê mùa vụ (Tết, Trung thu), mô phỏng tồn kho từng ngày."],
    ["nhieu_mat_hang.py", "Mô phỏng cả cửa hàng (nhập gộp, ràng buộc vốn và sức chứa) cho phần nghiên cứu; bản web dùng lại bộ sinh nhu cầu ngẫu nhiên."]] },
  { ten: "nghien_cuu/  ·  mô phỏng cho bài thi", phu: "chạy bằng python -m nghien_cuu.pipeline, không cần máy chủ", tep: [
    ["pipeline.py", "Sinh dữ liệu mô phỏng, so sánh các chính sách đặt hàng qua nhiều lần chạy, ghi bảng và hình vào output/."]] },
  { ten: "Nơi lưu dữ liệu", phu: "MongoDB database smartstock_ai · hoặc file du_lieu_cua_toi/smartstock.json khi MongoDB tắt", tep: [
    ["khach · tai_khoan · phien", "Khách của dịch vụ (gói, hạn), tài khoản (mật khẩu đã băm) và phiên đăng nhập."],
    ["ma_moi · yeu_cau_thanh_toan · lien_he · ban_tin · luot_ai", "Mã mời chủ hàng, yêu cầu mua gói chờ xác nhận, liên hệ gói Doanh nghiệp, bản tin AI đã viết trong ngày, lượt AI theo tháng."],
    ["nhat_ky · thong_bao · kiem_tra", "Nhật ký giao dịch (chỉ ghi thêm), thông báo theo vai trò, kết quả kiểm tra cuối ngày."],
    ["chu_hang · nha_cung_cap · mat_hang", "Danh mục của từng kho; mỗi mặt hàng ghi rõ của chủ hàng nào."],
    ["doanh_so · lo_hang · don_hang", "Số bán theo ngày, tồn kho theo lô có hạn dùng, đơn hàng và ngày hàng về."]] },
];
const MUI_TANG = ["gọi /api/... kèm token", "gọi hàm", "gọi hàm tính", "đọc / ghi qua PhamVi (luôn kèm mã kho)"];

// ---------------------------------------------------------------- vẽ
const TAB_KHO = [["dung", "Cách dùng từng tính năng"], ["ben", "Luồng giữa các bên"], ["tinh", "Tìm hiểu sâu: app tính thế nào"], ["ma", "Tìm hiểu sâu: sơ đồ mã nguồn"]];
const TAB_KHAC = [["dung", "Cách dùng từng tính năng"], ["ben", "Luồng giữa các bên"]];
const tt_hd = { tab: "dung", dung: null, ben: "0-0", tinh: 0, ma: "0-0", vai: null, hash: null };

const o_sd = (stt, ten, phu, chon, khoa) => `<button class="nut-sd ${chon ? "chon" : ""}" data-chon="${khoa}" aria-pressed="${chon}">${stt !== "" ? `<span class="stt">${stt}</span>` : ""}<b>${e(ten)}</b><small class="phu">${e(phu)}</small></button>`;
const noi = (ds) => ds.join(`<span class="mui" aria-hidden="true">→</span>`);

function ve_dung() {
  const nhom = HUONG_DAN[tt.toi.vai_tro] || [], tat_ca = nhom.flatMap((n) => n.muc);
  const b = tat_ca.find((x) => x.ma === tt_hd.dung) || tat_ca[0], i = tat_ca.indexOf(b);
  return `<p class="phu">Bấm một tính năng để xem dùng để làm gì và làm từng bước thế nào. Ở đầu mỗi màn hình có nút <b>? Cách dùng màn hình này</b> dẫn thẳng tới đây.</p>
    <div class="hd-lo">
      <nav class="hd-ds" aria-label="Các tính năng">${nhom.map((n) => `<div class="hd-nhom"><span class="nhan-nhom">${e(n.nhom)}</span>
        ${n.muc.map((x) => `<button data-chon="${e(x.ma)}" class="${x.ma === b.ma ? "chon" : ""}" aria-pressed="${x.ma === b.ma}"><b>${e(x.ten)}</b><small class="phu">${e(x.ngan)}</small></button>`).join("")}</div>`).join("")}</nav>
      <div class="the chi-dan hd-noi" id="hd_noi"><h2 style="margin-top:0">${e(b.ten)}</h2><p>${e(b.muc_dich)}</p>
        <h3 style="margin-top:.8rem">Làm thế nào</h3><ol>${b.buoc.map((x) => `<li>${x}</li>`).join("")}</ol>
        ${b.luu_y ? `<div class="bao canh"><b>Lưu ý:</b> ${e(b.luu_y)}</div>` : ""}
        <div class="hang-nut" style="margin-top:.8rem"><a class="nut" href="#/${e(b.mo)}">Mở màn hình này →</a>
          ${i < tat_ca.length - 1 ? `<button class="nut phu2" data-chon="${e(tat_ca[i + 1].ma)}">Tính năng kế tiếp: ${e(tat_ca[i + 1].ten)}</button>` : ""}</div></div>
    </div>`;
}

function ve_ben() {
  const [i, j] = tt_hd.ben.split("-").map(Number), n = LAN[i].nut[j];
  return `<p class="phu">Mỗi hàng là một bên, đọc từ trái sang phải. Bấm một ô để xem bên đó làm gì ở bước đó.</p>
    <div class="the">${LAN.map((l, a) => `<div class="lan"><div class="ten-lan">${e(l.ten)}<small class="phu">${e(l.phu)}</small></div>
      <div class="so-do">${noi(l.nut.map((x, b) => o_sd("", x[0], "", a === i && b === j, `${a}-${b}`)))}</div></div>`).join("")}</div>
    <div class="the chi-dan" style="margin-top:1rem"><h3>${e(LAN[i].ten)} · ${e(n[0])}</h3><p>${e(n[1])}</p></div>
    <div class="bao tin"><b>Các bên nối với nhau thế nào:</b> người quản lý kho đăng ký (admin duyệt, xác nhận thanh toán) → nhập liệu và nhận khuyến nghị →
      gửi chủ sạp duyệt hàng của họ (chủ sạp cũng tự gửi yêu cầu cho kho) → kho đặt các dòng đã đồng ý và gửi liên kết → nhà cung cấp xác nhận ngày giao →
      nhận hàng → số ngày hàng về thật quay lại làm khuyến nghị lần sau chính xác hơn.</div>`;
}

function ve_tinh() {
  const b = TINH[tt_hd.tinh];
  return `<p class="phu">Đường đi của con số, từ dữ liệu bạn nhập tới câu “nên đặt bao nhiêu”. Bấm một ô để xem công thức và ý nghĩa.</p>
    <div class="so-do">${noi(TINH.map((x, i) => o_sd(i + 1, x[0], x[1], i === tt_hd.tinh, i)))}</div>
    <div class="the chi-dan" style="margin-top:1rem"><h3>${tt_hd.tinh + 1}. ${e(b[0])}</h3><p>${b[2]}</p></div>
    <div class="bao canh"><b>Giới hạn cần biết:</b> dữ liệu mẫu là mô phỏng; chưa xử lý số lượng đặt tối thiểu, chiết khấu số lượng, nhiều nhà cung cấp cho một mặt hàng;
      Mọi con số hiệu quả phải đo lại bằng dữ liệu thật.</div>`;
}

function ve_ma() {
  const [i, j] = tt_hd.ma.split("-").map(Number), t = TANG[i].tep[j];
  return `<p class="phu">Mã nguồn chia thành các tầng, tầng trên chỉ gọi tầng ngay dưới. Bấm một file để biết nó làm gì và khi nào cần sửa nó.</p>
    ${TANG.map((g, a) => `<div class="tang"><div class="ten-tang"><span>${e(g.ten)}</span><small class="phu">${e(g.phu)}</small></div>
      <div class="tep">${g.tep.map((x, b) => `<button data-chon="${a}-${b}" class="${a === i && b === j ? "chon" : ""}">${e(x[0])}</button>`).join("")}</div></div>
      ${a < TANG.length - 1 ? `<div class="mui-xuong">↓ <small class="phu">${MUI_TANG[a]}</small></div>` : ""}`).join("")}
    <div class="the chi-dan" style="margin-top:1rem"><h3>${e(t[0])}</h3><p>${e(t[1])}</p></div>
    <div class="bao tin">Quy tắc phụ thuộc: <b>web → may_chu → tro_ly_ai → tinh_toan</b>. Lõi tính toán không biết gì về web hay AI nên kiểm thử được bằng <code>python -m pytest tests -q</code>.
      Chi tiết cho người phát triển nằm trong file AGENTS.md của dự án.</div>`;
}

export async function ve(el) {
  const kho = tt.toi.vai_tro === "chu_kho", tab = kho ? TAB_KHO : TAB_KHAC;
  if (tt_hd.vai !== tt.toi.vai_tro) Object.assign(tt_hd, { vai: tt.toi.vai_tro, tab: "dung", dung: null });
  const [, , ma_mo] = location.hash.split("/");                       // #/huong-dan/<mã>: từ nút "? Cách dùng màn hình này"
  if (ma_mo && location.hash !== tt_hd.hash) { tt_hd.hash = location.hash; tt_hd.tab = "dung"; tt_hd.dung = decodeURIComponent(ma_mo); }
  if (!tab.some(([m]) => m === tt_hd.tab)) tt_hd.tab = "dung";
  el.innerHTML = `<h1>${kho ? "Hướng dẫn & sơ đồ" : "Hướng dẫn sử dụng"}</h1><p class="phu">Hướng dẫn cho vai trò <b>${e(tt.toi.ten_vai_tro)}</b>: chỉ các tính năng bạn dùng được.</p>
    <div class="the-tab">${tab.map(([m, t]) => `<button data-tab="${m}" class="${tt_hd.tab === m ? "chon" : ""}">${t}</button>`).join("")}</div>
    <div id="o_hd">${{ dung: ve_dung, ben: ve_ben, tinh: ve_tinh, ma: ve_ma }[tt_hd.tab]()}</div>`;
  el.querySelectorAll("[data-tab]").forEach((b) => (b.onclick = () => { tt_hd.tab = b.dataset.tab; ve(el); }));
  el.querySelectorAll("#o_hd [data-chon]").forEach((b) => (b.onclick = () => {
    const v = b.dataset.chon;
    tt_hd[tt_hd.tab] = tt_hd.tab === "dung" || v.includes("-") ? v : Number(v);
    ve(el);
    if (tt_hd.tab === "dung" && window.innerWidth < 760) el.querySelector("#hd_noi")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }));
}
