// CHUÔNG THÔNG BÁO ở đầu trang (người quản lý kho và admin).
//   Bấm chuông: ngăn kéo liệt kê thông báo, mới nhất trước; bấm một thông báo có liên kết thì mở màn hình đó và đánh dấu đã đọc.
//   Admin thấy thêm "Cần xử lý" (chờ duyệt, thanh toán chờ, sắp hết hạn, liên hệ) và số đỏ trên menu tương ứng.
import { goi, e, ngay, thu, mo_ngan, dong_ngan } from "./nen_tang.js";

const MENU_DEM = { "tai-khoan-kh": "cho_duyet", "thanh-toan": "thanh_toan_cho" };
const TEN_CAN = { cho_duyet: ["Tài khoản chờ duyệt", "#/tai-khoan-kh"], thanh_toan_cho: ["Thanh toán chờ xác nhận", "#/thanh-toan"],
  sap_het_han: ["Kho hết hạn trong 7 ngày", "#/khach"], lien_he: ["Liên hệ chưa xử lý", "#/thanh-toan"] };

function ve_dem(nut, d) {
  const o = nut.querySelector(".dem-chuong");
  o.hidden = !d.chua_doc;
  o.textContent = d.chua_doc > 99 ? "99+" : d.chua_doc;
  nut.setAttribute("aria-label", `Thông báo, ${d.chua_doc} chưa đọc`);
  for (const [trang, khoa] of Object.entries(MENU_DEM)) {
    const a = document.querySelector(`.menu a[data-trang="${trang}"]`), n = d.can_xu_ly?.[khoa] || 0;
    a?.querySelector(".dem")?.remove();
    if (a && n) a.insertAdjacentHTML("beforeend", `<span class="dem">${n}</span>`);
  }
}

function mo(nut, d) {
  const can = d.can_xu_ly ? Object.entries(d.can_xu_ly).filter(([, n]) => n) : [];
  const ngan = mo_ngan(`<h2 style="margin-top:0">Thông báo</h2>
    ${can.length ? `<div class="the" style="margin-bottom:.75rem"><h3>Cần xử lý</h3><div class="hang-nut">${can.map(([k, n]) =>
      `<a class="nut phu2 nho" href="${TEN_CAN[k][1]}" data-dong>${TEN_CAN[k][0]}: <b>${n}</b></a>`).join("")}</div></div>` : ""}
    <div class="hang-nut" style="margin-bottom:.5rem">${d.chua_doc ? `<button class="nut phu2 nho" id="doc_het">Đánh dấu đã đọc tất cả (${d.chua_doc})</button>` : ""}</div>
    ${d.thong_bao.map((x) => `<div class="tb-dong ${x.da_doc ? "" : "moi"}" data-ma="${e(x.ma)}" ${x.lien_ket ? `data-lk="${e(x.lien_ket)}" role="link" tabindex="0"` : ""}>
      <div class="dau-the"><b>${e(x.tieu_de)}</b><span class="nhan-mau m-xam">${e(x.ten_loai)}</span></div>
      <small>${e(x.luc.slice(11, 16))} · ${ngay(x.luc)}${x.nguoi_gui && x.nguoi_gui !== "Hệ thống" ? " · " + e(x.nguoi_gui) : ""}</small>
      <p>${e(x.noi_dung)}</p></div>`).join("") || `<p class="phu">Chưa có thông báo nào.</p>`}`);
  const doc_het = ngan.querySelector("#doc_het");
  if (doc_het) doc_het.onclick = async () => { await thu(() => goi("/thong-bao/da-doc", { method: "POST", body: {} })); dong_ngan(); gan(nut); };
  ngan.querySelectorAll(".tb-dong").forEach((o) => {
    const mo_tb = async () => {
      if (o.classList.contains("moi")) await thu(() => goi("/thong-bao/da-doc", { method: "POST", body: { ma: o.dataset.ma } }));
      if (o.dataset.lk) { dong_ngan(); location.hash = o.dataset.lk; } else { o.classList.remove("moi"); gan(nut); }
    };
    o.onclick = mo_tb;
    o.onkeydown = (ev) => { if (ev.key === "Enter") mo_tb(); };
  });
}

/** Gắn chuông vào nút trên thanh đầu (nut có thể null với chủ hàng). */
export async function gan(nut) {
  if (!nut) return;
  let d;
  try { d = await goi("/thong-bao"); } catch { return; }
  ve_dem(nut, d);
  nut.onclick = () => mo(nut, d);
}
