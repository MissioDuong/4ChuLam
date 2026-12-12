// NÚT XỬ LÝ trên mặt hàng (V1.3): máy chủ trả "viec_xu_ly" theo đúng nguyên nhân cảnh báo (thiếu số bán, cần đếm lại, hàng đã tới hẹn
// về, cần đặt, sắp hết hạn); file này chỉ vẽ nút và gọi đường dẫn API tương ứng. Chỉ người quản lý kho thấy (chủ sạp không có nút).
import { goi, e, so, ngay, thu, bao, mo_ngan, dong_ngan, tt, co } from "./nen_tang.js";

const CAN_GOI_DON = new Set(["dat_ngay", "gui_duyet", "nhac_duyet", "mo_don", "nhan_hang"]);

/** Các nút xử lý của một mặt hàng (HTML). toi_da: số nút tối đa (bảng chỉ hiện 1). */
export function nut_xu_ly(m, toi_da = 4) {
  if (tt.toi?.vai_tro !== "chu_kho") return "";
  const ds = (m.viec_xu_ly || []).filter((v) => co("don_hang") || !CAN_GOI_DON.has(v.ma));
  return ds.slice(0, toi_da).map((v, i) => `<button class="nut ${i ? "phu2" : ""} nho" data-xl="${e(v.ma)}" data-mh="${e(m.ma)}">${e(v.nhan)}</button>`).join("");
}

/** Gắn hành động cho mọi nút xử lý trong el. ds: danh sách mặt hàng (có viec_xu_ly); lai(): vẽ lại sau khi làm xong. */
export function gan_xu_ly(el, ds, lai) {
  el.querySelectorAll("[data-xl]").forEach((b) => (b.onclick = async (ev) => {
    ev.stopPropagation();                                              // nút nằm trong dòng bảng: không mở trang chi tiết
    const m = ds.find((x) => x.ma === b.dataset.mh), v = (m?.viec_xu_ly || []).find((x) => x.ma === b.dataset.xl);
    if (!v) return;
    b.disabled = true;
    try { await lam(v, m, lai); } finally { b.disabled = false; }
  }));
}

/** Nhận hàng mà có dòng không nhập kho được (mặt hàng không còn trong danh mục): báo rõ, đừng để người dùng tưởng hàng đã vào kho. */
export function bao_khong_nhap(r) {
  if (r?.khong_nhap?.length) bao(`Chưa nhập kho được: ${r.khong_nhap.join(", ")} (mặt hàng không còn trong danh mục). Thêm lại mặt hàng rồi nhập lô ở Nhập liệu › Tồn kho theo lô.`, true);
}

async function lam(v, m, lai) {
  if (v.ma === "ghi_so_ban") { location.hash = `#/nhap/ban/${v.ngay}/${v.ma_chu_hang || ""}`; return; }
  if (v.ma === "mo_don") { location.hash = "#/don"; return; }
  if (v.ma === "dem_lai") return dem_lai(m, lai);
  if (v.ma === "dat_ngay") {
    const r = await thu(() => goi("/don-hang/them-dong", { method: "POST", body: { ma_mat_hang: m.ma } }));
    if (r) { bao(r.duyet === "chua_gui" ? `Đã thêm ${so(r.so_luong)} ${r.don_vi} vào đơn nháp. Hàng của chủ sạp: gửi chủ sạp duyệt ở màn hình Đơn hàng.`
      : `Đã thêm ${so(r.so_luong)} ${r.don_vi} vào đơn nháp. Đặt ở màn hình Đơn hàng.`); lai(); }
    return;
  }
  if (v.ma === "gui_duyet" || v.ma === "nhac_duyet") {
    const r = await thu(() => goi("/don-hang/gui-duyet", { method: "POST", body: { nhac: v.ma === "nhac_duyet" } }), v.ma === "nhac_duyet" ? "Đã nhắc chủ sạp" : "Đã gửi chủ sạp duyệt");
    if (r) { if (r.chua_co_tai_khoan?.length) bao(`Chưa có tài khoản: ${r.chua_co_tai_khoan.join(", ")}. Gọi điện rồi bấm "Ghi thay" ở Đơn hàng.`, true); lai(); }
    return;
  }
  if (v.ma === "nhan_hang") {
    if (!window.confirm(`Ghi đã nhận đủ hàng hôm nay từ ${v.ten_ncc}?\n${v.hang}\n(Cả đơn có ${v.so_dong} dòng. Thiếu hàng thì vào Đơn hàng để xử lý.)`)) return;
    const r = await thu(() => goi(`/don-hang/${v.ma_don}/nhan`, { method: "POST", body: { ngay_ve: tt.toi.hom_nay } }), "Đã nhập kho, tồn kho đã cập nhật");
    if (r !== undefined) { bao_khong_nhap(r); lai(); }
    return;
  }
  if (v.ma === "bao_het_han") {
    const loi = window.prompt(`Báo ${m.ten_chu_hang} các lô ${m.ten} sắp hết hạn. Lời nhắn thêm (có thể để trống):`, "");
    if (loi === null) return;
    if (await thu(() => goi(`/mat-hang/${m.ma}/bao-het-han`, { method: "POST", body: { loi_nhan: loi } }), `Đã báo ${m.ten_chu_hang}`) !== undefined) lai();
  }
}

/** Ngăn kéo đếm lại tồn kho của một mặt hàng: sửa số từng lô (0 = loại bỏ), thêm lô mới. */
async function dem_lai(m, lai) {
  const ngan = mo_ngan(`<p class="phu">Đang tải các lô…</p>`);
  const ve = async () => {
    const lo = (await goi("/lo-hang")).filter((b) => b.ma_mat_hang === m.ma);
    ngan.innerHTML = `<h2 style="margin-top:0">Đếm lại: ${e(m.ten)}</h2>
      <p class="phu">Đếm hàng thật trong kho rồi sửa số từng lô. Lô hỏng hoặc quá hạn thì nhập 0 để loại ra. Mỗi lần sửa được ghi vào nhật ký và báo chủ sạp.</p>
      <div class="cuon"><table><tr><th>Hạn dùng</th><th class="so">Còn</th><th>Số đếm được</th><th></th></tr>
        ${lo.map((b) => `<tr data-lo="${e(b.ma)}" data-han="${e(b.han_su_dung)}" data-cu="${b.so_luong}"><td>${ngay(b.han_su_dung)}</td><td class="so"><span class="nhan-mau ${b.con_ngay <= 0 ? "m-do" : b.con_ngay <= 7 ? "m-cam" : "m-xanh"}">${b.con_ngay <= 0 ? "quá hạn" : b.con_ngay + " ngày"}</span></td>
          <td><input class="ngan" type="number" min="0" step="any" value="${b.so_luong}" aria-label="Số đếm lô hạn ${ngay(b.han_su_dung)}"> ${e(m.don_vi)}</td>
          <td><button class="nut phu2 nho" data-luu style="white-space:nowrap">Lưu</button></td></tr>`).join("") || `<tr><td colspan="4" class="phu">Sổ không còn lô nào của mặt hàng này.</td></tr>`}</table></div>
      <h3>Còn hàng mà sổ không có? Thêm lô</h3>
      <form class="bieu-mau" id="f_lo_moi"><label class="o">Số lượng<input name="so_luong" type="number" min="0" step="any" required></label>
        <label class="o">Hạn sử dụng (để trống: tính từ hôm nay)<input name="han_su_dung" type="date"></label>
        <div style="align-self:end"><button class="nut">Thêm lô</button></div></form>
      <div class="hang-nut" style="margin-top:1rem"><button class="nut phu2" data-xong>Xong</button></div>`;
    ngan.querySelectorAll("tr[data-lo]").forEach((tr) => {
      const o = tr.querySelector("input"), b = tr.querySelector("[data-luu]"), ten_lo = `${m.ten} hạn ${ngay(tr.dataset.han)}`;   // confirm() là chữ thường, không dùng e()
      // Nhập 0 là XOÁ HẲN lô, không hoàn tác được: nút phải nói đúng việc nó làm, và hỏi lại một lần.
      const doi_nut = () => {
        const bo = !(Number(o.value) > 0);
        b.textContent = bo ? "Loại bỏ lô" : "Lưu";
        b.classList.toggle("nguy", bo);
        b.classList.toggle("phu2", !bo);
      };
      o.oninput = doi_nut;
      doi_nut();
      b.onclick = async () => {
        const bo = !(Number(o.value) > 0);
        if (bo && !confirm(`Loại bỏ lô ${ten_lo} (${tr.dataset.cu} ${m.don_vi}) khỏi kho?\n\nLô bị xoá hẳn, không lấy lại được. Nhật ký vẫn ghi và chủ sạp được báo.`)) return;
        if (await thu(() => goi(`/lo-hang/${tr.dataset.lo}`, { method: "PUT", body: { so_luong: o.value } }),
                      bo ? "Đã loại bỏ lô" : "Đã cập nhật số đếm") !== undefined) { ve(); lai(); }
      };
    });
    ngan.querySelector("#f_lo_moi").onsubmit = async (ev) => {
      ev.preventDefault();
      const f = ev.target;
      if (await thu(() => goi("/lo-hang", { method: "POST", body: { ma_mat_hang: m.ma, so_luong: f.so_luong.value, han_su_dung: f.han_su_dung.value } }), "Đã thêm lô") !== undefined) { ve(); lai(); }
    };
    ngan.querySelector("[data-xong]").onclick = () => { dong_ngan(); lai(); };
  };
  await ve();
}
