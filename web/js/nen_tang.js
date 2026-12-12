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
    loi.truong = d.truong || null;                                     // ô bị sai: form tô đỏ đúng ô
    loi.can_xac_nhan = Boolean(d.can_xac_nhan);                        // chỉ còn cảnh báo: hỏi "Vẫn lưu" rồi gửi lại kèm xac_nhan_canh_bao
    loi.canh_bao = d.canh_bao || [];
    if (loi.can_nang_cap && duong !== "/ai/trang-thai") lam_moi_muc_ai();   // hết lượt / hết token giữa chừng: hiện mức mới
    throw loi;
  }
  if (d && d.han_muc) bao_muc_ai(d.han_muc);
  return d;
}

/** MỨC AI CÒN LẠI THÁNG NÀY, hiện ngay chỗ người dùng bấm AI (sắp xếp file, bản tin, soạn tin, giải thích, bảng trợ lý).
 *  Câu chữ và mức (du / sap_het / het) do máy chủ viết (goi_dich_vu.muc_dung_ai); mọi câu trả lời API có "han_muc" đều
 *  cập nhật mọi ô [data-muc-ai] đang mở và báo sự kiện "muc-ai" cho bảng trợ lý. */
let muc_ai = null;
export const o_muc_ai = () => `<div data-muc-ai class="muc-ai o-the ${muc_ai ? muc_ai.muc : ""}" ${muc_ai && muc_ai.muc !== "khong_co" ? "" : "hidden"}>${muc_ai ? e(muc_ai.cau) : ""}</div>`;
export function bao_muc_ai(hm) {
  muc_ai = hm;
  document.querySelectorAll("[data-muc-ai]").forEach((o) => {
    o.className = `muc-ai o-the ${hm.muc}`;
    o.textContent = hm.cau;
    o.hidden = hm.muc === "khong_co";
  });
  window.dispatchEvent(new CustomEvent("muc-ai", { detail: hm }));
}
export function lam_moi_muc_ai() {
  if (!tt.toi || tt.toi.vai_tro !== "chu_kho") return;
  goi("/ai/trang-thai").catch(() => {});                                // không lấy được thì thôi, không chặn việc đang làm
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
  muc_ai = null;                                                      // đổi tài khoản: mức AI của kho cũ không còn đúng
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
// Thông báo trượt lên; thành công có dấu tích tự vẽ, lỗi rung nhẹ. Rê chuột / chạm vào thì giữ lại, rời ra mới đếm giờ tắt.
const TICH = `<svg class="bt tich" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path pathLength="1" d="M5 12.5l4.5 4.5L19 7.5"/></svg>`;
export const giam_chuyen_dong = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
export function bao(noi_dung, loi = false) {
  const el = document.createElement("div");
  if (loi) el.className = "loi";
  el.innerHTML = `${loi ? bt("canh") : TICH}<span></span>`;
  el.querySelector("span").textContent = noi_dung;
  document.getElementById("thong_bao").append(el);
  let hen;
  const tat = () => { el.classList.add("ra"); setTimeout(() => el.remove(), 160); };
  const dem = () => { clearTimeout(hen); hen = setTimeout(tat, loi ? 6000 : 3500); };
  el.onmouseenter = () => clearTimeout(hen);
  el.onmouseleave = dem;
  dem();
}

/** Nảy nhẹ một phần tử (số lượng vừa đổi): huong 1 = tăng (lên), -1 = giảm (xuống). Bỏ qua khi máy bật giảm chuyển động. */
export function nay(el, huong = 0) {
  if (!el?.animate || giam_chuyen_dong()) return;
  el.animate([{ transform: "none" }, { transform: `translateY(${huong * -3}px) scale(1.06)` }, { transform: "none" }], { duration: 160, easing: "cubic-bezier(.2,0,0,1)" });
}
/** Rung nhẹ khi thao tác không được (ví dụ đã tới số nhỏ nhất). */
export function rung(el) {
  if (!el || giam_chuyen_dong()) return;
  el.classList.remove("rung"); void el.offsetWidth; el.classList.add("rung");
}

// Nút vừa bấm: thu() hiện vòng quay trên nút này trong lúc chờ máy chủ (chỉ khi chờ quá 300ms để khỏi nháy).
let nut_vua_bam = null, luc_bam = 0;
document.addEventListener("click", (ev) => {
  const b = ev.target.closest?.("button");
  if (b) { nut_vua_bam = b; luc_bam = Date.now(); }
}, true);
document.addEventListener("submit", (ev) => {                          // gửi biểu mẫu bằng Enter: coi nút gửi của biểu mẫu là nút vừa bấm
  const b = ev.submitter || ev.target.querySelector?.("button[type=submit], button:not([type])");
  if (b) { nut_vua_bam = b; luc_bam = Date.now(); }
}, true);

/** Chạy một việc bất đồng bộ; lỗi thì hiện thông báo tiếng Việt thay vì im lặng. */
export async function thu(viec, thanh_cong) {
  const nut = Date.now() - luc_bam < 400 ? nut_vua_bam : null;
  // Bấm lần hai khi lần một chưa xong: bỏ qua, nếu không "Thêm lô" thành hai lô, "Gia hạn" cộng gấp đôi. Cùng một lần bấm
  // (cùng luc_bam) gọi thu() nhiều lần thì vẫn chạy.
  if (nut?.dataset.dangGui && nut.dataset.dangGui !== String(luc_bam)) return undefined;
  const giu = nut && !nut.dataset.dangGui;
  if (giu) nut.dataset.dangGui = String(luc_bam);
  const hen = nut && setTimeout(() => { nut.classList.add("dang-gui"); nut.setAttribute("aria-busy", "true"); }, 300);
  try {
    const kq = await viec();
    if (thanh_cong) bao(thanh_cong);
    return kq;
  } catch (x) {
    bao(x.message + (x.can_nang_cap ? " (xem trang Gói dịch vụ)" : ""), true);
    return undefined;
  } finally {
    if (nut) { clearTimeout(hen); nut.classList.remove("dang-gui"); nut.removeAttribute("aria-busy"); }
    if (giu) delete nut.dataset.dangGui;
  }
}

// ---------- ngăn kéo (chi tiết mặt hàng, biểu mẫu) ----------
let hen_dong = null;
export function mo_ngan(html, { duoi = false } = {}) {
  const lop = document.getElementById("lop_phu");
  clearTimeout(hen_dong);
  lop.className = duoi ? "duoi" : "";                                   // duoi: ngăn trượt từ dưới lên (menu "Thêm" trên điện thoại)
  lop.innerHTML = `<div class="ngan-keo" role="dialog" aria-modal="true"><div class="thanh-dong"><button class="nut phu2 nho" data-dong>Đóng ✕</button></div><div class="than-ngan">${html}</div></div>`;
  lop.onclick = (ev) => { if (ev.target === lop || ev.target.closest("[data-dong]")) dong_ngan(); };
  return lop.querySelector(".than-ngan");
}
export function dong_ngan() {
  const lop = document.getElementById("lop_phu");
  if (!lop.innerHTML || lop.classList.contains("dang-dong")) return;
  lop.classList.add("dang-dong");                                       // trượt ra rồi mới xoá
  hen_dong = setTimeout(() => { lop.innerHTML = ""; lop.classList.remove("dang-dong"); }, 150);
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
