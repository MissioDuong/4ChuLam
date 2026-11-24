# -*- coding: utf-8 -*-
"""
GÓI DỊCH VỤ, QUYỀN THEO GÓI, MUA GÓI BẰNG CHUYỂN KHOẢN và phần QUẢN TRỊ khách (bên bán dịch vụ).

Không import FastAPI (kiểm thử bằng hàm thường). Giá đã chốt cho V1.2 (đặc tả mục 6), vẫn là giả thuyết cần kiểm chứng:
  Dùng thử 14 ngày 0đ (quyền như Nâng cao) · Cơ bản 179.000đ/tháng · Nâng cao 349.000đ/tháng · Doanh nghiệp: liên hệ.
  Trả 12 tháng = giá 10 tháng.

Mua gói: người quản lý kho tạo YÊU CẦU (mã đơn + số tiền + nội dung chuyển khoản) → chuyển khoản → admin bấm
"Đã nhận tiền" → gói được đặt và gia hạn. App không giữ tiền, không nối cổng thanh toán.
Tài khoản nhận tiền đọc từ biến môi trường SMARTSTOCK_NGAN_HANG, SMARTSTOCK_SO_TAI_KHOAN, SMARTSTOCK_CHU_TAI_KHOAN.

Quản trị chỉ thấy thông tin GÓI (tên khách, gói, hạn, số tài khoản, số mặt hàng): không đọc số liệu kinh doanh của khách.
"""
import os
from datetime import datetime

import pandas as pd

from tinh_toan import nganh

from . import dich_vu as dv

NGAY_DUNG_THU = 14
NGAY_SAP_HET = 14
THANG_HOP_LE = (1, 3, 6, 12)

TINH_NANG = {
    "nhap_lieu": "Nhập liệu: ghi số bán cuối ngày, tải file doanh số, tồn kho theo lô",
    "khuyen_nghi": "Tình trạng kho, tình trạng hàng, khuyến nghị đặt bao nhiêu và muộn nhất ngày nào",
    "muc_yen_tam": "Chọn mức yên tâm 90% / 95% / 99% và xem chi phí giữ hàng dự phòng",
    "ban_tin": "Bản tin việc cần làm mỗi sáng",
    "don_hang": "Gộp đơn theo nhà cung cấp, theo dõi hàng đang về, đo số ngày hàng về",
    "cong_ncc": "Cổng nhà cung cấp: gửi liên kết để họ xác nhận đơn và ngày giao",
    "chu_hang": "Tài khoản cho chủ hàng gửi kho (mời bằng mã)",
    "ai": "Trợ lý AI: hỏi đáp số liệu, thao tác hộ có xác nhận, soạn tin đặt hàng, nhận diện ảnh",
}
_CO_BAN = ["nhap_lieu", "khuyen_nghi", "muc_yen_tam", "ban_tin"]
_TAT_CA = list(TINH_NANG)

GOI = {
    "dung_thu": {"ten": "Dùng thử", "gia_thang": 0, "mua_duoc": False, "toi_da_mat_hang": None, "tinh_nang": _TAT_CA,
                 "mo_ta": f"Miễn phí {NGAY_DUNG_THU} ngày, dùng đủ mọi tính năng của gói Nâng cao.", "danh_cho": "Mọi người"},
    "co_ban": {"ten": "Cơ bản", "gia_thang": 179_000, "mua_duoc": True, "toi_da_mat_hang": 50, "tinh_nang": _CO_BAN,
               "mo_ta": "Đủ để biết mỗi ngày nên đặt gì, bao nhiêu, muộn nhất ngày nào.", "danh_cho": "Tiểu thương 1 điểm bán"},
    "nang_cao": {"ten": "Nâng cao", "gia_thang": 349_000, "mua_duoc": True, "toi_da_mat_hang": None, "tinh_nang": _TAT_CA,
                 "mo_ta": "Thêm đơn hàng, cổng nhà cung cấp, chủ hàng gửi kho và trợ lý AI.", "danh_cho": "Kho nhiều mặt hàng, SME"},
    "doanh_nghiep": {"ten": "Doanh nghiệp", "gia_thang": None, "mua_duoc": False, "toi_da_mat_hang": None, "tinh_nang": _TAT_CA,
                     "mo_ta": "Nhiều chi nhánh, tích hợp riêng. Báo giá theo nhu cầu.", "danh_cho": "Chuỗi nhiều chi nhánh"},
}
TEN_TRANG_THAI_YC = {"cho_xac_nhan": "Chờ xác nhận tiền", "da_xac_nhan": "Đã kích hoạt", "tu_choi": "Bị từ chối", "huy": "Đã huỷ"}


class LoiGoi(dv.LoiNhap):
    """Tính năng không có trong gói hiện tại hoặc gói đã hết hạn (API trả 403, giao diện mời nâng cấp)."""


def thoi_gian_dung_thu():
    return pd.Timedelta(days=NGAY_DUNG_THU)


def gia(ma_goi, so_thang):
    """Số tiền phải trả: 12 tháng chỉ tính 10 tháng."""
    g = GOI[ma_goi]
    return g["gia_thang"] * (10 if so_thang == 12 else so_thang)


def bang_gia():
    return [{"ma": ma, **{k: g[k] for k in ("ten", "gia_thang", "mua_duoc", "toi_da_mat_hang", "mo_ta", "danh_cho", "tinh_nang")},
             "gia_nam": gia(ma, 12) if g["gia_thang"] else g["gia_thang"]} for ma, g in GOI.items()]


# ------------------------------------------------------------------ quyền theo gói
def con_ngay(khach, hn):
    return (pd.Timestamp(khach["ngay_het_han"]) - hn).days


def het_han(khach, hn):
    return con_ngay(khach, hn) < 0


def co_quyen(khach, tinh_nang, hn):
    return bool(khach) and not het_han(khach, hn) and tinh_nang in GOI[khach["goi"]]["tinh_nang"]


def kiem_ghi(khach, hn):
    if het_han(khach, hn):
        raise LoiGoi(f"Gói {GOI[khach['goi']]['ten']} đã hết hạn ngày {dv.ngay_vn(khach['ngay_het_han'])}: bạn vẫn xem được số liệu "
                     "nhưng chưa ghi thêm được. Hãy gia hạn ở trang Gói dịch vụ.")


def kiem_quyen(khach, tinh_nang, hn):
    kiem_ghi(khach, hn)
    if tinh_nang not in GOI[khach["goi"]]["tinh_nang"]:
        can = next(GOI[m]["ten"] for m in ("co_ban", "nang_cao") if tinh_nang in GOI[m]["tinh_nang"])
        raise LoiGoi(f"Gói {GOI[khach['goi']]['ten']} chưa có: {TINH_NANG[tinh_nang].split(':')[0].lower()}. "
                     f"Nâng lên gói {can} ở trang Gói dịch vụ để dùng.")


def kiem_them_mat_hang(pv, khach, hn):
    toi_da = GOI[khach["goi"]]["toi_da_mat_hang"]
    if toi_da is not None and len(pv.tim("mat_hang")) >= toi_da:
        raise LoiGoi(f"Gói {GOI[khach['goi']]['ten']} quản lý tối đa {toi_da} mặt hàng. Nâng lên gói Nâng cao để thêm.")


def thong_tin(khach, hn):
    """Gói của một khách, để giao diện biết hiện / khoá tính năng nào."""
    g, n = GOI[khach["goi"]], con_ngay(khach, hn)
    return {"ma": khach["goi"], "ten": g["ten"], "ngay_het_han": khach["ngay_het_han"], "con_ngay": n, "het_han": n < 0,
            "toi_da_mat_hang": g["toi_da_mat_hang"], "tinh_nang": [] if n < 0 else list(g["tinh_nang"])}


# ------------------------------------------------------------------ mua gói (người quản lý kho)
def thong_tin_chuyen_khoan():
    ngan_hang, so_tk, chu_tk = (os.environ.get(k, "").strip() for k in
                                ("SMARTSTOCK_NGAN_HANG", "SMARTSTOCK_SO_TAI_KHOAN", "SMARTSTOCK_CHU_TAI_KHOAN"))
    return {"da_cau_hinh": bool(ngan_hang and so_tk), "ngan_hang": ngan_hang, "so_tai_khoan": so_tk, "chu_tai_khoan": chu_tk}


def _yc_ra(yc):
    return dict(yc, ten_goi=GOI[yc["goi"]]["ten"], ten_trang_thai=TEN_TRANG_THAI_YC[yc["trang_thai"]])


def tao_yeu_cau(pv, ma_goi, so_thang, hn):
    """Tạo yêu cầu mua / gia hạn. Yêu cầu cũ còn chờ của kho này bị huỷ (mỗi lúc chỉ một yêu cầu chờ)."""
    if ma_goi not in GOI or not GOI[ma_goi]["mua_duoc"]:
        raise dv.LoiNhap("Gói này không mua trực tiếp được. Gói Doanh nghiệp hãy gửi liên hệ.")
    n = dv._so(so_thang, "Số tháng", 1, 12, nguyen=True)
    if n not in THANG_HOP_LE:
        raise dv.LoiNhap("Hãy chọn 1, 3, 6 hoặc 12 tháng.")
    pv.sua("yeu_cau_thanh_toan", {"trang_thai": "cho_xac_nhan"}, {"trang_thai": "huy"})
    ma = dv._ma("tt").upper().replace("TT-", "")
    yc = {"ma": ma, "goi": ma_goi, "so_thang": n, "so_tien": gia(ma_goi, n), "noi_dung_ck": f"SS {ma}", "trang_thai": "cho_xac_nhan",
          "ngay_tao": dv.chuoi_ngay(hn), "luc_tao": datetime.now().isoformat(), "ngay_xu_ly": None, "ly_do": ""}
    pv.them("yeu_cau_thanh_toan", yc)
    return _yc_ra(dict(yc, ma_kho=pv.ma_kho))


def yeu_cau_cua_toi(pv):
    return sorted((_yc_ra(y) for y in pv.tim("yeu_cau_thanh_toan")), key=lambda y: (y["ngay_tao"], y.get("luc_tao", "")), reverse=True)[:10]


def huy_yeu_cau(pv, ma):
    if not pv.sua("yeu_cau_thanh_toan", {"ma": ma, "trang_thai": "cho_xac_nhan"}, {"trang_thai": "huy"}):
        raise dv.LoiNhap("Không có yêu cầu nào đang chờ với mã này.")


def gui_lien_he(kho, d, hn):
    """Liên hệ gói Doanh nghiệp (trang bảng giá, không cần đăng nhập)."""
    ten, lien_he = str(d.get("ten") or "").strip()[:80], str(d.get("lien_he") or "").strip()[:120]
    if len(ten) < 2 or len(lien_he) < 6:
        raise dv.LoiNhap("Cần nhập tên và email hoặc số điện thoại để chúng tôi liên hệ lại.")
    kho.them("lien_he", {"ma": dv._ma("lh"), "ten": ten, "lien_he": lien_he, "loi_nhan": str(d.get("loi_nhan") or "").strip()[:500],
                         "ngay": dv.chuoi_ngay(hn), "da_xu_ly": False})


# ------------------------------------------------------------------ quản trị (admin)
def ds_khach(kho, hn):
    ra = []
    for k in kho.tim("khach"):
        n = con_ngay(k, hn)
        ra.append({"ma_kho": k["ma_kho"], "ten": k["ten"], "chu": k.get("chu", ""), "goi": k["goi"], "ten_goi": GOI[k["goi"]]["ten"],
                   "nganh": nganh.lay(k.get("nganh"))["ten"], "ngay_bat_dau": k.get("ngay_bat_dau"), "ngay_het_han": k["ngay_het_han"],
                   "con_ngay": n, "trang_thai": "het_han" if n < 0 else "sap_het" if n <= NGAY_SAP_HET else "con_han",
                   "so_tai_khoan": len(kho.tim("tai_khoan", ma_kho=k["ma_kho"])),
                   "so_mat_hang": len(kho.tim("mat_hang", ma_kho=k["ma_kho"])), "da_nhac": k.get("da_nhac")})
    return sorted(ra, key=lambda r: r["con_ngay"])


def _dat_goi(kho, khach, ma_goi, so_thang, hn):
    """Gia hạn tính từ ngày hết hạn cũ (còn hạn) hoặc từ hôm nay (đã hết hạn / đang dùng thử)."""
    goc = hn if khach["goi"] == "dung_thu" else max(pd.Timestamp(khach["ngay_het_han"]), hn)
    moi = dv.chuoi_ngay(goc + pd.DateOffset(months=so_thang))
    kho.sua("khach", {"ma_kho": khach["ma_kho"]}, {"goi": ma_goi, "ngay_het_han": moi, "da_nhac": None})
    return moi


def gia_han(kho, ma_kho, so_thang, hn, ma_goi=None):
    """Admin gia hạn tay (vd. khách gói Doanh nghiệp đã ký hợp đồng). ma_goi: đổi gói cùng lúc (tuỳ chọn)."""
    k = kho.tim_mot("khach", ma_kho=ma_kho)
    if not k:
        raise dv.LoiNhap("Không tìm thấy khách.")
    n = dv._so(so_thang, "Số tháng gia hạn", 1, 36, nguyen=True)
    if ma_goi and ma_goi not in GOI:
        raise dv.LoiNhap("Gói không hợp lệ.")
    goc = max(pd.Timestamp(k["ngay_het_han"]), hn)                         # hết hạn rồi thì tính từ hôm nay
    moi = dv.chuoi_ngay(goc + pd.DateOffset(months=n))
    kho.sua("khach", {"ma_kho": ma_kho}, {"ngay_het_han": moi, "da_nhac": None, **({"goi": ma_goi} if ma_goi else {})})
    return moi


def ghi_da_nhac(kho, ma_kho, hn):
    if not kho.sua("khach", {"ma_kho": ma_kho}, {"da_nhac": dv.chuoi_ngay(hn)}):
        raise dv.LoiNhap("Không tìm thấy khách.")


def ds_yeu_cau(kho):
    ten = {k["ma_kho"]: k["ten"] for k in kho.tim("khach")}
    thu_tu = {"cho_xac_nhan": 0, "da_xac_nhan": 1, "tu_choi": 2, "huy": 3}
    ds = [dict(_yc_ra(y), ten_khach=ten.get(y["ma_kho"], "?")) for y in kho.tim("yeu_cau_thanh_toan") if y["trang_thai"] != "huy"]
    return sorted(ds, key=lambda y: (thu_tu[y["trang_thai"]], y["ngay_tao"]), reverse=False)


def _yc_cho(kho, ma):
    yc = kho.tim_mot("yeu_cau_thanh_toan", ma=ma)
    if not yc or yc["trang_thai"] != "cho_xac_nhan":
        raise dv.LoiNhap("Không có yêu cầu nào đang chờ với mã này.")
    return yc


def xac_nhan_thanh_toan(kho, ma, hn):
    """Admin xác nhận đã nhận đủ tiền: đặt gói và gia hạn cho kho đó."""
    yc = _yc_cho(kho, ma)
    khach = kho.tim_mot("khach", ma_kho=yc["ma_kho"])
    moi = _dat_goi(kho, khach, yc["goi"], yc["so_thang"], hn)
    kho.sua("yeu_cau_thanh_toan", {"ma_kho": yc["ma_kho"], "ma": ma}, {"trang_thai": "da_xac_nhan", "ngay_xu_ly": dv.chuoi_ngay(hn)})
    return moi


def tu_choi_thanh_toan(kho, ma, ly_do, hn):
    yc = _yc_cho(kho, ma)
    kho.sua("yeu_cau_thanh_toan", {"ma_kho": yc["ma_kho"], "ma": ma},
            {"trang_thai": "tu_choi", "ngay_xu_ly": dv.chuoi_ngay(hn), "ly_do": str(ly_do or "").strip()[:200]})


def ds_lien_he(kho):
    return sorted(kho.tim("lien_he"), key=lambda x: (x["da_xu_ly"], x["ngay"]), reverse=False)


def xu_ly_lien_he(kho, ma):
    if not kho.sua("lien_he", {"ma": ma}, {"da_xu_ly": True}):
        raise dv.LoiNhap("Không tìm thấy liên hệ.")


def thong_ke(kho, hn):
    """Số liệu VẬN HÀNH dịch vụ (không phải số liệu kinh doanh của khách): khách theo gói, doanh thu gói ước tính."""
    khach = kho.tim("khach")
    con = [k for k in khach if not het_han(k, hn)]
    thang = dv.chuoi_ngay(hn)[:7]
    da_thu = [y for y in kho.tim("yeu_cau_thanh_toan", trang_thai="da_xac_nhan") if (y.get("ngay_xu_ly") or "")[:7] == thang]
    return {"so_khach": len(khach), "con_han": len(con),
            "theo_goi": {GOI[m]["ten"]: sum(k["goi"] == m for k in con) for m in GOI},
            "doanh_thu_thang_uoc_tinh": sum(GOI[k["goi"]]["gia_thang"] or 0 for k in con),
            "da_thu_thang_nay": sum(y["so_tien"] for y in da_thu),
            "yeu_cau_cho": len(kho.tim("yeu_cau_thanh_toan", trang_thai="cho_xac_nhan")),
            "lien_he_chua_xu_ly": len(kho.tim("lien_he", da_xu_ly=False))}
