// TRỢ LÝ AI NỔI Ở GÓC (người quản lý kho có gói kèm AI, và admin). Chủ hàng không có.
//   - Hỏi đáp: máy chủ gọi công cụ tính toán, AI không tự tính số.
//   - Thẻ đề xuất: AI không tự ghi. Người dùng bấm "Xác nhận" thì mới gọi đúng đường dẫn API như khi bấm nút trên màn hình
//     (vẫn qua kiểm tra hợp lệ và kiểm tra gói). Chỉ cho phép các đường dẫn trong DUONG_DUOC_PHEP.
//   - Không có AI (chưa có khoá / lỗi dịch vụ): khung vẫn mở, câu gợi ý dẫn thẳng tới màn hình tương ứng.
//   Lịch sử hội thoại chỉ giữ trong trình duyệt, mất khi đăng xuất hoặc tải lại trang.
import { goi, e, thu, chu_ai } from "./nen_tang.js";

const DUONG_DUOC_PHEP = [/^\/so-ban$/, /^\/don-hang\/tao-nhap$/, /^\/don-hang\/gui-duyet$/, /^\/don-hang\/[\w-]+\/(dat|nhan)$/,
  /^\/mat-hang$/, /^\/mat-hang\/[\w-]+$/, /^\/mat-hang\/[\w-]+\/gop$/, /^\/lo-hang\/[\w-]+$/, /^\/yeu-cau\/[\w-]+\/(nhan|tra-loi)$/];
const GOI_Y = {
  chu_kho: [["Hôm nay cần làm gì?", "kho"], ["Mặt hàng nào sắp hết?", "hang"], ["Hàng nào sắp hết hạn?", "hang"],
    ["Gộp đơn nháp cho các mặt hàng cần đặt", "khuyen-nghi"], ["Soạn tin đặt hàng cho đơn đang về", "don"]],
  quan_tri: [["Khách nào sắp hết hạn?", "khach"], ["Có yêu cầu thanh toán nào chờ duyệt?", "thanh-toan"],
    ["Doanh thu gói tháng này bao nhiêu?", "khach"], ["Soạn tin nhắc gia hạn cho khách đã hết hạn", "khach"]],
};
let toi = null, lich_su = [], mo = false, dang_hoi = false, han_muc = null;

/** Gỡ trợ lý (trang công khai, đăng xuất). */
export function go() {
  document.getElementById("tro_ly")?.remove();
  toi = null; lich_su = []; mo = false; han_muc = null;
}

/** Gắn trợ lý cho tài khoản đang đăng nhập (giữ hội thoại khi chuyển màn hình). */
export function gan(tai_khoan) {
  const duoc = tai_khoan.vai_tro === "quan_tri" || (tai_khoan.vai_tro === "chu_kho" && tai_khoan.goi?.tinh_nang?.includes("ai"));
  if (!duoc) { go(); return; }
  if (toi && toi.ma !== tai_khoan.ma) go();
  toi = tai_khoan;
  if (!document.getElementById("tro_ly")) {
    const o = document.createElement("div");
    o.id = "tro_ly";
    document.body.append(o);
  }
  ve();
}

function the_de_xuat(d, i) {
  const xong = d.trang_thai === "xong", bo = d.trang_thai === "bo";
  const bang = (d.thay_doi || []).length ? `<div class="cuon"><table class="bang-doi"><tr><th>Ở đâu</th><th>Mục</th><th>Cũ → Mới</th></tr>${d.thay_doi.map((t) =>
    `<tr><td>${e(t.o_dau)}</td><td>${e(t.muc)}</td><td>${e(t.cu)} → <b>${e(t.moi)}</b></td></tr>`).join("")}</table></div>` : "";
  const canh = (d.canh_bao || []).length ? `<div class="bao canh" style="margin-top:.4rem"><b>Xem lại trước khi xác nhận:</b><ul>${d.canh_bao.map((c) => `<li>${e(c)}</li>`).join("")}</ul></div>` : "";
  return `<div class="de-xuat ${xong ? "xong" : bo ? "bo" : ""}"><b>Đề xuất:</b> ${e(d.mo_ta)}${bang}${canh}
    ${xong ? `<div class="phu">✓ Đã ghi.</div>` : bo ? `<div class="phu">Đã bỏ qua.</div>`
      : `<div class="hang-nut" style="margin-top:.4rem"><button class="nut nho" data-xn="${i}">Xác nhận</button><button class="nut phu2 nho" data-bo="${i}">Bỏ qua</button></div>`}</div>`;
}

function ve() {
  const o = document.getElementById("tro_ly");
  if (!o) return;
  const goi_y = GOI_Y[toi.vai_tro];
  if (!mo) {
    o.innerHTML = `<button class="nut-tro-ly" aria-expanded="false" aria-controls="khung_tro_ly">✦ Trợ lý AI</button>`;
    o.querySelector("button").onclick = () => { mo = true; ve(); o.querySelector("textarea")?.focus(); lay_han_muc(); };
    return;
  }
  const de_xuat = [];
  const tin = lich_su.map((m) => {
    if (m.role === "user") return `<div class="tin toi">${e(m.content)}</div>`;
    const the = (m.de_xuat || []).map((d) => { de_xuat.push(d); return the_de_xuat(d, de_xuat.length - 1); }).join("");
    return `<div class="tin ai ${m.loi ? "loi" : ""}">${chu_ai(m.content)}${the}${m.loi ? `<div class="hang-nut" style="margin-top:.4rem">${goi_y.map(([c, trang]) =>
      `<a class="nut phu2 nho" href="#/${trang}">${e(c)} →</a>`).slice(0, 3).join("")}</div>` : ""}</div>`;
  }).join("");
  o.innerHTML = `<section class="khung-tro-ly" id="khung_tro_ly" role="dialog" aria-label="Trợ lý AI">
    <div class="dau-tro-ly"><b>✦ Trợ lý ${toi.vai_tro === "quan_tri" ? "vận hành" : "kho"}</b><span class="gian"></span>
      ${lich_su.length ? `<button class="nut-x" data-moi title="Cuộc trò chuyện mới">↺</button>` : ""}<button class="nut-x" data-dong aria-label="Thu nhỏ">✕</button></div>
    ${han_muc && han_muc.muc !== "khong_co" ? `<div class="muc-ai ${e(han_muc.muc)}">${e(han_muc.cau)}</div>` : ""}
    <div class="tin-nhan" aria-live="polite">${tin || `<div class="tin ai">Chào ${e(toi.ten)}! ${toi.vai_tro === "quan_tri"
      ? "Mình giúp theo dõi khách, hạn gói, yêu cầu thanh toán và soạn tin nhắc gia hạn."
      : "Mình trả lời về tình hình kho, gợi ý việc cần làm, soạn tin đặt hàng, và có thể <b>đề xuất</b> ghi số bán hay gộp đơn để bạn bấm xác nhận."}
      <div class="phu" style="margin-top:.3rem">Mọi con số lấy từ phần tính toán của app; AI không tự tính. Nội dung được gửi tới dịch vụ AI bên ngoài.</div></div>`}
      ${dang_hoi ? `<div class="tin ai phu">Đang trả lời…</div>` : ""}</div>
    ${lich_su.length ? "" : `<div class="goi-y">${goi_y.map(([c]) => `<button class="nut phu2 nho" data-goi-y="${e(c)}">${e(c)}</button>`).join("")}</div>`}
    <form class="o-hoi"><textarea rows="2" maxlength="1000" placeholder="${toi.vai_tro === "quan_tri" ? "Hỏi về khách, gói, thanh toán…" : "Ví dụ: hôm nay bán 20 hộp bánh pía"}" aria-label="Câu hỏi cho trợ lý" ${dang_hoi ? "disabled" : ""}></textarea>
      <button class="nut" ${dang_hoi ? "disabled" : ""}>Gửi</button></form></section>`;
  const vung = o.querySelector(".tin-nhan");
  vung.scrollTop = vung.scrollHeight;
  o.querySelector("[data-dong]").onclick = () => { mo = false; ve(); };
  const moi = o.querySelector("[data-moi]");
  if (moi) moi.onclick = () => { lich_su = []; ve(); };
  const f = o.querySelector("form"), ta = f.querySelector("textarea");
  ta.onkeydown = (ev) => { if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); f.requestSubmit(); } };
  f.onsubmit = (ev) => { ev.preventDefault(); hoi(ta.value); };
  o.querySelectorAll("[data-goi-y]").forEach((b) => (b.onclick = () => hoi(b.dataset.goiY)));
  o.querySelectorAll("[data-xn]").forEach((b) => (b.onclick = () => xac_nhan(de_xuat[Number(b.dataset.xn)])));
  o.querySelectorAll("[data-bo]").forEach((b) => (b.onclick = () => { de_xuat[Number(b.dataset.bo)].trang_thai = "bo"; ve(); }));
}

window.addEventListener("muc-ai", (ev) => { han_muc = ev.detail; if (mo) ve(); });   // AI vừa dùng ở màn hình khác (sắp xếp file, bản tin…)

/** Mức AI còn lại của tháng (chỉ người quản lý kho có gói; câu chữ do máy chủ viết sẵn). */
async function lay_han_muc() {
  if (!toi || toi.vai_tro !== "chu_kho") return;
  try {
    const r = await goi("/ai/trang-thai");
    if (r.han_muc) { han_muc = r.han_muc; ve(); }
  } catch { /* không lấy được thì thôi, không chặn hỏi đáp */ }
}

async function hoi(cau) {
  cau = String(cau || "").trim();
  if (!cau || dang_hoi) return;
  const truoc = lich_su.filter((m) => !m.loi).map((m) => ({ role: m.role, content: m.content }));
  lich_su.push({ role: "user", content: cau });
  dang_hoi = true; ve();
  try {
    const r = await goi(toi.vai_tro === "quan_tri" ? "/quan-tri/ai/chat" : "/ai/chat", { method: "POST", body: { cau_hoi: cau, lich_su: truoc } });
    lich_su.push(r.san_sang ? { role: "assistant", content: r.tra_loi, de_xuat: r.de_xuat || [] }
      : { role: "assistant", content: r.loi + " Bạn có thể mở thẳng màn hình:", loi: true });
    if (r.han_muc) han_muc = r.han_muc;                 // lượt vừa hỏi đã trừ: hiện ngay mức còn lại
  } catch (x) {
    lich_su.push({ role: "assistant", content: x.message, loi: true });
  }
  dang_hoi = false; ve();
}

async function xac_nhan(d) {
  const g = d.goi;
  if (!DUONG_DUOC_PHEP.some((r) => r.test(g.duong))) { d.trang_thai = "bo"; ve(); return; }
  const r = await thu(() => goi(g.duong, { method: g.phuong_thuc, body: g.than, tu_ai: true }), "Đã ghi theo đề xuất");
  if (r === undefined) return;
  d.trang_thai = "xong"; ve();
  window.dispatchEvent(new HashChangeEvent("hashchange"));            // vẽ lại màn hình đang mở với số liệu mới
}
