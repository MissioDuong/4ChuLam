# -*- coding: utf-8 -*-
"""Máy chủ Bánh Kẹo Chợ: vai trò, cách ly dữ liệu giữa các kho, sổ bán, tải file, vòng đời đơn hàng, quản trị, AI.
Dùng kho dữ liệu trong bộ nhớ: không đụng MongoDB, không gọi dịch vụ AI thật."""
import base64
import os

import pytest
from fastapi.testclient import TestClient

from may_chu import dich_vu as dv
from may_chu import du_lieu_mau, ung_dung
from may_chu.kho_du_lieu import KhoTep, PhamVi
from tro_ly_ai import giai_thich as gt

from conftest import DU_LIEU_THU

HOM_NAY = "2026-11-24"


@pytest.fixture(scope="module")
def c():
    cu_ngay, cu_kho = os.environ.get("SMARTSTOCK_HOM_NAY"), ung_dung._kho
    os.environ["SMARTSTOCK_HOM_NAY"] = HOM_NAY
    ung_dung._kho = KhoTep()
    du_lieu_mau.nap(ung_dung._kho)
    yield TestClient(ung_dung.app)
    ung_dung._kho = cu_kho
    if cu_ngay is None:
        os.environ.pop("SMARTSTOCK_HOM_NAY")
    else:
        os.environ["SMARTSTOCK_HOM_NAY"] = cu_ngay


def vao(c, ma):
    """Đăng nhập tài khoản mẫu bằng mật khẩu demo (admin qua cổng quản trị riêng)."""
    admin = ma == "qt-van-hanh"
    r = c.post("/api/quan-tri/dang-nhap" if admin else "/api/dang-nhap",
               json={"dinh_danh": du_lieu_mau.DINH_DANH_DEMO[ma],
                     "mat_khau": du_lieu_mau.MAT_KHAU_ADMIN_DEMO if admin else du_lieu_mau.MAT_KHAU_DEMO})
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def lan(c):
    return vao(c, "ck-lan")


def test_chua_dang_nhap_va_sai_vai_tro(c, lan):
    assert c.get("/api/tong-quan").status_code == 401
    assert c.post("/api/dang-nhap", json={"dinh_danh": "khong-co@x.vn", "mat_khau": "sai12345"}).status_code == 400
    assert c.get("/api/tong-quan", headers=vao(c, "qt-van-hanh")).status_code == 403      # quản trị không xem số liệu khách
    assert c.get("/api/quan-tri/khach", headers=lan).status_code == 403
    hung = vao(c, "ch-hung")
    assert c.get("/api/danh-muc", headers=hung).status_code == 403                         # chủ hàng chỉ được xem
    assert c.post("/api/so-ban", headers=hung, json={"dong": []}).status_code == 403


def test_tong_quan_ba_cau_va_kpi(c, lan):
    d = c.get("/api/tong-quan", headers=lan).json()
    assert d["kpi"]["so_mat_hang"] == 6 and d["su_kien"] == [{"ten": "Tết", "con_ngay": 74}]
    mau = [m["mau"] for m in d["mat_hang"]]
    assert mau == sorted(mau, key=["do", "cam", "xam", "xanh"].index)
    lac = next(m for m in d["mat_hang"] if m["ten"].startswith("Kẹo lạc"))
    assert lac["mau"] == "do" and lac["nen_dat"] and lac["cau_viec"].startswith("Nên đặt") and lac["cau_ly_do"]
    assert d["kpi"]["so_can_dat"] == sum(m["nen_dat"] for m in d["mat_hang"]) >= 2


def test_chu_hang_chi_thay_hang_cua_minh(c, lan):
    hung = vao(c, "ch-hung")
    cua_hung = c.get("/api/tong-quan", headers=hung).json()["mat_hang"]
    assert {m["ma_chu_hang"] for m in cua_hung} == {"ch-hung"} and len(cua_hung) == 2
    cua_nguoi_khac = next(m for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"] if m["ma_chu_hang"] == "ch-mai")
    assert c.get(f"/api/mat-hang/{cua_nguoi_khac['ma']}/chi-tiet", headers=hung).status_code == 404
    assert c.get(f"/api/mat-hang/{cua_hung[0]['ma']}/chi-tiet", headers=hung).status_code == 200


def test_kho_nay_khong_doc_duoc_kho_khac(c, lan):
    ma = c.get("/api/tong-quan", headers=lan).json()["mat_hang"][0]["ma"]
    minh = vao(c, "ck-minh")
    assert c.get(f"/api/mat-hang/{ma}/chi-tiet", headers=minh).status_code == 404
    assert c.put(f"/api/mat-hang/{ma}", headers=minh, json={"gia_von": 1}).status_code == 400
    assert all("Hoa" in m["ten"] for m in c.get("/api/tong-quan", headers=minh).json()["mat_hang"])
    pv = PhamVi(ung_dung._kho, "kho-hoa-da-lat")
    pv.sua("mat_hang", {"ma": pv.tim("mat_hang")[0]["ma"]}, {"ma_kho": "kho-ben-thanh", "don_vi": "bó"})
    assert len(pv.tim("mat_hang")) == 3                                                    # không chuyển được bản ghi sang kho khác


def test_chi_tiet_what_if_va_mo_phong(c, lan):
    ma = next(m["ma"] for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"] if m["ten"].startswith("Bánh quy"))
    d = c.get(f"/api/mat-hang/{ma}/chi-tiet", headers=lan).json()
    assert [w["csl"] for w in d["what_if"]] == [0.9, 0.95, 0.99]
    assert d["what_if"][0]["ss"] < d["what_if"][1]["ss"] < d["what_if"][2]["ss"]
    assert {w["ma"] for w in d["du_bao"]["wape"]} == {"ai", "mua_vu", "trung_binh"}
    assert 0 <= d["mo_phong"]["csl_thuc_te"] <= 1 and len(d["bieu_do"]["du_bao"]) == 30
    assert d["lead_time"]["nguon"] == "so_do" and d["lead_time"]["so_lan"] == 6
    cao = c.get(f"/api/mat-hang/{ma}/chi-tiet?csl=0.99", headers=lan).json()["ket_qua"]
    assert cao["ss"] > d["ket_qua"]["ss"] and cao["rop"] > d["ket_qua"]["rop"]

    # Sổ bán vài trăm ngày mà biểu đồ chỉ vẽ đoạn cuối → người dùng tưởng nhập hụt. Tóm tắt phải nói đúng cả sổ,
    # và lịch sử gửi về phải đủ dài để giao diện cho xem 1 năm / tất cả (xem `dich_vu.NGAY_BIEU_DO`).
    sb, ls = d["so_ban"], d["bieu_do"]["lich_su"]
    assert sb["so_ngay"] == len(ls) and sb["so_ngay"] > 60, sb
    assert (sb["tu"], sb["den"]) == (ls[0]["ngay"], ls[-1]["ngay"])
    assert abs(sb["tong"] - sum(r["ban"] for r in ls)) < 1e-6 and sb["tong"] > 0


def test_ghi_so_ban_tru_ton_theo_chenh_lech(c, lan):
    dong = next(x for x in c.get("/api/so-ban", headers=lan).json()["dong"] if x["ten"].startswith("Bánh pía"))
    assert dong["ton_kho"] == 66 and dong["so_luong"] is None

    def ghi(sl):
        return c.post("/api/so-ban", headers=lan, json={"ngay": HOM_NAY, "dong": [{"ma": dong["ma"], "so_luong": sl}]})

    def ton():
        return next(x for x in c.get("/api/so-ban", headers=lan).json()["dong"] if x["ma"] == dong["ma"])["ton_kho"]

    assert ghi(30).json() == {"so_dong": 1} and ton() == 36
    lo = [b for b in c.get("/api/lo-hang", headers=lan).json() if b["ma_mat_hang"] == dong["ma"]]
    assert [b["so_luong"] for b in lo] == [36]                                             # lô gần hết hạn (26) bị trừ hết trước
    assert ghi(20).status_code == 200 and ton() == 46                                      # ghi lại: chỉ trả phần chênh
    assert ghi(-1).status_code == 400
    assert c.post("/api/so-ban", headers=lan, json={"ngay": "2030-01-01", "dong": []}).status_code == 400


def test_mat_hang_kiem_tra_va_bao_loi_tieng_viet(c, lan):
    dm = c.get("/api/danh-muc", headers=lan).json()
    goc = {"ten": "Kẹo thử", "ma_chu_hang": dm["chu_hang"][0]["ma"], "ma_ncc": dm["nha_cung_cap"][0]["ma"], "gia_von": 5000}
    r = c.post("/api/mat-hang", headers=lan, json=dict(goc, gia_von=-1))
    assert r.status_code == 400 and "Giá vốn" in r.json()["loi"]
    assert c.post("/api/mat-hang", headers=lan, json=dict(goc, uoc_luong=[9, 5, 1])).status_code == 400
    ma = c.post("/api/mat-hang", headers=lan, json=dict(goc, uoc_luong=[2, 5, 9])).json()["ma"]
    assert c.post("/api/mat-hang", headers=lan, json=goc).status_code == 400               # trùng tên
    moi = next(m for m in c.get("/api/tong-quan", headers=lan).json()["mat_hang"] if m["ma"] == ma)
    assert moi["co_du_lieu"] and moi["mo_hinh"] == "khoi_dong" and moi["mau"] == "do"
    assert c.delete(f"/api/mat-hang/{ma}", headers=lan).status_code == 200
    assert c.delete(f"/api/chu-hang/{dm['chu_hang'][0]['ma']}", headers=lan).status_code == 400   # còn hàng thì không xoá


def test_tai_file_doanh_so(c):
    het = c.post("/api/nha-cung-cap", headers=vao(c, "ck-sau"), json={"ten": "Đại lý"})        # gói dùng thử đã hết hạn: chỉ xem
    assert het.status_code == 403 and het.json()["can_nang_cap"]
    r = c.post("/api/dang-ky", json={"ten": "Chị Tư", "ten_kho": "Tạp hoá chị Tư", "nganh": "banh_keo",
                                     "dinh_danh": "chitu@vi-du.vn", "mat_khau": "matkhau123"})
    sau = {"Authorization": "Bearer " + r.json()["token"]}                                  # kho mới đăng ký: gói dùng thử còn hạn
    ma_kho = r.json()["tai_khoan"]["kho"]["ma_kho"]
    assert c.get("/api/tong-quan", headers=sau).status_code == 403                          # chờ admin duyệt mới dùng được
    assert c.post(f"/api/quan-tri/tai-khoan/{ma_kho}/duyet", headers=vao(c, "qt-van-hanh")).status_code == 200

    def gui(ten, noi_dung):
        return c.post("/api/doanh-so/tai-len", headers=sau, json={"ten_file": ten, "noi_dung_b64": base64.b64encode(noi_dung).decode()})

    with open(os.path.join(DU_LIEU_THU, "doanh_so_thu.csv"), "rb") as f:
        tep = f.read()
    assert gui("doanh_so.csv", tep).status_code == 400                                     # chưa có nhà cung cấp
    assert c.post("/api/nha-cung-cap", headers=sau, json={"ten": "Đại lý", "lead_time_ngay": 2}).status_code == 200
    r = gui("doanh_so.csv", tep).json()
    assert r["so_ngay"] >= 365 and len(r["mat_hang_moi"]) == 8 and any("MẶC ĐỊNH" in x for x in r["canh_bao"])
    assert all(m["can_bo_sung"] for m in c.get("/api/danh-muc", headers=sau).json()["mat_hang"])
    loi = gui("xau.csv", "ngay,mat_hang,so_luong_ban\n2026-01-01,Kẹo,abc\n".encode())
    assert loi.status_code == 400 and "không phải số" in loi.json()["loi"]
    assert "ít nhất 60 ngày" in gui("ngan.csv", "ngay,Kẹo\n2026-01-01,5\n2026-01-02,6\n".encode()).json()["loi"]


def test_vong_doi_don_hang_va_cong_nha_cung_cap(c, lan):
    assert c.post("/api/don-hang/tao-nhap", headers=lan).json()["so_don"] >= 1
    nhap = next(d for d in c.get("/api/don-hang", headers=lan).json() if d["trang_thai"] == "nhap")
    mh = nhap["dong"][0]["ma_mat_hang"]
    assert c.put(f"/api/don-hang/{nhap['ma']}", headers=lan, json={"so_luong": {mh: 50}}).status_code == 200
    if nhap["dong"][0]["duyet"] != "kho":                                                # hàng của chủ sạp: gửi duyệt, chủ sạp báo qua điện thoại
        assert c.post("/api/don-hang/gui-duyet", headers=lan, json={}).status_code == 200
        assert c.post(f"/api/don-hang/{nhap['ma']}/ghi-thay", headers=lan, json={"ma_mat_hang": mh, "quyet_dinh": "dong_y"}).json()["so_luong"] == 50
    dat = c.post(f"/api/don-hang/{nhap['ma']}/dat", headers=lan).json()
    assert dat["trang_thai"] == "da_dat" and dat["ngay_dat"] == HOM_NAY and len(dat["ma_lien_ket"]) > 15
    assert c.post(f"/api/don-hang/{nhap['ma']}/dat", headers=lan).status_code == 400       # không đặt hai lần
    ct = c.get(f"/api/mat-hang/{mh}/chi-tiet", headers=lan).json()
    assert ct["ket_qua"]["hang_dang_ve"] == 50
    so_lan = ct["lead_time"]["so_lan"]

    cong = c.get(f"/api/ncc/{dat['ma_lien_ket']}").json()                                  # không cần đăng nhập
    assert "don_gia" not in str(cong) and cong["dong"][0]["so_luong"] == 50
    assert c.get("/api/ncc/sai-lien-ket").status_code == 400
    assert c.post(f"/api/ncc/{dat['ma_lien_ket']}/xac-nhan", json={"ngay_giao": "2026-11-01"}).status_code == 400
    xn = c.post(f"/api/ncc/{dat['ma_lien_ket']}/xac-nhan", json={"ngay_giao": "2026-11-26", "ghi_chu": "giao sáng"}).json()
    assert xn["trang_thai"] == "ncc_xac_nhan" and xn["ngay_giao_du_kien"] == "2026-11-26"

    assert c.post(f"/api/don-hang/{nhap['ma']}/nhan", headers=lan, json={"ngay_ve": "2027-01-01"}).status_code == 400
    assert c.post(f"/api/don-hang/{nhap['ma']}/nhan", headers=lan, json={"ngay_ve": HOM_NAY}).status_code == 200
    sau = c.get(f"/api/mat-hang/{mh}/chi-tiet", headers=lan).json()
    assert sau["ket_qua"]["hang_dang_ve"] == 0 and any(b["so_luong"] == 50 for b in sau["lo"])
    assert sau["lead_time"]["so_lan"] == so_lan + 1                                        # thêm một số đo ngày hàng về


def test_quan_tri_chi_thay_goi_va_gia_han(c):
    qt = vao(c, "qt-van-hanh")
    ds = c.get("/api/quan-tri/khach", headers=qt).json()["khach"]
    mau = [k for k in ds if k["ma_kho"] in ("kho-chi-sau", "kho-hoa-da-lat", "kho-ben-thanh")]
    assert [k["trang_thai"] for k in mau] == ["het_han", "sap_het", "con_han"]
    assert not {"gia_tri_ton", "doanh_so", "gia_von"} & set(ds[0])
    moi = c.post("/api/quan-tri/khach/kho-chi-sau/gia-han", headers=qt, json={"so_thang": 3}).json()["ngay_het_han"]
    assert moi == "2027-02-24"                                                             # đã hết hạn: tính từ hôm nay
    assert c.post("/api/quan-tri/khach/kho-chi-sau/gia-han", headers=qt, json={"so_thang": 0}).status_code == 400


class _TinNhan:
    content = '{"ung_vien": [{"ma": "a", "do_chac_chan": 0.93}], "chu_tren_nhan": "KẸO DỪA"}'


def test_ai_trang_thai_khi_chua_co_khoa_va_tra_ma_vach(c, lan, monkeypatch):
    monkeypatch.setattr(gt.tl, "doc_cau_hinh", lambda: (None, "gia"))
    ts = c.get("/api/ai/trang-thai", headers=lan).json()
    assert (ts["san_sang"], ts["mo_hinh"], ts["co_trong_goi"]) == (False, None, True)
    assert ts["han_muc"]["muc"] in ("du", "sap_het", "het") and ts["han_muc"]["cau"]      # mức AI hiện ngay ở bảng trợ lý
    assert c.post("/api/nhan-dien", headers=lan, json={"anh_b64": "AAAA"}).status_code in (404, 405)     # đã bỏ chụp ảnh
    mh = c.get("/api/danh-muc", headers=lan).json()["mat_hang"][0]
    assert c.put(f"/api/mat-hang/{mh['ma']}", headers=lan, json={"ma_vach": "8934563138165"}).status_code == 200
    r = c.get("/api/ma-vach/8934563138165", headers=lan).json()
    assert [m["ma"] for m in r["mat_hang"]] == [mh["ma"]] and r["mat_hang"][0]["ten_chu_hang"]
    assert c.get("/api/ma-vach/0000", headers=lan).json()["mat_hang"] == []
    khac = [m for m in c.get("/api/danh-muc", headers=lan).json()["mat_hang"] if m["ma_chu_hang"] == mh["ma_chu_hang"] and m["ma"] != mh["ma"]][0]
    r = c.put(f"/api/mat-hang/{khac['ma']}", headers=lan, json={"ma_vach": "8934563138165"})       # trùng mã trong cùng chủ hàng
    assert r.status_code == 400 and "đã dùng" in r.json()["loi"]
    assert c.put(f"/api/mat-hang/{khac['ma']}", headers=lan, json={"ma_vach": "ab"}).status_code == 400


def test_ham_sach_va_ngay(c):
    assert dv.sach({"a": float("nan"), "b": dv.doc_ngay("2026-01-05")}) == {"a": None, "b": "2026-01-05"}
    with pytest.raises(dv.LoiNhap):
        dv.doc_ngay("hôm qua")


def test_hang_qua_han_khong_duoc_tinh_la_hang_ban_duoc(c, lan):
    """Lô đã quá hạn nằm trong sổ nhưng không bán được: không tính vào tồn, không được dùng để nói 'chưa cần đặt',
    và ghi số bán không trừ vào nó (trừ vào đó là app tự ghi nhận đã bán hàng hỏng)."""
    import pandas as pd

    pv, hn = PhamVi(ung_dung._kho, "kho-ben-thanh"), pd.Timestamp(HOM_NAY)
    mh = pv.tim("mat_hang")[0]
    pv.xoa("lo_hang", ma_mat_hang=mh["ma"])
    pv.them("lo_hang", {"ma": "lo-qh", "ma_mat_hang": mh["ma"], "so_luong": 500,
                        "han_su_dung": dv.chuoi_ngay(hn - pd.Timedelta(days=10)), "ngay_nhap": "2026-10-01"})
    pv.them("lo_hang", {"ma": "lo-tot", "ma_mat_hang": mh["ma"], "so_luong": 10,
                        "han_su_dung": dv.chuoi_ngay(hn + pd.Timedelta(days=60)), "ngay_nhap": "2026-11-01"})

    r = next(x for x in dv.tong_quan(pv, hn)["mat_hang"] if x["ma"] == mh["ma"])
    assert r["ton_kho"] == 10 and r["ton_qua_han"] == 500        # 500 gói hỏng không phải là hàng bán được
    assert r["nen_dat"] is True and r["mau"] == "do"
    assert any("quá hạn" in c for c in r["canh_bao"])

    dv.ghi_so_ban(pv, dv.chuoi_ngay(hn), [{"ma": mh["ma"], "so_luong": 4}], hn)
    con = {b["ma"]: b["so_luong"] for b in dv.lo_cua(pv, mh["ma"])}
    assert con["lo-qh"] == 500 and con["lo-tot"] == 6           # chỉ trừ lô còn hạn


def test_het_token_ai_thi_khoa_moi_tinh_nang_ai(c, lan, monkeypatch):
    """Hạn mức AI của gói tính theo TOKEN thật: hết token là khoá trợ lý, giải thích, bản tin AI (dù còn lượt),
    và token của mỗi lượt được cộng đúng vào tháng đó."""
    from may_chu import goi_dich_vu as gdv
    from tro_ly_ai import giai_thich as gt_, ket_noi

    monkeypatch.setattr(gt_, "trang_thai", lambda: (True, "gia"))         # coi như đã có khoá AI
    k = ung_dung._kho.tim_mot("khach", ma_kho="kho-ben-thanh")
    hn = dv.hom_nay()
    gh = gdv.GOI[k["goi"]]["token_ai"]
    dau = gdv.luot_ai(ung_dung._kho, k, hn)
    assert gh and dau["token_gioi_han"] == gh and dau["token_con"] == gh - dau["token_da_dung"]

    ket_noi.dat_lai_token()                                               # một lượt tiêu 1.234 token
    ket_noi.ghi_token(type("R", (), {"usage": type("U", (), {"total_tokens": 1234})()})())
    gdv.ghi_token_ai(ung_dung._kho, k, hn, ket_noi.token_da_dung())
    assert gdv.luot_ai(ung_dung._kho, k, hn)["token_da_dung"] == dau["token_da_dung"] + 1234

    hm = c.get("/api/ai/trang-thai", headers=lan).json()["han_muc"]       # người dùng thấy mức còn lại ngay ở bảng trợ lý
    assert hm["muc"] == "du" and "lượt hỏi" in hm["cau"] and "token" in hm["cau"]

    gdv.ghi_token_ai(ung_dung._kho, k, hn, gh)                            # dùng hết hạn mức
    assert gdv.luot_ai(ung_dung._kho, k, hn)["token_con"] == 0
    r = c.post("/api/ai/chat", headers=lan, json={"cau_hoi": "hôm nay cần làm gì?"}).json()
    assert r["san_sang"] is False and "token" in r["loi"]
    assert r["han_muc"]["muc"] == "het" and "mở lại ngày" in r["han_muc"]["cau"]
    assert c.get("/api/ai/trang-thai", headers=lan).json()["han_muc"]["muc"] == "het"
    mh = c.get("/api/danh-muc", headers=lan).json()["mat_hang"][0]
    r = c.post("/api/ai/giai-thich", headers=lan, json={"ma": mh["ma"]})
    assert r.status_code == 403 and "token" in r.json()["loi"]
    bt = c.get("/api/ban-tin", headers=lan).json()
    assert bt["nguon"] == "mau" and "token" in bt.get("loi", "")          # bản tin vẫn ra, bằng câu mẫu
    assert c.get("/api/tong-quan", headers=lan).status_code == 200        # các màn hình khác không bị ảnh hưởng
