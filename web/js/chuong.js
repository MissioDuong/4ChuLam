// CHUÔNG THÔNG BÁO ở đầu trang, riêng cho từng vai trò (chủ kho, chủ sạp, admin). Mỗi thông báo tô màu theo NGUỒN:
//   vàng = hệ thống · xanh dương = chủ sạp · tím = chủ kho · xanh lá = admin · cam = nhà cung cấp.
//   Bấm một thông báo có liên kết thì mở màn hình đó và đánh dấu đã đọc.
//   Admin thấy thêm "Cần xử lý" (số đỏ trên menu) và tab "Toàn bộ hoạt động": mọi việc của mọi kho, lọc theo màu.
import { tt, goi, e, ngay, thu, mo_ngan, dong_ngan, nhan_nguon, chu_giai_nguon, NGUON } from "./nen_tang.js";

const MENU_DEM = { "tai-khoan-kh": "cho_duyet", "thanh-toan": "thanh_toan_cho" };
const TEN_CAN = { cho_duyet: ["Tài khoản chờ duyệt", "#/tai-khoan-kh"], thanh_toan_cho: ["Thanh toán chờ xác nhận", "#/thanh-toan"],
  sap_het_han: ["Kho hết hạn trong 7 ngày", "#/khach"], lien_he: ["Liên hệ chưa xử lý", "#/thanh-toan"] };

function ve_dem(nut, d) {
  const o = nut.querySelector(".dem-chuong");
  if (d.chua_doc > (Number(o.dataset.cu) || 0)) { o.classList.remove("moi"); void o.offsetWidth; o.classList.add("moi"); }
  o.dataset.cu = d.chua_doc;
  o.hidden = !d.chua_doc;
  o.textContent = d.chua_doc > 99 ? "99+" : d.chua_doc;
  nut.setAttribute("aria-label", `Thông báo, ${d.chua_doc} chưa đọc`);
  for (const [trang, khoa] of Object.entries(MENU_DEM)) {
    const n = d.can_xu_ly?.[khoa] || 0;
    document.querySelectorAll(`.menu a[data-trang="${trang}"], .tab-duoi a[data-trang="${trang}"]`).forEach((a) => {
      a.querySelector(".dem")?.remove();
      a.querySelector(".stt")?.remove();
      if (n) a.insertAdjacentHTML("beforeend", `<span class="dem">${n}</span>`);
    });
  }
}

let tab = "tb", loc_nguon = "";

async function ve_hoat_dong(o) {
  const q = loc_nguon ? "?nguon=" + loc_nguon : "";
  const d = await goi("/quan-tri/hoat-dong" + q);
  o.innerHTML = `<div class="hang-nut" style="margin:.2rem 0 .6rem">${["", ...Object.keys(NGUON)].map((n) =>
      `<button class="nut phu2 nho ${loc_nguon === n ? "chon" : ""}" data-nguon="${n}">${n ? `<span class="cham ng-${n}"></span>${NGUON[n]} · ${d.dem[n]}` : "Tất cả"}</button>`).join("")}</div>
    ${d.hoat_dong.map((x) => `<div class="tb-dong vien-ng ng-${e(x.nguon)}"><div class="dau-the"><b>${e(x.tieu_de)}</b>${nhan_nguon(x.nguon)}</div>
      <small>${e(x.luc.slice(11, 16))} · ${ngay(x.luc)}${x.ten_kho ? " · " + e(x.ten_kho) : ""}${x.ai ? " · " + e(x.ai) : ""}</small><p>${e(x.noi_dung)}</p></div>`).join("")
      || `<p class="phu">Chưa có hoạt động nào.</p>`}
    <p class="phu"><a href="#/lich-su" data-dong>Xem đầy đủ ở Lịch sử giao dịch →</a></p>`;
  o.querySelectorAll("[data-nguon]").forEach((b) => (b.onclick = () => { loc_nguon = b.dataset.nguon; ve_hoat_dong(o); }));
}

function mo(nut, d) {
  const can = d.can_xu_ly ? Object.entries(d.can_xu_ly).filter(([, n]) => n) : [];
  const admin = tt.toi.vai_tro === "quan_tri";
  const ngan = mo_ngan(`<h2 style="margin-top:0">Thông báo</h2>${chu_giai_nguon()}
    ${admin ? `<div class="the-tab"><button data-tab="tb" class="${tab === "tb" ? "chon" : ""}">Thông báo của tôi</button>
      <button data-tab="hd" class="${tab === "hd" ? "chon" : ""}">Toàn bộ hoạt động</button></div>` : ""}
    <div id="o_hd"></div><div id="o_tb">
    ${can.length ? `<div class="the" style="margin-bottom:.75rem"><h3>Cần xử lý</h3><div class="hang-nut">${can.map(([k, n]) =>
      `<a class="nut phu2 nho" href="${TEN_CAN[k][1]}" data-dong>${TEN_CAN[k][0]}: <b>${n}</b></a>`).join("")}</div></div>` : ""}
    <div class="hang-nut" style="margin-bottom:.5rem">${d.chua_doc ? `<button class="nut phu2 nho" id="doc_het">Đánh dấu đã đọc tất cả (${d.chua_doc})</button>` : ""}</div>
    ${d.thong_bao.map((x) => `<div class="tb-dong vien-ng ng-${e(x.nguon)} ${x.da_doc ? "" : "moi"}" data-ma="${e(x.ma)}" ${x.lien_ket ? `data-lk="${e(x.lien_ket)}" role="link" tabindex="0"` : ""}>
      <div class="dau-the"><b>${e(x.tieu_de)}</b><span>${nhan_nguon(x.nguon)} <span class="nhan-mau m-xam">${e(x.ten_loai)}</span></span></div>
      <small>${e(x.luc.slice(11, 16))} · ${ngay(x.luc)}${x.nguoi_gui && x.nguoi_gui !== "Hệ thống" ? " · " + e(x.nguoi_gui) : ""}</small>
      <p>${e(x.noi_dung)}</p></div>`).join("") || `<p class="phu">Chưa có thông báo nào.</p>`}</div>`);
  const o_tb = ngan.querySelector("#o_tb"), o_hd = ngan.querySelector("#o_hd");
  const chon_tab = () => {
    o_tb.hidden = tab !== "tb"; o_hd.hidden = tab !== "hd";
    ngan.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("chon", b.dataset.tab === tab));
    if (tab === "hd") ve_hoat_dong(o_hd);
  };
  ngan.querySelectorAll("[data-tab]").forEach((b) => (b.onclick = () => { tab = b.dataset.tab; chon_tab(); }));
  if (admin) chon_tab(); else o_hd.hidden = true;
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
