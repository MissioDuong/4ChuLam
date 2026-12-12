// MÀN HÌNH CỦA CÁC BÊN CÒN LẠI:
//   ve_chu_hang      chủ hàng gửi kho: XEM phần hàng của mình, DUYỆT đề xuất nhập hàng của mình (Đồng ý / Sửa số / Không đặt),
//                    gửi yêu cầu cho kho (cần nhập thêm, số tồn sai, việc khác)
//   ve_quan_tri      admin: khách, hạn gói, thống kê gói, nhắc (soạn tin) và gia hạn tay (không có số liệu kinh doanh của khách)
//   ve_thanh_toan    admin: yêu cầu mua gói chờ xác nhận tiền về, liên hệ gói Doanh nghiệp
//   mo_tin           ngăn kéo hiện tin nhắn soạn sẵn (dùng chung với màn hình Đơn hàng)
//   ve_nha_cung_cap  cổng nhà cung cấp qua liên kết: xác nhận đơn và ngày giao, không cần tài khoản
import { goi, e, so, tien, ngay, ngay_ngan, thu, bao, mo_ngan, the_ba_cau, tt, nay, rung, o_muc_ai } from "./nen_tang.js";
import { logo, TEN_APP } from "./bieu_tuong.js";
import { gan_chi_tiet } from "./chi_tiet.js";
import { o_quet, gan_quet, hoi_chon } from "./ma_vach.js";
import { HUONG_DAN } from "./huong_dan_noi_dung.js";

const MAU_DX = { cho_duyet: "m-cam", dong_y: "m-xanh", khong_dat: "m-do" };

/** Đề xuất nhập hàng kho gửi cho chủ sạp: mỗi dòng một thẻ, trả lời Đồng ý (sửa số được) hoặc Không đặt. */
function ve_de_xuat(ds) {
  if (!ds.length) return "";
  const cho = ds.filter((x) => x.duyet === "cho_duyet").length;
  return `<section id="de_xuat" class="${cho ? "can-lam" : ""}"><h2 style="margin-top:.2rem">${cho ? `Kho đề xuất nhập hàng · chờ bạn duyệt (${cho})` : "Đề xuất nhập hàng đã trả lời"}</h2>
    <p class="phu">Bạn quyết định: đồng ý (chỉnh số nếu muốn) hoặc không đặt. Kho chỉ đặt dòng bạn đồng ý, đổi ý được tới khi kho đặt hàng.</p>
    <div class="luoi c2">${ds.map((x) => `<div class="the the-de-xuat ${x.duyet === "cho_duyet" ? "" : "xong"}" data-dx="${e(x.ma_don)}|${e(x.ma_mat_hang)}">
      <div class="dau-the"><div><h3>${e(x.ten)}</h3><small>nhập từ ${e(x.ten_ncc)}${x.mua_kem ? " · mua kèm chuyến này" : ""}</small></div><span class="nhan-mau ${MAU_DX[x.duyet]}">${e(x.ten_duyet)}</span></div>
      <p>Kho đề xuất <b>${so(x.so_luong_de_xuat ?? x.so_luong)} ${e(x.don_vi || "")}</b>${x.dat_muon_nhat ? `, cần đặt chậm nhất <b class="${x.tre ? "chu-do" : ""}">${ngay(x.dat_muon_nhat)}</b>` : ""}.</p>
      ${x.ly_do ? `<p class="phu">Vì sao: ${e(x.ly_do)}</p>` : ""}
      ${x.lan_truoc_khong_dat && x.duyet === "cho_duyet" ? `<p class="phu">Lần trước (${ngay_ngan(x.lan_truoc_khong_dat.ngay)}) bạn không đặt mặt hàng này${x.lan_truoc_khong_dat.ly_do ? `: “${e(x.lan_truoc_khong_dat.ly_do)}”` : ""}. Kho đề xuất lại vì hàng vẫn tới mức cần nhập.</p>` : ""}
      ${x.duyet === "khong_dat" && x.ly_do_chu_hang ? `<p class="phu">Lý do bạn không đặt: “${e(x.ly_do_chu_hang)}”</p>` : ""}
      ${x.ghi_thay ? `<p class="phu">Kho đã ghi thay ý của bạn${x.ngay_quyet_dinh ? " ngày " + ngay_ngan(x.ngay_quyet_dinh) : ""}. Sai thì đổi ngay bên dưới.</p>` : ""}
      ${o_chinh_so(x)}
      <label class="o" style="margin-top:.5rem">Lý do nếu không đặt (tuỳ chọn)<input maxlength="200" data-ly-do placeholder="Ví dụ: còn hàng ở sạp"></label>
      <div class="hang-nut" style="margin-top:.7rem"><button class="nut" data-tra="dong_y">${x.duyet === "dong_y" ? "Lưu số mới" : "Đồng ý với số này"}</button>
        <button class="nut phu2" data-tra="khong_dat">Không đặt</button></div></div>`).join("")}</div></section>`;
}

/** Ô chỉnh số lượng cho chủ sạp: nút − / +, thanh kéo, nút chọn nhanh, cảnh báo khi quá ít / quá nhiều.
 *  Các mốc (bước theo quy cách, ít nhất, trần hạn dùng) do máy chủ tính; ở đây chỉ so sánh và nhân tiền để hiển thị. */
function o_chinh_so(x) {
  const m = x.muc || { buoc: 1, toi_da: Math.max(1, Math.ceil((x.so_luong_de_xuat ?? x.so_luong) * 2)) };
  const de_xuat = x.so_luong_de_xuat ?? x.so_luong, dv = e(x.don_vi || "");
  const nhanh = [["Ít nhất", m.toi_thieu], ["Kho đề xuất", de_xuat], ["Tối đa bán kịp hạn", m.tran_han_dung]].filter(([, v]) => v != null && v > 0);
  return `<div class="chinh-sl" data-buoc="${m.buoc}" data-toi-thieu="${m.toi_thieu ?? ""}" data-tran="${m.tran_han_dung ?? ""}" data-gia="${x.don_gia || 0}" data-dv="${dv}">
    <span class="o">Số lượng bạn muốn nhập</span>
    <div class="hang-sl"><button type="button" class="nut phu2" data-buoc-sl="-1" aria-label="Bớt ${m.buoc} ${dv}">−</button>
      <input type="number" min="0" step="${m.buoc}" inputmode="numeric" data-sl value="${x.so_luong}" aria-label="Số lượng ${e(x.ten)}">
      <button type="button" class="nut phu2" data-buoc-sl="1" aria-label="Thêm ${m.buoc} ${dv}">+</button><span class="phu">${dv}${m.buoc > 1 ? ` · mỗi lần ${so(m.buoc)}` : ""}</span></div>
    <input type="range" min="0" max="${Math.max(m.toi_da, x.so_luong)}" step="${m.buoc}" value="${x.so_luong}" data-keo aria-label="Kéo để chỉnh số lượng ${e(x.ten)}">
    <div class="hang-nut nhanh-sl">${nhanh.map(([t, v]) => `<button type="button" class="nut phu2 nho" data-dat-sl="${v}">${t}: ${so(v)}</button>`).join("")}</div>
    <p class="phu" data-tien-sl></p><div data-canh-sl></div></div>`;
}

function gan_chinh_so(el) {
  el.querySelectorAll(".chinh-sl").forEach((o) => {
    const o_so = o.querySelector("[data-sl]"), keo = o.querySelector("[data-keo]"), buoc = Number(o.dataset.buoc) || 1;
    const toi_thieu = o.dataset.toiThieu === "" ? null : Number(o.dataset.toiThieu), tran = o.dataset.tran === "" ? null : Number(o.dataset.tran);
    const cap_nhat = (v, huong = 0) => {
      const cu = Number(o_so.value) || 0;
      v = Math.max(0, Number(v) || 0);
      if (huong && v !== cu) nay(o_so, huong);
      o_so.value = v;
      if (v > Number(keo.max)) keo.max = v;
      keo.value = v;
      o.querySelector("[data-tien-sl]").textContent = `Ước tính ${tien(v * Number(o.dataset.gia))}`;
      const canh = v === 0 ? "Số 0 nghĩa là không nhập: bấm <b>Không đặt</b> thay vì Đồng ý."
        : toi_thieu != null && v < toi_thieu ? `Ít hơn ${so(toi_thieu)} ${e(o.dataset.dv)}: dễ hết hàng trước khi kịp nhập đợt sau.`
        : tran != null && tran > 0 && v > tran ? `Nhiều hơn ${so(tran)} ${e(o.dataset.dv)}: phần dư có thể hết hạn trước khi bán kịp.`
        : v % buoc ? `Hàng đóng theo ${so(buoc)} ${e(o.dataset.dv)} một kiện: nên chọn số chia hết cho ${so(buoc)}.` : "";
      o.querySelector("[data-canh-sl]").innerHTML = canh ? `<div class="bao canh">${canh}</div>` : "";
    };
    o_so.oninput = () => cap_nhat(o_so.value);
    keo.oninput = () => cap_nhat(keo.value);
    o.querySelectorAll("[data-buoc-sl]").forEach((b) => (b.onclick = () => {
      const huong = Number(b.dataset.buocSl), cu = Number(o_so.value) || 0;
      if (huong < 0 && cu <= 0) return rung(o_so);                      // đã là 0: rung nhẹ thay vì im lặng
      cap_nhat(cu + huong * buoc, huong);
    }));
    o.querySelectorAll("[data-dat-sl]").forEach((b) => (b.onclick = () => cap_nhat(b.dataset.datSl, Math.sign(Number(b.dataset.datSl) - (Number(o_so.value) || 0)))));
    cap_nhat(o_so.value);
  });
}

export async function ve_chu_hang(el) {
  const [d, dx, yc] = await Promise.all([goi("/tong-quan"), goi("/de-xuat-dat").catch(() => []), goi("/yeu-cau").catch(() => [])]), k = d.kpi;
  const cho_dx = new Map(dx.filter((x) => x.duyet === "cho_duyet").map((x) => [x.ma_mat_hang, x]));
  el.innerHTML = `<div class="dau-man chao"><div><h1>Chào ${e(tt.toi.ten)}</h1><p class="phu">Hôm nay ${ngay(d.hom_nay)} · phần hàng của bạn ở ${e(tt.toi.kho.ten)}</p></div></div>
    ${ve_de_xuat(dx)}
    <h2>Hàng của tôi ở kho</h2>
    <div class="dai-so">
      <div><span class="nhan">Mặt hàng của tôi</span><span class="so">${so(k.so_mat_hang)}</span></div>
      <div><span class="nhan">Nên nhập thêm</span><span class="so" style="color:${k.so_can_dat ? "var(--cam)" : "inherit"}">${so(k.so_can_dat)}</span></div>
      <div><span class="nhan">Tiền vốn nằm trong kho</span><span class="so">${tien(k.gia_tri_ton)}</span></div>
      <div><span class="nhan">Có thể mất vì hết hạn</span><span class="so">${tien(k.tien_co_the_mat)}</span></div>
    </div>
    ${o_quet("quet_ch", "Quét mã vạch để xem nhanh mặt hàng của bạn")}
    <div class="luoi c2">${d.mat_hang.map((m) => the_ba_cau(m, { nut: (cho_dx.has(m.ma) ? `<button class="nut nho" data-den-dx="${e(m.ma)}">Trả lời đề xuất nhập ${so(cho_dx.get(m.ma).so_luong)} ${e(m.don_vi)}</button>` : "")
      + (m.co_du_lieu ? `<button class="nut phu2 nho" data-ct="${e(m.ma)}">Xem chi tiết</button>` : "")
      + `<button class="nut phu2 nho" data-bao="${e(m.ma)}">Báo kho</button>` })).join("")
      || `<div class="the">Bạn chưa có mặt hàng nào trong kho này.</div>`}</div>
    <section class="the" id="o_yc" style="margin-top:1.2rem"><h2 style="margin-top:0">Gửi yêu cầu cho kho</h2>
      ${o_quet("quet_yc", "Quét mã vạch để chọn mặt hàng cho yêu cầu")}
      <form class="bieu-mau" id="f_yc"><label class="o">Việc<select name="loai"><option value="nhap_them">Cần nhập thêm</option><option value="sai_ton">Số tồn chưa đúng</option><option value="khac">Việc khác</option></select></label>
        <label class="o">Mặt hàng<select name="ma_mat_hang"><option value="">(không chọn)</option>${d.mat_hang.map((m) => `<option value="${e(m.ma)}">${e(m.ten)}</option>`).join("")}</select></label>
        <label class="o">Số lượng (nếu có)<input name="so_luong" type="number" min="0" step="any" inputmode="decimal"></label>
        <label class="o">Ghi chú<input name="noi_dung" maxlength="300" placeholder="Ví dụ: khách sỉ đặt trước Tết"></label>
        <div style="align-self:end"><button class="nut">Gửi cho kho</button></div></form>
      <p class="phu">Chủ kho nhận ngay ở chuông thông báo và trả lời: nhận đặt, không đặt hoặc đã xử lý. Câu trả lời hiện ở bảng dưới và ở chuông của bạn.</p>
      ${yc.length ? `<h3 style="margin-top:1rem">Yêu cầu đã gửi</h3><div class="cuon"><table><tr><th>Lúc gửi</th><th>Nội dung</th><th>Kho trả lời</th></tr>
        ${yc.slice(0, 15).map((x) => `<tr><td style="white-space:nowrap">${e((x.luc || "").slice(11, 16))} ${ngay_ngan((x.luc || "").slice(0, 10))}</td><td>${e(x.mo_ta || x.ten_loai)}</td>
          <td><span class="nhan-mau ${{ cho_xu_ly: "m-cam", da_nhan: "m-xanh", tu_choi: "m-do", da_xu_ly: "m-xam" }[x.trang_thai]}">${e(x.ten_trang_thai)}</span>${x.so_luong_nhan ? ` ${so(x.so_luong_nhan)}` : ""}
            ${x.tra_loi ? `<br><small>“${e(x.tra_loi)}”</small>` : ""}</td></tr>`).join("")}</table></div>` : ""}</section>
    <details class="hd-co-ban" ${localStorage.getItem("ss_da_xem_hd") ? "" : "open"}><summary>Hướng dẫn cơ bản <small class="phu">(đầy đủ ở mục <a href="#/huong-dan">Hướng dẫn sử dụng</a>)</small></summary><ol>
      <li><b>Màu của mỗi thẻ:</b> đỏ = đã hết hoặc gần hết, cam = nên nhập thêm, xanh = ổn, xám = chưa có số liệu.</li>
      <li><b>Việc nên làm</b> cho biết nên nhập thêm bao nhiêu và chậm nhất ngày nào. <b>Vì sao</b> nói lý do trong một dòng.</li>
      <li><b>Đề xuất nhập hàng</b>: khi kho gửi đề xuất, bạn nhận chuông 🔔 và thấy thẻ ở đầu trang. Bấm <b>Đồng ý</b> (sửa số nếu muốn) hoặc <b>Không đặt</b>: kho chỉ đặt những gì bạn đồng ý.</li>
      <li>Bấm <b>Xem chi tiết</b> để xem số đã bán, dự báo và các lô sắp hết hạn. Có máy quét hoặc điện thoại Android: quét mã vạch trên gói hàng ở ô <b>Quét</b> để mở thẳng mặt hàng đó.</li>
      <li>Thấy số tồn sai hoặc muốn nhập thêm hàng: bấm <b>Báo kho</b> trên thẻ mặt hàng, hoặc dùng ô <b>Gửi yêu cầu cho kho</b> bên dưới. Mọi lần hàng của bạn được nhập, xuất, kiểm kho đều có ở <a href="#/lich-su">Lịch sử hàng của tôi</a> và chuông 🔔.</li></ol></details>`;
  gan_chi_tiet(el);
  const f = el.querySelector("#f_yc");
  const mo = (m) => { location.hash = "#/mat-hang/" + m.ma; };                 // máy chủ chỉ trả hàng của chính chủ sạp này
  gan_quet(el, "quet_ch", (ds) => (ds.length === 1 ? mo(ds[0]) : hoi_chon(el, "quet_ch", ds, mo)));
  const chon_yc = (m) => { f.ma_mat_hang.value = m.ma; f.so_luong.focus(); };
  gan_quet(el, "quet_yc", (ds) => (ds.length === 1 ? chon_yc(ds[0]) : hoi_chon(el, "quet_yc", ds, chon_yc)));
  el.querySelectorAll("[data-bao]").forEach((b) => (b.onclick = () => {
    f.ma_mat_hang.value = b.dataset.bao; f.scrollIntoView({ behavior: "smooth", block: "center" }); f.so_luong.focus();
  }));
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const body = { loai: f.loai.value, ma_mat_hang: f.ma_mat_hang.value, so_luong: f.so_luong.value, noi_dung: f.noi_dung.value };
    if (await thu(() => goi("/yeu-cau-chu-hang", { method: "POST", body }), "Đã gửi yêu cầu cho kho") !== undefined) ve_chu_hang(el);
  };
  el.querySelectorAll("[data-den-dx]").forEach((b) => (b.onclick = () => {
    const the = [...el.querySelectorAll("[data-dx]")].find((x) => x.dataset.dx.endsWith("|" + b.dataset.denDx));
    the?.scrollIntoView({ behavior: "smooth", block: "center" });
    the?.querySelector("[data-sl]")?.focus();
  }));
  gan_chinh_so(el);
  el.querySelectorAll("[data-tra]").forEach((b) => (b.onclick = async () => {
    const the = b.closest("[data-dx]"), [ma_don, ma_mat_hang] = the.dataset.dx.split("|");
    const body = { ma_don, ma_mat_hang, quyet_dinh: b.dataset.tra, so_luong: the.querySelector("[data-sl]").value, ly_do: the.querySelector("[data-ly-do]").value };
    if (await thu(() => goi("/de-xuat-dat/tra-loi", { method: "POST", body }), b.dataset.tra === "dong_y" ? "Đã gửi: bạn đồng ý nhập" : "Đã gửi: bạn không đặt dòng này") !== undefined) ve_chu_hang(el);
  }));
  el.querySelector(".hd-co-ban").ontoggle = () => localStorage.setItem("ss_da_xem_hd", "1");
}

const TT_GOI = { het_han: ["m-do", "Đã hết hạn"], sap_het: ["m-cam", "Sắp hết hạn"], con_han: ["m-xanh", "Còn hạn"] };

async function chep(van_ban) {
  try { await navigator.clipboard.writeText(van_ban); bao("Đã chép tin nhắn. Dán vào Zalo để gửi."); } catch { window.prompt("Hãy chép:", van_ban); }
}

export async function ve_quan_tri(el) {
  const d = await goi("/quan-tri/khach"), ds = d.khach, tk = d.thong_ke;
  el.innerHTML = `<h1>Khách & gia hạn</h1><p class="phu">Hôm nay ${ngay(d.hom_nay)}. Ai đang dùng dịch vụ, gói nào, khi nào hết hạn. Khách tự mua gói ở trang Gói dịch vụ; yêu cầu chờ duyệt nằm ở màn hình <a href="#/thanh-toan">Thanh toán & liên hệ</a>.</p>
    ${tk.yeu_cau_cho ? `<div class="bao canh"><b>${tk.yeu_cau_cho} yêu cầu thanh toán</b> đang chờ bạn kiểm tra tiền về. <a href="#/thanh-toan">Xem ngay →</a></div>` : ""}
    <div class="luoi kpi">
      <div class="the"><div class="so">${tk.con_han}<small> / ${tk.so_khach}</small></div><div class="nhan">Khách còn hạn / tổng số</div></div>
      <div class="the"><div class="so">${tien(tk.doanh_thu_thang_uoc_tinh)}</div><div class="nhan">Doanh thu gói mỗi tháng (ước tính từ khách còn hạn)</div></div>
      <div class="the"><div class="so">${tien(tk.da_thu_thang_nay)}</div><div class="nhan">Đã xác nhận thu tháng này</div></div>
      <div class="the"><div class="so" style="color:var(--cam)">${ds.filter((k) => k.trang_thai === "sap_het").length}</div><div class="nhan">Hết hạn trong 14 ngày tới</div></div>
      <div class="the"><div class="so" style="color:var(--do)">${ds.filter((k) => k.trang_thai === "het_han").length}</div><div class="nhan">Đã hết hạn</div></div>
    </div>
    <p class="phu">Khách còn hạn theo gói: ${Object.entries(tk.theo_goi).map(([t, n]) => `${e(t)} <b>${n}</b>`).join(" · ")}</p>
    <h2>Danh sách khách (cần gia hạn xếp trước)</h2>
    <div class="the cuon" style="padding:.3rem .6rem"><table>
      <tr><th>Khách</th><th>Ngành</th><th>Gói</th><th>Hết hạn</th><th>Trạng thái</th><th class="so">Tài khoản</th><th class="so">Mặt hàng</th><th>Gia hạn tay</th></tr>
      ${ds.map((k) => `<tr data-kho="${e(k.ma_kho)}"><td><b>${e(k.ten)}</b><br><small>${e(k.chu)}</small></td><td>${e(k.nganh)}</td><td>${e(k.ten_goi)}</td>
        <td>${ngay(k.ngay_het_han)}<br><small>${k.con_ngay < 0 ? "quá " + -k.con_ngay + " ngày" : "còn " + k.con_ngay + " ngày"}</small></td>
        <td><span class="nhan-mau ${TT_GOI[k.trang_thai][0]}">${TT_GOI[k.trang_thai][1]}</span>${k.da_nhac ? `<br><small>Đã nhắc ${ngay(k.da_nhac)}</small>` : ""}</td>
        <td class="so">${k.so_tai_khoan}</td><td class="so">${k.so_mat_hang}</td>
        <td><div class="hang-nut"><select data-goi aria-label="Gói cho ${e(k.ten)}" style="width:auto;min-height:36px">${d.goi.map((g) => `<option value="${e(g.ma)}" ${g.ma === k.goi ? "selected" : ""}>${e(g.ten)}</option>`).join("")}</select>
          <select data-thang aria-label="Số tháng gia hạn cho ${e(k.ten)}" style="width:auto;min-height:36px"><option value="1">1 tháng</option><option value="3">3 tháng</option><option value="6">6 tháng</option><option value="12">12 tháng</option></select>
          <button class="nut nho" data-viec="gia_han">Gia hạn</button>
          ${k.trang_thai !== "con_han" ? `<button class="nut phu2 nho" data-viec="soan">Soạn tin nhắc</button><button class="nut phu2 nho" data-viec="nhac">Đã nhắc</button>` : ""}</div></td></tr>`).join("")}
    </table></div>
    <p class="phu">Gia hạn tay dùng cho trường hợp đặc biệt (gói Doanh nghiệp đã ký hợp đồng, tặng thêm ngày). Khách tự mua thì xác nhận ở màn hình Thanh toán.</p>
    <div class="bao tin" style="margin-top:1rem"><b>Quyền riêng tư:</b> màn hình này chỉ có thông tin gói dịch vụ và số lượng tài khoản, mặt hàng. Admin thấy số lượng hàng xuất / nhập trong nhật ký và báo cáo ngày để kiểm tra, nhưng không thấy giá vốn, giá bán hay giá trị tồn của khách.
      <br>Dữ liệu đang lưu ở: ${e(d.noi_luu)}.</div>`;
  el.querySelectorAll("[data-viec]").forEach((b) => (b.onclick = async () => {
    const tr = b.closest("tr"), ma = tr.dataset.kho, viec = b.dataset.viec;
    if (viec === "soan") {
      b.disabled = true;
      const r = await thu(() => goi(`/quan-tri/khach/${ma}/soan-nhac`, { method: "POST" }));
      b.disabled = false;
      if (r) mo_tin(r);
      return;
    }
    const ok = viec === "gia_han"
      ? await thu(() => goi(`/quan-tri/khach/${ma}/gia-han`, { method: "POST", body: { so_thang: tr.querySelector("[data-thang]").value, goi: tr.querySelector("[data-goi]").value } }), "Đã gia hạn")
      : await thu(() => goi(`/quan-tri/khach/${ma}/da-nhac`, { method: "POST" }), "Đã ghi nhận đã nhắc khách");
    if (ok !== undefined) ve_quan_tri(el);
  }));
}

/** Ngăn kéo hiện tin nhắn soạn sẵn (AI viết hoặc câu mẫu) để chép gửi Zalo. */
export function mo_tin(r) {
  const ngan = mo_ngan(`<h2 style="margin-top:0">Tin nhắn soạn sẵn</h2>
    <p class="phu">${r.nguon === "ai" ? "AI viết từ số liệu của app. Đọc lại trước khi gửi." : "Câu mẫu của app" + (r.loi ? ` (AI chưa dùng được: ${e(r.loi)})` : "") + "."} Bạn sửa được trực tiếp trong ô.</p>
    ${r.han_muc ? o_muc_ai() : ""}
    <textarea rows="9" style="width:100%">${e(r.van_ban)}</textarea>
    <div class="hang-nut" style="margin-top:.7rem"><button class="nut" id="chep_tin">Chép tin nhắn</button></div>`);
  ngan.querySelector("#chep_tin").onclick = () => chep(ngan.querySelector("textarea").value);
}

const MAU_YC = { cho_xac_nhan: "m-cam", da_xac_nhan: "m-xanh", tu_choi: "m-do" };

export async function ve_thanh_toan(el) {
  const d = await goi("/quan-tri/thanh-toan");
  const cho = d.yeu_cau.filter((y) => y.trang_thai === "cho_xac_nhan"), da = d.yeu_cau.filter((y) => y.trang_thai !== "cho_xac_nhan");
  const lh_cho = d.lien_he.filter((x) => !x.da_xu_ly);
  el.innerHTML = `<h1>Thanh toán & liên hệ</h1>
    <p class="phu">Khách chọn gói và chuyển khoản với nội dung <code>SS &lt;mã&gt;</code>. Kiểm tra tiền đã về tài khoản rồi mới bấm <b>Đã nhận tiền</b>: gói được kích hoạt và gia hạn ngay.</p>
    <h2>Chờ xác nhận (${cho.length})</h2>
    ${cho.length ? `<div class="the cuon" style="padding:.3rem .6rem"><table>
      <tr><th>Khách</th><th>Gói</th><th class="so">Số tháng</th><th class="so">Số tiền</th><th>Nội dung CK</th><th>Ngày</th><th></th></tr>
      ${cho.map((y) => `<tr data-yc="${e(y.ma)}"><td><b>${e(y.ten_khach)}</b></td><td>${e(y.ten_goi)}</td><td class="so">${y.so_thang}</td><td class="so"><b>${tien(y.so_tien)}</b></td>
        <td><code>${e(y.noi_dung_ck)}</code></td><td>${ngay(y.ngay_tao)}</td>
        <td><div class="hang-nut"><button class="nut nho" data-xn>Đã nhận tiền</button><button class="nut nguy nho" data-tc>Từ chối</button></div></td></tr>`).join("")}</table></div>`
      : `<div class="the phu">Không có yêu cầu nào đang chờ.</div>`}
    <h2>Liên hệ gói Doanh nghiệp (${lh_cho.length} chưa xử lý)</h2>
    ${d.lien_he.length ? `<div class="the cuon" style="padding:.3rem .6rem"><table><tr><th>Tên</th><th>Liên hệ</th><th>Lời nhắn</th><th>Ngày</th><th></th></tr>
      ${d.lien_he.map((x) => `<tr data-lh="${e(x.ma)}"><td><b>${e(x.ten)}</b></td><td>${e(x.lien_he)}</td><td>${e(x.loi_nhan)}</td><td>${ngay(x.ngay)}</td>
        <td>${x.da_xu_ly ? `<span class="nhan-mau m-xanh">Đã xử lý</span>` : `<button class="nut phu2 nho" data-xl>Đã liên hệ</button>`}</td></tr>`).join("")}</table></div>`
      : `<div class="the phu">Chưa có liên hệ nào.</div>`}
    <details><summary>Lịch sử thanh toán (${da.length})</summary><div class="cuon"><table>
      <tr><th>Khách</th><th>Gói</th><th class="so">Số tiền</th><th>Ngày tạo</th><th>Xử lý</th><th>Kết quả</th></tr>
      ${da.map((y) => `<tr><td>${e(y.ten_khach)}</td><td>${e(y.ten_goi)} · ${y.so_thang} tháng</td><td class="so">${tien(y.so_tien)}</td><td>${ngay(y.ngay_tao)}</td>
        <td>${ngay(y.ngay_xu_ly)}</td><td><span class="nhan-mau ${MAU_YC[y.trang_thai]}">${e(y.ten_trang_thai)}</span>${y.ly_do ? `<br><small>${e(y.ly_do)}</small>` : ""}</td></tr>`).join("")}</table></div></details>`;
  el.querySelectorAll("[data-xn]").forEach((b) => (b.onclick = async () => {
    const tr = b.closest("tr"), y = cho.find((x) => x.ma === tr.dataset.yc);
    if (!window.confirm(`Xác nhận đã nhận ${tien(y.so_tien)} từ ${y.ten_khach} (nội dung ${y.noi_dung_ck})? Gói ${y.ten_goi} sẽ được kích hoạt ngay.`)) return;
    const r = await thu(() => goi(`/quan-tri/thanh-toan/${y.ma}/xac-nhan`, { method: "POST" }));
    if (r) { bao(`Đã kích hoạt. Hạn mới: ${ngay(r.ngay_het_han)}`); ve_thanh_toan(el); }
  }));
  el.querySelectorAll("[data-tc]").forEach((b) => (b.onclick = async () => {
    const ma = b.closest("tr").dataset.yc, ly_do = window.prompt("Lý do từ chối (khách sẽ thấy):", "Chưa thấy tiền về tài khoản");
    if (ly_do === null) return;
    if (await thu(() => goi(`/quan-tri/thanh-toan/${ma}/tu-choi`, { method: "POST", body: { ly_do } }), "Đã từ chối") !== undefined) ve_thanh_toan(el);
  }));
  el.querySelectorAll("[data-xl]").forEach((b) => (b.onclick = async () => {
    if (await thu(() => goi(`/quan-tri/lien-he/${b.closest("tr").dataset.lh}/da-xu-ly`, { method: "POST" }), "Đã đánh dấu") !== undefined) ve_thanh_toan(el);
  }));
}

export async function ve_nha_cung_cap(goc, ma_lien_ket) {
  goc.onclick = null;
  goc.innerHTML = `<div class="khung cong"><header class="dau"><span class="ten"><span class="logo">${logo(32, { nhan: TEN_APP })}</span>${TEN_APP}</span><span class="vai">Cổng nhà cung cấp</span><span class="gian"></span>
    <button id="ve_dau" class="nut phu2 nho">Về trang đầu</button></header><main class="than cong" id="ncc" style="max-width:640px"><div class="dang-tai" role="status">${logo(30, { kieu: "cho" })}<span>Đang tải đơn…</span></div></main></div>`;
  goc.querySelector("#ve_dau").onclick = () => { location.hash = ""; };
  const el = goc.querySelector("#ncc");
  let d;
  try { d = await goi("/ncc/" + encodeURIComponent(ma_lien_ket)); } catch (x) { el.innerHTML = `<div class="bao loi">${e(x.message)}</div>`; return; }
  const ve = () => {
    const cho = d.trang_thai === "da_dat" || d.trang_thai === "ncc_xac_nhan";
    el.innerHTML = `<h1>Đơn đặt hàng gửi ${e(d.ten_ncc)}</h1><p class="phu">Từ <b>${e(d.ten_khach)}</b>, đặt ngày ${ngay(d.ngay_dat)}. Bạn không cần tài khoản: liên kết này chỉ mở đúng một đơn.</p>
      <details class="hd-co-ban" style="margin-bottom:1rem"><summary>Hướng dẫn cho nhà cung cấp</summary><ol>${HUONG_DAN.nha_cung_cap.map((x) => `<li>${x}</li>`).join("")}</ol></details>
      <div class="the"><div class="dau-the"><h3>Hàng cần giao</h3><span class="nhan-mau ${d.trang_thai === "ncc_xac_nhan" || d.trang_thai === "da_ve" ? "m-xanh" : d.trang_thai === "huy" ? "m-do" : "m-cam"}">${e(d.ten_trang_thai)}</span></div>
        <table><tr><th>Mặt hàng</th><th class="so">Số lượng</th></tr>${d.dong.map((x) => `<tr><td>${e(x.ten)}</td><td class="so"><b>${so(x.so_luong)}</b> ${e(x.don_vi)}</td></tr>`).join("")}</table></div>
      ${cho ? `<div class="the" style="margin-top:.75rem"><h3>${d.trang_thai === "ncc_xac_nhan" ? "Đổi ngày giao (nếu cần)" : "Xác nhận đơn và báo ngày giao"}</h3>
        <form class="dn-form"><label class="o">Ngày giao được<input type="date" name="ngay_giao" value="${e(d.ngay_giao_du_kien)}" min="${e(d.ngay_dat)}" required></label>
          <label class="o">Lời nhắn (thiếu hàng, đổi mẫu…)<input name="ghi_chu" maxlength="300" value="${e(d.ghi_chu_ncc)}"></label>
          <button class="nut rong">${d.trang_thai === "ncc_xac_nhan" ? "Cập nhật ngày giao" : "Xác nhận nhận đơn"}</button></form>
        <p class="phu">Ngày giao bạn báo giúp bên mua biết hàng về lúc nào, để không đặt trùng và không hết hàng.</p></div>`
        : `<div class="bao tin">${d.trang_thai === "da_ve" ? `Hàng đã được nhận ngày ${ngay(d.ngay_ve)}. Cảm ơn bạn.` : "Đơn này đã đóng, không cần làm gì thêm."}</div>`}`;
    const f = el.querySelector("form");
    if (f) f.onsubmit = async (ev) => {
      ev.preventDefault();
      const r = await thu(() => goi(`/ncc/${encodeURIComponent(ma_lien_ket)}/xac-nhan`, { method: "POST", body: { ngay_giao: f.ngay_giao.value, ghi_chu: f.ghi_chu.value } }), "Đã gửi xác nhận cho bên mua");
      if (r) { d = r; ve(); }
    };
  };
  ve();
}
