# -*- coding: utf-8 -*-
"""
NHẬT KÝ GIAO DỊCH: ai làm gì, lúc mấy giờ, với hàng của ai. CHỈ GHI THÊM: không có hàm sửa hay xoá một dòng nhật ký.

Mỗi dòng: {ma, ma_kho, luc (YYYY-MM-DDTHH:MM:SS), ngay, ma_tai_khoan, ten_nguoi, vai_tro, hanh_dong, mo_ta,
           ma_mat_hang, ten_mat_hang, ma_chu_hang, cac_chu_hang (đơn nhiều chủ hàng), so_luong, chi_tiet}.
Ai xem được:
  người quản lý kho: mọi dòng của kho mình · chủ hàng: chỉ dòng dính tới hàng của mình · admin: mọi kho (để kiểm tra).
"""
import time
from datetime import datetime

from . import dich_vu as dv

TEN_HANH_DONG = {
    "dang_nhap": "Đăng nhập", "dang_ky": "Đăng ký kho", "dang_ky_chu_hang": "Chủ hàng tạo tài khoản",
    "xuat_ban": "Xuất / bán hàng", "tai_file": "Nhập file Excel / CSV", "nhap_lo": "Nhập lô hàng", "sua_lo": "Sửa số lượng lô (kiểm kho)", "bao_het_han": "Báo chủ sạp hàng sắp hết hạn",
    "them_mat_hang": "Thêm mặt hàng", "sua_mat_hang": "Sửa mặt hàng", "xoa_mat_hang": "Xoá mặt hàng", "gop_mat_hang": "Gộp mặt hàng trùng",
    "them_chu_hang": "Thêm chủ hàng", "sua_chu_hang": "Sửa chủ hàng", "xoa_chu_hang": "Xoá chủ hàng",
    "them_nha_cung_cap": "Thêm nhà cung cấp", "sua_nha_cung_cap": "Sửa nhà cung cấp", "xoa_nha_cung_cap": "Xoá nhà cung cấp",
    "tao_ma_moi": "Tạo mã mời", "thu_hoi_ma_moi": "Thu hồi mã mời",
    "tao_don_nhap": "Gộp đơn nháp", "sua_don": "Sửa đơn nháp", "dat_don": "Đặt hàng", "nhan_don": "Nhận hàng về", "huy_don": "Huỷ đơn",
    "ncc_xac_nhan": "Nhà cung cấp xác nhận đơn", "gui_duyet": "Gửi chủ sạp duyệt đơn", "ghi_thay_duyet": "Kho ghi thay ý chủ sạp",
    "tra_loi_de_xuat": "Chủ sạp trả lời đề xuất nhập hàng",
    "yeu_cau_mua_goi": "Yêu cầu mua gói", "huy_yeu_cau": "Huỷ yêu cầu mua gói",
    "xac_nhan_thanh_toan": "Admin xác nhận thanh toán", "tu_choi_thanh_toan": "Admin từ chối thanh toán", "gia_han_tay": "Admin gia hạn tay",
    "duyet_tai_khoan": "Admin duyệt tài khoản", "tu_choi_tai_khoan": "Admin từ chối tài khoản", "khoa_tai_khoan": "Admin khoá tài khoản",
    "mo_khoa_tai_khoan": "Admin mở khoá tài khoản", "gui_thong_bao": "Admin gửi thông báo",
    "yeu_cau_chu_hang": "Chủ sạp gửi yêu cầu", "xu_ly_yeu_cau": "Kho trả lời yêu cầu của chủ sạp",
}
NHOM = {"hang": ("xuat_ban", "tai_file", "nhap_lo", "sua_lo", "bao_het_han"),
        "don": ("tao_don_nhap", "gui_duyet", "tra_loi_de_xuat", "ghi_thay_duyet", "sua_don", "dat_don", "nhan_don", "huy_don", "ncc_xac_nhan"),
        "danh_muc": ("them_mat_hang", "sua_mat_hang", "xoa_mat_hang", "gop_mat_hang", "them_chu_hang", "sua_chu_hang", "xoa_chu_hang",
                     "them_nha_cung_cap", "sua_nha_cung_cap", "xoa_nha_cung_cap", "tao_ma_moi", "thu_hoi_ma_moi"),
        "tai_khoan": ("dang_nhap", "dang_ky", "dang_ky_chu_hang", "duyet_tai_khoan", "tu_choi_tai_khoan", "khoa_tai_khoan",
                      "mo_khoa_tai_khoan"),
        "goi": ("yeu_cau_mua_goi", "huy_yeu_cau", "xac_nhan_thanh_toan", "tu_choi_thanh_toan", "gia_han_tay", "gui_thong_bao"),
        "yeu_cau": ("yeu_cau_chu_hang", "xu_ly_yeu_cau")}
TEN_NHOM = {"hang": "Hàng vào / ra", "don": "Đơn hàng", "yeu_cau": "Yêu cầu của chủ sạp", "danh_muc": "Danh mục", "tai_khoan": "Tài khoản",
            "goi": "Gói & thanh toán"}
# Tên vai trò hiển thị, cùng bảng màu với thông báo: chủ kho tím, chủ sạp xanh dương, hệ thống vàng, admin xanh lá, nhà cung cấp cam
TEN_VAI = {"chu_kho": "Chủ kho", "chu_hang": "Chủ sạp", "quan_tri": "Admin", "nha_cung_cap": "Nhà cung cấp", "he_thong": "Hệ thống"}


def nguoi(tk):
    return {"ma_tai_khoan": tk["ma"], "ten_nguoi": tk["ten"], "vai_tro": tk["vai_tro"]}


def luc(hn):
    """Thời điểm ghi: ngày của app (có thể bị đặt cố định khi chạy thử) + giờ thật."""
    return f"{dv.chuoi_ngay(hn)}T{datetime.now():%H:%M:%S}"


def ghi(kho, ma_kho, ai, hanh_dong, mo_ta, hn, luc_ghi=None, **them):
    """Ghi một dòng. ai = nguoi(tk) hoặc {"ten_nguoi", "vai_tro"} cho nhà cung cấp / hệ thống. luc_ghi: chỉ dùng cho dữ liệu mẫu."""
    doc = {"ma": dv._ma("nk"), "ma_kho": ma_kho, "luc": luc_ghi or luc(hn), "ngay": (luc_ghi or dv.chuoi_ngay(hn))[:10], "ma_tai_khoan": ai.get("ma_tai_khoan"),
           "ten_nguoi": ai.get("ten_nguoi", ""), "vai_tro": ai.get("vai_tro", "he_thong"), "hanh_dong": hanh_dong, "mo_ta": mo_ta,
           "ma_mat_hang": None, "ten_mat_hang": None, "ma_chu_hang": None, "cac_chu_hang": [], "so_luong": None, "chi_tiet": {},
           "stt": time.time_ns()}
    doc.update({k: v for k, v in them.items() if k in doc})
    kho.them("nhat_ky", doc)
    return doc


def _ra(x, ten_kho):
    return dict(x, ten_hanh_dong=TEN_HANH_DONG.get(x["hanh_dong"], x["hanh_dong"]), ten_vai=TEN_VAI.get(x["vai_tro"], x["vai_tro"]),
                ten_kho=ten_kho.get(x.get("ma_kho"), ""),
                nhom=next((n for n, ds in NHOM.items() if x["hanh_dong"] in ds), "khac"))


def xem(kho, tk, tu=None, den=None, nhom=None, ma_kho=None, gioi_han=1000, vai_tro=None):
    """Nhật ký theo quyền của tài khoản, mới nhất trước. vai_tro: chỉ dòng do vai trò đó làm (lọc theo màu)."""
    if tk["vai_tro"] == "quan_tri":
        ds = kho.tim("nhat_ky", **({"ma_kho": ma_kho} if ma_kho else {}))
    else:
        ds = kho.tim("nhat_ky", ma_kho=tk["ma_kho"])
        if tk["vai_tro"] == "chu_hang":
            ch = tk["ma_chu_hang"]
            ds = [x for x in ds if x.get("ma_chu_hang") == ch or ch in (x.get("cac_chu_hang") or [])]
    if tu:
        ds = [x for x in ds if x["ngay"] >= tu]
    if den:
        ds = [x for x in ds if x["ngay"] <= den]
    if nhom in NHOM:
        ds = [x for x in ds if x["hanh_dong"] in NHOM[nhom]]
    dem_vai = {v: sum(x["vai_tro"] == v for x in ds) for v in TEN_VAI}
    if vai_tro in TEN_VAI:
        ds = [x for x in ds if x["vai_tro"] == vai_tro]
    ten_kho = {k["ma_kho"]: k["ten"] for k in kho.tim("khach")}
    ds = sorted(ds, key=lambda x: (x["luc"], x.get("stt", 0)), reverse=True)                   # cùng giây: ghi sau đứng trước
    return {"dong": [_ra(x, ten_kho) for x in ds[:gioi_han]], "tong": len(ds), "nhom": TEN_NHOM, "vai": TEN_VAI, "dem_vai": dem_vai}
