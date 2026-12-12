# -*- coding: utf-8 -*-
"""Nhật ký giao dịch (ai, làm gì, lúc nào; chủ hàng chỉ thấy hàng của mình), thông báo admin gửi, kiểm tra cuối ngày."""
import os
import re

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


def test_chu_sap_chi_doc_phan_cua_minh_trong_dong_nhat_ky_chung(c):
    """Đơn gộp hàng của nhiều chủ sạp: nhật ký của kho kể đủ; mỗi chủ sạp chỉ đọc được dòng hàng của mình, không thấy tên hàng,
    số lượng hay tên của chủ sạp khác (và của kho)."""
    lan = vao(c, "lan@smartstock.demo")
    assert c.post("/api/don-hang/tao-nhap", headers=lan).json()["so_don"] >= 1
    assert c.post("/api/don-hang/gui-duyet", headers=lan, json={}).json()["so_chu_hang"] == 2
    don = next(d for d in c.get("/api/don-hang", headers=lan).json() if d["trang_thai"] == "nhap" and len({x["ma_chu_hang"] for x in d["dong"]}) == 3)
    for x in don["dong"]:
        if x["duyet"] != "kho":                                                                 # chủ sạp trả lời qua điện thoại
            assert c.post(f"/api/don-hang/{don['ma']}/ghi-thay", headers=lan, json={"ma_mat_hang": x["ma_mat_hang"], "quyet_dinh": "dong_y"}).status_code == 200
    assert c.post(f"/api/don-hang/{don['ma']}/dat", headers=lan).status_code == 200
    ten = {ch: [x["ten"] for x in don["dong"] if x["ma_chu_hang"] == ch] for ch in ("ch-lan", "ch-hung", "ch-mai")}
    ten_ch = {"ch-lan": "Sạp cô Lan", "ch-hung": "Sạp anh Hùng", "ch-mai": "Sạp chị Mai"}

    def don_cua(dd):
        ds = c.get(f"/api/lich-su?tu={HN}&nhom=don", headers=vao(c, dd)).json()["dong"]
        return [x for x in ds if x["hanh_dong"] in ("gui_duyet", "sua_don", "dat_don")]

    kho_thay = don_cua("lan@smartstock.demo")
    dat = next(x for x in kho_thay if x["hanh_dong"] == "dat_don" and x["cac_chu_hang"] == ["ch-hung", "ch-lan", "ch-mai"])
    assert all(t in dat["mo_ta"] for ds in ten.values() for t in ds)                            # kho: đủ cả đơn
    gui = next(x for x in kho_thay if x["hanh_dong"] == "gui_duyet")
    assert ten_ch["ch-hung"] in gui["mo_ta"] and ten_ch["ch-mai"] in gui["mo_ta"]
    assert all("mo_ta_rieng" not in x for x in kho_thay)                                         # không ai nhận nguyên bảng câu riêng

    for dd, ch in (("hung@smartstock.demo", "ch-hung"), ("mai@smartstock.demo", "ch-mai")):
        ds = don_cua(dd)
        assert {"gui_duyet", "dat_don"} <= {x["hanh_dong"] for x in ds}
        chu = " | ".join(x["mo_ta"] for x in ds)
        assert all(t in chu for t in ten[ch])                                                    # có hàng của mình
        for khac in set(ten) - {ch}:
            assert not any(t in chu for t in ten[khac]) and ten_ch[khac] not in chu              # không có hàng, tên của người khác
        assert all(x["cac_chu_hang"] == [ch] and "mo_ta_rieng" not in x for x in ds)

    # dòng ghi trước khi có câu riêng (chỉ có mo_ta chung của cả đơn): chủ sạp nhận câu chung chung, kho vẫn đọc đủ
    cu = nhat_ky.ghi(ung_dung._kho, "kho-ben-thanh", {"ten_nguoi": "Cô Lan", "vai_tro": "chu_kho"}, "huy_don",
                     "Huỷ đơn gửi Lò X: 9 hộp Hàng Riêng Của Hùng, 5 gói Hàng Riêng Của Mai", pd.Timestamp(HN), cac_chu_hang=["ch-hung", "ch-mai"])

    def dong_cu(dd):
        return next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=vao(c, dd)).json()["dong"] if x["ma"] == cu["ma"])

    assert dong_cu("mai@smartstock.demo")["mo_ta"] == nhat_ky.CAU_DONG_CHUNG
    assert "Hàng Riêng Của Hùng" in dong_cu("lan@smartstock.demo")["mo_ta"]


def test_admin_xem_nhat_ky_khong_nhan_chi_tiet_co_gia(c):
    """Nhật ký nhập file do AI sắp xếp lưu từng ô cũ → mới, có cả ô giá vốn / giá bán: người quản lý kho xem được, admin chỉ nhận
    các số đếm. Số lượng xuất / nhập (để kiểm tra) thì admin vẫn thấy."""
    lan, qt = vao(c, "lan@smartstock.demo"), vao(c, "admin@smartstock.demo", "admin1234", admin=True)
    doi = [{"o_dau": "Mặt hàng · dòng 3 · Giá vốn", "cu": "12.345đ", "moi": 12345.0, "ten_loai": "Đọc số"}]
    tay = [{"o_dau": "Mặt hàng · dòng 4 · Giá bán", "cu": "54321", "moi": "54.321"}]
    dong = nhat_ky.ghi(ung_dung._kho, "kho-ben-thanh", {"ten_nguoi": "Cô Lan", "vai_tro": "chu_kho"}, "tai_file", "Nhập file thử do AI sắp xếp",
                       pd.Timestamp(HN), chi_tiet={"ai_sap_xep": True, "so_cho_doi": 1, "cho_doi": doi, "sua_tay": tay, "so_dong_bo": 0})
    kho_thay = next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"] if x["ma"] == dong["ma"])
    assert kho_thay["chi_tiet"]["cho_doi"] == doi and kho_thay["chi_tiet"]["sua_tay"] == tay
    tat_ca = c.get("/api/lich-su?tu=2026-11-01", headers=qt).json()["dong"]
    admin_thay = next(x for x in tat_ca if x["ma"] == dong["ma"])
    assert admin_thay["chi_tiet"] == {"ai_sap_xep": True, "so_cho_doi": 1, "so_dong_bo": 0}
    assert not any(chu in str(tat_ca) for chu in ("Giá vốn", "Giá bán", "12.345đ", "54.321"))    # không ô giá nào tới admin
    assert all(set(x["chi_tiet"]) <= nhat_ky.CHI_TIET_CHUNG and not any(isinstance(v, (dict, list)) for v in x["chi_tiet"].values()) for x in tat_ca)
    ban = next(x for x in tat_ca if x["hanh_dong"] == "xuat_ban")
    assert ban["chi_tiet"]["ton_truoc"] is not None and ban["so_luong"] is not None             # số lượng thì admin được xem


def test_nhat_ky_kiem_kho_va_nha_cung_cap(c):
    lan = vao(c, "lan@smartstock.demo")
    lo = c.get("/api/lo-hang", headers=lan).json()[0]
    assert c.put(f"/api/lo-hang/{lo['ma']}", headers=lan, json={"so_luong": lo["so_luong"] - 1}).status_code == 200
    assert c.post("/api/ncc/demo-ncc-dau-moi/xac-nhan", json={"ngay_giao": "2026-11-26"}).status_code == 200
    ls = c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"]
    sua = next(x for x in ls if x["hanh_dong"] == "sua_lo")
    assert sua["chi_tiet"] == {"cu": lo["so_luong"], "moi": lo["so_luong"] - 1, "han_su_dung": lo["han_su_dung"]}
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


def test_admin_nhac_lai_mot_diem_cho_kho_va_chu_sap(c):
    qt = vao(c, "admin@smartstock.demo", "admin1234", admin=True)
    lan = vao(c, "lan@smartstock.demo")
    b = c.post("/api/quan-tri/kiem-tra/chay", headers=qt).json()
    loai = {p["loai"]: p for p in b["phat_hien"]}
    lo = loai["lo_qua_han"]                                                                    # lô quá hạn của một chủ sạp
    assert lo["ma"] and not lo["chi_admin"] and lo["bao_tu_dong"]
    he_thong = next((p for p in b["phat_hien"] if p["chi_admin"]), None)

    duong = "/api/quan-tri/kiem-tra/nhac"
    assert c.post(duong, headers=lan, json={"ngay": HN, "ma": lo["ma"]}).status_code == 403   # kho không tự gọi được
    r = c.post(duong, headers=qt, json={"ngay": HN, "ma": lo["ma"]}).json()
    assert r["luc"].startswith(HN)
    tb_kho = c.get("/api/thong-bao", headers=lan).json()["thong_bao"]
    nhac = next(x for x in tb_kho if x["tieu_de"].startswith("Admin nhắc:"))
    assert nhac["nguon"] == "quan_tri" and nhac["lien_ket"] == "#/nhap" and "Nên làm:" in nhac["noi_dung"]
    assert "gia_von" not in str(nhac) and not re.search(r"\d đ\b", nhac["noi_dung"])          # không có giá, không có tiền
    if lo["ma_chu_hang"] not in ("ch-lan",):
        assert r["nhac_chu_sap"]
    r2 = c.post(duong, headers=qt, json={"ngay": HN, "ma": lo["ma"]})
    assert r2.status_code == 400 and "một lần mỗi ngày" in r2.json()["loi"]                      # không nhắc hai lần trong ngày
    if he_thong:
        assert c.post(duong, headers=qt, json={"ngay": HN, "ma": he_thong["ma"]}).status_code == 400
    assert c.post(duong, headers=qt, json={"ngay": HN, "ma": "khong-co"}).status_code == 400

    lai = c.post("/api/quan-tri/kiem-tra/chay", headers=qt).json()                            # chạy lại trong ngày: vẫn nhớ đã nhắc
    assert next(p for p in lai["phat_hien"] if p["ma"] == lo["ma"])["nhac"] == r["luc"]
    nk = c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"]
    assert any(x["hanh_dong"] == "nhac_kho" for x in nk)                                       # kho thấy trong nhật ký


def test_bay_gio_la_gio_viet_nam_dung_chung(monkeypatch):
    """Máy chủ chạy giờ UTC (Hugging Face): 'hôm nay', giờ ghi nhật ký và giờ kiểm tra cuối ngày vẫn theo giờ Việt Nam."""
    from datetime import datetime, timedelta, timezone

    from may_chu import dich_vu as dv, xac_thuc

    utc = datetime.now(timezone.utc).replace(tzinfo=None)
    assert abs((dv.bay_gio() - (utc + timedelta(hours=7))).total_seconds()) < 5 and dv.bay_gio().tzinfo is None
    monkeypatch.delenv("SMARTSTOCK_HOM_NAY", raising=False)
    monkeypatch.delenv("SMARTSTOCK_GIO_KIEM_TRA", raising=False)
    monkeypatch.setattr(dv, "bay_gio", lambda: datetime(2026, 11, 25, 0, 30, 5))       # 17:30 ngày 24 theo giờ UTC
    assert dv.chuoi_ngay(dv.hom_nay()) == "2026-11-25" and dv.luc_nay(dv.hom_nay()) == "2026-11-25T00:30:05"
    assert xac_thuc.bay_gio() == datetime(2026, 11, 25, 0, 30, 5) and not ung_dung._toi_gio_kiem_tra()
    monkeypatch.setattr(dv, "bay_gio", lambda: datetime(2026, 11, 25, 21, 0, 0))       # 14:00 UTC: đã tới 21h Việt Nam
    assert ung_dung._toi_gio_kiem_tra()
    monkeypatch.setattr(dv, "bay_gio", lambda: datetime(2026, 11, 25, 20, 59, 0))
    assert not ung_dung._toi_gio_kiem_tra()


def test_cac_diem_nho_dot_5(c):
    """Đợt 5: chạy lại kiểm tra trong ngày không báo lại kho điểm đã báo; đột biến chỉ tính số vừa ghi; tên trùng bị chặn; gộp mặt
    hàng mang theo yêu cầu của chủ sạp; đổi mật khẩu đăng xuất phiên khác; mức yên tâm ngoài khoảng bị từ chối."""
    import numpy as np

    from may_chu import dich_vu as dv
    from may_chu import goi_dich_vu as gdv
    from may_chu import kiem_tra
    from may_chu.kho_du_lieu import PhamVi
    from tinh_toan import khuyen_nghi as kn

    k, hn = ung_dung._kho, pd.Timestamp(HN)
    qt, lan = vao(c, "admin@smartstock.demo", "admin1234", admin=True), vao(c, "lan@smartstock.demo")
    pv = PhamVi(k, "kho-ben-thanh")

    def tin_kho():
        return [x for x in k.tim("thong_bao", ma_kho="kho-ben-thanh") if x["tieu_de"].startswith("Kiểm tra cuối ngày") and "trong kho" in x["tieu_de"]]

    c.post("/api/quan-tri/kiem-tra/chay", headers=qt)
    n = len(tin_kho())
    assert n >= 1
    c.post("/api/quan-tri/kiem-tra/chay", headers=qt)                                   # chạy lại, không có điểm mới
    assert len(tin_kho()) == n

    mh = pv.tim("mat_hang")[0]                                                          # đột biến: số cũ không bị nhắc lại
    cu_ngay = dv.chuoi_ngay(hn - pd.Timedelta(days=10))
    chuoi = {dv.chuoi_ngay(hn - pd.Timedelta(days=10 + i)): 10.0 for i in range(1, 30)}
    chuoi[cu_ngay] = 500.0
    k_thu = KhoTep()
    k_thu.them("mat_hang", dict(mh, ma_kho="x"))
    k_thu.them("doanh_so", {"ma_kho": "x", "ma_mat_hang": mh["ma"], "chuoi": chuoi, "het_hang": []})
    assert not [p for p in kiem_tra._kho(k_thu, {"ma_kho": "x", "ten": "X", "goi": "nang_cao"}, hn) if p["loai"] == "dot_bien"]
    k_thu.sua("doanh_so", {"ma_mat_hang": mh["ma"]}, {"chuoi": dict(chuoi, **{dv.chuoi_ngay(hn - pd.Timedelta(days=1)): 500.0, cu_ngay: 10.0})})
    assert [p for p in kiem_tra._kho(k_thu, {"ma_kho": "x", "ten": "X", "goi": "nang_cao"}, hn) if p["loai"] == "dot_bien"]

    ch, ncc = pv.tim("chu_hang")[0], pv.tim("nha_cung_cap")[0]                           # tên trùng (khác hoa thường, dấu)
    with pytest.raises(dv.LoiNhap, match="Đã có chủ hàng"):
        dv.luu_chu_hang(pv, {"ten": ch["ten"].upper()})
    with pytest.raises(dv.LoiNhap, match="Đã có nhà cung cấp"):
        dv.luu_nha_cung_cap(pv, {"ten": ncc["ten"], "lead_time_ngay": 2})
    assert dv.luu_chu_hang(pv, {"ten": ch["ten"], "dien_thoai": "0900000000"}, ch["ma"]) == ch["ma"]   # sửa chính nó thì được

    a, b = [m for m in pv.tim("mat_hang") if m["ma_chu_hang"] == "ch-hung"][:2]          # gộp: yêu cầu đi theo
    pv.them("yeu_cau_chu_hang", {"ma": "yc-thu", "ma_chu_hang": "ch-hung", "loai": "nhap_them", "ma_mat_hang": b["ma"], "ten_mat_hang": b["ten"],
                                 "trang_thai": "cho_xu_ly", "luc": "2026-11-24T08:00:00"})
    dv.gop_mat_hang(pv, a["ma"], b["ma"])
    yc = pv.tim_mot("yeu_cau_chu_hang", ma="yc-thu")
    assert yc["ma_mat_hang"] == a["ma"] and yc["ten_mat_hang"] == a["ten"]

    assert c.get(f"/api/mat-hang/{a['ma']}/chi-tiet?csl=0.2", headers=lan).status_code == 400
    assert c.get(f"/api/mat-hang/{a['ma']}/chi-tiet?csl=0.9", headers=lan).status_code == 200
    tp = {"lead_time_ngay": 2, "do_lech_lead_time": 0.5, "muc_phuc_vu": 0.5, "ty_le_giu_hang_nam": 0.25, "gia_von": 10000}
    assert kn.an_toan(np.full(60, 10.0), np.full(60, 400.0), tp)["ss"] >= 0              # nhu cầu lệch phải, mức 50 %

    with pytest.raises(gdv.LoiGoi) as e:                                                # câu hết token giữ nguyên dấu phẩy
        khach = k.tim_mot("khach", ma_kho="kho-ben-thanh")
        gdv.ghi_token_ai(k, khach, hn, gdv.GOI[khach["goi"]]["token_ai"])
        gdv.tieu_luot_ai(k, khach, hn)
    assert "sẽ có lại, hoặc nâng gói" in str(e.value) and "2.000.000 token" in str(e.value)

    r = c.post("/api/dang-ky", json={"ten": "Anh Năm", "ten_kho": "Kho anh Năm", "nganh": "banh_keo", "dinh_danh": "nam@vi-du.vn", "mat_khau": "matkhau123"})
    p1 = {"Authorization": "Bearer " + r.json()["token"]}
    p2 = vao(c, "nam@vi-du.vn", "matkhau123")
    assert c.post("/api/doi-mat-khau", headers=p1, json={"mat_khau_cu": "matkhau123", "mat_khau_moi": "moi12345"}).status_code == 200
    assert c.get("/api/toi", headers=p1).status_code == 200 and c.get("/api/toi", headers=p2).status_code == 401
