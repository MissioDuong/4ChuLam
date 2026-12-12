// MÀN HÌNH CỦA CHỦ KHO (người dùng chính), theo đúng thứ tự công việc:
//   ① ve_nhap  ② ve_kho  ③ ve_hang  ④ ve_khuyen_nghi  ⑤ ve_don   (ô quét mã vạch ở ③ và ở Nhập liệu: ma_vach.js)
import { goi, e, so, tien, ngay, ngay_ngan, nhan_mau, bao, thu, mo_ngan, dong_ngan, the_ba_cau, the_viec, doc_bieu_mau, tt, co, khoa_goi, chu_ai, tai_ve, doc_tep_b64, o_muc_ai, lam_moi_muc_ai } from "./nen_tang.js";
import { gan_chi_tiet } from "./chi_tiet.js";
import { mo_tin } from "./cac_ben.js";
import { o_quet, gan_quet, hoi_chon } from "./ma_vach.js";
import { nut_xu_ly, gan_xu_ly } from "./xu_ly.js";
import { bt } from "./bieu_tuong.js";
import { mo_bang_sua } from "./bang_sua.js";

const nut_ct = (m) => (m.co_du_lieu ? `<button class="nut phu2 nho" data-ct="${e(m.ma)}">Xem chi tiết và chọn mức yên tâm</button>` : "");
const dau_trang = (ten, mo_ta, ben_phai = "") => `<div class="dau-man"><div><h1>${ten}</h1><p class="phu">${mo_ta}</p></div>${ben_phai}</div>`;
const luu_y_mau = (d) => (d.nganh.minh_hoa ? `<div class="bao canh">Ngành <b>${e(d.nganh.ten)}</b> là gói cấu hình minh hoạ: ngày sự kiện và tham số mặc định cần người trong ngành xác nhận.</div>` : "");

// ============================================================ YÊU CẦU CỦA CHỦ SẠP (hiện ở ② Tình trạng kho và ⑤ Đơn hàng)
const MAU_YC = { cho_xu_ly: "m-cam", da_nhan: "m-xanh", tu_choi: "m-do", da_xu_ly: "m-xam" };
const gio = (luc) => (luc ? `${luc.slice(11, 16)} ${ngay_ngan(luc.slice(0, 10))}` : "");

function ve_yeu_cau(ds) {
  const cho = ds.filter((x) => x.trang_thai === "cho_xu_ly"), xong = ds.filter((x) => x.trang_thai !== "cho_xu_ly").slice(0, 8);
  if (!ds.length) return "";
  return `<section id="yeu_cau" class="${cho.length ? "can-lam" : ""}"><h2 style="margin-top:.5rem">Yêu cầu của chủ sạp ${cho.length ? `chờ bạn trả lời (${cho.length})` : ""}</h2>
    ${cho.length ? `<div class="luoi c2">${cho.map((x) => {
      const dat = x.loai === "nhap_them" && x.ma_mat_hang;
      return `<div class="the the-de-xuat" data-yc="${e(x.ma)}"><div class="dau-the"><div><h3>${e(x.ten_chu_hang)}</h3><small>${e(gio(x.luc))}</small></div>
        <span class="nhan-mau m-cam">${e(x.ten_loai)}</span></div>
        <p>${x.ten_mat_hang ? `<b>${x.so_luong ? so(x.so_luong) + " " : ""}${e(x.ten_mat_hang)}</b>` : ""}${x.noi_dung ? `${x.ten_mat_hang ? " · " : ""}“${e(x.noi_dung)}”` : ""}</p>
        <div class="bieu-mau">${dat ? `<label class="o">Số lượng nhận đặt<input type="number" min="0" step="any" inputmode="decimal" data-sl value="${x.so_luong ?? ""}"></label>` : ""}
          <label class="o">Nhắn chủ sạp (tuỳ chọn)<input maxlength="200" data-nhan placeholder="${dat ? "Ví dụ: đặt chuyến sáng mai" : "Ví dụ: đã đếm lại, sửa sổ"}"></label></div>
        <div class="hang-nut" style="margin-top:.6rem">${dat ? `<button class="nut nho" data-viec-yc="nhan">Nhận đặt (thêm vào đơn nháp)</button>
          <button class="nut phu2 nho" data-viec-yc="tu_choi">Không đặt</button>`
          : `<button class="nut nho" data-viec-yc="da_xu_ly">Đã xử lý</button><button class="nut phu2 nho" data-viec-yc="tu_choi">Không làm</button>`}</div></div>`;
    }).join("")}</div>` : ""}
    ${xong.length ? `<details style="margin-top:.6rem"><summary>Đã trả lời gần đây (${xong.length})</summary><div class="cuon"><table>
      ${xong.map((x) => `<tr><td>${e(gio(x.luc))}</td><td>${e(x.ten_chu_hang)}</td><td>${e(x.mo_ta || x.ten_loai)}</td>
        <td><span class="nhan-mau ${MAU_YC[x.trang_thai]}">${e(x.ten_trang_thai)}</span>${x.so_luong_nhan ? ` ${so(x.so_luong_nhan)}` : ""}${x.tra_loi ? `<br><small>“${e(x.tra_loi)}”</small>` : ""}</td></tr>`).join("")}
      </table></div></details>` : ""}</section>`;
}

function gan_yeu_cau(el, lai) {
  el.querySelectorAll("[data-viec-yc]").forEach((b) => (b.onclick = async () => {
    const the = b.closest("[data-yc]"), ma = the.dataset.yc, viec = b.dataset.viecYc, tra_loi = the.querySelector("[data-nhan]").value;
    b.disabled = true;
    const r = viec === "nhan"
      ? await thu(() => goi(`/yeu-cau/${ma}/nhan`, { method: "POST", body: { so_luong: the.querySelector("[data-sl]")?.value, tra_loi } }))
      : await thu(() => goi(`/yeu-cau/${ma}/tra-loi`, { method: "POST", body: { trang_thai: viec, tra_loi } }), "Đã trả lời chủ sạp");
    b.disabled = false;
    if (!r) return;
    if (viec === "nhan") bao(r.vao_don_nhap ? "Đã nhận đặt và thêm vào đơn nháp. Vào Đơn hàng để đặt với nhà cung cấp." : "Đã nhận đặt và báo chủ sạp.");
    lai();
  }));
}

// ============================================================ ② TÌNH TRẠNG KHO
export async function ve_kho(el) {
  const [d, yc, don] = await Promise.all([goi("/tong-quan"), goi("/yeu-cau").catch(() => []), co("don_hang") ? goi("/don-hang").catch(() => []) : []]), k = d.kpi;
  const can_lam = d.mat_hang.filter((m) => m.mau === "do" || m.mau === "cam" || m.cau_het_han);
  const cho_yc = yc.filter((x) => x.trang_thai === "cho_xu_ly").length, tong_viec = can_lam.length + cho_yc;
  const dang_ve = don.filter((x) => ["da_dat", "ncc_xac_nhan"].includes(x.trang_thai));
  const chip_su_kien = d.su_kien.map((s) => `<span class="chip">${bt("lich", 16)}${e(s.ten)} còn ${s.con_ngay} ngày · dự báo đã tính mùa cao điểm</span>`).join("");
  el.innerHTML = `${dau_trang("Tình trạng kho", `Hôm nay ${ngay(d.hom_nay)}. ${tong_viec ? `Có <b>${tong_viec} việc</b> nên làm trước, việc gấp ở trên cùng.` : "Hôm nay chưa có việc gấp."}`, chip_su_kien)}
    ${luu_y_mau(d)}
    <div class="dai-so">
      <div><span class="nhan">Nên đặt hôm nay</span><span class="so" style="color:${k.so_can_dat ? "var(--cam)" : "inherit"}">${so(k.so_can_dat)} mặt hàng</span><small class="phu">${k.tien_can_dat ? "khoảng " + tien(k.tien_can_dat) : "chưa cần đặt gì"}</small></div>
      <div><span class="nhan">Đã hết hoặc dưới mức dự phòng</span><span class="so" style="color:${k.so_nguy_cap ? "var(--do)" : "inherit"}">${so(k.so_nguy_cap)}</span><small class="phu">mặt hàng</small></div>
      <div><span class="nhan">Có thể mất vì hết hạn (ước tính)</span><span class="so" style="color:${k.tien_co_the_mat ? "var(--cam)" : "inherit"}">${tien(k.tien_co_the_mat)}</span><small class="phu">${so(k.so_sap_het_han)} mặt hàng có lô sắp hết hạn</small></div>
      <div><span class="nhan">Tiền vốn đang nằm trong kho</span><span class="so">${tien(k.gia_tri_ton)}</span><small class="phu">${so(k.so_mat_hang)} mặt hàng</small></div>
    </div>
    <div class="hai-cot" style="margin-top:1rem">
      <div class="cot-lon">
        ${ve_yeu_cau(yc)}
        <section class="ds-viec"><div class="dau-ds"><h2>Việc cần làm hôm nay${can_lam.length ? ` · ${can_lam.length}` : ""}</h2>
            <a class="nut phu2 nho" href="#/khuyen-nghi">Bước ④ Khuyến nghị đặt hàng →</a></div>
          ${can_lam.map((m) => the_viec(m, { nut: nut_xu_ly(m, 2) + nut_ct(m) })).join("")
            || `<div class="viec"><span class="dau-hieu xanh">${bt("on")}</span><div class="noi"><span class="lam-gi">Hôm nay chưa có mặt hàng nào cần đặt hay cần xử lý.</span></div></div>`}
        </section>
      </div>
      <aside class="cot-phu">
        ${co("don_hang") ? `<section class="khoi"><div class="dau-ds">${bt("xe", 18)}<h2>Hàng đang về${dang_ve.length ? ` · ${dang_ve.length} đơn` : ""}</h2><a href="#/don">Đơn hàng</a></div>
          ${dang_ve.map((x) => `<div class="dong"><div class="tren"><b>${e(x.ten_ncc)}</b><span class="so-lieu">${x.ngay_giao_du_kien ? ngay_ngan(x.ngay_giao_du_kien) : "chưa hẹn"}</span></div>
            <small class="phu">${e(x.dong.slice(0, 2).map((y) => `${y.ten} · ${so(y.so_luong)} ${y.don_vi || ""}`).join("; "))}${x.dong.length > 2 ? ` và ${x.dong.length - 2} dòng khác` : ""}</small>
            <small style="color:${x.tre_hen ? "var(--do)" : x.trang_thai === "ncc_xac_nhan" ? "var(--xanh)" : "var(--cam)"}">${x.tre_hen ? "Trễ hẹn" : e(x.ten_trang_thai)}</small></div>`).join("")
            || `<div class="dong"><small class="phu">Không có đơn nào đang về.</small></div>`}</section>` : ""}
        <div class="the ban-tin" id="ban_tin"><h3>Bản tin hôm nay</h3><p class="phu">Đang soạn…</p></div>
      </aside>
    </div>`;
  gan_chi_tiet(el);
  gan_xu_ly(el, d.mat_hang, () => ve_kho(el));
  gan_yeu_cau(el, () => ve_kho(el));
  try {
    const bt_ = await goi("/ban-tin");
    el.querySelector("#ban_tin").innerHTML = `<div class="dau-the"><h3>Bản tin hôm nay</h3><small>${bt_.nguon === "ai" ? "✦ AI viết từ số liệu của app" : "Tự động từ số liệu của app"}</small></div>
      <div class="van-ban">${chu_ai(bt_.van_ban)}</div>${bt_.han_muc ? o_muc_ai() : ""}`;
  } catch { el.querySelector("#ban_tin")?.remove(); }
}

// ============================================================ ③ TÌNH TRẠNG HÀNG
let loc_hang = { mau: "", chu: "" };
export async function ve_hang(el) {
  const d = await goi("/tong-quan");
  const chu = [...new Map(d.mat_hang.map((m) => [m.ma_chu_hang, m.ten_chu_hang])).entries()];
  const ds = d.mat_hang.filter((m) => (!loc_hang.mau || m.mau === loc_hang.mau) && (!loc_hang.chu || m.ma_chu_hang === loc_hang.chu));
  el.innerHTML = `${dau_trang("Tình trạng hàng", "Từng mặt hàng: của ai, còn bao nhiêu, đang về bao nhiêu, bán được mấy ngày nữa. Bấm một dòng để xem chi tiết.")}
    ${o_quet("quet_hang", "Quét mã vạch để mở mặt hàng")}
    <div class="hang-nut"><div class="the-tab" style="margin:0">${[["", "Tất cả"], ["do", "Cần xử lý ngay"], ["cam", "Nên đặt"], ["xanh", "Ổn"]].map(([m, t]) =>
      `<button data-mau="${m}" class="${loc_hang.mau === m ? "chon" : ""}">${t}</button>`).join("")}</div>
      <select id="loc_chu" style="width:auto"><option value="">Mọi chủ hàng</option>${chu.map(([ma, ten]) => `<option value="${e(ma)}" ${loc_hang.chu === ma ? "selected" : ""}>${e(ten)}</option>`).join("")}</select></div>
    <div class="the cuon" style="margin-top:.75rem;padding:.3rem .6rem"><table>
      <tr><th>Mặt hàng</th><th>Của ai</th><th>Tình trạng</th><th class="so">Tồn</th><th class="so">Đang về</th><th class="so">Đủ bán</th><th class="so">Sắp hết hạn</th><th>Việc cần làm</th></tr>
      ${ds.map((m) => `<tr class="bam" data-ct="${e(m.ma)}" tabindex="0"><td><b>${e(m.ten)}</b></td><td>${e(m.ten_chu_hang)}</td><td>${nhan_mau(m.mau)}</td>
        <td class="so">${so(m.ton_kho)} ${e(m.don_vi)}</td><td class="so">${m.co_du_lieu && m.hang_dang_ve ? so(m.hang_dang_ve) : "–"}</td>
        <td class="so">${!m.co_du_lieu ? "–" : m.so_ngay_du_ban == null ? "lâu" : m.so_ngay_du_ban + " ngày"}</td>
        <td class="so">${m.luong_sap_het_han ? so(m.luong_sap_het_han) + " " + e(m.don_vi) : "–"}</td>
        <td>${nut_xu_ly(m, 1) || "–"}${(m.viec_xu_ly || []).length > 1 ? `<br><small class="phu">+${m.viec_xu_ly.length - 1} việc nữa trong chi tiết</small>` : ""}</td></tr>`).join("") || `<tr><td colspan="8" class="phu">Không có mặt hàng nào khớp bộ lọc.</td></tr>`}
    </table></div>
    <p class="phu">"Đủ bán" là số ngày dự kiến còn hàng nếu không nhập thêm. "Sắp hết hạn" là lượng hàng thuộc các lô còn dưới 20% hạn dùng.</p>`;
  el.querySelectorAll("[data-mau]").forEach((b) => (b.onclick = () => { loc_hang.mau = b.dataset.mau; ve_hang(el); }));
  el.querySelector("#loc_chu").onchange = (ev) => { loc_hang.chu = ev.target.value; ve_hang(el); };
  gan_chi_tiet(el);
  gan_xu_ly(el, d.mat_hang, () => ve_hang(el));
  const mo = (m) => { location.hash = "#/mat-hang/" + m.ma; };
  gan_quet(el, "quet_hang", (ds) => (ds.length === 1 ? mo(ds[0]) : hoi_chon(el, "quet_hang", ds, mo)));
}

// ============================================================ ④ KHUYẾN NGHỊ ĐẶT HÀNG
export async function ve_khuyen_nghi(el) {
  const d = await goi("/tong-quan");
  const nen = d.mat_hang.filter((m) => m.nen_dat), chua = d.mat_hang.filter((m) => !m.nen_dat);
  el.innerHTML = `${dau_trang("Khuyến nghị đặt hàng", "Đặt bao nhiêu, muộn nhất ngày nào, vì sao. App chỉ gợi ý; bạn xem, sửa rồi mới xác nhận.")}
    ${luu_y_mau(d)}
    <h2>Nên đặt (${nen.length})</h2>
    ${nen.length ? `<div class="luoi c2">${nen.map((m) => the_ba_cau(m, { nut: nut_xu_ly(m) + nut_ct(m) })).join("")}</div>
      <div class="the" style="margin-top:1rem"><b>Tổng tiền hàng theo gợi ý: ${tien(d.kpi.tien_can_dat)}</b>
        <p class="phu">Bước tiếp theo: gom các mặt hàng trên thành đơn nháp, mỗi nhà cung cấp một đơn. Bạn vẫn sửa được số lượng trước khi xác nhận.</p>
        ${co("don_hang") ? `<button class="nut" id="gop">Gộp thành đơn nháp theo nhà cung cấp →</button>` : khoa_goi("Gộp đơn theo nhà cung cấp và theo dõi hàng về")}</div>`
      : `<div class="the">Hôm nay chưa có mặt hàng nào chạm mức báo đặt hàng.</div>`}
    <h2>Chưa cần đặt (${chua.length})</h2>
    <div class="luoi c2">${chua.map((m) => the_ba_cau(m, { nut: nut_xu_ly(m) + nut_ct(m) })).join("")}</div>`;
  gan_chi_tiet(el);
  gan_xu_ly(el, d.mat_hang, () => ve_khuyen_nghi(el));
  const gop = el.querySelector("#gop");
  if (gop) gop.onclick = async () => {
    const r = await thu(() => goi("/don-hang/tao-nhap", { method: "POST" }));
    if (r) { bao(`Đã tạo ${r.so_don} đơn nháp`); location.hash = "#/don"; }
  };
}

// ============================================================ ⑤ ĐƠN HÀNG
const lien_ket_ncc = (d) => `${location.origin}/#/ncc/${d.ma_lien_ket}`;
async function chep(van_ban, thong_bao) {
  try { await navigator.clipboard.writeText(van_ban); bao(thong_bao); } catch { window.prompt("Hãy chép dòng dưới đây:", van_ban); }
}
function tin_nhan(d) {
  return `Chào anh/chị ${d.ten_ncc}, em là ${tt.toi.ten} (${tt.toi.kho.ten}). Em gửi đơn đặt hàng ngày ${ngay(d.ngay_dat)}:\n`
    + d.dong.map((x) => `- ${x.ten}: ${so(x.so_luong)} ${x.don_vi || ""}`).join("\n")
    + `\nAnh/chị xác nhận và báo ngày giao giúp em ở đây: ${lien_ket_ncc(d)}`;
}

export async function ve_don(el) {
  if (!co("don_hang")) {
    el.innerHTML = `${dau_trang("Đơn hàng", "Đơn nháp → bạn xác nhận → nhà cung cấp báo ngày giao → nhận hàng.")}
      ${khoa_goi("Màn hình Đơn hàng (gộp đơn theo nhà cung cấp, cổng nhà cung cấp, đo số ngày hàng về)")}
      <p class="phu">Với gói hiện tại, bạn vẫn dùng khuyến nghị để biết đặt gì, bao nhiêu; khi hàng về hãy thêm lô ở <a href="#/nhap">Nhập liệu › Tồn kho theo lô</a>.</p>`;
    return;
  }
  const [ds, yc] = await Promise.all([goi("/don-hang"), goi("/yeu-cau").catch(() => [])]);
  const nhap = ds.filter((d) => d.trang_thai === "nhap"), ve = ds.filter((d) => ["da_dat", "ncc_xac_nhan"].includes(d.trang_thai));
  const xong = ds.filter((d) => d.trang_thai === "da_ve" || d.trang_thai === "huy");
  const MAU_DUYET = { kho: "m-xam", chua_gui: "m-xam", cho_duyet: "m-cam", dong_y: "m-xanh", khong_dat: "m-do" };
  const sua_duoc = (x) => ["kho", "chua_gui"].includes(x.duyet);
  const o_duyet = (x) => `<span class="nhan-mau ${MAU_DUYET[x.duyet] || "m-xam"}">${e(x.ten_duyet || "")}</span>`
    + (x.duyet === "dong_y" && x.so_luong_de_xuat != null && Math.abs(x.so_luong - x.so_luong_de_xuat) > 1e-9 ? `<br><small>đề xuất ${so(x.so_luong_de_xuat)}, chủ sạp sửa</small>` : "")
    + (x.duyet === "khong_dat" && x.ly_do_chu_hang ? `<br><small>“${e(x.ly_do_chu_hang)}”</small>` : "")
    + (x.lan_truoc_khong_dat && x.duyet !== "khong_dat" ? `<br><small class="chu-do">Chủ sạp đã không đặt ngày ${ngay_ngan(x.lan_truoc_khong_dat.ngay)}${x.lan_truoc_khong_dat.ly_do ? `: “${e(x.lan_truoc_khong_dat.ly_do)}”` : ""}</small>` : "")
    + (x.mua_kem ? `<br><small class="phu">mua kèm</small>` : "")
    + (x.ghi_thay ? `<br><small>kho ghi thay</small>` : "") + (x.ma_yeu_cau ? `<br><small>chủ sạp yêu cầu</small>` : "")
    + (x.duyet === "cho_duyet" && !x.co_tai_khoan ? `<br><small>chủ sạp chưa có tài khoản: gọi điện rồi ghi thay</small>` : "");
  const nut_ghi_thay = (x) => (["cho_duyet", "dong_y", "khong_dat"].includes(x.duyet)
    ? `<div class="hang-nut" style="margin-top:.3rem"><button class="nut phu2 nho" data-ghi-thay="dong_y" data-mh="${e(x.ma_mat_hang)}">Ghi thay: đồng ý</button>
       <button class="nut phu2 nho" data-ghi-thay="khong_dat" data-mh="${e(x.ma_mat_hang)}">Ghi thay: không đặt</button></div>` : "");
  const dong = (d, nhap) => `<table><tr><th>Mặt hàng</th><th>Của ai</th>${nhap ? "<th>Chủ sạp duyệt</th>" : ""}<th class="so">Số lượng</th><th class="so">Thành tiền</th></tr>
    ${d.dong.map((x) => `<tr class="${x.duyet === "khong_dat" ? "gach" : ""}"><td>${e(x.ten)}${nhap && x.dat_muon_nhat ? `<br><small>Đặt chậm nhất ${ngay_ngan(x.dat_muon_nhat)}</small>` : ""}</td><td>${e(x.ten_chu_hang || "")}</td>
      ${nhap ? `<td>${o_duyet(x)}${nut_ghi_thay(x)}</td>` : ""}
      <td class="so">${nhap && sua_duoc(x) ? `<input class="ngan" type="number" min="0" inputmode="numeric" data-sl="${e(x.ma_mat_hang)}" value="${x.so_luong}" aria-label="Số lượng ${e(x.ten)}">` : so(x.so_luong)} ${e(x.don_vi || "")}</td>
      <td class="so">${x.duyet === "khong_dat" ? "–" : tien(x.so_luong * x.don_gia)}</td></tr>`).join("")}
    <tr><td colspan="${nhap ? 4 : 3}"><b>Tổng${nhap ? " (không tính dòng không đặt)" : ""}</b></td><td class="so"><b>${tien(d.tong_tien)}</b></td></tr></table>`;
  const tat_ca = nhap.flatMap((d) => d.dong);
  const chua_gui = tat_ca.filter((x) => x.duyet === "chua_gui"), cho = tat_ca.filter((x) => x.duyet === "cho_duyet");
  const gap = cho.filter((x) => x.dat_muon_nhat && x.dat_muon_nhat <= tt.toi.hom_nay);
  const so_dat = (d) => d.dong.filter((x) => ["kho", "dong_y"].includes(x.duyet)).length;
  el.innerHTML = `${dau_trang("Đơn hàng", "Đơn nháp → chủ sạp duyệt hàng của mình → bạn đặt → nhà cung cấp báo ngày giao → nhận hàng. App không tự gửi đơn.")}
    ${ve_yeu_cau(yc.filter((x) => x.trang_thai === "cho_xu_ly"))}
    <h2>Đơn nháp (${nhap.length})</h2>
    ${nhap.length ? `<div class="the" style="margin-bottom:.75rem"><p>Hàng của chủ sạp nào thì <b>chủ sạp đó quyết định</b> có nhập hay không. Xem và sửa số trước, rồi gửi chủ sạp duyệt.
        Bạn chỉ đặt được hàng của kho và các dòng chủ sạp đã đồng ý.</p>
      ${gap.length ? `<div class="bao loi">${gap.length} dòng đã tới ngày đặt chậm nhất mà chủ sạp chưa trả lời: ${gap.map((x) => `${e(x.ten)} (${e(x.ten_chu_hang)})`).join(", ")}. Nhắc hoặc gọi điện cho chủ sạp.</div>` : ""}
      <div class="hang-nut">${chua_gui.length ? `<button class="nut" id="gui_duyet">Gửi chủ sạp duyệt (${chua_gui.length} dòng)</button>` : ""}
        ${cho.length ? `<button class="nut phu2" id="nhac_duyet">Nhắc chủ sạp chưa trả lời (${cho.length} dòng)</button>` : ""}
        ${!chua_gui.length && !cho.length ? `<span class="phu">Không còn dòng nào chờ chủ sạp.</span>` : ""}</div></div>` : ""}
    ${nhap.map((d) => `<div class="the" style="margin-bottom:.75rem" data-don="${e(d.ma)}"><h3>${e(d.ten_ncc)}</h3><div class="cuon">${dong(d, true)}</div>
      <div class="hang-nut" style="margin-top:.7rem"><button class="nut" data-viec="dat" ${so_dat(d) ? "" : "disabled"}>Đặt ${so_dat(d)} dòng đã duyệt</button>
      ${d.dong.some(sua_duoc) ? `<button class="nut phu2" data-viec="luu">Lưu số lượng đã sửa</button>` : ""}<button class="nut nguy" data-viec="huy">Bỏ đơn nháp</button></div>
      ${so_dat(d) < d.dong.length ? `<p class="phu">Dòng chưa được duyệt sẽ ở lại đơn nháp; dòng chủ sạp không đặt sẽ bị bỏ khi bạn đặt.</p>` : ""}</div>`).join("")
      || `<div class="the">Chưa có đơn nháp. Vào <a href="#/khuyen-nghi">Khuyến nghị đặt hàng</a> và bấm "Gộp thành đơn nháp".</div>`}
    <h2>Đang về (${ve.length})</h2>
    ${ve.map((d) => `<div class="the" style="margin-bottom:.75rem" data-don="${e(d.ma)}">
      <div class="dau-the"><h3>${e(d.ten_ncc)}</h3><span class="nhan-mau ${d.tre_hen ? "m-do" : d.trang_thai === "ncc_xac_nhan" ? "m-xanh" : "m-cam"}">${d.tre_hen ? "Trễ hẹn" : e(d.ten_trang_thai)}</span></div>
      <p>Đặt ngày ${ngay(d.ngay_dat)} · dự kiến giao <b>${ngay(d.ngay_giao_du_kien)}</b>${d.ghi_chu_ncc ? ` · Nhà cung cấp nhắn: "${e(d.ghi_chu_ncc)}"` : ""}</p>
      <div class="cuon">${dong(d, false)}</div>
      <div class="hang-nut" style="margin-top:.7rem">
        <button class="nut phu2 nho" data-viec="tin">Chép tin nhắn gửi Zalo</button>${co("ai") ? `<button class="nut phu2 nho" data-viec="ai_tin">✦ AI soạn tin</button>` : ""}<button class="nut phu2 nho" data-viec="lk">Chép liên kết cho nhà cung cấp</button>
        <a class="nut phu2 nho" style="text-decoration:none;display:inline-flex;align-items:center" href="#/ncc/${e(d.ma_lien_ket)}" target="_blank" rel="noopener">Xem như nhà cung cấp ↗</a></div>
      <div class="hang-nut" style="margin-top:.7rem"><label class="o">Hàng về ngày<input type="date" data-ngay-ve value="${e(tt.toi.hom_nay)}" min="${e(d.ngay_dat)}" max="${e(tt.toi.hom_nay)}" style="width:auto"></label>
        <button class="nut" data-viec="nhan">Đã nhận đủ hàng</button><button class="nut nguy" data-viec="huy">Huỷ đơn</button></div></div>`).join("") || `<div class="the phu">Không có đơn nào đang về.</div>`}
    <details><summary>Lịch sử (${xong.length}): nguồn số đo "số ngày hàng về"</summary><div class="cuon"><table>
      <tr><th>Nhà cung cấp</th><th>Trạng thái</th><th>Ngày đặt</th><th>Ngày về</th><th class="so">Mất</th></tr>
      ${xong.map((d) => `<tr><td>${e(d.ten_ncc)}</td><td>${e(d.ten_trang_thai)}</td><td>${ngay(d.ngay_dat)}</td><td>${ngay(d.ngay_ve)}</td>
        <td class="so">${d.ngay_ve ? Math.round((new Date(d.ngay_ve) - new Date(d.ngay_dat)) / 864e5) + " ngày" : "–"}</td></tr>`).join("")}</table></div></details>`;
  gan_yeu_cau(el, () => ve_don(el));
  const gui = el.querySelector("#gui_duyet"), nhac = el.querySelector("#nhac_duyet");
  const sau_gui = (r) => { if (r) { if (r.chua_co_tai_khoan.length) bao(`Chưa có tài khoản: ${r.chua_co_tai_khoan.join(", ")}. Gọi điện hỏi rồi bấm "Ghi thay".`, true); ve_don(el); } };
  if (gui) gui.onclick = async () => sau_gui(await thu(() => goi("/don-hang/gui-duyet", { method: "POST", body: {} }), "Đã gửi chủ sạp duyệt"));
  if (nhac) nhac.onclick = async () => sau_gui(await thu(() => goi("/don-hang/gui-duyet", { method: "POST", body: { nhac: true } }), "Đã nhắc chủ sạp"));
  el.querySelectorAll("[data-ghi-thay]").forEach((b) => (b.onclick = async () => {
    const ma = b.closest("[data-don]").dataset.don, x = ds.find((d) => d.ma === ma).dong.find((y) => y.ma_mat_hang === b.dataset.mh);
    const than = { ma_mat_hang: x.ma_mat_hang, quyet_dinh: b.dataset.ghiThay };
    if (than.quyet_dinh === "dong_y") {
      const sl = window.prompt(`Chủ sạp ${x.ten_chu_hang} đồng ý nhập bao nhiêu ${x.don_vi || ""} ${x.ten}?`, x.so_luong);
      if (sl === null) return;
      than.so_luong = sl;
    } else {
      const ly_do = window.prompt(`Lý do ${x.ten_chu_hang} không đặt ${x.ten} (có thể để trống):`, "");
      if (ly_do === null) return;
      than.ly_do = ly_do;
    }
    if (await thu(() => goi(`/don-hang/${ma}/ghi-thay`, { method: "POST", body: than }), "Đã ghi thay ý của chủ sạp") !== undefined) ve_don(el);
  }));
  el.querySelectorAll("[data-viec]").forEach((b) => (b.onclick = async () => {
    const the = b.closest("[data-don]"), ma = the.dataset.don, d = ds.find((x) => x.ma === ma), viec = b.dataset.viec;
    const so_luong = Object.fromEntries([...the.querySelectorAll("[data-sl]")].map((i) => [i.dataset.sl, i.value]));
    if (viec === "tin") return chep(tin_nhan(d), "Đã chép tin nhắn. Dán vào Zalo để gửi.");
    if (viec === "ai_tin") {
      b.disabled = true;
      const r = await thu(() => goi(`/don-hang/${ma}/soan-tin`, { method: "POST" }));
      b.disabled = false;
      return r && mo_tin(r);
    }
    if (viec === "lk") return chep(lien_ket_ncc(d), "Đã chép liên kết");
    let ok;
    if (viec === "luu") ok = await thu(() => goi(`/don-hang/${ma}`, { method: "PUT", body: { so_luong } }), "Đã lưu số lượng");
    if (viec === "dat") {
      ok = await thu(async () => { await goi(`/don-hang/${ma}`, { method: "PUT", body: { so_luong } }); return goi(`/don-hang/${ma}/dat`, { method: "POST" }); });
      if (ok) bao(`Đã đặt. Hàng được tính là đang về.${ok.so_dong_cho ? ` ${ok.so_dong_cho} dòng chưa duyệt ở lại đơn nháp.` : ""}${ok.dong_bo.length ? ` Bỏ ${ok.dong_bo.length} dòng chủ sạp không đặt.` : ""}`);
    }
    if (viec === "nhan") ok = await thu(() => goi(`/don-hang/${ma}/nhan`, { method: "POST", body: { ngay_ve: the.querySelector("[data-ngay-ve]").value } }), "Đã nhập kho và ghi ngày hàng về");
    if (viec === "huy" && window.confirm("Bỏ đơn này?")) ok = await thu(() => goi(`/don-hang/${ma}/huy`, { method: "POST" }), "Đã bỏ đơn");
    if (ok !== undefined) ve_don(el);
  }));
}

// ============================================================ ① NHẬP LIỆU
const TAB_NHAP = [["ban", "Hàng xuất / bán trong ngày"], ["ton", "Tồn kho theo lô"], ["tep", "Nhập file Excel"], ["mh", "Mặt hàng"], ["ncc", "Nhà cung cấp"], ["ch", "Chủ hàng"]];
let tab_nhap = "ban", ngay_ban = null, ch_ban = "";

export async function ve_nhap(el) {
  const [, , tab, ngay_mo, ch_mo] = location.hash.split("/");
  if (TAB_NHAP.some(([m]) => m === tab)) {
    tab_nhap = tab;
    if (ngay_mo) ngay_ban = ngay_mo;
    ch_ban = ch_mo || "";
    history.replaceState(null, "", "#/nhap");                          // chỉ áp dụng một lần; bấm thẻ khác không bị kéo lại
  }
  el.innerHTML = `${dau_trang("Nhập liệu", "Khuyến nghị chỉ đúng khi số bán và tồn kho trong sổ đúng. Kho ghi lượng hàng mỗi chủ hàng lấy ra trong ngày (như phiếu xuất kho), không cần máy bán hàng.")}
    <div class="the-tab">${TAB_NHAP.map(([m, t]) => `<button data-tab="${m}" class="${tab_nhap === m ? "chon" : ""}">${t}</button>`).join("")}</div><div id="o_tab"></div>`;
  el.querySelectorAll("[data-tab]").forEach((b) => (b.onclick = () => { tab_nhap = b.dataset.tab; ve_nhap(el); }));
  const o = el.querySelector("#o_tab"), lai = () => ve_nhap(el);
  await { ban: tab_ban, ton: tab_ton, tep: tab_tep, mh: tab_mat_hang, ncc: tab_ncc, ch: tab_chu_hang }[tab_nhap](o, lai);
}

async function tab_ban(o, lai) {
  ngay_ban = ngay_ban || tt.toi.hom_nay;
  const d = await goi("/so-ban?ngay=" + ngay_ban);
  const cac_ch = [...new Map(d.dong.map((x) => [x.ma_chu_hang, x.ten_chu_hang])).entries()];
  if (ch_ban && !cac_ch.some(([m]) => m === ch_ban)) ch_ban = "";
  const dong = d.dong.filter((x) => !ch_ban || x.ma_chu_hang === ch_ban);
  const chua_ghi = cac_ch.filter(([m]) => d.dong.some((x) => x.ma_chu_hang === m && x.so_luong == null)).length;
  o.innerHTML = `<div class="the"><div class="hang-nut"><label class="o">Ngày<input type="date" id="ngay_ban" value="${e(ngay_ban)}" max="${e(tt.toi.hom_nay)}" style="width:auto"></label>
      ${cac_ch.length > 1 ? `<label class="o">Phiếu của chủ hàng<select id="ch_ban" style="width:auto"><option value="">Tất cả chủ hàng</option>${cac_ch.map(([m, t]) =>
        `<option value="${e(m)}" ${ch_ban === m ? "selected" : ""}>${e(t)}</option>`).join("")}</select></label>` : ""}
      <label class="o">Người lấy hàng (ghi vào lịch sử)<input id="nguoi_lay" maxlength="80" placeholder="${ch_ban ? "Ví dụ: chủ sạp hoặc người được nhờ" : "Tên người nhận hàng ra"}" style="width:auto"></label>
      <label class="hang-nut"><input type="checkbox" id="tru_ton" checked> Tự trừ tồn kho (lấy lô gần hết hạn trước)</label></div>
    ${o_quet("quet_ban", "Quét mã từng gói chủ hàng lấy ra: mỗi lần quét cộng 1")}
    ${cac_ch.length > 1 && chua_ghi ? `<p class="phu">${chua_ghi}/${cac_ch.length} chủ hàng còn mặt hàng chưa ghi ngày này. Ghi theo từng chủ hàng giống phiếu xuất kho: chọn chủ hàng, điền, lưu.</p>` : ""}
    <div class="cuon"><table><tr><th>Mặt hàng</th><th class="so">Tồn trong sổ</th><th>Đã xuất / bán</th><th>Hôm đó hết hàng?</th></tr>
    ${dong.map((x, i) => `${cac_ch.length > 1 && !ch_ban && (i === 0 || dong[i - 1].ma_chu_hang !== x.ma_chu_hang) ? `<tr class="nhom-ch"><td colspan="4"><b>${e(x.ten_chu_hang)}</b></td></tr>` : ""}
      <tr data-ma="${e(x.ma)}"><td><b>${e(x.ten)}</b></td><td class="so">${so(x.ton_kho)} ${e(x.don_vi)}</td>
      <td><input class="ngan" type="number" min="0" inputmode="numeric" value="${x.so_luong ?? ""}" placeholder="chưa ghi" aria-label="Đã xuất / bán ${e(x.ten)}"> ${e(x.don_vi)}</td>
      <td><input type="checkbox" ${x.het_hang ? "checked" : ""} aria-label="${e(x.ten)} hết hàng hôm đó"></td></tr>`).join("") || `<tr><td colspan="4" class="phu">Chưa có mặt hàng. Thêm ở thẻ "Mặt hàng".</td></tr>`}</table></div>
    <div class="hang-nut" style="margin-top:.75rem"><button class="nut" id="luu_ban">Lưu ${ch_ban ? "phiếu " + e(cac_ch.find(([m]) => m === ch_ban)[1]) : "số xuất / bán"} ngày ${ngay_ngan(ngay_ban)}</button></div>
    <p class="phu">Ô để trống = chưa ghi (app coi là thiếu số liệu, không coi là bán 0). Đánh dấu "hết hàng" để app không hiểu nhầm là khách không hỏi mua.</p></div>`;
  o.querySelector("#ngay_ban").onchange = (ev) => { ngay_ban = ev.target.value; lai(); };
  const cong_mot = (m) => {
    const tr = o.querySelector(`tr[data-ma="${CSS.escape(m.ma)}"]`);
    if (!tr) { bao(`${m.ten} là hàng của ${m.ten_chu_hang}: chọn phiếu của chủ hàng đó (hoặc Tất cả chủ hàng) rồi quét lại.`, true); return; }
    const o_so = tr.querySelector("input[type=number]");
    o_so.value = (Number(o_so.value) || 0) + 1;
    tr.classList.remove("vua-quet"); void tr.offsetWidth; tr.classList.add("vua-quet");
    tr.scrollIntoView({ block: "nearest" });
    o.querySelector("#quet_ban").focus();
  };
  gan_quet(o, "quet_ban", (ds) => {
    const thay = ds.filter((m) => o.querySelector(`tr[data-ma="${CSS.escape(m.ma)}"]`));
    if (thay.length === 1 || ds.length === 1) cong_mot(thay[0] || ds[0]); else hoi_chon(o, "quet_ban", thay.length ? thay : ds, cong_mot);
  });
  const chon_ch = o.querySelector("#ch_ban");
  if (chon_ch) chon_ch.onchange = () => { ch_ban = chon_ch.value; lai(); };
  o.querySelector("#luu_ban").onclick = async () => {
    const dong = [...o.querySelectorAll("tr[data-ma]")].map((tr) => ({ ma: tr.dataset.ma, so_luong: tr.querySelector("input[type=number]").value, het_hang: tr.querySelector("input[type=checkbox]").checked }));
    const r = await thu(() => goi("/so-ban", { method: "POST", body: { ngay: ngay_ban, dong, tru_ton: o.querySelector("#tru_ton").checked, nguoi_lay: o.querySelector("#nguoi_lay").value } }));
    if (r) { bao(`Đã lưu ${r.so_dong} dòng. Khuyến nghị sẽ được tính lại.`); lai(); }
  };
}

async function tab_ton(o, lai) {
  const [lo, dm] = await Promise.all([goi("/lo-hang"), goi("/danh-muc")]);
  o.innerHTML = `<div class="the"><h3>Thêm lô hàng (hàng mới về, hoặc kiểm kho lần đầu)</h3>
      ${o_quet("quet_lo", "Quét mã vạch để chọn mặt hàng")}
      <form class="bieu-mau" id="f_lo"><label class="o">Mặt hàng<select name="ma_mat_hang">${dm.mat_hang.map((m) => `<option value="${e(m.ma)}">${e(m.ten)}</option>`).join("")}</select></label>
        <label class="o">Số lượng<input name="so_luong" type="number" min="0" step="any" required></label>
        <label class="o">Hạn sử dụng (để trống: tính từ hôm nay)<input name="han_su_dung" type="date"></label>
        <div style="align-self:end"><button class="nut">Thêm lô</button></div></form></div>
    <h2>Các lô đang có (${lo.length})</h2>
    <div class="the cuon" style="padding:.3rem .6rem"><table><tr><th>Mặt hàng</th><th>Hạn dùng</th><th class="so">Còn</th><th>Số lượng trong sổ</th><th></th></tr>
    ${lo.map((b) => `<tr data-lo="${e(b.ma)}"><td><b>${e(b.ten)}</b></td><td>${ngay(b.han_su_dung)}</td>
      <td class="so"><span class="nhan-mau ${b.con_ngay <= 0 ? "m-do" : b.con_ngay <= 7 ? "m-cam" : "m-xanh"}">${b.con_ngay <= 0 ? "quá hạn" : b.con_ngay + " ngày"}</span></td>
      <td><input class="ngan" type="number" min="0" step="any" value="${b.so_luong}" aria-label="Số lượng lô ${e(b.ten)}"> ${e(b.don_vi)}</td>
      <td><button class="nut phu2 nho">Lưu số đếm lại</button></td></tr>`).join("") || `<tr><td colspan="5" class="phu">Sổ tồn kho đang trống.</td></tr>`}</table></div>
    <p class="phu">Đếm lại thấy khác sổ thì sửa số rồi bấm lưu; nhập 0 để xoá lô (hàng hỏng, đã loại). Hàng nhận từ đơn ở bước ⑤ được tự thêm vào đây.</p>`;
  const chon_lo = (m) => { const f = o.querySelector("#f_lo"); f.ma_mat_hang.value = m.ma; f.so_luong.focus(); };
  gan_quet(o, "quet_lo", (ds) => (ds.length === 1 ? chon_lo(ds[0]) : hoi_chon(o, "quet_lo", ds, chon_lo)));
  o.querySelector("#f_lo").onsubmit = async (ev) => {
    ev.preventDefault();
    if (await thu(() => goi("/lo-hang", { method: "POST", body: doc_bieu_mau(ev.target) }), "Đã thêm lô") !== undefined) lai();
  };
  o.querySelectorAll("tr[data-lo] button").forEach((b) => (b.onclick = async () => {
    const tr = b.closest("tr");
    if (await thu(() => goi(`/lo-hang/${tr.dataset.lo}`, { method: "PUT", body: { so_luong: tr.querySelector("input").value } }), "Đã cập nhật tồn kho") !== undefined) lai();
  }));
}

const o_bang = (cot, dong) => `<div class="cuon"><table><tr>${cot.map((c) => `<th>${c}</th>`).join("")}</tr>${dong.join("")}</table></div>`;
const gt_hien = (v) => (v == null || v === "" ? "trống" : typeof v === "number" ? so(v) : e(v));
const vi_tri = (r) => (r.nguon ? `${e(r.nguon)}<br><small>file đã sắp xếp: ${e(r.sheet)} · dòng ${e(r.dong)}${r.cot ? " · cột " + e(r.cot) : ""}</small>`
  : [r.sheet, r.dong ? "dòng " + r.dong : "", r.cot ? "cột " + r.cot : ""].filter(Boolean).map(e).join(" · "));

/** Bảng "tên này là mặt hàng nào": app không đoán viết tắt hay tên riêng của sạp, để người dùng tự chỉ. */
const o_ghep_ten = (x) => (!(x.ten_la || []).length ? "" : `<h3>App chưa hiểu ${x.ten_la.length} tên — bạn chỉ giúp</h3>
  <p class="phu">Viết tắt ('banh TT') hay tên riêng của sạp thì app không tự đoán. Chọn mặt hàng tương ứng rồi bấm <b>Áp dụng</b>.
    Để trống nghĩa là tên đó vẫn còn lỗi. Lựa chọn của bạn được ghi vào nhật ký.</p>
  ${o_bang(["Tên trong file", "Số dòng", "Là mặt hàng"], x.ten_la.map((t) => `<tr><td><b>${e(t.ten)}</b></td><td class="so">${so(t.so_dong)}</td>
    <td><select data-ghep="${e(t.ten)}" aria-label="Mặt hàng ứng với ${e(t.ten)}"><option value="">— chọn —</option>
      ${(x.mat_hang_chon || []).map((m) => `<option value="${e(m)}"${x.ghep_dang_dung && x.ghep_dang_dung[t.ten] === m ? " selected" : ""}>${e(m)}</option>`).join("")}</select></td></tr>`))}
  <div class="hang-nut" style="margin-top:.6rem"><button class="nut phu2 nho" data-ap-ghep>Áp dụng</button></div>`);

/** Bản xem trước của một file: lỗi có vị trí, hoặc những gì sẽ được ghi. Không có gì được ghi ở bước này. */
export function ve_xem_truoc(x, cho_ghep = false) {
  if (x.loi.length) return `<div class="bao loi"><b>File có ${x.loi.length} lỗi nên chưa nhập được.</b> Sửa trong file rồi chọn lại file.</div>
    ${cho_ghep ? o_ghep_ten(x) : ""}
    ${o_bang(["Ở đâu", "Lỗi"], x.loi.slice(0, 200).map((r) => `<tr><td style="white-space:nowrap">${vi_tri(r) || "–"}</td><td>${e(r.noi_dung)}</td></tr>`))}
    ${x.loi.length > 200 ? `<p class="phu">… và ${x.loi.length - 200} lỗi khác.</p>` : ""}`;
  const phan = [];
  if (x.mat_hang_moi.length) phan.push(`<h3>Tạo ${x.mat_hang_moi.length} mặt hàng mới</h3>` + o_bang(["Dòng", "Mặt hàng", "Chủ hàng", "Nhà cung cấp", "Giá vốn", "Hạn dùng", "Mã vạch"],
    x.mat_hang_moi.map((m) => `<tr><td>${e(m.dong || "–")}</td><td><b>${e(m.ten)}</b></td><td>${e(m.chu_hang || "chủ hàng đầu tiên")}</td><td>${e(m.ncc || "nhà cung cấp đầu tiên")}</td>
      <td class="so">${m.gia_von == null ? "mặc định" : tien(m.gia_von)}</td><td class="so">${m.han_dung_ngay == null ? "mặc định" : m.han_dung_ngay + " ngày"}</td><td>${e(m.ma_vach || "–")}</td></tr>`)));
  if (x.mat_hang_sua.length) phan.push(`<h3>Sửa ${x.mat_hang_sua.length} mặt hàng</h3>` + o_bang(["Ở đâu", "Mặt hàng", "Mục", "Cũ → Mới"],
    x.mat_hang_sua.flatMap((m) => m.thay_doi.map((t, i) => `<tr><td>${i ? "" : "Mặt hàng · dòng " + e(m.dong)}</td><td>${i ? "" : `<b>${e(m.ten)}</b>`}</td><td>${e(t.truong)}</td>
      <td>${gt_hien(t.cu)} → <b>${gt_hien(t.moi)}</b></td></tr>`))));
  if (x.doanh_so.length) phan.push(`<h3>Ghi số xuất / bán cho ${x.doanh_so.length} mặt hàng</h3>` + o_bang(["Mặt hàng", "Số ngày", "Từ → đến", "Tổng", "Ghi đè ngày đã có số", "Sổ bán sau khi nhập"],
    x.doanh_so.map((b) => `<tr><td><b>${e(b.ten)}</b></td><td class="so">${so(b.so_ngay)}</td><td>${ngay(b.tu)} → ${ngay(b.den)}</td><td class="so">${so(b.tong)}</td>
      <td class="so">${b.ghi_de ? `<span class="nhan-mau m-cam">${so(b.ghi_de)} ngày</span>` : "–"}</td><td class="so">${so(b.so_ngay_sau)} ngày</td></tr>`)));
  if (x.ton_kho.length) phan.push(`<h3>Thay tồn kho của ${x.ton_kho.length} mặt hàng (số đếm lại)</h3>` + o_bang(["Mặt hàng", "Tồn trong app", "Tồn theo file", "Số lô"],
    x.ton_kho.map((t) => `<tr><td><b>${e(t.ten)}</b></td><td class="so">${so(t.cu)}</td><td class="so"><b>${so(t.moi)}</b></td><td class="so">${so(t.so_lo)}</td></tr>`)));
  return `<div class="bao tin"><b>Xem trước:</b> chưa có gì được ghi. Kiểm tra rồi bấm <b>Nhập vào app</b>.${x.dang === "doanh_so" ? " File không theo mẫu nên chỉ đọc được số bán." : ""}</div>
    ${x.canh_bao.map((c) => `<div class="bao canh">${e(c)}</div>`).join("")}${phan.join("")}`;
}

/** Dưới bảng sửa trực tiếp: còn lỗi thì liệt kê (bấm để tới ô đó); hết lỗi thì là bản xem trước những gì sẽ ghi. */
function ve_tom_bang(xem) {
  if (!xem.loi.length) return ve_xem_truoc(xem);
  const o_loi = xem.loi.filter((x) => x.id), chung = xem.loi.filter((x) => !x.id);
  return `<div class="bao loi"><b>Bảng còn ${so(xem.loi.length)} lỗi nên chưa nhập được.</b> Sửa ngay trong bảng (ô đỏ) rồi bấm <b>Kiểm tra lại</b>.</div>
    ${chung.map((x) => `<div class="bao loi">${vi_tri(x) ? vi_tri(x) + ": " : ""}${e(x.noi_dung)}</div>`).join("")}
    ${o_loi.length ? `<details class="the" style="margin-top:.6rem"><summary>Danh sách lỗi (${so(o_loi.length)})</summary>
      ${o_bang(["Trong file gốc", "Lỗi", ""], o_loi.slice(0, 200).map((x, i) => `<tr><td>${e(x.nguon || "Dòng thêm tay")}</td><td>${e(x.noi_dung)}</td>
        <td><button class="nut phu2 nho" data-di="${i}">Sửa ô này</button></td></tr>`))}
      ${o_loi.length > 200 ? `<p class="phu">… và ${so(o_loi.length - 200)} lỗi khác.</p>` : ""}</details>` : ""}`;
}

/** Kết quả AI sắp xếp file: các chỗ AI đổi (bỏ chọn được ghép tên / bỏ dòng) + BẢNG SỬA TRỰC TIẾP (bang_sua.js).
 * Từ lúc người dùng sửa một ô, bảng là bản chính: khoá lựa chọn của AI, phải Kiểm tra lại trước khi nhập. Chưa ghi gì cho tới khi bấm Nhập. */
function ve_ai(o, r, than, ten_file, xong) {
  const bo_qua = new Set(r.thay_doi.filter((t) => !t.dong_y).map((t) => t.id));
  const goi_ke_hoach = () => ({ ...than, ke_hoach: r.ke_hoach, bo_qua: [...bo_qua] });
  let xem = r.xem, can_kiem = false;
  o.innerHTML = `<h3 style="margin-top:1rem">AI đề xuất cách sắp xếp</h3>
    ${r.ghi_chu_ai ? `<div class="bao tin">✦ ${e(r.ghi_chu_ai)}</div>` : ""}${r.ghi_chu.map((c) => `<div class="bao canh">${e(c)}</div>`).join("")}
    <details class="the" style="margin-top:.6rem"><summary><b>${so(r.so_thay_doi)} chỗ AI đổi</b>${Object.entries(r.dem_thay_doi).map(([k, n]) => ` · ${e(k)}: ${so(n)}`).join("")}.
      Bấm để xem danh sách, bỏ chọn chỗ ghép tên hoặc bỏ dòng mà bạn không đồng ý.</summary>
      <p class="phu" id="khoa_doi" hidden>Bạn đã sửa bảng nên không đổi lựa chọn của AI ở đây được nữa. Muốn đổi thì bấm <b>Bắt đầu lại từ đề xuất AI</b>.</p>
      ${r.thay_doi.length ? `<div class="cuon" style="max-height:24rem"><table class="bang-cho-doi" aria-label="Các chỗ sẽ đổi, vị trí theo file gốc; ô đánh dấu là đồng ý">
        ${r.thay_doi.map((t) => `<tr><td>${t.bo_duoc ? `<input type="checkbox" data-doi="${e(t.id)}" ${bo_qua.has(t.id) ? "" : "checked"} aria-label="Đồng ý: ${e(t.ten_loai)} ${e(t.cu)}">` : `<span title="Chỉ đổi cách viết">✓</span>`}</td>
          <td><b>${e(t.ten_loai)}</b> · ${e(t.o_dau)}<br>${e(t.cu)} → <b>${e(t.moi)}</b><br><small class="phu">${e(t.ly_do)}</small></td></tr>`).join("")}</table></div>
        ${r.so_thay_doi > r.thay_doi.length ? `<p class="phu">Chỉ hiện ${r.thay_doi.length} chỗ đầu; các ô AI đổi được tô vàng trong bảng.</p>` : ""}` : `<p class="phu">AI không đổi ô nào.</p>`}
      <div class="hang-nut" style="margin-top:.6rem"><button class="nut phu2 nho" id="ap_lai" hidden>Áp dụng lựa chọn</button></div></details>
    <h3 style="margin-top:1rem">Bảng sau khi sắp xếp: sửa trực tiếp</h3>
    <p class="phu">Chưa có gì được ghi. Sửa thẳng vào ô (chọn chủ hàng, nhà cung cấp, mặt hàng trong danh sách gợi ý), bỏ dòng không cần, thêm dòng còn thiếu.
      Sửa xong bấm <b>Kiểm tra lại</b>; hết lỗi mới nhập được. Ô bạn sửa tay được ghi vào nhật ký.</p>
    <div id="bs"></div>
    <div class="hang-nut" style="margin-top:1rem"><button class="nut" id="kiem_lai" hidden>Kiểm tra lại</button>
      <button class="nut" id="nhap_ai">Nhập vào app</button><button class="nut phu2" id="tai_ai">Tải bảng về (.xlsx)</button>
      <button class="nut phu2" id="lam_lai" hidden>Bắt đầu lại từ đề xuất AI</button></div>
    <div id="tom_bang"></div>`;
  const nut = (id) => o.querySelector("#" + id);
  const bs = mo_bang_sua(o.querySelector("#bs"), { bang: r.bang, cot: r.cot_bang, danh_sach: r.danh_sach, xem }, () => {
    if (can_kiem) return;
    can_kiem = true;                                                 // bảng đã khác lần kiểm: phải kiểm lại trước khi nhập
    nut("kiem_lai").hidden = false; nut("lam_lai").hidden = false; nut("khoa_doi").hidden = false; nut("ap_lai").hidden = true;
    o.querySelectorAll("[data-doi]").forEach((c) => (c.disabled = true));
    dat_nut_nhap();
  });
  const dat_nut_nhap = () => {
    const n = nut("nhap_ai");
    n.disabled = can_kiem || !xem.co_the_nhap;
    n.title = can_kiem ? "Bấm Kiểm tra lại trước" : xem.co_the_nhap ? "" : "Bảng còn lỗi";
  };
  const ve_tom = () => {
    const t = nut("tom_bang");
    t.innerHTML = ve_tom_bang(xem);
    const o_loi = xem.loi.filter((x) => x.id);
    t.querySelectorAll("[data-di]").forEach((b) => (b.onclick = () => bs.di_toi(o_loi[b.dataset.di].id, o_loi[b.dataset.di].khoa)));
    dat_nut_nhap();
  };
  ve_tom();
  o.querySelectorAll("[data-doi]").forEach((c) => (c.onchange = () => {
    if (c.checked) bo_qua.delete(c.dataset.doi); else bo_qua.add(c.dataset.doi);
    nut("ap_lai").hidden = false;
    nut("nhap_ai").disabled = true;                                  // phải xem lại kết quả trước khi nhập
  }));
  nut("ap_lai").onclick = async () => {
    const moi = await thu(() => goi("/nhap-file/ke-hoach", { method: "POST", body: goi_ke_hoach() }));
    if (moi) ve_ai(o, moi, than, ten_file, xong);
  };
  nut("kiem_lai").onclick = async () => {
    const moi = await thu(() => goi("/nhap-file/bang/kiem", { method: "POST", body: { bang: bs.lay_bang() } }));
    if (!moi) return;
    xem = moi;
    can_kiem = false;
    nut("kiem_lai").hidden = true;
    bs.dat_xem(xem);
    ve_tom();
    bao(xem.loi.length ? `Còn ${xem.loi.length} lỗi` : "Hết lỗi, có thể nhập");
  };
  nut("lam_lai").onclick = () => { if (window.confirm("Bỏ mọi chỗ bạn đã sửa trong bảng, quay về bảng AI sắp xếp?")) ve_ai(o, r, than, ten_file, xong); };
  nut("tai_ai").onclick = () => thu(() => tai_ve("/nhap-file/bang/tai", "banh-keo-cho-file-da-sap-xep.xlsx", { bang: bs.lay_bang() }), "Đã tải bảng");
  nut("nhap_ai").onclick = async () => {
    const n = nut("nhap_ai");
    n.disabled = true;
    const kq = await thu(() => goi("/nhap-file/bang/nhap", { method: "POST", body: { ...goi_ke_hoach(), bang: bs.lay_bang() } }));
    if (!kq) { dat_nut_nhap(); return; }
    o.innerHTML = `<div class="bao tin" style="margin-top:1rem"><b>Đã nhập ${e(ten_file)} (AI sắp xếp, bạn đã duyệt${bs.da_sua() ? " và sửa" : ""}):</b> ${kq.mat_hang_moi.length} mặt hàng mới,
      ${so(kq.so_mat_hang_sua || 0)} mặt hàng sửa, ${so(kq.so_ngay)} ngày số bán, ${so(kq.so_lo || 0)} lô. Các chỗ đổi được lưu ở <a href="#/lich-su">Lịch sử giao dịch</a>.</div>
      ${(kq.canh_bao || []).map((c) => `<div class="bao canh">${e(c)}</div>`).join("")}`;
    xong();
  };
}

async function tab_tep(o) {
  o.innerHTML = `<div class="luoi c2">
    <div class="the"><h3>1. Tải file mẫu</h3>
      <p>File Excel riêng cho kho của bạn, gồm các sheet <b>Doanh số</b>, <b>Mặt hàng</b> (đã điền sẵn hàng đang có), <b>Tồn kho</b> và một sheet hướng dẫn.
        Ô chủ hàng, nhà cung cấp có sẵn danh sách để chọn.</p>
      <button class="nut" id="tai_mau">Tải file mẫu (.xlsx)</button></div>
    <div class="the"><h3>2. Tải file đã điền lên</h3>
      <p>App đọc và cho <b>xem trước</b> những gì sẽ được ghi. Lỗi ghi rõ sheet, dòng, cột. Bạn bấm <b>Nhập vào app</b> thì mới ghi.</p>
      <input type="file" id="tep" accept=".xlsx,.xls,.csv"></div></div>
    <div id="kq_tep"></div>
    <details class="the" style="margin-top:1rem"><summary>File doanh số kiểu cũ (CSV, một sheet) vẫn dùng được</summary>
      <p>File xuất từ phần mềm bán hàng có thể ở dạng dài hoặc dạng rộng, cần ít nhất 60 ngày. Mặt hàng mới sẽ nhận giá và hạn dùng mặc định, nên dùng file mẫu thì tốt hơn.</p>
      <div class="luoi c2"><div><b>Dạng dài</b><div class="cong-thuc">ngay,mat_hang,so_luong_ban
2026-01-01,Kẹo dừa,18
2026-01-01,Bánh pía,10</div></div>
      <div><b>Dạng rộng</b><div class="cong-thuc">ngay,Kẹo dừa,Bánh pía
2026-01-01,18,10
2026-01-02,20,9</div></div></div></details>`;
  o.querySelector("#tai_mau").onclick = () => thu(() => tai_ve("/nhap-file/mau", "banh-keo-cho-file-mau.xlsx"), "Đã tải file mẫu");
  const kq = o.querySelector("#kq_tep"), chon = o.querySelector("#tep");
  chon.onchange = async () => {
    const f = chon.files[0];
    if (!f) return;
    if (f.size > 10 * 1024 * 1024) { kq.innerHTML = `<div class="bao loi">File lớn hơn 10 MB. Hãy bỏ các sheet không cần, hoặc chia nhỏ theo tháng.</div>`; return; }
    kq.innerHTML = `<p class="phu">Đang đọc và kiểm tra file…</p>`;
    const than = { ten_file: f.name, noi_dung_b64: await doc_tep_b64(f) };
    let ghep = {};                                                   // {tên trong file: tên mặt hàng} do người dùng chỉ
    const xem = async () => {
      let x;
      try { x = await goi("/nhap-file/xem-truoc", { method: "POST", body: { ...than, ghep_ten: ghep } }); }
      catch (loi) { kq.innerHTML = `<div class="bao loi">${e(loi.message)}</div>`; return; }
      ve_kq({ ...x, ghep_dang_dung: ghep });
    };
    const ve_kq = (x) => {
      kq.innerHTML = `<div class="the" style="margin-top:1rem"><h2 style="margin-top:0">${e(f.name)}</h2>${ve_xem_truoc(x, true)}
        <div class="hang-nut" style="margin-top:1rem">${x.co_the_nhap ? `<button class="nut" id="nhap_that">Nhập vào app</button>` : ""}<button class="nut phu2" id="bo_tep">Chọn file khác</button></div></div>
        <div class="the" style="margin-top:1rem"><h3>File chưa theo mẫu hoặc còn lỗi?</h3>
          ${co("ai") ? `<p>AI đọc phần đầu file, đoán cột nào là ngày, mặt hàng, số lượng, dòng nào là dòng tổng, tên nào trùng với hàng đã có.
            App làm theo bằng công thức và <b>liệt kê từng chỗ sẽ đổi</b> kèm vị trí. Bạn bỏ chọn chỗ không đồng ý, rồi mới nhập hoặc tải file đã sắp xếp về.</p>
            <p class="phu">Chỉ phần đầu file (khoảng 25 dòng) và các tên hay gặp được gửi tới dịch vụ AI bên ngoài. Tính 1 lượt AI và số token thật đã dùng.</p>
            ${o_muc_ai()}
            <button class="nut phu2" id="ai_sap_xep">✦ Nhờ AI sắp xếp file</button>` : khoa_goi("AI sắp xếp file lộn xộn về đúng mẫu")}
          <div id="kq_ai"></div></div>`;
      const nut_ai = kq.querySelector("#ai_sap_xep");
      if (nut_ai) lam_moi_muc_ai();                                  // hiện mức AI còn lại ngay cạnh nút
      if (nut_ai) nut_ai.onclick = async () => {
        nut_ai.disabled = true;
        kq.querySelector("#kq_ai").innerHTML = `<p class="phu">AI đang đọc file…</p>`;
        try {
          const r = await goi("/nhap-file/ai-sap-xep", { method: "POST", body: than });
          if (r.loi) { kq.querySelector("#kq_ai").innerHTML = `<div class="bao canh">${e(r.loi)}</div>`; return; }
          if (!r.bang) {                                             // giao diện mới, máy chủ còn chạy bản cũ (chưa khởi động lại)
            kq.querySelector("#kq_ai").innerHTML = `<div class="bao loi">Máy chủ đang chạy bản cũ nên chưa có bảng sửa trực tiếp. Hãy khởi động lại máy chủ rồi chọn lại file.</div>`;
            return;
          }
          ve_ai(kq.querySelector("#kq_ai"), r, than, f.name, () => { chon.value = ""; });
        } catch (loi) { kq.querySelector("#kq_ai").innerHTML = `<div class="bao loi">${e(loi.message)}</div>`; } finally { nut_ai.disabled = false; }
      };
      kq.querySelector("#bo_tep").onclick = () => { chon.value = ""; kq.innerHTML = ""; chon.click(); };
      const nut_ghep = kq.querySelector("[data-ap-ghep]");
      if (nut_ghep) nut_ghep.onclick = async () => {
        nut_ghep.disabled = true;
        ghep = {};
        kq.querySelectorAll("[data-ghep]").forEach((o2) => { if (o2.value) ghep[o2.dataset.ghep] = o2.value; });
        await xem();
      };
      const nut = kq.querySelector("#nhap_that");
      if (nut) nut.onclick = async () => {
        nut.disabled = true;
        const r = await thu(() => goi("/nhap-file/nhap", { method: "POST", body: { ...than, ghep_ten: ghep } }));
        if (!r) { nut.disabled = false; return; }
        kq.innerHTML = `<div class="bao tin" style="margin-top:1rem"><b>Đã nhập ${e(f.name)}:</b> ${r.mat_hang_moi.length} mặt hàng mới, ${so(r.so_mat_hang_sua || 0)} mặt hàng sửa,
          ${so(r.so_ngay)} ngày số bán, ${so(r.so_lo || 0)} lô tồn kho. Khuyến nghị đã được tính lại. Chi tiết ở <a href="#/lich-su">Lịch sử giao dịch</a>.</div>
          ${(r.canh_bao || []).map((c) => `<div class="bao canh">${e(c)}</div>`).join("")}`;
        chon.value = "";
      };
    };
    await xem();
  };
}

// ---------- danh mục: mặt hàng, nhà cung cấp, chủ hàng ----------
const o_nhap = (nhan, ten, gt, them = "") => `<label class="o">${nhan}<input name="${ten}" value="${e(gt ?? "")}" ${them}></label>`;

async function tab_mat_hang(o, lai) {
  const dm = await goi("/danh-muc");
  const ten = (ds, ma) => (ds.find((x) => x.ma === ma) || {}).ten || "?";
  o.innerHTML = `<div class="bao tin">Ngành: <b>${e(dm.nganh.ten)}</b> · sự kiện mùa vụ: ${dm.nganh.su_kien.map(e).join(", ")}. ${e(dm.nganh.rang_buoc)}</div>
    <div class="hang-nut"><button class="nut" id="them_mh">+ Thêm mặt hàng</button></div>
    <div class="the cuon" style="margin-top:.75rem;padding:.3rem .6rem"><table>
      <tr><th>Mặt hàng</th><th>Của ai</th><th>Nhập từ</th><th>Mã vạch</th><th class="so">Giá vốn</th><th class="so">Hạn dùng</th><th class="so">Mức yên tâm</th><th></th></tr>
      ${dm.mat_hang.map((m) => `<tr><td><b>${e(m.ten)}</b>${m.can_bo_sung ? `<br><span class="nhan-mau m-cam">cần sửa thông số</span>` : ""}</td><td>${e(ten(dm.chu_hang, m.ma_chu_hang))}</td><td>${e(ten(dm.nha_cung_cap, m.ma_ncc))}</td><td>${m.ma_vach ? `<code>${e(m.ma_vach)}</code>` : "–"}</td>
        <td class="so">${tien(m.gia_von)}</td><td class="so">${so(m.han_dung_ngay)} ngày</td><td class="so">${so(m.muc_phuc_vu * 100)}%</td>
        <td><button class="nut phu2 nho" data-sua="${e(m.ma)}">Sửa</button></td></tr>`).join("") || `<tr><td colspan="8" class="phu">Chưa có mặt hàng nào.</td></tr>`}</table></div>`;
  const mo = (m) => {
    const md = dm.mac_dinh, ul = (m && m.uoc_luong) || ["", "", ""];
    const chon = (nhan, t, ds, gt) => `<label class="o">${nhan}<select name="${t}">${ds.map((x) => `<option value="${e(x.ma)}" ${x.ma === gt ? "selected" : ""}>${e(x.ten)}</option>`).join("")}</select></label>`;
    const ngan = mo_ngan(`<h2 style="margin-top:0">${m ? "Sửa mặt hàng" : "Thêm mặt hàng"}</h2><form id="f_mh">
      <h3>Thông tin cơ bản</h3><div class="bieu-mau">${o_nhap("Tên mặt hàng", "ten", m?.ten, "required")}${o_nhap("Đơn vị (gói, hộp, cái…)", "don_vi", m?.don_vi ?? "gói")}
        ${chon("Hàng này của ai", "ma_chu_hang", dm.chu_hang, m?.ma_chu_hang)}${chon("Nhập từ nhà cung cấp", "ma_ncc", dm.nha_cung_cap, m?.ma_ncc)}
        ${o_nhap("Giá vốn (đ)", "gia_von", m?.gia_von, 'type="number" min="1" required')}${o_nhap("Giá bán (đ)", "gia_ban", m?.gia_ban, 'type="number" min="0"')}
        ${o_nhap("Hạn dùng (ngày)", "han_dung_ngay", m?.han_dung_ngay ?? md.han_dung_ngay, 'type="number" min="1"')}${o_nhap("Quy cách (mua theo bội số)", "quy_cach", m?.quy_cach ?? 1, 'type="number" min="1"')}
        ${o_nhap("Mã vạch (tuỳ chọn: bấm vào ô rồi quét)", "ma_vach", m?.ma_vach, 'inputmode="numeric" autocomplete="off"')}</div>
      <h3 style="margin-top:1rem">Chưa có số bán? Nhập ước lượng bán mỗi ngày</h3><div class="bieu-mau">
        ${o_nhap("Ngày ít nhất", "ul0", ul[0], 'type="number" min="0" step="any"')}${o_nhap("Ngày thường", "ul1", ul[1], 'type="number" min="0" step="any"')}${o_nhap("Ngày nhiều nhất", "ul2", ul[2], 'type="number" min="0" step="any"')}</div>
      <details><summary>Thông số nâng cao (có sẵn giá trị mặc định của ngành)</summary><div class="bieu-mau">
        ${o_nhap("Chi phí mỗi lần đặt hàng (đ): xe, công đi lấy", "chi_phi_dat_hang", m?.chi_phi_dat_hang ?? md.chi_phi_dat_hang, 'type="number" min="1"')}
        ${o_nhap("Tỷ lệ giữ hàng mỗi năm (0,25 = 25% giá vốn)", "ty_le_giu_hang_nam", m?.ty_le_giu_hang_nam ?? md.ty_le_giu_hang_nam, 'type="number" step="0.01" min="0.01" max="2"')}
        ${o_nhap("Mức yên tâm không hết hàng (0,5–0,999)", "muc_phuc_vu", m?.muc_phuc_vu ?? md.muc_phuc_vu, 'type="number" step="0.001" min="0.5" max="0.999"')}
        ${o_nhap("Hệ số hạn dùng (0,5–0,85): chỉ nhập lượng bán kịp trong phần này của hạn", "alpha", m?.alpha ?? 0.6, 'type="number" step="0.05" min="0.5" max="0.85"')}
        ${o_nhap("Ngân sách tối đa mỗi lần đặt (đ, để trống nếu không giới hạn)", "ngan_sach", m?.ngan_sach, 'type="number" min="0"')}
        ${o_nhap("Hàng khách đã đặt giữ", "giu_cho", m?.giu_cho ?? 0, 'type="number" min="0" step="any"')}</div></details>
      <div class="hang-nut" style="margin-top:1rem"><button class="nut">Lưu</button>${m ? `<button type="button" class="nut nguy" id="xoa_mh">Xoá mặt hàng</button>` : ""}</div></form>`);
    ngan.querySelector("#f_mh").onsubmit = async (ev) => {
      ev.preventDefault();
      const d = doc_bieu_mau(ev.target);
      d.uoc_luong = d.ul0 || d.ul1 || d.ul2 ? [d.ul0, d.ul1, d.ul2] : null;
      ["ul0", "ul1", "ul2"].forEach((k) => delete d[k]);
      const r = await thu(() => goi(m ? `/mat-hang/${m.ma}` : "/mat-hang", { method: m ? "PUT" : "POST", body: d }), "Đã lưu mặt hàng");
      if (r) { dong_ngan(); lai(); }
    };
    const xoa = ngan.querySelector("#xoa_mh");
    if (xoa) xoa.onclick = async () => {
      if (!window.confirm(`Xoá "${m.ten}" cùng toàn bộ số bán và tồn kho của nó? Không khôi phục được.`)) return;
      if (await thu(() => goi(`/mat-hang/${m.ma}`, { method: "DELETE" }), "Đã xoá") !== undefined) { dong_ngan(); lai(); }
    };
  };
  o.querySelector("#them_mh").onclick = () => (dm.chu_hang.length && dm.nha_cung_cap.length ? mo(null) : bao("Hãy thêm ít nhất một chủ hàng và một nhà cung cấp trước.", true));
  o.querySelectorAll("[data-sua]").forEach((b) => (b.onclick = () => mo(dm.mat_hang.find((m) => m.ma === b.dataset.sua))));
}

/** Bảng + biểu mẫu chung cho hai danh mục đơn giản: nhà cung cấp và chủ hàng. */
function danh_muc_don(o, lai, { ds, duong, ten_goi, cot, o_nhap_them }) {
  o.innerHTML = `<div class="hang-nut"><button class="nut" id="them">+ Thêm ${ten_goi}</button></div>
    <div class="the cuon" style="margin-top:.75rem;padding:.3rem .6rem"><table><tr><th>Tên</th>${cot.map((c) => `<th>${c[0]}</th>`).join("")}<th></th></tr>
    ${ds.map((x) => `<tr><td><b>${e(x.ten)}</b></td>${cot.map((c) => `<td>${c[1](x)}</td>`).join("")}<td><button class="nut phu2 nho" data-sua="${e(x.ma)}">Sửa</button></td></tr>`).join("") || `<tr><td colspan="9" class="phu">Chưa có ${ten_goi} nào.</td></tr>`}</table></div>`;
  const mo = (x) => {
    const ngan = mo_ngan(`<h2 style="margin-top:0">${x ? "Sửa" : "Thêm"} ${ten_goi}</h2><form><div class="bieu-mau">${o_nhap("Tên", "ten", x?.ten, "required")}${o_nhap_them(x)}</div>
      <div class="hang-nut" style="margin-top:1rem"><button class="nut">Lưu</button>${x ? `<button type="button" class="nut nguy" id="xoa">Xoá</button>` : ""}</div></form>`);
    ngan.querySelector("form").onsubmit = async (ev) => {
      ev.preventDefault();
      if (await thu(() => goi(x ? `/${duong}/${x.ma}` : `/${duong}`, { method: x ? "PUT" : "POST", body: doc_bieu_mau(ev.target) }), "Đã lưu")) { dong_ngan(); lai(); }
    };
    const xoa = ngan.querySelector("#xoa");
    if (xoa) xoa.onclick = async () => {
      if (window.confirm(`Xoá "${x.ten}"?`) && (await thu(() => goi(`/${duong}/${x.ma}`, { method: "DELETE" }), "Đã xoá")) !== undefined) { dong_ngan(); lai(); }
    };
  };
  o.querySelector("#them").onclick = () => mo(null);
  o.querySelectorAll("[data-sua]").forEach((b) => (b.onclick = () => mo(ds.find((x) => x.ma === b.dataset.sua))));
}

async function tab_ncc(o, lai) {
  const dm = await goi("/danh-muc");
  danh_muc_don(o, lai, { ds: dm.nha_cung_cap, duong: "nha-cung-cap", ten_goi: "nhà cung cấp",
    cot: [["Số ngày hàng về (bạn nhập)", (x) => `${so(x.lead_time_ngay, 1)} ± ${so(x.do_lech_lead_time, 1)} ngày`],
      ["App đang dùng", (x) => `${so(x.do_duoc.tb, 1)} ± ${so(x.do_duoc.do_lech, 1)} ngày<br><small>${x.do_duoc.so_lan ? "từ " + x.do_duoc.so_lan + " lần giao đã ghi" : "chưa có lần giao nào"}</small>`],
      ["Liên hệ", (x) => e(x.lien_he)]],
    o_nhap_them: (x) => o_nhap("Số ngày hàng về (thường)", "lead_time_ngay", x?.lead_time_ngay ?? dm.mac_dinh.lead_time_ngay, 'type="number" step="0.5" min="0.5" required')
      + o_nhap("Sớm muộn khoảng mấy ngày (±)", "do_lech_lead_time", x?.do_lech_lead_time ?? dm.mac_dinh.do_lech_lead_time, 'type="number" step="0.1" min="0"') + o_nhap("Liên hệ (Zalo, điện thoại)", "lien_he", x?.lien_he) });
  o.insertAdjacentHTML("beforeend", `<p class="phu">Mỗi lần bạn bấm "Đã nhận đủ hàng" ở bước ⑤, app ghi lại số ngày hàng về thật. Dưới 5 lần giao thì app chưa tin số đo và trộn với số bạn nhập.</p>`);
}

async function tab_chu_hang(o, lai) {
  const [dm, mm] = await Promise.all([goi("/danh-muc"), co("chu_hang") ? goi("/ma-moi") : Promise.resolve({ ma_moi: [] })]);
  const ma_cua = Object.fromEntries(mm.ma_moi.map((m) => [m.ma_chu_hang, m]));
  const o_tk = (x) => x.la_chu_kho ? `<small>Chính bạn</small>` : x.co_tai_khoan ? `<span class="nhan-mau m-xanh">Đã có tài khoản</span>`
    : !co("chu_hang") ? `<small>Gói Nâng cao</small>`
    : ma_cua[x.ma] ? `<code class="ma-moi">${e(ma_cua[x.ma].ma)}</code><br><small>hết hạn ${ngay(ma_cua[x.ma].het_han)}</small>
        <div class="hang-nut"><button class="nut phu2 nho" data-chep-ma="${e(ma_cua[x.ma].ma)}">Chép lời mời</button><button class="nut nguy nho" data-thu-hoi="${e(ma_cua[x.ma].ma)}">Thu hồi</button></div>`
    : `<button class="nut phu2 nho" data-moi="${e(x.ma)}">Tạo mã mời</button>`;
  danh_muc_don(o, lai, { ds: dm.chu_hang, duong: "chu-hang", ten_goi: "chủ hàng",
    cot: [["Số mặt hàng gửi kho", (x) => so(dm.mat_hang.filter((m) => m.ma_chu_hang === x.ma).length)], ["Điện thoại", (x) => e(x.dien_thoai)], ["Tài khoản xem hàng", o_tk]],
    o_nhap_them: (x) => o_nhap("Điện thoại", "dien_thoai", x?.dien_thoai) });
  o.insertAdjacentHTML("beforeend", `<p class="phu">Kho giữ hàng cho nhiều người thì mỗi mặt hàng phải ghi rõ của ai. Muốn chủ hàng tự xem phần hàng của họ: bấm <b>Tạo mã mời</b>,
    gửi mã cho họ; họ mở trang đăng nhập › "Bạn là chủ hàng và có mã mời?" để tạo tài khoản. Mã dùng một lần, hết hạn sau ${mm.ngay_hieu_luc || 7} ngày.</p>
    ${co("chu_hang") ? "" : khoa_goi("Tài khoản cho chủ hàng gửi kho")}`);
  const loi_moi = (ma) => `Mời bạn xem phần hàng gửi ở ${tt.toi.kho.ten} trên Bánh Kẹo Chợ. Mở ${location.origin}/#/dang-ky/${ma} (mã mời: ${ma}) để tạo tài khoản.`;
  o.querySelectorAll("[data-moi]").forEach((b) => (b.onclick = async () => {
    if (await thu(() => goi("/ma-moi", { method: "POST", body: { ma_chu_hang: b.dataset.moi } }), "Đã tạo mã mời") !== undefined) lai();
  }));
  o.querySelectorAll("[data-chep-ma]").forEach((b) => (b.onclick = () => chep(loi_moi(b.dataset.chepMa), "Đã chép lời mời. Gửi qua Zalo cho chủ hàng.")));
  o.querySelectorAll("[data-thu-hoi]").forEach((b) => (b.onclick = async () => {
    if (window.confirm("Thu hồi mã mời này?") && (await thu(() => goi(`/ma-moi/${b.dataset.thuHoi}`, { method: "DELETE" }), "Đã thu hồi")) !== undefined) lai();
  }));
}
