// ĐIỂM VÀO giao diện: định tuyến bằng #/trang, khung trang, menu theo vai trò.
//   Chưa đăng nhập: #/dang-nhap (người quản lý kho + chủ hàng, một form chung) · #/dang-ky · #/dang-ky/<mã mời> · #/bang-gia
//                   #/quan-tri (đăng nhập admin, đường dẫn riêng, không có liên kết từ trang user)
//   Không cần đăng nhập: #/ncc/<liên kết> (cổng nhà cung cấp) · #/bang-gia
//   Đã đăng nhập: MENU[vai trò] quyết định có những màn hình nào. "Hướng dẫn & sơ đồ" chỉ có ở người quản lý kho.
import { tt, goi, dat_token, e, ngay, thu, dong_ngan, mo_ngan } from "./nen_tang.js";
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
import { bt, logo, TEN_APP } from "./bieu_tuong.js";

// Mỗi mục: [mã trang, tên, biểu tượng (bieu_tuong.js), hàm vẽ, tính năng cần có trong gói (nếu có)].
// Nhóm có thu_tu: true hiện số bước 1, 2, 3… bên phải (việc hằng ngày làm theo thứ tự).
export const MENU = {
  chu_kho: [
    { nhom: "Làm hằng ngày, theo thứ tự", thu_tu: true, muc: [
      ["nhap", "Nhập liệu", "nhap", chu_kho.ve_nhap],
      ["kho", "Tình trạng kho", "kho", chu_kho.ve_kho],
      ["hang", "Tình trạng hàng", "hang", chu_kho.ve_hang],
      ["khuyen-nghi", "Khuyến nghị đặt hàng", "goi_y", chu_kho.ve_khuyen_nghi],
      ["don", "Đơn hàng", "don", chu_kho.ve_don, "don_hang"],
    ] },
    { nhom: "Công cụ", muc: [["lich-su", "Lịch sử giao dịch", "lich_su", lich_su.ve]] },
    { nhom: "Tài khoản", muc: [["goi", "Gói dịch vụ", "sao", tai_khoan.ve_goi], ["tai-khoan", "Tài khoản", "nguoi", tai_khoan.ve_tai_khoan]] },
    { nhom: "Trợ giúp", muc: [["huong-dan", "Hướng dẫn & sơ đồ", "hoi", huong_dan.ve]] },
  ],
  chu_hang: [
    { nhom: "Hàng gửi kho", muc: [["hang-cua-toi", "Hàng của tôi", "hang", cac_ben.ve_chu_hang], ["lich-su", "Lịch sử hàng của tôi", "lich_su", lich_su.ve]] },
    { nhom: "Tài khoản", muc: [["tai-khoan", "Tài khoản", "nguoi", tai_khoan.ve_tai_khoan]] },
    { nhom: "Trợ giúp", muc: [["huong-dan", "Hướng dẫn sử dụng", "hoi", huong_dan.ve]] },
  ],
  quan_tri: [
    { nhom: "Quản lý tổng", muc: [["tong-quan", "Tổng quan thu nhập", "bieu_do", quan_tri.ve_tong_quan], ["kiem-tra", "Kiểm tra cuối ngày", "kiem", quan_tri.ve_kiem_tra],
      ["du-lieu", "Dữ liệu kho & chủ hàng", "du_lieu", quan_tri.ve_du_lieu]] },
    { nhom: "Vận hành dịch vụ", muc: [["tai-khoan-kh", "Tài khoản & phê duyệt", "khach", quan_tri.ve_tai_khoan_kh], ["khach", "Khách & gia hạn", "lich", cac_ben.ve_quan_tri],
      ["thanh-toan", "Thanh toán & liên hệ", "tien", cac_ben.ve_thanh_toan], ["thong-bao", "Gửi thông báo", "loa", quan_tri.ve_thong_bao_qt],
      ["lich-su", "Lịch sử giao dịch", "lich_su", lich_su.ve]] },
    { nhom: "Tài khoản", muc: [["tai-khoan", "Tài khoản", "nguoi", tai_khoan.ve_tai_khoan]] },
    { nhom: "Trợ giúp", muc: [["huong-dan", "Hướng dẫn sử dụng", "hoi", huong_dan.ve]] },
  ],
};
// Thanh dưới đáy trên điện thoại: tối đa 4 màn hình hay dùng nhất (+ nút "Thêm" chứa phần còn lại). Tên ngắn cho vừa ô.
const TAB_DD = {
  chu_kho: ["kho", "nhap", "khuyen-nghi", "don"],
  chu_hang: ["hang-cua-toi", "lich-su", "tai-khoan", "huong-dan"],
  quan_tri: ["tong-quan", "kiem-tra", "tai-khoan-kh", "thanh-toan"],
};
const TEN_NGAN = { kho: "Tình trạng", nhap: "Nhập liệu", "khuyen-nghi": "Khuyến nghị", don: "Đơn hàng", "hang-cua-toi": "Hàng của tôi", "lich-su": "Lịch sử",
  "tai-khoan": "Tài khoản", "huong-dan": "Hướng dẫn", "tong-quan": "Tổng quan", "kiem-tra": "Kiểm tra", "tai-khoan-kh": "Phê duyệt", "thanh-toan": "Thanh toán" };
/** Giao diện "ấm" (chữ to, nền kem, nút lớn): chủ sạp, nhà cung cấp, trang công khai. Kho và admin dùng giao diện "gọn". */
export function dat_giao_dien(vai_tro) {
  if (vai_tro === "chu_kho" || vai_tro === "quan_tri") delete document.documentElement.dataset.gd;
  else document.documentElement.dataset.gd = "am";
}

// Đang tải: logo chuyển động + khung xám chờ (thay chữ "Đang tải…")
export const DANG_TAI = `<div role="status" aria-label="Đang tải"><div class="dang-tai">${logo(30, { kieu: "cho" })}<span>Đang tải…</span></div>
  <div class="khung-cho" aria-hidden="true"><i style="width:40%"></i><i style="width:65%"></i><i class="cao"></i><i class="cao"></i></div></div>`;
/** Màn hình vừa hiện: trượt nhẹ lên, các thẻ / dòng hiện lần lượt. Bỏ lớp sau đó để vẽ lại (sau mỗi thao tác) không chạy lại hiệu ứng. */
function vao_man(el) {
  el.classList.remove("vao"); void el.offsetWidth; el.classList.add("vao");
  setTimeout(() => el.classList.remove("vao"), 700);
}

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
  document.title = TEN_APP;
  document.body.classList.remove("co-tab");
  const [, trang = "", tham_so] = location.hash.split("/");
  if (trang === "ncc" && tham_so) { dat_giao_dien(); tro_ly.go(); return cac_ben.ve_nha_cung_cap(goc, tham_so); }
  if (tt.token && !tt.toi) {
    try { tt.toi = await goi("/toi"); } catch (x) {
      if (x.ma === 401) dat_token(null);                                 // chỉ phiên hết hạn / sai mới bỏ; rớt mạng hay máy chủ lỗi thì giữ phiên
      else { goc.innerHTML = `<div class="bao loi">Chưa kết nối được máy chủ. Kiểm tra mạng rồi <a href="javascript:location.reload()">tải lại trang</a>.</div>`; return; }
    }
  }
  dat_giao_dien(tt.toi?.vai_tro);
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
  const nut_hd = hd ? `<div class="hang-hd"><a class="nut-hd" href="#/huong-dan/${e(hd.ma)}" title="Hướng dẫn: ${e(hd.ten)}">${bt("hoi", 16)}Cách dùng màn hình này</a></div>` : "";
  const ca_muc = menu.flatMap((n) => n.muc), khoa = (m) => Boolean(m[4] && !tinh_nang.includes(m[4]));
  const o_khoa = (m) => (khoa(m) ? `<span class="o-khoa" title="Không có trong gói hiện tại">${bt("khoa", 15)}</span>` : "");
  const ten_hien = an ? "Chi tiết mặt hàng" : muc[1];
  document.title = `${ten_hien} · ${TEN_APP}`;
  const tab = (TAB_DD[tt.toi.vai_tro] || []).map((ma) => ca_muc.find((m) => m[0] === ma)).filter(Boolean);
  const con_lai = ca_muc.filter((m) => !tab.includes(m));
  const chu_dau = (tt.toi.ten || "?").trim().split(/\s+/).pop().charAt(0).toUpperCase();
  const thanh_ben = `<nav class="menu" aria-label="Màn hình">
      <a class="thuong-hieu thuong-hieu-ten" href="#/${TRANG_DAU[tt.toi.vai_tro]}"><span class="logo">${logo(34, { nhan: TEN_APP })}</span><span><b>${TEN_APP}</b><small class="phu">${e(kho ? kho.ten : tt.toi.ten_vai_tro)}</small></span></a>
      ${menu.map((n) => `<span class="nhan-nhom">${e(n.nhom)}</span>` + n.muc.map((m, i) =>
        `<a class="muc ${m[0] === muc[0] ? "chon" : ""} ${khoa(m) ? "khoa" : ""}" href="#/${m[0]}" data-trang="${m[0]}" ${m[0] === muc[0] ? 'aria-current="page"' : ""}>${bt(m[2])}<span>${e(m[1])}</span>${o_khoa(m) || (n.thu_tu ? `<span class="stt">${i + 1}</span>` : "")}</a>`).join("")).join("")}
      <div class="chan"><span class="anh">${e(chu_dau)}</span><span><b>${e(tt.toi.ten)}</b><small class="phu">${e(tt.toi.ten_vai_tro)}${kho ? " · gói " + e(kho.ten_goi) : ""}</small></span></div>
    </nav>`;
  const thanh_duoi = tab.length ? `<nav class="tab-duoi" aria-label="Màn hình chính">${tab.map((m) =>
      `<a href="#/${m[0]}" data-trang="${m[0]}" class="${m[0] === muc[0] ? "chon" : ""} ${khoa(m) ? "khoa" : ""}" ${m[0] === muc[0] ? 'aria-current="page"' : ""}>${bt(m[2], 22)}<span>${e(TEN_NGAN[m[0]] || m[1])}</span></a>`).join("")}
      ${con_lai.length ? `<button type="button" id="mo_them" class="${con_lai.some((m) => m[0] === muc[0]) ? "chon" : ""}" aria-haspopup="dialog">${bt("them", 22)}<span>Thêm</span></button>` : ""}</nav>` : "";
  goc.innerHTML = `<div class="khung">${thanh_ben}
    <div class="cot-chinh">
      <header class="dau ${tt.toi.vai_tro === "quan_tri" ? "dau-qt" : ""}">
        <span class="logo chi-dd">${logo(32, { nhan: TEN_APP })}</span><span class="ten-trang chi-dd">${e(ten_hien)}</span>
        <span class="gian"></span>
        <span class="vai chi-mt">${e(tt.toi.ten_vai_tro)}</span>
        <span class="ai chi-mt">${e(tt.toi.ten)}${kho ? `<br><small class="phu">${e(kho.ten)}</small>` : ""}</span>
        <button id="chuong" class="nut-icon nut-chuong" aria-label="Thông báo">${bt("chuong")}<span class="dem-chuong" hidden></span></button>
        <button id="dang_xuat" class="nut-chu chi-mt">${bt("ra", 18)}Đăng xuất</button>
        <button id="dang_xuat_dd" class="nut-icon chi-dd" aria-label="Đăng xuất">${bt("ra")}</button>
      </header>
      <main class="than" id="than">${canh_bao_goi}${nut_hd}<div id="noi_dung">${DANG_TAI}</div></main>
    </div>${thanh_duoi}</div>`;
  if (thanh_duoi) document.body.classList.add("co-tab");
  document.getElementById("dang_xuat_dd").onclick = dang_xuat;
  const nut_them = document.getElementById("mo_them");
  if (nut_them) nut_them.onclick = () => {
    const ngan = mo_ngan(`<h2 style="margin-top:0">Các màn hình khác</h2><div class="ds-them">${menu.map((n) => {
      const ds = n.muc.filter((m) => con_lai.includes(m));
      return ds.length ? `<span class="nhan-nhom">${e(n.nhom)}</span>` + ds.map((m) =>
        `<a href="#/${m[0]}" data-trang="${m[0]}" class="${m[0] === muc[0] ? "chon" : ""} ${khoa(m) ? "khoa" : ""}">${bt(m[2], 22)}<span>${e(m[1])}</span>${o_khoa(m)}</a>`).join("") : "";
    }).join("")}<span class="nhan-nhom">Phiên đăng nhập</span><button type="button" data-ra>${bt("ra", 22)}<span>Đăng xuất</span></button></div>`, { duoi: true });
    ngan.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => dong_ngan()));
    ngan.querySelector("[data-ra]").onclick = () => { dong_ngan(); dang_xuat(); };
  };
  document.getElementById("dang_xuat").onclick = dang_xuat;
  chuong.gan(document.getElementById("chuong"));
  tro_ly.gan(tt.toi);
  const noi_dung = document.getElementById("noi_dung");
  try {
    await muc[3](noi_dung);
    vao_man(noi_dung);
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

// Màn hình chào: chỉ lần đầu mỗi phiên (mỗi tab), không chặn app: app vẫn tải phía sau, bấm vào là tắt, tự tắt sau ~1,2 giây.
function man_chao() {
  try { if (sessionStorage.getItem("ss_da_chao") || matchMedia("(prefers-reduced-motion: reduce)").matches) return; sessionStorage.setItem("ss_da_chao", "1"); } catch { return; }
  const el = document.createElement("div");
  el.id = "man_chao";
  el.setAttribute("aria-hidden", "true");
  el.innerHTML = `<div class="noi">${logo(116, { kieu: "ve", chi_tiet: true })}<span class="thuong-hieu-ten"><b>${TEN_APP}</b></span><small>SmartStock AI · gợi ý nhập hàng cho kho bánh kẹo</small></div>`;
  document.body.append(el);
  const tat = () => { el.classList.add("het"); setTimeout(() => el.remove(), 300); };
  el.onclick = tat;
  document.addEventListener("keydown", tat, { once: true });
  setTimeout(tat, 1250);
}
man_chao();

window.addEventListener("hashchange", ve);
window.addEventListener("focus", async () => {                       // quay lại tab: gói có thể vừa được admin kích hoạt
  if (!tt.toi || tt.toi.vai_tro !== "chu_kho") return;
  // Chỉ so phần quyết định quyền / menu: số lượt AI đổi sau mỗi lần dùng AI, vẽ lại vì nó sẽ xoá việc đang làm dở (bảng đang sửa)
  const quyen = (g) => JSON.stringify(g && [g.ma, g.het_han, g.tinh_nang]);
  const cu = quyen(tt.toi.goi);
  await lam_moi_toi();
  if (quyen(tt.toi.goi) !== cu) ve();
});
ve();
