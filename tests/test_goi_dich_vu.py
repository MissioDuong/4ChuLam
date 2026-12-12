# -*- coding: utf-8 -*-
"""Gói dịch vụ (cách B, kho dịch vụ): giá theo số chủ hàng, khoá tính năng, giới hạn mặt hàng / chủ hàng, lượt AI, hết hạn chỉ xem,
mua gói → admin xác nhận → gia hạn, báo cáo tổng cho admin."""
import base64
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
    assert g["dung_thu"]["gia_thang"] == 0 and g["co_ban"]["gia_thang"] == 199_000 and g["nang_cao"]["gia_thang"] == 449_000
    assert g["doanh_nghiep"]["gia_thang"] is None and not g["doanh_nghiep"]["mua_duoc"]
    assert g["co_ban"]["gia_nam"] == 1_990_000 and g["nang_cao"]["gia_nam"] == 4_490_000           # trả năm = 10 tháng
    assert gdv.gia("nang_cao", 3) == 1_347_000 and gdv.NGAY_DUNG_THU == 30
    assert (g["co_ban"]["toi_da_chu_hang"], g["nang_cao"]["toi_da_chu_hang"], g["doanh_nghiep"]["toi_da_chu_hang"]) == (5, 20, None)
    assert "chu_hang" in g["co_ban"]["tinh_nang"] and "ai" not in g["co_ban"]["tinh_nang"]       # cách B: chủ hàng là lõi
    assert (g["co_ban"]["luot_ai"], g["nang_cao"]["luot_ai"], g["dung_thu"]["luot_ai"]) == (0, 300, 100)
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


def test_gioi_han_150_mat_hang_goi_co_ban():
    k = KhoTep()
    pv = PhamVi(k, "k")
    for i in range(150):
        k.them("mat_hang", {"ma_kho": "k", "ma": f"m{i}"})
    with pytest.raises(gdv.LoiGoi, match="tối đa 150"):
        gdv.kiem_them_mat_hang(pv, _khach("co_ban"), HN)
    gdv.kiem_them_mat_hang(pv, _khach("nang_cao"), HN)


def test_gioi_han_chu_hang_dang_gui_va_chu_hang_thoi_vu():
    k = KhoTep()
    pv = PhamVi(k, "k")
    k.them("tai_khoan", {"ma": "ck", "vai_tro": "chu_kho", "ma_kho": "k", "ma_chu_hang": "ch-chu-kho"})
    k.them("mat_hang", {"ma_kho": "k", "ma": "m-ck", "ma_chu_hang": "ch-chu-kho"})                   # hàng của chủ kho: không tính
    for i in range(5):
        k.them("mat_hang", {"ma_kho": "k", "ma": f"m{i}", "ma_chu_hang": f"ch{i}"})
    co_ban = _khach("co_ban")
    assert gdv.chu_hang_dang_gui(pv) == {f"ch{i}" for i in range(5)}
    with pytest.raises(gdv.LoiGoi, match="tối đa 5 chủ hàng"):
        gdv.kiem_them_mat_hang(pv, co_ban, HN, {"ma_chu_hang": "ch-moi"})
    gdv.kiem_them_mat_hang(pv, co_ban, HN, {"ma_chu_hang": "ch1"})                                # chủ hàng đang gửi: thêm hàng được
    gdv.kiem_them_mat_hang(pv, co_ban, HN, {"ma_chu_hang": "ch-chu-kho"})
    gdv.kiem_them_mat_hang(pv, co_ban, HN, {"ma_chu_hang": "ch-moi"}, ma="m0")                    # chuyển mặt hàng duy nhất của ch0
    gdv.kiem_them_mat_hang(pv, _khach("nang_cao"), HN, {"ma_chu_hang": "ch-moi"})
    k.xoa("mat_hang", ma_kho="k", ma="m4")                                                        # chủ hàng thời vụ rút hết hàng
    gdv.kiem_them_mat_hang(pv, co_ban, HN, {"ma_chu_hang": "ch-moi"})


def test_luot_ai_theo_thang():
    k = KhoTep()
    thu = {"ma_kho": "k", "goi": "dung_thu", "ngay_het_han": "2027-01-01"}
    for _ in range(100):
        gdv.tieu_luot_ai(k, thu, HN)
    l = gdv.luot_ai(k, thu, HN)
    assert (l["da_dung"], l["gioi_han"], l["con"]) == (100, 100, 0)
    assert l["token_gioi_han"] == gdv.GOI["dung_thu"]["token_ai"] and l["token_da_dung"] == 0
    with pytest.raises(gdv.LoiGoi, match="hết 100 lượt"):
        gdv.tieu_luot_ai(k, thu, HN)
    assert gdv.luot_ai(k, thu, pd.Timestamp("2026-12-01"))["da_dung"] == 0                        # sang tháng có lại
    with pytest.raises(gdv.LoiGoi):
        gdv.tieu_luot_ai(k, dict(thu, goi="co_ban"), pd.Timestamp("2026-12-01"))                  # gói Cơ bản không có lượt AI
    dn = dict(thu, goi="doanh_nghiep")
    gdv.tieu_luot_ai(k, dn, pd.Timestamp("2026-12-01"))
    assert gdv.luot_ai(k, dn, pd.Timestamp("2026-12-01"))["con"] is None


def test_bao_cao_tong_va_du_lieu_admin_tren_du_lieu_mau():
    k = KhoTep()
    du_lieu_mau.nap(k, HN)
    bc = gdv.bao_cao_tong(k, HN)
    t, g = bc["thu_nhap"], bc["gia_han"]
    assert t["mrr"] == 449_000 + 199_000 and t["arr"] == 12 * t["mrr"] and t["so_khach_tra_phi"] == 2
    assert t["thang_nay"] == 2_694_000 + 199_000 and t["cho_xac_nhan"] == 1_347_000               # yêu cầu chờ không cộng vào đã thu
    assert len(t["theo_thang"]) == 12 and t["theo_thang"][-1]["thang"] == "2026-11"
    assert t["tong"] == sum(x["so_tien"] for x in t["theo_thang"])
    assert g["so_lan"] == {"mua_moi": 2, "gia_han": 3, "doi_goi": 0}
    assert g["ty_le_chuyen_doi"] == pytest.approx(2 / 3) and g["sap_het"] == 1 and g["het_han_30"] == 1
    assert bc["ai"]["tong_luot_thang"] == 37 and bc["ai"]["tong_token_thang"] == 212_000
    assert bc["ai"]["chi_phi_uoc_tinh"] == round(212_000 * gdv.CHI_PHI_TRIEU_TOKEN / 1_000_000)   # tiền tính theo token thật
    d = gdv.du_lieu_khach(k, HN)
    bt = next(r for r in d["kho"] if r["ma_kho"] == "kho-ben-thanh")
    assert bt["so_chu_hang"] == 2 and bt["so_tk_chu_hang"] == 2 and bt["so_mat_hang"] == 6 and bt["ngay_ghi_30"] == 30
    assert bt["da_tra"] == 449_000 + 1_347_000 + 2_694_000 and bt["luot_ai"] == 37
    ch = {r["ma"]: r for r in d["chu_hang"]}
    assert ch["ch-lan"]["la_chu_kho"] and not ch["ch-tu"]["dang_gui"] and ch["ch-hung"]["co_tai_khoan"]
    assert ch["ch-hung"]["so_mat_hang"] == 2 and ch["ch-sau"]["ghi_cuoi"] is None
    rieng_tu = {"doanh_so", "gia_von", "gia_ban", "gia_tri_ton", "chuoi", "so_luong"}
    assert not any(rieng_tu & set(r) for r in d["kho"] + d["chu_hang"])                       # chỉ đếm, không có số liệu kinh doanh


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
    assert yc["so_tien"] == 4_490_000 and yc["noi_dung_ck"] == f"SS {yc['ma']}" and yc["trang_thai"] == "cho_xac_nhan"
    ds = c.get("/api/goi-cua-toi", headers=minh).json()["yeu_cau"]
    assert {y["ma"]: y["trang_thai"] for y in ds}[cu["ma"]] == "huy"                              # mỗi lúc một yêu cầu chờ

    assert c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=minh).status_code == 403
    cho = c.get("/api/quan-tri/thanh-toan", headers=qt).json()["yeu_cau"]
    assert [y["ma"] for y in cho if y["trang_thai"] == "cho_xac_nhan"] == [yc["ma"]] and cho[0]["ten_khach"] == "Sạp hoa"
    moi = c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=qt).json()["ngay_het_han"]
    assert yc["han_du_kien"] == moi == "2027-11-28"       # đổi gói: 9 ngày Cơ bản còn lại quy theo giá thành 4 ngày Nâng cao, rồi + 12 tháng
    toi = c.get("/api/toi", headers=minh).json()
    assert toi["goi"]["ma"] == "nang_cao" and "ai" in toi["goi"]["tinh_nang"]
    assert c.post(f"/api/quan-tri/thanh-toan/{yc['ma']}/xac-nhan", headers=qt).status_code == 400  # không xác nhận hai lần
    tk = c.get("/api/quan-tri/khach", headers=qt).json()["thong_ke"]
    assert tk["da_thu_thang_nay"] == 4_490_000 and tk["yeu_cau_cho"] == 0
    assert ung_dung._kho.tim_mot("yeu_cau_thanh_toan", ma=yc["ma"])["loai"] == "doi_goi"          # Cơ bản → Nâng cao
    bc = c.get("/api/quan-tri/tong-quan", headers=qt).json()
    assert bc["thu_nhap"]["thang_nay"] == 4_490_000
    assert bc["thu_nhap"]["mrr"] == round(4_490_000 / 12)                                         # trả năm: quy về mỗi tháng
    assert c.get("/api/quan-tri/tong-quan", headers=minh).status_code == 403
    assert c.get("/api/quan-tri/du-lieu", headers=minh).status_code == 403
    assert sorted(r["ma_kho"] for r in c.get("/api/quan-tri/du-lieu", headers=qt).json()["kho"]) == ["kho-hoa", "kho-sau"]


def test_het_luot_ai_thi_dung_cau_mau(c, monkeypatch):
    qt, minh = vao(c, "qt-van-hanh"), vao(c, "ck-minh")
    c.post("/api/quan-tri/khach/kho-hoa/gia-han", headers=qt, json={"so_thang": 1, "goi": "nang_cao"})
    monkeypatch.setattr(ung_dung.gt, "trang_thai", lambda: (True, "gpt-4o-mini"))
    ung_dung._kho.them("luot_ai", {"ma_kho": "kho-hoa", "thang": "2026-11", "so_luot": 300})
    r = c.post("/api/ai/chat", headers=minh, json={"cau_hoi": "hôm nay làm gì"}).json()
    assert r["san_sang"] is False and "hết 300 lượt" in r["loi"]
    bt = c.get("/api/ban-tin", headers=minh).json()
    assert bt["nguon"] == "mau" and "hết 300 lượt" in bt["loi"]
    tep = base64.b64encode("ngay,mat_hang,so_luong_ban\n2026-11-01,Hoa hồng,3\n".encode()).decode()
    assert c.post("/api/nhap-file/ai-sap-xep", headers=minh, json={"ten_file": "a.csv", "noi_dung_b64": tep}).status_code == 403
    l = c.get("/api/toi", headers=minh).json()["goi"]["luot_ai"]
    assert (l["da_dung"], l["gioi_han"], l["con"]) == (300, 300, 0)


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


def test_doi_goi_giua_ky_quy_doi_theo_gia_va_chan_ha_goi_khi_vuot_gioi_han():
    """Cùng gói: nối tiếp ngày hết hạn. Đổi gói: ngày còn lại quy theo giá (lên gói đắt thì ngắn lại, xuống gói rẻ thì dài ra),
    nên không ai được lợi hay mất tiền vì thứ tự mua. Hạ gói khi đang vượt giới hạn của gói mới bị chặn ngay lúc tạo yêu cầu."""
    co_ban, nang_cao = _khach("co_ban", "2026-12-24"), _khach("nang_cao", "2026-12-24")          # còn 30 ngày
    assert gdv.han_moi(co_ban, "co_ban", 1, HN) == "2027-01-24"
    assert gdv.han_moi(co_ban, "nang_cao", 1, HN) == "2027-01-07"                                # 30 × 199 ÷ 449 = 13 ngày, + 1 tháng
    assert gdv.han_moi(nang_cao, "co_ban", 1, HN) == "2027-02-28"                                # 30 × 449 ÷ 199 = 68 ngày (tới 31/01), + 1 tháng
    assert gdv.han_moi(_khach("co_ban", "2026-11-01"), "nang_cao", 1, HN) == "2026-12-24"        # đã hết hạn: từ hôm nay
    assert gdv.han_moi(_khach("dung_thu", "2026-12-20"), "co_ban", 3, HN) == "2027-02-24"        # dùng thử: từ hôm nay

    k = KhoTep()
    k.them("khach", dict(nang_cao, ma_kho="k"))
    pv = PhamVi(k, "k")
    for i in range(151):
        k.them("mat_hang", {"ma_kho": "k", "ma": f"m{i}", "ma_chu_hang": "c0"})
    with pytest.raises(dv.LoiNhap, match="đang có 151 mặt hàng"):
        gdv.tao_yeu_cau(pv, "co_ban", 1, HN)
    assert gdv.tao_yeu_cau(pv, "nang_cao", 1, HN)["han_du_kien"] == "2027-01-24"
    k.xoa("mat_hang", ma="m150")
    for i in range(6):                                                                           # 6 chủ hàng đang gửi > 5 của Cơ bản
        k.them("chu_hang", {"ma_kho": "k", "ma": f"c{i}", "ten": f"Sạp {i}"})
        k.sua("mat_hang", {"ma": f"m{i}"}, {"ma_chu_hang": f"c{i}"})
    with pytest.raises(dv.LoiNhap, match="chủ hàng gửi hàng"):
        gdv.tao_yeu_cau(pv, "co_ban", 1, HN)
