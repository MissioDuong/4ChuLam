// BIỂU TƯỢNG (nét vẽ SVG 24×24, màu theo chữ). Dùng thay emoji ở menu, thanh trên, thanh dưới đáy điện thoại.
//   bt("ten", co = 20): chuỗi <svg> trang trí (aria-hidden); nút chỉ có biểu tượng phải tự thêm aria-label.
const NET = {
  nhap: "M4 4h16v12H4z M4 13h4l2 3h4l2-3h4",
  kho: "M3 11l9-7 9 7v9H3z M9 20v-6h6v6",
  hang: "M3 7l9-4 9 4v10l-9 4-9-4z M3 7l9 4 9-4 M12 11v10",
  goi_y: "M9 18h6 M10 21h4 M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z",
  don: "M3 4h2l2.5 11h11L21 7H6.5 M9 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2z M18 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2z",
  lich_su: "M12 7v5l3 2 M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z",
  sao: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
  nguoi: "M20 21a8 8 0 0 0-16 0 M12 13a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
  hoi: "M9.1 9a3 3 0 0 1 5.8 1c0 2-3 2.5-3 4.5 M12 18h.01 M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z",
  chuong: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4z M10 21h4",
  quet: "M4 8V5a1 1 0 0 1 1-1h3 M16 4h3a1 1 0 0 1 1 1v3 M20 16v3a1 1 0 0 1-1 1h-3 M8 20H5a1 1 0 0 1-1-1v-3 M7 12h10",
  xe: "M3 6h11v10H3z M14 10h4l3 3v3h-7 M7 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z M17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
  tin: "M4 5h16v11H8l-4 4z M8 10h8",
  bieu_do: "M4 20V10 M10 20V4 M16 20v-7 M22 20H2",
  kiem: "M9 11l3 3 8-8 M20 12v7a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h11",
  du_lieu: "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
  khach: "M16 21a6 6 0 0 0-12 0 M10 13a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M22 21a5 5 0 0 0-5-5 M16 5a3.5 3.5 0 0 1 0 7",
  tien: "M3 6h18v12H3z M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M6 9v.01 M18 15v.01",
  loa: "M4 10v4h4l5 4V6L8 10z M16 9a4 4 0 0 1 0 6 M19 6a8 8 0 0 1 0 12",
  them: "M5 12h.01 M12 12h.01 M19 12h.01",
  ra: "M15 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4 M10 16l-4-4 4-4 M6 12h10",
  khoa: "M6 11h12v10H6z M8 11V7a4 4 0 0 1 8 0v4",
  lich: "M4 6h16v15H4z M4 10h16 M8 3v4 M16 3v4",
  het: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z M15 9l-6 6 M9 9l6 6",
  canh: "M12 3l10 18H2z M12 10v4 M12 17h.01",
  on: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z M8 12l3 3 5-6",
  dong: "M6 6l12 12 M18 6L6 18",
};

// LOGO EOQ Bánh Kẹo Chợ (cùng hình với web/logo.svg): viên kẹo = thân tròn + hai đầu giấy gói, mũi tên đi lên, mạch điện bên trong.
//   logo(co, { kieu }) · kieu: "" (đứng yên) · "ve" (vẽ dần một lần: màn hình chào, trang đăng nhập) · "cho" (lặp nhẹ khi đang tải).
//   chi_tiet: thêm đường mạch bên ngoài (chỉ dùng ở cỡ lớn). Hiệu ứng nằm ở kieu.css (.logo-ve, .logo-cho), tắt khi máy bật giảm chuyển động.
let so_logo = 0;
export const TEN_APP = "EOQ Bánh Kẹo Chợ";
export function logo(co = 32, { kieu = "", chi_tiet = false, nhan = "" } = {}) {
  const k = "lg" + ++so_logo;                                             // id riêng cho dải màu: nhiều logo trên một trang không đè nhau
  const ngoai = chi_tiet ? `<g class="mach-ngoai" fill="none" stroke="url(#${k}t)" stroke-width="1.4" stroke-linecap="round">
      ${["M15 26H8.5", "M20 17l-4.5-4.5", "M27 14V7.5", "M49 38h6.5", "M44 47l4.5 4.5", "M37 50v6.5"].map((d, i) => `<path class="ln" style="--i:${i}" pathLength="1" d="${d}"/>`).join("")}
      ${[[7, 26], [14.4, 11.4], [27, 6], [57, 38], [49.6, 52.6], [37, 58]].map(([x, y], i) => `<circle class="cham-m" style="--i:${i}" cx="${x}" cy="${y}" r="1.6" fill="url(#${k}t)" stroke="none"/>`).join("")}</g>` : "";
  const giay = "M41.5 23L46.3 21.3Q51 19.5 57.9 17.3Q55.2 14.6 56 11.5Q52.5 11.8 52.4 8.6Q49.3 8.9 46.6 6Q44.5 12 42.7 17.7L39 20z";
  return `<svg class="logo-hinh ${kieu ? "logo-" + kieu : ""}" width="${co}" height="${co}" viewBox="0 0 64 64" ${nhan ? `role="img" aria-label="${nhan}"` : 'aria-hidden="true"'}>
    <defs><linearGradient id="${k}t" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#2d5bd8"/><stop offset=".55" stop-color="#12a6a0"/><stop offset="1" stop-color="#46d98a"/></linearGradient>
      <linearGradient id="${k}a" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#1f8fd6"/><stop offset="1" stop-color="#4ade80"/></linearGradient>
      <linearGradient id="${k}b" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#7c5cfa"/><stop offset="1" stop-color="#2d7be0"/></linearGradient></defs>
    ${ngoai}
    <g stroke="#0b1f3a" stroke-width="2" stroke-linejoin="round">
      <path class="giay giay-1" fill="url(#${k}a)" d="${giay}"/>
      <g transform="rotate(180 32 32)"><path class="giay giay-2" fill="url(#${k}b)" d="${giay}"/></g>
      <circle class="than-keo" cx="32" cy="32" r="16" fill="url(#${k}t)" stroke-width="2.2"/>
    </g>
    <g class="mach" fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="1.3" stroke-linecap="round">
      ${["M24 27h4v-5", "M36 43v-4h4", "M39 31h5", "M21 36h4"].map((d, i) => `<path class="ln" style="--i:${i}" pathLength="1" d="${d}"/>`).join("")}</g>
    <g class="cham-trong" fill="#fff" fill-opacity=".55">${[[28, 21.5], [40, 38.5], [44.5, 31], [20.5, 36]].map(([x, y], i) => `<circle class="cham-m" style="--i:${i}" cx="${x}" cy="${y}" r="1.3"/>`).join("")}</g>
    <path class="nep" d="M44.5 19.5l7-7M19.5 44.5l-7 7" stroke="#fff" stroke-opacity=".5" stroke-width="1.2" stroke-linecap="round"/>
    <path class="mui" pathLength="1" d="M19.5 43l7.5-8.5 4.5 4 10-12.5" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
    <path class="dau-mui" d="M44.3 22.5l-7.5 3 6.2 5z" fill="#fff" stroke="#fff" stroke-width="1" stroke-linejoin="round"/>
  </svg>`;
}

export function bt(ten, co = 20) {
  return `<svg class="bt" width="${co}" height="${co}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${NET[ten] || NET.hoi}"></path></svg>`;
}
