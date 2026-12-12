# -*- coding: utf-8 -*-
"""Nhật ký giao dịch (ai, làm gì, lúc nào; chủ hàng chỉ thấy hàng của mình), thông báo admin gửi, kiểm tra cuối ngày."""
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from may_chu import du_lieu_mau, kiem_tra as kt, nhat_ky, ung_dung
from may_chu.kho_du_lieu import KhoTep

HN = "2026-11-25"


@pytest.fixture()
def c():
    cu_ngay, cu_kho = os.environ.get("SMARTSTOCK_HOM_NAY"), ung_dung._kho
    os.environ["SMARTSTOCK_HOM_NAY"] = HN
    ung_dung._kho = KhoTep()
    du_lieu_mau.nap(ung_dung._kho, pd.Timestamp(HN))
    yield TestClient(ung_dung.app)
    ung_dung._kho = cu_kho
    if cu_ngay is None:
        os.environ.pop("SMARTSTOCK_HOM_NAY")
    else:
        os.environ["SMARTSTOCK_HOM_NAY"] = cu_ngay


def vao(c, dd, mk="demo1234", admin=False):
    r = c.post("/api/quan-tri/dang-nhap" if admin else "/api/dang-nhap", json={"dinh_danh": dd, "mat_khau": mk})
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_ghi_xuat_ban_vao_nhat_ky_va_chu_hang_chi_thay_hang_minh(c):
    lan = vao(c, "lan@smartstock.demo")
    dong = c.get("/api/so-ban", headers=lan).json()["dong"]
    pia = next(x for x in dong if x["ten"].startswith("Bánh pía"))
    mut = next(x for x in dong if x["ten"].startswith("Mứt Tết"))
    r = c.post("/api/so-ban", headers=lan, json={"dong": [{"ma": pia["ma"], "so_luong": 3}, {"ma": mut["ma"], "so_luong": 1}], "nguoi_lay": "Anh Hùng"})
    assert r.json()["so_dong"] == 2
    ls = c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"]
    moi = next(x for x in ls if x["hanh_dong"] == "xuat_ban" and x["ten_mat_hang"] == pia["ten"] and x["ngay"] == HN)
    assert moi["ten_nguoi"] == "Cô Lan" and moi["luc"].startswith(HN + "T") and "người lấy hàng: Anh Hùng" in moi["mo_ta"]
    assert moi["chi_tiet"]["ton_truoc"] == pia["ton_kho"] and moi["ma_chu_hang"] == "ch-hung"
    hung = c.get("/api/lich-su?tu=2026-11-01", headers=vao(c, "hung@smartstock.demo")).json()["dong"]
    assert hung and all(x["ma_chu_hang"] == "ch-hung" or "ch-hung" in x["cac_chu_hang"] for x in hung)
    assert not any(x["ten_mat_hang"] == mut["ten"] for x in hung)                               # hàng chị Mai: anh Hùng không thấy
    mai = c.get("/api/lich-su?tu=2026-11-01&nhom=don", headers=vao(c, "mai@smartstock.demo")).json()["dong"]
    assert [x["hanh_dong"] for x in mai] == ["dat_don"]                                         # đơn có hàng của chị Mai
    tat_ca = c.get("/api/lich-su?tu=2026-11-01", headers=vao(c, "admin@smartstock.demo", "admin1234", admin=True)).json()
    assert {x["ten_kho"] for x in tat_ca["dong"]} >= {"Kho bánh kẹo chợ Bến Thành"}
    assert not hasattr(nhat_ky, "xoa") and not hasattr(nhat_ky, "sua")                           # chỉ ghi thêm


def test_nhat_ky_kiem_kho_va_nha_cung_cap(c):
    lan = vao(c, "lan@smartstock.demo")
    lo = c.get("/api/lo-hang", headers=lan).json()[0]
    assert c.put(f"/api/lo-hang/{lo['ma']}", headers=lan, json={"so_luong": lo["so_luong"] - 1}).status_code == 200
    assert c.post("/api/ncc/demo-ncc-dau-moi/xac-nhan", json={"ngay_giao": "2026-11-26"}).status_code == 200
    ls = c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"]
    sua = next(x for x in ls if x["hanh_dong"] == "sua_lo")
    assert sua["chi_tiet"] == {"cu": lo["so_luong"], "moi": lo["so_luong"] - 1}
    ncc = next(x for x in ls if x["hanh_dong"] == "ncc_xac_nhan")
    assert ncc["vai_tro"] == "nha_cung_cap" and ncc["ten_nguoi"] == "Chợ đầu mối Bình Tây" and ncc["ma_tai_khoan"] is None


def test_kiem_tra_cuoi_ngay_tim_diem_bat_thuong_va_bao(c):
    qt = vao(c, "admin@smartstock.demo", "admin1234", admin=True)
    assert c.post("/api/quan-tri/kiem-tra/chay", headers=vao(c, "lan@smartstock.demo")).status_code == 403
    b = c.post("/api/quan-tri/kiem-tra/chay", headers=qt).json()
    loai = {p["loai"]: p for p in b["phat_hien"]}
    assert {"ban_vuot_ton", "lo_qua_han", "hao_hut", "ngoai_gio"} <= set(loai)                  # các điểm cố ý trong dữ liệu mẫu
    assert loai["ban_vuot_ton"]["muc"] == "nghiem_trong" and b["phat_hien"][0]["muc"] == "nghiem_trong"
    assert b["dem"]["nghiem_trong"] >= 1 and b["tom_tat"]
    bt = next(r for r in b["bao_cao"] if r["ma_kho"] == "kho-ben-thanh")
    assert bt["hom_qua"] > 0 and "gia_von" not in str(b["bao_cao"])                              # báo cáo chỉ số lượng
    assert c.get("/api/quan-tri/kiem-tra", headers=qt).json()["gan_nhat"]["ngay"] == HN
    tb = c.get("/api/thong-bao", headers=qt).json()["thong_bao"]
    assert any(x["loai"] == "kiem_tra" for x in tb) and any(x["loai"] == "bao_cao" for x in tb)
    tb_lan = c.get("/api/thong-bao", headers=vao(c, "lan@smartstock.demo")).json()["thong_bao"]
    assert any(x["loai"] == "kiem_tra" for x in tb_lan)                                          # kho có điểm bất thường được báo
    c.post("/api/quan-tri/kiem-tra/chay", headers=qt)
    assert len(ung_dung._kho.tim("kiem_tra")) == 1                                               # chạy lại trong ngày: thay bản cũ


def test_luat_phi_logic_he_thong():
    k = KhoTep()
    hn = pd.Timestamp(HN)
    du_lieu_mau.nap(k, hn)
    k.sua("yeu_cau_thanh_toan", {"ma": "DEMOBT02"}, {"so_tien": 1})                              # thu lệch giá gói
    k.sua("khach", {"ma_kho": "kho-chi-sau"}, {"sdt_lien_he": "0900000001"})                    # trùng số với kho chờ duyệt
    loai = {p["loai"] for p in kt.quet(k, hn)}
    assert {"lech_tien_goi", "trung_lien_he"} <= loai


def test_admin_gui_thong_bao(c):
    qt = vao(c, "admin@smartstock.demo", "admin1234", admin=True)
    assert c.post("/api/quan-tri/thong-bao", headers=qt, json={"tieu_de": "x", "noi_dung": "y"}).status_code == 400
    assert c.post("/api/quan-tri/thong-bao", headers=qt, json={"doi_tuong": "kho-hoa-da-lat", "tieu_de": "Nhắc gia hạn",
                                                             "noi_dung": "Gói của anh còn 9 ngày."}).status_code == 200
    minh = c.get("/api/thong-bao", headers=vao(c, "minh@smartstock.demo")).json()["thong_bao"]
    lan = c.get("/api/thong-bao", headers=vao(c, "lan@smartstock.demo")).json()["thong_bao"]
    assert minh[0]["tieu_de"] == "Nhắc gia hạn" and not any(x["tieu_de"] == "Nhắc gia hạn" for x in lan)
    assert any(x["tieu_de"] == "Chào mừng tới Bánh Kẹo Chợ" for x in lan)                       # thông báo chung tới mọi kho
    hung = c.get("/api/thong-bao", headers=vao(c, "hung@smartstock.demo")).json()["thong_bao"]
    assert hung and all(x["ma_chu_hang"] == "ch-hung" for x in hung)                            # chủ sạp chỉ nhận thông báo của mình


def test_thong_bao_rieng_tung_vai_tro_va_mau_theo_nguon(c):
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    tb_hung = c.get("/api/thong-bao", headers=hung).json()
    assert any(x["tieu_de"] == "Hàng của bạn đã nhập kho" and x["nguon"] == "chu_kho" for x in tb_hung["thong_bao"])
    assert not any("Mứt Tết" in x["noi_dung"] for x in tb_hung["thong_bao"])                      # hàng chị Mai: anh Hùng không nhận
    pia = next(m for m in c.get("/api/so-ban", headers=lan).json()["dong"] if m["ten"].startswith("Bánh pía"))
    c.post("/api/lo-hang", headers=lan, json={"ma_mat_hang": pia["ma"], "so_luong": 12})
    c.post("/api/so-ban", headers=lan, json={"dong": [{"ma": pia["ma"], "so_luong": 2}], "nguoi_lay": "Anh Hùng"})
    moi = c.get("/api/thong-bao", headers=hung).json()["thong_bao"]
    assert moi[0]["tieu_de"].startswith("Kho đã ghi xuất") and "người lấy hàng: Anh Hùng" in moi[0]["noi_dung"]
    assert moi[1]["tieu_de"] == "Hàng của bạn đã nhập kho" and "12 hộp" in moi[1]["noi_dung"]
    tb_lan = c.get("/api/thong-bao", headers=lan).json()["thong_bao"]
    assert {x["nguon"] for x in tb_lan} >= {"chu_hang", "quan_tri"}                                 # chủ kho: yêu cầu chủ sạp (xanh dương), admin
    assert not any(x["tieu_de"].startswith("Kho đã ghi xuất") for x in tb_lan)                     # thông báo của chủ sạp không lẫn sang chủ kho


def test_chu_sap_gui_yeu_cau_cho_kho(c):
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    ds = c.get("/api/tong-quan", headers=hung).json()["mat_hang"]
    cua_mai = next(m for m in c.get("/api/so-ban", headers=lan).json()["dong"] if m["ten"].startswith("Mứt Tết"))
    assert c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": cua_mai["ma"]}).status_code == 400
    assert c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "khac"}).status_code == 400
    assert c.post("/api/yeu-cau-chu-hang", headers=lan, json={"noi_dung": "thử"}).status_code == 403  # chỉ chủ sạp
    r = c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "sai_ton", "ma_mat_hang": ds[0]["ma"], "noi_dung": "trên kệ còn 5"})
    assert r.status_code == 200
    tb = c.get("/api/thong-bao", headers=lan).json()["thong_bao"][0]
    assert tb["nguon"] == "chu_hang" and "số tồn chưa đúng" in tb["tieu_de"] and "trên kệ còn 5" in tb["noi_dung"]
    ls = c.get(f"/api/lich-su?tu={HN}&vai_tro=chu_hang", headers=hung).json()
    assert ls["dong"][0]["hanh_dong"] == "yeu_cau_chu_hang" and ls["dong"][0]["ten_vai"] == "Chủ sạp"
    assert all(x["vai_tro"] == "chu_hang" for x in ls["dong"])


def test_admin_thay_toan_bo_hoat_dong_theo_mau(c):
    qt = vao(c, "admin@smartstock.demo", "admin1234", admin=True)
    d = c.get("/api/quan-tri/hoat-dong", headers=qt).json()
    assert d["dem"]["chu_kho"] > 0 and d["dem"]["chu_hang"] >= 1 and d["dem"]["he_thong"] >= 1
    assert {x["nguon"] for x in c.get("/api/quan-tri/hoat-dong?nguon=chu_hang", headers=qt).json()["hoat_dong"]} == {"chu_hang"}
    assert c.get("/api/quan-tri/hoat-dong", headers=vao(c, "lan@smartstock.demo")).status_code == 403


def test_gia_ban_duoi_von_khong_lo_gia_cho_admin():
    k = KhoTep()
    hn = pd.Timestamp(HN)
    du_lieu_mau.nap(k, hn)
    m = k.tim("mat_hang", ma_kho="kho-ben-thanh")[0]
    k.sua("mat_hang", {"ma_kho": "kho-ben-thanh", "ma": m["ma"]}, {"gia_von": 98765, "gia_ban": 43210})
    p = next(x for x in kt.quet(k, hn) if x["loai"] == "gia_ban_duoi_von" and x["doi_tuong"] == m["ten"])
    assert not any(so in str(p) for so in ("98.765", "98765", "43.210", "43210"))       # admin đọc câu này: không có giá
