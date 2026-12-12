// BẢNG SỬA TRỰC TIẾP sau khi AI sắp xếp file (V1.3): ba bảng theo mẫu (Doanh số / Mặt hàng / Tồn kho), người dùng sửa từng ô.
//   ô đỏ = lỗi (lần kiểm gần nhất) · ô vàng = code đổi theo kế hoạch AI (cũ → mới) · ô xanh = người dùng sửa tay.
// Không tự tính gì: máy chủ dựng lại file mẫu từ bảng và kiểm bằng đúng luật của file mẫu (/api/nhap-file/bang/kiem).
// Điện thoại (< 700px): danh sách dòng, chạm một dòng mở ngăn kéo có biểu mẫu của dòng đó.
import { e, so, mo_ngan, dong_ngan } from "./nen_tang.js";

const TEN_BANG = { doanh_so: "Doanh số", mat_hang: "Mặt hàng", ton_kho: "Tồn kho" };
const MOI_TRANG = 100;
const LOC = [["tat_ca", "Tất cả dòng"], ["loi", "Dòng có lỗi"], ["ai", "Dòng AI đã đổi"], ["tay", "Dòng bạn đã sửa"]];
const chuan = (v) => (v == null ? "" : String(v).trim());
const giong = (a, b) => {
  const x = chuan(a), y = chuan(b);
  if (x === y) return true;
  const nx = Number(x.replace(",", ".")), ny = Number(y.replace(",", "."));
  return x !== "" && y !== "" && !Number.isNaN(nx) && nx === ny;
};
const hien = (v) => (v == null ? "" : String(v));
const nhan_cot = (c) => c.nhan.replace(/ \*$/, "");

/**
 * o: phần tử chứa. d: { bang, cot, danh_sach, xem }. bang là bảng code dựng theo kế hoạch AI (không bị sửa: dùng để so và trả về).
 * khi_doi(): gọi mỗi khi người dùng sửa bảng (để khoá nút Nhập cho tới khi kiểm lại).
 * Trả về { lay_bang, dat_xem, da_sua }.
 */
export function mo_bang_sua(o, d, khi_doi) {
  const goc = {};                                                     // id → dòng AI (giá trị + dấu AI)
  const bang = {};
  for (const loai of Object.keys(TEN_BANG)) {
    bang[loai] = (d.bang[loai] || []).map((r) => { goc[r.id] = r; return { id: r.id, nguon: r.nguon, o: { ...r.o } }; });
  }
  const da_bo = [];                                                   // [{loai, vi_tri, dong}] để khôi phục
  let so_dong_them = 0, loai_dang = Object.keys(TEN_BANG).find((l) => bang[l].length) || "doanh_so", loc = "tat_ca", trang = 0;
  let loi_o = {}, loi_dong = {};                                      // id → {khoá: [câu]} · id → [câu] (lỗi cả dòng)
  let o_chon = null;                                                  // {id, khoa}

  const dat_xem = (xem) => {
    loi_o = {}; loi_dong = {};
    for (const x of xem.loi || []) {
      if (!x.id) continue;
      if (x.khoa) ((loi_o[x.id] ||= {})[x.khoa] ||= []).push(x.noi_dung);
      else (loi_dong[x.id] ||= []).push(x.noi_dung);
    }
    ve();
  };
  const ai_cua = (id, k) => goc[id]?.ai?.[k];
  const sua_tay = (r, k) => (goc[r.id] ? !giong(r.o[k], goc[r.id].o[k]) : chuan(r.o[k]) !== "");
  const co_loi = (r) => !!(loi_dong[r.id] || (loi_o[r.id] && Object.keys(loi_o[r.id]).length));
  const co_ai = (r) => !!(goc[r.id]?.ai && Object.keys(goc[r.id].ai).length);
  const co_tay = (r) => !goc[r.id] || d.cot[loai_dang].some((c) => sua_tay(r, c.khoa));
  const da_sua = () => da_bo.length > 0 || so_dong_them > 0 || Object.values(bang).some((ds) => ds.some((r) => !goc[r.id] || Object.keys(r.o).some((k) => sua_tay(r, k))));
  const dem_loi = (loai) => bang[loai].filter(co_loi).length;
  const loc_dong = () => bang[loai_dang].map((r, i) => [r, i]).filter(([r]) => loc === "tat_ca" || (loc === "loi" ? co_loi(r) : loc === "ai" ? co_ai(r) : co_tay(r)));
  const lop_o = (r, k) => (loi_o[r.id]?.[k] ? "o-loi" : sua_tay(r, k) ? "o-tay" : ai_cua(r.id, k) && !sua_tay(r, k) ? "o-ai" : "");
  const goi_y = (r, k) => {
    const p = [];
    (loi_o[r.id]?.[k] || []).forEach((t) => p.push("Lỗi: " + t));
    const a = ai_cua(r.id, k);
    if (a && !sua_tay(r, k)) p.push(`${a.ten_loai}: ${hien(a.cu)} → ${hien(a.moi)} (${a.ly_do})`);
    if (sua_tay(r, k) && goc[r.id]) p.push(`Bạn đã sửa. Giá trị AI: ${hien(goc[r.id].o[k]) || "trống"}`);
    return p.join("\n");
  };
  const datalist = (c) => (c.kieu === "chu_hang" ? "dl_bs_chu_hang" : c.kieu === "ncc" ? "dl_bs_ncc" : c.kieu === "mat_hang" && c.khoa !== "ten" ? "dl_bs_mat_hang" : "");
  const o_nhap = (r, c, them = "") => {
    const dl = datalist(c);
    return `<input data-id="${e(r.id)}" data-k="${e(c.khoa)}" value="${e(hien(r.o[c.khoa]))}" class="${lop_o(r, c.khoa)}" ${dl ? `list="${dl}"` : ""}
      ${c.kieu === "so" ? 'inputmode="decimal"' : ""} ${c.kieu === "ngay" ? 'placeholder="dd/mm/yyyy"' : ""} title="${e(goi_y(r, c.khoa))}"
      aria-label="${e(nhan_cot(c))}, ${e(r.nguon || "dòng thêm tay")}" ${loi_o[r.id]?.[c.khoa] ? 'aria-invalid="true"' : ""} ${them}>`;
  };

  /** Thanh chi tiết của ô đang chọn: vị trí, lỗi, AI đổi gì, nút trả về giá trị gốc / giá trị AI. */
  const ve_chi_tiet = () => {
    const thanh = o.querySelector("#bs_chi_tiet");
    if (!thanh) return;
    const r = o_chon && bang[loai_dang].find((x) => x.id === o_chon.id), c = r && d.cot[loai_dang].find((x) => x.khoa === o_chon.khoa);
    if (!r || !c) { thanh.innerHTML = `<span class="phu">Chọn một ô để xem lỗi, AI đã đổi gì, hoặc trả về giá trị cũ. Ô <span class="mau-o o-loi">đỏ</span> có lỗi,
      ô <span class="mau-o o-ai">vàng</span> do AI đổi, ô <span class="mau-o o-tay">xanh</span> bạn đã sửa.</span>`; return; }
    const a = ai_cua(r.id, c.khoa), g = goc[r.id];
    const nut = [];
    if (a && chuan(r.o[c.khoa]) !== chuan(a.cu) && a.cu !== "trống") nut.push(`<button class="nut phu2 nho" data-dung="cu">Dùng giá trị trong file gốc: ${e(hien(a.cu))}</button>`);
    if (g && sua_tay(r, c.khoa)) nut.push(`<button class="nut phu2 nho" data-dung="ai">Trả về giá trị AI: ${e(hien(g.o[c.khoa]) || "trống")}</button>`);
    thanh.innerHTML = `<b>${e(r.nguon || "Dòng thêm tay")} · ${e(nhan_cot(c))}</b>
      ${(loi_o[r.id]?.[c.khoa] || []).map((t) => `<div class="bs-loi">${e(t)}</div>`).join("")}
      ${a ? `<div>${e(a.ten_loai)}: ${e(hien(a.cu))} → <b>${e(hien(a.moi))}</b> <small class="phu">(${e(a.ly_do)})</small></div>` : ""}
      ${nut.length ? `<div class="hang-nut" style="margin-top:.3rem">${nut.join("")}</div>` : ""}`;
    thanh.querySelectorAll("[data-dung]").forEach((b) => (b.onclick = () => {
      r.o[c.khoa] = b.dataset.dung === "cu" ? a.cu : g.o[c.khoa];
      doi();
      ve();
    }));
  };

  const doi = () => { khi_doi && khi_doi(); };
  const bo_loi_cu = (r, k) => { if (loi_o[r.id]) delete loi_o[r.id][k]; };      // lỗi của lần kiểm trước không còn đúng khi ô đã đổi
  const mq = window.matchMedia("(max-width: 700px)");
  const nho = () => mq.matches;
  const doi_co = () => { if (!o.isConnected) mq.removeEventListener("change", doi_co); else ve(); };   // xoay máy / đổi cỡ cửa sổ
  mq.addEventListener("change", doi_co);

  /** Ngăn kéo sửa một dòng (điện thoại). */
  const mo_dong = (r) => {
    const ngan = mo_ngan(`<h2 style="margin-top:0">${e(TEN_BANG[loai_dang])} · ${e(r.nguon || "dòng thêm tay")}</h2>
      ${(loi_dong[r.id] || []).map((t) => `<div class="bao loi">${e(t)}</div>`).join("")}
      <div class="bieu-mau">${d.cot[loai_dang].map((c) => `<label class="o">${e(nhan_cot(c))}${o_nhap(r, c)}
        ${(loi_o[r.id]?.[c.khoa] || []).map((t) => `<span class="bs-loi">${e(t)}</span>`).join("")}
        ${ai_cua(r.id, c.khoa) && !sua_tay(r, c.khoa) ? `<small class="phu">AI: ${e(hien(ai_cua(r.id, c.khoa).cu))} → ${e(hien(ai_cua(r.id, c.khoa).moi))}</small>` : ""}</label>`).join("")}</div>
      <div class="hang-nut" style="margin-top:1rem"><button class="nut" data-xong>Xong</button><button class="nut phu2" data-bo-dong>Bỏ dòng này</button></div>`);
    ngan.querySelectorAll("input[data-k]").forEach((i) => (i.oninput = () => { r.o[i.dataset.k] = i.value; bo_loi_cu(r, i.dataset.k); doi(); }));
    ngan.querySelector("[data-xong]").onclick = () => { dong_ngan(); ve(); };
    ngan.querySelector("[data-bo-dong]").onclick = () => { bo_dong(r.id); dong_ngan(); };
  };

  const bo_dong = (id) => {
    const i = bang[loai_dang].findIndex((x) => x.id === id);
    if (i < 0) return;
    const [r] = bang[loai_dang].splice(i, 1);
    if (goc[id]) da_bo.push({ loai: loai_dang, vi_tri: i, dong: r }); else so_dong_them--;
    if (o_chon && o_chon.id === id) o_chon = null;
    doi();
    ve();
  };

  function ve() {
    const ds = loc_dong(), so_trang = Math.max(1, Math.ceil(ds.length / MOI_TRANG));
    trang = Math.min(trang, so_trang - 1);
    const trong_trang = ds.slice(trang * MOI_TRANG, (trang + 1) * MOI_TRANG), cot = d.cot[loai_dang];
    const phan_trang = so_trang > 1 ? `<div class="hang-nut bs-trang"><button class="nut phu2 nho" data-trang="-1" ${trang ? "" : "disabled"}>‹ Trước</button>
      <span>Trang ${trang + 1} / ${so_trang} · ${so(ds.length)} dòng</span><button class="nut phu2 nho" data-trang="1" ${trang < so_trang - 1 ? "" : "disabled"}>Sau ›</button></div>` : "";
    const than = nho()
      ? `<div class="bs-ds">${trong_trang.map(([r]) => `<button class="bs-dong ${co_loi(r) ? "co-loi" : ""}" data-mo="${e(r.id)}">
          <span class="phu">${e(r.nguon || "Dòng thêm tay")}</span>
          <span>${cot.slice(0, 3).map((c) => `<span class="${lop_o(r, c.khoa)}">${e(hien(r.o[c.khoa]) || "–")}</span>`).join(" · ")}</span>
          ${co_loi(r) ? `<span class="nhan-mau m-do">có lỗi</span>` : co_tay(r) ? `<span class="nhan-mau m-xanh">đã sửa</span>` : co_ai(r) ? `<span class="nhan-mau m-cam">AI đổi</span>` : ""}</button>`).join("")
        || `<p class="phu">Không có dòng nào.</p>`}</div>`
      : `<div class="cuon bs-cuon"><table class="bang-sua"><thead><tr><th class="bs-nguon">Trong file gốc</th>${cot.map((c) => `<th>${e(c.nhan)}</th>`).join("")}<th></th></tr></thead>
        <tbody>${trong_trang.map(([r]) => `<tr class="${co_loi(r) ? "co-loi" : ""}"><td class="bs-nguon">${e(r.nguon || "Dòng thêm tay")}
            ${(loi_dong[r.id] || []).map((t) => `<div class="bs-loi">${e(t)}</div>`).join("")}</td>
          ${cot.map((c) => `<td>${o_nhap(r, c)}</td>`).join("")}
          <td><button class="nut phu2 nho" data-bo="${e(r.id)}" title="Bỏ dòng này, không nhập" aria-label="Bỏ dòng ${e(r.nguon || "")}">Bỏ</button></td></tr>`).join("")
          || `<tr><td colspan="${cot.length + 2}" class="phu">Không có dòng nào.</td></tr>`}</tbody></table></div>`;
    o.innerHTML = `<div class="the-tab" role="tablist">${Object.keys(TEN_BANG).map((l) => `<button role="tab" data-bang="${l}" class="${l === loai_dang ? "chon" : ""}"
        aria-selected="${l === loai_dang}">${TEN_BANG[l]} (${so(bang[l].length)})${dem_loi(l) ? ` <span class="nhan-mau m-do">${so(dem_loi(l))} lỗi</span>` : ""}</button>`).join("")}</div>
      <div class="hang-nut bs-cong-cu"><label class="bs-loc">Xem <select id="bs_loc">${LOC.map(([k, t]) => `<option value="${k}" ${k === loc ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        <button class="nut phu2 nho" id="bs_them">+ Thêm dòng</button>
        ${da_bo.length ? `<button class="nut phu2 nho" id="bs_khoi_phuc">Khôi phục ${so(da_bo.length)} dòng đã bỏ</button>` : ""}</div>
      ${nho() ? "" : `<div class="bs-chi-tiet" id="bs_chi_tiet" aria-live="polite"></div>`}
      ${phan_trang}${than}${phan_trang}
      <datalist id="dl_bs_chu_hang">${d.danh_sach.chu_hang.map((t) => `<option value="${e(t)}">`).join("")}</datalist>
      <datalist id="dl_bs_ncc">${d.danh_sach.ncc.map((t) => `<option value="${e(t)}">`).join("")}</datalist>
      <datalist id="dl_bs_mat_hang">${d.danh_sach.mat_hang.map((t) => `<option value="${e(t)}">`).join("")}</datalist>`;
    o.querySelectorAll("[data-bang]").forEach((b) => (b.onclick = () => { loai_dang = b.dataset.bang; trang = 0; o_chon = null; ve(); }));
    o.querySelector("#bs_loc").onchange = (ev) => { loc = ev.target.value; trang = 0; ve(); };
    o.querySelectorAll("[data-trang]").forEach((b) => (b.onclick = () => { trang += Number(b.dataset.trang); ve(); }));
    o.querySelector("#bs_them").onclick = () => {
      const r = { id: `them:${Date.now()}:${so_dong_them}`, nguon: "", o: {} };
      bang[loai_dang].push(r);
      so_dong_them++;
      loc = "tat_ca";
      trang = Math.floor((bang[loai_dang].length - 1) / MOI_TRANG);
      doi();
      ve();
      if (nho()) mo_dong(r); else o.querySelector(`input[data-id="${CSS.escape(r.id)}"]`)?.focus();
    };
    const kp = o.querySelector("#bs_khoi_phuc");
    if (kp) kp.onclick = () => {
      while (da_bo.length) { const x = da_bo.pop(); bang[x.loai].splice(Math.min(x.vi_tri, bang[x.loai].length), 0, x.dong); }
      doi();
      ve();
    };
    o.querySelectorAll("[data-bo]").forEach((b) => (b.onclick = () => bo_dong(b.dataset.bo)));
    o.querySelectorAll("[data-mo]").forEach((b) => (b.onclick = () => mo_dong(bang[loai_dang].find((x) => x.id === b.dataset.mo))));
    o.querySelectorAll("table input[data-k]").forEach((i) => {
      const r = bang[loai_dang].find((x) => x.id === i.dataset.id), k = i.dataset.k;
      i.onfocus = () => { o_chon = { id: r.id, khoa: k }; ve_chi_tiet(); };
      i.oninput = () => {
        r.o[k] = i.value;
        bo_loi_cu(r, k);
        i.className = lop_o(r, k);
        i.title = goi_y(r, k);
        doi();
      };
      i.onchange = () => ve_chi_tiet();
    });
    ve_chi_tiet();
  }

  /** Nhảy tới ô có lỗi (từ danh sách lỗi bên dưới bảng). */
  const di_toi = (id, khoa) => {
    const l = Object.keys(bang).find((x) => bang[x].some((r) => r.id === id));
    if (!l) return;
    loai_dang = l; loc = "tat_ca";
    trang = Math.floor(bang[l].findIndex((r) => r.id === id) / MOI_TRANG);
    o_chon = { id, khoa: khoa || d.cot[l][0].khoa };
    ve();
    if (nho()) { mo_dong(bang[l].find((r) => r.id === id)); return; }
    const i = o.querySelector(`input[data-id="${CSS.escape(id)}"][data-k="${CSS.escape(o_chon.khoa)}"]`);
    if (i) { i.scrollIntoView({ block: "center", inline: "center" }); i.focus(); }
  };

  /** Bảng gửi lên máy chủ: chỉ id, vị trí gốc và giá trị (không gửi dấu AI). */
  const lay_bang = () => Object.fromEntries(Object.entries(bang).map(([l, ds]) => [l, ds.map((r) => ({ id: r.id, nguon: r.nguon, o: r.o }))]));
  dat_xem(d.xem);
  return { lay_bang, dat_xem, da_sua, di_toi };
}
