// TRANG CHI TIẾT một mặt hàng (#/mat-hang/<mã>): 3 câu trả lời, rủi ro nói bằng lời, chọn "mức yên tâm" (CSL what-if),
// biểu đồ, và mục "Xem chi tiết" (công thức với số thật, bảng sai số dự báo, số ngày hàng về, lô hàng).
// Là trang riêng (không phải ngăn kéo) để đọc thoải mái trên màn hình rộng và gửi được liên kết.
import { goi, e, so, tien, pt, ngay, thu, the_ba_cau, co, tt, o_muc_ai, lam_moi_muc_ai } from "./nen_tang.js";
import { bieu_do_ban, bieu_do_ton } from "./bieu_do.js";
import { nut_xu_ly, gan_xu_ly } from "./xu_ly.js";

const NGUON_LT = {
  mac_dinh: () => "Chưa có lần giao nào được ghi: đang dùng số bạn nhập cho nhà cung cấp.",
  co_ve_mac_dinh: (n) => `Mới có ${n} lần giao (dưới 5): trung bình được trộn với số bạn nhập; độ dao động vẫn dùng số bạn nhập vì ${n} lần là quá ít để tin.`,
  so_do: (n) => `Đo từ ${n} lần giao thực tế đã ghi.`,
};
const KHOANG = [[60, "60 ngày"], [365, "1 năm"], [0, "Tất cả"]];   // 0 = cả sổ bán máy chủ gửi về
const TEN_RANG_BUOC = { eoq: "lượng đặt tối ưu chi phí (EOQ)", han_dung: "trần hạn dùng", ngan_sach: "trần ngân sách" };

function cong_thuc(k, tp) {
  const dong = [
    `Số ngày hàng về (đặt cuối ngày, về đầu ngày)  : ${(k.phan_bo_lt || []).filter(([, x]) => x >= 0.005).map(([n, x]) => `${n} ngày ${pt(x)}`).join(" · ")}`,
    `Nhu cầu cần phủ tới khi hàng về (μ_L)        = ${so(k.mu_L, 1)}`,
    `Độ dao động của phần đó (σ_L)               = ${so(k.sigma_L, 1)}`,
    `Mức báo đặt hàng  ROP: chỉ ${pt(1 - k.csl)} khả năng nhu cầu vượt mức này = ${so(k.rop, 1)}`,
    `Hàng dự phòng  SS = ROP − μ_L                = ${so(k.ss, 1)}`,
    `Hàng khả dụng = tồn ${so(k.ton_kho)}${k.ton_se_het_han >= 0.5 ? ` − sẽ hết hạn trước khi bán kịp ${so(k.ton_se_het_han)}` : ""} + đang về ${so(k.hang_dang_ve)} − giữ chỗ ${so(k.giu_cho)} = ${so(k.kha_dung)}`,
    `   → ${k.nen_dat ? "khả dụng ≤ ROP: NÊN ĐẶT" : "khả dụng > ROP: chưa cần đặt"}`,
    ``,
    `EOQ = √(2 × ${so(k.nhu_cau_nam)}/năm × ${so(tp.chi_phi_dat_hang)} đ ÷ ${so(tp.ty_le_giu_hang_nam * tp.gia_von)} đ) = ${so(k.eoq)}`,
    `Trần hạn dùng = lượng bán được trong ${k.so_ngay_tran} ngày   = ${so(k.tran_han_dung)}`,
    k.tran_ngan_sach != null ? `Trần ngân sách                               = ${so(k.tran_ngan_sach)}` : null,
    `Q* = số nhỏ nhất, làm tròn theo quy cách ${so(tp.quy_cach)}    = ${so(k.q)}   (đang chặn bởi: ${TEN_RANG_BUOC[k.rang_buoc]})`,
    k.nen_dat ? (k.dat_bi_chan ? `Số lượng đặt: cần ${k.so_don_vi_q} × Q* mới tới ROP, cắt về ${TEN_RANG_BUOC[k.dat_bi_chan]} = ${so(k.so_luong_dat)}`
      : `Số lượng đặt = ${k.so_don_vi_q} × Q*                       = ${so(k.so_luong_dat)}`) : null,
  ];
  return dong.filter((x) => x != null).join("\n");
}

/** Mở trang chi tiết của một mặt hàng (gắn vào nút / dòng có data-ct). */
export function gan_chi_tiet(el) {
  el.querySelectorAll("[data-ct]").forEach((b) => {
    b.onclick = () => { location.hash = "#/mat-hang/" + b.dataset.ct; };
    if (b.tagName === "TR") b.onkeydown = (ev) => { if (ev.key === "Enter") b.onclick(); };
  });
}

export async function ve_trang_mat_hang(el, ma) {
  const duoc_sua = tt.toi?.vai_tro === "chu_kho";
  const quay_lai = tt.quay_lai || (duoc_sua ? "#/hang" : "#/hang-cua-toi");
  el.innerHTML = `<p><a class="quay-lai" href="${e(quay_lai)}">← Quay lại</a></p><div id="ct_than"><p class="phu">Đang tính…</p></div>`;
  const ngan = el.querySelector("#ct_than");
  let csl = null, khoang = 60;                                     // biểu đồ mở ra ở 60 ngày cuối cho dễ nhìn

  async function ve() {
    let d;
    try { d = await goi(`/mat-hang/${ma}/chi-tiet${csl ? "?csl=" + csl : ""}`); } catch (x) { ngan.innerHTML = `<div class="bao loi">${e(x.message)}</div>`; return; }
    const k = d.ket_qua, mh = d.mat_hang, dv = mh.don_vi;
    document.title = `${mh.ten} · Bánh Kẹo Chợ`;
    // Sổ bán có thể vài trăm ngày mà biểu đồ chỉ vẽ đoạn cuối: nói ngay ở đầu trang là trong sổ đang có bao nhiêu
    const sb = d.so_ban;
    const dau = `<h1>${e(mh.ten)}</h1><p class="phu">${e(k.ten_chu_hang || "")}${k.ten_ncc ? " · nhập từ " + e(k.ten_ncc) : ""}</p>
      ${sb ? `<p class="phu">Sổ bán: <b>${so(sb.so_ngay)} ngày</b> · ${ngay(sb.tu)} → ${ngay(sb.den)} · đã bán tổng cộng <b>${so(sb.tong)} ${e(mh.don_vi)}</b></p>` : ""}`;
    if (!k.co_du_lieu) { ngan.innerHTML = dau + the_ba_cau(k); return; }
    const khac = csl && Math.abs(csl - mh.muc_phuc_vu) > 1e-9;
    const xu_ly = nut_xu_ly(k, 6);
    ngan.innerHTML = `${dau}
      ${the_ba_cau(k, { nut: xu_ly })}
      <h2>Rủi ro, nói bằng lời</h2>
      <div class="the"><p>${e(k.cau_rui_ro)}</p><p>${e(k.cau_du_bao)}</p>
        ${k.cau_het_han ? "" : `<p class="phu">Không thấy lô nào có nguy cơ hết hạn trước khi bán kịp.</p>`}</div>

      <h2>Mức yên tâm không hết hàng</h2>
      <p class="phu">Yên tâm hơn thì phải giữ nhiều hàng dự phòng hơn, tốn thêm vốn. Bấm để thử từng mức. Dòng "kiểm tra trên số liệu giả lập" chỉ cho biết công thức chạy đúng, chưa phải số đo ở kho thật (xem "Mức yên tâm đo trên mô phỏng" bên dưới).</p>
      <div class="muc-yt">${d.what_if.map((w) => `<button data-csl="${w.csl}" class="${Math.abs(w.csl - k.csl) < 1e-9 ? "chon" : ""}">
        <b>${pt(w.csl)}</b><small>Mục tiêu: trong 20 lần nhập hàng, hết hàng khoảng ${w.trong_20_lan || "dưới 1"} lần</small><br>
        Dự phòng <b style="display:inline;font-size:1rem">${so(w.ss)}</b> ${e(dv)}<br><small>Mức báo đặt hàng ${so(w.rop)} · giữ dự phòng tốn ${tien(w.chi_phi_giu_ss_nam)}/năm</small>
        ${w.mo_phong ? `<br><small>Kiểm tra trên số liệu giả lập (${so(w.mo_phong.so_chu_ky)} lần nhập): ${w.mo_phong.so_chu_ky_het
          ? `${pt(w.mo_phong.csl_thuc_te)} lần không hết hàng (±${so(w.mo_phong.sai_so * 100)} điểm)` : "không lần nào hết hàng"} · bán đủ ${pt(w.mo_phong.fill_rate, 1)} lượng khách hỏi</small>` : ""}
      </button>`).join("")}</div>
      ${khac ? `<div class="bao tin">Đang xem thử mức ${pt(csl)} (mức đang lưu: ${pt(mh.muc_phuc_vu)}).
        ${duoc_sua ? `<button class="nut nho" id="luu_csl">Dùng mức ${pt(csl)} cho mặt hàng này</button>` : ""}</div>` : ""}

      <h2>Đã bán và dự báo</h2>
      <div class="the">
        <div class="hang-nut" style="margin-bottom:.6rem">${KHOANG.map(([n, ten]) => `<button class="nut phu2 nho" data-khoang="${n}">${ten}</button>`).join("")}</div>
        <div id="bd_ban"></div>
        <p class="phu">Cách dự báo đang dùng: <b>${e(d.du_bao.ten_mo_hinh)}</b>. ${e(d.du_bao.ghi_chu || "")}</p></div>
      <h2>Tồn kho dự kiến nếu không đặt thêm</h2>
      <div class="the">${bieu_do_ton(d.bieu_do.ton, k.rop, k.ss)}</div>

      <h2>Xem chi tiết (cho người muốn kiểm tra)</h2>
      <details><summary>Công thức với số của mặt hàng này</summary><div class="cong-thuc">${e(cong_thuc(k, d.tham_so))}</div></details>
      <details><summary>Dự báo sai bao nhiêu? (bảng WAPE)</summary>
        ${d.du_bao.wape.length ? `<table><tr><th>Cách dự báo</th><th class="so">Sai số (WAPE)</th><th></th></tr>
          ${d.du_bao.wape.map((w) => `<tr><td>${e(w.ten)}</td><td class="so">${pt(w.wape, 1)}</td><td>${w.ma === d.du_bao.mo_hinh ? "✓ đang dùng" : ""}</td></tr>`).join("")}</table>
          <p class="phu">WAPE = tổng sai lệch ÷ tổng lượng bán, đo trên 30% dữ liệu cuối mà mô hình chưa được học. Càng thấp càng tốt. App dùng cách thấp nhất; AI không tốt hơn thì không dùng AI.</p>`
        : `<p class="phu">Chưa đủ dữ liệu để đo sai số ngoài mẫu (cần khoảng 240 ngày số bán). Đã có ${so(d.du_bao.so_ngay_do)} ngày.</p>`}</details>
      <details><summary>Mức yên tâm đo trên mô phỏng</summary>
        ${d.mo_phong ? `<p>Mục tiêu: <b>${pt(d.mo_phong.csl_muc_tieu)}</b> lần nhập hàng không bị hết hàng. App giả lập ${d.mo_phong.so_lan} lần × ${d.mo_phong.so_ngay} ngày:
            lượng khách mua mỗi ngày bốc ngẫu nhiên quanh dự báo (độ lệch bằng sai số dự báo), ngày hàng về cũng ngẫu nhiên, và đặt hàng đúng theo quy tắc của app.</p>
          <ul><li>Lần nhập hàng không hết hàng (CSL đo được): <b>${pt(d.mo_phong.csl_thuc_te, 1)}</b>, tức ${so(d.mo_phong.so_chu_ky_het)} / ${so(d.mo_phong.so_chu_ky)} lần có hết hàng
            ${d.mo_phong.so_chu_ky_het ? ` (sai số khoảng ±${so(d.mo_phong.sai_so * 100, 1)} điểm)` : ""}</li>
          <li>Lượng khách hỏi được bán đủ (fill rate): <b>${pt(d.mo_phong.fill_rate, 1)}</b></li></ul>
          <p class="phu"><b>Cách đọc:</b> hai chỉ số khác nhau vì một lần nhập bị tính là hết hàng dù chỉ thiếu vài ${e(dv)}.
            Số đo thường <b>cao hơn mục tiêu</b> một chút, nhất là ở mức thấp: app đặt nguyên lô nên tồn thường vượt mức báo, thành ra có thêm dự phòng ngoài công thức.
            Lượng khách mua giả lập được sinh từ chính dự báo của app, nên phần này <b>chỉ kiểm tra công thức</b>; nếu dự báo sai có hệ thống (mùa này bán khác hẳn năm trước) thì giả lập không thấy.
            Mức yên tâm thật phải đo trên số bán thật khi chạy thử ở kho.</p>` : `<p class="phu">Chưa đo được.</p>`}</details>
      <details><summary>Số ngày hàng về của ${e(k.ten_ncc)}</summary>
        <p>Trung bình <b>${so(d.lead_time.tb, 1)} ngày</b>, dao động ±${so(d.lead_time.do_lech, 1)} ngày. ${e(NGUON_LT[d.lead_time.nguon](d.lead_time.so_lan))}</p></details>
      <details><summary>Các lô đang có và hàng đang về</summary>
        ${d.lo.length ? `<table><tr><th>Số lượng</th><th>Hạn dùng</th><th class="so">Còn</th></tr>${d.lo.map((b) => `<tr><td>${so(b.so_luong)} ${e(dv)}</td><td>${ngay(b.han_su_dung)}</td><td class="so">${b.con_ngay > 0 ? b.con_ngay + " ngày" : b.con_ngay < 0 ? "quá hạn " + -b.con_ngay + " ngày" : "hết hạn hôm nay"}</td></tr>`).join("")}</table>` : `<p class="phu">Không còn lô nào trong sổ.</p>`}
        ${d.dang_ve.map((v) => `<p>Đang về: ${so(v.so_luong)} ${e(dv)}, dự kiến ${v.sau_ngay === 0 ? "hôm nay" : "sau " + v.sau_ngay + " ngày"}.</p>`).join("")}</details>
      ${co("ai") ? `<details><summary>Nhờ AI giải thích bằng lời</summary>
        <p class="phu">AI chỉ diễn đạt lại các con số app đã tính, không tự tính. Nội dung được gửi tới dịch vụ AI bên ngoài.</p>
        <button class="nut phu2 nho" id="ai_gt">Giải thích khuyến nghị này</button>${o_muc_ai()}<div id="ai_kq" style="white-space:pre-wrap;margin:.6rem 0"></div></details>` : ""}`;

    gan_xu_ly(ngan, [k], ve);
    // Đổi khoảng xem biểu đồ: cắt tại chỗ, không gọi lại máy chủ (cả sổ đã có sẵn trong d.bieu_do.lich_su)
    const ve_bd = () => {
      const ls = d.bieu_do.lich_su, n = ls.length;
      const lay = khoang && khoang < n ? ls.slice(n - khoang) : ls;
      ngan.querySelector("#bd_ban").innerHTML = bieu_do_ban(lay, d.bieu_do.du_bao)
        + (khoang && khoang < n ? `<p class="phu">Đang xem ${so(lay.length)} ngày cuối trong ${so(n)} ngày của sổ bán.</p>` : "");
      ngan.querySelectorAll("[data-khoang]").forEach((b) => b.classList.toggle("chon", Number(b.dataset.khoang) === khoang));
    };
    ngan.querySelectorAll("[data-khoang]").forEach((b) => (b.onclick = () => { khoang = Number(b.dataset.khoang); ve_bd(); }));
    ve_bd();
    ngan.querySelectorAll("[data-csl]").forEach((b) => (b.onclick = () => { csl = Number(b.dataset.csl); ve(); }));
    const luu = ngan.querySelector("#luu_csl");
    if (luu) luu.onclick = async () => {
      if (await thu(() => goi(`/mat-hang/${ma}`, { method: "PUT", body: { muc_phuc_vu: csl } }), "Đã lưu mức yên tâm mới") !== undefined) { csl = null; await ve(); }
    };
    const ai_gt = ngan.querySelector("#ai_gt");
    if (ai_gt) lam_moi_muc_ai();
    if (ai_gt) ai_gt.onclick = async (ev) => {
      const o = ngan.querySelector("#ai_kq");
      ev.target.disabled = true; o.textContent = "Đang hỏi AI…";
      const r = await thu(() => goi("/ai/giai-thich", { method: "POST", body: { ma } }));
      o.textContent = r ? (r.van_ban || r.loi || "") : "";
      ev.target.disabled = false;
    };
  }
  await ve();
}
