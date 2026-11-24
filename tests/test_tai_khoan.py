# -*- coding: utf-8 -*-
"""Tài khoản V1.2: mật khẩu băm, khoá khi sai nhiều lần, hai cổng đăng nhập, đăng ký, mã mời chủ hàng, phiên hết hạn.
Dùng kho dữ liệu trong bộ nhớ; không đụng MongoDB."""
import os
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from may_chu import dich_vu as dv
from may_chu import du_lieu_mau, ung_dung, xac_thuc
from may_chu.kho_du_lieu import KhoTep, PhamVi

HOM_NAY = "2026-11-24"


@pytest.fixture()
def c():
    cu_ngay, cu_kho = os.environ.get("SMARTSTOCK_HOM_NAY"), ung_dung._kho
    os.environ["SMARTSTOCK_HOM_NAY"] = HOM_NAY
    ung_dung._kho = KhoTep()
    du_lieu_mau._kho_banh_keo(ung_dung._kho, dv.hom_nay())          # chỉ một kho mẫu cho nhanh
    du_lieu_mau._tai_khoan(ung_dung._kho, "qt-van-hanh", "Admin", "quan_tri", None, None)
    ung_dung._kho.them("khach", {"ma_kho": "kho-chi-sau", "ten": "Tạp hoá chị Sáu", "chu": "Chị Sáu", "nganh": "banh_keo",
                                 "goi": "co_ban", "ngay_bat_dau": "2026-01-01", "ngay_het_han": "2027-01-01", "da_nhac": None})
    du_lieu_mau._tai_khoan(ung_dung._kho, "ck-sau", "Chị Sáu", "chu_kho", "kho-chi-sau", "ch-sau")
    ung_dung._kho.them("chu_hang", {"ma_kho": "kho-chi-sau", "ma": "ch-sau", "ten": "Chị Sáu", "dien_thoai": ""})
    yield TestClient(ung_dung.app)
    ung_dung._kho = cu_kho
    if cu_ngay is None:
        os.environ.pop("SMARTSTOCK_HOM_NAY")
    else:
        os.environ["SMARTSTOCK_HOM_NAY"] = cu_ngay


def dn(c, dinh_danh, mat_khau, admin=False):
    return c.post("/api/quan-tri/dang-nhap" if admin else "/api/dang-nhap", json={"dinh_danh": dinh_danh, "mat_khau": mat_khau})


def tieu_de(r):
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_bam_mat_khau_khong_luu_chu_va_kiem_dung():
    h = xac_thuc.bam_mat_khau("matkhau123")
    assert "matkhau123" not in h and h.startswith("pbkdf2_sha256$")
    assert xac_thuc.kiem_mat_khau("matkhau123", h) and not xac_thuc.kiem_mat_khau("matkhau124", h)
    assert h != xac_thuc.bam_mat_khau("matkhau123")                                  # muối khác nhau
    assert not xac_thuc.kiem_mat_khau("x", None) and not xac_thuc.kiem_mat_khau("x", "rac")


def test_chuan_dinh_danh_email_va_so_dien_thoai():
    assert xac_thuc.chuan_dinh_danh(" Lan@Smartstock.Demo ") == "lan@smartstock.demo"
    assert xac_thuc.chuan_dinh_danh("+84 912 345 678") == "0912345678"
    assert xac_thuc.chuan_dinh_danh("0912.345.678") == "0912345678"
    for sai in ("", "abc", "12345", "a@b"):
        with pytest.raises(dv.LoiNhap):
            xac_thuc.chuan_dinh_danh(sai)


def test_hai_cong_dang_nhap_tach_rieng(c):
    assert dn(c, "lan@smartstock.demo", "demo1234").status_code == 200
    r = dn(c, "lan@smartstock.demo", "demo1234", admin=True)
    assert r.status_code == 400 and "chỉ dành cho admin" in r.json()["loi"]
    r = dn(c, "admin@smartstock.demo", "admin1234")
    assert r.status_code == 400 and "trang quản trị" in r.json()["loi"]
    r = dn(c, "admin@smartstock.demo", "admin1234", admin=True)
    assert r.status_code == 200 and r.json()["tai_khoan"]["vai_tro"] == "quan_tri"
    assert "mat_khau_bam" not in r.json()["tai_khoan"]
    demo = c.get("/api/demo").json()["tai_khoan"]
    assert demo and all(t["ten_vai_tro"] != "Admin" for t in demo)                    # admin không hiện ở trang user


def test_sai_mat_khau_cau_chung_va_khoa_sau_5_lan(c):
    khong_co = dn(c, "khongco@vi-du.vn", "demo1234").json()["loi"]
    sai = dn(c, "lan@smartstock.demo", "sai-mat-khau").json()["loi"]
    assert khong_co == sai                                                           # không lộ tài khoản có tồn tại hay không
    for _ in range(4):
        dn(c, "lan@smartstock.demo", "sai-mat-khau")
    r = dn(c, "lan@smartstock.demo", "demo1234")
    assert r.status_code == 400 and "sai quá nhiều lần" in r.json()["loi"]           # đúng mật khẩu vẫn bị khoá
    ung_dung._kho.sua("tai_khoan", {"ma": "ck-lan"}, {"khoa_den": (datetime.now() - timedelta(seconds=1)).isoformat()})
    assert dn(c, "lan@smartstock.demo", "demo1234").status_code == 200


def test_tat_demo_thi_tai_khoan_mau_khong_vao_duoc(c, monkeypatch):
    monkeypatch.setenv("SMARTSTOCK_DEMO", "0")
    assert dn(c, "lan@smartstock.demo", "demo1234").status_code == 400
    assert c.get("/api/demo").json()["tai_khoan"] == []


def test_phien_het_han_va_dang_xuat(c):
    h = tieu_de(dn(c, "lan@smartstock.demo", "demo1234"))
    assert c.get("/api/toi", headers=h).status_code == 200
    token = h["Authorization"].split()[1]
    ung_dung._kho.sua("phien", {"token": token}, {"het_han": (datetime.now() - timedelta(minutes=1)).isoformat()})
    assert c.get("/api/toi", headers=h).status_code == 401
    h = tieu_de(dn(c, "lan@smartstock.demo", "demo1234"))
    c.post("/api/dang-xuat", headers=h)
    assert c.get("/api/toi", headers=h).status_code == 401


def test_dang_ky_quan_ly_kho_tao_kho_dung_thu(c):
    d = {"ten": "Anh Ba", "ten_kho": "Sạp anh Ba", "nganh": "banh_keo", "dinh_danh": "0909 111 222", "mat_khau": "matkhau123"}
    assert c.post("/api/dang-ky", json=dict(d, mat_khau="ngan")).status_code == 400
    r = c.post("/api/dang-ky", json=d)
    assert r.status_code == 200
    toi = r.json()["tai_khoan"]
    assert toi["vai_tro"] == "chu_kho" and toi["goi"]["ma"] == "dung_thu" and toi["goi"]["con_ngay"] == 14
    assert "ai" in toi["goi"]["tinh_nang"]
    assert c.post("/api/dang-ky", json=d).json()["loi"].startswith("Email / số điện thoại này đã có")
    h = tieu_de(r)
    assert c.get("/api/tong-quan", headers=h).json()["kpi"]["so_mat_hang"] == 0     # kho mới, trống, không thấy kho khác
    assert dn(c, "0909111222", "matkhau123").status_code == 200


def test_ma_moi_chu_hang_dung_mot_lan_dung_kho(c):
    lan = tieu_de(dn(c, "lan@smartstock.demo", "demo1234"))
    ch = c.post("/api/chu-hang", headers=lan, json={"ten": "Sạp chú Năm"}).json()["ma"]
    ma = c.post("/api/ma-moi", headers=lan, json={"ma_chu_hang": ch}).json()["ma"]
    assert len(ma) == 8 and [m["ma"] for m in c.get("/api/ma-moi", headers=lan).json()["ma_moi"]] == [ma]
    assert c.get(f"/api/ma-moi/{ma.lower()}/kiem-tra").json()["ten_chu_hang"] == "Sạp chú Năm"
    d = {"ma_moi": ma, "ten": "Chú Năm", "dinh_danh": "nam@vi-du.vn", "mat_khau": "matkhau123"}
    r = c.post("/api/dang-ky-chu-hang", json=d)
    assert r.status_code == 200
    toi = r.json()["tai_khoan"]
    assert toi["vai_tro"] == "chu_hang" and toi["ma_chu_hang"] == ch and toi["kho"]["ma_kho"] == "kho-ben-thanh"
    assert c.post("/api/dang-ky-chu-hang", json=dict(d, dinh_danh="khac@vi-du.vn")).status_code == 400   # mã đã dùng
    assert c.post("/api/ma-moi", headers=lan, json={"ma_chu_hang": ch}).json()["loi"].endswith("đã có tài khoản rồi.")
    nam = tieu_de(r)
    assert c.get("/api/tong-quan", headers=nam).json()["kpi"]["so_mat_hang"] == 0  # chưa có hàng nào của chú Năm


def test_ma_moi_het_han_thu_hoi_va_goi_co_ban(c):
    pv = PhamVi(ung_dung._kho, "kho-ben-thanh")
    ma = xac_thuc.tao_ma_moi(pv, "ch-lan", dv.hom_nay() - __import__("pandas").Timedelta(days=8))
    assert c.get(f"/api/ma-moi/{ma}/kiem-tra").status_code == 400                    # quá 7 ngày
    lan = tieu_de(dn(c, "lan@smartstock.demo", "demo1234"))
    ma = c.post("/api/ma-moi", headers=lan, json={"ma_chu_hang": "ch-lan"}).json()["ma"]
    assert c.delete(f"/api/ma-moi/{ma}", headers=lan).status_code == 200
    assert c.get(f"/api/ma-moi/{ma}/kiem-tra").status_code == 400
    sau = tieu_de(dn(c, "sau@smartstock.demo", "demo1234"))                           # gói Cơ bản: chưa có tài khoản chủ hàng
    r = c.post("/api/ma-moi", headers=sau, json={"ma_chu_hang": "ch-sau"})
    assert r.status_code == 403 and r.json()["can_nang_cap"]


def test_doi_mat_khau(c):
    h = tieu_de(dn(c, "lan@smartstock.demo", "demo1234"))
    assert c.post("/api/doi-mat-khau", headers=h, json={"mat_khau_cu": "sai", "mat_khau_moi": "moi12345"}).status_code == 400
    assert c.post("/api/doi-mat-khau", headers=h, json={"mat_khau_cu": "demo1234", "mat_khau_moi": "moi12345"}).status_code == 200
    assert dn(c, "lan@smartstock.demo", "demo1234").status_code == 400
    assert dn(c, "lan@smartstock.demo", "moi12345").status_code == 200


def test_nang_cap_du_lieu_v11_them_mat_khau_demo():
    k = KhoTep()
    k.them("khach", {"ma_kho": "x", "ten": "X", "goi": "co_ban", "ngay_het_han": "2027-01-01"})
    k.them("tai_khoan", {"ma": "ck-lan", "ten": "Cô Lan", "vai_tro": "chu_kho", "ma_kho": "x", "ma_chu_hang": None})
    assert not du_lieu_mau.nap_neu_trong(k)
    tk = k.tim_mot("tai_khoan", ma="ck-lan")
    assert tk["dinh_danh"] == "lan@smartstock.demo" and xac_thuc.kiem_mat_khau("demo1234", tk["mat_khau_bam"])
    assert len(k.tim("khach")) == 1                                                  # không nạp đè dữ liệu cũ
