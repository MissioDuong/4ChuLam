# -*- coding: utf-8 -*-
"""V1.3: AI sắp xếp file lộn xộn (AI chỉ đưa kế hoạch, code đổi và liệt kê từng chỗ) và AI đề xuất sửa dữ liệu có bảng cũ → mới.
Không gọi dịch vụ AI thật: kế hoạch / client đều là giả."""
import base64
import io
import json
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from may_chu import cong_cu_ai as cc, du_lieu_mau, ung_dung
from may_chu.kho_du_lieu import KhoTep, PhamVi
from tro_ly_ai import sap_xep_file as sxf

HN = "2026-11-24"
KEO = "Kẹo dừa Bến Tre (gói 200g)"
PIA = "Bánh pía (hộp)"


@pytest.fixture()
def c(monkeypatch):
    cu_ngay, cu_kho = os.environ.get("SMARTSTOCK_HOM_NAY"), ung_dung._kho
    os.environ["SMARTSTOCK_HOM_NAY"] = HN
    ung_dung._kho = KhoTep()
    du_lieu_mau.nap(ung_dung._kho, pd.Timestamp(HN))
    monkeypatch.setattr(ung_dung.gt, "trang_thai", lambda: (True, "gia"))              # coi như có khoá: có tính lượt AI
    yield TestClient(ung_dung.app)
    ung_dung._kho = cu_kho
    if cu_ngay is None:
        os.environ.pop("SMARTSTOCK_HOM_NAY")
    else:
        os.environ["SMARTSTOCK_HOM_NAY"] = cu_ngay


def vao(c, dd="lan@smartstock.demo"):
    return {"Authorization": "Bearer " + c.post("/api/dang-nhap", json={"dinh_danh": dd, "mat_khau": "demo1234"}).json()["token"]}


def _file_lon_xon():
    """Sổ tay kiểu thường gặp: dòng tiêu đề ở dòng 3, ngày gộp ô, số kèm chữ, dòng tổng, tên viết tắt; thêm một sheet dạng rộng."""
    wb = Workbook()
    ws = wb.active
    ws.title = "So xuat T11"
    ws.append(["SỔ XUẤT HÀNG THÁNG 11"])
    ws.append([])
    ws.append(["Ngày", "Tên hàng", "Ghi chú", "SL"])
    ws.append(["20/11/2026", "Keo dua BT", "", "12 gói"])
    ws.append([None, "Bánh pía", "khách sỉ", "1.200"])
    ws.append(["21/11/2026", "Keo dua BT", "", 7])
    ws.append(["Tổng cộng", "", "", 1219])
    r = wb.create_sheet("Bang ngay")
    r.append(["Ngày", "Keo dua BT", "Bánh pía"])
    r.append(["2026-11-22", 3, "4 hộp"])
    f = io.BytesIO()
    wb.save(f)
    return f.getvalue()


KE_HOACH = {"bang": [{"sheet": "So xuat T11", "loai": "doanh_so", "dong_tieu_de": 3, "dang": "dai", "cot": {"ngay": "A", "mat_hang": "B", "so_luong": "D"},
                      "dien_xuong": ["ngay"], "bo_dong_chua": ["Tổng"]},
                     {"sheet": "Bang ngay", "loai": "doanh_so", "dong_tieu_de": 1, "dang": "rong", "cot": {"ngay": "A"}, "cot_mat_hang": ["B", "C"]},
                     {"sheet": "Khong co", "loai": "doanh_so", "cot": {}}],
            "dinh_dang_ngay": "dmy", "dau_thap_phan": ",",
            "doi_ten": {"mat_hang": {"Keo dua BT": KEO, "Bánh pía": PIA, "Hàng lạ": "Không có trong app"}},
            "ghi_chu": "Sổ xuất hàng tháng 11, mỗi dòng một lần xuất."}


def _than(noi_dung, ten="so_tay.xlsx", **them):
    return dict({"ten_file": ten, "noi_dung_b64": base64.b64encode(noi_dung).decode()}, **them)


def test_ai_sap_xep_file_liet_ke_tung_cho_doi_roi_moi_nhap(c, monkeypatch):
    lan, goi_ai = vao(c), []
    monkeypatch.setattr(sxf, "lap_ke_hoach", lambda tom: goi_ai.append(tom) or {"san_sang": True, "ke_hoach": KE_HOACH})
    tep = _file_lon_xon()
    r = c.post("/api/nhap-file/ai-sap-xep", headers=lan, json=_than(tep)).json()
    tom = goi_ai[0]                                                                     # chỉ phần mẫu được gửi cho AI
    assert {s["sheet"] for s in tom["sheet"]} == {"So xuat T11", "Bang ngay"} and KEO in tom["app_da_co"]["mat_hang"]
    assert "Keo dua BT" in tom["sheet"][0]["gia_tri_chu_hay_gap"]["B"]

    doi = {(t["loai"], t["o_dau"]): t for t in r["thay_doi"]}
    assert doi[("dien_xuong", "So xuat T11 · dòng 5 · cột A")]["moi"] == "20/11/2026"
    assert doi[("doi_so", "So xuat T11 · dòng 4 · cột D")]["moi"] == 12
    assert doi[("doi_so", "So xuat T11 · dòng 5 · cột D")]["moi"] == 1200                # 1.200 = một nghìn hai trăm
    assert doi[("doi_so", "Bang ngay · dòng 2 · cột C")]["moi"] == 4
    bo = next(t for t in r["thay_doi"] if t["loai"] == "bo_dong")
    assert bo["o_dau"] == "So xuat T11 · dòng 7" and bo["bo_duoc"] and "Tổng" in bo["ly_do"]
    ten = next(t for t in r["thay_doi"] if t["loai"] == "doi_ten" and t["cu"] == "Keo dua BT")
    assert ten["moi"] == KEO and ten["bo_duoc"] and "3 ô" in ten["o_dau"]
    assert any("Khong co" in g for g in r["ghi_chu"]) and any("Hàng lạ" in g for g in r["ghi_chu"])
    assert r["xem"]["co_the_nhap"] and r["ghi_chu_ai"].startswith("Sổ xuất")
    keo = next(b for b in r["xem"]["doanh_so"] if b["ten"] == KEO)
    assert keo["so_ngay"] == 3 and keo["tong"] == 22                                     # 12 + 7 + 3, dòng tổng đã bỏ

    # bỏ chọn ghép tên → "Keo dua BT" là hàng lạ, lỗi chỉ về đúng dòng trong file gốc
    x = c.post("/api/nhap-file/ke-hoach", headers=lan, json=_than(tep, ke_hoach=r["ke_hoach"], bo_qua=[ten["id"]])).json()
    assert not x["xem"]["co_the_nhap"] and any(e.get("nguon") == "So xuat T11 · dòng 4" for e in x["xem"]["loi"])
    assert next(t for t in x["thay_doi"] if t["id"] == ten["id"])["dong_y"] is False

    tai = c.post("/api/nhap-file/ke-hoach/tai", headers=lan, json=_than(tep, ke_hoach=r["ke_hoach"]))
    assert tai.status_code == 200 and pd.read_excel(io.BytesIO(tai.content), sheet_name="Doanh số").shape[0] == 5

    kq = c.post("/api/nhap-file/ke-hoach/nhap", headers=lan, json=_than(tep, ke_hoach=r["ke_hoach"])).json()
    assert kq["so_ngay"] == 3 and set(kq["mat_hang_cap_nhat"]) == {KEO, PIA}
    ma_keo = next(m["ma"] for m in c.get("/api/danh-muc", headers=lan).json()["mat_hang"] if m["ten"] == KEO)
    ct = c.get(f"/api/mat-hang/{ma_keo}/chi-tiet", headers=lan).json()
    assert {x["ngay"]: x["ban"] for x in ct["bieu_do"]["lich_su"]}["2026-11-20"] == 12
    nk = next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"] if x["hanh_dong"] == "tai_file")
    assert "do AI sắp xếp" in nk["mo_ta"] and nk["chi_tiet"]["ai_sap_xep"]
    assert nk["chi_tiet"]["cho_doi"] and nk["chi_tiet"]["so_cho_doi"] == len(nk["chi_tiet"]["cho_doi"])   # kho xem được từng chỗ đổi
    qt = {"Authorization": "Bearer " + c.post("/api/quan-tri/dang-nhap", json={"dinh_danh": "admin@smartstock.demo", "mat_khau": "admin1234"}).json()["token"]}
    nk_qt = next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=qt).json()["dong"] if x["ma"] == nk["ma"])
    assert nk_qt["chi_tiet"] == {"ai_sap_xep": True, "so_cho_doi": nk["chi_tiet"]["so_cho_doi"]}          # admin: chỉ số đếm, không có nội dung ô


def test_ai_sap_xep_khi_chua_co_khoa_va_kho_khong_co_ai(c, monkeypatch):
    monkeypatch.setattr(sxf.tl, "doc_cau_hinh", lambda: (None, "gia"))
    r = c.post("/api/nhap-file/ai-sap-xep", headers=vao(c), json=_than(_file_lon_xon())).json()
    assert r["san_sang"] is False and "file mẫu" in r["loi"]
    sau = vao(c, "sau@smartstock.demo")                                                  # gói dùng thử đã hết hạn
    assert c.post("/api/nhap-file/ai-sap-xep", headers=sau, json=_than(_file_lon_xon())).status_code == 403


def test_lap_ke_hoach_doc_json_cua_client_gia():
    class _Client:
        class chat:
            class completions:
                @staticmethod
                def create(**kw):
                    assert kw["response_format"] == {"type": "json_object"} and "Keo dua" in kw["messages"][1]["content"]
                    tin = type("Tin", (), {"content": json.dumps({"bang": [], "ghi_chu": "không thấy bảng"})})
                    return type("TraLoi", (), {"choices": [type("LC", (), {"message": tin})]})
    r = sxf.lap_ke_hoach({"sheet": [{"dong_dau": [[1, ["Keo dua"]]]}]}, client=_Client, mo_hinh="gia")
    assert r == {"san_sang": True, "ke_hoach": {"bang": [], "ghi_chu": "không thấy bảng"}}


def test_ai_de_xuat_sua_du_lieu_co_bang_cu_moi(c):
    lan = vao(c)
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    cong = cc.CongCuKho(p, pd.Timestamp(HN))
    keo = next(m for m in p.tim("mat_hang") if m["ten"] == KEO)
    d = cong.de_xuat_sua_mat_hang(KEO, gia_von=13000, muc_yen_tam=99)["de_xuat"]
    assert d["goi"] == {"phuong_thuc": "PUT", "duong": f"/mat-hang/{keo['ma']}", "than": {"gia_von": 13000, "muc_phuc_vu": 0.99}}
    assert {(t["muc"], t["moi"]) for t in d["thay_doi"]} == {("Giá vốn (đ)", "13.000"), ("Mức yên tâm", "99%")}
    assert all(t["o_dau"] == f"Nhập liệu › Mặt hàng › {KEO}" for t in d["thay_doi"])
    with pytest.raises(Exception, match="Giá vốn"):
        cong.de_xuat_sua_mat_hang(KEO, gia_von=-5)                                       # sai thì không tạo thẻ
    with pytest.raises(Exception, match="không có gì để sửa"):
        cong.de_xuat_sua_mat_hang(KEO, gia_von=keo["gia_von"])

    sb = cong.de_xuat_sua_so_ban(KEO, "2026-11-20", 99)["de_xuat"]
    assert sb["goi"]["duong"] == "/so-ban" and sb["thay_doi"][0]["moi"] == "99" and any(t["muc"].startswith("Tồn trong sổ") for t in sb["thay_doi"])
    lo = cong.de_xuat_sua_lo(KEO, 20)["de_xuat"]
    assert lo["goi"]["phuong_thuc"] == "PUT" and lo["thay_doi"][0]["moi"] == "20"

    # người dùng bấm Xác nhận trên thẻ: giao diện gửi kèm X-SmartStock-AI, nhật ký ghi rõ nguồn
    r = c.put("/api" + d["goi"]["duong"], headers=dict(lan, **{"X-SmartStock-AI": "1"}), json=d["goi"]["than"])
    assert r.status_code == 200
    nk = next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"] if x["hanh_dong"] == "sua_mat_hang")
    assert "theo đề xuất của trợ lý AI" in nk["mo_ta"]
    assert c.put(f"/api/mat-hang/{keo['ma']}", headers=lan, json={"gia_ban": 18500}).status_code == 200
    nk2 = next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"] if x["hanh_dong"] == "sua_mat_hang")
    assert "trợ lý AI" not in nk2["mo_ta"]                                               # sửa tay: không gắn nguồn AI


def test_gop_mat_hang_trung_ten(c):
    lan = vao(c)
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    keo = next(m for m in p.tim("mat_hang") if m["ten"] == KEO)
    r = c.post("/api/mat-hang", headers=lan, json={"ten": "Keo dua BT", "ma_chu_hang": keo["ma_chu_hang"], "ma_ncc": keo["ma_ncc"], "gia_von": 12000,
                                                   "xac_nhan_canh_bao": True})
    trung = r.json()["ma"]
    c.post("/api/so-ban", headers=lan, json={"ngay": "2026-11-20", "dong": [{"ma": trung, "so_luong": 5}], "tru_ton": False})
    c.post("/api/lo-hang", headers=lan, json={"ma_mat_hang": trung, "so_luong": 9})
    truoc = p.tim_mot("doanh_so", ma_mat_hang=keo["ma"])["chuoi"]["2026-11-20"]
    d = cc.CongCuKho(p, pd.Timestamp(HN)).de_xuat_gop_mat_hang(KEO, "Keo dua BT")["de_xuat"]
    assert d["goi"]["duong"] == f"/mat-hang/{keo['ma']}/gop" and len(d["thay_doi"]) == 3
    kq = c.post("/api" + d["goi"]["duong"], headers=lan, json=d["goi"]["than"]).json()
    assert kq["so_lo"] == 1 and p.tim_mot("mat_hang", ma=trung) is None
    assert p.tim_mot("doanh_so", ma_mat_hang=keo["ma"])["chuoi"]["2026-11-20"] == truoc + 5
    assert any(b["so_luong"] == 9 for b in p.tim("lo_hang", ma_mat_hang=keo["ma"]))
    khac = next(m for m in p.tim("mat_hang") if m["ma_chu_hang"] != keo["ma_chu_hang"])
    assert c.post(f"/api/mat-hang/{keo['ma']}/gop", headers=lan, json={"ma_bo": khac["ma"]}).status_code == 400


def test_csv_so_tay_co_dong_tieu_de_ngan_van_doc_duoc(c):
    from may_chu import nhap_file as nf
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    tep = 'SỔ XUẤT\n\nNgày;Tên hàng;SL\n20/11/2026;Keo dua BT;12 gói\n;Keo dua BT;"1.200"\nTổng;;1212\n'.encode("utf-8")
    kh = {"bang": [{"sheet": "CSV", "loai": "doanh_so", "dong_tieu_de": 3, "cot": {"ngay": "A", "mat_hang": "B", "so_luong": "C"},
                    "dien_xuong": ["ngay"], "bo_dong_chua": ["Tổng"]}], "doi_ten": {"mat_hang": {"Keo dua BT": KEO}}}
    assert nf.tom_tat_file(p, "so.csv", tep)["sheet"][0]["dong_dau"][2] == [3, ["Ngày", "Tên hàng", "SL"]]
    r, _ = nf.xem_ke_hoach(p, "so.csv", tep, kh, pd.Timestamp(HN))
    assert r["xem"]["co_the_nhap"] and r["xem"]["doanh_so"][0]["tong"] == 1212
    assert {t["loai"] for t in r["thay_doi"]} == {"doi_so", "dien_xuong", "bo_dong", "doi_ten"}


def test_ke_hoach_ai_that_tra_nguoc_chieu_van_doc_duoc(c):
    """Kế hoạch đúng như gpt-4o-mini trả về khi thử thật (26/11/2026): cột ghi ngược {"B": "Ngày"}, tiêu đề "SL xuất",
    dau_thap_phan "." cho file Việt, tên chủ hàng thiếu phần "(chủ kho)"."""
    from may_chu import nhap_file as nf
    p = PhamVi(ung_dung._kho, "kho-ben-thanh")
    wb = Workbook()
    ws = wb.active
    ws.title = "T11"
    for r in [["SỔ XUẤT KHO THÁNG 11/2026"], [], [], ["STT", "Ngày", "Sạp", "Tên hàng", "SL xuất", "Người lấy"],
              [1, "20/11/2026", "Hùng", "keo lac me xung", "12 gói", "Hùng"], [2, None, "Lan", "Keo dua BT", "1.200", ""],
              ["", "Tổng cộng", "", "", "1212", ""]]:
        ws.append(r)
    f = io.BytesIO()
    wb.save(f)
    kh = {"bang": [{"sheet": "T11", "loai": "doanh_so", "dong_tieu_de": 4, "dang": "dai", "cot_mat_hang": [], "dien_xuong": ["B"],
                    "cot": {"A": "STT", "B": "Ngày", "C": "Sạp", "D": "Tên hàng", "E": "SL xuất", "F": "Người lấy"}, "bo_dong_chua": ["STT", "Tổng cộng"]}],
          "dinh_dang_ngay": "dmy", "dau_thap_phan": ".",
          "doi_ten": {"mat_hang": {"keo lac me xung": "Kẹo lạc / kẹo mè xửng", "Keo dua BT": KEO}, "chu_hang": {"Hùng": "Sạp anh Hùng", "Lan": "Sạp cô Lan"}}}
    r, _ = nf.xem_ke_hoach(p, "so.xlsx", f.getvalue(), kh, pd.Timestamp(HN))
    assert r["ghi_chu"] == [] and r["xem"]["co_the_nhap"], r["xem"]["loi"]
    assert {b["ten"]: b["tong"] for b in r["xem"]["doanh_so"]} == {"Kẹo lạc / kẹo mè xửng": 12, KEO: 1200}       # 1.200 là một nghìn hai trăm
    assert any(t["cu"] == "Lan" and t["moi"] == "Sạp cô Lan (chủ kho)" for t in r["thay_doi"])


def test_bang_sua_truc_tiep_sau_khi_ai_sap_xep(c, monkeypatch):
    """Bảng đã sắp xếp hiện cho người dùng sửa từng ô: lỗi chỉ về đúng ô, ô AI đổi có dấu cũ → mới, sửa xong kiểm lại bằng đúng luật
    của file mẫu, nhập thì nhật ký ghi rõ ô nào người dùng sửa tay."""
    lan = vao(c)
    monkeypatch.setattr(sxf, "lap_ke_hoach", lambda tom: {"san_sang": True, "ke_hoach": KE_HOACH})
    tep = _file_lon_xon()
    r = c.post("/api/nhap-file/ai-sap-xep", headers=lan, json=_than(tep)).json()
    ten = next(t for t in r["thay_doi"] if t["loai"] == "doi_ten" and t["cu"] == "Keo dua BT")
    x = c.post("/api/nhap-file/ke-hoach", headers=lan, json=_than(tep, ke_hoach=r["ke_hoach"], bo_qua=[ten["id"]])).json()
    assert [cot["khoa"] for cot in x["cot_bang"]["doanh_so"]][:4] == ["ngay", "chu_hang", "mat_hang", "so_luong"]
    assert KEO in x["danh_sach"]["mat_hang"] and x["danh_sach"]["chu_hang"]
    ds = {d["nguon"]: d for d in x["bang"]["doanh_so"]}
    assert set(ds) == {"So xuat T11 · dòng 4", "So xuat T11 · dòng 5", "So xuat T11 · dòng 6", "Bang ngay · dòng 2 · cột B", "Bang ngay · dòng 2 · cột C"}
    d5 = ds["So xuat T11 · dòng 5"]                                                      # ô gộp lấy ngày dòng trên, "1.200" đọc thành 1200
    assert d5["o"]["ngay"] == "20/11/2026" and d5["ai"]["ngay"]["ten_loai"] == "Lấy ô dòng trên"
    assert d5["o"]["so_luong"] == 1200 and d5["ai"]["so_luong"]["cu"] == "1.200" and d5["ai"]["mat_hang"]["moi"] == PIA
    assert "mat_hang" not in ds["So xuat T11 · dòng 4"]["ai"]                            # ghép tên bị bỏ chọn: không có dấu AI
    loi = [e for e in x["xem"]["loi"] if e.get("id") == ds["So xuat T11 · dòng 4"]["id"]]
    assert loi and loi[0]["khoa"] == "mat_hang" and loi[0]["bang"] == "doanh_so"        # lỗi chỉ về đúng ô của bảng

    # người dùng sửa tay: chọn đúng mặt hàng cho các ô 'Keo dua BT', đổi một số lượng, bỏ một dòng, thêm một dòng
    bang = x["bang"]
    for d in bang["doanh_so"]:
        if d["o"]["mat_hang"] == "Keo dua BT":
            d["o"]["mat_hang"] = KEO
    ds["So xuat T11 · dòng 6"]["o"]["so_luong"] = "8"
    bang["doanh_so"] = [d for d in bang["doanh_so"] if d["nguon"] != "Bang ngay · dòng 2 · cột C"]
    bang["doanh_so"].append({"id": "them:1", "nguon": "", "o": {"ngay": "23/11/2026", "mat_hang": PIA, "so_luong": "2,5"}})
    k = c.post("/api/nhap-file/bang/kiem", headers=lan, json={"bang": bang}).json()
    assert k["co_the_nhap"], k["loi"]
    tong = {b["ten"]: b["tong"] for b in k["doanh_so"]}
    assert tong[KEO] == 12 + 8 + 3 and tong[PIA] == 1200 + 2.5                          # '2,5' theo kiểu Việt: hai phẩy năm

    # bảng sai dạng, ô ghi công thức: không nhận / giữ là chữ
    assert c.post("/api/nhap-file/bang/kiem", headers=lan, json={"bang": {"doanh_so": "x"}}).status_code == 400
    tai = c.post("/api/nhap-file/bang/tai", headers=lan, json={"bang": {"ton_kho": [{"id": "a", "o": {"mat_hang": "=1+1", "so_luong": 3}}]}})
    from openpyxl import load_workbook
    o = load_workbook(io.BytesIO(tai.content))["Tồn kho"]["B2"]
    assert tai.status_code == 200 and o.value == "=1+1" and o.data_type == "s"

    loi_nhap = c.post("/api/nhap-file/bang/nhap", headers=lan, json=_than(tep, ke_hoach=r["ke_hoach"], bo_qua=[ten["id"]], bang=x["bang"] | {"doanh_so": [
        {"id": "z", "o": {"ngay": "20/11/2026", "mat_hang": "Không có", "so_luong": 1}}]}))
    assert loi_nhap.status_code == 400                                                   # còn lỗi: không ghi gì
    kq = c.post("/api/nhap-file/bang/nhap", headers=lan, json=_than(tep, ke_hoach=r["ke_hoach"], bo_qua=[ten["id"]], bang=bang)).json()
    assert kq["so_ngay"] >= 3 and set(kq["mat_hang_cap_nhat"]) == {KEO, PIA}
    nk = next(x for x in c.get(f"/api/lich-su?tu={HN}", headers=lan).json()["dong"] if x["hanh_dong"] == "tai_file")
    assert "sửa tay" in nk["mo_ta"] and "bỏ 1 dòng" in nk["mo_ta"] and "thêm 1 dòng" in nk["mo_ta"]
    sua = {s["o_dau"]: s for s in nk["chi_tiet"]["sua_tay"]}
    assert sua["So xuat T11 · dòng 6 · Số lượng xuất / bán"]["moi"] == "8" and sua["So xuat T11 · dòng 4 · Mặt hàng"]["moi"] == KEO


def test_ai_sap_xep_tinh_luot_va_token_that_roi_bao_muc_con_lai(c, monkeypatch):
    """AI sắp xếp file tính 1 lượt + số token thật của lần gọi, và trả về câu mức AI còn lại để giao diện hiện ngay cạnh nút.
    Các chỗ AI khác (bản tin) cũng trả mức còn lại."""
    from types import SimpleNamespace

    from tro_ly_ai import ket_noi
    lan = vao(c)
    truoc = c.get("/api/ai/trang-thai", headers=lan).json()["han_muc"]

    def gia(tom):
        ket_noi.ghi_token(SimpleNamespace(usage=SimpleNamespace(total_tokens=4321)))    # như một lần gọi OpenAI thật
        return {"san_sang": True, "ke_hoach": KE_HOACH}
    monkeypatch.setattr(sxf, "lap_ke_hoach", gia)
    r = c.post("/api/nhap-file/ai-sap-xep", headers=lan, json=_than(_file_lon_xon())).json()
    hm = r["han_muc"]
    assert hm["da_dung"] == truoc["da_dung"] + 1 and hm["token_da_dung"] == truoc["token_da_dung"] + 4321
    assert hm["muc"] in ("du", "sap_het") and "token" in hm["cau"]

    monkeypatch.setattr(ung_dung.tlw, "viet_lai", lambda yeu_cau, so_lieu, mau: {"van_ban": "Bản tin AI", "nguon": "ai"})
    bt = c.get("/api/ban-tin", headers=lan).json()
    assert bt["han_muc"]["da_dung"] == hm["da_dung"] + 1


def test_o_chu_da_la_con_so_khong_bi_liet_ke_la_cho_doi(c, monkeypatch):
    """Ô kiểu chữ "1250000" (Excel hay lưu số dạng chữ) đã là con số: không đưa vào danh sách chỗ AI đổi; "12 gói" thì vẫn đưa."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Ban"
    ws.append(["Ngày", "Tên hàng", "SL"])
    ws.append(["20/11/2026", KEO, "1250000"])
    ws.append(["21/11/2026", KEO, "12 gói"])
    f = io.BytesIO()
    wb.save(f)
    kh = {"bang": [{"sheet": "Ban", "loai": "doanh_so", "dong_tieu_de": 1, "dang": "dai", "cot": {"ngay": "A", "mat_hang": "B", "so_luong": "C"}}],
          "dinh_dang_ngay": "dmy", "dau_thap_phan": ",", "doi_ten": {}, "ghi_chu": ""}
    monkeypatch.setattr(sxf, "lap_ke_hoach", lambda tom: {"san_sang": True, "ke_hoach": kh})
    r = c.post("/api/nhap-file/ai-sap-xep", headers=vao(c), json=_than(f.getvalue())).json()
    assert [t["o_dau"] for t in r["thay_doi"] if t["loai"] == "doi_so"] == ["Ban · dòng 3 · cột C"]
