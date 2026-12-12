// FORM THÊM / SỬA MẶT HÀNG: mỗi ô có chú thích (một dòng gợi ý + nút "?" mở giải thích kèm ví dụ) và được kiểm ngay khi gõ.
// Luật (bắt buộc, khoảng cho phép, câu chữ) đến từ máy chủ: dm.luat_mat_hang = dich_vu.LUAT_MAT_HANG, cùng nguồn với kiểm tra ở máy chủ
// và sheet "Hướng dẫn" của file Excel mẫu. Máy chủ vẫn là nơi chặn thật: lỗi trả về có "truong" để tô đỏ đúng ô; chỉ còn cảnh báo
// (giá bán thấp hơn giá vốn…) thì hỏi "Vẫn lưu" rồi gửi lại kèm xac_nhan_canh_bao.
import { goi, e, tien, bao, mo_ngan, dong_ngan, doc_bieu_mau } from "./nen_tang.js";

const so_vn = (x) => Number(x).toLocaleString("vi-VN");
const O_TIEN = ["gia_von", "gia_ban", "chi_phi_dat_hang", "ngan_sach"];
const O_UL = ["ul0", "ul1", "ul2"];
// Ô có giá trị mặc định: để trống thì không gửi, máy chủ giữ giá trị cũ / mặc định của ngành. Mã vạch, ngân sách, giá bán: trống là "không có".
const GIU_KHI_TRONG = new Set(["ma_vach", "ngan_sach", "gia_ban"]);

function khoang(l) {
  if (l.ky_tu) return `${l.ky_tu[0]}–${l.ky_tu[1]} ký tự`;
  if (l.thap != null && l.cao != null) return `từ ${so_vn(l.thap)} đến ${so_vn(l.cao)}`;
  if (l.thap != null) return `không nhỏ hơn ${so_vn(l.thap)}`;
  return "";
}

const thuoc_tinh_so = (l) => `type="number" inputmode="decimal" step="${l.nguyen ? 1 : "any"}"${l.thap != null ? ` min="${l.thap}"` : ""}${l.cao != null ? ` max="${l.cao}"` : ""}`;

/** Kiểm một ô theo luật (giống máy chủ ở phần đơn giản: thiếu, ngoài khoảng, số nguyên, số ký tự, thứ tự ước lượng). "" = ổn. */
function kiem(f, k, l) {
  if (k === "uoc_luong") {
    const v = O_UL.map((n) => f.elements[n].value.trim());
    if (v.every((x) => x === "")) return "";
    if (v.some((x) => x === "")) return "Cần đủ 3 ô: ít nhất, thường, nhiều nhất.";
    const x = v.map((s) => Number(s.replace(",", ".")));
    if (x.some((n) => !Number.isFinite(n))) return "Mỗi ô phải là một con số.";
    if (x.some((n) => n < l.thap || n > l.cao)) return `Mỗi ô ${khoang(l)}.`;
    if (!(x[0] <= x[1] && x[1] <= x[2])) return "Phải theo thứ tự: ít nhất ≤ thường ≤ nhiều nhất.";
    if (x[2] <= 0) return "Ngày nhiều nhất phải lớn hơn 0.";
    return "";
  }
  const el = f.elements[k];
  if (!el) return "";
  const v = el.value.trim();
  if (!v) return l.bat_buoc ? `Cần nhập ${l.nhan.toLowerCase()}.` : "";
  if (l.ky_tu) {
    const s = k === "ma_vach" ? v.replace(/\s/g, "") : v.replace(/\s+/g, " ");
    if (s.length < l.ky_tu[0] || s.length > l.ky_tu[1]) return `Cần ${khoang(l)} (đang có ${s.length}).`;
    if (k === "ma_vach") return /^[0-9A-Za-z.-]+$/.test(s) ? "" : "Chỉ gồm chữ số hoặc chữ cái.";
    if (!/\p{L}/u.test(s)) return "Cần có chữ, không chỉ số hay ký hiệu.";
    if ("=+@".includes(s[0])) return "Không bắt đầu bằng = + @ (Excel sẽ hiểu là công thức).";
    return "";
  }
  if (l.thap == null && l.cao == null) return "";
  const x = Number(v.replace(",", "."));
  if (!Number.isFinite(x)) return "Phải là một con số.";
  if ((l.thap != null && x < l.thap) || (l.cao != null && x > l.cao)) return `Phải ${khoang(l)}.`;
  if (l.nguyen && !Number.isInteger(x)) return "Phải là số nguyên (không có phần lẻ).";
  return "";
}

/** Mở ngăn kéo thêm (m = null) hoặc sửa mặt hàng m. lai(): vẽ lại danh sách sau khi lưu / xoá. */
export function mo_form_mat_hang(dm, m, lai) {
  const L = dm.luat_mat_hang, md = dm.mac_dinh, ul = (m && m.uoc_luong) || ["", "", ""];
  const khung = (k, nhap) => {
    const l = L[k], kh = khoang(l);
    return `<div class="o-luat" data-o="${k}">
      <div class="nhan-o"><label for="mh_${k}">${e(l.nhan)}${l.bat_buoc ? ` <span class="bat-buoc" title="bắt buộc">*</span>` : ""}</label>
        <button type="button" class="nut-hoi" data-hoi="${k}" aria-expanded="false" aria-label="Giải thích: ${e(l.nhan)}">?</button></div>
      ${nhap}
      <small class="goi-y" id="mh_${k}_gy">${e(l.goi_y)}${kh && !l.ky_tu ? ` <span class="khoang">${e(kh[0].toUpperCase() + kh.slice(1))}.</span>` : ""}</small>
      <small class="dinh-dang" hidden></small><small class="loi-o" role="alert" hidden></small>
      <div class="giai-thich" hidden>${e(l.giai_thich)}${l.vi_du ? `<br><span class="vi-du">Ví dụ: ${e(l.vi_du)}</span>` : ""}</div></div>`;
  };
  const o = (k, gt, them = "") => khung(k, `<input id="mh_${k}" name="${k}" value="${e(gt ?? "")}" ${them} aria-describedby="mh_${k}_gy">`);
  const o_so = (k, gt) => o(k, gt, thuoc_tinh_so(L[k]));
  const chon = (k, ds, gt) => khung(k, `<select id="mh_${k}" name="${k}">${ds.map((x) => `<option value="${e(x.ma)}" ${x.ma === gt ? "selected" : ""}>${e(x.ten)}</option>`).join("")}</select>`);
  const o_ul = khung("uoc_luong", `<div class="ba-o">${["Ngày ít nhất", "Ngày thường", "Ngày nhiều nhất"].map((t, i) =>
    `<label class="o">${t}<input ${i === 0 ? 'id="mh_uoc_luong"' : ""} name="ul${i}" value="${e(ul[i] ?? "")}" ${thuoc_tinh_so(L.uoc_luong)}></label>`).join("")}</div>`);

  const ngan = mo_ngan(`<h2 style="margin-top:0">${m ? "Sửa mặt hàng" : "Thêm mặt hàng"}</h2>
    <p class="phu">Ô có dấu <b>*</b> là bắt buộc. Bấm <b>?</b> cạnh tên ô để xem giải thích và ví dụ.</p>
    ${m && dm.loi_luat?.[m.ma] ? `<div class="bao canh">Mặt hàng này còn thông số chưa hợp lệ: ${e(dm.loi_luat[m.ma])}</div>` : ""}
    <form id="f_mh" novalidate>
      <h3>Thông tin cơ bản</h3><div class="bieu-mau">
        ${o("ten", m?.ten, 'autocomplete="off"')}${o("don_vi", m?.don_vi ?? "gói", 'list="dl_don_vi" autocomplete="off"')}
        ${chon("ma_chu_hang", dm.chu_hang, m?.ma_chu_hang)}${chon("ma_ncc", dm.nha_cung_cap, m?.ma_ncc)}
        ${o_so("gia_von", m?.gia_von)}${o_so("gia_ban", m?.gia_ban)}
        ${o_so("han_dung_ngay", m?.han_dung_ngay ?? md.han_dung_ngay)}${o_so("quy_cach", m?.quy_cach ?? 1)}
        ${o("ma_vach", m?.ma_vach, 'inputmode="numeric" autocomplete="off"')}</div>
      <datalist id="dl_don_vi">${(dm.don_vi_goi_y || []).map((x) => `<option value="${e(x)}">`).join("")}</datalist>
      <h3 style="margin-top:1rem">Chưa có số bán? Nhập ước lượng bán mỗi ngày</h3>${o_ul}
      <details id="mh_nang_cao"><summary>Thông số nâng cao (đã có sẵn giá trị mặc định của ngành, thường không cần đổi)</summary><div class="bieu-mau">
        ${o_so("chi_phi_dat_hang", m?.chi_phi_dat_hang ?? md.chi_phi_dat_hang)}${o_so("ty_le_giu_hang_nam", m?.ty_le_giu_hang_nam ?? md.ty_le_giu_hang_nam)}
        ${o_so("muc_phuc_vu", m?.muc_phuc_vu ?? md.muc_phuc_vu)}${o_so("alpha", m?.alpha ?? 0.6)}
        ${o_so("ngan_sach", m?.ngan_sach)}${o_so("giu_cho", m?.giu_cho ?? 0)}</div></details>
      <div id="mh_canh_bao"></div>
      <div class="hang-nut" style="margin-top:1rem"><button class="nut" id="mh_luu">Lưu</button>${m ? `<button type="button" class="nut nguy" id="xoa_mh">Xoá mặt hàng</button>` : ""}</div></form>`);
  const f = ngan.querySelector("#f_mh"), khoi = (k) => f.querySelector(`[data-o="${k}"]`);
  const o_cua = (ten) => (O_UL.includes(ten) ? "uoc_luong" : ten);

  const hien_loi = (k, cau) => {
    const b = khoi(k);
    if (!b) return false;
    b.classList.toggle("sai", Boolean(cau));
    const x = b.querySelector(".loi-o");
    x.textContent = cau || "";
    x.hidden = !cau;
    return true;
  };
  const dinh_dang = (k) => {                                       // giá: hiện số đã tách hàng nghìn để thấy ngay khi gõ thừa / thiếu số 0
    const b = khoi(k), v = f.elements[k]?.value.trim();
    if (!b) return;
    const x = Number(v);
    b.querySelector(".dinh-dang").hidden = !v || !Number.isFinite(x);
    b.querySelector(".dinh-dang").textContent = v && Number.isFinite(x) ? `= ${tien(x)}` : "";
  };
  O_TIEN.forEach(dinh_dang);

  ngan.querySelectorAll("[data-hoi]").forEach((n) => (n.onclick = () => {
    const g = khoi(n.dataset.hoi).querySelector(".giai-thich");
    g.hidden = !g.hidden;
    n.setAttribute("aria-expanded", String(!g.hidden));
  }));
  f.addEventListener("input", (ev) => {
    const k = o_cua(ev.target.name);
    if (O_TIEN.includes(k)) dinh_dang(k);
    if (khoi(k)?.classList.contains("sai")) hien_loi(k, kiem(f, k, L[k]));   // đang đỏ: gõ đúng thì hết đỏ ngay
    ngan.querySelector("#mh_canh_bao").innerHTML = "";                    // đổi số thì cảnh báo cũ không còn đúng
    f.querySelectorAll(".can-xem").forEach((b) => b.classList.remove("can-xem"));
  });
  f.addEventListener("focusout", (ev) => { if (ev.target.name) { const k = o_cua(ev.target.name); hien_loi(k, kiem(f, k, L[k])); } });

  const den_o = (k) => {
    const b = khoi(k);
    if (!b) return;
    if (b.closest("details")) b.closest("details").open = true;
    b.scrollIntoView({ block: "center", behavior: "smooth" });
    b.querySelector("input, select")?.focus({ preventScroll: true });
  };
  const hien_canh_bao = (ds) => {
    ds.forEach((c) => khoi(c.truong)?.classList.add("can-xem"));
    const hop = ngan.querySelector("#mh_canh_bao");
    hop.innerHTML = `<div class="bao canh"><b>Kiểm tra lại trước khi lưu</b><ul>${ds.map((c) =>
      `<li>${e(c.cau)} ${khoi(c.truong) ? `<button type="button" class="nut-lien" data-den="${e(c.truong)}">Sửa ô này</button>` : ""}</li>`).join("")}</ul>
      <div class="hang-nut"><button type="button" class="nut" id="van_luu">Đúng rồi, vẫn lưu</button></div></div>`;
    hop.querySelectorAll("[data-den]").forEach((n) => (n.onclick = () => den_o(n.dataset.den)));
    hop.querySelector("#van_luu").onclick = () => luu(true);
    hop.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };

  const luu = async (xac_nhan) => {
    const d = doc_bieu_mau(f);
    d.uoc_luong = O_UL.some((n) => d[n]) ? O_UL.map((n) => d[n]) : null;
    O_UL.forEach((n) => delete d[n]);
    for (const k of Object.keys(d)) if (d[k] === "" && !GIU_KHI_TRONG.has(k)) delete d[k];
    if (xac_nhan) d.xac_nhan_canh_bao = true;
    const nut = ngan.querySelector("#mh_luu");
    nut.disabled = true;
    try {
      await goi(m ? `/mat-hang/${m.ma}` : "/mat-hang", { method: m ? "PUT" : "POST", body: d });
      bao("Đã lưu mặt hàng");
      dong_ngan();
      lai();
    } catch (loi) {
      if (loi.can_xac_nhan) hien_canh_bao(loi.canh_bao);
      else if (loi.truong && hien_loi(loi.truong, loi.message)) { den_o(loi.truong); bao("Còn ô chưa hợp lệ, xem chữ đỏ dưới ô.", true); }
      else bao(loi.message + (loi.can_nang_cap ? " (xem trang Gói dịch vụ)" : ""), true);
    } finally {
      nut.disabled = false;
    }
  };
  f.onsubmit = (ev) => {
    ev.preventDefault();
    const sai = Object.keys(L).map((k) => [k, khoi(k) ? kiem(f, k, L[k]) : ""]).filter(([k, c]) => hien_loi(k, c) && c);
    if (sai.length) { den_o(sai[0][0]); bao(`Còn ${sai.length} ô chưa hợp lệ, xem chữ đỏ dưới ô.`, true); return; }
    luu(false);
  };

  const xoa = ngan.querySelector("#xoa_mh");
  if (xoa) xoa.onclick = async () => {
    if (!window.confirm(`Xoá "${m.ten}" cùng toàn bộ số bán và tồn kho của nó? Không khôi phục được.`)) return;
    try { await goi(`/mat-hang/${m.ma}`, { method: "DELETE" }); bao("Đã xoá"); dong_ngan(); lai(); } catch (loi) { bao(loi.message, true); }
  };
}
