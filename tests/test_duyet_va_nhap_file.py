# -*- coding: utf-8 -*-
"""V1.3: chủ sạp duyệt đề xuất nhập hàng của mình; file Excel mẫu nhiều sheet, xem trước rồi mới nhập; mã vạch."""
import base64
import io
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from may_chu import du_lieu_mau, ung_dung
from may_chu.kho_du_lieu import KhoTep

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


def vao(c, dd):
    return {"Authorization": "Bearer " + c.post("/api/dang-nhap", json={"dinh_danh": dd, "mat_khau": "demo1234"}).json()["token"]}


def _nhap(c, h):
    return [d for d in c.get("/api/don-hang", headers=h).json() if d["trang_thai"] == "nhap"]


def test_chu_sap_duyet_hang_cua_minh_kho_chi_dat_dong_da_dong_y(c):
    lan, hung, mai = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo"), vao(c, "mai@smartstock.demo")
    assert c.post("/api/don-hang/tao-nhap", headers=lan).status_code == 200
    don = _nhap(c, lan)[0]
    cua_hung = next(x for x in don["dong"] if x["ma_chu_hang"] == "ch-hung")
    cua_kho = next(x for x in don["dong"] if x["ma_chu_hang"] == "ch-lan")
    assert cua_hung["duyet"] == "chua_gui" and cua_kho["duyet"] == "kho" and cua_hung["co_tai_khoan"]
    assert c.get("/api/de-xuat-dat", headers=hung).json() == []                         # kho chưa gửi thì chủ sạp chưa thấy

    cho_gui = [x for x in don["dong"] if x["duyet"] == "chua_gui"]                      # gồm cả dòng "mua kèm" của chủ sạp khác
    r = c.post("/api/don-hang/gui-duyet", headers=lan, json={}).json()
    assert r["so_dong"] == len(cho_gui) and r["so_chu_hang"] == len({x["ma_chu_hang"] for x in cho_gui}) and r["chua_co_tai_khoan"] == []
    assert c.post("/api/don-hang/gui-duyet", headers=lan, json={}).status_code == 400       # không còn gì để gửi
    assert c.post("/api/don-hang/gui-duyet", headers=lan, json={"nhac": True}).json()["so_dong"] == len(cho_gui)
    r = c.get("/api/thong-bao", headers=hung)
    chuong = r.json()["thong_bao"]
    tb = next(t for t in chuong if "chờ bạn duyệt" in t["tieu_de"])
    assert tb["lien_ket"] == "#/hang-cua-toi"                                           # bấm chuông mở đúng chỗ có nút duyệt
    assert len(r.headers["X-SmartStock-Ban"]) == 12                                      # tab giao diện cũ biết để mời tải lại
    r = c.put(f"/api/don-hang/{don['ma']}", headers=lan, json={"so_luong": {cua_hung["ma_mat_hang"]: 1}})
    assert r.status_code == 400 and "chủ sạp" in r.json()["loi"]                          # đã gửi: kho không sửa số

    dx = c.get("/api/de-xuat-dat", headers=hung).json()
    assert [x["ma_mat_hang"] for x in dx] == [cua_hung["ma_mat_hang"]] and dx[0]["duyet"] == "cho_duyet"
    assert all(x["ma_chu_hang"] == "ch-mai" for x in c.get("/api/de-xuat-dat", headers=mai).json())   # chị Mai không thấy hàng anh Hùng
    tra = {"ma_don": don["ma"], "ma_mat_hang": cua_hung["ma_mat_hang"], "quyet_dinh": "dong_y", "so_luong": 100}
    assert c.post("/api/de-xuat-dat/tra-loi", headers=mai, json=tra).status_code == 400    # không duyệt hộ người khác
    assert c.post("/api/de-xuat-dat/tra-loi", headers=lan, json=tra).status_code == 403    # kho dùng "ghi thay", không dùng cổng này

    # chủ sạp đổi ý được: không đặt → đồng ý với số đã sửa
    assert c.post("/api/de-xuat-dat/tra-loi", headers=hung, json=dict(tra, quyet_dinh="khong_dat", ly_do="còn ở sạp")).json()["duyet"] == "khong_dat"
    x = c.post("/api/de-xuat-dat/tra-loi", headers=hung, json=tra).json()
    assert x["duyet"] == "dong_y" and x["so_luong"] == 100 and x["so_luong_de_xuat"] == cua_hung["so_luong_de_xuat"]
    assert any("đã trả lời đề xuất" in t["tieu_de"] for t in c.get("/api/thong-bao", headers=lan).json()["thong_bao"])

    # gộp lại đơn nháp không làm mất quyết định của chủ sạp
    c.post("/api/don-hang/tao-nhap", headers=lan)
    giu = next(x for d in _nhap(c, lan) for x in d["dong"] if x["ma_mat_hang"] == cua_hung["ma_mat_hang"])
    assert giu["duyet"] == "dong_y" and giu["so_luong"] == 100

    don = next(d for d in _nhap(c, lan) if any(x["ma_mat_hang"] == cua_hung["ma_mat_hang"] for x in d["dong"]))
    dat_duoc = {x["ma_mat_hang"] for x in don["dong"] if x["duyet"] in ("kho", "dong_y")}   # dòng chủ sạp chưa trả lời ở lại
    dat = c.post(f"/api/don-hang/{don['ma']}/dat", headers=lan).json()
    assert dat["trang_thai"] == "da_dat" and {x["ma_mat_hang"] for x in dat["dong"]} == dat_duoc
    assert {cua_hung["ma_mat_hang"], cua_kho["ma_mat_hang"]} <= dat_duoc
    assert next(x for x in dat["dong"] if x["ma_mat_hang"] == cua_hung["ma_mat_hang"])["so_luong"] == 100
    lich = c.get(f"/api/lich-su?tu={HN}&nhom=don", headers=hung).json()["dong"]
    assert {"gui_duyet", "tra_loi_de_xuat", "dat_don"} <= {x["hanh_dong"] for x in lich}


def test_dong_chua_duyet_o_lai_dong_khong_dat_bi_bo_va_kho_ghi_thay(c):
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    c.post("/api/don-hang/tao-nhap", headers=lan)
    don = _nhap(c, lan)[0]
    cua_hung = next(x for x in don["dong"] if x["ma_chu_hang"] == "ch-hung")
    cho = [x["ma_mat_hang"] for x in don["dong"] if x["duyet"] == "chua_gui"]
    # chưa gửi: chỉ đặt hàng của kho, dòng của chủ sạp ở lại thành đơn nháp mới
    dat = c.post(f"/api/don-hang/{don['ma']}/dat", headers=lan).json()
    assert dat["so_dong_cho"] == len(cho) and all(x["ma_chu_hang"] == "ch-lan" for x in dat["dong"])
    con = _nhap(c, lan)
    assert len(con) == 1 and sorted(x["ma_mat_hang"] for x in con[0]["dong"]) == sorted(cho)
    r = c.post(f"/api/don-hang/{con[0]['ma']}/dat", headers=lan)
    assert r.status_code == 400 and "chủ sạp đồng ý" in r.json()["loi"]                  # không còn dòng nào đặt được

    assert c.post(f"/api/don-hang/{con[0]['ma']}/ghi-thay", headers=lan,
                  json={"ma_mat_hang": cua_hung["ma_mat_hang"], "quyet_dinh": "dong_y"}).status_code == 400      # chưa gửi duyệt
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    x = c.post(f"/api/don-hang/{con[0]['ma']}/ghi-thay", headers=lan,
               json={"ma_mat_hang": cua_hung["ma_mat_hang"], "quyet_dinh": "khong_dat", "ly_do": "anh Hùng báo qua điện thoại"}).json()
    assert x["duyet"] == "khong_dat" and x["ghi_thay"]
    assert c.get("/api/de-xuat-dat", headers=hung).json()[0]["ghi_thay"]                 # chủ sạp thấy kho đã ghi thay
    assert any("ghi ý của bạn" in t["tieu_de"] for t in c.get("/api/thong-bao", headers=hung).json()["thong_bao"])
    r = c.post(f"/api/don-hang/{con[0]['ma']}/dat", headers=lan)
    assert r.status_code == 400                                                            # dòng duy nhất bị từ chối: không có gì để đặt


def _gui_file(c, h, duong, wb, ten="mau.xlsx", **them):
    f = io.BytesIO()
    wb.save(f)
    return c.post(duong, headers=h, json={"ten_file": ten, "noi_dung_b64": base64.b64encode(f.getvalue()).decode(), **them})


def test_file_mau_nhieu_sheet_xem_truoc_roi_moi_nhap(c):
    lan = vao(c, "lan@smartstock.demo")
    r = c.get("/api/nhap-file/mau", headers=lan)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert c.get("/api/nhap-file/mau", headers=vao(c, "hung@smartstock.demo")).status_code == 403
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames[:4] == ["Hướng dẫn", "Doanh số", "Mặt hàng", "Tồn kho"] and wb["Danh sách"].sheet_state == "hidden"
    mh = wb["Mặt hàng"]
    so_mh = len(c.get("/api/danh-muc", headers=lan).json()["mat_hang"])
    assert mh.max_row >= so_mh + 1 and mh.cell(2, 1).value                                 # điền sẵn hàng đang có

    # Dòng mới viết thẳng vào dòng 2 (đúng như người dùng điền trong Excel)
    ds, tk = wb["Doanh số"], wb["Tồn kho"]
    ds["A2"], ds["B2"], ds["C2"], ds["D2"] = "23/11/2026", "Sạp chị Mai", "Mứt Tết (hộp)", "abc"
    ds["A3"], ds["C3"], ds["D3"] = "23/11/2026", "Kẹo gừng mới", 5
    hang_moi = mh.max_row + 1
    for j, v in enumerate(["Kẹo gừng mới", 8930000000017, "Sạp chị Mai", "Chợ đầu mối Bình Tây", "gói", 15000, 22000, 120, 10, 2, 4, 8], 1):
        mh.cell(hang_moi, j).value = v
    mh.cell(2, 6).value = 99999                                                             # sửa giá vốn hàng đầu tiên
    tk["B2"], tk["C2"], tk["D2"] = "Kẹo gừng mới", 30, "01/03/2027"
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert not x["co_the_nhap"] and x["loi"][0] == {"sheet": "Doanh số", "dong": 2, "cot": "D", "noi_dung": "Số lượng 'abc' không phải con số."}
    r = _gui_file(c, lan, "/api/nhap-file/nhap", wb)
    assert r.status_code == 400 and "dòng 2" in r.json()["loi"]                             # còn lỗi: không ghi gì
    assert not any(m["ten"] == "Kẹo gừng mới" for m in c.get("/api/danh-muc", headers=lan).json()["mat_hang"])

    ds["D2"] = 7
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert x["co_the_nhap"] and [m["ten"] for m in x["mat_hang_moi"]] == ["Kẹo gừng mới"] and x["mat_hang_moi"][0]["ma_vach"] == "8930000000017"
    assert x["mat_hang_sua"][0]["thay_doi"][0]["truong"] == "Giá vốn" and x["mat_hang_sua"][0]["thay_doi"][0]["moi"] == 99999
    mut = next(b for b in x["doanh_so"] if b["ten"] == "Mứt Tết (hộp)")
    assert mut["so_ngay"] == 1 and mut["ghi_de"] == 1                                       # ngày 23/11 đã có số trong sổ mẫu
    assert x["ton_kho"] == [{"ten": "Kẹo gừng mới", "cu": 0.0, "moi": 30.0, "so_lo": 1}]
    kq = _gui_file(c, lan, "/api/nhap-file/nhap", wb).json()
    assert kq["mat_hang_moi"] == ["Kẹo gừng mới"] and kq["so_mat_hang_sua"] == 1 and kq["so_lo"] == 1
    moi = next(m for m in c.get("/api/danh-muc", headers=lan).json()["mat_hang"] if m["ten"] == "Kẹo gừng mới")
    assert moi["ma_chu_hang"] == "ch-mai" and moi["ma_vach"] == "8930000000017" and moi["uoc_luong"] == [2, 4, 8]
    assert c.get("/api/ma-vach/8930000000017", headers=vao(c, "mai@smartstock.demo")).json()["mat_hang"][0]["ma"] == moi["ma"]
    assert c.get("/api/ma-vach/8930000000017", headers=vao(c, "hung@smartstock.demo")).json()["mat_hang"] == []   # hàng chị Mai
    lo = [b for b in c.get("/api/lo-hang", headers=lan).json() if b["ma_mat_hang"] == moi["ma"]]
    assert [(b["so_luong"], b["han_su_dung"]) for b in lo] == [(30.0, "2027-03-01")]
    assert any(x["hanh_dong"] == "tai_file" for x in c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"])


def test_file_mau_bao_loi_dung_vi_tri(c):
    lan = vao(c, "lan@smartstock.demo")
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    ds = wb["Doanh số"]
    ds["A2"], ds["C2"], ds["D2"] = "32/13/2026", "Mứt Tết (hộp)", 3
    ds["A3"], ds["C3"], ds["D3"] = "20/11/2026", "Hàng lạ", 3
    ds["A4"], ds["B4"], ds["C4"], ds["D4"] = "20/11/2026", "Sạp anh Hùng", "Mứt Tết (hộp)", 3
    ds["A5"], ds["C5"], ds["D5"] = "01/01/2030", "Mứt Tết (hộp)", 3
    loi = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()["loi"]
    vt = {(x["dong"], x["cot"]) for x in loi}
    assert {(2, "A"), (3, "C"), (4, "B"), (5, "A")} <= vt
    assert any("chưa tới" in x["noi_dung"] for x in loi) and any("chị Mai" in x["noi_dung"] or "Sạp chị Mai" in x["noi_dung"] for x in loi)
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))          # sheet Tồn kho: gõ nhầm năm, gõ thừa số 0
    tk = wb["Tồn kho"]
    tk["B2"], tk["C2"], tk["D2"] = "Mứt Tết (hộp)", 5, "20/12/2046"
    tk["B3"], tk["C3"], tk["E3"] = "Mứt Tết (hộp)", 5, "05/12/2026"
    tk["B4"], tk["C4"] = "Mứt Tết (hộp)", 50_000_000
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert not x["co_the_nhap"] and {(e["dong"], e["cot"]) for e in x["loi"]} == {(2, "D"), (3, "E"), (4, "C")}
    assert "xa hơn 10 năm" in x["loi"][0]["noi_dung"] and "thừa số 0" in x["loi"][2]["noi_dung"]
    trong = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    assert "không có gì khác" in _gui_file(c, lan, "/api/nhap-file/xem-truoc", trong).json()["loi"][0]["noi_dung"]


def test_kho_tra_loi_yeu_cau_cua_chu_sap(c):
    lan, hung, mai = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo"), vao(c, "mai@smartstock.demo")
    ds = c.get("/api/yeu-cau", headers=lan).json()
    mau = next(x for x in ds if x["ten_chu_hang"] == "Sạp chị Mai")                      # yêu cầu mẫu chỉ có trong nhật ký đã được chuyển
    assert mau["trang_thai"] == "cho_xu_ly" and mau["so_luong"] == 20

    pia = next(m for m in c.get("/api/tong-quan", headers=hung).json()["mat_hang"] if m["ten"].startswith("Bánh pía"))
    r = c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": pia["ma"], "so_luong": 155, "noi_dung": "khách sỉ"}).json()
    tb = next(t for t in c.get("/api/thong-bao", headers=lan).json()["thong_bao"] if "Sạp anh Hùng" in t["tieu_de"])
    assert tb["lien_ket"] == "#/kho"                                                      # bấm chuông mở chỗ có nút trả lời
    assert [x["ma"] for x in c.get("/api/yeu-cau", headers=hung).json()] == [r["ma"]]      # anh Hùng chỉ thấy yêu cầu của mình
    assert c.post(f"/api/yeu-cau/{r['ma']}/nhan", headers=hung, json={}).status_code == 403

    x = c.post(f"/api/yeu-cau/{r['ma']}/nhan", headers=lan, json={"so_luong": 150, "tra_loi": "đặt chuyến sáng mai"}).json()
    assert x["trang_thai"] == "da_nhan" and x["so_luong_nhan"] == 150 and x["vao_don_nhap"]
    dong = next(y for d in _nhap(c, lan) for y in d["dong"] if y["ma_mat_hang"] == pia["ma"])
    assert dong["duyet"] == "dong_y" and dong["so_luong"] == 150 and dong["ma_yeu_cau"] == r["ma"]   # vào đơn nháp, đặt được ngay
    assert c.post(f"/api/yeu-cau/{r['ma']}/nhan", headers=lan, json={}).status_code == 400          # không trả lời hai lần
    cua_hung = c.get("/api/yeu-cau", headers=hung).json()[0]
    assert cua_hung["ten_trang_thai"] == "Kho đã nhận đặt" and cua_hung["tra_loi"] == "đặt chuyến sáng mai"
    assert any("đã trả lời yêu cầu" in t["tieu_de"] for t in c.get("/api/thong-bao", headers=hung).json()["thong_bao"])

    k = c.post(f"/api/yeu-cau/{mau['ma']}/tra-loi", headers=lan, json={"trang_thai": "tu_choi", "tra_loi": "kho hết chỗ"}).json()
    assert k["trang_thai"] == "tu_choi"
    assert c.get("/api/yeu-cau", headers=mai).json()[0]["tra_loi"] == "kho hết chỗ"
    s = c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "sai_ton", "ma_mat_hang": pia["ma"], "noi_dung": "sổ ghi 40, thực tế 38"}).json()
    assert c.post(f"/api/yeu-cau/{s['ma']}/nhan", headers=lan, json={}).status_code == 400          # không phải yêu cầu nhập thêm
    assert c.post(f"/api/yeu-cau/{s['ma']}/tra-loi", headers=lan, json={"trang_thai": "da_xu_ly"}).json()["trang_thai"] == "da_xu_ly"
    assert {"xu_ly_yeu_cau"} <= {x["hanh_dong"] for x in c.get(f"/api/lich-su?tu={HN}&nhom=yeu_cau", headers=hung).json()["dong"]}


def test_viec_xu_ly_theo_nguyen_nhan_canh_bao(c):
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    tq = {m["ten"]: m for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"]}
    keo = tq["Kẹo lạc / kẹo mè xửng"]
    assert keo["mau"] == "do" and [v["ma"] for v in keo["viec_xu_ly"]] == ["dem_lai", "dat_ngay"]
    x = c.post("/api/don-hang/them-dong", headers=lan, json={"ma_mat_hang": keo["ma"]}).json()
    assert x["duyet"] == "chua_gui" and x["so_luong"] == keo["so_luong_dat"]               # hàng của anh Hùng: chờ gửi duyệt
    assert c.post("/api/don-hang/them-dong", headers=lan, json={"ma_mat_hang": keo["ma"]}).status_code == 400
    keo = next(m for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"] if m["ma"] == keo["ma"])
    assert "gui_duyet" in [v["ma"] for v in keo["viec_xu_ly"]]

    pia = tq["Bánh pía (hộp)"]
    assert "bao_het_han" in [v["ma"] for v in pia["viec_xu_ly"]]
    assert c.post(f"/api/mat-hang/{pia['ma']}/bao-het-han", headers=lan, json={"loi_nhan": "giảm giá 10%"}).json()["so_lo"] >= 1
    tb = next(t for t in c.get("/api/thong-bao", headers=hung).json()["thong_bao"] if "sắp hết hạn" in t["tieu_de"])
    assert tb["lien_ket"] == f"#/mat-hang/{pia['ma']}" and "giảm giá 10%" in tb["noi_dung"]
    quy = tq["Bánh quy / bánh gạo (gói)"]
    assert c.post(f"/api/mat-hang/{quy['ma']}/bao-het-han", headers=lan, json={}).status_code == 400

    mut = tq["Mứt Tết (hộp)"]                                                               # đơn đang về tới hẹn hôm nay → nút nhận hàng
    don = next(d for d in ung_dung._kho.tim("don_hang", trang_thai="da_dat"))
    ung_dung._kho.sua("don_hang", {"ma": don["ma"]}, {"ngay_giao_du_kien": HN})
    mut = next(m for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"] if m["ma"] == mut["ma"])
    v = next(v for v in mut["viec_xu_ly"] if v["ma"] == "nhan_hang")
    assert v["ma_don"] == don["ma"] and "Mứt Tết" in v["hang"]
    assert c.get("/api/tong-quan", headers=hung).json()["mat_hang"][0]["viec_xu_ly"] is not None


def test_nhac_viec_dang_cho_o_kiem_tra_ban_tin_va_tro_ly(c):
    from may_chu import cong_cu_ai as cc, du_lieu_mau as dlm, kiem_tra as kt
    from may_chu.kho_du_lieu import PhamVi
    lan = vao(c, "lan@smartstock.demo")
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    assert all(m.get("ma_vach") for m in p.tim("mat_hang") if m["ten"] in dlm.MA_VACH_MAU)            # mã vạch mẫu để thử máy quét
    keo = next(m for m in p.tim("mat_hang") if m["ten"] == "Kẹo dừa Bến Tre (gói 200g)")
    assert c.get(f"/api/ma-vach/{dlm.MA_VACH_MAU[keo['ten']]}", headers=lan).json()["mat_hang"][0]["ma"] == keo["ma"]

    dlm.vi_du_cho_duyet(ung_dung._kho, pd.Timestamp(HN))                                  # như lần chạy đầu: có đề xuất chờ anh Hùng
    dong = next(x for d in _nhap(c, lan) for x in d["dong"] if x["duyet"] == "cho_duyet")
    ung_dung._kho.sua("yeu_cau_chu_hang", {"ma_kho": "kho-ben-thanh", "trang_thai": "cho_xu_ly"}, {"ngay": "2026-11-20"})

    from may_chu import dich_vu as dv                                                    # bản tin mẫu (không gọi AI thật)
    v = cc.ban_tin_mau(dv.tong_quan(p, pd.Timestamp(HN)), dv.viec_dang_cho(p, pd.Timestamp(HN)))
    assert "yêu cầu của chủ sạp chờ bạn trả lời" in v and "đề xuất nhập hàng đang chờ chủ sạp duyệt" in v

    loai = {x["loai"] for x in kt._kho(ung_dung._kho, ung_dung._kho.tim_mot("khach", ma_kho="kho-ben-thanh"), pd.Timestamp(HN))}
    assert {"yeu_cau_cho_lau"} <= loai
    if dong.get("dat_muon_nhat") and dong["dat_muon_nhat"] <= HN:
        assert "de_xuat_qua_han" in loai

    cong = cc.CongCuKho(p, pd.Timestamp(HN))
    tq = cong.tong_quan_kho()
    assert tq["yeu_cau_chu_sap_cho_tra_loi"] >= 1 and tq["de_xuat_cho_chu_sap_duyet"] >= 1
    assert cong.yeu_cau_chu_sap()["yeu_cau"][0]["chu_sap"] == "Sạp chị Mai"
    the = cong.de_xuat_nhan_yeu_cau("chi mai", so_luong=15, loi_nhan="đặt sáng mai")["de_xuat"]
    assert the["goi"]["duong"].endswith("/nhan") and the["goi"]["than"] == {"so_luong": 15.0, "tra_loi": "đặt sáng mai"} and the["thay_doi"]
    assert c.post("/api" + the["goi"]["duong"], headers=dict(lan, **{"X-SmartStock-AI": "1"}), json=the["goi"]["than"]).json()["trang_thai"] == "da_nhan"
    assert "viec_can_lam" in next(m for m in cong.danh_sach_mat_hang()["mat_hang"] if m["mau"] == "do")


def test_bo_dong_tu_yeu_cau_thi_mo_lai_va_nho_lan_khong_dat(c):
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    pia = next(m for m in c.get("/api/tong-quan", headers=hung).json()["mat_hang"] if m["ten"].startswith("Bánh pía"))
    r = c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": pia["ma"], "so_luong": 30}).json()
    c.post(f"/api/yeu-cau/{r['ma']}/nhan", headers=lan, json={})
    don = next(d for d in _nhap(c, lan) if any(x["ma_mat_hang"] == pia["ma"] for x in d["dong"]))
    assert c.put(f"/api/don-hang/{don['ma']}", headers=lan, json={"so_luong": {pia["ma"]: 0}}).status_code == 200    # kho bỏ dòng đó
    yc = next(x for x in c.get("/api/yeu-cau", headers=hung).json() if x["ma"] == r["ma"])
    assert yc["trang_thai"] == "cho_xu_ly" and "bỏ khỏi đơn" in yc["tra_loi"]
    assert any("bỏ hàng bạn yêu cầu" in t["tieu_de"] for t in c.get("/api/thong-bao", headers=hung).json()["thong_bao"])
    c.post(f"/api/yeu-cau/{r['ma']}/nhan", headers=lan, json={})                             # nhận lại rồi huỷ cả đơn
    don = next(d for d in _nhap(c, lan) if any(x["ma_mat_hang"] == pia["ma"] for x in d["dong"]))
    c.post(f"/api/don-hang/{don['ma']}/huy", headers=lan)
    assert next(x for x in c.get("/api/yeu-cau", headers=hung).json() if x["ma"] == r["ma"])["trang_thai"] == "cho_xu_ly"

    # chủ sạp không đặt → kho đặt đơn → lần gộp sau đề xuất lại kèm lần không đặt đó
    c.post("/api/don-hang/tao-nhap", headers=lan)
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    dx = c.get("/api/de-xuat-dat", headers=hung).json()[0]
    c.post("/api/de-xuat-dat/tra-loi", headers=hung, json={"ma_don": dx["ma_don"], "ma_mat_hang": dx["ma_mat_hang"], "quyet_dinh": "khong_dat", "ly_do": "còn ở sạp"})
    c.post(f"/api/don-hang/{dx['ma_don']}/dat", headers=lan)
    c.post("/api/don-hang/tao-nhap", headers=lan)
    lai = next(x for d in _nhap(c, lan) for x in d["dong"] if x["ma_mat_hang"] == dx["ma_mat_hang"])
    assert lai["duyet"] == "chua_gui" and lai["lan_truoc_khong_dat"]["ly_do"] == "còn ở sạp"


def test_file_qua_lon_bi_tu_choi(c):
    r = c.post("/api/nhap-file/xem-truoc", headers=vao(c, "lan@smartstock.demo"), json={"ten_file": "a.csv", "noi_dung_b64": "A" * (15 * 1024 * 1024)})
    assert r.status_code == 400 and "10 MB" in r.json()["loi"]


def test_de_xuat_co_khoang_chinh_so_cho_chu_sap(c):
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    c.post("/api/don-hang/tao-nhap", headers=lan)
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    x = c.get("/api/de-xuat-dat", headers=hung).json()[0]
    m = x["muc"]
    assert m["buoc"] >= 1 and m["toi_da"] >= x["so_luong_de_xuat"] and m["toi_da"] % m["buoc"] == 0
    assert m["toi_thieu"] is not None and m["toi_thieu"] % m["buoc"] == 0 and m["tran_han_dung"] % m["buoc"] == 0
    so_moi = x["so_luong_de_xuat"] + 2 * m["buoc"]                                         # chủ sạp kéo tăng thêm 2 kiện
    r = c.post("/api/de-xuat-dat/tra-loi", headers=hung, json={"ma_don": x["ma_don"], "ma_mat_hang": x["ma_mat_hang"], "quyet_dinh": "dong_y", "so_luong": so_moi}).json()
    assert r["so_luong"] == so_moi


def test_don_nhap_ghi_duoc_ra_file_json_va_van_nhan_duoc_hang(tmp_path):
    """Lỗi thật trên Hugging Face Spaces: `dat_muon_nhat` lưu kiểu pd.Timestamp. MongoDB nhận datetime nên bản chạy ở
    máy không sao, còn kho file JSON thì `json.dump` ném TypeError — và vì cả bảng ghi lại một lượt, MỌI lệnh ghi sau đó
    (sửa đơn, nhận hàng, bản tin) đều lỗi 500 theo. Test giữ hai lớp bảo vệ: lưu chuỗi ngày, và ghi ra file được."""
    import json as _json
    from may_chu import dich_vu as dv
    from may_chu.kho_du_lieu import PhamVi

    duong = str(tmp_path / "smartstock.json")
    kho = KhoTep(duong)
    du_lieu_mau.nap(kho, pd.Timestamp(HN))
    pv, hn = PhamVi(kho, "kho-ben-thanh"), pd.Timestamp(HN)

    # "Thêm vào đơn nháp" đi qua tinh_mat_hang (kết quả THÔ, chưa qua sach()) — đây là đường sinh ra pd.Timestamp
    them = []
    for m in pv.tim("mat_hang"):
        try:
            them.append(dv.them_vao_don_nhap(pv, m["ma"], hn))
        except dv.LoiNhap:                                         # mặt hàng chưa có số gợi ý: bỏ qua
            pass
    assert them, "cần ít nhất một mặt hàng thêm được vào đơn nháp"
    don = next(d for d in pv.tim("don_hang") if d["trang_thai"] == "nhap")
    for x in don["dong"]:
        assert x["dat_muon_nhat"] is None or isinstance(x["dat_muon_nhat"], str), repr(x["dat_muon_nhat"])
    _json.dumps(kho.bang, ensure_ascii=False)                      # không được ném TypeError
    dv.tao_don_nhap(pv, hn)
    don = next(d for d in pv.tim("don_hang") if d["trang_thai"] == "nhap")
    for x in don["dong"]:
        assert x["dat_muon_nhat"] is None or isinstance(x["dat_muon_nhat"], str), repr(x["dat_muon_nhat"])
    _json.dumps(kho.bang, ensure_ascii=False)

    dv.gui_duyet(pv, hn)
    don = pv.tim_mot("don_hang", ma=don["ma"])
    for x in don["dong"]:                                          # hàng chủ sạp phải được đồng ý mới đặt được
        if x["duyet"] != "kho":
            dv.quyet_dinh_dong(pv, don["ma"], x["ma_mat_hang"], "dong_y", hn, ghi_thay=True)
    dv.dat_don(pv, don["ma"], hn)                                  # các lệnh ghi tiếp theo vẫn chạy
    dv.nhan_don(pv, don["ma"], None, hn)
    assert pv.tim_mot("don_hang", ma=don["ma"])["trang_thai"] == "da_ve"
    assert _json.load(open(duong, encoding="utf-8"))["don_hang"]   # file trên đĩa đọc lại được


def test_ten_mat_hang_viet_thieu_dau_hoac_thieu_phan_trong_ngoac_van_khop(c):
    """Sổ chợ viết 'Keo dua Ben Tre' hay 'mứt tết', danh mục ghi 'Kẹo dừa Bến Tre (gói 200g)', 'Mứt Tết (hộp)'.
    Bắt người dùng sửa tay vài nghìn dòng là vô lý: app khớp bằng tên đã bỏ dấu, bỏ phần trong ngoặc — và BÁO cho họ biết đã hiểu là hàng nào."""
    from may_chu import nhap_file as nf

    lan = vao(c, "lan@smartstock.demo")
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    ds = wb["Doanh số"]
    for i, (ten, sl) in enumerate([("Keo dua Ben Tre", 5), ("mứt tết", 3), ("Banh trung thu", 2),
                                   ("Kẹo lạc/mè xửng", 4), ("Bánh gạo", 6)], start=2):
        ds[f"A{i}"], ds[f"C{i}"], ds[f"D{i}"] = "23/11/2026", ten, sl
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert x["co_the_nhap"], x["loi"][:3]
    hieu = {c_.split("'")[1]: c_.split("'")[3] for c_ in x["canh_bao"] if "được hiểu là" in c_}
    assert hieu == {"Keo dua Ben Tre": "Kẹo dừa Bến Tre (gói 200g)", "mứt tết": "Mứt Tết (hộp)",
                    "Banh trung thu": "Bánh trung thu (cái)", "Kẹo lạc/mè xửng": "Kẹo lạc / kẹo mè xửng",
                    "Bánh gạo": "Bánh quy / bánh gạo (gói)"}, hieu      # khớp cả khi chỉ trùng MỘT vế của tên có "/"
    assert {b["ten"] for b in x["doanh_so"]} == set(hieu.values())

    ds["C2"] = "banh TT"                                           # viết tắt: KHÔNG được đoán bừa
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert not x["co_the_nhap"] and "banh TT" in x["loi"][0]["noi_dung"]

    # Hai mặt hàng cùng rút về một khoá thì bỏ khoá đó: thà báo lỗi còn hơn ghi nhầm sang hàng của chủ sạp khác
    bang = nf._bang_ten_long([{"ma": "a", "ten": "Kẹo dừa (gói)"}, {"ma": "b", "ten": "Kẹo dừa (hộp)"}])
    assert nf._ten_long("Kẹo dừa") not in bang


def test_nguoi_dung_tu_chi_ten_viet_tat_la_mat_hang_nao(c):
    """Viết tắt ('banh TT') thì app KHÔNG đoán. Nó liệt kê tên lạ kèm số dòng để người dùng tự chọn mặt hàng ở bản xem trước;
    lựa chọn đó đi kèm cả lúc nhập và được ghi vào nhật ký (AI không dính gì ở đây)."""
    lan = vao(c, "lan@smartstock.demo")
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    ds = wb["Doanh số"]
    for i, ngay in enumerate(["21/11/2026", "22/11/2026", "23/11/2026"], start=2):
        ds[f"A{i}"], ds[f"C{i}"], ds[f"D{i}"] = ngay, "banh TT", 4 + i

    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert not x["co_the_nhap"] and x["ten_la"] == [{"ten": "banh TT", "so_dong": 3}]
    assert "Bánh trung thu (cái)" in x["mat_hang_chon"]

    gan = {"ghep_ten": {"banh TT": "Bánh trung thu (cái)"}}
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb, **gan).json()
    assert x["co_the_nhap"] and x["ten_la"] == []
    assert [b["ten"] for b in x["doanh_so"]] == ["Bánh trung thu (cái)"] and x["doanh_so"][0]["so_ngay"] == 3

    assert _gui_file(c, lan, "/api/nhap-file/nhap", wb).status_code == 400          # không chỉ thì vẫn chặn
    kq = _gui_file(c, lan, "/api/nhap-file/nhap", wb, **gan).json()
    assert kq["mat_hang_cap_nhat"] == ["Bánh trung thu (cái)"] and kq["so_ngay"] == 3
    nk = c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"]
    assert any("'banh TT' là Bánh trung thu (cái)" in x_["mo_ta"] for x_ in nk), [x_["mo_ta"] for x_ in nk[:3]]

    # Tên không có trong danh mục thì bỏ qua, không tạo mặt hàng ma
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb, ghep_ten={"banh TT": "Hàng không có thật"}).json()
    assert x["ten_la"] == [{"ten": "banh TT", "so_dong": 3}]


def test_don_nhap_keo_theo_hang_sap_toi_muc_dat_cua_cung_nha_cung_cap(c):
    """'Mua kèm' (can-order của nghiên cứu): nhà cung cấp nào đã phải đi một chuyến thì đơn nháp kéo thêm mặt hàng
    sắp chạm mức báo đặt hàng CỦA CHÍNH nhà cung cấp đó; nhà cung cấp không có chuyến thì không bị kéo vào."""
    from may_chu import dich_vu as dv
    from may_chu.kho_du_lieu import PhamVi

    pv, hn = PhamVi(ung_dung._kho, "kho-ben-thanh"), pd.Timestamp(HN)
    tq = {r["ma"]: r for r in dv.tong_quan(pv, hn)["mat_hang"]}
    dv.tao_don_nhap(pv, hn)
    dong = {x["ma_mat_hang"]: x for d in pv.tim("don_hang", trang_thai="nhap") for x in d["dong"]}
    ncc_co_chuyen = {tq[m]["ma_ncc"] for m, x in dong.items() if not x.get("mua_kem")}

    kem = [m for m, x in dong.items() if x.get("mua_kem")]
    assert kem, "phải có ít nhất một dòng mua kèm trong dữ liệu mẫu"
    for m in kem:
        assert not tq[m]["nen_dat"] and tq[m]["nen_mua_kem"]             # chưa tới mức đặt, nhưng sắp tới
        assert tq[m]["ma_ncc"] in ncc_co_chuyen                          # chỉ đi nhờ chuyến đã có
        assert dong[m]["so_luong"] == tq[m]["so_luong_mua_kem"] > 0
        assert "Mua kèm chuyến này" in dong[m]["ly_do"]
    # mặt hàng của nhà cung cấp KHÔNG có chuyến nào thì không được kéo vào
    for m, r in tq.items():
        if r["co_du_lieu"] and r["ma_ncc"] not in ncc_co_chuyen:
            assert m not in dong


def test_nhan_yeu_cau_khong_xoa_cau_khong_dat_cua_chu_sap(c):
    """Chủ sạp gửi yêu cầu nhập thêm rồi ĐỔI Ý, trả lời "không đặt" cho dòng đang chờ. Kho bấm Nhận đặt yêu cầu cũ đó sau:
    dòng không được tự thành "Chủ sạp đồng ý" (kho sẽ đặt hàng chủ sạp vừa từ chối), mà quay lại chờ chủ sạp chốt."""
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    pia = next(m for m in c.get("/api/tong-quan", headers=hung).json()["mat_hang"] if m["ten"].startswith("Bánh pía"))
    yc = [c.post("/api/yeu-cau-chu-hang", headers=hung,
                 json={"loai": "nhap_them", "ma_mat_hang": pia["ma"], "so_luong": 50 + i, "noi_dung": f"lần {i}"}).json()["ma"]
          for i in (1, 2)]
    assert c.post(f"/api/yeu-cau/{yc[0]}/nhan", headers=lan, json={}).json()["trang_thai"] == "da_nhan"
    dong = next(y for d in _nhap(c, lan) for y in d["dong"] if y["ma_mat_hang"] == pia["ma"])
    assert dong["duyet"] == "dong_y"                                                   # chính chủ sạp xin nhập: coi như đồng ý

    r = c.post("/api/de-xuat-dat/tra-loi", headers=hung,
               json={"ma_don": dong["ma_don"] if "ma_don" in dong else next(d["ma"] for d in _nhap(c, lan) for y in d["dong"]
                                                                            if y["ma_mat_hang"] == pia["ma"]),
                     "ma_mat_hang": pia["ma"], "quyet_dinh": "khong_dat", "ly_do": "sạp còn hàng"})
    assert r.status_code == 200 and r.json()["duyet"] == "khong_dat"

    x = c.post(f"/api/yeu-cau/{yc[1]}/nhan", headers=lan, json={}).json()               # kho xử lý nốt yêu cầu CŨ
    assert x["hoi_lai_chu_sap"] is True
    dong = next(y for d in _nhap(c, lan) for y in d["dong"] if y["ma_mat_hang"] == pia["ma"])
    assert dong["duyet"] == "cho_duyet" and "không đặt" in dong["ly_do"]                # không tự coi là đồng ý
    assert [y["ten_duyet"] for y in c.get("/api/de-xuat-dat", headers=hung).json() if y["ma_mat_hang"] == pia["ma"]] == ["Chờ chủ sạp duyệt"]
    assert any("hỏi lại" in t["tieu_de"].lower() for t in c.get("/api/thong-bao", headers=hung).json()["thong_bao"])
    ma_don = next(d["ma"] for d in _nhap(c, lan) for y in d["dong"] if y["ma_mat_hang"] == pia["ma"])
    r = c.post(f"/api/don-hang/{ma_don}/dat", headers=lan)                              # kho bấm Đặt: dòng chưa chốt không được đặt
    assert pia["ma"] not in [y["ma_mat_hang"] for y in (r.json().get("dong") or [])]
    if r.status_code == 400:
        assert "chủ sạp đồng ý" in r.json()["loi"]                                      # cả đơn chỉ có dòng này: báo rõ vì sao chưa đặt được


def test_lam_lai_tao_lai_de_xuat_cho_chu_sap_duyet():
    k = KhoTep()
    du_lieu_mau.lam_lai(k)
    dong = [x for d in k.tim("don_hang", ma_kho="kho-ben-thanh") for x in d.get("dong", [])]
    assert any(x.get("duyet") == "cho_duyet" for x in dong)                              # như lần chạy đầu


def test_xem_truoc_canh_bao_ngay_ban_qua_cu(c):
    """Ngày bán cách nay hơn 3 năm thường là gõ nhầm năm: không chặn, nhưng bản xem trước phải nói ra."""
    lan = vao(c, "lan@smartstock.demo")
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    ds = wb["Doanh số"]
    ds["A2"], ds["C2"], ds["D2"] = "23/11/2026", "Mứt Tết (hộp)", 7
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert x["co_the_nhap"] and not any("hơn 3 năm" in cb for cb in x["canh_bao"])
    ds["A3"], ds["C3"], ds["D3"] = "23/11/2006", "Mứt Tết (hộp)", 7
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert x["co_the_nhap"] and any("1 dòng ghi ngày cách nay hơn 3 năm (sớm nhất 23/11/2006)" in cb for cb in x["canh_bao"])


def test_chu_sap_dong_y_chi_trong_khoang_thanh_keo_va_chan_theo_kien(c):
    """Số chủ sạp (hoặc kho ghi thay) tự nhập đi thẳng vào đơn gửi nhà cung cấp: máy chủ giữ nó trong khoảng của thanh kéo."""
    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    c.post("/api/don-hang/tao-nhap", headers=lan)
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    x = c.get("/api/de-xuat-dat", headers=hung).json()[0]
    tra = {"ma_don": x["ma_don"], "ma_mat_hang": x["ma_mat_hang"], "quyet_dinh": "dong_y"}
    r = c.post("/api/de-xuat-dat/tra-loi", headers=hung, json=dict(tra, so_luong=1_000_000_000))
    assert r.status_code == 400 and "nhiều nhất" in r.json()["loi"]
    r = c.post("/api/de-xuat-dat/tra-loi", headers=hung, json=dict(tra, so_luong=x["muc"]["buoc"] * 1.5))
    assert r.status_code == 400 and "chia hết" in r.json()["loi"]
    r = c.post(f"/api/don-hang/{x['ma_don']}/ghi-thay", headers=lan, json={"ma_mat_hang": x["ma_mat_hang"], "quyet_dinh": "dong_y", "so_luong": 1_000_000_000})
    assert r.status_code == 400 and "nhiều nhất" in r.json()["loi"]
    assert c.get("/api/de-xuat-dat", headers=hung).json()[0]["duyet"] == "cho_duyet"              # chưa có gì được ghi
    r = c.post("/api/de-xuat-dat/tra-loi", headers=hung, json=dict(tra, so_luong=x["muc"]["toi_da"])).json()
    assert r["duyet"] == "dong_y" and r["so_luong"] == x["muc"]["toi_da"]
    assert c.post("/api/de-xuat-dat/tra-loi", headers=hung, json=tra).json()["duyet"] == "dong_y"  # không nhập số: giữ số đang có


def test_nhap_file_vuot_gioi_han_goi_bao_tu_ban_xem_truoc_va_khong_ghi_gi(c, monkeypatch):
    """Giới hạn mặt hàng của gói tính cho CẢ file: bản xem trước đã báo, bấm Nhập thì 403 và không mặt hàng nào được tạo
    (trước đây tạo xong vài mặt hàng mới báo; file không theo mẫu thì vượt hẳn giới hạn)."""
    from may_chu import goi_dich_vu as gdv

    lan = vao(c, "lan@smartstock.demo")
    so_mh = len(c.get("/api/danh-muc", headers=lan).json()["mat_hang"])
    goi = ung_dung._kho.tim_mot("khach", ma_kho="kho-ben-thanh")["goi"]
    monkeypatch.setitem(gdv.GOI[goi], "toi_da_mat_hang", so_mh + 1)                         # còn đúng 1 chỗ
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    mh = wb["Mặt hàng"]
    dau = mh.max_row + 1
    for i, ten in enumerate(["Kẹo gừng mới", "Kẹo me mới"]):
        for j, v in enumerate([ten, None, "Sạp chị Mai", "Chợ đầu mối Bình Tây", "gói", 15000, 22000, 120, 10, 2, 4, 8], 1):
            mh.cell(dau + i, j).value = v
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert not x["co_the_nhap"] and x["can_nang_cap"] and f"tối đa {so_mh + 1} mặt hàng" in x["loi"][-1]["noi_dung"]
    r = _gui_file(c, lan, "/api/nhap-file/nhap", wb)
    assert r.status_code == 403 and r.json()["can_nang_cap"] and "file thêm 2 mặt hàng mới" in r.json()["loi"]
    assert len(c.get("/api/danh-muc", headers=lan).json()["mat_hang"]) == so_mh             # không tạo dở một mặt hàng
    mh.delete_rows(dau + 1)                                                                 # còn 1 mặt hàng mới: vừa đủ
    assert _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()["co_the_nhap"]

    with open(os.path.join(os.path.dirname(__file__), "..", "du_lieu_thu", "doanh_so_thu.csv"), "rb") as f:   # file không theo mẫu
        than = {"ten_file": "doanh_so.csv", "noi_dung_b64": base64.b64encode(f.read()).decode()}
    x = c.post("/api/nhap-file/xem-truoc", headers=lan, json=than).json()
    assert len(x["mat_hang_moi"]) > 1 and not x["co_the_nhap"] and "tối đa" in x["loi"][-1]["noi_dung"]
    assert c.post("/api/nhap-file/nhap", headers=lan, json=than).status_code == 403
    assert len(c.get("/api/danh-muc", headers=lan).json()["mat_hang"]) == so_mh
    assert c.post("/api/doanh-so/tai-len", headers=lan, json=than).status_code in (404, 405)   # đường nhập cũ (không kiểm gói) đã bỏ


def test_mat_hang_cu_trai_luat_khong_chan_file_va_huy_don_nhap_khong_bao_dong_chua_gui(c):
    """Dòng Mặt hàng điền sẵn mà không đổi gì thì không kiểm lại luật (một mặt hàng cũ trái luật không chặn cả file).
    Huỷ đơn nháp: chủ sạp chưa từng được hỏi về dòng của mình thì không nhận thông báo "đơn đã huỷ"."""
    from may_chu.kho_du_lieu import PhamVi

    lan = vao(c, "lan@smartstock.demo")
    pv = PhamVi(ung_dung._kho, "kho-ben-thanh")
    cu = pv.tim("mat_hang")[0]
    pv.sua("mat_hang", {"ma": cu["ma"]}, {"han_dung_ngay": 0})                           # dữ liệu cũ, trái luật hiện hành
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    ds = wb["Doanh số"]
    ds["A2"], ds["C2"], ds["D2"] = "23/11/2026", "Mứt Tết (hộp)", 7
    x = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert x["co_the_nhap"], x["loi"]

    def tin_huy():
        return [t for t in ung_dung._kho.tim("thong_bao", ma_kho="kho-ben-thanh") if t["tieu_de"] == "Đơn có hàng của bạn đã huỷ"]

    c.post("/api/don-hang/tao-nhap", headers=lan)
    don = next(d for d in _nhap(c, lan) if any(x["duyet"] == "chua_gui" for x in d["dong"]))
    assert c.post(f"/api/don-hang/{don['ma']}/huy", headers=lan).status_code == 200
    assert tin_huy() == []                                                               # chưa gửi duyệt: chủ sạp không biết đơn này
    c.post("/api/don-hang/tao-nhap", headers=lan)
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    don = next(d for d in _nhap(c, lan) if any(x["duyet"] == "cho_duyet" for x in d["dong"]))
    assert c.post(f"/api/don-hang/{don['ma']}/huy", headers=lan).status_code == 200
    assert len(tin_huy()) >= 1                                                           # đã hỏi rồi thì phải báo


def test_yeu_cau_dong_lai_khi_chu_sap_khong_dat_va_ban_vuot_ton_chi_tinh_hang_con_han(c):
    """Kho nhận đặt một yêu cầu, gửi duyệt, chính chủ sạp trả lời không đặt, kho đặt đơn: yêu cầu không được nằm mãi ở 'kho đã
    nhận đặt'. Nhật ký xuất bán ghi tồn trước là tồn CÒN HẠN (lô quá hạn không bán được), để luật 'bán vượt tồn' so đúng."""
    from may_chu.kho_du_lieu import PhamVi

    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    pia = next(m for m in c.get("/api/tong-quan", headers=hung).json()["mat_hang"] if m["ten"].startswith("Bánh pía"))
    r = c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": pia["ma"], "so_luong": 30}).json()
    assert c.post(f"/api/yeu-cau/{r['ma']}/nhan", headers=lan, json={}).json()["trang_thai"] == "da_nhan"
    c.post("/api/don-hang/tao-nhap", headers=lan)
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    dx = next(x for x in c.get("/api/de-xuat-dat", headers=hung).json() if x["ma_mat_hang"] == pia["ma"])
    c.post("/api/de-xuat-dat/tra-loi", headers=hung, json={"ma_don": dx["ma_don"], "ma_mat_hang": pia["ma"], "quyet_dinh": "khong_dat", "ly_do": "đổi ý"})
    assert c.post(f"/api/don-hang/{dx['ma_don']}/dat", headers=lan).status_code == 400   # đơn chỉ còn dòng "không đặt": không có gì để đặt
    assert c.post(f"/api/don-hang/{dx['ma_don']}/huy", headers=lan).status_code == 200
    yc = next(x for x in c.get("/api/yeu-cau", headers=hung).json() if x["ma"] == r["ma"])
    assert yc["trang_thai"] == "tu_choi" and "không đặt" in yc["tra_loi"]                # không quay lại "chờ kho trả lời"

    from may_chu import dich_vu as dv
    pv = PhamVi(ung_dung._kho, "kho-ben-thanh")                                          # đặt đơn có dòng khác đặt được: cũng đóng yêu cầu
    pv.them("yeu_cau_chu_hang", {"ma": "yc-2", "ma_chu_hang": "ch-hung", "loai": "nhap_them", "ma_mat_hang": pia["ma"], "trang_thai": "da_nhan",
                                 "luc": "2026-11-25T09:00:00", "ngay": HN})
    cua_kho = next(x for d in _nhap(c, lan) for x in d["dong"] if x["duyet"] == "kho")
    pv.them("don_hang", {"ma": "don-thu", "ma_ncc": pv.tim("nha_cung_cap")[0]["ma"], "trang_thai": "nhap", "ngay_tao": HN,
                         "dong": [cua_kho, dict(cua_kho, ma_mat_hang=pia["ma"], ten=pia["ten"], ma_chu_hang="ch-hung", duyet="khong_dat", ma_yeu_cau="yc-2")]})
    assert dv.dat_don(pv, "don-thu", pd.Timestamp(HN))["dong_bo"]
    assert pv.tim_mot("yeu_cau_chu_hang", ma="yc-2")["trang_thai"] == "tu_choi"

    con_han = sum(b["so_luong"] for b in pv.tim("lo_hang", ma_mat_hang=pia["ma"]) if b["han_su_dung"] > HN)
    pv.them("lo_hang", {"ma": "lo-hong", "ma_mat_hang": pia["ma"], "so_luong": 500, "han_su_dung": "2026-11-01", "ngay_nhap": "2026-09-01"})
    td = []
    dv.ghi_so_ban(pv, HN, [{"ma": pia["ma"], "so_luong": 2}], pd.Timestamp(HN), thay_doi=td)
    assert td[0]["ton_truoc"] == con_han                                                 # 500 hộp quá hạn không tính là tồn bán được


def test_cac_cho_phi_logic_tim_duoc_khi_chay_thu_toan_bo(c):
    """Rà cuối V1.4: hai yêu cầu cùng mặt hàng cộng lại (không đè nhau) · số nhận đặt / số kho sửa phải chẵn kiện · không đổi chủ hàng,
    nhà cung cấp của mặt hàng còn trong đơn · lô nhập mới không được có hạn đã qua · giữ chỗ nhiều hơn hàng có thì hỏi lại ·
    báo hết hạn một lần mỗi ngày · mã vạch mẫu và mã ví dụ đúng số kiểm tra · ước lượng sai dạng báo 400."""
    from may_chu import dich_vu as dv
    from may_chu import du_lieu_mau as dlm
    from may_chu.kho_du_lieu import PhamVi

    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    pv = PhamVi(ung_dung._kho, "kho-ben-thanh")
    pia = next(m for m in c.get("/api/tong-quan", headers=hung).json()["mat_hang"] if m["ten"].startswith("Bánh pía"))
    pv.sua("mat_hang", {"ma": pia["ma"]}, {"quy_cach": 10})

    def yeu_cau(sl):
        return c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": pia["ma"], "so_luong": sl}).json()["ma"]

    a, b = yeu_cau(15), yeu_cau(20)
    r = c.post(f"/api/yeu-cau/{a}/nhan", headers=lan, json={})
    assert r.status_code == 400 and "chia hết cho 10" in r.json()["loi"] and "(vd. 20)" in r.json()["loi"]
    assert c.post(f"/api/yeu-cau/{a}/nhan", headers=lan, json={"so_luong": 20}).status_code == 200
    assert c.post(f"/api/yeu-cau/{b}/nhan", headers=lan, json={}).status_code == 200
    don = next(d for d in _nhap(c, lan) if any(x["ma_mat_hang"] == pia["ma"] for x in d["dong"]))
    dong = next(x for x in don["dong"] if x["ma_mat_hang"] == pia["ma"])
    assert dong["so_luong"] == 40 and dong["ma_yeu_cau"] == b and dong["yeu_cau_gop"] == [a]      # 20 + 20, không phải chỉ còn 20
    assert c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": pia["ma"], "so_luong": 9_999_999}).status_code == 400

    dm = c.get("/api/danh-muc", headers=lan).json()
    ch_khac = next(x["ma"] for x in dm["chu_hang"] if x["ma"] != "ch-hung")
    r = c.put(f"/api/mat-hang/{pia['ma']}", headers=lan, json={"ma_chu_hang": ch_khac, "xac_nhan_canh_bao": True})
    assert r.status_code == 400 and r.json()["truong"] == "ma_chu_hang" and "đang nằm trong đơn" in r.json()["loi"]
    assert c.put(f"/api/mat-hang/{pia['ma']}", headers=lan, json={"gia_ban": 41000}).status_code == 200   # sửa ô khác thì vẫn được

    assert c.post(f"/api/don-hang/{don['ma']}/huy", headers=lan).status_code == 200              # bỏ đơn: mở lại CẢ HAI yêu cầu
    assert {y["ma"]: y["trang_thai"] for y in c.get("/api/yeu-cau", headers=hung).json() if y["ma"] in (a, b)} == {a: "cho_xu_ly", b: "cho_xu_ly"}

    c.post("/api/don-hang/tao-nhap", headers=lan)                                                # số kho tự sửa cũng phải chẵn kiện
    don, x = next((d, x) for d in _nhap(c, lan) for x in d["dong"] if x["duyet"] == "kho")
    qc = pv.tim_mot("mat_hang", ma=x["ma_mat_hang"])["quy_cach"]
    assert qc > 1
    assert c.put(f"/api/don-hang/{don['ma']}", headers=lan, json={"so_luong": {x["ma_mat_hang"]: x["so_luong"] + 1}}).status_code == 400
    assert c.put(f"/api/don-hang/{don['ma']}", headers=lan, json={"so_luong": {x["ma_mat_hang"]: x["so_luong"] + qc}}).status_code == 200

    lo = {"ma_mat_hang": pia["ma"], "so_luong": 10}
    r = c.post("/api/lo-hang", headers=lan, json=dict(lo, han_su_dung="2025-12-30"))
    assert r.status_code == 400 and "đã qua" in r.json()["loi"]
    assert c.post("/api/lo-hang", headers=lan, json=dict(lo, han_su_dung="2046-12-30")).status_code == 400
    assert c.post("/api/lo-hang", headers=lan, json=dict(lo, so_luong=5_000_000)).status_code == 400
    assert c.post("/api/lo-hang", headers=lan, json=dict(lo, han_su_dung="2026-12-30")).status_code == 200

    r = c.put(f"/api/mat-hang/{pia['ma']}", headers=lan, json={"giu_cho": 5000})
    assert r.status_code == 400 and r.json()["can_xac_nhan"] and "nhiều hơn hàng đang có" in r.json()["loi"]
    assert c.put(f"/api/mat-hang/{pia['ma']}", headers=lan, json={"giu_cho": 5}).status_code == 200
    assert c.put(f"/api/mat-hang/{pia['ma']}", headers=lan, json={"uoc_luong": 8}).status_code == 400    # sai dạng: 400, không phải lỗi máy chủ

    tt = next(m for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"] if "bao_het_han" in [v["ma"] for v in m["viec_xu_ly"]])
    assert c.post(f"/api/mat-hang/{tt['ma']}/bao-het-han", headers=lan, json={}).status_code == 200
    r = c.post(f"/api/mat-hang/{tt['ma']}/bao-het-han", headers=lan, json={})
    assert r.status_code == 400 and "Hôm nay đã báo" in r.json()["loi"]

    assert not any(dv._ean_sai_so_kiem(v) for v in dlm.MA_VACH_MAU.values())                     # mã mẫu không tự kích cảnh báo của app
    assert not dv._ean_sai_so_kiem(dv.LUAT_MAT_HANG["ma_vach"]["vi_du"])


def test_ra_sau_dot_a_may_chu(c):
    """Rà sâu V1.4 (đợt A): chủ sạp không nhận việc xử lý của kho (mang tên hàng của chủ sạp khác) · "cần nhập thêm" cộng vào số
    chủ sạp đã đồng ý · file ghi đè một ngày đã ghi tay rồi ghi tay lại thì không trừ tồn lần hai · lỗi "còn trong đơn" và tên cột
    sai của file hiện ở bản xem trước, bấm Nhập không ghi dở dang."""
    from may_chu import dich_vu as dv
    from may_chu.kho_du_lieu import PhamVi

    lan, hung = vao(c, "lan@smartstock.demo"), vao(c, "hung@smartstock.demo")
    pv = PhamVi(ung_dung._kho, "kho-ben-thanh")

    # trừ tồn: ghi 10, file đè thành 4 (không đụng tồn), ghi tay lại 10 → tồn như sau lần ghi đầu
    pia = next(m for m in pv.tim("mat_hang") if m["ten"].startswith("Bánh pía"))
    ton = lambda: sum(b["so_luong"] for b in dv.lo_cua(pv, pia["ma"]) if b["han_su_dung"] > HN)   # noqa: E731
    ghi = lambda sl: c.post("/api/so-ban", headers=lan, json={"ngay": HN, "dong": [{"ma": pia["ma"], "so_luong": sl}]})  # noqa: E731
    dau = ton()
    assert ghi(10).status_code == 200 and ton() == dau - 10
    doc = dv._so_ban_doc(pv, pia["ma"])
    doc["chuoi"][HN] = 4.0
    dv._so_ban_ghi(pv, doc)
    assert ghi(10).status_code == 200 and ton() == dau - 10
    assert ghi(12).status_code == 200 and ton() == dau - 12                               # phần tăng thật thì vẫn trừ

    # nhận đặt "nhập thêm" sau khi chủ sạp đã đồng ý đề xuất của app: cộng, không đè
    c.post("/api/don-hang/tao-nhap", headers=lan)
    c.post("/api/don-hang/gui-duyet", headers=lan, json={})
    x = c.get("/api/de-xuat-dat", headers=hung).json()[0]
    assert c.post("/api/de-xuat-dat/tra-loi", headers=hung, json={"ma_don": x["ma_don"], "ma_mat_hang": x["ma_mat_hang"], "quyet_dinh": "dong_y",
                                                                   "so_luong": x["so_luong"]}).status_code == 200
    qc = int(pv.tim_mot("mat_hang", ma=x["ma_mat_hang"]).get("quy_cach") or 1)
    yc = c.post("/api/yeu-cau-chu-hang", headers=hung, json={"loai": "nhap_them", "ma_mat_hang": x["ma_mat_hang"], "so_luong": 2 * qc}).json()["ma"]
    assert c.post(f"/api/yeu-cau/{yc}/nhan", headers=lan, json={}).status_code == 200
    dong = next(y for d in _nhap(c, lan) for y in d["dong"] if y["ma_mat_hang"] == x["ma_mat_hang"])
    assert dong["so_luong"] == x["so_luong"] + 2 * qc and dong["duyet"] == "dong_y" and dong["ma_yeu_cau"] == yc

    # đơn tới hẹn về: kho có nút "nhận hàng" kèm hàng của cả đơn, chủ sạp không nhận gì
    don = next(d for d in _nhap(c, lan) if any(y["ma_chu_hang"] == "ch-hung" and y["duyet"] == "dong_y" for y in d["dong"]))
    assert c.post(f"/api/don-hang/{don['ma']}/dat", headers=lan).status_code == 200
    pv.sua("don_hang", {"ma": don["ma"]}, {"ngay_giao_du_kien": HN})
    viec = lambda h: [v for m in c.get("/api/tong-quan", headers=h).json()["mat_hang"] for v in m.get("viec_xu_ly") or []]   # noqa: E731
    assert any(v["ma"] == "nhan_hang" for v in viec(lan)) and viec(hung) == []
    ma = next(y["ma_mat_hang"] for y in don["dong"] if y["ma_chu_hang"] == "ch-hung")
    assert c.get(f"/api/mat-hang/{ma}/chi-tiet", headers=hung).json()["ket_qua"]["viec_xu_ly"] == []
    assert c.get(f"/api/mat-hang/{ma}/chi-tiet", headers=lan).json()["ket_qua"]["viec_xu_ly"]

    # file mẫu đổi nhà cung cấp của mặt hàng đang trong đơn: lỗi ở bản xem trước, mặt hàng mới cùng file không bị tạo dở
    dm = c.get("/api/danh-muc", headers=lan).json()
    mh_don = next(m for m in dm["mat_hang"] if m["ma"] == ma)
    ncc_khac = next(n["ten"] for n in dm["nha_cung_cap"] if n["ma"] != mh_don["ma_ncc"])
    wb = load_workbook(io.BytesIO(c.get("/api/nhap-file/mau", headers=lan).content))
    mh = wb["Mặt hàng"]
    hang = next(i for i in range(2, mh.max_row + 1) if mh.cell(i, 1).value == mh_don["ten"])
    mh.cell(hang, 4).value = ncc_khac
    for j, v in enumerate(["Kẹo thử ghi dở", None, "Sạp chị Mai", ncc_khac, "gói", 15000, 22000, 120, 10, 2], 1):
        mh.cell(mh.max_row + 1 if j == 1 else mh.max_row, j).value = v
    xem = _gui_file(c, lan, "/api/nhap-file/xem-truoc", wb).json()
    assert not xem["co_the_nhap"] and any("đang nằm trong đơn" in e["noi_dung"] for e in xem["loi"])
    assert _gui_file(c, lan, "/api/nhap-file/nhap", wb).status_code == 400
    assert not any(m["ten"] == "Kẹo thử ghi dở" for m in pv.tim("mat_hang"))

    # file doanh số kiểu cũ có cột tên toàn số: lỗi ở bản xem trước, cột hợp lệ đứng trước không bị ghi
    ngay = pd.date_range(end=HN, periods=80).strftime("%Y-%m-%d")
    csv = pd.DataFrame({"ngay": ngay, "Keo moi tinh AAA": 3, "12345": 4}).to_csv(index=False).encode("utf-8")
    than = {"ten_file": "cu.csv", "noi_dung_b64": base64.b64encode(csv).decode()}
    xem = c.post("/api/nhap-file/xem-truoc", headers=lan, json=than).json()
    assert not xem["co_the_nhap"] and "12345" in xem["loi"][0]["noi_dung"]
    assert c.post("/api/nhap-file/nhap", headers=lan, json=than).status_code == 400
    assert not any(m["ten"] == "Keo moi tinh AAA" for m in pv.tim("mat_hang"))
