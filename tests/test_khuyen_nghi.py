# -*- coding: utf-8 -*-
"""Lõi của Bánh Kẹo Chợ V1.1: dự báo có so sánh WAPE, SS / ROP / Q*, ngày đặt muộn nhất, lead time, gói ngành."""
import numpy as np
import pandas as pd
import pytest

from tinh_toan import du_bao_ai, loi, nganh
from tinh_toan import khuyen_nghi as kn

from conftest import chuoi_co_tet

TP = {"lead_time_ngay": 2, "do_lech_lead_time": 0.5, "muc_phuc_vu": 0.95, "ty_le_giu_hang_nam": 0.25, "gia_von": 10000,
      "chi_phi_dat_hang": 40000, "han_dung_ngay": 90, "quy_cach": 1}
D, V = np.full(150, 10.0), np.full(150, 12.0)


def test_z_dung_va_ss_khong_giam_khi_csl_tang():
    assert kn.an_toan(D, V, TP, 0.95)["z"] == pytest.approx(1.645, abs=0.001)
    ss = [w["ss"] for w in kn.what_if(D, V, TP)]
    assert ss == sorted(ss) and ss[0] < ss[-1]
    assert [w["chi_phi_giu_ss_nam"] for w in kn.what_if(D, V, TP)] == sorted(w["chi_phi_giu_ss_nam"] for w in kn.what_if(D, V, TP))


def test_hai_cach_tinh_rop_co_y_khac_nhau():
    """KHOÁ CHỦ Ý: app web dùng ROP hỗn hợp (khuyen_nghi.chinh_sach), phần nghiên cứu giữ xấp xỉ chuẩn
    (loi.chinh_sach) vì kết quả trong nghien_cuu/output/ tính từ nó. Gộp hai hàm làm một sẽ làm lệch kết quả
    đã công bố, nên test này cố tình đòi hai hàm KHÁC nhau ở ROP và GIỐNG nhau ở Q*."""
    a, b = kn.chinh_sach(D, V, TP, 20), loi.chinh_sach(D, V, TP, 20)
    assert not np.allclose(a["rop"], b["rop"])
    assert np.array_equal(a["q"], b["q"]) and a["L"] == b["L"]        # Q* dùng chung loi.q_theo_ngay
    # Hai cách lệch nhau theo HAI CHIỀU: ở đuôi (99 %) ROP hỗn hợp CAO hơn (chỗ xấp xỉ chuẩn hụt mức phục vụ),
    # ở 95 % lại THẤP hơn (xấp xỉ chuẩn giữ thừa vì tính đủ nhu cầu cả L ngày thay vì phần hụt + L−1 ngày).
    cao = dict(TP, muc_phuc_vu=0.99)
    assert kn.chinh_sach(D, V, cao, 5)["rop"][0] > loi.chinh_sach(D, V, cao, 5)["rop"][0]
    assert kn.chinh_sach(D, V, TP, 5)["rop"][0] < loi.chinh_sach(D, V, TP, 5)["rop"][0]


def test_phan_bo_lead_time_la_so_ngay_nguyen():
    pb = kn.phan_bo_lead_time(2, 0.5)
    assert [k for k, _ in pb][:3] == [1, 2, 3] and pb[3][1] < 0.002 and sum(x for _, x in pb) == pytest.approx(1)
    assert sum(k * x for k, x in pb) == pytest.approx(2, abs=0.01)                     # đối xứng quanh 2 nên trung bình giữ nguyên
    assert kn.phan_bo_lead_time(1.33, 0.51)[0][0] == 1 and kn.phan_bo_lead_time(1.33, 0.51)[1][1] > 0.3   # 1,33 ngày: ~1/3 số lần về sau 2 ngày
    assert kn.phan_bo_lead_time(2.4, 0) == [(2, 1.0)]


def test_rop_la_phan_vi_cua_nhu_cau_truoc_khi_hang_ve():
    a = kn.an_toan(D, V, TP)
    pb = kn.phan_bo_lead_time(2, 0.5)
    eu = (12 + 10 ** 2) / (2 * 10)                                                       # phần hụt trung bình dưới ROP lúc đặt
    vu = (10 ** 3 + 3 * 10 * 12) / (3 * 10) - eu ** 2
    nhanh = [(x, 10 * (k - 1) + eu, np.sqrt(12 * (k - 1) + vu)) for k, x in pb]
    assert a["mu_L"] == pytest.approx(sum(x * m for x, m, _ in nhanh)) and a["ss"] == pytest.approx(a["rop"] - a["mu_L"])
    thieu = sum(x * kn._duoi_log_chuan(a["rop"], m, s_) for x, m, s_ in nhanh)
    assert thieu == pytest.approx(0.05, abs=1e-6) and a["ss"] > 0


def test_csl_do_tren_gia_lap_dat_muc_tieu():
    """Trước đây xấp xỉ chuẩn + làm tròn số ngày hàng về làm mức 99 % chỉ đạt ~98 %; giờ phải đạt (trừ sai số giả lập)."""
    for csl, thap, cao in ((0.90, 0.87, 0.95), (0.99, 0.98, 1.0)):
        mp = kn.do_muc_phuc_vu(D, V, TP, csl, so_lan=60)
        assert thap <= mp["csl_thuc_te"] <= cao, (csl, mp["csl_thuc_te"])


def test_dat_khi_cham_rop_va_n_nho_nhat():
    k = kn.tinh(D, V, TP, [(5, 60)], hom_nay="2026-01-10")
    assert k["nen_dat"] and k["so_don_vi_q"] >= 1
    assert k["kha_dung"] + k["so_luong_dat"] > k["rop"] >= k["kha_dung"] + (k["so_don_vi_q"] - 1) * k["q"]
    assert not kn.tinh(D, V, TP, [(500, 60)], hom_nay="2026-01-10")["nen_dat"]


def test_hang_dang_ve_va_giu_cho_tinh_vao_vi_the():
    k = kn.tinh(D, V, TP, [(5, 60)], dang_ve=[(1, 100)], giu_cho=10, hom_nay="2026-01-10")
    assert k["kha_dung"] == 95 and not k["nen_dat"]


def test_luong_dat_bi_chan_boi_han_dung_ngan_sach_va_quy_cach():
    assert kn.luong_dat(D, TP)["rang_buoc"] == "eoq"
    ngan = kn.luong_dat(D, dict(TP, han_dung_ngay=5))
    assert ngan["rang_buoc"] == "han_dung" and ngan["q"] == 30                 # 0,6 × 5 = 3 ngày × 10
    tien = kn.luong_dat(D, TP, ngan_sach=250000)
    assert tien["rang_buoc"] == "ngan_sach" and tien["q"] == 25
    assert kn.luong_dat(D, dict(TP, quy_cach=12), ngan_sach=250000)["q"] == 24  # làm tròn XUỐNG theo quy cách


def test_ngay_dat_muon_nhat_la_ngay_cham_ss_tru_lead_time():
    k = kn.tinh(D, V, TP, [(100, 60)], hom_nay="2026-01-10")
    t_ss = next(t for t in range(150) if 100 - 10 * (t + 1) <= k["ss"])          # tồn cuối ngày t
    assert k["ngay_dat_muon_nhat"] == pd.Timestamp("2026-01-10") + pd.Timedelta(days=t_ss - 2)
    assert k["so_ngay_du_ban"] == 10 and k["mau"] == "xanh"


def test_lo_sap_het_han_bi_loai_va_tinh_tien_mat():
    k = kn.tinh(D, V, TP, [(100, 3), (50, 60)], hom_nay="2026-01-10")
    assert k["luong_co_the_het_han"] == pytest.approx(70) and k["tien_co_the_mat"] == pytest.approx(700000)


def test_trang_thai_mau():
    assert kn.tinh(D, V, TP, [], hom_nay="2026-01-10")["mau"] == "do"
    assert kn.tinh(D, V, TP, [(25, 60)], hom_nay="2026-01-10")["mau"] == "cam"


def test_lead_time_it_lan_giao_thi_co_ve_mac_dinh():
    assert kn.uoc_luong_lead_time([], 2, 0.7) == {"tb": 2.0, "do_lech": 0.7, "so_lan": 0, "nguon": "mac_dinh"}
    it = kn.uoc_luong_lead_time([4, 4], 2, 0.7)
    assert it["nguon"] == "co_ve_mac_dinh" and it["do_lech"] == 0.7 and 2 < it["tb"] < 4
    du = kn.uoc_luong_lead_time([3, 3, 4, 3, 3, 4], 2, 0.7)
    assert du["nguon"] == "so_do" and du["tb"] == pytest.approx(10 / 3) and du["do_lech"] > 0


def test_do_muc_phuc_vu_tach_csl_va_fill_rate():
    mp = kn.do_muc_phuc_vu(D, V, TP, so_lan=8)
    assert 0 <= mp["csl_thuc_te"] <= 1 and mp["csl_thuc_te"] <= mp["fill_rate"] <= 1 and mp["so_chu_ky"] > 0
    assert mp["csl_thuc_te"] == pytest.approx(1 - mp["so_chu_ky_het"] / mp["so_chu_ky"])
    nhieu = kn.do_muc_phuc_vu(D, V, TP, so_lan=40)                       # chạy nhiều lần hơn thì khoảng sai số hẹp lại
    assert nhieu["so_chu_ky"] > mp["so_chu_ky"] and (mp["sai_so"] == 0 or nhieu["sai_so"] < mp["sai_so"])


def test_du_bao_so_sanh_ba_cach_va_chon_wape_thap_nhat():
    r = du_bao_ai.du_bao(chuoi_co_tet(), 60)
    w = r["meta"]["wape"]
    assert set(w) == {"ai", "mua_vu", "trung_binh"} and r["meta"]["mo_hinh"] == min(w, key=w.get)
    assert (r["var"] >= r["d_hat"] - 1e-9).all() and len(r["d_hat"]) == 60 and r["meta"]["ghi_chu"]


def test_du_bao_nganh_khac_khong_dung_mo_hinh_tet():
    r = du_bao_ai.du_bao(chuoi_co_tet(), 30, su_kien=nganh.lay("hoa_tuoi")["su_kien"], co_mua_vu=False)
    assert "mua_vu" not in r["meta"]["wape"] and r["meta"]["mo_hinh"] in ("ai", "trung_binh")


def test_du_bao_it_du_lieu():
    y = chuoi_co_tet(so_ngay=30)
    kd = du_bao_ai.du_bao(y, 20, uoc_luong=(5, 10, 20))
    assert kd["meta"]["mo_hinh"] == "khoi_dong"
    ngan = du_bao_ai.du_bao(chuoi_co_tet(so_ngay=120), 20)
    assert ngan["meta"]["mo_hinh"] == "mua_vu" and not ngan["meta"]["ngoai_mau"] and ngan["meta"]["wape"] == {}


def test_su_kien_sap_toi():
    assert nganh.su_kien_sap_toi("banh_keo", "2026-11-24") == [("Tết", 74)]
    assert nganh.su_kien_sap_toi("hoa_tuoi", "2026-03-01", 30) == [("8/3", 7)]
    assert nganh.lay("khong_co")["ten"] == "Bánh kẹo"


def test_so_sanh_mo_hinh_theo_so_ngay_co_so_khong_theo_do_dai_lich():
    """Một dòng ghi nhầm năm (lùi 20 năm) kéo dài lịch nhưng không thêm dữ liệu: việc chọn mô hình không được đổi."""
    y = chuoi_co_tet()
    goc = du_bao_ai.du_bao(y, 60)
    cu = pd.Series([float(y.iloc[0])], index=[y.index[0] - pd.Timedelta(days=7300)])
    lech = pd.concat([cu, y]).asfreq("D")
    r = du_bao_ai.du_bao(lech, 60)
    assert r["meta"]["ngoai_mau"] and r["meta"]["mo_hinh"] == goc["meta"]["mo_hinh"] and set(r["meta"]["wape"]) == set(goc["meta"]["wape"])
    assert r["meta"]["so_ngay_do"] == goc["meta"]["so_ngay_do"] + 1
    assert abs(r["d_hat"].sum() / goc["d_hat"].sum() - 1) < 0.1
    y120 = chuoi_co_tet(so_ngay=120)                                      # 120 ngày có số trải trên lịch hơn 20 năm: chưa đủ để so sánh
    thua = pd.concat([pd.Series([float(y120.iloc[0])], index=[y120.index[0] - pd.Timedelta(days=7300)]), y120]).asfreq("D")
    r = du_bao_ai.du_bao(thua, 20)
    assert not r["meta"]["ngoai_mau"] and r["meta"]["wape"] == {} and "121 ngày có số bán" in r["meta"]["ghi_chu"]


def test_ghi_so_ban_hom_nay_khong_lam_con_du_ban_tut_them_mot_ngay():
    """Ngày 0 của dự báo là hôm nay. Sáng: tồn 100, bán 10 mỗi ngày → đủ bán 10 ngày. Tối, sau khi ghi 10 đã bán (tồn còn 90):
    vẫn phải là 'hết hàng vào cùng ngày đó', không sớm hơn một ngày; mức báo đặt hàng không đổi."""
    d, v = np.full(60, 10.0), np.full(60, 4.0)
    sang = kn.tinh(d, v, TP, [(100, 60)], hom_nay="2026-01-10")
    toi_sai = kn.tinh(d, v, TP, [(90, 60)], hom_nay="2026-01-10")
    toi = kn.tinh(d, v, TP, [(90, 60)], hom_nay="2026-01-10", da_ban_hom_nay=10)
    assert sang["so_ngay_du_ban"] == toi["so_ngay_du_ban"] == toi_sai["so_ngay_du_ban"] + 1
    assert toi["ngay_dat_muon_nhat"] == sang["ngay_dat_muon_nhat"]
    assert (toi["rop"], toi["ss"], toi["q"]) == (toi_sai["rop"], toi_sai["ss"], toi_sai["q"])
    assert kn.tinh(d, v, TP, [(90, 60)], hom_nay="2026-01-10", da_ban_hom_nay=999)["so_ngay_du_ban"] == toi["so_ngay_du_ban"]   # bán hơn dự báo: còn 0, không âm


def test_lo_sap_het_han_khong_tinh_la_hang_co_san_va_tran_chan_tong_luong_dat():
    """Rà sâu V1.4 (đợt A). Lô 100 còn 1 ngày hạn, bán 10 / ngày: chỉ 10 là hàng bán được, phải báo đặt chứ không phải
    "còn đủ hàng". Trần ngân sách / hạn dùng chặn TỔNG lượng đặt, không riêng một lần Q*."""
    k = kn.tinh(D, V, TP, [(100, 1)], hom_nay="2026-01-10")
    assert k["ton_kho"] == 100 and k["ton_se_het_han"] == 90 and k["kha_dung"] == 10 and k["nen_dat"] and k["mau"] != "xanh"
    k = kn.tinh(D, V, TP, [(100, 60)], hom_nay="2026-01-10")                       # lô còn hạn dài: không đổi gì
    assert k["ton_se_het_han"] == 0 and k["kha_dung"] == 100 and not k["nen_dat"]

    k = kn.tinh(D, V, TP, [], ngan_sach=50000, hom_nay="2026-01-10")               # 50.000 đ / 10.000 đ = 5 đơn vị
    assert k["q"] == 5 and k["so_don_vi_q"] > 1 and k["so_luong_dat"] == 5 and k["tien_dat"] == 50000 and k["dat_bi_chan"] == "ngan_sach"
    k = kn.tinh(D, V, dict(TP, han_dung_ngay=3), [], hom_nay="2026-01-10")         # trần hạn dùng = 2 ngày bán = 20
    assert k["so_luong_dat"] == 20 == k["tran_han_dung"] and k["dat_bi_chan"] == "han_dung"
    k = kn.tinh(D, V, TP, [], hom_nay="2026-01-10")                                # không trần nào chặn: vẫn n × Q*
    assert k["dat_bi_chan"] is None and k["so_luong_dat"] == k["so_don_vi_q"] * k["q"]
