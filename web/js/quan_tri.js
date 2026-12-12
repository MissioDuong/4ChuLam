// MÀN HÌNH ADMIN (bên bán dịch vụ Bánh Kẹo Chợ):
//   ve_tong_quan  thu nhập bán dịch vụ (doanh thu định kỳ, đã thu theo tháng, theo gói), gia hạn, chi phí AI
//   ve_du_lieu    dữ liệu từng kho (người quản lý kho) và từng chủ hàng (sạp): lọc, sắp xếp theo cột, tải CSV
//   ve_kiem_tra   kiểm tra cuối ngày: điểm bất thường trong kho / hệ thống (luật tìm, AI tóm tắt) + báo cáo doanh số ngày (số lượng)
//   ve_tai_khoan_kh  tài khoản bên mua: thông tin đăng ký, phê duyệt / từ chối / khoá / mở khoá, các tài khoản trong kho
//   ve_thong_bao_qt  gửi thông báo cho mọi kho hoặc một kho, xem lại thông báo đã gửi
// Tổng quan và Dữ liệu chỉ có tiền dịch vụ, ĐẾM và MỨC HOẠT ĐỘNG; báo cáo doanh số ngày có số lượng xuất / bán, không có tiền hàng.
import { goi, e, so, tien, pt, ngay, thu, bao, tt } from "./nen_tang.js";
import { loc_kho } from "./lich_su.js";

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
      <div class="the"><div class="so">${tien(ai.chi_phi_uoc_tinh)}</div><div class="nhan">Chi phí gọi AI ước tính (${ai.tong_token_thang ? `${so(ai.tong_token_thang)} token × ${so(ai.chi_phi_trieu_token)} đ / triệu token` : `${so(ai.chi_phi_mot_luot)} đ/lượt`})${t.mrr ? ` · ${pt(ai.chi_phi_uoc_tinh / t.mrr, 1)} doanh thu định kỳ` : ""}</div></div>
    </div>
    ${ai.theo_kho.some((x) => x.da_dung) ? `<div class="the cuon" style="margin-top:.75rem;padding:.3rem .6rem"><table><tr><th>Kho</th><th>Gói</th><th class="so">Đã dùng</th><th class="so">Hạn mức</th></tr>
      ${ai.theo_kho.filter((x) => x.da_dung).map((x) => `<tr><td>${e(x.ten)}</td><td>${e(x.ten_goi)}</td><td class="so">${so(x.da_dung)}</td><td class="so">${x.gioi_han == null ? "không giới hạn" : so(x.gioi_han)}</td></tr>`).join("")}</table></div>` : ""}
    <p class="phu">Ước tính theo giá gpt-4o-mini; số thật xem trên trang thanh toán của OpenAI. Hạn mức mỗi tháng của từng kho theo gói của kho đó (cột Hạn mức); gói không có AI thì không tính.</p>`;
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
    download: `banh-keo-cho-${loc.xem === "kho" ? "kho" : "chu-hang"}.csv` });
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
        Giá vốn, giá bán và giá trị tồn của khách là dữ liệu kinh doanh nhạy cảm: admin không xem được. Số lượng xuất / nhập từng lần chỉ có ở Lịch sử giao dịch và báo cáo ngày, dùng để kiểm tra.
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

// ---------------------------------------------------------------- Kiểm tra cuối ngày
const MAU_MUC = { nghiem_trong: "m-do", canh_bao: "m-cam", luu_y: "m-xam" };
let muc_loc = "";

/** Ô "Báo kho" của một điểm: việc của admin · đã nhắc hôm nay · đã tự báo (+ nút Nhắc lại). */
function o_bao_kho(p) {
  if (!p.ma) return `<small class="phu">Bản kiểm tra cũ: chạy lại để nhắc được</small>`;
  if (p.chi_admin) return `<small class="phu">Việc của admin, không gửi kho</small>`;
  if (p.nhac && p.nhac.slice(0, 10) === tt.toi.hom_nay) return `<small>✓ Đã nhắc lúc ${e(p.nhac.slice(11, 16))}${p.nhac_chu_sap ? " (kèm chủ sạp)" : ""}</small>`;
  const tu_dong = p.bao_tu_dong ? `Đã báo tự động ${e(p.bao_tu_dong.slice(11, 16))}${p.bao_chu_sap ? " · cả chủ sạp" : ""}` : "Chưa báo riêng";
  return `<small class="phu">${tu_dong}</small>${p.ma ? `<br><button class="nut phu2 nho" data-nhac="${e(p.ma)}">Nhắc lại</button>` : ""}`;
}

export async function ve_kiem_tra(el) {
  const d = await goi("/quan-tri/kiem-tra"), b = d.gan_nhat;
  const ds = b ? b.phat_hien.filter((p) => !muc_loc || p.muc === muc_loc) : [];
  el.innerHTML = `<h1>Kiểm tra cuối ngày</h1>
    <p class="phu">Mỗi ngày lúc ${d.gio_tu_dong}h app tự rà soát dữ liệu mọi kho và hệ thống, tìm chỗ bất thường hoặc phi logic (bán khi sổ đã hết hàng, lô quá hạn còn trong sổ,
      kiểm kho hụt nhiều, số bán tăng vọt, ghi số ban đêm, kho ngừng ghi, thanh toán lệch giá gói…). Luật trong code tìm từng điểm; AI chỉ viết đoạn tóm tắt.</p>
    <div class="hang-nut"><button class="nut" id="chay_kt">Chạy kiểm tra ngay</button>${b ? `<span class="phu">Lần gần nhất: ${e(b.luc.slice(11, 16))} ngày ${ngay(b.ngay)} · ${e(b.nguoi_chay)}</span>` : ""}</div>
    ${b ? `<div class="luoi kpi" style="margin-top:.75rem">${Object.entries(d.muc).map(([m, t]) => `<button class="the o-muc ${muc_loc === m ? "chon" : ""}" data-muc="${m}">
        <div class="so" style="color:var(--${m === "nghiem_trong" ? "do" : m === "canh_bao" ? "cam" : "xam"})">${b.dem[m]}</div><div class="nhan">${e(t)}</div></button>`).join("")}</div>
      <div class="the ban-tin" style="margin-top:.75rem"><h3>Tóm tắt ${b.nguon === "ai" ? "(AI viết từ danh sách bên dưới)" : "(câu mẫu)"}</h3><div class="van-ban">${e(b.tom_tat)}</div></div>
      <h2>Điểm cần xem${muc_loc ? ` · ${e(d.muc[muc_loc])} <button class="nut phu2 nho" id="bo_loc">Xem tất cả</button>` : ""}</h2>
      ${ds.length ? `<div class="the cuon" style="padding:.3rem .6rem"><table class="bang-sap bang-kt"><tr><th>Mức</th><th>Kho</th><th>Chuyện gì</th><th>Nên làm</th><th>Báo kho</th></tr>
        ${ds.map((p) => `<tr><td><span class="nhan-mau ${MAU_MUC[p.muc]}">${e(p.ten_muc)}</span></td><td>${e(p.ten_kho)}</td><td>${e(p.mo_ta)}</td><td><small>${e(p.goi_y)}</small></td>
          <td class="bao-kho">${o_bao_kho(p)}</td></tr>`).join("")}
      </table></div>
      <p class="phu">Cột <b>Báo kho</b>: khi chạy kiểm tra, app tự gửi cho mỗi kho một thông báo gộp (tối đa 8 điểm) và báo chủ sạp điểm về hàng của họ.
        Bấm <b>Nhắc lại</b> để gửi riêng một điểm quan trọng (kho mở thông báo là tới đúng màn hình cần sửa); mỗi điểm nhắc được một lần mỗi ngày.</p>` : `<div class="bao tin">Không có điểm nào${muc_loc ? " ở mức này" : ""}.</div>`}
      <h2>Báo cáo doanh số ngày (số lượng xuất / bán)</h2>
      <div class="the cuon" style="padding:.3rem .6rem"><table><tr><th>Kho</th><th class="so">Hôm qua</th><th class="so">So với TB 28 ngày</th><th class="so">Hôm nay (tới lúc chạy)</th><th>Bán chạy hôm qua</th></tr>
        ${b.bao_cao.map((r) => `<tr><td><b>${e(r.ten_kho)}</b><br><small>${r.ghi_hom_qua}/${r.so_mat_hang} mặt hàng có ghi</small></td><td class="so">${so(r.hom_qua)}</td>
          <td class="so">${r.so_voi_tb == null ? "–" : `${r.so_voi_tb >= 0 ? "▲" : "▼"} ${pt(Math.abs(r.so_voi_tb))}`}</td><td class="so">${so(r.hom_nay)}</td><td>${e(r.ban_chay.join(", ") || "–")}</td></tr>`).join("")
          || `<tr><td colspan="5" class="phu">Chưa có kho nào có mặt hàng.</td></tr>`}</table></div>
      <p class="phu">Chỉ có số lượng, không có giá vốn, giá bán hay tiền hàng của khách. Chi tiết từng thao tác ở màn hình <a href="#/lich-su">Lịch sử giao dịch</a>.</p>
      ${d.lich_su.length > 1 ? `<details><summary>Các ngày trước</summary><table><tr><th>Ngày</th><th class="so">Nghiêm trọng</th><th class="so">Cảnh báo</th><th class="so">Lưu ý</th></tr>
        ${d.lich_su.map((x) => `<tr><td>${ngay(x.ngay)}</td><td class="so">${x.dem.nghiem_trong}</td><td class="so">${x.dem.canh_bao}</td><td class="so">${x.dem.luu_y}</td></tr>`).join("")}</table></details>` : ""}`
      : `<div class="bao tin" style="margin-top:.75rem">Chưa có lần kiểm tra nào. Bấm <b>Chạy kiểm tra ngay</b> để xem.</div>`}`;
  el.querySelector("#chay_kt").onclick = async (ev) => {
    ev.target.disabled = true; ev.target.textContent = "Đang kiểm tra…";
    if (await thu(() => goi("/quan-tri/kiem-tra/chay", { method: "POST" }), "Đã kiểm tra xong")) window.dispatchEvent(new HashChangeEvent("hashchange"));
    else { ev.target.disabled = false; ev.target.textContent = "Chạy kiểm tra ngay"; }
  };
  el.querySelectorAll("[data-muc]").forEach((o) => (o.onclick = () => { muc_loc = muc_loc === o.dataset.muc ? "" : o.dataset.muc; ve_kiem_tra(el); }));
  el.querySelectorAll("[data-nhac]").forEach((n) => (n.onclick = async () => {
    n.disabled = true;
    const r = await thu(() => goi("/quan-tri/kiem-tra/nhac", { method: "POST", body: { ngay: b.ngay, ma: n.dataset.nhac } }));
    if (r) { bao(r.nhac_chu_sap ? "Đã nhắc kho và chủ sạp liên quan" : "Đã nhắc kho"); ve_kiem_tra(el); } else n.disabled = false;
  }));
  el.querySelector("#bo_loc")?.addEventListener("click", () => { muc_loc = ""; ve_kiem_tra(el); });
}

// ---------------------------------------------------------------- Tài khoản bên mua & phê duyệt
const MAU_DUYET = { cho_duyet: "m-cam", da_duyet: "m-xanh", tu_choi: "m-do", khoa: "m-do" };
const TEN_VAI_TK = { chu_kho: "Quản lý kho", chu_hang: "Chủ hàng" };
let loc_duyet = "";

export async function ve_tai_khoan_kh(el) {
  const d = await goi("/quan-tri/tai-khoan");
  const dem = Object.fromEntries(Object.keys(d.ten_trang_thai).map((t) => [t, d.kho.filter((k) => k.trang_thai_duyet === t).length]));
  const ds = d.kho.filter((k) => !loc_duyet || k.trang_thai_duyet === loc_duyet);
  const gio = (s) => (s ? `${s.slice(11, 16)} ${ngay(s)}` : "chưa đăng nhập");
  el.innerHTML = `<h1>Tài khoản & phê duyệt</h1>
    <p class="phu">Mỗi kho là một bên mua dịch vụ. Kho tự đăng ký phải được duyệt mới dùng được; dùng thử ${30} ngày tính từ ngày duyệt. Mật khẩu không bao giờ hiện ở đây.</p>
    <div class="the-tab">${[["", `Tất cả · ${d.kho.length}`], ...Object.entries(d.ten_trang_thai).map(([t, ten]) => [t, `${ten} · ${dem[t]}`])].map(([t, ten]) =>
      `<button data-loc-duyet="${t}" class="${loc_duyet === t ? "chon" : ""}">${e(ten)}</button>`).join("")}</div>
    ${ds.map((k) => `<div class="the tk-kh" data-kho="${e(k.ma_kho)}" style="margin-bottom:.75rem">
      <div class="dau-the"><div><h3>${e(k.ten_kho)}</h3><small>${e(k.nganh)} · gói ${e(k.ten_goi)}, hết hạn ${ngay(k.ngay_het_han)}</small></div>
        <span class="nhan-mau ${MAU_DUYET[k.trang_thai_duyet]}">${e(k.ten_trang_thai)}</span></div>
      <table class="tt-tk"><tr><td>Người đăng ký</td><td><b>${e(k.chu)}</b> · ${e(k.dinh_danh || "–")}</td></tr>
        <tr><td>SĐT liên hệ</td><td>${e(k.sdt_lien_he || "–")}</td></tr><tr><td>Địa chỉ kho</td><td>${e(k.dia_chi || "–")}</td></tr>
        <tr><td>Chủ hàng dự kiến</td><td>${k.so_chu_hang_du_kien ?? "–"}</td></tr>
        <tr><td>Đăng ký</td><td>${ngay(k.ngay_dang_ky)}${k.cho_ngay != null ? ` · <b style="color:var(--cam)">chờ ${k.cho_ngay} ngày</b>` : ""}${k.ngay_duyet ? ` · duyệt ${ngay(k.ngay_duyet)}` : ""}</td></tr>
        <tr><td>Đăng nhập gần nhất</td><td>${gio(k.lan_dang_nhap_cuoi)}</td></tr>
        ${k.ly_do ? `<tr><td>Lý do</td><td>${e(k.ly_do)}</td></tr>` : ""}</table>
      <details><summary>${k.tai_khoan.length} tài khoản trong kho</summary><div class="cuon"><table><tr><th>Tên</th><th>Vai trò</th><th>Đăng nhập bằng</th><th>Đăng nhập gần nhất</th></tr>
        ${k.tai_khoan.map((t) => `<tr><td>${e(t.ten)}${t.demo ? ' <span class="nhan-mau m-xam">mẫu</span>' : ""}${t.dang_bi_khoa_mat_khau ? ' <span class="nhan-mau m-cam">sai mật khẩu nhiều lần</span>' : ""}</td>
          <td>${e(TEN_VAI_TK[t.vai_tro] || t.vai_tro)}${t.ten_chu_hang && t.vai_tro === "chu_hang" ? `<br><small>${e(t.ten_chu_hang)}</small>` : ""}</td><td>${e(t.dinh_danh || "–")}</td><td>${gio(t.lan_dang_nhap_cuoi)}</td></tr>`).join("")}</table></div></details>
      <div class="hang-nut" style="margin-top:.6rem">${{
        cho_duyet: `<button class="nut nho" data-viec="duyet">Duyệt</button><button class="nut nguy nho" data-viec="tu-choi">Từ chối</button>`,
        tu_choi: `<button class="nut nho" data-viec="duyet">Duyệt lại</button>`,
        da_duyet: `<button class="nut nguy nho" data-viec="khoa">Khoá tài khoản</button>`,
        khoa: `<button class="nut nho" data-viec="mo-khoa">Mở khoá</button>` }[k.trang_thai_duyet]}
        <a class="nut phu2 nho" href="#/lich-su" data-ls="${e(k.ma_kho)}">Lịch sử giao dịch</a></div></div>`).join("") || `<div class="the phu">Không có tài khoản nào.</div>`}`;
  el.querySelectorAll("[data-loc-duyet]").forEach((b) => (b.onclick = () => { loc_duyet = b.dataset.locDuyet; ve_tai_khoan_kh(el); }));
  el.querySelectorAll("[data-ls]").forEach((a) => (a.onclick = () => loc_kho(a.dataset.ls)));
  el.querySelectorAll("[data-viec]").forEach((b) => (b.onclick = async () => {
    const the = b.closest("[data-kho]"), k = d.kho.find((x) => x.ma_kho === the.dataset.kho), viec = b.dataset.viec;
    let ly_do = "";
    if (viec === "tu-choi" || viec === "khoa") {
      ly_do = window.prompt(viec === "khoa" ? `Lý do khoá ${k.ten_kho} (khách sẽ thấy):` : `Lý do từ chối ${k.ten_kho} (khách sẽ thấy):`, "");
      if (ly_do === null) return;
    } else if (!window.confirm(viec === "duyet" ? `Duyệt ${k.ten_kho}? Khách được dùng ngay, dùng thử tính từ hôm nay.` : `Mở khoá ${k.ten_kho}?`)) return;
    if (await thu(() => goi(`/quan-tri/tai-khoan/${k.ma_kho}/${viec}`, { method: "POST", body: { ly_do } }), "Đã cập nhật và báo cho khách")) {
      window.dispatchEvent(new HashChangeEvent("hashchange"));                 // vẽ lại cả trang để chuông và số trên menu cập nhật
    }
  }));
}

// ---------------------------------------------------------------- Gửi thông báo
export async function ve_thong_bao_qt(el) {
  const d = await goi("/quan-tri/thong-bao/da-gui");
  el.innerHTML = `<h1>Gửi thông báo</h1>
    <p class="phu">Thông báo hiện ở chuông 🔔 của người quản lý kho (chưa gửi email / Zalo). Thông báo về khách mới, thanh toán, kiểm tra cuối ngày và báo cáo doanh số tới chuông của bạn tự động.</p>
    <div class="the"><form class="bieu-mau" id="f_tb" style="grid-template-columns:1fr">
      <label class="o">Gửi tới<select name="doi_tuong"><option value="tat_ca">Tất cả kho</option>${d.kho.map((k) => `<option value="${e(k.ma_kho)}">${e(k.ten)}</option>`).join("")}</select></label>
      <label class="o">Tiêu đề<input name="tieu_de" maxlength="150" required placeholder="Ví dụ: Lịch bảo trì tối thứ Bảy"></label>
      <label class="o">Nội dung<textarea name="noi_dung" rows="4" maxlength="2000" required></textarea></label>
      <div><button class="nut">Gửi thông báo</button></div></form></div>
    <h2>Đã gửi (${d.thong_bao.length})</h2>
    ${d.thong_bao.length ? `<div class="the cuon" style="padding:.3rem .6rem"><table><tr><th>Lúc</th><th>Gửi tới</th><th>Tiêu đề</th><th class="so">Đã đọc</th></tr>
      ${d.thong_bao.map((x) => `<tr><td style="white-space:nowrap">${e(x.luc.slice(11, 16))} ${ngay(x.luc)}</td><td>${e(x.gui_toi)}</td><td><b>${e(x.tieu_de)}</b><br><small>${e(x.noi_dung)}</small></td>
        <td class="so">${x.so_da_doc}</td></tr>`).join("")}</table></div>` : `<div class="the phu">Chưa gửi thông báo nào.</div>`}`;
  const f = el.querySelector("#f_tb");
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const body = { doi_tuong: f.doi_tuong.value, tieu_de: f.tieu_de.value, noi_dung: f.noi_dung.value };
    if (await thu(() => goi("/quan-tri/thong-bao", { method: "POST", body }))) { bao("Đã gửi thông báo"); ve_thong_bao_qt(el); }
  };
}
