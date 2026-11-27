// NỀN TẢNG dùng chung của giao diện: gọi API, định dạng số / ngày, thông báo, ngăn kéo chi tiết.
// Mọi màn hình chỉ nói chuyện với máy chủ qua hàm goi(); không màn hình nào tự tính công thức tồn kho.

// Phiên đăng nhập lưu theo TỪNG TAB (sessionStorage): mỗi tab giữ một tài khoản riêng, đóng tab là phải đăng nhập lại.
localStorage.removeItem("ss_token");                                   // xoá phiên cũ còn lưu chung cho mọi tab (bản trước)
import { bt } from "./bieu_tuong.js";

export const tt = { token: sessionStorage.getItem("ss_token"), toi: null };

export async function goi(duong, { method = "GET", body, tu_ai = false } = {}) {
  const r = await fetch("/api" + duong, {
    method,
    headers: { "Content-Type": "application/json", ...(tt.token ? { Authorization: "Bearer " + tt.token } : {}),
      ...(tu_ai ? { "X-SmartStock-AI": "1" } : {}) },                    // bấm từ thẻ đề xuất của AI: nhật ký ghi rõ nguồn
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  bao_ban_moi(r.headers.get("X-SmartStock-Ban"));
  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    const loi = new Error(d.loi || d.detail || "Có lỗi xảy ra. Hãy thử lại.");
    loi.ma = r.status;
    loi.can_nang_cap = Boolean(d.can_nang_cap);
    throw loi;
  }
  return d;
}

/** Tải một file từ máy chủ (kèm token) và lưu về máy, ví dụ file Excel mẫu. body: gửi POST kèm dữ liệu. */
export async function tai_ve(duong, ten_file, body) {
  const r = await fetch("/api" + duong, { method: body ? "POST" : "GET", body: body ? JSON.stringify(body) : undefined,
    headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...(tt.token ? { Authorization: "Bearer " + tt.token } : {}) } });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw new Error(d.loi || "Không tải được file."); }
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await r.blob()), download: ten_file });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

/** Đọc file người dùng chọn thành chuỗi base64 để gửi qua API. */
export async function doc_tep_b64(f) {
  const byte = new Uint8Array(await f.arrayBuffer());
  let nhi_phan = "";
  for (let i = 0; i < byte.length; i += 8192) nhi_phan += String.fromCharCode(...byte.subarray(i, i + 8192));
  return btoa(nhi_phan);
}

/** Máy chủ đã chạy giao diện mới mà tab này còn bản cũ (mở từ trước khi cập nhật): hiện thanh mời tải lại, không tự tải lại
 *  để người dùng không mất số đang gõ dở. */
let ban_dau = null;
function bao_ban_moi(ban) {
  if (!ban) return;
  if (!ban_dau) { ban_dau = ban; return; }
  if (ban === ban_dau || document.getElementById("ban_moi")) return;
  const o = Object.assign(document.createElement("div"), { id: "ban_moi", className: "ban-moi", role: "status" });
  o.innerHTML = `App vừa được cập nhật. Tải lại trang để dùng bản mới. <button class="nut nho">Tải lại</button>`;
  o.querySelector("button").onclick = () => location.reload();
  document.body.append(o);
}

export function dat_token(token) {
  tt.token = token;
  if (token) sessionStorage.setItem("ss_token", token); else sessionStorage.removeItem("ss_token");
}

/** Gói của kho hiện tại có tính năng này không (gói hết hạn: không có tính năng nào để ghi). Admin / chủ hàng: false. */
export const co = (tinh_nang) => Boolean(tt.toi?.goi?.tinh_nang?.includes(tinh_nang));

/** Khối thay cho tính năng bị khoá theo gói: gói hết hạn thì mời gia hạn, gói thiếu tính năng thì nói cần gói nào. */
export const khoa_goi = (viec, goi = "Nâng cao") => tt.toi?.goi?.het_han
  ? `<div class="bao khoa">🔒 ${viec}: gói của bạn đã hết hạn nên tạm khoá. <a href="#/goi">Gia hạn ở trang Gói dịch vụ →</a></div>`
  : `<div class="bao khoa">🔒 ${viec} có ở gói <b>${goi}</b>. <a href="#/goi">Xem gói dịch vụ →</a></div>`;

// ---------- định dạng ----------
export const e = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/** Chữ AI viết: thoát ký tự trước, rồi chỉ đổi **đậm** và gạch đầu dòng "- " (không chèn HTML nào khác). */
export const chu_ai = (s) => e(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^\s*[-*] /gm, "• ");
export const so = (x, le = 0) => (x == null ? "–" : Number(x).toLocaleString("vi-VN", { maximumFractionDigits: le }));
export const tien = (x) => (x == null ? "–" : so(x) + " đ");
export const pt = (x, le = 0) => (x == null ? "–" : so(x * 100, le) + "%");
export const ngay = (s) => (s ? s.slice(8, 10) + "/" + s.slice(5, 7) + "/" + s.slice(0, 4) : "–");
export const ngay_ngan = (s) => (s ? s.slice(8, 10) + "/" + s.slice(5, 7) : "–");
/** Màu theo NGUỒN của thông báo / dòng lịch sử: ai gây ra việc đó. Dùng chung cho chuông, luồng hoạt động admin, lịch sử. */
export const NGUON = { he_thong: "Hệ thống", chu_hang: "Chủ sạp", chu_kho: "Chủ kho", quan_tri: "Admin", nha_cung_cap: "Nhà cung cấp" };
export const nhan_nguon = (n) => `<span class="nhan-mau ng-${e(n)}">${e(NGUON[n] || n)}</span>`;
export const chu_giai_nguon = (cac = Object.keys(NGUON)) =>
  `<p class="chu-giai">${cac.map((n) => `<span><span class="cham ng-${n}"></span>${NGUON[n]}</span>`).join("")}</p>`;
export const TEN_MAU = { do: "Cần xử lý ngay", cam: "Nên đặt hàng", xanh: "Ổn", xam: "Chưa có số liệu" };
export const nhan_mau = (m) => `<span class="nhan-mau m-${m}">${TEN_MAU[m]}</span>`;

// ---------- thông báo ngắn ----------
export function bao(noi_dung, loi = false) {
  const el = document.createElement("div");
  if (loi) el.className = "loi";
  el.textContent = noi_dung;
  document.getElementById("thong_bao").append(el);
  setTimeout(() => el.remove(), loi ? 6000 : 3200);
}

/** Chạy một việc bất đồng bộ; lỗi thì hiện thông báo tiếng Việt thay vì im lặng. */
export async function thu(viec, thanh_cong) {
  try {
    const kq = await viec();
    if (thanh_cong) bao(thanh_cong);
    return kq;
  } catch (x) {
    bao(x.message + (x.can_nang_cap ? " (xem trang Gói dịch vụ)" : ""), true);
    return undefined;
  }
}

// ---------- ngăn kéo (chi tiết mặt hàng, biểu mẫu) ----------
export function mo_ngan(html, { duoi = false } = {}) {
  const lop = document.getElementById("lop_phu");
  lop.className = duoi ? "duoi" : "";                                   // duoi: ngăn trượt từ dưới lên (menu "Thêm" trên điện thoại)
  lop.innerHTML = `<div class="ngan-keo" role="dialog" aria-modal="true"><div class="thanh-dong"><button class="nut phu2 nho" data-dong>Đóng ✕</button></div><div class="than-ngan">${html}</div></div>`;
  lop.onclick = (ev) => { if (ev.target === lop || ev.target.closest("[data-dong]")) dong_ngan(); };
  return lop.querySelector(".than-ngan");
}
export function dong_ngan() {
  document.getElementById("lop_phu").innerHTML = "";
}
document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") dong_ngan(); });

/** Thẻ "3 câu hỏi" của một mặt hàng: tình trạng bây giờ, việc nên làm, lý do. */
export function the_ba_cau(m, { nut = "" } = {}) {
  return `<div class="the vien-${m.mau}">
    <div class="dau-the"><div><h3>${e(m.ten)}</h3><small>${e(m.ten_chu_hang || "")}${m.ten_ncc ? " · nhập từ " + e(m.ten_ncc) : ""}</small></div>${nhan_mau(m.mau)}</div>
    <div class="ba-cau">
      <div><span class="hoi">Tình trạng</span><span>${e(m.cau_tinh_trang)}</span></div>
      <div><span class="hoi">Việc nên làm</span><span class="viec">${e(m.cau_viec)}</span></div>
      <div><span class="hoi">Vì sao</span><span>${e(m.cau_ly_do)}</span></div>
    </div>
    ${(m.canh_bao || []).map((c) => `<div class="bao canh">${e(c)}</div>`).join("")}
    ${m.cau_het_han ? `<div class="bao canh">${e(m.cau_het_han)}</div>` : ""}
    ${nut ? `<div class="hang-nut" style="margin-top:.7rem">${nut}</div>` : ""}
  </div>`;
}

/** Một dòng trong danh sách "Việc cần làm": dấu hiệu theo màu, tên + nhãn, việc nên làm, lý do, cảnh báo, các nút. */
const DAU_HIEU = { do: ["do", "het"], cam: ["cam", "don"], xanh: ["xanh", "on"], xam: ["xam", "hoi"] };
export function the_viec(m, { nut = "" } = {}) {
  const [lop, ten_bt] = m.mau === "xanh" && m.cau_het_han ? ["cam", "canh"] : DAU_HIEU[m.mau] || DAU_HIEU.xam;
  return `<div class="viec"><span class="dau-hieu ${lop}">${bt(ten_bt)}</span>
    <div class="noi"><div class="ten-v">${e(m.ten)} ${nhan_mau(m.mau)}</div>
      <small>${e(m.ten_chu_hang || "")}${m.ten_ncc ? " · nhập từ " + e(m.ten_ncc) : ""}</small>
      <span class="lam-gi">${e(m.cau_viec)}</span>
      <span class="vi-sao">${e(m.cau_tinh_trang)}. ${e(m.cau_ly_do)}</span>
      ${(m.canh_bao || []).map((c) => `<div class="bao canh">${e(c)}</div>`).join("")}
      ${m.cau_het_han ? `<div class="bao canh">${e(m.cau_het_han)}</div>` : ""}</div>
    ${nut ? `<div class="hang-nut">${nut}</div>` : ""}</div>`;
}

export function doc_bieu_mau(form) {
  const d = {};
  for (const el of form.querySelectorAll("[name]")) d[el.name] = el.type === "checkbox" ? el.checked : el.value.trim();
  return d;
}
