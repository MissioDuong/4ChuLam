# -*- coding: utf-8 -*-
"""Gói dịch vụ V1.2: giá, khoá tính năng theo gói, giới hạn mặt hàng, hết hạn chỉ xem, mua gói → admin xác nhận → gia hạn."""
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from may_chu import dich_vu as dv
from may_chu import du_lieu_mau, ung_dung
from may_chu import goi_dich_vu as gdv
from may_chu.kho_du_lieu import KhoTep, PhamVi

HN = pd.Timestamp("2026-11-24")


def _khach(goi, het="2027-01-01"):
    return {"ma_kho": "k", "ten": "K", "goi": goi, "ngay_het_han": het}


def test_bang_gia_da_chot():
    g = {x["ma"]: x for x in gdv.bang_gia()}
    assert g["dung_thu"]["gia_thang"] == 0 and g["co_ban"]["gia_thang"] == 179_000 and g["nang_cao"]["gia_thang"] == 349_000
    assert g["doanh_nghiep"]["gia_thang"] is None and not g["doanh_nghiep"]["mua_duoc"]
    assert g["co_ban"]["gia_nam"] == 1_790_000 and g["nang_cao"]["gia_nam"] == 3_490_000           # trả năm = 10 tháng
    assert gdv.gia("nang_cao", 3) == 1_047_000
    assert set(g["co_ban"]["tinh_nang"]) < set(g["nang_cao"]["tinh_nang"])
    assert g["dung_thu"]["tinh_nang"] == g["nang_cao"]["tinh_nang"]                              # dùng thử = quyền Nâng cao


def test_quyen_theo_goi_va_het_han():
    assert gdv.co_quyen(_khach("nang_cao"), "ai", HN) and not gdv.co_quyen(_khach("co_ban"), "ai", HN)
    assert gdv.co_quyen(_khach("co_ban"), "khuyen_nghi", HN)
    with pytest.raises(gdv.LoiGoi, match="Nâng lên gói Nâng cao"):
        gdv.kiem_quyen(_khach("co_ban"), "don_hang", HN)
    het = _khach("nang_cao", "2026-11-20")
    assert not gdv.co_quyen(het, "khuyen_nghi", HN) and gdv.thong_tin(het, HN)["tinh_nang"] == []
    with pytest.raises(gdv.LoiGoi, match="đã hết hạn"):
        gdv.kiem_ghi(het, HN)
    gdv.kiem_ghi(_khach("co_ban", "2026-11-24"), HN)                                             # hết hạn cuối ngày hôm nay


def test_gioi_han_50_mat_hang_goi_co_ban():
    k = KhoTep()
    pv = PhamVi(k, "k")
    for i in range(50):
        k.them("mat_hang", {"ma_kho": "k", "ma": f"m{i}"})
    with pytest.raises(gdv.LoiGoi, match="tối đa 50"):
        gdv.kiem_them_mat_hang(pv, _khach("co_ban"), HN)
    gdv.kiem_them_mat_hang(pv, _khach("nang_cao"), HN)


@pytest.fixture()
def c():
    cu_ngay, cu_kho = os.environ.get("SMARTSTOCK_HOM_NAY"), ung_dung._kho
    os.environ["SMARTSTOCK_HOM_NAY"] = "2026-11-24"
    k = ung_dung._kho = KhoTep()
    du_lieu_mau._tai_khoan(k, "qt-van-hanh", "Admin", "quan_tri", None, None)
    k.them("khach", {"ma_kho": "kho-hoa", "ten": "Sạp hoa", "chu": "Anh Minh", "nganh": "hoa_tuoi", "goi": "co_ban",
                     "ngay_bat_dau": "2026-09-01", "ngay_het_han": "2026-12-03", "da_nhac": None})
    k.them("chu_hang", {"ma_kho": "kho-hoa", "ma": "ch-minh", "ten": "Sạp anh Minh", "dien_thoai": ""})
    du_lieu_mau._tai_khoan(k, "ck-minh", "Anh Minh", "chu_kho", "kho-hoa", "ch-minh")
    k.them("khach", {"ma_kho": "kho-sau", "ten": "Tạp hoá chị Sáu", "chu": "Chị Sáu", "nganh": "banh_keo", "goi": "dung_thu",
                     "ngay_bat_dau": "2026-10-01", "ngay_het_han": "2026-11-19", "da_nhac": None})
    du_lieu_mau._tai_khoan(k, "ck-sau", "Chị Sáu", "chu_kho", "kho-sau", None)
    yield TestClient(ung_dung.app)
    ung_dung._kho = cu_kho
    if cu_ngay is None:
        os.environ.pop("SMARTSTOCK_HOM_NAY")
    else:
        os.environ["SMARTSTOCK_HOM_NAY"] = cu_ngay


def vao(c, ma):
    admin = ma == "qt-van-hanh"
    r = c.post("/api/quan-tri/dang-nhap" if admin else "/api/dang-nhap",
               json={"dinh_danh": du_lieu_mau.DINH_DANH_DEMO[ma], "mat_khau": "admin1234" if admin else "demo1234"})
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_goi_co_ban_bi_khoa_don_hang_va_ai(c):
    minh = vao(c, "ck-minh")
    r = c.post("/api/don-hang/tao-nhap", headers=minh)
    assert r.status_code == 403 and r.json()["can_nang_cap"]
    assert c.post("/api/ai/chat", headers=minh, json={"cau_hoi": "chào"}).status_code == 403
    assert c.get("/api/ai/trang-thai", headers=minh).json()["co_trong_goi"] is False
    assert c.get("/api/ban-tin", headers=minh).json()["nguon"] == "mau"                          # bản tin mẫu: mọi gói đều có
    assert c.post("/api/chu-hang", headers=minh, json={"ten": "Sạp mới"}).status_code == 200


def test_het_han_chi_xem_nhung_van_mua_goi_duoc(c):
    sau = vao(c, "ck-sau")
    assert c.get("/api/tong-quan", headers=sau).status_code == 200
    assert c.post("/api/nha-cung-cap", headers=sau, json={"ten": "Đại lý"}).status_code == 403
    assert c.post("/api/so-ban", headers=sau, json={"dong": []}).status_code == 403
    assert c.post("/api/goi-cua-toi/yeu-cau", headers=sau, json={"goi": "co_ban", "so_thang": 1}).status_code == 200


def test_mua_goi_admin_xac_nhan_thi_gia_han(c, monkeypatch):
    minh, qt = vao(c, "ck-minh"), vao(c, "qt-van-hanh")
    assert c.post("/api/goi-cua-toi/yeu-cau", headers=minh, json={"goi": "doanh_nghiep", "so_thang": 1}).status_code == 400
    assert c.post("/api/goi-cua-toi/yeu-cau", headers=minh, json={"goi": "nang_cao", "so_thang": 2}).status_code == 400
    assert not c.get("/api/goi-cua-toi", headers=minh).json()["chuyen_khoan"]["da_cau_hinh"]
    monkeypatch.setenv("SMARTSTOCK_NGAN_HANG", "Ngân hàng A")
    monkeypatch.setenv("SMARTSTOCK_SO_TAI_KHOAN", "0001")
    assert c.get("/api/goi-cua-toi", headers=minh).json()["chuyen_khoan"]["da_cau_hinh"]

    cu = c.post("/api/goi-cua-toi/yeu-cau", headers=minh, json={"goi": "nang_cao", "so_thang": 1}).json()
    yc = c.post("/api/goi-cua-toi/yeu-cau", headers=minh, json={"goi": "nang_cao", "so_thang": 12}).json()
    assert yc["so_tien"] == 3_490_000 and yc["noi_dung_ck"] == f"SS {yc['ma']}" and yc["trang_thai"] == "cho_xac_nhan"
    ds = c.get("/api/goi-cua-toi", headers=minh).json()["yeu_cau"]
    assert {y["ma"]: y["trang_thai"] for y in ds}[cu["ma"]] == "huy"                              # mỗi lúc một yêu cầu chờ

    assert c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=minh).status_code == 403
    cho = c.get("/api/quan-tri/thanh-toan", headers=qt).json()["yeu_cau"]
    assert [y["ma"] for y in cho if y["trang_thai"] == "cho_xac_nhan"] == [yc["ma"]] and cho[0]["ten_khach"] == "Sạp hoa"
    moi = c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=qt).json()["ngay_het_han"]
    assert moi == "2027-12-03"                                                                    # còn hạn: cộng nối tiếp
    toi = c.get("/api/toi", headers=minh).json()
    assert toi["goi"]["ma"] == "nang_cao" and "ai" in toi["goi"]["tinh_nang"]
    assert c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=qt).status_code == 400  # không xác nhận hai lần
    tk = c.get("/api/quan-tri/khach", headers=qt).json()["thong_ke"]
    assert tk["da_thu_thang_nay"] == 3_490_000 and tk["yeu_cau_cho"] == 0


def test_dung_thu_het_han_mua_thi_tinh_tu_hom_nay_va_tu_choi(c):
    sau, qt = vao(c, "ck-sau"), vao(c, "qt-van-hanh")
    yc = c.post("/api/goi-cua-toi/yeu-cau", headers=sau, json={"goi": "co_ban", "so_thang": 3}).json()
    assert c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=qt).json()["ngay_het_han"] == "2027-02-24"
    assert c.post("/api/nha-cung-cap", headers=sau, json={"ten": "Đại lý", "lead_time_ngay": 2}).status_code == 200   # hết khoá ghi
    yc = c.post("/api/goi-cua-toi/yeu-cau", headers=sau, json={"goi": "nang_cao", "so_thang": 1}).json()
    assert c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/tu-choi", headers=qt, json={"ly_do": "Chưa thấy tiền"}).status_code == 200
    ds = c.get("/api/goi-cua-toi", headers=sau).json()["yeu_cau"]
    assert ds[0]["trang_thai"] == "tu_choi" and ds[0]["ly_do"] == "Chưa thấy tiền"


def test_lien_he_doanh_nghiep_va_admin_doi_goi(c):
    assert c.post("/api/lien-he", json={"ten": "A"}).status_code == 400
    assert c.post("/api/lien-he", json={"ten": "Chuỗi B", "lien_he": "0909000111", "loi_nhan": "10 chi nhánh"}).status_code == 200
    qt = vao(c, "qt-van-hanh")
    lh = c.get("/api/quan-tri/thanh-toan", headers=qt).json()["lien_he"]
    assert lh[0]["ten"] == "Chuỗi B" and not lh[0]["da_xu_ly"]
    assert c.post(f"/api/quan-tri/lien-he/{lh[0]['ma']}/da-xu-ly", headers=qt).status_code == 200
    r = c.post("/api/quan-tri/khach/kho-hoa/gia-han", headers=qt, json={"so_thang": 12, "goi": "doanh_nghiep"})
    assert r.json()["ngay_het_han"] == "2027-12-03"
    assert dv.sach(c.get("/api/toi", headers=vao(c, "ck-minh")).json())["goi"]["ma"] == "doanh_nghiep"
    assert "doanh_so" not in str(c.get("/api/quan-tri/khach", headers=qt).json())                 # admin không thấy số liệu kinh doanh
