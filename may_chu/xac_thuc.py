# -*- coding: utf-8 -*-
"""
TÀI KHOẢN, ĐĂNG NHẬP VÀ VAI TRÒ.

Đăng nhập bằng email hoặc số điện thoại + mật khẩu. Mật khẩu KHÔNG lưu dạng chữ: chỉ lưu chuỗi băm PBKDF2-SHA256
(thư viện chuẩn Python) kèm muối ngẫu nhiên. Sai 5 lần liên tiếp thì khoá 5 phút. Phiên hết hạn sau 30 ngày.

Hai cổng đăng nhập tách riêng:
  cong="user"     : Người quản lý kho và Chủ hàng gửi kho (một form chung, vai trò lấy từ tài khoản)
  cong="quan_tri" : Admin (bên bán dịch vụ), ở đường dẫn riêng
Nhà cung cấp không có tài khoản: vào bằng liên kết của từng đơn hàng.

Cách tạo tài khoản:
  - Ai cũng tự đăng ký được tài khoản Người quản lý kho: tạo luôn một kho mới ở gói Dùng thử.
  - Chủ hàng gửi kho đăng ký bằng MÃ MỜI do người quản lý kho tạo (dùng một lần, hết hạn sau 7 ngày).
  - Tài khoản admin chỉ có trong dữ liệu mẫu / do người vận hành tạo; không đăng ký qua web.

Vai trò (mã nội bộ giữ nguyên từ V1.1):
  quan_tri : Admin; xem khách, gói, thanh toán; KHÔNG xem số liệu kinh doanh của khách
  chu_kho  : Người quản lý kho; toàn quyền trong kho của mình
  chu_hang : Chủ hàng gửi kho; chỉ XEM phần hàng của mình
"""
import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta

from tinh_toan import nganh

from . import dich_vu as dv
from . import goi_dich_vu as gdv

TEN_VAI_TRO = {"quan_tri": "Admin", "chu_kho": "Người quản lý kho", "chu_hang": "Chủ hàng gửi kho"}
SO_VONG_BAM = 200_000
SAI_TOI_DA, PHUT_KHOA = 5, 5
NGAY_PHIEN = 30
NGAY_MA_MOI = 7
MAT_KHAU_TOI_THIEU = 8
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_KY_TU_MA_MOI = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"            # bỏ chữ dễ nhầm (O/0, I/1)


def che_do_demo():
    return os.environ.get("SMARTSTOCK_DEMO", "1") != "0"


def bay_gio():
    return dv.bay_gio()                                       # giờ Việt Nam, chung với hom_nay / luc_nay


# ------------------------------------------------------------------ mật khẩu
def bam_mat_khau(mat_khau, muoi=None):
    muoi = muoi or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", mat_khau.encode("utf-8"), bytes.fromhex(muoi), SO_VONG_BAM).hex()
    return f"pbkdf2_sha256${SO_VONG_BAM}${muoi}${h}"


def kiem_mat_khau(mat_khau, chuoi_bam):
    try:
        ten, vong, muoi, h = (chuoi_bam or "").split("$")
        tinh = hashlib.pbkdf2_hmac("sha256", str(mat_khau).encode("utf-8"), bytes.fromhex(muoi), int(vong)).hex()
    except (ValueError, TypeError):
        return False
    return ten == "pbkdf2_sha256" and hmac.compare_digest(tinh, h)


def _mat_khau_hop_le(mat_khau):
    mk = str(mat_khau or "")
    if len(mk) < MAT_KHAU_TOI_THIEU:
        raise dv.LoiNhap(f"Mật khẩu cần ít nhất {MAT_KHAU_TOI_THIEU} ký tự.")
    if len(mk) > 128:
        raise dv.LoiNhap("Mật khẩu quá dài.")
    return mk


# ------------------------------------------------------------------ định danh: email hoặc số điện thoại
def chuan_dinh_danh(s):
    """Email → viết thường; số điện thoại → chỉ chữ số, +84 / 84 đầu đổi thành 0. Sai dạng thì báo lỗi."""
    s = str(s or "").strip()
    if "@" in s:
        s = s.lower()
        if not _EMAIL.match(s) or len(s) > 120:
            raise dv.LoiNhap("Email chưa đúng dạng.")
        return s
    so = re.sub(r"\D", "", s)
    if so.startswith("84") and len(so) >= 11:
        so = "0" + so[2:]
    if not (so.startswith("0") and 10 <= len(so) <= 11):
        raise dv.LoiNhap("Hãy nhập email hoặc số điện thoại (10–11 số, bắt đầu bằng 0).")
    return so


def _ten(s, nhan, toi_da=80):
    s = str(s or "").strip()
    if len(s) < 2:
        raise dv.LoiNhap(f"Cần nhập {nhan}.")
    return s[:toi_da]


def _chua_dung(kho, dinh_danh):
    if kho.tim_mot("tai_khoan", dinh_danh=dinh_danh):
        raise dv.LoiNhap("Email / số điện thoại này đã có tài khoản. Hãy đăng nhập.")


# ------------------------------------------------------------------ đăng nhập, phiên
def dang_nhap(kho, dinh_danh, mat_khau, cong="user"):
    """Trả về (token, tài khoản). Sai thì ném LoiNhap với câu chung (không lộ tài khoản có tồn tại hay không)."""
    sai = dv.LoiNhap("Email / số điện thoại hoặc mật khẩu chưa đúng.")
    try:
        dd = chuan_dinh_danh(dinh_danh)
    except dv.LoiNhap:
        raise sai from None
    tk = kho.tim_mot("tai_khoan", dinh_danh=dd)
    if not tk or (tk.get("demo") and not che_do_demo()):
        raise sai
    bg = bay_gio()
    if tk.get("khoa_den") and datetime.fromisoformat(tk["khoa_den"]) > bg:
        raise dv.LoiNhap(f"Bạn nhập sai quá nhiều lần. Hãy thử lại sau {PHUT_KHOA} phút.")
    if not kiem_mat_khau(mat_khau, tk.get("mat_khau_bam")):
        n = int(tk.get("sai_lien_tiep") or 0) + 1
        kho.sua("tai_khoan", {"ma": tk["ma"]}, {"sai_lien_tiep": n,
                                                "khoa_den": (bg + timedelta(minutes=PHUT_KHOA)).isoformat() if n >= SAI_TOI_DA else None})
        raise sai
    la_admin = tk["vai_tro"] == "quan_tri"
    if (cong == "quan_tri") != la_admin:                       # mỗi cổng chỉ nhận đúng loại tài khoản của nó
        raise dv.LoiNhap("Tài khoản admin hãy đăng nhập ở trang quản trị." if la_admin
                         else "Trang này chỉ dành cho admin. Hãy đăng nhập ở trang chính.")
    kho.sua("tai_khoan", {"ma": tk["ma"]}, {"sai_lien_tiep": 0, "khoa_den": None, "lan_dang_nhap_cuoi": bg.isoformat(timespec="minutes")})
    tk = dict(tk, lan_dang_nhap_cuoi=bg.isoformat(timespec="minutes"))
    token = secrets.token_urlsafe(24)
    kho.them("phien", {"token": token, "ma_tai_khoan": tk["ma"], "het_han": (bg + timedelta(days=NGAY_PHIEN)).isoformat()})
    return token, tk


def nguoi_dung(kho, token):
    phien = kho.tim_mot("phien", token=token) if token else None
    if not phien:
        return None
    if phien.get("het_han") and datetime.fromisoformat(phien["het_han"]) < bay_gio():
        kho.xoa("phien", token=token)
        return None
    tk = kho.tim_mot("tai_khoan", ma=phien["ma_tai_khoan"])
    if not tk or (tk.get("demo") and not che_do_demo()):
        return None
    return tk


def dang_xuat(kho, token):
    kho.xoa("phien", token=token)


def doi_mat_khau(kho, tk, cu, moi, token_giu=None):
    """token_giu: phiên đang dùng để đổi (giữ lại). Mọi phiên khác của tài khoản bị đăng xuất: đổi mật khẩu vì nghi lộ thì
    người đang giữ phiên cũ không được dùng tiếp."""
    if tk.get("demo"):                                        # mật khẩu mẫu in sẵn ở trang đăng nhập: một người đổi là mọi người mất lối vào
        raise dv.LoiNhap("Đây là tài khoản mẫu dùng chung nên không đổi mật khẩu được. Hãy đăng ký tài khoản riêng để đặt mật khẩu của bạn.")
    if not kiem_mat_khau(cu, tk.get("mat_khau_bam")):
        raise dv.LoiNhap("Mật khẩu hiện tại chưa đúng.")
    if kiem_mat_khau(moi, tk.get("mat_khau_bam")):            # "đổi" mà giữ nguyên: người dùng tưởng đã an toàn, phiên khác lại bị đăng xuất vô cớ
        raise dv.LoiNhap("Mật khẩu mới phải khác mật khẩu hiện tại.")
    kho.sua("tai_khoan", {"ma": tk["ma"]}, {"mat_khau_bam": bam_mat_khau(_mat_khau_hop_le(moi))})
    for p in kho.tim("phien", ma_tai_khoan=tk["ma"]):
        if p["token"] != token_giu:
            kho.xoa("phien", token=p["token"])


def ds_tai_khoan_demo(kho):
    """Tài khoản mẫu cho trang đăng nhập user (KHÔNG gồm admin). Rỗng khi tắt chế độ demo."""
    if not che_do_demo():
        return []
    khach = {k["ma_kho"]: k for k in kho.tim("khach")}
    ra = []
    for t in kho.tim("tai_khoan", demo=True):
        if t["vai_tro"] == "quan_tri":
            continue
        k = khach.get(t.get("ma_kho")) or {}
        ra.append({"dinh_danh": t["dinh_danh"], "ten": t["ten"], "ten_vai_tro": TEN_VAI_TRO[t["vai_tro"]], "ten_kho": k.get("ten", ""),
                   "ma_goi": k.get("goi"), "ngay_het_han": k.get("ngay_het_han"), "trang_thai_duyet": k.get("trang_thai_duyet", "da_duyet")})
    return ra


# ------------------------------------------------------------------ đăng ký
def dang_ky_quan_ly_kho(kho, d, hn):
    """Tự đăng ký: tạo một kho mới ở trạng thái CHỜ DUYỆT (gói Dùng thử, 30 ngày tính lại từ ngày admin duyệt)
    + tài khoản Người quản lý kho + bản ghi chủ hàng cho chính họ. Thông tin thêm để admin xét: địa chỉ kho, SĐT liên hệ,
    số chủ hàng dự kiến (không bắt buộc ở máy chủ; form bắt nhập)."""
    ten, ten_kho = _ten(d.get("ten"), "họ tên"), _ten(d.get("ten_kho"), "tên kho / cửa hàng")
    ma_nganh = d.get("nganh") or nganh.MAC_DINH
    if ma_nganh not in nganh.GOI:
        raise dv.LoiNhap("Ngành hàng không có trong danh sách.")
    dd, mk = chuan_dinh_danh(d.get("dinh_danh")), _mat_khau_hop_le(d.get("mat_khau"))
    _chua_dung(kho, dd)
    sdt = str(d.get("sdt_lien_he") or "").strip()
    sdt = chuan_dinh_danh(sdt) if sdt else ""
    if sdt and "@" in sdt:
        raise dv.LoiNhap("SĐT liên hệ chưa đúng dạng.")
    so_ch = d.get("so_chu_hang_du_kien")
    so_ch = int(dv._so(so_ch, "Số chủ hàng dự kiến", 0, 1000, nguyen=True)) if so_ch not in (None, "") else None
    ma_kho, ma_ch, ma_tk = dv._ma("kho"), dv._ma("ch"), dv._ma("tk")
    kho.them("khach", {"ma_kho": ma_kho, "ten": ten_kho, "chu": ten, "nganh": ma_nganh, "goi": "dung_thu",
                       "ngay_bat_dau": dv.chuoi_ngay(hn), "ngay_het_han": dv.chuoi_ngay(hn + gdv.thoi_gian_dung_thu()),
                       "da_nhac": None, "lien_he": dd, "trang_thai_duyet": "cho_duyet", "ngay_dang_ky": dv.chuoi_ngay(hn),
                       "dia_chi": str(d.get("dia_chi") or "").strip()[:200], "sdt_lien_he": sdt, "so_chu_hang_du_kien": so_ch})
    kho.them("chu_hang", {"ma_kho": ma_kho, "ma": ma_ch, "ten": f"{ten_kho} (chủ kho)", "dien_thoai": ""})
    kho.them("tai_khoan", {"ma": ma_tk, "ten": ten, "vai_tro": "chu_kho", "ma_kho": ma_kho, "ma_chu_hang": ma_ch,
                           "dinh_danh": dd, "mat_khau_bam": bam_mat_khau(mk), "demo": False})
    return ma_tk


def tao_ma_moi(pv, ma_chu_hang, hn):
    """Người quản lý kho mời một chủ hàng (đã có trong danh mục) tạo tài khoản. Mã cũ chưa dùng của chủ hàng đó bị thay."""
    ch = pv.tim_mot("chu_hang", ma=ma_chu_hang)
    if not ch:
        raise dv.LoiNhap("Hãy chọn một chủ hàng có trong danh mục.")
    if pv.kho.tim_mot("tai_khoan", ma_kho=pv.ma_kho, ma_chu_hang=ma_chu_hang, vai_tro="chu_hang"):
        raise dv.LoiNhap(f"{ch['ten']} đã có tài khoản rồi.")
    pv.xoa("ma_moi", ma_chu_hang=ma_chu_hang, da_dung=False)
    ma = "".join(secrets.choice(_KY_TU_MA_MOI) for _ in range(8))
    pv.them("ma_moi", {"ma": ma, "ma_chu_hang": ma_chu_hang, "ten_chu_hang": ch["ten"], "da_dung": False,
                       "ngay_tao": dv.chuoi_ngay(hn), "het_han": dv.chuoi_ngay(hn + timedelta(days=NGAY_MA_MOI))})
    return ma


def ds_ma_moi(pv, hn):
    hom_nay = dv.chuoi_ngay(hn)
    return [m for m in pv.tim("ma_moi", da_dung=False) if m["het_han"] >= hom_nay]


def thu_hoi_ma_moi(pv, ma):
    if not pv.xoa("ma_moi", ma=ma, da_dung=False):
        raise dv.LoiNhap("Không tìm thấy mã mời còn hiệu lực.")


def xem_ma_moi(kho, ma, hn):
    """Kiểm tra mã mời (trang đăng ký của chủ hàng): trả về tên kho, tên chủ hàng."""
    m = kho.tim_mot("ma_moi", ma=str(ma or "").strip().upper(), da_dung=False)
    if not m or m["het_han"] < dv.chuoi_ngay(hn) or not kho.tim_mot("chu_hang", ma_kho=m["ma_kho"], ma=m["ma_chu_hang"]):
        raise dv.LoiNhap("Mã mời không đúng hoặc đã hết hạn. Hãy xin người quản lý kho mã mới.")    # kể cả mã của chủ hàng đã bị xoá
    khach = kho.tim_mot("khach", ma_kho=m["ma_kho"]) or {}
    return m, khach


def dang_ky_chu_hang(kho, d, hn):
    m, khach = xem_ma_moi(kho, d.get("ma_moi"), hn)
    gdv.kiem_quyen(khach, "chu_hang", hn)
    ten = _ten(d.get("ten"), "họ tên")
    dd, mk = chuan_dinh_danh(d.get("dinh_danh")), _mat_khau_hop_le(d.get("mat_khau"))
    _chua_dung(kho, dd)
    ma_tk = dv._ma("tk")
    kho.them("tai_khoan", {"ma": ma_tk, "ten": ten, "vai_tro": "chu_hang", "ma_kho": m["ma_kho"], "ma_chu_hang": m["ma_chu_hang"],
                           "dinh_danh": dd, "mat_khau_bam": bam_mat_khau(mk), "demo": False})
    kho.sua("ma_moi", {"ma_kho": m["ma_kho"], "ma": m["ma"]}, {"da_dung": True, "ma_tai_khoan": ma_tk})
    return ma_tk
