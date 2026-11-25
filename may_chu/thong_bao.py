# -*- coding: utf-8 -*-
"""
THÔNG BÁO trong app (chuông ở đầu trang). Chưa gửi email / Zalo thật.

nguoi_nhan:
  "quan_tri"   mọi admin: đăng ký mới chờ duyệt, yêu cầu thanh toán, liên hệ gói Doanh nghiệp, kiểm tra cuối ngày, báo cáo doanh số ngày
  "kho"        người quản lý một kho (ma_kho): được duyệt / từ chối / khoá, gói được kích hoạt, thanh toán bị từ chối, điểm bất thường của kho
  "tat_ca_kho" mọi người quản lý kho: thông báo chung admin gửi
Đã đọc lưu theo từng tài khoản (da_doc = danh sách mã tài khoản).
"""
from . import dich_vu as dv
from . import nhat_ky

LOAI = {"dang_ky": "Đăng ký mới", "thanh_toan": "Thanh toán", "lien_he": "Liên hệ", "kiem_tra": "Kiểm tra", "bao_cao": "Báo cáo",
        "tai_khoan": "Tài khoản", "goi": "Gói dịch vụ", "chung": "Thông báo chung"}


def gui(kho, nguoi_nhan, tieu_de, noi_dung, loai, hn, ma_kho=None, lien_ket=None, nguoi_gui="Hệ thống"):
    doc = {"ma": dv._ma("tb"), "nguoi_nhan": nguoi_nhan, "ma_kho": ma_kho, "tieu_de": str(tieu_de)[:150], "noi_dung": str(noi_dung)[:2000],
           "loai": loai, "lien_ket": lien_ket, "luc": nhat_ky.luc(hn), "nguoi_gui": nguoi_gui, "da_doc": []}
    kho.them("thong_bao", doc)
    return doc


def _cua(kho, tk):
    if tk["vai_tro"] == "quan_tri":
        return kho.tim("thong_bao", nguoi_nhan="quan_tri")
    if tk["vai_tro"] != "chu_kho":
        return []
    return kho.tim("thong_bao", nguoi_nhan="kho", ma_kho=tk["ma_kho"]) + kho.tim("thong_bao", nguoi_nhan="tat_ca_kho")


def cua_toi(kho, tk, gioi_han=50):
    ds = sorted(_cua(kho, tk), key=lambda x: x["luc"], reverse=True)
    ra = [dict({k: v for k, v in x.items() if k != "da_doc"}, da_doc=tk["ma"] in (x.get("da_doc") or []),
               ten_loai=LOAI.get(x["loai"], x["loai"])) for x in ds]
    return {"thong_bao": ra[:gioi_han], "chua_doc": sum(not x["da_doc"] for x in ra)}


def danh_dau_da_doc(kho, tk, ma=None):
    n = 0
    for x in _cua(kho, tk):
        if (ma is None or x["ma"] == ma) and tk["ma"] not in (x.get("da_doc") or []):
            kho.sua("thong_bao", {"ma": x["ma"]}, {"da_doc": (x.get("da_doc") or []) + [tk["ma"]]})
            n += 1
    return n


def admin_gui(kho, tk, d, hn):
    """Admin gửi thông báo cho tất cả kho hoặc một kho."""
    tieu_de, noi_dung, doi_tuong = (str(d.get(k) or "").strip() for k in ("tieu_de", "noi_dung", "doi_tuong"))
    if len(tieu_de) < 3 or len(noi_dung) < 3:
        raise dv.LoiNhap("Cần nhập tiêu đề và nội dung thông báo.")
    if doi_tuong in ("", "tat_ca"):
        tb, ten = gui(kho, "tat_ca_kho", tieu_de, noi_dung, "chung", hn, nguoi_gui=tk["ten"]), "tất cả kho"
    else:
        khach = kho.tim_mot("khach", ma_kho=doi_tuong)
        if not khach:
            raise dv.LoiNhap("Không tìm thấy kho nhận thông báo.")
        tb, ten = gui(kho, "kho", tieu_de, noi_dung, "chung", hn, ma_kho=doi_tuong, nguoi_gui=tk["ten"]), khach["ten"]
    nhat_ky.ghi(kho, None if doi_tuong in ("", "tat_ca") else doi_tuong, nhat_ky.nguoi(tk), "gui_thong_bao",
                f"Gửi thông báo \"{tieu_de}\" cho {ten}", hn)
    return tb


def da_gui(kho):
    """Thông báo chung / theo kho admin đã gửi (để xem lại), kèm số người đã đọc."""
    ten = {k["ma_kho"]: k["ten"] for k in kho.tim("khach")}
    ds = [x for x in kho.tim("thong_bao", loai="chung")]
    return sorted([dict({k: v for k, v in x.items() if k != "da_doc"}, so_da_doc=len(x.get("da_doc") or []),
                        gui_toi="Tất cả kho" if x["nguoi_nhan"] == "tat_ca_kho" else ten.get(x.get("ma_kho"), "?")) for x in ds],
                  key=lambda x: x["luc"], reverse=True)
