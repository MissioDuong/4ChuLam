// ĐIỂM VÀO giao diện: định tuyến bằng #/trang, khung trang, menu theo vai trò.
//   Chưa đăng nhập: #/dang-nhap (người quản lý kho + chủ hàng, một form chung) · #/dang-ky · #/dang-ky/<mã mời> · #/bang-gia
//                   #/quan-tri (đăng nhập admin, đường dẫn riêng, không có liên kết từ trang user)
//   Không cần đăng nhập: #/ncc/<liên kết> (cổng nhà cung cấp) · #/bang-gia
//   Đã đăng nhập: MENU[vai trò] quyết định có những màn hình nào. "Hướng dẫn & sơ đồ" chỉ có ở người quản lý kho.
import { tt, goi, dat_token, e, ngay, thu, dong_ngan } from "./nen_tang.js";
import * as chu_kho from "./chu_kho.js";
import * as cac_ben from "./cac_ben.js";
import * as huong_dan from "./huong_dan.js";
import * as tai_khoan from "./tai_khoan.js";
import * as tro_ly from "./tro_ly.js";
import * as quan_tri from "./quan_tri.js";
import * as lich_su from "./lich_su.js";
import * as chuong from "./chuong.js";
import { ve_trang_mat_hang } from "./chi_tiet.js";
import { huong_dan_cua_man_hinh } from "./huong_dan_noi_dung.js";

// Mỗi mục: [mã trang, tên, số bước hoặc biểu tượng, hàm vẽ, tính năng cần có trong gói (nếu có)]
export const MENU = {
  chu_kho: [
    { nhom: "Làm hằng ngày, theo thứ tự", muc: [
      ["nhap", "Nhập liệu", 1, chu_kho.ve_nhap],
      ["kho", "Tình trạng kho", 2, chu_kho.ve_kho],
      ["hang", "Tình trạng hàng", 3, chu_kho.ve_hang],
      ["khuyen-nghi", "Khuyến nghị đặt hàng", 4, chu_kho.ve_khuyen_nghi],
      ["don", "Đơn hàng", 5, chu_kho.ve_don, "don_hang"],
    ] },
    { nhom: "Công cụ", muc: [["lich-su", "Lịch sử giao dịch", "🕘", lich_su.ve]] },
    { nhom: "Tài khoản", muc: [["goi", "Gói dịch vụ", "★", tai_khoan.ve_goi], ["tai-khoan", "Tài khoản", "👤", tai_khoan.ve_tai_khoan]] },
    { nhom: "Trợ giúp", muc: [["huong-dan", "Hướng dẫn & sơ đồ", "?", huong_dan.ve]] },
  ],
  chu_hang: [
    { nhom: "Hàng gửi kho", muc: [["hang-cua-toi", "Hàng của tôi", 1, cac_ben.ve_chu_hang], ["lich-su", "Lịch sử hàng của tôi", 2, lich_su.ve]] },
    { nhom: "Tài khoản", muc: [["tai-khoan", "Tài khoản", "👤", tai_khoan.ve_tai_khoan]] },
    { nhom: "Trợ giúp", muc: [["huong-dan", "Hướng dẫn sử dụng", "?", huong_dan.ve]] },
  ],
  quan_tri: [
    { nhom: "Quản lý tổng", muc: [["tong-quan", "Tổng quan thu nhập", 1, quan_tri.ve_tong_quan], ["kiem-tra", "Kiểm tra cuối ngày", 2, quan_tri.ve_kiem_tra],
      ["du-lieu", "Dữ liệu kho & chủ hàng", 3, quan_tri.ve_du_lieu]] },
    { nhom: "Vận hành dịch vụ", muc: [["tai-khoan-kh", "Tài khoản & phê duyệt", 4, quan_tri.ve_tai_khoan_kh], ["khach", "Khách & gia hạn", 5, cac_ben.ve_quan_tri],
      ["thanh-toan", "Thanh toán & liên hệ", 6, cac_ben.ve_thanh_toan], ["thong-bao", "Gửi thông báo", 7, quan_tri.ve_thong_bao_qt],
      ["lich-su", "Lịch sử giao dịch", 8, lich_su.ve]] },
    { nhom: "Tài khoản", muc: [["tai-khoan", "Tài khoản", "👤", tai_khoan.ve_tai_khoan]] },
    { nhom: "Trợ giúp", muc: [["huong-dan", "Hướng dẫn sử dụng", "?", huong_dan.ve]] },
  ],
};
// Trang không có trong menu: [mã trang, mục menu được tô sáng, hàm vẽ(el, tham số)]
const TRANG_AN = {
  chu_kho: [["mat-hang", "hang", ve_trang_mat_hang]],
  chu_hang: [["mat-hang", "hang-cua-toi", ve_trang_mat_hang]],
};
const TRANG_DAU = { chu_kho: "kho", chu_hang: "hang-cua-toi", quan_tri: "tong-quan" };
const CONG_KHAI = ["dang-nhap", "dang-ky", "quan-tri", "bang-gia", ""];
const goc = document.getElementById("goc");

export function di_toi(trang) {
  location.hash = "#/" + trang;
}

/** Sau khi đăng nhập / đăng ký: tới trang chỉ định hoặc trang đầu của vai trò. */
function sau_khi_vao(trang) {
  const dich = "#/" + (trang || TRANG_DAU[tt.toi.vai_tro]);
  if (location.hash === dich) ve(); else location.hash = dich;
}

async function ve() {
  dong_ngan();                                                          // chuyển màn hình thì đóng ngăn kéo đang mở (chuông, chi tiết)
  document.title = "Bánh Kẹo Chợ";
  const [, trang = "", tham_so] = location.hash.split("/");
  if (trang === "ncc" && tham_so) { tro_ly.go(); return cac_ben.ve_nha_cung_cap(goc, tham_so); }
  if (tt.token && !tt.toi) {
    try { tt.toi = await goi("/toi"); } catch { dat_token(null); }
  }
  if (trang === "bang-gia" && !tt.toi) { tro_ly.go(); return tai_khoan.ve_bang_gia(goc); }
  if (!tt.toi) {
    tro_ly.go();
    if (trang === "quan-tri") return tai_khoan.ve_dang_nhap_admin(goc, sau_khi_vao);
    if (trang === "dang-ky" && tham_so) return tai_khoan.ve_dang_ky_moi(goc, sau_khi_vao, tham_so);
    if (trang === "dang-ky") return tai_khoan.ve_dang_ky(goc, sau_khi_vao);
    if (trang !== "dang-nhap") return di_toi("dang-nhap");
    return tai_khoan.ve_dang_nhap(goc, sau_khi_vao);
  }
  if (tt.toi.kho && tt.toi.kho.trang_thai_duyet && tt.toi.kho.trang_thai_duyet !== "da_duyet") {
    tro_ly.go();
    return tai_khoan.ve_cho_duyet(goc, dang_xuat);
  }
  const menu = MENU[tt.toi.vai_tro];
  const an = (TRANG_AN[tt.toi.vai_tro] || []).find((m) => m[0] === trang && tham_so);
  const muc = an ? [an[1], "", "", (el) => an[2](el, decodeURIComponent(tham_so))] : menu.flatMap((n) => n.muc).find((m) => m[0] === trang);
  if (!an) tt.quay_lai = location.hash;                                   // trang chi tiết có nút "Quay lại" về đây
  if (!muc) return di_toi(trang === "bang-gia" && tt.toi.vai_tro === "chu_kho" ? "goi" : TRANG_DAU[tt.toi.vai_tro]);
  if (CONG_KHAI.includes(trang)) return di_toi(TRANG_DAU[tt.toi.vai_tro]);
  const kho = tt.toi.kho, goi_kho = tt.toi.goi, tinh_nang = goi_kho?.tinh_nang || [];
  const canh_bao_goi = kho && tt.toi.vai_tro === "chu_kho" && kho.con_ngay <= 14
    ? `<div class="bao ${kho.con_ngay < 0 ? "loi" : "canh"}">Gói ${e(kho.ten_goi)} ${kho.con_ngay < 0 ? "đã hết hạn" : "sẽ hết hạn"} ngày ${ngay(kho.ngay_het_han)}${kho.con_ngay < 0 ? ": bạn vẫn xem được số liệu nhưng chưa ghi thêm được" : ""}. <a href="#/goi">Gia hạn ở trang Gói dịch vụ →</a></div>`
    : kho && tt.toi.vai_tro === "chu_hang" && kho.con_ngay < 0 ? `<div class="bao canh">Gói dịch vụ của kho đã hết hạn: số liệu có thể chưa được cập nhật.</div>` : "";
  const hd = huong_dan_cua_man_hinh(tt.toi.vai_tro, an ? trang : muc[0]);              // trang chi tiết: hướng dẫn của chính nó
  const nut_hd = hd ? `<a class="nut-hd" href="#/huong-dan/${e(hd.ma)}" title="Hướng dẫn: ${e(hd.ten)}">? Cách dùng màn hình này</a>` : "";
  goc.innerHTML = `<div class="khung">
    <header class="dau ${tt.toi.vai_tro === "quan_tri" ? "dau-qt" : ""}"><span class="ten">Bánh Kẹo Chợ</span><span class="vai">${e(tt.toi.ten_vai_tro)}</span><span class="gian"></span>
      <span class="ai">${e(tt.toi.ten)}${kho ? `<br><small>${e(kho.ten)} · gói ${e(kho.ten_goi)}</small>` : ""}</span>
      <button id="chuong" class="nut-chuong" aria-label="Thông báo">🔔<span class="dem-chuong" hidden></span></button><button id="dang_xuat">Đăng xuất</button></header>
    <div class="giua"><nav class="menu" aria-label="Màn hình">${menu.map((n) => `<span class="nhan-nhom">${e(n.nhom)}</span>` + n.muc.map((m) =>
      `<a href="#/${m[0]}" data-trang="${m[0]}" class="${m[0] === muc[0] ? "chon" : ""} ${m[4] && !tinh_nang.includes(m[4]) ? "khoa" : ""}"><span class="buoc">${m[2]}</span>${e(m[1])}${m[4] && !tinh_nang.includes(m[4]) ? ` <span class="o-khoa" title="Không có trong gói hiện tại">🔒</span>` : ""}</a>`).join("")).join("")}</nav>
    <main class="than" id="than">${canh_bao_goi}${nut_hd}<div id="noi_dung"><p class="phu">Đang tải…</p></div></main></div></div>`;
  document.getElementById("dang_xuat").onclick = dang_xuat;
  chuong.gan(document.getElementById("chuong"));
  tro_ly.gan(tt.toi);
  const noi_dung = document.getElementById("noi_dung");
  try {
    await muc[3](noi_dung);
  } catch (x) {
    if (x.ma === 401) { dat_token(null); tt.toi = null; return ve(); }
    noi_dung.innerHTML = `<div class="bao loi">${e(x.message)}${x.can_nang_cap ? ` <a href="#/goi">Xem gói dịch vụ →</a>` : ""}</div>`;
  }
}

async function dang_xuat() {
  await thu(() => goi("/dang-xuat", { method: "POST" }));
  dat_token(null); tt.toi = null; tro_ly.go(); di_toi("dang-nhap");
}

/** Sau khi mua gói / admin xác nhận, đọc lại thông tin tài khoản (gói, tính năng) rồi vẽ lại. */
export async function lam_moi_toi() {
  try { tt.toi = await goi("/toi"); } catch { /* giữ thông tin cũ */ }
}

window.addEventListener("hashchange", ve);
window.addEventListener("focus", async () => {                       // quay lại tab: gói có thể vừa được admin kích hoạt
  if (!tt.toi || tt.toi.vai_tro !== "chu_kho") return;
  const cu = JSON.stringify(tt.toi.goi);
  await lam_moi_toi();
  if (JSON.stringify(tt.toi.goi) !== cu) ve();
});
ve();
