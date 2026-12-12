# -*- coding: utf-8 -*-
"""
PHÊ DUYỆT TÀI KHOẢN BÊN MUA (người quản lý kho dịch vụ) và THÔNG TIN TÀI KHOẢN cho admin.

  cho_duyet  vừa tự đăng ký: đăng nhập được nhưng chỉ thấy màn hình "đang chờ duyệt"
  da_duyet   dùng bình thường; gói Dùng thử 30 ngày tính TỪ NGÀY DUYỆT
  tu_choi    không dùng được, thấy lý do
  khoa       admin tạm khoá (vd. nghi tài khoản giả, vi phạm); mở lại được
Kho cũ (trước khi có phê duyệt) không có trường này: coi là đã duyệt. Chủ hàng theo trạng thái của kho mình.
Admin thấy họ tên, email / SĐT đăng nhập, liên hệ, địa chỉ, lần đăng nhập cuối; KHÔNG bao giờ thấy mật khẩu (kể cả dạng băm).
"""
from datetime import datetime

import pandas as pd

from tinh_toan import nganh

from . import dich_vu as dv
from . import goi_dich_vu as gdv
from . import nhat_ky
from . import thong_bao as tb

TEN_TRANG_THAI = {"cho_duyet": "Chờ duyệt", "da_duyet": "Đã duyệt", "tu_choi": "Bị từ chối", "khoa": "Đang khoá"}
NGAY_CHO_LAU = 2


def trang_thai(khach):
    return (khach or {}).get("trang_thai_duyet") or "da_duyet"


def cau_chan(khach):
    """Câu báo cho tài khoản chưa dùng được; None nếu dùng bình thường."""
    t = trang_thai(khach)
    if t == "da_duyet":
        return None
    ly_do = (khach.get("ly_do_duyet") or "").strip().rstrip(".") + "."            # lý do admin gõ thường không có dấu chấm cuối
    ly_do = "" if ly_do == "." else ly_do
    return {"cho_duyet": "Tài khoản đang chờ nhóm vận hành duyệt (thường trong 1 ngày làm việc).",
            "tu_choi": "Đăng ký chưa được duyệt" + (f": {ly_do}" if ly_do else ".") + " Hãy liên hệ nhóm vận hành nếu cần.",
            "khoa": "Tài khoản kho đang bị tạm khoá" + (f": {ly_do}" if ly_do else ".") + " Hãy liên hệ nhóm vận hành."}[t]


def _tk_ra(t, ten_ch):
    return {"ma": t["ma"], "ten": t["ten"], "vai_tro": t["vai_tro"], "dinh_danh": t.get("dinh_danh"), "demo": bool(t.get("demo")),
            "lan_dang_nhap_cuoi": t.get("lan_dang_nhap_cuoi"), "ten_chu_hang": ten_ch.get(t.get("ma_chu_hang"), ""),
            "dang_bi_khoa_mat_khau": bool(t.get("khoa_den")) and datetime.fromisoformat(t["khoa_den"]) > dv.bay_gio()}   # hết giờ khoá là hết


def ds_tai_khoan(kho, hn):
    """Mỗi kho (bên mua) một dòng: thông tin đăng ký, trạng thái duyệt, gói, các tài khoản thuộc kho."""
    ra = []
    for k in kho.tim("khach"):
        mk = k["ma_kho"]
        ten_ch = {c["ma"]: c["ten"] for c in kho.tim("chu_hang", ma_kho=mk)}
        tks = kho.tim("tai_khoan", ma_kho=mk)
        quan_ly = next((t for t in tks if t["vai_tro"] == "chu_kho"), {})
        dang_nhap = [t.get("lan_dang_nhap_cuoi") for t in tks if t.get("lan_dang_nhap_cuoi")]
        t = trang_thai(k)
        ngay_dk = k.get("ngay_dang_ky") or k.get("ngay_bat_dau")
        ra.append({"ma_kho": mk, "ten_kho": k["ten"], "chu": k.get("chu", ""), "dinh_danh": quan_ly.get("dinh_danh"),
                   "sdt_lien_he": k.get("sdt_lien_he") or "", "dia_chi": k.get("dia_chi") or "",
                   "so_chu_hang_du_kien": k.get("so_chu_hang_du_kien"), "nganh": nganh.lay(k.get("nganh"))["ten"],
                   "ngay_dang_ky": ngay_dk, "ngay_duyet": k.get("ngay_duyet"), "trang_thai_duyet": t, "ten_trang_thai": TEN_TRANG_THAI[t],
                   "ly_do": k.get("ly_do_duyet") or "", "cho_ngay": (hn - pd.Timestamp(ngay_dk)).days if t == "cho_duyet" and ngay_dk else None,
                   "goi": k["goi"], "ten_goi": gdv.GOI[k["goi"]]["ten"], "ngay_het_han": k["ngay_het_han"],
                   "lan_dang_nhap_cuoi": max(dang_nhap) if dang_nhap else None,
                   "tai_khoan": sorted((_tk_ra(x, ten_ch) for x in tks), key=lambda x: (x["vai_tro"] != "chu_kho", x["ten"]))})
    thu_tu = {"cho_duyet": 0, "khoa": 1, "tu_choi": 2, "da_duyet": 3}
    return sorted(ra, key=lambda r: (thu_tu[r["trang_thai_duyet"]], r["ngay_dang_ky"] or ""))


def _khach(kho, ma_kho):
    k = kho.tim_mot("khach", ma_kho=ma_kho)
    if not k:
        raise dv.LoiNhap("Không tìm thấy kho.")
    return k


def doi_trang_thai(kho, tk_admin, ma_kho, viec, ly_do, hn):
    """viec: duyet | tu_choi | khoa | mo_khoa. Ghi nhật ký và báo cho người quản lý kho."""
    k, ly_do = _khach(kho, ma_kho), str(ly_do or "").strip()[:200]
    t = trang_thai(k)
    hop_le = {"duyet": ("cho_duyet", "tu_choi"), "tu_choi": ("cho_duyet",), "khoa": ("da_duyet",), "mo_khoa": ("khoa",)}
    if viec not in hop_le:
        raise dv.LoiNhap("Việc không hợp lệ.")
    if t not in hop_le[viec]:
        raise dv.LoiNhap(f"Tài khoản đang ở trạng thái \"{TEN_TRANG_THAI[t]}\" nên không làm được việc này.")
    if viec in ("tu_choi", "khoa") and len(ly_do) < 3:
        raise dv.LoiNhap("Hãy ghi lý do để khách biết.")
    gt = {"trang_thai_duyet": {"duyet": "da_duyet", "tu_choi": "tu_choi", "khoa": "khoa", "mo_khoa": "da_duyet"}[viec],
          "ly_do_duyet": ly_do if viec in ("tu_choi", "khoa") else ""}
    if viec == "duyet":
        gt["ngay_duyet"] = dv.chuoi_ngay(hn)
        if k["goi"] == "dung_thu":                                  # dùng thử tính từ ngày được duyệt
            gt.update(ngay_bat_dau=dv.chuoi_ngay(hn), ngay_het_han=dv.chuoi_ngay(hn + gdv.thoi_gian_dung_thu()))
    kho.sua("khach", {"ma_kho": ma_kho}, gt)
    hanh_dong = {"duyet": "duyet_tai_khoan", "tu_choi": "tu_choi_tai_khoan", "khoa": "khoa_tai_khoan", "mo_khoa": "mo_khoa_tai_khoan"}[viec]
    nhat_ky.ghi(kho, ma_kho, nhat_ky.nguoi(tk_admin), hanh_dong,
                f"{nhat_ky.TEN_HANH_DONG[hanh_dong]}: {k['ten']}" + (f" · lý do: {ly_do}" if gt["ly_do_duyet"] else ""), hn)
    tieu_de, noi_dung = {
        "duyet": ("Tài khoản đã được duyệt", f"Kho {k['ten']} đã được duyệt. Bạn có {gdv.NGAY_DUNG_THU} ngày dùng thử đủ tính năng, tính từ hôm nay."
                  if k["goi"] == "dung_thu" else f"Kho {k['ten']} đã được duyệt."),
        "tu_choi": ("Đăng ký chưa được duyệt", f"Lý do: {ly_do}"),
        "khoa": ("Tài khoản bị tạm khoá", f"Lý do: {ly_do}"),
        "mo_khoa": ("Tài khoản đã được mở khoá", f"Kho {k['ten']} dùng lại bình thường."),
    }[viec]
    tb.gui(kho, "kho", tieu_de, noi_dung, "tai_khoan", hn, ma_kho=ma_kho, nguoi_gui=tk_admin["ten"])
    return gt["trang_thai_duyet"]
