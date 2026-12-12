# -*- coding: utf-8 -*-
"""Trợ lý AI của bản web (V1.2): gọi công cụ đọc, đề xuất KHÔNG ghi dữ liệu, admin không có công cụ đọc số liệu kinh doanh,
câu mẫu dự phòng khi không có AI. Dùng client giả: không gọi dịch vụ AI thật."""
import json
import os
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from may_chu import cong_cu_ai as cc
from may_chu import dich_vu as dv
from may_chu import du_lieu_mau, ung_dung
from may_chu.kho_du_lieu import KhoTep, PhamVi
from tro_ly_ai import ket_noi as tl
from tro_ly_ai import tro_ly_web as tlw


class ClientKichBan:
    """Client giả: mỗi lượt trả lời theo kịch bản; một bước là list (tên công cụ, tham số) hoặc chuỗi trả lời cuối."""

    def __init__(self, kich_ban):
        self.kich_ban, self.da_gui = list(kich_ban), []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kw):
        self.da_gui.append(kw)
        buoc = self.kich_ban.pop(0)
        if isinstance(buoc, str):
            msg = NS(content=buoc, tool_calls=None)
        else:
            msg = NS(content="", tool_calls=[NS(id=f"c{i}", function=NS(name=ten, arguments=json.dumps(ts, ensure_ascii=False)))
                                              for i, (ten, ts) in enumerate(buoc)])
        return NS(choices=[NS(message=msg)])


@pytest.fixture(scope="module")
def kho():
    cu = os.environ.get("SMARTSTOCK_HOM_NAY")
    os.environ["SMARTSTOCK_HOM_NAY"] = "2026-11-24"
    k = KhoTep()
    du_lieu_mau.nap(k)
    yield k
    if cu is None:
        os.environ.pop("SMARTSTOCK_HOM_NAY")
    else:
        os.environ["SMARTSTOCK_HOM_NAY"] = cu


def test_tim_theo_ten_bo_dau_va_bao_mo_ho():
    ds = [{"ten": "Bánh pía (hộp)"}, {"ten": "Bánh trung thu (cái)"}, {"ten": "Kẹo dừa"}]
    assert cc.tim_theo_ten(ds, "banh pia", "mặt hàng")["ten"] == "Bánh pía (hộp)"
    with pytest.raises(dv.LoiNhap, match="Có nhiều"):
        cc.tim_theo_ten(ds, "bánh", "mặt hàng")
    with pytest.raises(dv.LoiNhap, match="Có phải: Kẹo dừa"):
        cc.tim_theo_ten(ds, "keo dua ben tre", "mặt hàng")


def test_chat_goi_cong_cu_doc_va_de_xuat_khong_ghi(kho):
    pv, hn = PhamVi(kho, "kho-ben-thanh"), dv.hom_nay()
    cong_cu = cc.CongCuKho(pv, hn, "Cô Lan", "Kho Bến Thành", "http://may")
    so_ban_truoc = json.dumps(pv.tim("doanh_so"), sort_keys=True)
    client = ClientKichBan([
        [("danh_sach_mat_hang", {"loc": "can_dat"})],
        [("de_xuat_ghi_so_ban", {"dong": [{"mat_hang": "banh pia", "so_luong": 20, "het_hang": True}]}), ("de_xuat_tao_don_nhap", {})],
        "Bạn bấm Xác nhận trên thẻ bên dưới để ghi.",
    ])
    kq = tlw.tro_ly("kho", [], "hôm nay bán 20 hộp pía, hết hàng; gộp đơn luôn", cong_cu.thuc_thi, "Kho: X", "2026-11-24",
                    client=client, mo_hinh="gia")
    assert kq["san_sang"] and "Xác nhận" in kq["tra_loi"]
    loai = [d["loai"] for d in kq["de_xuat"]]
    assert loai == ["ghi_so_ban", "tao_don_nhap"]
    ghi = kq["de_xuat"][0]["goi"]
    assert ghi["duong"] == "/so-ban" and ghi["than"]["dong"][0]["so_luong"] == 20 and ghi["than"]["dong"][0]["het_hang"] is True
    assert json.dumps(pv.tim("doanh_so"), sort_keys=True) == so_ban_truoc               # chưa ghi gì
    tool_msg = [m for m in client.da_gui[1]["messages"] if m["role"] == "tool"][0]
    assert json.loads(tool_msg["content"])["so_mat_hang"] >= 0                          # AI nhận số liệu từ công cụ
    ten_cc = {d["function"]["name"] for d in client.da_gui[0]["tools"]}
    assert "de_xuat_nhan_hang" in ten_cc and not any(t.startswith(("sua_", "ghi_", "xoa_")) for t in ten_cc)


def test_cong_cu_bao_loi_de_ai_hoi_lai(kho):
    cong_cu = cc.CongCuKho(PhamVi(kho, "kho-ben-thanh"), dv.hom_nay())
    client = ClientKichBan([[("chi_tiet_mat_hang", {"mat_hang": "bánh"})], "Bạn muốn hỏi bánh nào?"])
    kq = tlw.tro_ly("kho", [], "bánh còn bao nhiêu", cong_cu.thuc_thi, "", "2026-11-24", client=client, mo_hinh="gia")
    loi = json.loads([m for m in client.da_gui[1]["messages"] if m["role"] == "tool"][0]["content"])["loi"]
    assert "Có nhiều" in loi and kq["de_xuat"] == []
    with pytest.raises(dv.LoiNhap):
        cong_cu.de_xuat_ghi_so_ban([{"mat_hang": "Bánh pía (hộp)", "so_luong": 5}], ngay="2026-12-31")   # ngày tương lai


def test_admin_chi_co_cong_cu_ve_goi(kho):
    ten = {d["function"]["name"] for d in tlw.CONG_CU_QUAN_TRI}
    assert ten == {"thong_ke_dich_vu", "danh_sach_khach", "yeu_cau_thanh_toan", "soan_tin_nhac_gia_han"}
    qt = cc.CongCuQuanTri(kho, dv.hom_nay())
    assert qt.thuc_thi("chi_tiet_mat_hang", {"mat_hang": "pía"})["loi"].startswith("Không có công cụ")
    ds = qt.thuc_thi("danh_sach_khach", {"loc": "het_han"})["khach"]
    assert [k["ten"] for k in ds] == ["Tạp hoá chị Sáu"] and not {"gia_tri_ton", "doanh_so", "gia_von"} & set(ds[0])
    tin = qt.thuc_thi("soan_tin_nhac_gia_han", {"khach": "chi sau"})["tin_nhan"]
    assert "đã hết hạn" in tin and "199.000 đ/tháng" in tin


def test_khong_co_khoa_thi_du_phong(kho, monkeypatch):
    monkeypatch.setattr(tl, "doc_cau_hinh", lambda: (None, "gia"))
    assert tlw.tro_ly("kho", [], "chào", lambda *a: {}, "", "2026-11-24")["san_sang"] is False
    kq = tlw.viet_lai("viết", {"a": 1}, "BẢN MẪU")
    assert kq == {"van_ban": "BẢN MẪU", "nguon": "mau"}
    tq = dv.tong_quan(PhamVi(kho, "kho-ben-thanh"), dv.hom_nay())
    bt = cc.ban_tin_mau(tq)
    assert bt.startswith("Hôm nay 24/11:") and "mặt hàng nên đặt" in bt


class _ClientLoi:
    chat = NS(completions=NS(create=lambda **kw: (_ for _ in ()).throw(RuntimeError("Error code: 429 insufficient_quota"))))


def test_loi_dich_vu_ai_tra_ban_mau():
    kq = tlw.viet_lai("viết", {}, "MẪU", client=_ClientLoi, mo_hinh="gia")
    assert kq["van_ban"] == "MẪU" and kq["nguon"] == "mau" and kq["loi"]
    assert tlw.tro_ly("kho", [], "x", lambda *a: {}, "", "", client=_ClientLoi, mo_hinh="gia")["san_sang"] is False


def test_api_ban_tin_chat_va_soan_tin(kho, monkeypatch):
    cu = ung_dung._kho
    ung_dung._kho = kho
    try:
        c = TestClient(ung_dung.app)
        lan = {"Authorization": "Bearer " + c.post("/api/dang-nhap", json={"dinh_danh": "lan@smartstock.demo", "mat_khau": "demo1234"}).json()["token"]}
        hung = {"Authorization": "Bearer " + c.post("/api/dang-nhap", json={"dinh_danh": "hung@smartstock.demo", "mat_khau": "demo1234"}).json()["token"]}
        monkeypatch.setattr(tl, "doc_cau_hinh", lambda: (None, "gia"))
        bt = c.get("/api/ban-tin", headers=lan).json()
        assert bt["nguon"] == "mau" and bt["van_ban"].startswith("Hôm nay")
        assert c.post("/api/ai/chat", headers=lan, json={"cau_hoi": "chào"}).json()["san_sang"] is False
        assert c.post("/api/ai/chat", headers=hung, json={"cau_hoi": "chào"}).status_code == 403             # chủ hàng không có AI
        assert c.get("/api/ban-tin", headers=hung).status_code == 403
        don = next(d for d in c.get("/api/don-hang", headers=lan).json() if d["trang_thai"] == "da_dat")
        tin = c.post(f"/api/don-hang/{don['ma']}/soan-tin", headers=lan).json()
        assert tin["nguon"] == "mau" and "/#/ncc/" in tin["van_ban"] and "Mứt Tết" in tin["van_ban"]

        client = ClientKichBan(["Bản tin AI: đặt pía hôm nay."])
        monkeypatch.setattr(tlw, "client_mac_dinh", lambda: (client, "gia"))
        bt = c.get("/api/ban-tin", headers=lan).json()
        assert {k: bt[k] for k in ("van_ban", "nguon", "ngay")} == {"van_ban": "Bản tin AI: đặt pía hôm nay.", "nguon": "ai", "ngay": "2026-11-24"}
        assert bt["han_muc"]["muc"] in ("du", "sap_het") and bt["han_muc"]["cau"]                # mức AI còn lại hiện ngay dưới bản tin
        assert c.get("/api/ban-tin", headers=lan).json()["nguon"] == "ai"            # lấy bản đã lưu, không gọi AI lần hai
        assert client.kich_ban == [] and len(client.da_gui) == 1
    finally:
        ung_dung._kho = cu
