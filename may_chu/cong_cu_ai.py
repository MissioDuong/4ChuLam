# -*- coding: utf-8 -*-
"""
CÔNG CỤ CHO TRỢ LÝ AI (máy chủ thực thi) + CÂU MẪU DỰ PHÒNG khi không có AI.

  CongCuKho(pv, hn, ...)    : công cụ đọc số liệu của MỘT kho (qua PhamVi) và tạo thẻ ĐỀ XUẤT thao tác.
                              Thẻ đề xuất chứa đúng đường dẫn API sẽ gọi khi người dùng bấm "Xác nhận"; ở đây không ghi gì.
  CongCuQuanTri(kho, hn)    : công cụ của admin, chỉ đọc thông tin GÓI (goi_dich_vu), không đọc số liệu kinh doanh.
  ban_tin_mau / tin_dat_hang_mau / tin_nhac_gia_han_mau : câu mẫu theo quy tắc, dùng khi không có AI và làm "bản mẫu" cho AI.

Không import FastAPI (kiểm thử bằng hàm thường). Số liệu lấy từ dich_vu.tong_quan / ds_don, không tính lại.
"""
import difflib
import hashlib
import json
import unicodedata

import pandas as pd

from . import dich_vu as dv
from . import goi_dich_vu as gdv


def _chuan(s):
    """Bỏ dấu, viết thường: để "banh pia" khớp "Bánh pía (hộp)"."""
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d"))
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").split())


def tim_theo_ten(ds, ten, nhan, khoa="ten"):
    q = _chuan(ten)
    if not q:
        raise dv.LoiNhap(f"Cần nói rõ {nhan} nào.")
    trung = [x for x in ds if _chuan(x[khoa]) == q] or [x for x in ds if q in _chuan(x[khoa])]
    if len(trung) == 1:
        return trung[0]
    if len(trung) > 1:
        raise dv.LoiNhap(f"Có nhiều {nhan} khớp “{ten}”: " + ", ".join(x[khoa] for x in trung[:5]) + ". Hãy nói rõ hơn.")
    gan = difflib.get_close_matches(q, [_chuan(x[khoa]) for x in ds], n=3, cutoff=0.5)
    goi_y = [x[khoa] for x in ds if _chuan(x[khoa]) in gan]
    raise dv.LoiNhap(f"Không tìm thấy {nhan} “{ten}”." + (f" Có phải: {', '.join(goi_y)}?" if goi_y else ""))


def _gon(r):
    """Một dòng mặt hàng rút gọn cho AI (chỉ số liệu đã tính sẵn)."""
    giu = ["ten", "don_vi", "ten_chu_hang", "ten_ncc", "mau", "ton_kho", "hang_dang_ve", "so_ngay_du_ban", "nen_dat", "so_luong_dat",
           "tien_dat", "ngay_dat_muon_nhat", "cau_tinh_trang", "cau_viec", "cau_ly_do", "luong_sap_het_han", "tien_co_the_mat", "canh_bao"]
    ra = {k: r.get(k) for k in giu if k in r}
    if r.get("viec_xu_ly"):
        ra["viec_can_lam"] = [v["nhan"] for v in r["viec_xu_ly"]]          # đúng chữ trên nút ở màn hình, để AI chỉ người dùng bấm
    return ra


def _de_xuat(loai, mo_ta, phuong_thuc, duong, than=None, thay_doi=None, canh_bao=None):
    """Thẻ đề xuất: chưa ghi gì. thay_doi = [{o_dau, muc, cu, moi}]: giao diện hiện bảng "Ở đâu · Mục · Cũ → Mới" trước nút Xác nhận.
    canh_bao = [{truong, cau}]: điểm hợp lệ nhưng hay do gõ nhầm, hiện ngay trên thẻ; người dùng đã thấy nên bấm Xác nhận là đồng ý luôn
    (thân gửi kèm xac_nhan_canh_bao)."""
    than = dict(than or {})
    if canh_bao:
        than["xac_nhan_canh_bao"] = True
    return {"de_xuat": {"loai": loai, "mo_ta": mo_ta, "thay_doi": thay_doi or [], "canh_bao": [c["cau"] for c in canh_bao or []],
                        "goi": {"phuong_thuc": phuong_thuc, "duong": duong, "than": than}}}


TRUONG_SUA = {"gia_von": "Giá vốn (đ)", "gia_ban": "Giá bán (đ)", "han_dung_ngay": "Hạn dùng (ngày)", "quy_cach": "Quy cách",
              "don_vi": "Đơn vị", "ma_vach": "Mã vạch", "ma_chu_hang": "Chủ hàng", "ma_ncc": "Nhà cung cấp", "muc_phuc_vu": "Mức yên tâm"}


def _hien(k, v, ten_ch, ten_ncc):
    if v in (None, ""):
        return "trống"
    if k == "ma_chu_hang":
        return ten_ch.get(v, v)
    if k == "ma_ncc":
        return ten_ncc.get(v, v)
    if k == "muc_phuc_vu":
        return f"{float(v) * 100:g}%"
    return dv._so_gon(v) if isinstance(v, (int, float)) and k in ("gia_von", "gia_ban") else v


# ------------------------------------------------------------------ câu mẫu (không cần AI)
KPI_BAN_TIN = ("so_can_dat", "tien_can_dat", "so_nguy_cap", "so_sap_het_han", "tien_co_the_mat")   # các số bản tin nói tới



def ban_tin_mau(tq, viec=None):
    """viec: dich_vu.viec_dang_cho (yêu cầu của chủ sạp, đề xuất chờ duyệt) để nhắc lên đầu bản tin."""
    hn, k = pd.Timestamp(tq["hom_nay"]), tq["kpi"]
    can = [m for m in tq["mat_hang"] if m.get("co_du_lieu") and m["mau"] in ("do", "cam")]
    dong = [f"Hôm nay {dv.ngay_vn(hn)}: {k['so_can_dat']} mặt hàng nên đặt"
            + (f" (khoảng {dv._so_gon(k['tien_can_dat'])} đ)" if k.get("tien_can_dat") else "")
            + f", {k['so_nguy_cap']} mặt hàng đã hết hoặc dưới mức dự phòng."]
    viec = viec or {}
    if viec.get("yeu_cau_cho"):
        yc = viec["yeu_cau_cho"]
        dong.append(f"• {len(yc)} yêu cầu của chủ sạp chờ bạn trả lời (đầu màn hình Tình trạng kho)"
                    + (f", lâu nhất {yc[0]['so_ngay_cho']} ngày" if yc[0]["so_ngay_cho"] >= 1 else "") + ".")
    if viec.get("de_xuat_cho"):
        qua = [x for x in viec["de_xuat_cho"] if x["qua_han"]]
        dong.append(f"• {len(viec['de_xuat_cho'])} đề xuất nhập hàng đang chờ chủ sạp duyệt"
                    + (f", {len(qua)} dòng đã tới ngày đặt chậm nhất: nhắc hoặc gọi điện rồi ghi thay" if qua else "") + ".")
    if viec.get("so_dong_chua_gui"):
        dong.append(f"• {viec['so_dong_chua_gui']} dòng đơn nháp của chủ sạp chưa gửi duyệt (màn hình Đơn hàng).")
    dong += [f"• {m['ten']}: {m['cau_viec']}." for m in can[:4]]
    if len(can) > 4:
        dong.append(f"• Và {len(can) - 4} mặt hàng khác ở màn hình Khuyến nghị đặt hàng.")
    if k["so_sap_het_han"]:
        dong.append(f"• {k['so_sap_het_han']} mặt hàng có lô sắp hết hạn"
                    + (f", có thể mất khoảng {dv._so_gon(k['tien_co_the_mat'])} đ" if k["tien_co_the_mat"] >= 1000 else "")
                    + ": bày ra trước hoặc bán kèm.")
    chua_ghi = max((m.get("so_ngay_chua_ghi") or 0 for m in tq["mat_hang"]), default=0)
    if chua_ghi >= 2:
        dong.append(f"• Đã {chua_ghi} ngày chưa ghi số bán: hãy ghi để tồn kho trong sổ còn đúng.")
    dong += [f"• {s['ten']} còn {s['con_ngay']} ngày: dự báo đã tính mức bán tăng." for s in tq["su_kien"][:2]]
    if not can and not k["so_sap_het_han"] and not viec.get("yeu_cau_cho") and not viec.get("de_xuat_cho"):
        dong.append("Kho đang ổn, chưa có mặt hàng nào cần đặt hôm nay.")
    return "\n".join(dong)


def tin_dat_hang_mau(don, ten_nguoi, ten_kho, lien_ket):
    return (f"Chào anh/chị {don['ten_ncc']}, em là {ten_nguoi} ({ten_kho}). Em gửi đơn đặt hàng ngày {dv.ngay_vn(don['ngay_dat'])}:\n"
            + "\n".join(f"- {x['ten']}: {dv._so_gon(x['so_luong'])} {x.get('don_vi') or ''}".rstrip() for x in don["dong"])
            + (f"\nAnh/chị xác nhận và báo ngày giao giúp em ở đây: {lien_ket}" if lien_ket else "\nAnh/chị xác nhận và báo ngày giao giúp em nhé.")
            + "\nEm cảm ơn!")


def tin_nhac_gia_han_mau(k):
    het = pd.Timestamp(k["ngay_het_han"]).strftime("%d/%m/%Y")
    co_ban, nang_cao = gdv.GOI["co_ban"]["gia_thang"], gdv.GOI["nang_cao"]["gia_thang"]
    return (f"Chào {k.get('chu') or 'anh/chị'}, gói {k['ten_goi']} của {k['ten']} {'đã hết hạn' if k['con_ngay'] < 0 else 'sẽ hết hạn'} "
            f"ngày {het}. Để tiếp tục nhận gợi ý đặt hàng mỗi ngày, anh/chị vào Bánh Kẹo Chợ › Gói dịch vụ để gia hạn "
            f"(Cơ bản {dv._so_gon(co_ban)} đ/tháng, Nâng cao {dv._so_gon(nang_cao)} đ/tháng; trả 12 tháng chỉ tính 10 tháng). "
            "Cần hỗ trợ anh/chị cứ nhắn lại. Cảm ơn anh/chị!")


def dau_van_tay(du_lieu):
    return hashlib.sha1(json.dumps(du_lieu, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ công cụ của người quản lý kho
class CongCuKho:
    def __init__(self, pv, hn, ten_nguoi="", ten_kho="", goc_url=""):
        self.pv, self.hn, self.ten_nguoi, self.ten_kho, self.goc_url = pv, hn, ten_nguoi, ten_kho, goc_url.rstrip("/")
        self._tq = self._don = None

    @property
    def tq(self):
        if self._tq is None:
            self._tq = dv.tong_quan(self.pv, self.hn)
        return self._tq

    @property
    def don(self):
        if self._don is None:
            self._don = dv.sach(dv.ds_don(self.pv, self.hn))
        return self._don

    def thuc_thi(self, ten, ts):
        ham = getattr(self, ten, None)
        if ten.startswith("_") or ham is None or ten in ("thuc_thi", "tq", "don"):
            return {"loi": f"Không có công cụ {ten}."}
        return ham(**{k: v for k, v in (ts or {}).items() if k in ham.__code__.co_varnames})

    # --- đọc
    def tong_quan_kho(self):
        v = dv.viec_dang_cho(self.pv, self.hn)
        return {"kpi": self.tq["kpi"], "su_kien": self.tq["su_kien"], "nganh": self.tq["nganh"]["ten"],
                "yeu_cau_chu_sap_cho_tra_loi": len(v["yeu_cau_cho"]), "de_xuat_cho_chu_sap_duyet": len(v["de_xuat_cho"]),
                "de_xuat_qua_ngay_dat": sum(x["qua_han"] for x in v["de_xuat_cho"]), "dong_chua_gui_duyet": v["so_dong_chua_gui"]}

    def yeu_cau_chu_sap(self, chi_dang_cho=True):
        ds = dv.ds_yeu_cau(self.pv)
        if chi_dang_cho:
            ds = [x for x in ds if x["trang_thai"] == "cho_xu_ly"]
        return {"so_yeu_cau": len(ds), "yeu_cau": [{"chu_sap": x["ten_chu_hang"], "loai": x["ten_loai"], "mat_hang": x.get("ten_mat_hang"),
                                                    "so_luong": x.get("so_luong"), "ghi_chu": x.get("noi_dung"), "ngay": x.get("ngay"),
                                                    "trang_thai": x["ten_trang_thai"], "kho_tra_loi": x.get("tra_loi")} for x in ds[:20]]}

    def _yeu_cau_cua(self, chu_sap, mat_hang=None):
        ds = [x for x in dv.ds_yeu_cau(self.pv) if x["trang_thai"] == "cho_xu_ly"]
        if not ds:
            raise dv.LoiNhap("Không có yêu cầu nào của chủ sạp đang chờ trả lời.")
        ch = tim_theo_ten([{"ten": t} for t in {x["ten_chu_hang"] for x in ds}], chu_sap, "chủ sạp có yêu cầu đang chờ")["ten"]
        ds = [x for x in ds if x["ten_chu_hang"] == ch]
        if mat_hang:
            ten = tim_theo_ten([{"ten": t} for t in {x.get("ten_mat_hang") or "" for x in ds} if t], mat_hang, "mặt hàng trong yêu cầu")["ten"]
            ds = [x for x in ds if x.get("ten_mat_hang") == ten]
        if len(ds) > 1:
            raise dv.LoiNhap(f"{ch} có {len(ds)} yêu cầu đang chờ: " + "; ".join(x.get("mo_ta", "") for x in ds) + ". Hỏi người dùng yêu cầu nào.")
        return ds[0]

    def de_xuat_nhan_yeu_cau(self, chu_sap, mat_hang=None, so_luong=None, loi_nhan=""):
        y = self._yeu_cau_cua(chu_sap, mat_hang)
        if y["loai"] != "nhap_them" or not y.get("ma_mat_hang"):
            raise dv.LoiNhap("Yêu cầu này không phải nhập thêm một mặt hàng; dùng đề xuất trả lời yêu cầu (đã xử lý / không làm).")
        sl = dv._so(y.get("so_luong") if so_luong in (None, "") else so_luong, "Số lượng nhận đặt", 0.001)
        bang = [{"o_dau": f"Yêu cầu của {y['ten_chu_hang']}", "muc": "Trạng thái", "cu": "Chờ kho trả lời", "moi": f"Kho đã nhận đặt {dv._so_gon(sl)}"},
                {"o_dau": "Đơn hàng › đơn nháp", "muc": y.get("ten_mat_hang", ""), "cu": "chưa có", "moi": f"{dv._so_gon(sl)} (chủ sạp đã đồng ý)"}]
        if loi_nhan:
            bang.append({"o_dau": f"Chuông của {y['ten_chu_hang']}", "muc": "Lời nhắn", "cu": "", "moi": loi_nhan})
        return _de_xuat("nhan_yeu_cau", f"Nhận đặt yêu cầu của {y['ten_chu_hang']}: {dv._so_gon(sl)} {y.get('ten_mat_hang', '')}, thêm vào đơn nháp",
                        "POST", f"/yeu-cau/{y['ma']}/nhan", {"so_luong": sl, "tra_loi": loi_nhan}, bang)

    def de_xuat_tra_loi_yeu_cau(self, chu_sap, trang_thai, mat_hang=None, loi_nhan=""):
        if trang_thai not in ("tu_choi", "da_xu_ly"):
            raise dv.LoiNhap("trang_thai chỉ là tu_choi (không đặt / không làm) hoặc da_xu_ly (đã xử lý).")
        y = self._yeu_cau_cua(chu_sap, mat_hang)
        moi = "Kho không đặt" if trang_thai == "tu_choi" else "Kho đã xử lý"
        bang = [{"o_dau": f"Yêu cầu của {y['ten_chu_hang']}", "muc": y.get("mo_ta", ""), "cu": "Chờ kho trả lời", "moi": moi}]
        if loi_nhan:
            bang.append({"o_dau": f"Chuông của {y['ten_chu_hang']}", "muc": "Lời nhắn", "cu": "", "moi": loi_nhan})
        return _de_xuat("tra_loi_yeu_cau", f"Trả lời yêu cầu của {y['ten_chu_hang']}: {moi.lower()}", "POST", f"/yeu-cau/{y['ma']}/tra-loi",
                        {"trang_thai": trang_thai, "tra_loi": loi_nhan}, bang)

    def danh_sach_mat_hang(self, loc="tat_ca"):
        ds = self.tq["mat_hang"]
        if loc == "can_dat":
            ds = [m for m in ds if m.get("nen_dat")]
        elif loc == "nguy_cap":
            ds = [m for m in ds if m["mau"] == "do"]
        elif loc == "sap_het_han":
            ds = [m for m in ds if m.get("so_lo_sap_het_han")]
        return {"so_mat_hang": len(ds), "mat_hang": [_gon(m) for m in ds[:40]]}

    def chi_tiet_mat_hang(self, mat_hang):
        m = tim_theo_ten(self.tq["mat_hang"], mat_hang, "mặt hàng")
        them = ["ss", "rop", "csl", "L", "xac_suat_het_hang", "ban_7_ngay", "cau_rui_ro", "cau_du_bao", "cau_het_han", "canh_bao",
                "ten_mo_hinh", "gia_von", "gia_tri_ton"]
        return dict(_gon(m), **{k: m.get(k) for k in them if k in m},
                    ghi_chu="ss = hàng dự phòng, rop = mức báo đặt hàng, csl = mức yên tâm, L = số ngày hàng về")

    def don_hang(self):
        def gon(d):
            return {"nha_cung_cap": d["ten_ncc"], "trang_thai": d["ten_trang_thai"], "ngay_dat": d.get("ngay_dat"),
                    "ngay_giao_du_kien": d.get("ngay_giao_du_kien"), "tre_hen": d.get("tre_hen"), "tong_tien": d.get("tong_tien"),
                    "dong": [{"ten": x["ten"], "so_luong": x["so_luong"], "don_vi": x.get("don_vi"), "chu_hang": x.get("ten_chu_hang"),
                              "duyet": x.get("ten_duyet")} for x in d["dong"]]}
        return {"don_nhap": [gon(d) for d in self.don if d["trang_thai"] == "nhap"],
                "dang_ve": [gon(d) for d in self.don if d["trang_thai"] in dv.DON_DANG_VE],
                "gan_day": [gon(d) for d in self.don if d["trang_thai"] in ("da_ve", "huy")][:5]}

    def _don_cua(self, nha_cung_cap, trang_thai, nhan):
        ds = [d for d in self.don if d["trang_thai"] in trang_thai]
        if not ds:
            raise dv.LoiNhap(f"Hiện không có {nhan} nào.")
        return tim_theo_ten([dict(d, ten=d["ten_ncc"]) for d in ds], nha_cung_cap, f"{nhan} của nhà cung cấp")

    def soan_tin_dat_hang(self, nha_cung_cap):
        d = self._don_cua(nha_cung_cap, dv.DON_DANG_VE, "đơn đang về")
        lk = f"{self.goc_url}/#/ncc/{d['ma_lien_ket']}" if d.get("ma_lien_ket") else ""
        return {"tin_nhan": tin_dat_hang_mau(d, self.ten_nguoi, self.ten_kho, lk)}

    # --- đề xuất (chưa ghi gì)
    def de_xuat_ghi_so_ban(self, dong, ngay=None):
        ngay = dv.chuoi_ngay(dv.doc_ngay(ngay or self.hn, "Ngày"))
        if pd.Timestamp(ngay) > self.hn:
            raise dv.LoiNhap("Không ghi số bán cho ngày trong tương lai.")
        ds_mh, ra, mo_ta, canh_bao = self.pv.tim("mat_hang"), [], [], []
        for x in dong or []:
            m = tim_theo_ten(ds_mh, x.get("mat_hang"), "mặt hàng")
            sl = dv._so(x.get("so_luong"), f"Số bán của {m['ten']}", 0, dv.SO_LUONG_TOI_DA)
            ton = sum(b["so_luong"] for b in dv.lo_cua(self.pv, m["ma"]) if pd.Timestamp(b["han_su_dung"]) > self.hn)
            da_ghi = float(dv._so_ban_doc(self.pv, m["ma"])["chuoi"].get(ngay) or 0)
            if sl - da_ghi > ton + 1e-9:
                canh_bao.append({"truong": "so_luong", "cau": f"{m['ten']}: ghi {dv._so_gon(sl)} {m['don_vi']} nhưng sổ tồn chỉ còn {dv._so_gon(ton)}; tồn sẽ về 0."})
            ra.append({"ma": m["ma"], "so_luong": sl, "het_hang": bool(x.get("het_hang"))})
            mo_ta.append(f"{m['ten']} {dv._so_gon(sl)} {m['don_vi']}" + (" (hết hàng)" if x.get("het_hang") else ""))
        if not ra:
            raise dv.LoiNhap("Chưa có mặt hàng nào để ghi.")
        return _de_xuat("ghi_so_ban", f"Ghi số bán ngày {dv.ngay_vn(ngay)}: " + "; ".join(mo_ta), "POST", "/so-ban",
                        {"ngay": ngay, "dong": ra}, canh_bao=canh_bao)

    def de_xuat_tao_don_nhap(self):
        can = [m for m in self.tq["mat_hang"] if m.get("nen_dat") and m.get("ma_ncc")]
        if not can:
            raise dv.LoiNhap("Hiện không có mặt hàng nào cần đặt nên chưa có gì để gộp.")
        so_ncc = len({m["ma_ncc"] for m in can})
        return _de_xuat("tao_don_nhap", f"Gộp {len(can)} mặt hàng nên đặt thành {so_ncc} đơn nháp (mỗi nhà cung cấp một đơn); "
                                        "đơn nháp cũ được làm mới", "POST", "/don-hang/tao-nhap")

    def de_xuat_gui_duyet(self):
        cho = [x for d in self.don if d["trang_thai"] == "nhap" for x in d["dong"] if x.get("duyet") == "chua_gui"]
        if not cho:
            raise dv.LoiNhap("Không có dòng hàng nào của chủ sạp đang chờ gửi duyệt.")
        so_ch = len({x.get("ma_chu_hang") for x in cho})
        return _de_xuat("gui_duyet", f"Gửi {so_ch} chủ sạp duyệt {len(cho)} dòng đề xuất nhập hàng của họ (chủ sạp nhận ở chuông thông báo)",
                        "POST", "/don-hang/gui-duyet")

    def de_xuat_dat_don(self, nha_cung_cap):
        d = self._don_cua(nha_cung_cap, ("nhap",), "đơn nháp")
        duoc = [x for x in d["dong"] if x.get("duyet") in ("kho", "dong_y")]
        if not duoc:
            raise dv.LoiNhap(f"Đơn nháp gửi {d['ten_ncc']} chưa có dòng nào đặt được: hàng của chủ sạp cần chủ sạp đồng ý trước.")
        cho = len([x for x in d["dong"] if x.get("duyet") in ("chua_gui", "cho_duyet")])
        return _de_xuat("dat_don", f"Đặt {len(duoc)} dòng hàng gửi {d['ten_ncc']} (hàng của kho và hàng chủ sạp đã đồng ý)"
                                   + (f"; {cho} dòng chưa được duyệt ở lại đơn nháp" if cho else "") + ". Từ lúc đó hàng được tính là đang về",
                        "POST", f"/don-hang/{d['ma']}/dat")

    # --- đề xuất sửa dữ liệu (luôn kèm bảng cũ → mới, người dùng bấm Xác nhận mới ghi)
    def _ten_dm(self):
        return {c["ma"]: c["ten"] for c in self.pv.tim("chu_hang")}, {n["ma"]: n["ten"] for n in self.pv.tim("nha_cung_cap")}

    def _gia_tri_mat_hang(self, ts):
        d = {k: v for k, v in ts.items() if k in ("gia_von", "gia_ban", "han_dung_ngay", "quy_cach", "don_vi", "ma_vach") and v not in (None, "")}
        if ts.get("chu_hang"):
            d["ma_chu_hang"] = tim_theo_ten(self.pv.tim("chu_hang"), ts["chu_hang"], "chủ hàng")["ma"]
        if ts.get("nha_cung_cap"):
            d["ma_ncc"] = tim_theo_ten(self.pv.tim("nha_cung_cap"), ts["nha_cung_cap"], "nhà cung cấp")["ma"]
        if ts.get("muc_yen_tam") not in (None, ""):
            x = float(ts["muc_yen_tam"])
            d["muc_phuc_vu"] = x / 100 if x > 1 else x
        return d

    def de_xuat_sua_mat_hang(self, mat_hang, gia_von=None, gia_ban=None, han_dung_ngay=None, quy_cach=None, don_vi=None, ma_vach=None,
                             chu_hang=None, nha_cung_cap=None, muc_yen_tam=None):
        m = tim_theo_ten(self.pv.tim("mat_hang"), mat_hang, "mặt hàng")
        d = self._gia_tri_mat_hang(dict(gia_von=gia_von, gia_ban=gia_ban, han_dung_ngay=han_dung_ngay, quy_cach=quy_cach, don_vi=don_vi,
                                        ma_vach=ma_vach, chu_hang=chu_hang, nha_cung_cap=nha_cung_cap, muc_yen_tam=muc_yen_tam))
        moi = dv._mat_hang_hop_le(self.pv, d, m)                    # cùng luật với màn hình: sai thì báo lỗi, không tạo thẻ
        ten_ch, ten_ncc = self._ten_dm()
        bang = [{"o_dau": f"Nhập liệu › Mặt hàng › {m['ten']}", "muc": TRUONG_SUA[k], "cu": _hien(k, m.get(k), ten_ch, ten_ncc),
                 "moi": _hien(k, moi[k], ten_ch, ten_ncc)} for k in d if moi.get(k) != m.get(k)]
        if not bang:
            raise dv.LoiNhap(f"Thông số của '{m['ten']}' đã đúng như vậy, không có gì để sửa.")
        return _de_xuat("sua_mat_hang", f"Sửa {len(bang)} thông số của '{m['ten']}'. Khuyến nghị đặt hàng được tính lại sau khi ghi",
                        "PUT", f"/mat-hang/{m['ma']}", d, bang, dv.canh_bao_mat_hang(self.pv, moi, m))

    def de_xuat_them_mat_hang(self, ten, chu_hang, nha_cung_cap, gia_von, gia_ban=None, han_dung_ngay=None, quy_cach=None, don_vi=None,
                              ma_vach=None):
        d = dict(self._gia_tri_mat_hang(dict(gia_von=gia_von, gia_ban=gia_ban, han_dung_ngay=han_dung_ngay, quy_cach=quy_cach, don_vi=don_vi,
                                             ma_vach=ma_vach, chu_hang=chu_hang, nha_cung_cap=nha_cung_cap)), ten=str(ten or "").strip())
        if any(dv.loi._bo_dau(x["ten"]) == dv.loi._bo_dau(d["ten"]) for x in self.pv.tim("mat_hang")):
            raise dv.LoiNhap(f"Đã có mặt hàng tên '{d['ten']}'. Muốn sửa thì dùng đề xuất sửa mặt hàng.")
        moi = dv._mat_hang_hop_le(self.pv, d)
        ten_ch, ten_ncc = self._ten_dm()
        bang = [{"o_dau": "Nhập liệu › Mặt hàng (thêm mới)", "muc": "Tên", "cu": "chưa có", "moi": moi["ten"]}] + [
            {"o_dau": "Nhập liệu › Mặt hàng (thêm mới)", "muc": TRUONG_SUA[k], "cu": "chưa có", "moi": _hien(k, moi[k], ten_ch, ten_ncc)}
            for k in ("ma_chu_hang", "ma_ncc", "don_vi", "gia_von", "gia_ban", "han_dung_ngay", "quy_cach", "ma_vach") if moi.get(k) not in (None, "")]
        return _de_xuat("them_mat_hang", f"Thêm mặt hàng mới '{moi['ten']}'", "POST", "/mat-hang", d, bang,
                        dv.canh_bao_mat_hang(self.pv, moi))

    def de_xuat_sua_so_ban(self, mat_hang, ngay, so_luong, het_hang=None):
        m = tim_theo_ten(self.pv.tim("mat_hang"), mat_hang, "mặt hàng")
        ng = dv.doc_ngay(ngay, "Ngày")
        if ng > self.hn:
            raise dv.LoiNhap("Không sửa số bán cho ngày chưa tới.")
        k = dv.chuoi_ngay(ng)
        sl = dv._so(so_luong, f"Số bán của {m['ten']}", 0)
        doc = dv._so_ban_doc(self.pv, m["ma"])
        cu = doc["chuoi"].get(k)
        het = (k in doc["het_hang"]) if het_hang is None else bool(het_hang)
        if cu is not None and abs(float(cu) - sl) < 1e-9 and het == (k in doc["het_hang"]):
            raise dv.LoiNhap(f"Sổ bán ngày {dv.ngay_vn(k)} của '{m['ten']}' đã là {dv._so_gon(sl)}, không có gì để sửa.")
        ton = sum(b["so_luong"] for b in dv.lo_cua(self.pv, m["ma"]))
        chenh = sl - float(cu or 0)
        bang = [{"o_dau": f"Sổ bán › {m['ten']} › ngày {ng:%d/%m/%Y}", "muc": "Số xuất / bán",
                 "cu": "chưa ghi" if cu is None else dv._so_gon(cu), "moi": dv._so_gon(sl)}]
        if het != (k in doc["het_hang"]):
            bang.append({"o_dau": f"Sổ bán › {m['ten']} › ngày {ng:%d/%m/%Y}", "muc": "Hôm đó hết hàng", "cu": "có" if not het else "không",
                         "moi": "có" if het else "không"})
        if abs(chenh) > 1e-9:
            bang.append({"o_dau": f"Tồn kho theo lô › {m['ten']}", "muc": "Tồn trong sổ (trừ phần chênh, lô gần hết hạn trước)",
                         "cu": dv._so_gon(ton), "moi": dv._so_gon(max(0.0, ton - chenh))})
        return _de_xuat("sua_so_ban", f"Sửa sổ bán '{m['ten']}' ngày {dv.ngay_vn(k)}", "POST", "/so-ban",
                        {"ngay": k, "dong": [{"ma": m["ma"], "so_luong": sl, "het_hang": het}], "tru_ton": True}, bang)

    def de_xuat_sua_lo(self, mat_hang, so_luong, han_su_dung=None):
        m = tim_theo_ten(self.pv.tim("mat_hang"), mat_hang, "mặt hàng")
        lo = dv.lo_cua(self.pv, m["ma"])
        if han_su_dung:
            k = dv.chuoi_ngay(dv.doc_ngay(han_su_dung, "Hạn sử dụng"))
            lo = [b for b in lo if b["han_su_dung"] == k]
        if not lo:
            raise dv.LoiNhap(f"Không thấy lô nào của '{m['ten']}'" + (" có hạn đó." if han_su_dung else ". Thêm lô ở Nhập liệu › Tồn kho theo lô."))
        if len(lo) > 1:
            raise dv.LoiNhap(f"'{m['ten']}' có {len(lo)} lô: " + "; ".join(f"hạn {dv.ngay_vn(b['han_su_dung'])}/{b['han_su_dung'][:4]} còn "
                                                                             f"{dv._so_gon(b['so_luong'])}" for b in lo) + ". Hỏi người dùng lô nào.")
        b, sl = lo[0], dv._so(so_luong, "Số lượng đếm được", 0)
        bang = [{"o_dau": f"Tồn kho theo lô › {m['ten']} › lô hạn {pd.Timestamp(b['han_su_dung']):%d/%m/%Y}", "muc": "Số lượng",
                 "cu": dv._so_gon(b["so_luong"]), "moi": dv._so_gon(sl) if sl > 0 else "0 (xoá lô)"}]
        return _de_xuat("sua_lo", f"Sửa số đếm lô '{m['ten']}' hạn {dv.ngay_vn(b['han_su_dung'])}", "PUT", f"/lo-hang/{b['ma']}",
                        {"so_luong": sl}, bang)

    def de_xuat_gop_mat_hang(self, giu, bo):
        ds = self.pv.tim("mat_hang")
        a, b = tim_theo_ten(ds, giu, "mặt hàng giữ lại"), tim_theo_ten(ds, bo, "mặt hàng gộp vào")
        if a["ma"] == b["ma"]:
            raise dv.LoiNhap("Hai tên này là cùng một mặt hàng.")
        if a.get("ma_chu_hang") != b.get("ma_chu_hang"):
            raise dv.LoiNhap("Hai mặt hàng thuộc hai chủ hàng khác nhau nên không gộp được.")
        sa, sb = dv._so_ban_doc(self.pv, a["ma"])["chuoi"], dv._so_ban_doc(self.pv, b["ma"])["chuoi"]
        la, lb = dv.lo_cua(self.pv, a["ma"]), dv.lo_cua(self.pv, b["ma"])
        bang = [{"o_dau": f"Sổ bán › {a['ten']}", "muc": "Số ngày có số bán", "cu": f"{len(sa)} (và {len(sb)} ngày của '{b['ten']}')",
                 "moi": f"{len(set(sa) | set(sb))} (ngày trùng thì cộng lại)"},
                {"o_dau": f"Tồn kho theo lô › {a['ten']}", "muc": "Tồn / số lô", "cu": f"{dv._so_gon(sum(x['so_luong'] for x in la))} / {len(la)} lô",
                 "moi": f"{dv._so_gon(sum(x['so_luong'] for x in la + lb))} / {len(la) + len(lb)} lô"},
                {"o_dau": f"Nhập liệu › Mặt hàng › {b['ten']}", "muc": "Mặt hàng", "cu": "còn", "moi": f"xoá, số liệu chuyển sang '{a['ten']}'"}]
        return _de_xuat("gop_mat_hang", f"Gộp '{b['ten']}' vào '{a['ten']}' (hai tên cho cùng một thứ). Không hoàn tác được",
                        "POST", f"/mat-hang/{a['ma']}/gop", {"ma_bo": b["ma"]}, bang)

    def de_xuat_nhan_hang(self, nha_cung_cap, ngay_ve=None):
        d = self._don_cua(nha_cung_cap, dv.DON_DANG_VE, "đơn đang về")
        ngay_ve = dv.chuoi_ngay(dv.doc_ngay(ngay_ve or self.hn, "Ngày hàng về"))
        return _de_xuat("nhan_hang", f"Ghi đã nhận đủ hàng của {d['ten_ncc']} ngày {dv.ngay_vn(ngay_ve)} và nhập kho "
                                     f"{len(d['dong'])} mặt hàng", "POST", f"/don-hang/{d['ma']}/nhan", {"ngay_ve": ngay_ve})


# ------------------------------------------------------------------ công cụ của admin
class CongCuQuanTri:
    def __init__(self, kho, hn):
        self.kho, self.hn = kho, hn

    def thuc_thi(self, ten, ts):
        ham = {"thong_ke_dich_vu": self.thong_ke_dich_vu, "danh_sach_khach": self.danh_sach_khach,
               "yeu_cau_thanh_toan": self.yeu_cau_thanh_toan, "soan_tin_nhac_gia_han": self.soan_tin_nhac_gia_han}.get(ten)
        if ham is None:
            return {"loi": f"Không có công cụ {ten}."}
        return ham(**{k: v for k, v in (ts or {}).items() if k in ham.__code__.co_varnames})

    def thong_ke_dich_vu(self):
        return gdv.thong_ke(self.kho, self.hn)

    def danh_sach_khach(self, loc="tat_ca"):
        ds = gdv.ds_khach(self.kho, self.hn)
        return {"khach": [k for k in ds if loc == "tat_ca" or k["trang_thai"] == loc]}

    def yeu_cau_thanh_toan(self):
        return {"yeu_cau": gdv.ds_yeu_cau(self.kho)}

    def soan_tin_nhac_gia_han(self, khach):
        k = tim_theo_ten(gdv.ds_khach(self.kho, self.hn), khach, "khách")
        return {"tin_nhan": tin_nhac_gia_han_mau(k)}
