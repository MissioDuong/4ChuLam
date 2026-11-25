// MÀN HÌNH ADMIN (bên bán dịch vụ SmartStock):
//   ve_tong_quan  thu nhập bán dịch vụ (doanh thu định kỳ, đã thu theo tháng, theo gói), gia hạn, chi phí AI
//   ve_du_lieu    dữ liệu từng kho (người quản lý kho) và từng chủ hàng (sạp): lọc, sắp xếp theo cột, tải CSV
// Admin chỉ thấy tiền dịch vụ, ĐẾM và MỨC HOẠT ĐỘNG; không có số bán, giá vốn, giá bán hay giá trị tồn của khách.
import { goi, e, so, tien, pt, ngay } from "./nen_tang.js";

const TT_GOI = { het_han: ["m-do", "Đã hết hạn"], sap_het: ["m-cam", "Sắp hết hạn"], con_han: ["m-xanh", "Còn hạn"] };
const nhan_tt = (t) => `<span class="nhan-mau ${TT_GOI[t][0]}">${TT_GOI[t][1]}</span>`;
const ten_thang = (t) => "T" + Number(t.slice(5, 7)) + "/" + t.slice(2, 4);

/** Mức ghi số bán trong 30 ngày: dấu hiệu khách có dùng thật hay không (rủi ro lớn nhất của dịch vụ). */
function muc_dung(n, co_hang) {
  if (!co_hang) return `<span class="nhan-mau m-xam">Chưa có hàng</span>`;
  if (n >= 20) return `<span class="nhan-mau m-xanh">Ghi đều · ${n}/30</span>`;
  if (n >= 8) return `<span class="nhan-mau m-cam">Ghi thưa · ${n}/30</span>`;
  return `<span class="nhan-mau m-do">Gần như bỏ · ${n}/30</span>`;
}

// ---------------------------------------------------------------- biểu đồ cột doanh thu theo tháng (một chuỗi, có chú thích khi rê chuột)
function bieu_do_thang(ds) {
  const R = 640, C = 220, tr = 64, p = 10, t = 14, d = 28;
  const max = Math.max(1, ...ds.map((x) => x.so_tien)) * 1.1;
  const rong = (R - tr - p) / ds.length, cot = Math.min(36, rong - 8);
  const y = (v) => C - d - (v / max) * (C - t - d);
  const muc = [0, 0.5, 1].map((k) => max * k);
  const cot_svg = ds.map((x, i) => {
    const cx = tr + rong * i + rong / 2, x0 = cx - cot / 2, y0 = y(x.so_tien), day = C - d, r = Math.min(4, (day - y0) / 2);
    const hinh = x.so_tien > 0
      ? `<path d="M${x0},${day} V${y0 + r} Q${x0},${y0} ${x0 + r},${y0} H${x0 + cot - r} Q${x0 + cot},${y0} ${x0 + cot},${y0 + r} V${day} Z" fill="var(--chinh)"/>` : "";
    return `<g class="cot" data-i="${i}">${hinh}<rect x="${tr + rong * i}" y="${t}" width="${rong}" height="${C - t - d}" fill="transparent"/>
      <text x="${cx}" y="${C - 9}" text-anchor="middle" font-size="11" fill="#667085">${ten_thang(x.thang)}</text></g>`;
  }).join("");
  return `<div class="bd-thang"><svg viewBox="0 0 ${R} ${C}" role="img" aria-label="Doanh thu đã thu theo tháng, 12 tháng gần nhất">
    ${muc.map((v) => `<line x1="${tr}" x2="${R - p}" y1="${y(v)}" y2="${y(v)}" stroke="#dfd9cc"/>
      <text x="${tr - 6}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#667085">${v >= 1e6 ? so(v / 1e6, 1) + " tr" : so(v / 1e3) + " k"}</text>`).join("")}
    ${cot_svg}</svg><div class="goi-y-bd" hidden></div></div>`;
}

function gan_goi_y(el, ds) {
  const khung = el.querySelector(".bd-thang"), hop = khung.querySelector(".goi-y-bd");
  khung.querySelectorAll(".cot").forEach((g) => {
    g.onmouseenter = () => {
      const x = ds[Number(g.dataset.i)];
      hop.innerHTML = `<b>Tháng ${Number(x.thang.slice(5, 7))}/${x.thang.slice(0, 4)}</b><br>${tien(x.so_tien)}<br><small>${x.so_giao_dich} lần thanh toán</small>`;
      hop.hidden = false;
      const kh = khung.getBoundingClientRect(), b = g.getBoundingClientRect();
      hop.style.left = Math.min(kh.width - 150, Math.max(0, b.left - kh.left + b.width / 2 - 70)) + "px";
    };
    g.onmouseleave = () => { hop.hidden = true; };
  });
}

// ---------------------------------------------------------------- Tổng quan: thu nhập + gia hạn + chi phí AI
export async function ve_tong_quan(el) {
  const d = await goi("/quan-tri/tong-quan"), t = d.thu_nhap, g = d.gia_han, ai = d.ai;
  const chenh = t.thang_truoc ? (t.thang_nay - t.thang_truoc) / t.thang_truoc : null;
  el.innerHTML = `<h1>Tổng quan dịch vụ</h1>
    <p class="phu">Hôm nay ${ngay(d.hom_nay)}. Doanh thu chỉ tính tiền đã bấm <b>Đã nhận tiền</b>; yêu cầu còn chờ không được cộng.</p>
    ${t.cho_xac_nhan ? `<div class="bao canh"><b>${tien(t.cho_xac_nhan)}</b> đang chờ bạn kiểm tra tiền về. <a href="#/thanh-toan">Xem thanh toán →</a></div>` : ""}

    <h2>Thu nhập bán dịch vụ</h2>
    <div class="luoi kpi">
      <div class="the"><div class="so">${tien(t.mrr)}</div><div class="nhan">Doanh thu định kỳ mỗi tháng (từ ${t.so_khach_tra_phi} kho trả phí còn hạn)</div></div>
      <div class="the"><div class="so">${tien(t.thang_nay)}</div><div class="nhan">Đã thu tháng này${chenh == null ? "" : chenh > 1 ? ` · gấp ${so(1 + chenh, 1)} lần tháng trước` : ` · ${chenh >= 0 ? "▲" : "▼"} ${pt(Math.abs(chenh))} so với tháng trước`}</div></div>
      <div class="the"><div class="so">${tien(t.nam_nay)}</div><div class="nhan">Đã thu từ đầu năm</div></div>
      <div class="the"><div class="so">${tien(t.arpa)}</div><div class="nhan">Trung bình mỗi kho trả phí / tháng</div></div>
    </div>
    <div class="the" style="margin-top:.75rem"><h3>Đã thu theo tháng (12 tháng gần nhất)</h3>${bieu_do_thang(t.theo_thang)}
      <details><summary>Xem bảng số</summary><div class="cuon"><table><tr><th>Tháng</th><th class="so">Đã thu</th><th class="so">Số lần thanh toán</th></tr>
        ${t.theo_thang.map((x) => `<tr><td>${Number(x.thang.slice(5, 7))}/${x.thang.slice(0, 4)}</td><td class="so">${tien(x.so_tien)}</td><td class="so">${x.so_giao_dich}</td></tr>`).join("")}
      </table></div></details></div>
    <div class="the cuon" style="margin-top:.75rem;padding:.3rem .6rem"><table>
      <tr><th>Gói</th><th class="so">Kho còn hạn</th><th class="so">Doanh thu định kỳ / tháng</th><th class="so">Đã thu năm nay</th></tr>
      ${t.theo_goi.map((x) => `<tr><td>${e(x.ten)}</td><td class="so">${x.so_khach}</td><td class="so">${x.mrr ? tien(x.mrr) : "–"}</td><td class="so">${x.da_thu_nam ? tien(x.da_thu_nam) : "–"}</td></tr>`).join("")}
      <tr><td><b>Tổng</b></td><td></td><td class="so"><b>${tien(t.mrr)}</b></td><td class="so"><b>${tien(t.nam_nay)}</b></td></tr></table></div>

    <h2>Gia hạn và giữ chân khách</h2>
    <div class="luoi kpi">
      <div class="the"><div class="so" style="color:var(--cam)">${g.sap_het}</div><div class="nhan">Kho hết hạn trong 14 ngày tới (${g.da_nhac} đã được nhắc)</div></div>
      <div class="the"><div class="so" style="color:var(--do)">${g.het_han_30}</div><div class="nhan">Kho hết hạn trong 30 ngày qua, chưa trả lại</div></div>
      <div class="the"><div class="so">${g.ty_le_giu_chan == null ? "–" : pt(g.ty_le_giu_chan)}</div><div class="nhan">Giữ chân 90 ngày: ${g.gia_han_90_ngay} lần gia hạn / ${g.de_mat_90_ngay} kho để mất</div></div>
      <div class="the"><div class="so">${g.ty_le_chuyen_doi == null ? "–" : pt(g.ty_le_chuyen_doi)}</div><div class="nhan">Dùng thử ${d.ngay_dung_thu} ngày chuyển sang trả phí (${g.dung_thu_dang_chay} kho đang dùng thử)</div></div>
    </div>
    <p class="phu">Các lần thanh toán đã xác nhận: ${Object.entries(g.so_lan).map(([k, n]) => `${e(g.ten_loai[k])} <b>${n}</b>`).join(" · ")}.
      Danh sách từng kho và nút gia hạn tay ở màn hình <a href="#/khach">Khách & gia hạn</a>.</p>

    <h2>Chi phí AI tháng này</h2>
    <div class="luoi kpi">
      <div class="the"><div class="so">${so(ai.tong_luot_thang)}</div><div class="nhan">Lượt AI các kho đã dùng</div></div>
      <div class="the"><div class="so">${tien(ai.chi_phi_uoc_tinh)}</div><div class="nhan">Chi phí gọi AI ước tính (${so(ai.chi_phi_mot_luot)} đ/lượt)${t.mrr ? ` · ${pt(ai.chi_phi_uoc_tinh / t.mrr, 1)} doanh thu định kỳ` : ""}</div></div>
    </div>
    ${ai.theo_kho.some((x) => x.da_dung) ? `<div class="the cuon" style="margin-top:.75rem;padding:.3rem .6rem"><table><tr><th>Kho</th><th>Gói</th><th class="so">Đã dùng</th><th class="so">Hạn mức</th></tr>
      ${ai.theo_kho.filter((x) => x.da_dung).map((x) => `<tr><td>${e(x.ten)}</td><td>${e(x.ten_goi)}</td><td class="so">${so(x.da_dung)}</td><td class="so">${x.gioi_han == null ? "không giới hạn" : so(x.gioi_han)}</td></tr>`).join("")}</table></div>` : ""}
    <p class="phu">Ước tính theo giá gpt-4o-mini; số thật xem trên trang thanh toán của OpenAI. Gói Cơ bản không có AI; Nâng cao 300 lượt, dùng thử 100 lượt mỗi tháng.</p>`;
  gan_goi_y(el, t.theo_thang);
}

// ---------------------------------------------------------------- Dữ liệu kho & chủ hàng: lọc, sắp xếp, tải CSV
const COT = {
  kho: [
    ["ten_kho", "Kho", "chu", (r) => `<b>${e(r.ten_kho)}</b><br><small>${e(r.chu)} · ${e(r.nganh)}</small>`],
    ["ten_goi", "Gói", "chu", (r) => `${e(r.ten_goi)}<br>${nhan_tt(r.trang_thai)}`],
    ["con_ngay", "Hết hạn", "so", (r) => `${ngay(r.ngay_het_han)}<br><small>${r.con_ngay < 0 ? "quá " + -r.con_ngay : "còn " + r.con_ngay} ngày</small>`],
    ["so_chu_hang", "Chủ hàng gửi", "so", (r) => `${r.so_chu_hang}${r.toi_da_chu_hang ? ` / ${r.toi_da_chu_hang}` : ""}<br><small>${r.so_tk_chu_hang} có tài khoản</small>`],
    ["so_mat_hang", "Mặt hàng", "so", (r) => so(r.so_mat_hang)],
    ["so_lo", "Lô còn hàng", "so", (r) => `${so(r.so_lo)}${r.so_lo_sap_het_han ? `<br><small style="color:var(--cam)">${r.so_lo_sap_het_han} sắp hết hạn</small>` : ""}`],
    ["ngay_ghi_30", "Ghi số bán (30 ngày)", "so", (r) => `${muc_dung(r.ngay_ghi_30, r.so_mat_hang > 0)}<br><small>gần nhất ${ngay(r.ghi_cuoi)}</small>`],
    ["luot_ai", "Lượt AI tháng", "so", (r) => `${so(r.luot_ai)}${r.gioi_han_ai ? ` / ${so(r.gioi_han_ai)}` : r.gioi_han_ai === 0 ? "<br><small>không có AI</small>" : ""}`],
    ["da_tra", "Đã trả", "so", (r) => `${r.da_tra ? tien(r.da_tra) : "–"}<br><small>${r.so_lan_tra} lần</small>`],
  ],
  chu_hang: [
    ["ten", "Chủ hàng / sạp", "chu", (r) => `<b>${e(r.ten)}</b>${r.la_chu_kho ? ` <span class="nhan-mau m-xam">Chủ kho</span>` : ""}`],
    ["ten_kho", "Gửi ở kho", "chu", (r) => `${e(r.ten_kho)}<br><small>gói ${e(r.ten_goi)}</small>`],
    ["co_tai_khoan", "Tài khoản", "so", (r) => (r.la_chu_kho ? "<small>tài khoản quản lý kho</small>" : r.co_tai_khoan ? "Đã có" : `<small>chưa mời</small>`)],
    ["so_mat_hang", "Mặt hàng", "so", (r) => (r.dang_gui ? so(r.so_mat_hang) : `<small>đã rút hết hàng</small>`)],
    ["so_lo", "Lô còn hàng", "so", (r) => `${so(r.so_lo)}${r.so_lo_sap_het_han ? `<br><small style="color:var(--cam)">${r.so_lo_sap_het_han} sắp hết hạn</small>` : ""}`],
    ["ngay_ghi_30", "Ghi số bán (30 ngày)", "so", (r) => `${muc_dung(r.ngay_ghi_30, r.dang_gui)}<br><small>gần nhất ${ngay(r.ghi_cuoi)}</small>`],
    ["trang_thai", "Gói của kho", "chu", (r) => nhan_tt(r.trang_thai)],
  ],
};
const CSV = {
  kho: [["ten_kho", "Kho"], ["chu", "Người quản lý"], ["nganh", "Ngành"], ["ten_goi", "Gói"], ["trang_thai", "Trạng thái gói"], ["ngay_het_han", "Hết hạn"],
    ["so_chu_hang", "Chủ hàng đang gửi"], ["so_tk_chu_hang", "Chủ hàng có tài khoản"], ["so_mat_hang", "Mặt hàng"], ["so_lo", "Lô còn hàng"],
    ["so_lo_sap_het_han", "Lô hết hạn trong 7 ngày"], ["ngay_ghi_30", "Số ngày ghi số bán / 30"], ["ghi_cuoi", "Ghi gần nhất"], ["luot_ai", "Lượt AI tháng"], ["da_tra", "Đã trả (đ)"]],
  chu_hang: [["ten", "Chủ hàng"], ["ten_kho", "Kho"], ["ten_goi", "Gói của kho"], ["la_chu_kho", "Là chủ kho"], ["co_tai_khoan", "Có tài khoản"],
    ["so_mat_hang", "Mặt hàng"], ["so_lo", "Lô còn hàng"], ["so_lo_sap_het_han", "Lô hết hạn trong 7 ngày"], ["ngay_ghi_30", "Số ngày ghi số bán / 30"], ["ghi_cuoi", "Ghi gần nhất"]],
};
const loc = { xem: "kho", tim: "", goi: "", trang_thai: "", kho: "", dang_gui: false, an_chu_kho: true, sap: { kho: ["con_ngay", 1], chu_hang: ["ngay_ghi_30", 1] } };

function hang_loc(d) {
  const tim = loc.tim.trim().toLowerCase();
  let ds = d[loc.xem].filter((r) => (!loc.goi || r.goi === loc.goi) && (!loc.trang_thai || r.trang_thai === loc.trang_thai)
    && (!tim || [r.ten, r.ten_kho, r.chu, r.nganh].some((x) => String(x || "").toLowerCase().includes(tim))));
  if (loc.xem === "chu_hang") ds = ds.filter((r) => (!loc.kho || r.ma_kho === loc.kho) && (!loc.dang_gui || r.dang_gui) && (!loc.an_chu_kho || !r.la_chu_kho));
  const [khoa, chieu] = loc.sap[loc.xem];
  const gt = (r) => (typeof r[khoa] === "boolean" ? Number(r[khoa]) : r[khoa] ?? -Infinity);
  return ds.sort((a, b) => {
    const x = gt(a), y = gt(b);
    return (typeof x === "string" || typeof y === "string" ? String(x).localeCompare(String(y), "vi") : x - y) * chieu;
  });
}

function tai_csv(ds) {
  const cot = CSV[loc.xem], o = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const noi = "﻿" + [cot.map((c) => o(c[1])).join(","), ...ds.map((r) => cot.map((c) => o(typeof r[c[0]] === "boolean" ? (r[c[0]] ? "có" : "không") : r[c[0]])).join(","))].join("\r\n");
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([noi], { type: "text/csv;charset=utf-8" })),
    download: `smartstock-${loc.xem === "kho" ? "kho" : "chu-hang"}.csv` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export async function ve_du_lieu(el) {
  const d = await goi("/quan-tri/du-lieu");
  const goi_co = [...new Map(d.kho.map((r) => [r.goi, r.ten_goi])).entries()];
  const ve = () => {
    const ds = hang_loc(d), cot = COT[loc.xem], [khoa, chieu] = loc.sap[loc.xem];
    const tong_mh = ds.reduce((s, r) => s + (r.so_mat_hang || 0), 0), it_dung = ds.filter((r) => (loc.xem === "kho" ? r.so_mat_hang > 0 : r.dang_gui) && r.ngay_ghi_30 < 8).length;
    el.innerHTML = `<h1>Dữ liệu kho & chủ hàng</h1>
      <p class="phu">Hôm nay ${ngay(d.hom_nay)}. Mỗi người quản lý kho là một khách trả tiền; mỗi chủ hàng (sạp) là người gửi hàng trong kho đó. Bấm tên cột để sắp xếp.</p>
      <div class="the-tab" role="tablist">
        <button role="tab" data-xem="kho" aria-selected="${loc.xem === "kho"}" class="${loc.xem === "kho" ? "chon" : ""}">Theo kho (quản lý kho) · ${d.kho.length}</button>
        <button role="tab" data-xem="chu_hang" aria-selected="${loc.xem === "chu_hang"}" class="${loc.xem === "chu_hang" ? "chon" : ""}">Theo chủ hàng (sạp) · ${d.chu_hang.filter((r) => !r.la_chu_kho).length}</button></div>
      <div class="thanh-loc">
        <label class="o">Tìm<input type="search" data-loc="tim" value="${e(loc.tim)}" placeholder="Tên kho, chủ hàng, người quản lý…"></label>
        <label class="o">Gói<select data-loc="goi"><option value="">Tất cả</option>${goi_co.map(([m, t]) => `<option value="${e(m)}" ${loc.goi === m ? "selected" : ""}>${e(t)}</option>`).join("")}</select></label>
        <label class="o">Hạn gói<select data-loc="trang_thai"><option value="">Tất cả</option>${Object.entries(TT_GOI).map(([m, [, t]]) => `<option value="${m}" ${loc.trang_thai === m ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        ${loc.xem === "chu_hang" ? `<label class="o">Kho<select data-loc="kho"><option value="">Tất cả kho</option>${d.kho.map((k) => `<option value="${e(k.ma_kho)}" ${loc.kho === k.ma_kho ? "selected" : ""}>${e(k.ten_kho)}</option>`).join("")}</select></label>
          <label class="hop-chon"><input type="checkbox" data-loc="dang_gui" ${loc.dang_gui ? "checked" : ""}> Chỉ chủ hàng đang gửi</label>
          <label class="hop-chon"><input type="checkbox" data-loc="an_chu_kho" ${loc.an_chu_kho ? "checked" : ""}> Ẩn phần hàng của chủ kho</label>` : ""}
      </div>
      <p class="phu">Đang hiện <b>${ds.length}</b> dòng · ${so(tong_mh)} mặt hàng${it_dung ? ` · <span style="color:var(--do)">${it_dung} ${loc.xem === "kho" ? "kho" : "chủ hàng"} ghi số bán dưới 8/30 ngày</span>` : ""}
        <button class="nut phu2 nho" data-csv style="margin-left:.5rem">Tải CSV</button></p>
      <div class="the cuon" style="padding:.3rem .6rem"><table class="bang-sap">
        <tr>${cot.map(([k, t, kieu]) => `<th class="${kieu === "so" ? "so" : ""}" aria-sort="${k === khoa ? (chieu > 0 ? "ascending" : "descending") : "none"}">
          <button data-sap="${k}">${t}<span aria-hidden="true">${k === khoa ? (chieu > 0 ? " ▲" : " ▼") : " ↕"}</span></button></th>`).join("")}
          ${loc.xem === "kho" ? "<th></th>" : ""}</tr>
        ${ds.map((r) => `<tr>${cot.map(([, , kieu, ve_o]) => `<td class="${kieu === "so" ? "so" : ""}">${ve_o(r)}</td>`).join("")}
          ${loc.xem === "kho" ? `<td><button class="nut phu2 nho" data-xem-ch="${e(r.ma_kho)}">Chủ hàng →</button></td>` : ""}</tr>`).join("")
          || `<tr><td colspan="${cot.length + 1}" class="phu">Không có dòng nào khớp bộ lọc.</td></tr>`}
      </table></div>
      <div class="bao tin" style="margin-top:1rem"><b>Quyền riêng tư:</b> màn hình này chỉ có số đếm (chủ hàng, mặt hàng, lô), số ngày có ghi số bán và tiền dịch vụ đã trả.
        Số lượng bán, giá vốn, giá bán và giá trị tồn của khách là dữ liệu kinh doanh nhạy cảm: admin không xem được.
        <br><b>Đọc cột "Ghi số bán":</b> ghi đều (từ 20/30 ngày) thì khuyến nghị đáng tin; ghi thưa hoặc gần như bỏ là kho có nguy cơ không gia hạn, nên gọi hỗ trợ sớm.</div>`;
    el.querySelectorAll("[data-xem]").forEach((b) => (b.onclick = () => { loc.xem = b.dataset.xem; ve(); }));
    el.querySelectorAll("[data-sap]").forEach((b) => (b.onclick = () => {
      const [k, c] = loc.sap[loc.xem];
      loc.sap[loc.xem] = [b.dataset.sap, k === b.dataset.sap ? -c : 1];
      ve();
    }));
    el.querySelectorAll("[data-loc]").forEach((o) => (o.oninput = () => {
      loc[o.dataset.loc] = o.type === "checkbox" ? o.checked : o.value;
      ve();
      if (o.type === "search") {                                     // gõ tới đâu lọc tới đó, giữ con trỏ trong ô tìm
        const moi = el.querySelector('[data-loc="tim"]');
        moi.focus(); moi.setSelectionRange(moi.value.length, moi.value.length);
      }
    }));
    el.querySelectorAll("[data-xem-ch]").forEach((b) => (b.onclick = () => { loc.xem = "chu_hang"; loc.kho = b.dataset.xemCh; ve(); }));
    el.querySelector("[data-csv]").onclick = () => tai_csv(ds);
  };
  ve();
}
