# -*- coding: utf-8 -*-
"""Luật nhập mặt hàng (V1.4): lỗi chặn kèm tên ô, cảnh báo phải xác nhận, đổi tên trùng, cùng một luật cho form, file Excel và thẻ AI."""
import base64
import io
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from may_chu import cong_cu_ai, dich_vu as dv, du_lieu_mau, nhap_file as nf, ung_dung
from may_chu.kho_du_lieu import KhoTep, PhamVi

HN = "2026-11-24"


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


@pytest.fixture()
def lan(c):
    return {"Authorization": "Bearer " + c.post("/api/dang-nhap", json={"dinh_danh": "lan@smartstock.demo", "mat_khau": "demo1234"}).json()["token"]}


def _goc(c, lan, **them):
    dm = c.get("/api/danh-muc", headers=lan).json()
    return dict({"ten": "Bánh dừa nướng (gói)", "ma_chu_hang": "ch-hung", "ma_ncc": dm["nha_cung_cap"][0]["ma"], "gia_von": 12000,
                 "gia_ban": 18000, "han_dung_ngay": 120}, **them)


@pytest.mark.parametrize("sua, truong, chu", [
    ({"ten": "a"}, "ten", "từ 2 đến 80 ký tự"),
    ({"ten": "x" * 81}, "ten", "từ 2 đến 80 ký tự"),
    ({"ten": "12345"}, "ten", "cần có chữ"),
    ({"ten": "=HYPERLINK(1)"}, "ten", "= + @"),
    ({"don_vi": "123"}, "don_vi", "cần có chữ"),
    ({"gia_von": 0}, "gia_von", "từ 1 đến 100.000.000"),
    ({"gia_von": 5e8}, "gia_von", "từ 1 đến 100.000.000"),
    ({"gia_von": "abc"}, "gia_von", "con số"),
    ({"gia_ban": -1}, "gia_ban", "từ 0 đến"),
    ({"han_dung_ngay": 1.5}, "han_dung_ngay", "số nguyên"),
    ({"quy_cach": 0}, "quy_cach", "từ 1 đến 10.000"),
    ({"uoc_luong": [0, 0, 0]}, "uoc_luong", "lớn hơn 0"),
    ({"uoc_luong": [5, 2, 9]}, "uoc_luong", "theo thứ tự"),
    ({"ngan_sach": 10000, "quy_cach": 6}, "ngan_sach", "chưa đủ mua 1 kiện"),
    ({"chi_phi_dat_hang": 6e7}, "chi_phi_dat_hang", "50.000.000"),
    ({"ma_vach": "ab"}, "ma_vach", "không hợp lệ"),
    ({"ma_chu_hang": "khong-co"}, "ma_chu_hang", "chủ hàng"),
])
def test_loi_chan_kem_ten_o(c, lan, sua, truong, chu):
    r = c.post("/api/mat-hang", headers=lan, json=_goc(c, lan, **sua))
    d = r.json()
    assert r.status_code == 400 and d["truong"] == truong and chu in d["loi"] and not d.get("can_xac_nhan")


@pytest.mark.parametrize("sua, truong", [
    ({"gia_ban": 9000}, "gia_ban"),                              # thấp hơn giá vốn: bán lỗ
    ({"gia_ban": 0}, "gia_ban"),                                 # chưa có giá bán
    ({"gia_ban": 180000}, "gia_ban"),                            # gấp 15 lần giá vốn: gõ thừa số 0?
    ({"gia_von": 120, "gia_ban": 180}, "gia_von"),               # giá vốn dưới 500 đ
    ({"don_vi": "thùng", "quy_cach": 24}, "don_vi"),             # đơn vị là thùng mà quy cách 24
    ({"han_dung_ngay": 1}, "han_dung_ngay"),                     # hạn dùng không dài hơn số ngày hàng về
    ({"quy_cach": 500, "uoc_luong": [1, 2, 3]}, "quy_cach"),     # 1 kiện bán không hết trước hạn
    ({"uoc_luong": [1, 2, 40]}, "uoc_luong"),                    # nhiều nhất gấp 20 lần thường
    ({"ma_vach": "8936100000014"}, "ma_vach"),                   # EAN-13 sai số kiểm tra
    ({"ten": "Bánh pía (hộp lớn)"}, "ten"),                      # gần giống 'Bánh pía (hộp)' đã có
])
def test_canh_bao_phai_xac_nhan_moi_luu(c, lan, sua, truong):
    than = _goc(c, lan, **sua)
    r = c.post("/api/mat-hang", headers=lan, json=than)
    d = r.json()
    assert r.status_code == 400 and d["can_xac_nhan"] and truong in [x["truong"] for x in d["canh_bao"]]
    assert not any(m["ten"] == than["ten"] for m in c.get("/api/danh-muc", headers=lan).json()["mat_hang"])   # chưa ghi gì
    assert c.post("/api/mat-hang", headers=lan, json=dict(than, xac_nhan_canh_bao=True)).status_code == 200


def test_sua_chi_hoi_diem_dinh_toi_o_vua_doi_va_chan_doi_ten_trung(c, lan):
    ma = c.post("/api/mat-hang", headers=lan, json=_goc(c, lan, gia_ban=9000, xac_nhan_canh_bao=True)).json()["ma"]
    assert c.put(f"/api/mat-hang/{ma}", headers=lan, json={"quy_cach": 2}).status_code == 200      # bán lỗ đã chấp nhận: không hỏi lại
    r = c.put(f"/api/mat-hang/{ma}", headers=lan, json={"gia_ban": 8000})
    assert r.status_code == 400 and r.json()["can_xac_nhan"]                                       # đổi giá bán: hỏi lại
    r = c.put(f"/api/mat-hang/{ma}", headers=lan, json={"ten": "  Bánh   pía (hộp) "})
    assert r.status_code == 400 and r.json()["truong"] == "ten" and "Đã có mặt hàng tên" in r.json()["loi"]
    dm = c.get("/api/danh-muc", headers=lan).json()
    assert dm["luat_mat_hang"]["gia_von"]["cao"] == dv.GIA_TOI_DA and dm["luat_mat_hang"]["quy_cach"]["giai_thich"]
    assert dm["loi_luat"] == {}                                                                    # dữ liệu mẫu đều hợp lệ


def test_mat_hang_cu_vi_pham_luat_moi_co_nhan_can_sua(c, lan):
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    m = p.tim("mat_hang")[0]
    p.sua("mat_hang", {"ma": m["ma"]}, {"ten": "1"})                                               # dữ liệu cũ, trước khi siết luật
    assert "Tên mặt hàng" in c.get("/api/danh-muc", headers=lan).json()["loi_luat"][m["ma"]]


def _xlsx(dong_mh):
    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet("Mặt hàng")
    ws.append([n for _, n, *_ in nf.COT["mat_hang"]])
    for d in dong_mh:
        ws.append(d)
    f = io.BytesIO()
    wb.save(f)
    return {"ten_file": "mh.xlsx", "noi_dung_b64": base64.b64encode(f.getvalue()).decode()}


def test_nhap_file_loi_dung_o_va_canh_bao_khong_chan(c, lan):
    dong_loi = ["Kẹo gừng", None, "Sạp anh Hùng", "Chợ đầu mối Bình Tây", "gói", 5000, 8000, 100, 0]          # quy cách 0
    dong_canh = ["Kẹo me cay", None, "Sạp anh Hùng", "Chợ đầu mối Bình Tây", "gói", 9000, 7000, 100, 1]      # bán lỗ
    x = c.post("/api/nhap-file/xem-truoc", headers=lan, json=_xlsx([dong_loi, dong_canh])).json()
    assert [(l["dong"], l["cot"]) for l in x["loi"]] == [(2, "I")]                                 # cột Quy cách, không phải cột Tên
    assert any(cb.startswith("Dòng 3 sheet Mặt hàng (cột G)") and "lỗ" in cb for cb in x["canh_bao"])
    kq = c.post("/api/nhap-file/nhap", headers=lan, json=_xlsx([dong_canh])).json()                # cảnh báo không chặn nhập file
    assert kq["mat_hang_moi"] == ["Kẹo me cay"]


def test_file_mau_co_bang_dieu_kien_va_chu_thich_cot(c, lan):
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    hd = [r for r in wb["Hướng dẫn"].iter_rows(values_only=True) if r[0]]
    assert ("Giá vốn (đ) *", "có", "Số từ 1 đến 100.000.000.") == hd[[r[0] for r in hd].index("Giá vốn (đ) *")][:3]
    assert "1 kiện" in wb["Mặt hàng"].cell(1, 9).comment.text


def test_the_ai_hien_canh_bao_va_xac_nhan_luon(c):
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    cc = cong_cu_ai.CongCuKho(p, pd.Timestamp(HN))
    the = cc.de_xuat_them_mat_hang("Kẹo me cay", "Sạp anh Hùng", "Chợ đầu mối Bình Tây", 9000, gia_ban=7000)["de_xuat"]
    assert any("lỗ" in x for x in the["canh_bao"]) and the["goi"]["than"]["xac_nhan_canh_bao"] is True
    with pytest.raises(dv.LoiNhap):
        cc.de_xuat_them_mat_hang("=1+1", "Sạp anh Hùng", "Chợ đầu mối Bình Tây", 9000)          # lỗi chặn: không tạo thẻ
