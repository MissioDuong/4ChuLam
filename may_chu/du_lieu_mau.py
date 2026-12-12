# -*- coding: utf-8 -*-
"""
DỮ LIỆU MẪU cho tài khoản demo. TẤT CẢ LÀ MÔ PHỎNG: doanh số sinh ngẫu nhiên, giá và hạn dùng là giả định minh hoạ.

Ba khách của dịch vụ:
  1. Kho bánh kẹo chợ Bến Thành: kho dịch vụ có 3 chủ hàng gửi hàng (ngành chính, 6 mặt hàng, ~2 năm doanh số)
  2. Sạp hoa tươi Đà Lạt: ngành thứ hai minh hoạ gói cấu hình ngành; có một mặt hàng mới chỉ có ước lượng ban đầu
  3. Tạp hoá chị Sáu: gói dùng thử đã hết hạn, chưa có dữ liệu (để minh hoạ dashboard gia hạn)
  4. Kho gửi hàng chợ Kim Biên: vừa tự đăng ký, ĐANG CHỜ ADMIN DUYỆT (minh hoạ phê duyệt tài khoản)
Kho bánh kẹo có sẵn nhật ký giao dịch 2 ngày gần nhất và vài điểm bất thường cố ý (bán khi sổ hết hàng, kiểm kho hụt lúc nửa đêm,
lô quá hạn còn trong sổ) để minh hoạ trang Kiểm tra cuối ngày.

Tài khoản mẫu (chỉ dùng được khi SMARTSTOCK_DEMO khác "0"); mật khẩu chung MAT_KHAU_DEMO, admin MAT_KHAU_ADMIN_DEMO:
  admin@smartstock.demo (admin) · lan@smartstock.demo (quản lý kho bánh kẹo) · hung@ / mai@smartstock.demo (chủ hàng)
  minh@smartstock.demo (quản lý sạp hoa, gói Cơ bản) · sau@smartstock.demo (quản lý tạp hoá, gói dùng thử đã hết hạn)
  tam@smartstock.demo (quản lý kho chợ Kim Biên, đang chờ duyệt)

Chạy `python -m may_chu.du_lieu_mau --lam-lai` để XOÁ dữ liệu Bánh Kẹo Chợ hiện có và nạp lại dữ liệu mẫu.
"""
import functools
import sys

import numpy as np
import pandas as pd

from tinh_toan import loi
from tinh_toan import nganh

from . import dich_vu as dv
from . import nhat_ky as nk
from . import thong_bao as tbao
from . import xac_thuc
from .kho_du_lieu import PhamVi, mo_kho

BANG = ["khach", "tai_khoan", "phien", "chu_hang", "nha_cung_cap", "mat_hang", "doanh_so", "lo_hang", "don_hang",
        "ma_moi", "yeu_cau_thanh_toan", "lien_he", "ban_tin", "luot_ai", "nhat_ky", "thong_bao", "kiem_tra", "yeu_cau_chu_hang"]
MAT_KHAU_DEMO, MAT_KHAU_ADMIN_DEMO = "demo1234", "admin1234"
DINH_DANH_DEMO = {"qt-van-hanh": "admin@smartstock.demo", "ck-lan": "lan@smartstock.demo", "ch-hung": "hung@smartstock.demo",
                  "ch-mai": "mai@smartstock.demo", "ck-minh": "minh@smartstock.demo", "ck-sau": "sau@smartstock.demo",
                  "ck-tam": "tam@smartstock.demo"}
# Gợi ý thử gì với từng tài khoản mẫu: hiện ở ô "Dùng thử với tài khoản mẫu" để ban tổ chức chọn đúng tài khoản theo gói muốn xem
THU_GI_DEMO = {
    "lan@smartstock.demo": "Đủ tính năng: nhập liệu, khuyến nghị, gộp đơn theo nhà cung cấp, chủ sạp duyệt đơn, trợ lý AI.",
    "hung@smartstock.demo": "Chủ sạp: xem hàng của mình, duyệt đề xuất nhập hàng, gửi yêu cầu cho kho.",
    "mai@smartstock.demo": "Chủ sạp: có đơn nháp chờ duyệt và yêu cầu nhập thêm Mứt Tết đã gửi kho.",
    "minh@smartstock.demo": "Gói Cơ bản: các tính năng nâng cao (AI, gộp đơn) bị khoá kèm nút nâng cấp; có yêu cầu mua gói chờ admin xác nhận.",
    "sau@smartstock.demo": "Gói hết hạn: chỉ xem, mọi thao tác ghi bị chặn; thử mua / gia hạn gói.",
    "tam@smartstock.demo": "Vừa đăng ký, chưa được duyệt: chỉ thấy lời báo chờ duyệt (admin duyệt ở trang quản trị).",
}


@functools.lru_cache(maxsize=2)
def _bam(mat_khau):
    return xac_thuc.bam_mat_khau(mat_khau)                     # băm một lần cho mọi tài khoản mẫu (băm PBKDF2 khá chậm)


def _dang_nhap_demo(ma, vai_tro):
    return {"dinh_danh": DINH_DANH_DEMO[ma], "demo": True,
            "mat_khau_bam": _bam(MAT_KHAU_ADMIN_DEMO if vai_tro == "quan_tri" else MAT_KHAU_DEMO)}


def _tai_khoan(kho, ma, ten, vai_tro, ma_kho, ma_chu_hang):
    kho.them("tai_khoan", {"ma": ma, "ten": ten, "vai_tro": vai_tro, "ma_kho": ma_kho, "ma_chu_hang": ma_chu_hang,
                           **_dang_nhap_demo(ma, vai_tro)})


def _ngay(hn, lech):
    return dv.chuoi_ngay(hn + pd.Timedelta(days=lech))


def _don_da_ve(pv, hn, ma_ncc, cac_lan):
    """Các đơn cũ đã về: nguồn số đo "số ngày hàng về" của nhà cung cấp. cac_lan = [(đặt cách đây mấy ngày, số ngày hàng về)]."""
    for cach, lt in cac_lan:
        pv.them("don_hang", {"ma": dv._ma("don"), "ma_ncc": ma_ncc, "trang_thai": "da_ve", "dong": [], "ngay_tao": _ngay(hn, -cach),
                             "ngay_dat": _ngay(hn, -cach), "ngay_giao_du_kien": _ngay(hn, -cach + lt), "ngay_ve": _ngay(hn, -cach + lt),
                             "ma_lien_ket": None, "ghi_chu_ncc": ""})


def _kho_banh_keo(kho, hn):
    from nghien_cuu import pipeline                            # bộ sinh doanh số mô phỏng của dự án
    pv = PhamVi(kho, "kho-ben-thanh")
    kho.them("khach", {"ma_kho": pv.ma_kho, "ten": "Kho bánh kẹo chợ Bến Thành", "chu": "Cô Lan", "nganh": "banh_keo", "goi": "nang_cao",
                       "ngay_bat_dau": _ngay(hn, -160), "ngay_het_han": _ngay(hn, 172), "da_nhac": None})
    # Sạp cô Tư: chủ hàng thời vụ, đã rút hết hàng sau Trung thu nên không bị tính vào số chủ hàng đang gửi
    for ma, ten in [("ch-lan", "Sạp cô Lan (chủ kho)"), ("ch-hung", "Sạp anh Hùng"), ("ch-mai", "Sạp chị Mai"), ("ch-tu", "Sạp cô Tư")]:
        pv.them("chu_hang", {"ma": ma, "ten": ten, "dien_thoai": ""})
    for ma, ten, lt, dl in [("ncc-dau-moi", "Chợ đầu mối Bình Tây", 1.0, 0.5), ("ncc-lo-pia", "Lò bánh pía Sóc Trăng", 2.0, 0.7),
                            ("ncc-trung-thu", "Nhà phân phối bánh trung thu", 3.0, 1.0)]:
        pv.them("nha_cung_cap", {"ma": ma, "ten": ten, "lien_he": "", "lead_time_ngay": lt, "do_lech_lead_time": dl})
    # (tên trong bộ mô phỏng, đơn vị, chủ hàng, nhà cung cấp, giá vốn, giá bán, hạn dùng, quy cách, các lô [(số lượng, còn hạn mấy ngày)])
    mat_hang = [
        ("Kẹo dừa Bến Tre (gói 200g)", "gói", "ch-lan", "ncc-dau-moi", 12000, 18000, 180, 10, [(25, 120)]),
        ("Bánh quy / bánh gạo (gói)", "gói", "ch-lan", "ncc-dau-moi", 8000, 12000, 240, 10, [(320, 200)]),
        ("Bánh pía (hộp)", "hộp", "ch-hung", "ncc-lo-pia", 28000, 40000, 30, 1, [(26, 3), (40, 24)]),
        ("Kẹo lạc / kẹo mè xửng", "gói", "ch-hung", "ncc-dau-moi", 10000, 15000, 90, 10, []),
        ("Mứt Tết (hộp)", "hộp", "ch-mai", "ncc-dau-moi", 45000, 70000, 120, 1, [(14, 90)]),
        ("Bánh trung thu (cái)", "cái", "ch-mai", "ncc-trung-thu", 60000, 95000, 60, 1, [(18, 9), (5, -2)]),   # lô thứ hai đã quá hạn
    ]
    ngay = pd.date_range(hn - pd.Timedelta(days=750), hn - pd.Timedelta(days=1))
    rng = np.random.default_rng(42)
    ma_theo_ten = {}
    for ten, don_vi, ch, ncc, gv, gb, han, qc, lo in mat_hang:
        ma = dv.luu_mat_hang(pv, {"ten": ten, "don_vi": don_vi, "ma_chu_hang": ch, "ma_ncc": ncc, "gia_von": gv, "gia_ban": gb,
                                  "han_dung_ngay": han, "quy_cach": qc}, bo_qua_canh_bao=True)
        ma_theo_ten[ten] = ma
        ban = pipeline.sinh_nhu_cau(ten, ngay, rng)
        pv.them("doanh_so", {"ma_mat_hang": ma, "chuoi": {dv.chuoi_ngay(d): float(x) for d, x in zip(ngay, ban)}, "het_hang": []})
        for sl, con in lo:
            pv.them("lo_hang", {"ma": dv._ma("lo"), "ma_mat_hang": ma, "so_luong": float(sl), "han_su_dung": _ngay(hn, con),
                                "ngay_nhap": _ngay(hn, con - han)})
    _don_da_ve(pv, hn, "ncc-dau-moi", [(60, 1), (48, 1), (39, 2), (27, 1), (16, 1), (8, 2)])      # đủ 6 lần giao: dùng số đo
    _don_da_ve(pv, hn, "ncc-lo-pia", [(30, 2), (12, 3)])                                          # mới 2 lần: co về mặc định
    pv.them("don_hang", {"ma": dv._ma("don"), "ma_ncc": "ncc-dau-moi", "trang_thai": "da_dat", "ngay_tao": _ngay(hn, 0),
                         "dong": [{"ma_mat_hang": ma_theo_ten["Mứt Tết (hộp)"], "ten": "Mứt Tết (hộp)", "don_vi": "hộp", "so_luong": 40,
                                   "don_gia": 45000, "ten_chu_hang": "Sạp chị Mai", "dat_muon_nhat": None, "ly_do": ""}],
                         "ngay_dat": _ngay(hn, 0), "ngay_giao_du_kien": _ngay(hn, 1), "ngay_ve": None, "ma_lien_ket": "demo-ncc-dau-moi",
                         "ghi_chu_ncc": ""})
    for ma, ten, vai_tro, ch in [("ck-lan", "Cô Lan", "chu_kho", "ch-lan"), ("ch-hung", "Anh Hùng", "chu_hang", "ch-hung"),
                                 ("ch-mai", "Chị Mai", "chu_hang", "ch-mai")]:
        _tai_khoan(kho, ma, ten, vai_tro, pv.ma_kho, ch)
    # Lịch sử trả tiền (mô phỏng): hết dùng thử → mua 1 tháng → gia hạn 3 tháng → gia hạn 6 tháng
    _da_tra(pv, hn, [("DEMOBT01", "nang_cao", 1, -130, "mua_moi"), ("DEMOBT02", "nang_cao", 3, -100, "gia_han"),
                     ("DEMOBT03", "nang_cao", 6, -12, "gia_han")])
    kho.them("luot_ai", {"ma_kho": pv.ma_kho, "thang": dv.chuoi_ngay(hn)[:7], "so_luot": 37, "so_token": 212_000})
    _nhat_ky_mau(kho, pv, hn, ma_theo_ten)


def _nhat_ky_mau(kho, pv, hn, ma_theo_ten):
    """Nhật ký 2 ngày gần nhất của kho bánh kẹo (mô phỏng): ghi xuất cuối ngày theo phiếu từng chủ hàng, nhập lô, đặt đơn,
    và hai điểm bất thường cố ý: Kẹo lạc ghi bán khi sổ đã hết hàng, kiểm kho Bánh quy hụt nhiều lúc 22h47."""
    lan = {"ma_tai_khoan": "ck-lan", "ten_nguoi": "Cô Lan", "vai_tro": "chu_kho"}
    nguoi_lay = {"ch-lan": "Cô Lan", "ch-hung": "Anh Hùng", "ch-mai": "Chị Mai"}
    for lui in (2, 1):
        ngay = _ngay(hn, -lui)
        for i, (ten, ma) in enumerate(ma_theo_ten.items()):
            mh = pv.tim_mot("mat_hang", ma=ma)
            sl = float((pv.tim_mot("doanh_so", ma_mat_hang=ma) or {}).get("chuoi", {}).get(ngay) or 0)
            ton = sum(b["so_luong"] for b in pv.tim("lo_hang", ma_mat_hang=ma))
            ton_truoc = ton if mh["ma_chu_hang"] == "ch-hung" and "lạc" in ten else ton + sl * lui
            nk.ghi(kho, pv.ma_kho, lan, "xuat_ban", f"Ghi xuất / bán {dv._so_gon(sl)} {mh['don_vi']} {ten} ngày {dv.ngay_vn(ngay)} · người lấy hàng: "
                   f"{nguoi_lay[mh['ma_chu_hang']]}", hn, luc_ghi=f"{ngay}T18:{10 + 3 * i:02d}:00", ma_mat_hang=ma, ten_mat_hang=ten,
                   ma_chu_hang=mh["ma_chu_hang"], so_luong=sl,
                   chi_tiet={"ngay_ban": ngay, "cu": None, "moi": sl, "tang": sl, "ton_truoc": ton_truoc, "nguoi_lay": nguoi_lay[mh["ma_chu_hang"]],
                             "tru_ton": True})
    pia = pv.tim_mot("mat_hang", ma=ma_theo_ten["Bánh pía (hộp)"])
    nk.ghi(kho, pv.ma_kho, lan, "nhap_lo", "Nhập lô 40 hộp Bánh pía (hộp), hạn " + dv.ngay_vn(_ngay(hn, 24)), hn,
           luc_ghi=f"{_ngay(hn, -1)}T09:15:00", ma_mat_hang=pia["ma"], ten_mat_hang=pia["ten"], ma_chu_hang="ch-hung", so_luong=40.0)
    quy = pv.tim_mot("mat_hang", ma=ma_theo_ten["Bánh quy / bánh gạo (gói)"])
    nk.ghi(kho, pv.ma_kho, lan, "sua_lo", "Sửa lô Bánh quy / bánh gạo (gói) từ 400 thành 320 gói", hn, luc_ghi=f"{_ngay(hn, -1)}T22:47:00",
           ma_mat_hang=quy["ma"], ten_mat_hang=quy["ten"], ma_chu_hang="ch-lan", so_luong=320.0, chi_tiet={"cu": 400.0, "moi": 320.0})
    nk.ghi(kho, pv.ma_kho, lan, "dat_don", "Đặt hàng Chợ đầu mối Bình Tây: 40 hộp Mứt Tết (hộp) · hẹn giao " + dv.ngay_vn(_ngay(hn, 1)), hn,
           luc_ghi=f"{_ngay(hn, 0)}T08:30:00", cac_chu_hang=["ch-mai"])
    mut = pv.tim_mot("mat_hang", ma=ma_theo_ten["Mứt Tết (hộp)"])
    nk.ghi(kho, pv.ma_kho, {"ma_tai_khoan": "ch-mai", "ten_nguoi": "Chị Mai", "vai_tro": "chu_hang"}, "yeu_cau_chu_hang",
           "Cần nhập thêm: 20 hộp Mứt Tết (hộp) · khách sỉ đặt trước Tết", hn, luc_ghi=f"{_ngay(hn, 0)}T07:45:00", ma_mat_hang=mut["ma"],
           ten_mat_hang=mut["ten"], ma_chu_hang="ch-mai", so_luong=20.0, chi_tiet={"loai": "nhap_them", "noi_dung": "khách sỉ đặt trước Tết"})
    tbao.gui(kho, "kho", "Sạp chị Mai: cần nhập thêm", "Cần nhập thêm: 20 hộp Mứt Tết (hộp) · khách sỉ đặt trước Tết", "yeu_cau", hn,
             ma_kho=pv.ma_kho, nguoi_gui="Chị Mai", nguon="chu_hang", lien_ket="#/kho")
    tbao.gui_chu_hang(kho, pv.ma_kho, "ch-hung", "Hàng của bạn đã nhập kho", f"40 hộp Bánh pía (hộp), hạn dùng {dv.ngay_vn(_ngay(hn, 24))} · nhập bởi Cô Lan",
                      "hang", hn, "Cô Lan")
    tbao.gui_chu_hang(kho, pv.ma_kho, "ch-mai", "Kho đã đặt thêm hàng của bạn",
                      f"40 hộp Mứt Tết (hộp) · nhà cung cấp Chợ đầu mối Bình Tây · hẹn giao {dv.ngay_vn(_ngay(hn, 1))} · bởi Cô Lan", "don", hn, "Cô Lan")
    tbao.gui(kho, "kho", "Gói Nâng cao đã được kích hoạt", "Đã nhận 2.694.000 đ (mã DEMOBT03). Hạn mới: " + dv.ngay_vn(_ngay(hn, 172)) + ".",
             "goi", hn, ma_kho=pv.ma_kho, nguoi_gui="Nhóm vận hành Bánh Kẹo Chợ", nguon="quan_tri", lien_ket="#/goi")


def _da_tra(pv, hn, ds):
    """Các lần trả tiền đã được admin xác nhận (mô phỏng), để trang Tổng quan admin có doanh thu theo tháng."""
    from . import goi_dich_vu as gdv
    for ma, goi, so_thang, cach, loai in ds:
        pv.them("yeu_cau_thanh_toan", {"ma": ma, "goi": goi, "so_thang": so_thang, "so_tien": gdv.gia(goi, so_thang),
                                       "noi_dung_ck": f"SS {ma}", "trang_thai": "da_xac_nhan", "ngay_tao": _ngay(hn, cach - 1),
                                       "luc_tao": _ngay(hn, cach - 1), "ngay_xu_ly": _ngay(hn, cach), "ly_do": "", "loai": loai})


def _ban_hoa(ngay, muc, rng):
    """Doanh số hoa mô phỏng: cuối tuần bán hơn, tăng vọt 3 ngày trước mỗi ngày lễ của gói ngành hoa tươi."""
    he_so = np.where(ngay.dayofweek >= 5, 1.35, 1.0)
    for ds in nganh.GOI["hoa_tuoi"]["su_kien"].values():
        lech = loi._ngay_gan_nhat(ngay, pd.DatetimeIndex(ds))
        he_so = he_so * (1 + 3.5 * np.exp(-0.5 * ((lech + 1) / 1.5) ** 2) * (lech <= 0))
    return rng.poisson(muc * he_so).astype(float)


def _sap_hoa(kho, hn):
    pv = PhamVi(kho, "kho-hoa-da-lat")
    kho.them("khach", {"ma_kho": pv.ma_kho, "ten": "Sạp hoa tươi Đà Lạt", "chu": "Anh Minh", "nganh": "hoa_tuoi", "goi": "co_ban",
                       "ngay_bat_dau": _ngay(hn, -80), "ngay_het_han": _ngay(hn, 9), "da_nhac": None})
    pv.them("chu_hang", {"ma": "ch-minh", "ten": "Sạp anh Minh", "dien_thoai": ""})
    pv.them("nha_cung_cap", {"ma": "ncc-vua-hoa", "ten": "Vựa hoa Đà Lạt", "lien_he": "", "lead_time_ngay": 1.0, "do_lech_lead_time": 0.3})
    ngay = pd.date_range(hn - pd.Timedelta(days=500), hn - pd.Timedelta(days=1))
    rng = np.random.default_rng(7)
    for ten, don_vi, gv, gb, muc, lo in [("Hoa hồng Đà Lạt (bó)", "bó", 35000, 60000, 20, [(30, 3)]),
                                          ("Hoa cúc (bó)", "bó", 20000, 35000, 12, [(8, 2)])]:
        ma = dv.luu_mat_hang(pv, {"ten": ten, "don_vi": don_vi, "ma_chu_hang": "ch-minh", "ma_ncc": "ncc-vua-hoa", "gia_von": gv, "gia_ban": gb},
                              bo_qua_canh_bao=True)
        pv.them("doanh_so", {"ma_mat_hang": ma, "chuoi": {dv.chuoi_ngay(d): x for d, x in zip(ngay, _ban_hoa(ngay, muc, rng))}, "het_hang": []})
        for sl, con in lo:
            pv.them("lo_hang", {"ma": dv._ma("lo"), "ma_mat_hang": ma, "so_luong": float(sl), "han_su_dung": _ngay(hn, con), "ngay_nhap": _ngay(hn, con - 5)})
    # Mặt hàng mới, chưa có số bán: chỉ có ước lượng của người bán (ít nhất, thường, nhiều nhất mỗi ngày)
    ma = dv.luu_mat_hang(pv, {"ten": "Hoa ly (cành)", "don_vi": "cành", "ma_chu_hang": "ch-minh", "ma_ncc": "ncc-vua-hoa", "gia_von": 25000,
                              "gia_ban": 45000, "han_dung_ngay": 7, "uoc_luong": [3, 6, 12]}, bo_qua_canh_bao=True)
    pv.them("lo_hang", {"ma": dv._ma("lo"), "ma_mat_hang": ma, "so_luong": 10.0, "han_su_dung": _ngay(hn, 5), "ngay_nhap": _ngay(hn, -2)})
    _tai_khoan(kho, "ck-minh", "Anh Minh", "chu_kho", pv.ma_kho, "ch-minh")
    _da_tra(pv, hn, [("DEMOHD01", "co_ban", 1, -50, "mua_moi"), ("DEMOHD02", "co_ban", 1, -21, "gia_han")])
    # Anh Minh đã bấm mua gói Nâng cao 3 tháng, đang chờ admin xác nhận đã nhận tiền (minh hoạ màn hình thanh toán)
    pv.them("yeu_cau_thanh_toan", {"ma": "DEMO0001", "goi": "nang_cao", "so_thang": 3, "so_tien": 1_347_000, "noi_dung_ck": "SS DEMO0001",
                                   "trang_thai": "cho_xac_nhan", "ngay_tao": _ngay(hn, -1), "ngay_xu_ly": None, "ly_do": ""})


def nap(kho, hn=None):
    hn = hn or dv.hom_nay()
    _tai_khoan(kho, "qt-van-hanh", "Nhóm vận hành Bánh Kẹo Chợ", "quan_tri", None, None)
    _kho_banh_keo(kho, hn)
    _sap_hoa(kho, hn)
    kho.them("khach", {"ma_kho": "kho-chi-sau", "ten": "Tạp hoá chị Sáu", "chu": "Chị Sáu", "nganh": "banh_keo", "goi": "dung_thu",
                       "ngay_bat_dau": _ngay(hn, -35), "ngay_het_han": _ngay(hn, -5), "da_nhac": None})
    kho.them("chu_hang", {"ma_kho": "kho-chi-sau", "ma": "ch-sau", "ten": "Tạp hoá chị Sáu", "dien_thoai": ""})
    _tai_khoan(kho, "ck-sau", "Chị Sáu", "chu_kho", "kho-chi-sau", "ch-sau")
    # Kho vừa tự đăng ký hôm qua, đang chờ admin duyệt
    kho.them("khach", {"ma_kho": "kho-kim-bien", "ten": "Kho gửi hàng chợ Kim Biên", "chu": "Anh Tâm", "nganh": "banh_keo", "goi": "dung_thu",
                       "ngay_bat_dau": _ngay(hn, -1), "ngay_het_han": _ngay(hn, 29), "da_nhac": None, "trang_thai_duyet": "cho_duyet",
                       "ngay_dang_ky": _ngay(hn, -1), "dia_chi": "Gần chợ Kim Biên, Quận 5, TP.HCM (địa chỉ mẫu)", "sdt_lien_he": "0900000001",
                       "so_chu_hang_du_kien": 12, "lien_he": "tam@smartstock.demo"})
    kho.them("chu_hang", {"ma_kho": "kho-kim-bien", "ma": "ch-tam", "ten": "Kho gửi hàng chợ Kim Biên (chủ kho)", "dien_thoai": ""})
    _tai_khoan(kho, "ck-tam", "Anh Tâm", "chu_kho", "kho-kim-bien", "ch-tam")
    tbao.gui(kho, "quan_tri", "Tài khoản mới chờ duyệt: Kho gửi hàng chợ Kim Biên",
             "Anh Tâm · tam@smartstock.demo · liên hệ 0900000001 · dự kiến 12 chủ hàng.", "dang_ky", hn, lien_ket="#/tai-khoan-kh")
    tbao.gui(kho, "quan_tri", "Yêu cầu thanh toán mới: Sạp hoa tươi Đà Lạt", "Gói Nâng cao 3 tháng · 1.347.000 đ · nội dung CK SS DEMO0001.",
             "thanh_toan", hn, lien_ket="#/thanh-toan")
    tbao.gui(kho, "tat_ca_kho", "Chào mừng tới Bánh Kẹo Chợ",
             "Mỗi tối hãy ghi hàng xuất / bán theo phiếu từng chủ hàng để khuyến nghị nhập hàng luôn đúng. Cần hỗ trợ, trả lời thông báo này qua Zalo nhóm vận hành.",
             "chung", hn, nguoi_gui="Nhóm vận hành Bánh Kẹo Chợ")
    chuyen_yeu_cau_cu(kho)
    gan_ma_vach_mau(kho)                                               # yêu cầu mẫu của chị Mai: kho trả lời được


def chuyen_yeu_cau_cu(kho):
    """Yêu cầu của chủ sạp gửi trước V1.3 chỉ nằm trong nhật ký: tạo bản ghi "chờ kho trả lời" để kho xử lý được. Không trùng (ma_nk)."""
    for x in kho.tim("nhat_ky", hanh_dong="yeu_cau_chu_hang"):
        if kho.tim_mot("yeu_cau_chu_hang", ma_nk=x["ma"]):
            continue
        ct = x.get("chi_tiet") or {}
        kho.them("yeu_cau_chu_hang", {"ma": dv._ma("ych"), "ma_kho": x.get("ma_kho"), "ma_nk": x["ma"], "ma_chu_hang": x.get("ma_chu_hang"),
                                      "loai": ct.get("loai") or "khac", "ma_mat_hang": x.get("ma_mat_hang"), "ten_mat_hang": x.get("ten_mat_hang"),
                                      "so_luong": x.get("so_luong"), "noi_dung": ct.get("noi_dung") or "", "mo_ta": x.get("mo_ta", ""),
                                      "nguoi_gui": x.get("ten_nguoi", ""), "luc": x.get("luc", ""), "ngay": x.get("ngay"), "trang_thai": "cho_xu_ly"})


def nang_cap(kho):
    """Dữ liệu lưu từ bản cũ: bổ sung email + mật khẩu demo (V1.1), chuyển yêu cầu của chủ sạp thành bản ghi (V1.3). Không xoá gì."""
    for tk in kho.tim("tai_khoan"):
        if not tk.get("mat_khau_bam") and tk["ma"] in DINH_DANH_DEMO:
            kho.sua("tai_khoan", {"ma": tk["ma"]}, _dang_nhap_demo(tk["ma"], tk["vai_tro"]))
    chuyen_yeu_cau_cu(kho)


# Mã vạch MẪU (dạng EAN-13 đầu 893 nhưng do app đặt, không phải mã thật của sản phẩm nào), để thử máy quét khi demo
MA_VACH_MAU = {"Kẹo dừa Bến Tre (gói 200g)": "8936100000010", "Bánh quy / bánh gạo (gói)": "8936100000027",      # số cuối là số kiểm tra
               "Kẹo lạc / kẹo mè xửng": "8936100000034", "Bánh pía (hộp)": "8936100000041", "Mứt Tết (hộp)": "8936100000058",     # EAN-13 đúng
               "Bánh trung thu (cái)": "8936100000065"}


def gan_ma_vach_mau(kho, ma_kho="kho-ben-thanh"):
    for m in kho.tim("mat_hang", ma_kho=ma_kho):
        if m["ten"] in MA_VACH_MAU and not m.get("ma_vach"):
            kho.sua("mat_hang", {"ma_kho": ma_kho, "ma": m["ma"]}, {"ma_vach": MA_VACH_MAU[m["ten"]]})


def vi_du_cho_duyet(kho, hn=None, ma_kho="kho-ben-thanh"):
    """Lần chạy đầu và --lam-lai: gộp đơn nháp và gửi chủ sạp duyệt, để demo có sẵn một đề xuất chờ anh Hùng / chị Mai trả lời."""
    pv, hn = PhamVi(kho, ma_kho), hn or dv.hom_nay()
    cua_kho = {t.get("ma_chu_hang") for t in kho.tim("tai_khoan", ma_kho=ma_kho, vai_tro="chu_kho")}
    dv.tao_don_nhap(pv, hn, cua_kho)
    try:
        dv.gui_duyet(pv, hn)
    except dv.LoiNhap:
        pass


def nap_neu_trong(kho):
    """Lần chạy đầu (chưa có khách nào): nạp dữ liệu mẫu. Đã có dữ liệu thì chỉ nâng cấp tài khoản mẫu cũ."""
    if not kho.tim("khach"):
        nap(kho)
        vi_du_cho_duyet(kho)
        return True
    nang_cap(kho)
    return False


def lam_lai(kho):
    """Xoá hết rồi nạp lại như lần chạy đầu (kể cả đề xuất mẫu đang chờ chủ sạp duyệt)."""
    for b in BANG:
        kho.xoa(b)
    nap(kho)
    vi_du_cho_duyet(kho)


if __name__ == "__main__":
    if "--lam-lai" not in sys.argv:
        sys.exit("Lệnh này XOÁ toàn bộ dữ liệu Bánh Kẹo Chợ rồi nạp lại dữ liệu mẫu. Thêm --lam-lai để xác nhận.")
    k = mo_kho()
    lam_lai(k)
    print("Đã nạp lại dữ liệu mẫu vào", k.mo_ta())
