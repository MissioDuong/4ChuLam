// QUÉT MÃ VẠCH (V1.3): ô nhận máy quét cầm tay USB / Bluetooth (máy quét gõ mã rồi bấm Enter, chạy trên mọi máy) và
// camera nếu trình duyệt có sẵn bộ đọc mã (BarcodeDetector: Chrome trên Android có; iPhone và Chrome trên Windows thường chưa có).
// Không dùng thư viện ngoài. Tra mã qua /api/ma-vach/<mã>; cùng một mã có thể thuộc nhiều chủ hàng nên hàm nhận kết quả là danh sách.
import { goi, e, bao } from "./nen_tang.js";

export const co_camera = () => "BarcodeDetector" in window && Boolean(navigator.mediaDevices?.getUserMedia);

/** HTML ô quét. id: id của ô nhập. */
export function o_quet(id, goi_y = "Quét hoặc gõ mã vạch rồi bấm Enter") {
  return `<div class="o-quet"><span class="bieu-tuong" aria-hidden="true">▥</span>
    <input id="${id}" inputmode="numeric" autocomplete="off" enterkeyhint="search" placeholder="${e(goi_y)}" aria-label="Mã vạch">
    ${co_camera() ? `<button type="button" class="nut phu2 nho" data-cam="${id}">Quét bằng camera</button>` : ""}</div>`;
}

/** Gắn ô quét: khi_thay(danh sách mặt hàng khớp, mã đã quét). */
export function gan_quet(el, id, khi_thay) {
  const o = el.querySelector("#" + id);
  if (!o) return;
  const tra = async (ma) => {
    ma = String(ma || "").trim();
    if (!ma) return;
    o.value = "";
    try {
      const r = await goi("/ma-vach/" + encodeURIComponent(ma));
      if (!r.mat_hang.length) bao(`Chưa có mặt hàng nào mang mã ${ma}. Gán mã vạch ở Nhập liệu › Mặt hàng.`, true);
      else khi_thay(r.mat_hang, ma);
    } catch (x) { bao(x.message, true); }
  };
  o.onkeydown = (ev) => { if (ev.key === "Enter") { ev.preventDefault(); tra(o.value); } };
  const cam = el.querySelector(`[data-cam="${id}"]`);
  if (cam) cam.onclick = () => mo_camera(tra);
}

/** Cùng một mã thuộc nhiều chủ hàng: hiện nút chọn ngay dưới ô quét. */
export function hoi_chon(el, id, ds, chon) {
  const cu = el.querySelector(".chon-quet");
  if (cu) cu.remove();
  const o = document.createElement("div");
  o.className = "chon-quet bao tin";
  o.innerHTML = `Mã này có ở ${ds.length} mặt hàng. Chọn đúng hàng: <span class="hang-nut">${ds.map((m) =>
    `<button class="nut phu2 nho" data-chon="${e(m.ma)}">${e(m.ten)} · ${e(m.ten_chu_hang)}</button>`).join("")}</span>`;
  el.querySelector("#" + id).closest(".o-quet").after(o);
  o.querySelectorAll("[data-chon]").forEach((b) => (b.onclick = () => { o.remove(); chon(ds.find((m) => m.ma === b.dataset.chon)); }));
}

async function mo_camera(xong) {
  const lop = document.createElement("div");
  lop.className = "lop-cam";
  lop.innerHTML = `<div class="hop-cam" role="dialog" aria-label="Quét mã vạch bằng camera"><video playsinline muted></video>
    <p>Đưa mã vạch vào giữa khung, giữ yên một chút.</p><button class="nut phu2">Đóng</button></div>`;
  document.body.append(lop);
  let dung = false, luong = null;
  const tat = () => { dung = true; luong?.getTracks().forEach((t) => t.stop()); lop.remove(); };
  lop.querySelector("button").onclick = tat;
  try {
    const muon = ["ean_13", "ean_8", "upc_a", "upc_e", "code_128", "code_39", "itf", "qr_code"];
    const co = await window.BarcodeDetector.getSupportedFormats();
    const doc = new window.BarcodeDetector({ formats: muon.filter((f) => co.includes(f)) });
    luong = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    const v = lop.querySelector("video");
    v.srcObject = luong;
    await v.play();
    const vong = async () => {
      if (dung) return;
      try {
        const kq = await doc.detect(v);
        if (kq.length) { tat(); xong(kq[0].rawValue); return; }
      } catch { /* khung hình chưa sẵn sàng: thử lại */ }
      setTimeout(vong, 200);
    };
    vong();
  } catch (x) {
    tat();
    bao(`Không mở được camera (${x.message}). Dùng máy quét cầm tay hoặc gõ mã vào ô.`, true);
  }
}
