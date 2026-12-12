// TÀI KHOẢN VÀ GÓI DỊCH VỤ.
//   Trang công khai (chưa đăng nhập): ve_dang_nhap (user: quản lý kho + chủ hàng), ve_dang_nhap_admin (đường dẫn riêng #/quan-tri),
//     ve_dang_ky (người quản lý kho tự đăng ký → gói Dùng thử), ve_dang_ky_moi (chủ hàng đăng ký bằng mã mời), ve_bang_gia
//   Trang trong app: ve_goi (người quản lý kho: gói hiện tại, mua / gia hạn bằng chuyển khoản), ve_tai_khoan (đổi mật khẩu)
//   ve_cho_duyet: kho chưa được admin duyệt / bị từ chối / bị khoá: chỉ thấy lời báo, thông báo và nút đăng xuất
import { tt, goi, dat_token, e, so, tien, ngay, thu, bao, doc_bieu_mau } from "./nen_tang.js";
import { logo, TEN_APP } from "./bieu_tuong.js";
const LOGO_DAU = () => `<span class="logo">${logo(32, { nhan: TEN_APP })}</span>`;

/** Khung chung của trang công khai: thanh trên có Bảng giá / Đăng nhập. */
function khung(goc, noi_dung, { hep = true } = {}) {
  goc.onclick = null;
  goc.innerHTML = `<div class="khung cong"><header class="dau"><a class="ten" href="#/dang-nhap">${LOGO_DAU()}${TEN_APP}</a>
      <span class="gian"></span><a class="lk-dau" href="#/bang-gia">Bảng giá</a><a class="lk-dau" href="#/dang-nhap">Đăng nhập</a></header>
    <main class="than cong ${hep ? "hep" : ""}">${noi_dung}</main></div>`;
  return goc.querySelector("main");
}

function vao_app(kq, sau) {
  dat_token(kq.token);
  tt.toi = kq.tai_khoan;
  sau();
}

const o = (nhan, ten, thuoc_tinh = "") => `<label class="o">${nhan}<input name="${ten}" ${thuoc_tinh}></label>`;
const O_DINH_DANH = o("Email hoặc số điện thoại", "dinh_danh", 'autocomplete="username" required');
const O_MAT_KHAU = o("Mật khẩu", "mat_khau", 'type="password" autocomplete="current-password" required');
const O_MAT_KHAU_MOI = o("Mật khẩu (ít nhất 8 ký tự)", "mat_khau", 'type="password" autocomplete="new-password" minlength="8" required');

// ---------------------------------------------------------------- đăng nhập user
export async function ve_dang_nhap(goc, sau) {
  const m = khung(goc, `<div class="dn-logo">${logo(76, { kieu: "ve", nhan: TEN_APP })}<span class="thuong-hieu-ten"><b>${TEN_APP}</b></span><small>SmartStock AI · gợi ý nhập hàng cho kho bánh kẹo</small></div>
    <div class="the dn-the">
      <h1>Đăng nhập</h1><p class="phu">Dành cho <b>người quản lý kho</b> và <b>chủ hàng gửi kho</b>. App tự mở đúng màn hình theo tài khoản của bạn.</p>
      <form id="f_dn" class="dn-form">${O_DINH_DANH}${O_MAT_KHAU}<button class="nut">Đăng nhập</button></form>
      <div class="dn-lk"><a href="#/dang-ky">Chưa có tài khoản? Đăng ký dùng thử miễn phí</a><a href="#/dang-ky/ma">Bạn là chủ hàng và có mã mời?</a></div>
    </div><div id="demo"></div>`);
  const f = m.querySelector("#f_dn");
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const kq = await thu(() => goi("/dang-nhap", { method: "POST", body: doc_bieu_mau(f) }));
    if (kq) vao_app(kq, sau);
  };
  let d;
  try { d = await goi("/demo"); } catch { return; }
  if (!d.tai_khoan.length) return;
  // Nhãn gói của từng tài khoản mẫu, để người thử (ban tổ chức) chọn đúng tài khoản theo gói muốn xem
  const nhan_goi = (g) => !g ? "" : g.trang_thai === "cho_duyet" ? `<span class="nhan-mau nk-khac">Chờ admin duyệt</span>`
    : g.trang_thai === "het_han" ? `<span class="nhan-mau nk-don">Gói ${e(g.ten)} · hết hạn ${-g.con_ngay} ngày</span>`
    : `<span class="nhan-mau nk-goi">Gói ${e(g.ten)} · còn ${g.con_ngay} ngày</span>`;
  const ten_tk = Object.fromEntries(d.tai_khoan.map((t) => [t.dinh_danh, t.ten]));
  const gia = (g) => g.gia_thang == null ? "Liên hệ" : g.gia_thang ? tien(g.gia_thang) + "/tháng" : "Miễn phí 30 ngày";
  const thu_goi = (g) => g.tai_khoan.length ? g.tai_khoan.map((dd) => e(ten_tk[dd])).join(", ")
    : g.gia_thang == null ? "Admin gia hạn tay ở trang quản trị (đủ tính năng như Nâng cao)" : "Đăng ký tài khoản mới";
  m.querySelector("#demo").innerHTML = `<div class="the dn-the" style="margin-top:1rem"><h3>Dùng thử với tài khoản mẫu</h3>
    <p class="phu">Bấm một tài khoản để điền sẵn (mật khẩu mẫu <code>${e(d.mat_khau_demo)}</code>). Toàn bộ dữ liệu mẫu là <b>mô phỏng</b>.</p>
    <div class="ds-demo">${d.tai_khoan.map((t) => `<button class="nut phu2 nho" data-dd="${e(t.dinh_danh)}"><b>${e(t.ten)}</b> · ${e(t.ten_vai_tro)}
      <small>${e(t.ten_kho)}</small>${nhan_goi(t.goi)}${t.thu_gi ? `<small>${e(t.thu_gi)}</small>` : ""}</button>`).join("")}</div>
    ${d.goi?.length ? `<h3 style="margin-top:1rem">Các gói dịch vụ và tài khoản để thử</h3>
    <div class="cuon"><table class="bang-goi-demo"><tr><th>Gói</th><th>Giá</th><th>Dành cho</th><th>Thử bằng</th></tr>
      ${d.goi.map((g) => `<tr><td><b>${e(g.ten)}</b></td><td>${e(gia(g))}</td><td>${e(g.danh_cho)}</td><td>${thu_goi(g)}</td></tr>`).join("")}</table></div>` : ""}
    <p class="phu" style="margin-top:.6rem">Dữ liệu đang lưu ở: ${e(d.noi_luu)}.</p></div>`;
  m.querySelectorAll("[data-dd]").forEach((b) => (b.onclick = () => {
    f.dinh_danh.value = b.dataset.dd; f.mat_khau.value = d.mat_khau_demo; f.querySelector("button").focus();
  }));
}

// ---------------------------------------------------------------- đăng nhập admin (cổng riêng)
export function ve_dang_nhap_admin(goc, sau) {
  goc.onclick = null;
  goc.innerHTML = `<div class="khung cong"><header class="dau dau-qt"><span class="ten">${LOGO_DAU()}${TEN_APP}</span><span class="vai">Quản trị</span></header>
    <main class="than cong hep"><div class="the dn-the"><h1>Đăng nhập quản trị</h1>
      <p class="phu">Chỉ dành cho nhóm vận hành dịch vụ. Người quản lý kho và chủ hàng đăng nhập ở <a href="#/dang-nhap">trang chính</a>.</p>
      <form id="f_qt" class="dn-form">${O_DINH_DANH}${O_MAT_KHAU}<button class="nut">Đăng nhập</button></form></div></main></div>`;
  const f = goc.querySelector("#f_qt");
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const kq = await thu(() => goi("/quan-tri/dang-nhap", { method: "POST", body: doc_bieu_mau(f) }));
    if (kq) vao_app(kq, sau);
  };
}

// ---------------------------------------------------------------- đăng ký người quản lý kho
export async function ve_dang_ky(goc, sau) {
  let d = { nganh: [], ngay_dung_thu: 30 };
  try { d = await goi("/demo"); } catch { /* vẫn cho đăng ký với ngành mặc định */ }
  const m = khung(goc, `<div class="the dn-the"><h1>Đăng ký người quản lý kho</h1>
      <p class="phu">Tạo kho của bạn và dùng thử <b>miễn phí ${d.ngay_dung_thu} ngày</b> với đủ tính năng gói Nâng cao. Không cần thẻ ngân hàng.
        Nhóm vận hành <b>duyệt tài khoản</b> trong khoảng 1 ngày làm việc; ngày dùng thử tính từ lúc được duyệt.</p>
      <form id="f_dk" class="dn-form">${o("Họ tên", "ten", 'autocomplete="name" required')}${o("Tên kho", "ten_kho", 'required placeholder="Ví dụ: Kho gửi hàng chợ Bến Thành"')}
        ${o("Địa chỉ kho", "dia_chi", 'required maxlength="200" placeholder="Số nhà, đường, quận, tỉnh / thành"')}
        ${o("Số điện thoại liên hệ", "sdt_lien_he", 'required inputmode="tel" autocomplete="tel"')}
        ${o("Số chủ hàng (sạp) dự kiến gửi hàng", "so_chu_hang_du_kien", 'type="number" min="0" max="1000" inputmode="numeric" required')}
        <label class="o">Ngành hàng<select name="nganh">${d.nganh.map((n) => `<option value="${e(n.ma)}">${e(n.ten)}</option>`).join("") || `<option value="banh_keo">Bánh kẹo</option>`}</select></label>
        ${O_DINH_DANH}${O_MAT_KHAU_MOI}<button class="nut">Gửi đăng ký</button></form>
      <div class="dn-lk"><a href="#/dang-nhap">Đã có tài khoản? Đăng nhập</a><a href="#/bang-gia">Xem bảng giá</a></div></div>`);
  const f = m.querySelector("#f_dk");
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const kq = await thu(() => goi("/dang-ky", { method: "POST", body: doc_bieu_mau(f) }));
    if (kq) { bao("Đã gửi đăng ký. Nhóm vận hành sẽ duyệt trong khoảng 1 ngày làm việc."); vao_app(kq, () => sau()); }
  };
}

// ---------------------------------------------------------------- kho chưa được duyệt / bị từ chối / bị khoá
export async function ve_cho_duyet(goc, dang_xuat) {
  const t = tt.toi, k = t.kho;
  const mau = { cho_duyet: "canh", tu_choi: "loi", khoa: "loi" }[k.trang_thai_duyet] || "canh";
  goc.onclick = null;
  goc.innerHTML = `<div class="khung cong"><header class="dau"><span class="ten">${LOGO_DAU()}${TEN_APP}</span><span class="gian"></span>
      <span class="ai">${e(t.ten)}<br><small>${e(k.ten)}</small></span><button id="dang_xuat" class="nut phu2 nho">Đăng xuất</button></header>
    <main class="than cong hep"><div class="the dn-the"><h1>${k.trang_thai_duyet === "cho_duyet" ? "Đang chờ duyệt" : k.trang_thai_duyet === "khoa" ? "Tài khoản đang khoá" : "Chưa được duyệt"}</h1>
      <div class="bao ${mau}">${e(k.cau_chan)}</div>
      <p class="phu">Kho: <b>${e(k.ten)}</b> · đăng nhập bằng ${e(t.dinh_danh || "")}. Khi có kết quả, thông báo sẽ hiện bên dưới; bạn có thể đăng xuất và quay lại sau.</p>
      <div id="tb_cho"></div><button class="nut phu2" id="lam_moi">Kiểm tra lại</button></div></main></div>`;
  goc.querySelector("#dang_xuat").onclick = dang_xuat;
  goc.querySelector("#lam_moi").onclick = () => window.dispatchEvent(new HashChangeEvent("hashchange"));
  try {
    const d = await goi("/thong-bao");
    goc.querySelector("#tb_cho").innerHTML = d.thong_bao.length ? `<h3>Thông báo</h3>${d.thong_bao.map((x) =>
      `<div class="tb-dong"><b>${e(x.tieu_de)}</b><small>${e(x.luc.slice(11, 16))} ${ngay(x.luc)}</small><p>${e(x.noi_dung)}</p></div>`).join("")}` : "";
  } catch { /* không có thông báo thì thôi */ }
}

// ---------------------------------------------------------------- chủ hàng đăng ký bằng mã mời
export async function ve_dang_ky_moi(goc, sau, ma_san = "") {
  const ma0 = ma_san && ma_san !== "ma" ? decodeURIComponent(ma_san).toUpperCase() : "";
  const m = khung(goc, `<div class="the dn-the"><h1>Chủ hàng: tạo tài khoản bằng mã mời</h1>
      <p class="phu">Người quản lý kho nơi bạn gửi hàng sẽ đưa bạn một mã 8 ký tự. Tài khoản này chỉ <b>xem</b> phần hàng của bạn trong kho đó.</p>
      <form id="f_ma" class="dn-form">${o("Mã mời", "ma_moi", `required maxlength="8" style="text-transform:uppercase;letter-spacing:.15em" value="${e(ma0)}"`)}
        <div id="kq_ma"></div>${o("Họ tên", "ten", 'autocomplete="name" required')}${O_DINH_DANH}${O_MAT_KHAU_MOI}
        <button class="nut">Tạo tài khoản chủ hàng</button></form>
      <div class="dn-lk"><a href="#/dang-nhap">Đã có tài khoản? Đăng nhập</a></div></div>`);
  const f = m.querySelector("#f_ma"), kq_ma = m.querySelector("#kq_ma");
  const kiem = async () => {
    const ma = f.ma_moi.value.trim();
    if (ma.length !== 8) { kq_ma.innerHTML = ""; return; }
    try {
      const r = await goi(`/ma-moi/${encodeURIComponent(ma)}/kiem-tra`);
      kq_ma.innerHTML = `<div class="bao tin">Mã hợp lệ: bạn là <b>${e(r.ten_chu_hang)}</b> ở <b>${e(r.ten_kho)}</b>.</div>`;
    } catch (x) { kq_ma.innerHTML = `<div class="bao loi">${e(x.message)}</div>`; }
  };
  f.ma_moi.oninput = kiem;
  if (ma0) kiem();
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const kq = await thu(() => goi("/dang-ky-chu-hang", { method: "POST", body: doc_bieu_mau(f) }));
    if (kq) vao_app(kq, sau);
  };
}

// ---------------------------------------------------------------- bảng giá (công khai)
let chu_ky = "thang", ngay_thu = 30;

function the_goi(g, tinh_nang, { nut = "" } = {}) {
  const gia = g.gia_thang == null ? `<div class="gia">Liên hệ</div><small>báo giá theo nhu cầu</small>`
    : g.gia_thang === 0 ? `<div class="gia">0 đ</div><small>trong ${ngay_thu} ngày</small>`
    : chu_ky === "nam" ? `<div class="gia">${tien(g.gia_nam)}</div><small>mỗi năm · tương đương ${tien(Math.round(g.gia_nam / 12))}/tháng</small>`
    : `<div class="gia">${tien(g.gia_thang)}</div><small>mỗi tháng</small>`;
  return `<div class="the goi ${g.ma === "nang_cao" ? "noi-bat" : ""}">${g.ma === "nang_cao" ? `<span class="nhan-noi">Nhiều tính năng nhất</span>` : ""}
    <h3>${e(g.ten)}</h3><small>${e(g.danh_cho)}</small>${gia}<p>${e(g.mo_ta)}</p>
    <ul class="ds-tn">${Object.entries(tinh_nang).map(([ma, ten]) => `<li class="${g.tinh_nang.includes(ma) ? "co" : "khong"}">${e(ten.split(":")[0])}</li>`).join("")}
      <li class="co">${g.toi_da_chu_hang ? `Tối đa <b>${g.toi_da_chu_hang} chủ hàng</b> gửi hàng cùng lúc` : "Không giới hạn chủ hàng, nhiều kho"}</li>
      <li class="co">${g.toi_da_mat_hang ? `Tối đa ${g.toi_da_mat_hang} mặt hàng` : "Không giới hạn mặt hàng"}</li>
      ${g.luot_ai ? `<li class="co">${g.luot_ai} lượt AI mỗi tháng${g.token_ai ? ` (${Math.round(g.token_ai / 1000)} nghìn token)` : ""}</li>` : ""}</ul>${nut}</div>`;
}

function cong_tac_chu_ky() {
  return `<div class="the-tab cong-tac" role="group" aria-label="Chu kỳ thanh toán">
    <button data-ck="thang" class="${chu_ky === "thang" ? "chon" : ""}">Trả theo tháng</button>
    <button data-ck="nam" class="${chu_ky === "nam" ? "chon" : ""}">Trả 12 tháng · tặng 2 tháng</button></div>`;
}

export async function ve_bang_gia(goc) {
  const d = await goi("/goi");
  ngay_thu = d.ngay_dung_thu;
  const m = khung(goc, `<div class="dn-dau"><h1>Bảng giá ${TEN_APP}</h1>
      <p>Dành cho <b>kho dịch vụ</b>: một kho giữ hàng cho nhiều chủ hàng, sạp. Mỗi chủ hàng xem được hàng của mình; kho biết mỗi ngày nên báo ai nhập gì, bao nhiêu, muộn nhất ngày nào.</p>
      <p class="phu">Giá tính theo số chủ hàng đang gửi hàng. Chủ hàng thời vụ rút hết hàng sau mùa thì không còn bị tính.</p></div>
    <div style="text-align:center">${cong_tac_chu_ky()}</div>
    <div class="luoi-goi">${d.goi.map((g) => the_goi(g, d.tinh_nang, { nut:
      g.ma === "doanh_nghiep" ? `<button class="nut phu2" data-lh>Gửi liên hệ</button>`
      : g.ma === "dung_thu" ? `<a class="nut" href="#/dang-ky">Dùng thử miễn phí</a>` : `<a class="nut phu2" href="#/dang-ky">Bắt đầu dùng thử, mua sau</a>` })).join("")}</div>
    <div id="lien_he"></div>
    <div class="bao tin" style="margin-top:1rem"><b>Cách thanh toán:</b> đăng nhập → <b>Gói dịch vụ</b> → chọn gói và số tháng → chuyển khoản đúng nội dung app đưa ra.
      Nhóm vận hành xác nhận đã nhận tiền thì gói được kích hoạt ngay. Hết hạn: bạn vẫn xem được số liệu, chỉ chưa ghi thêm được.
      <br><small>Giá là giả thuyết của đề tài, sẽ điều chỉnh sau khi khảo sát và dùng thử thực tế.</small></div>`, { hep: false });
  m.querySelectorAll("[data-ck]").forEach((b) => (b.onclick = () => { chu_ky = b.dataset.ck; ve_bang_gia(goc); }));
  m.querySelector("[data-lh]").onclick = () => {
    const o_lh = m.querySelector("#lien_he");
    o_lh.innerHTML = `<div class="the" style="margin-top:1rem"><h3>Liên hệ gói Doanh nghiệp</h3>
      <form class="bieu-mau" id="f_lh">${o("Tên công ty / chuỗi", "ten", "required")}${o("Email hoặc số điện thoại", "lien_he", "required")}
        ${o("Bạn cần gì (số chi nhánh, số mặt hàng…)", "loi_nhan")}<div style="align-self:end"><button class="nut">Gửi</button></div></form></div>`;
    o_lh.querySelector("#f_lh").onsubmit = async (ev) => {
      ev.preventDefault();
      if (await thu(() => goi("/lien-he", { method: "POST", body: doc_bieu_mau(ev.target) }), "Đã gửi. Chúng tôi sẽ liên hệ lại trong 1–2 ngày làm việc.")) o_lh.innerHTML = "";
    };
    o_lh.scrollIntoView({ behavior: "smooth" });
  };
}

// ---------------------------------------------------------------- trong app: gói dịch vụ của người quản lý kho
const MAU_YC = { cho_xac_nhan: "m-cam", da_xac_nhan: "m-xanh", tu_choi: "m-do", huy: "m-xam" };

export async function ve_goi(el) {
  const [d, bg] = await Promise.all([goi("/goi-cua-toi"), goi("/goi")]);
  ngay_thu = bg.ngay_dung_thu;
  const g = d.goi, ck = d.chuyen_khoan, cho = d.yeu_cau.find((y) => y.trang_thai === "cho_xac_nhan");
  const tinh_trang = g.het_han ? `<span class="nhan-mau m-do">Đã hết hạn</span>` : g.con_ngay <= 14 ? `<span class="nhan-mau m-cam">Sắp hết hạn</span>` : `<span class="nhan-mau m-xanh">Còn hạn</span>`;
  el.innerHTML = `<h1>Gói dịch vụ</h1><p class="phu">Gói hiện tại, gia hạn hoặc nâng cấp bằng chuyển khoản.</p>
    <div class="the"><div class="dau-the"><div><h3>Gói ${e(g.ten)}</h3><p>Hết hạn ngày <b>${ngay(g.ngay_het_han)}</b> · ${g.het_han ? "đã quá " + -g.con_ngay + " ngày" : "còn " + g.con_ngay + " ngày"}</p></div>${tinh_trang}</div>
      <p>Chủ hàng đang gửi: <b>${g.so_chu_hang}${g.toi_da_chu_hang ? " / " + g.toi_da_chu_hang : ""}</b>${g.toi_da_mat_hang ? ` · tối đa ${g.toi_da_mat_hang} mặt hàng` : ""}
        · Lượt AI tháng này: <b>${g.luot_ai.gioi_han === 0 ? "gói không có AI" : g.luot_ai.da_dung + (g.luot_ai.gioi_han == null ? "" : " / " + g.luot_ai.gioi_han)}</b></p>
      ${g.luot_ai.token_gioi_han ? `<p class="phu">Token AI tháng này: <b>${so(g.luot_ai.token_da_dung)} / ${so(g.luot_ai.token_gioi_han)}</b>${g.luot_ai.token_con === 0 ? " — đã hết, trợ lý AI tạm khoá tới đầu tháng sau (các màn hình khác vẫn dùng bình thường)" : ` · còn ${so(g.luot_ai.token_con)}`}</p>` : ""}
      ${g.het_han ? `<div class="bao loi">Gói đã hết hạn: bạn vẫn xem được mọi số liệu nhưng chưa ghi số bán, sửa danh mục hay đặt đơn được. Gia hạn bên dưới để dùng tiếp.</div>` : ""}</div>
    ${cho ? `<h2>Yêu cầu đang chờ xác nhận</h2>${the_chuyen_khoan(cho, ck)}` : ""}
    <h2>${g.ma === "dung_thu" || g.het_han ? "Chọn gói" : "Gia hạn hoặc nâng cấp"}</h2>
    <div style="text-align:center">${cong_tac_chu_ky()}</div>
    <div class="luoi-goi">${bg.goi.filter((x) => x.ma !== "dung_thu").map((x) => the_goi(x, bg.tinh_nang, { nut: x.mua_duoc
      ? `<div class="hang-nut"><select data-thang="${x.ma}" aria-label="Số tháng gói ${e(x.ten)}" style="width:auto">${(chu_ky === "nam" ? [12] : [1, 3, 6, 12]).map((n) =>
          `<option value="${n}">${n} tháng · ${tien(n === 12 ? x.gia_nam : x.gia_thang * n)}</option>`).join("")}</select>
          <button class="nut" data-mua="${x.ma}">${x.ma === g.ma && !g.het_han ? "Gia hạn" : "Chọn gói này"}</button></div>`
      : `<a class="nut phu2" href="#/bang-gia" target="_blank" rel="noopener">Gửi liên hệ</a>` })).join("")}</div>
    ${d.yeu_cau.length ? `<h2>Lịch sử yêu cầu</h2><div class="the cuon" style="padding:.3rem .6rem"><table>
      <tr><th>Mã</th><th>Gói</th><th class="so">Số tháng</th><th class="so">Số tiền</th><th>Ngày</th><th>Trạng thái</th></tr>
      ${d.yeu_cau.map((y) => `<tr><td><code>${e(y.ma)}</code></td><td>${e(y.ten_goi)}</td><td class="so">${y.so_thang}</td><td class="so">${tien(y.so_tien)}</td>
        <td>${ngay(y.ngay_tao)}</td><td><span class="nhan-mau ${MAU_YC[y.trang_thai]}">${e(y.ten_trang_thai)}</span>${y.ly_do ? `<br><small>${e(y.ly_do)}</small>` : ""}</td></tr>`).join("")}</table></div>` : ""}
    <p class="phu">Gia hạn cùng gói: nối tiếp ngày hết hạn cũ. Đổi sang gói khác giữa kỳ: gói mới áp dụng ngay khi được xác nhận, số ngày còn lại của gói cũ
      được <b>quy đổi theo giá</b> sang gói mới (vd. còn 30 ngày gói giá bằng một nửa thì thành 15 ngày gói mới), rồi cộng số tháng vừa mua. Đang dùng thử thì tính từ ngày xác nhận.</p>`;
  el.querySelectorAll("[data-ck]").forEach((b) => (b.onclick = () => { chu_ky = b.dataset.ck; ve_goi(el); }));
  el.querySelectorAll("[data-mua]").forEach((b) => (b.onclick = async () => {
    const so_thang = Number(el.querySelector(`[data-thang="${b.dataset.mua}"]`).value);
    if (await thu(() => goi("/goi-cua-toi/yeu-cau", { method: "POST", body: { goi: b.dataset.mua, so_thang } }), "Đã tạo yêu cầu. Hãy chuyển khoản theo hướng dẫn.")) {
      await ve_goi(el); el.querySelector(".ck")?.scrollIntoView({ behavior: "smooth" });
    }
  }));
  const huy = el.querySelector("[data-huy-yc]");
  if (huy) huy.onclick = async () => {
    if (window.confirm("Huỷ yêu cầu này?") && (await thu(() => goi(`/goi-cua-toi/yeu-cau/${huy.dataset.huyYc}/huy`, { method: "POST" }), "Đã huỷ yêu cầu")) !== undefined) ve_goi(el);
  };
  el.querySelectorAll("[data-chep]").forEach((b) => (b.onclick = async () => {
    try { await navigator.clipboard.writeText(b.dataset.chep); bao("Đã chép"); } catch { window.prompt("Hãy chép:", b.dataset.chep); }
  }));
}

function the_chuyen_khoan(yc, ck) {
  const dong = (nhan, gt, chep = true) => `<tr><td>${nhan}</td><td><b>${e(gt)}</b></td><td>${chep ? `<button class="nut phu2 nho" data-chep="${e(gt)}">Chép</button>` : ""}</td></tr>`;
  return `<div class="the ck"><p>Gói <b>${e(yc.ten_goi)}</b>, ${yc.so_thang} tháng. Chuyển khoản đúng số tiền và <b>đúng nội dung</b> để được kích hoạt nhanh:</p>
    ${ck.da_cau_hinh ? `<table>${dong("Ngân hàng", ck.ngan_hang, false)}${dong("Số tài khoản", ck.so_tai_khoan)}${ck.chu_tai_khoan ? dong("Chủ tài khoản", ck.chu_tai_khoan, false) : ""}
        ${dong("Số tiền", String(yc.so_tien))}${dong("Nội dung", yc.noi_dung_ck)}</table>`
      : `<div class="bao canh">Nhóm vận hành <b>chưa cấu hình tài khoản nhận tiền</b> (biến môi trường SMARTSTOCK_NGAN_HANG, SMARTSTOCK_SO_TAI_KHOAN).
        Yêu cầu vẫn được ghi lại; hãy liên hệ nhóm vận hành để thanh toán. Số tiền: <b>${tien(yc.so_tien)}</b> · nội dung: <b>${e(yc.noi_dung_ck)}</b>.</div>`}
    <p class="phu">Sau khi nhóm vận hành thấy tiền về và bấm xác nhận, gói được kích hoạt ngay (thường trong ngày làm việc).${yc.han_du_kien
      ? ` Nếu được xác nhận hôm nay, gói ${e(yc.ten_goi)} dùng tới <b>${ngay(yc.han_du_kien)}</b>.` : ""}</p>
    <button class="nut nguy nho" data-huy-yc="${e(yc.ma)}">Huỷ yêu cầu này</button></div>`;
}

// ---------------------------------------------------------------- trong app: tài khoản, đổi mật khẩu
export function ve_tai_khoan(el) {
  const t = tt.toi;
  el.innerHTML = `<h1>Tài khoản</h1>
    <div class="the"><table>
      <tr><td>Họ tên</td><td><b>${e(t.ten)}</b></td></tr><tr><td>Đăng nhập bằng</td><td>${e(t.dinh_danh || "")}</td></tr>
      <tr><td>Vai trò</td><td>${e(t.ten_vai_tro)}</td></tr>${t.kho ? `<tr><td>Kho</td><td>${e(t.kho.ten)}</td></tr>` : ""}</table></div>
    <h2>Đổi mật khẩu</h2>
    ${t.demo ? `<div class="bao canh">Đây là tài khoản mẫu dùng chung nên không đổi mật khẩu được. Muốn có mật khẩu riêng, hãy đăng xuất rồi đăng ký tài khoản của bạn.</div>`
    : `<div class="the"><form class="bieu-mau" id="f_mk">${o("Mật khẩu hiện tại", "mat_khau_cu", 'type="password" autocomplete="current-password" required')}
      ${o("Mật khẩu mới (ít nhất 8 ký tự)", "mat_khau_moi", 'type="password" autocomplete="new-password" minlength="8" required')}
      <div style="align-self:end"><button class="nut">Đổi mật khẩu</button></div></form></div>`}`;
  if (t.demo) return;                                        // máy chủ cũng từ chối (xac_thuc.doi_mat_khau)
  el.querySelector("#f_mk").onsubmit = async (ev) => {
    ev.preventDefault();
    if (await thu(() => goi("/doi-mat-khau", { method: "POST", body: doc_bieu_mau(ev.target) }), "Đã đổi mật khẩu")) ev.target.reset();
  };
}

