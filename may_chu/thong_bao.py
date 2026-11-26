# -*- coding: utf-8 -*-
"""
THÔNG BÁO trong app (chuông ở đầu trang), RIÊNG CHO TỪNG VAI TRÒ. Chưa gửi email / Zalo thật.

nguoi_nhan:
  "quan_tri"   mọi admin: đăng ký mới chờ duyệt, yêu cầu thanh toán, liên hệ gói Doanh nghiệp, kiểm tra cuối ngày, báo cáo doanh số ngày
  "kho"        người quản lý một kho (ma_kho): được duyệt / từ chối / khoá, gói, thanh toán, điểm bất thường, YÊU CẦU CỦA CHỦ SẠP
  "tat_ca_kho" mọi người quản lý kho: thông báo chung admin gửi
  "chu_hang"   một chủ sạp (ma_kho + ma_chu_hang): hàng của mình đã nhập, đã xuất, kiểm kho, kho đã đặt thêm, điểm bất thường của hàng mình
nguon (ai gây ra sự việc, giao diện tô màu theo nguồn):
  he_thong = vàng · chu_hang (chủ sạp) = xanh dương · chu_kho = tím · quan_tri (admin) = xanh lá · nha_cung_cap = cam
Đã đọc lưu theo từng tài khoản (da_doc = danh sách mã tài khoản).
Admin còn có LUỒNG HOẠT ĐỘNG: toàn bộ nhật ký giao dịch của mọi kho, cùng cách tô màu (hoat_dong).
"""
import time

from . import dich_vu as dv
from . import nhat_ky

LOAI = {"dang_ky": "Đăng ký mới", "thanh_toan": "Thanh toán", "lien_he": "Liên hệ", "kiem_tra": "Kiểm tra", "bao_cao": "Báo cáo",
        "tai_khoan": "Tài khoản", "goi": "Gói dịch vụ", "chung": "Thông báo chung", "hang": "Hàng hoá", "don": "Đơn hàng",
        "yeu_cau": "Yêu cầu của chủ sạp"}
NGUON = {"he_thong": "Hệ thống", "chu_hang": "Chủ sạp", "chu_kho": "Chủ kho", "quan_tri": "Admin", "nha_cung_cap": "Nhà cung cấp"}


def gui(kho, nguoi_nhan, tieu_de, noi_dung, loai, hn, ma_kho=None, lien_ket=None, nguoi_gui="Hệ thống", nguon=None, ma_chu_hang=None):
    doc = {"ma": dv._ma("tb"), "nguoi_nhan": nguoi_nhan, "ma_kho": ma_kho, "ma_chu_hang": ma_chu_hang, "tieu_de": str(tieu_de)[:150],
           "noi_dung": str(noi_dung)[:2000], "loai": loai, "lien_ket": lien_ket, "luc": nhat_ky.luc(hn), "nguoi_gui": nguoi_gui,
           "nguon": nguon or ("he_thong" if nguoi_gui == "Hệ thống" else "quan_tri"), "da_doc": [], "stt": time.time_ns()}
    kho.them("thong_bao", doc)
    return doc


def gui_chu_hang(kho, ma_kho, ma_chu_hang, tieu_de, noi_dung, loai, hn, nguoi_gui, nguon="chu_kho", lien_ket="#/lich-su"):
    """Báo một chủ sạp. Không gửi nếu đó là phần hàng của chính chủ kho (chủ kho đã tự làm việc đó).
    lien_ket: bấm thông báo thì mở màn hình này (việc cần chủ sạp làm, như duyệt đề xuất, phải dẫn tới chỗ có nút)."""
    la_chu_kho = any(t.get("ma_chu_hang") == ma_chu_hang for t in kho.tim("tai_khoan", ma_kho=ma_kho, vai_tro="chu_kho"))
    if ma_chu_hang and not la_chu_kho:
        return gui(kho, "chu_hang", tieu_de, noi_dung, loai, hn, ma_kho=ma_kho, ma_chu_hang=ma_chu_hang, nguoi_gui=nguoi_gui, nguon=nguon,
                   lien_ket=lien_ket)
    return None


def _cua(kho, tk):
    if tk["vai_tro"] == "quan_tri":
        return kho.tim("thong_bao", nguoi_nhan="quan_tri")
    if tk["vai_tro"] == "chu_hang":
        return kho.tim("thong_bao", nguoi_nhan="chu_hang", ma_kho=tk["ma_kho"], ma_chu_hang=tk["ma_chu_hang"])
    return kho.tim("thong_bao", nguoi_nhan="kho", ma_kho=tk["ma_kho"]) + kho.tim("thong_bao", nguoi_nhan="tat_ca_kho")


def _nguon(x):
    return x.get("nguon") or ("he_thong" if x.get("nguoi_gui", "Hệ thống") == "Hệ thống" else "quan_tri")


def cua_toi(kho, tk, gioi_han=50):
    ds = sorted(_cua(kho, tk), key=lambda x: (x["luc"], x.get("stt", 0)), reverse=True)        # cùng giây: ghi sau đứng trước
    ra = [dict({k: v for k, v in x.items() if k != "da_doc"}, da_doc=tk["ma"] in (x.get("da_doc") or []), nguon=_nguon(x),
               ten_nguon=NGUON[_nguon(x)], ten_loai=LOAI.get(x["loai"], x["loai"])) for x in ds]
    return {"thong_bao": ra[:gioi_han], "chua_doc": sum(not x["da_doc"] for x in ra), "nguon": NGUON}


def danh_dau_da_doc(kho, tk, ma=None):
    n = 0
    for x in _cua(kho, tk):
        if (ma is None or x["ma"] == ma) and tk["ma"] not in (x.get("da_doc") or []):
            kho.sua("thong_bao", {"ma": x["ma"]}, {"da_doc": (x.get("da_doc") or []) + [tk["ma"]]})
            n += 1
    return n


def hoat_dong(kho, nguon=None, ma_kho=None, gioi_han=200):
    """Admin: toàn bộ luồng việc của mọi kho (nhật ký giao dịch + thông báo hệ thống), mới nhất trước, tô màu theo nguồn."""
    ten_kho = {k["ma_kho"]: k["ten"] for k in kho.tim("khach")}
    ds = [{"luc": x["luc"], "nguon": x["vai_tro"] if x["vai_tro"] in NGUON else "he_thong", "tieu_de": nhat_ky.TEN_HANH_DONG.get(x["hanh_dong"], x["hanh_dong"]),
           "noi_dung": x["mo_ta"], "ai": x.get("ten_nguoi") or "", "ma_kho": x.get("ma_kho"), "ten_kho": ten_kho.get(x.get("ma_kho"), ""), "stt": x.get("stt", 0)}
          for x in kho.tim("nhat_ky", **({"ma_kho": ma_kho} if ma_kho else {})) if x["hanh_dong"] != "dang_nhap"]
    ds += [{"luc": x["luc"], "nguon": "he_thong", "tieu_de": x["tieu_de"], "noi_dung": x["noi_dung"], "ai": "Hệ thống",
            "ma_kho": x.get("ma_kho"), "ten_kho": ten_kho.get(x.get("ma_kho"), ""), "stt": x.get("stt", 0)}
           for x in kho.tim("thong_bao", nguoi_nhan="quan_tri") if _nguon(x) == "he_thong" and (not ma_kho or x.get("ma_kho") == ma_kho)]
    dem = {n: sum(x["nguon"] == n for x in ds) for n in NGUON}
    if nguon in NGUON:
        ds = [x for x in ds if x["nguon"] == nguon]
    ds.sort(key=lambda x: (x["luc"], x["stt"]), reverse=True)
    return {"hoat_dong": [dict(x, ten_nguon=NGUON[x["nguon"]]) for x in ds[:gioi_han]], "dem": dem, "nguon": NGUON}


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
