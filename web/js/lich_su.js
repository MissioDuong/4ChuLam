// LỊCH SỬ GIAO DỊCH (nhật ký chỉ ghi thêm, không sửa, không xoá): ai làm gì, lúc mấy giờ, với hàng của ai.
//   Người quản lý kho: cả kho · Chủ hàng: chỉ dòng dính tới hàng của mình · Admin: mọi kho, lọc theo kho.
import { tt, goi, e, so, ngay, nhan_nguon, NGUON } from "./nen_tang.js";

const loc = { tu: "", den: "", nhom: "", ma_kho: "", tim: "", nguoi: "", vai_tro: "" };

/** Admin mở lịch sử của một kho (từ màn hình Tài khoản & phê duyệt). */
export function loc_kho(ma_kho) { loc.ma_kho = ma_kho; loc.nguoi = ""; loc.vai_tro = ""; }

function tai_csv(ds) {
  const o = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const cot = [["luc", "Thời gian"], ["ten_kho", "Kho"], ["ten_nguoi", "Người làm"], ["ten_vai", "Vai trò"], ["ten_hanh_dong", "Việc"],
    ["mo_ta", "Chi tiết"], ["ten_mat_hang", "Mặt hàng"], ["so_luong", "Số lượng"]];
  const noi = "﻿" + [cot.map((c) => o(c[1])).join(","), ...ds.map((r) => cot.map((c) => o(r[c[0]])).join(","))].join("\r\n");
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([noi], { type: "text/csv;charset=utf-8" })), download: "banh-keo-cho-lich-su.csv" });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export async function ve(el) {
  const admin = tt.toi.vai_tro === "quan_tri", chu_hang = tt.toi.vai_tro === "chu_hang";
  if (!loc.tu) loc.tu = new Date(Date.parse(tt.toi.hom_nay) - 6 * 864e5).toISOString().slice(0, 10);
  if (!loc.den) loc.den = tt.toi.hom_nay;
  const q = new URLSearchParams(Object.entries({ tu: loc.tu, den: loc.den, nhom: loc.nhom, ma_kho: admin ? loc.ma_kho : "", vai_tro: loc.vai_tro }).filter(([, v]) => v));
  const [d, ds_kho] = await Promise.all([goi("/lich-su?" + q), admin ? goi("/quan-tri/thong-bao/da-gui").then((x) => x.kho) : Promise.resolve([])]);
  const ve_bang = () => {
    const tim = loc.tim.trim().toLowerCase();
    const nguoi_co = [...new Set(d.dong.map((r) => r.ten_nguoi).filter(Boolean))];
    const ds = d.dong.filter((r) => (!loc.nguoi || r.ten_nguoi === loc.nguoi) && (!tim || [r.mo_ta, r.ten_mat_hang, r.ten_nguoi].some((x) => String(x || "").toLowerCase().includes(tim))));
    el.querySelector("#bang_ls").innerHTML = `<p class="phu">Đang hiện <b>${ds.length}</b> / ${d.tong} dòng${d.tong > d.dong.length ? ` (chỉ tải ${d.dong.length} dòng mới nhất, hãy thu hẹp ngày)` : ""}
        <button class="nut phu2 nho" id="csv_ls" style="margin-left:.5rem">Tải CSV</button></p>
      <div class="the cuon" style="padding:.3rem .6rem"><table class="bang-sap"><tr><th>Thời gian</th>${admin ? "<th>Kho</th>" : ""}<th>Người làm</th><th>Việc</th><th>Chi tiết</th></tr>
        ${ds.map((r) => `<tr class="vien-ng ng-${e(r.vai_tro)}"><td style="white-space:nowrap"><b>${e(r.luc.slice(11, 16))}</b><br><small>${ngay(r.luc)}</small></td>${admin ? `<td>${e(r.ten_kho || "–")}</td>` : ""}
          <td>${e(r.ten_nguoi || "–")}<br>${nhan_nguon(r.vai_tro)}</td><td><span class="nhan-mau nk-${e(r.nhom)}">${e(r.ten_hanh_dong)}</span></td>
          <td>${e(r.mo_ta)}${r.chi_tiet?.ton_truoc != null && r.hanh_dong === "xuat_ban" ? `<br><small>Sổ trước khi ghi: ${so(r.chi_tiet.ton_truoc)}</small>` : ""}
            ${chu_hang && r.hanh_dong === "gui_duyet" ? `<br><a href="#/hang-cua-toi">Trả lời đề xuất ở Hàng của tôi →</a>` : ""}</td></tr>`).join("")
          || `<tr><td colspan="${admin ? 5 : 4}" class="phu">Không có giao dịch nào trong khoảng này.</td></tr>`}</table></div>`;
    el.querySelector("#csv_ls").onclick = () => tai_csv(ds);
    const chon = el.querySelector('[data-loc="nguoi"]');
    if (chon && chon.options.length - 1 !== nguoi_co.length) chon.innerHTML = `<option value="">Mọi người</option>${nguoi_co.map((n) => `<option ${loc.nguoi === n ? "selected" : ""}>${e(n)}</option>`).join("")}`;
  };
  el.innerHTML = `<h1>${chu_hang ? "Lịch sử hàng của tôi" : "Lịch sử giao dịch"}</h1>
    <p class="phu">${chu_hang ? "Mọi lần hàng của bạn được nhập, xuất, kiểm kho hay đặt thêm: ai làm, lúc mấy giờ." : "Mọi thao tác ghi dữ liệu: ai làm, lúc mấy giờ, với hàng của ai."}
      Nhật ký <b>chỉ ghi thêm</b>: không ai sửa hay xoá được một dòng đã ghi, kể cả admin.</p>
    <div class="thanh-loc">
      <label class="o">Từ ngày<input type="date" data-tai="tu" value="${e(loc.tu)}"></label>
      <label class="o">Đến ngày<input type="date" data-tai="den" value="${e(loc.den)}"></label>
      <label class="o">Loại việc<select data-tai="nhom"><option value="">Tất cả</option>${Object.entries(d.nhom).map(([m, t]) => `<option value="${m}" ${loc.nhom === m ? "selected" : ""}>${e(t)}</option>`).join("")}</select></label>
      ${admin ? `<label class="o">Kho<select data-tai="ma_kho"><option value="">Mọi kho</option>${ds_kho.map((k) => `<option value="${e(k.ma_kho)}" ${loc.ma_kho === k.ma_kho ? "selected" : ""}>${e(k.ten)}</option>`).join("")}</select></label>` : ""}
      <label class="o">Người làm<select data-loc="nguoi"><option value="">Mọi người</option></select></label>
      <label class="o">Tìm<input type="search" data-loc="tim" value="${e(loc.tim)}" placeholder="Mặt hàng, nội dung…"></label>
    </div>
    <div class="hang-nut" role="group" aria-label="Lọc theo người làm">${["", ...Object.keys(NGUON)].map((n) =>
      `<button class="nut phu2 nho ${loc.vai_tro === n ? "chon" : ""}" data-vai="${n}">${n ? `<span class="cham ng-${n}"></span>${NGUON[n]} · ${d.dem_vai[n] ?? 0}` : "Mọi vai trò"}</button>`).join("")}</div>
    <div id="bang_ls"></div>`;
  el.querySelectorAll("[data-vai]").forEach((b) => (b.onclick = () => { loc.vai_tro = b.dataset.vai; ve(el); }));
  el.querySelectorAll("[data-tai]").forEach((o) => (o.onchange = () => { loc[o.dataset.tai] = o.value; ve(el); }));
  el.querySelectorAll("[data-loc]").forEach((o) => (o.oninput = () => { loc[o.dataset.loc] = o.value; ve_bang(); }));
  ve_bang();
}
