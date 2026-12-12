# -*- coding: utf-8 -*-
"""
KIỂM TRA CUỐI NGÀY (admin): rà soát dữ liệu tìm điểm bất thường, phi logic trong KHO và trong HỆ THỐNG.

Luật bằng code tìm ra từng điểm (có số liệu kèm theo); AI chỉ viết đoạn tóm tắt từ danh sách đó, không tự tìm hay tự tính.
Không có AI thì dùng tóm tắt mẫu. Mỗi ngày lưu một bản (bảng "kiem_tra"); chạy lại trong ngày thì thay bản cũ.
Sau khi chạy: báo admin (kèm báo cáo doanh số ngày) và báo từng kho có điểm cần xem; mỗi điểm ghi lại đã tự báo kho / chủ sạp chưa.
Admin bấm "Nhắc lại" (`nhac`) để gửi riêng đúng một điểm cho kho (và chủ sạp liên quan), mỗi điểm một lần mỗi ngày.

Mức: nghiem_trong (số liệu mâu thuẫn, cần sửa) · canh_bao (dễ gây mất tiền / mất hàng) · luu_y (nên xem).
Báo cáo doanh số ngày chỉ có SỐ LƯỢNG xuất / bán, không có tiền hàng của khách.
"""
import hashlib

import numpy as np
import pandas as pd

from . import dich_vu as dv
from . import goi_dich_vu as gdv
from . import nhat_ky
from . import phe_duyet
from . import thong_bao as tb
from .kho_du_lieu import PhamVi

MUC = {"nghiem_trong": "Nghiêm trọng", "canh_bao": "Cảnh báo", "luu_y": "Lưu ý"}
THU_TU = {"nghiem_trong": 0, "canh_bao": 1, "luu_y": 2}
GIO_DEM = (22, 5)                       # thao tác từ 22h tới trước 5h sáng: ngoài giờ
NGAY_NGUNG_GHI, NGAY_HANG_DUNG, NGAY_LUI = 3, 14, 7


# Điểm là việc của admin (thanh toán, duyệt, gói, lỗi hệ thống): không báo kho, không có nút Nhắc lại
CHI_ADMIN = {"thanh_toan_cho_lau", "lech_tien_goi", "cho_duyet_lau", "trung_lien_he", "gan_het_luot_ai", "vuot_chu_hang", "ghi_khi_het_han",
             "sai_mat_khau"}
# Điểm dính tới hàng / việc của một chủ sạp: báo luôn chủ sạp đó (không gửi nếu là hàng của chính chủ kho)
BAO_CHU_SAP = {"lo_qua_han", "ban_vuot_ton", "hao_hut", "dot_bien", "hang_dung", "de_xuat_qua_han"}
# Bấm thông báo nhắc thì kho mở đúng màn hình cần sửa
LIEN_KET_KHO = {"lo_qua_han": "#/nhap", "gia_ban_duoi_von": "#/nhap", "ban_vuot_ton": "#/nhap", "hao_hut": "#/lich-su", "ghi_lui_ngay": "#/lich-su",
                "ngoai_gio": "#/lich-su", "dot_bien": "#/nhap", "hang_dung": "#/kho", "ngung_ghi": "#/nhap", "don_tre": "#/don",
                "de_xuat_qua_han": "#/don", "yeu_cau_cho_lau": "#/kho"}


def _p(muc, loai, mo_ta, goi_y, ma_kho=None, ten_kho="Hệ thống", doi_tuong="", ma_chu_hang=None):
    # ma: cố định cho cùng một điểm trong ngày (chạy lại kiểm tra vẫn ra mã cũ, nên giữ được "đã nhắc lúc …")
    ma = hashlib.sha1(f"{loai}|{ma_kho}|{mo_ta}".encode("utf-8")).hexdigest()[:12]
    return {"ma": ma, "muc": muc, "ten_muc": MUC[muc], "loai": loai, "ma_kho": ma_kho, "ten_kho": ten_kho, "doi_tuong": doi_tuong,
            "mo_ta": mo_ta, "goi_y": goi_y, "ma_chu_hang": ma_chu_hang, "chi_admin": loai in CHI_ADMIN or not ma_kho}


def _kho(kho, k, hn):
    """Các điểm bất thường trong một kho."""
    mk, ten_kho, ra = k["ma_kho"], k["ten"], []
    hom_nay, hom_qua = dv.chuoi_ngay(hn), dv.chuoi_ngay(hn - pd.Timedelta(days=1))
    mat_hang = {m["ma"]: m for m in kho.tim("mat_hang", ma_kho=mk)}
    lo = [x for x in kho.tim("lo_hang", ma_kho=mk) if x["so_luong"] > 0]
    ds = {d["ma_mat_hang"]: d for d in kho.tim("doanh_so", ma_kho=mk)}
    nk = [x for x in kho.tim("nhat_ky", ma_kho=mk) if x["ngay"] >= hom_qua]
    P = lambda muc, loai, mo_ta, goi_y, doi_tuong="", ch=None: _p(muc, loai, mo_ta, goi_y, mk, ten_kho, doi_tuong, ch)  # noqa: E731

    for x in lo:                                                         # hàng quá hạn vẫn nằm trong sổ
        m = mat_hang.get(x["ma_mat_hang"])
        if m and x["han_su_dung"] < hom_nay:
            ra.append(P("canh_bao", "lo_qua_han", f"Lô {dv._so_gon(x['so_luong'])} {m['don_vi']} {m['ten']} đã quá hạn từ {dv.ngay_vn(x['han_su_dung'])} "
                        "nhưng vẫn còn trong sổ tồn.", "Kiểm lại kệ: huỷ hoặc trả hàng, rồi sửa số lượng lô về 0.", m["ten"], m.get("ma_chu_hang")))
    for m in mat_hang.values():                                          # giá bán thấp hơn giá vốn
        if float(m.get("gia_ban") or 0) and float(m["gia_ban"]) < float(m.get("gia_von") or 0):
            # Không ghi con số: câu này admin đọc được, mà admin không bao giờ được thấy giá vốn / giá bán của kho
            ra.append(P("canh_bao", "gia_ban_duoi_von", f"{m['ten']}: giá bán đang thấp hơn giá vốn.",
                        "Kho mở mặt hàng này kiểm tra có gõ nhầm giá không.", m["ten"]))
    for x in nk:                                                         # từ nhật ký hôm qua và hôm nay
        ct, gio = x.get("chi_tiet") or {}, int(x["luc"][11:13])
        if x["hanh_dong"] == "xuat_ban" and ct.get("tang", 0) > ct.get("ton_truoc", 0) + 1e-9 and ct.get("tru_ton", True):
            ra.append(P("nghiem_trong", "ban_vuot_ton", f"{x['ten_nguoi']} ghi xuất / bán {dv._so_gon(ct['tang'])} {x['ten_mat_hang']} lúc {x['luc'][11:16]} "
                        f"ngày {dv.ngay_vn(x['ngay'])} nhưng sổ chỉ còn {dv._so_gon(ct['ton_truoc'])}.",
                        "Sổ tồn đang thiếu (hàng nhập chưa ghi) hoặc ghi nhầm số bán. Kiểm kho mặt hàng này.", x["ten_mat_hang"], x.get("ma_chu_hang")))
        # Giảm lô ĐÃ QUÁ HẠN là làm đúng lời khuyên "sửa số lượng lô về 0" của chính app: không phải hao hụt
        loai_qua_han = bool(ct.get("han_su_dung")) and ct["han_su_dung"] <= x["ngay"]
        if x["hanh_dong"] == "sua_lo" and not loai_qua_han and ct.get("cu", 0) - ct.get("moi", 0) >= max(5, 0.2 * ct.get("cu", 0)):
            ra.append(P("canh_bao", "hao_hut", f"{x['ten_nguoi']} giảm lô {x['ten_mat_hang']} từ {dv._so_gon(ct['cu'])} xuống {dv._so_gon(ct['moi'])} "
                        f"lúc {x['luc'][11:16]} ngày {dv.ngay_vn(x['ngay'])}.", "Hụt nhiều khi kiểm kho: hỏi lại người kiểm, đối chiếu phiếu xuất.",
                        x["ten_mat_hang"], x.get("ma_chu_hang")))
        if x["hanh_dong"] == "xuat_ban" and ct.get("ngay_ban") and (pd.Timestamp(x["ngay"]) - pd.Timestamp(ct["ngay_ban"])).days > NGAY_LUI:
            ra.append(P("luu_y", "ghi_lui_ngay", f"{x['ten_nguoi']} sửa số bán ngày {dv.ngay_vn(ct['ngay_ban'])} của {x['ten_mat_hang']} "
                        f"(lùi hơn {NGAY_LUI} ngày) vào lúc {x['luc'][11:16]} ngày {dv.ngay_vn(x['ngay'])}.",
                        "Sửa số cũ làm thay đổi dự báo; xác nhận lý do với người sửa.", x["ten_mat_hang"]))
        if x["hanh_dong"] in nhat_ky.NHOM["hang"] and (gio >= GIO_DEM[0] or gio < GIO_DEM[1]):
            ra.append(P("luu_y", "ngoai_gio", f"{x['ten_nguoi']} {x['mo_ta'][:1].lower() + x['mo_ta'][1:]} lúc {x['luc'][11:16]} "
                        f"ngày {dv.ngay_vn(x['ngay'])} (ngoài giờ).", "Thao tác hàng hoá ban đêm: kiểm tra có đúng người, đúng việc.",
                        x.get("ten_mat_hang") or ""))
    co_so = False
    for ma, m in mat_hang.items():                                       # số bán: đột biến, ngừng ghi, hàng đứng
        chuoi = (ds.get(ma) or {}).get("chuoi") or {}
        ngay = sorted(n for n in chuoi if n <= hom_nay)
        if not ngay:
            continue
        co_so = True
        cuoi = ngay[-1]
        truoc = [float(chuoi[n]) for n in ngay[-29:-1]]
        x = float(chuoi[cuoi])
        if len(truoc) >= 14 and cuoi >= hom_qua:                         # chỉ số vừa ghi; kho ngừng ghi thì không nhắc lại số cũ mỗi ngày
            tb_, sd = float(np.mean(truoc)), float(np.std(truoc))
            if x > 5 and x > max(3 * float(np.median(truoc)), tb_ + 4 * sd):
                ra.append(P("canh_bao", "dot_bien", f"{m['ten']}: ngày {dv.ngay_vn(cuoi)} ghi {dv._so_gon(x)} {m['don_vi']}, gấp {x / max(tb_, 1e-9):.1f} lần "
                            f"trung bình 28 ngày ({dv._so_gon(tb_)}).", "Có thể gõ thừa số 0 hoặc có đơn sỉ lớn; xác nhận rồi sửa nếu nhầm.", m["ten"], m.get("ma_chu_hang")))
        ton = sum(b["so_luong"] for b in lo if b["ma_mat_hang"] == ma)
        gan = [float(chuoi[n]) for n in ngay if n > dv.chuoi_ngay(hn - pd.Timedelta(days=NGAY_HANG_DUNG))]
        if ton > 0 and len(ngay) > 60 and len(gan) >= NGAY_HANG_DUNG - 2 and sum(gan) == 0:
            ra.append(P("luu_y", "hang_dung", f"{m['ten']}: còn {dv._so_gon(ton)} {m['don_vi']} nhưng {NGAY_HANG_DUNG} ngày qua không bán được.",
                        "Hàng đứng: báo chủ hàng, cân nhắc giảm giá hoặc trả hàng.", m["ten"], m.get("ma_chu_hang")))
    if co_so:
        cuoi_kho = max((max((n for n in ((ds.get(ma) or {}).get("chuoi") or {}) if n <= hom_nay), default="") for ma in mat_hang), default="")
        if cuoi_kho and (hn - pd.Timestamp(cuoi_kho)).days > NGAY_NGUNG_GHI:
            ra.append(P("canh_bao", "ngung_ghi", f"Kho chưa ghi số xuất / bán từ {dv.ngay_vn(cuoi_kho)} ({(hn - pd.Timestamp(cuoi_kho)).days} ngày).",
                        "Khuyến nghị đang dựa trên số cũ. Gọi hỏi kho có cần hỗ trợ không."))
    for d in kho.tim("don_hang", ma_kho=mk):                              # đơn quá ngày giao chưa nhận
        if d["trang_thai"] in dv.DON_DANG_VE and d.get("ngay_giao_du_kien") and d["ngay_giao_du_kien"] < hom_nay:
            ra.append(P("luu_y", "don_tre", f"Đơn đặt ngày {dv.ngay_vn(d['ngay_dat'])} hẹn giao {dv.ngay_vn(d['ngay_giao_du_kien'])} chưa ghi nhận hàng về.",
                        "Hỏi nhà cung cấp, hoặc ghi nhận hàng về nếu đã nhận."))
    # Việc giữa kho và chủ sạp bị bỏ quên (V1.3)
    for d in kho.tim("don_hang", ma_kho=mk, trang_thai="nhap"):
        for x in d["dong"]:
            if dv.duyet_cua(x) == "cho_duyet" and x.get("dat_muon_nhat") and x["dat_muon_nhat"] <= hom_nay:
                ra.append(P("canh_bao", "de_xuat_qua_han", f"Đề xuất nhập {dv._so_gon(x['so_luong'])} {x.get('don_vi', '')} {x['ten']} cho "
                            f"{x.get('ten_chu_hang', '')} đã tới ngày đặt chậm nhất {dv.ngay_vn(x['dat_muon_nhat'])} mà chủ sạp chưa trả lời.",
                            "Kho bấm Nhắc chủ sạp, hoặc gọi điện rồi Ghi thay ở màn hình Đơn hàng; để lâu dễ hết hàng.", x["ten"], x.get("ma_chu_hang")))
    for y in kho.tim("yeu_cau_chu_hang", ma_kho=mk, trang_thai="cho_xu_ly"):
        n = (hn - pd.Timestamp(y["ngay"])).days if y.get("ngay") else 0
        if n >= 1:
            ra.append(P("canh_bao" if n >= 3 else "luu_y", "yeu_cau_cho_lau", f"{y.get('nguoi_gui', 'Chủ sạp')} gửi yêu cầu “{y.get('mo_ta', '')}” "
                        f"từ {dv.ngay_vn(y['ngay'])} ({n} ngày) chưa được kho trả lời.",
                        "Kho trả lời ở đầu màn hình Tình trạng kho: Nhận đặt, Không đặt hoặc Đã xử lý.", y.get("ten_mat_hang") or "", y.get("ma_chu_hang")))
    # Phi logic: gói đã hết hạn mà vẫn có thao tác ghi dữ liệu sau ngày hết hạn
    ghi_sau_han = [x for x in nk if x["vai_tro"] == "chu_kho" and x["hanh_dong"] in nhat_ky.NHOM["hang"] + nhat_ky.NHOM["don"]
                   and x["ngay"] > k["ngay_het_han"]]
    if ghi_sau_han:
        ra.append(P("nghiem_trong", "ghi_khi_het_han", f"Gói hết hạn ngày {dv.ngay_vn(k['ngay_het_han'])} nhưng có {len(ghi_sau_han)} thao tác ghi sau ngày đó.",
                    "Lỗi khoá theo gói: báo nhóm phát triển kiểm tra."))
    return ra


def _he_thong(kho, hn):
    ra, khach = [], kho.tim("khach")
    for y in kho.tim("yeu_cau_thanh_toan", trang_thai="cho_xac_nhan"):
        n = (hn - pd.Timestamp(y["ngay_tao"])).days
        if n > 2:
            ten = next((k["ten"] for k in khach if k["ma_kho"] == y["ma_kho"]), "?")
            ra.append(_p("canh_bao", "thanh_toan_cho_lau", f"Yêu cầu thanh toán {y['ma']} của {ten} ({dv._so_gon(y['so_tien'])} đ) chờ xác nhận {n} ngày.",
                         "Kiểm tra tài khoản ngân hàng rồi xác nhận hoặc từ chối.", y["ma_kho"], ten))
    for y in kho.tim("yeu_cau_thanh_toan", trang_thai="da_xac_nhan"):
        dung = gdv.gia(y["goi"], y["so_thang"]) if gdv.GOI[y["goi"]]["gia_thang"] else None
        if dung is not None and abs(float(y["so_tien"]) - dung) > 0.5:
            ten = next((k["ten"] for k in khach if k["ma_kho"] == y["ma_kho"]), "?")
            ra.append(_p("nghiem_trong", "lech_tien_goi", f"Thanh toán {y['ma']} của {ten}: đã thu {dv._so_gon(y['so_tien'])} đ nhưng giá gói "
                         f"{gdv.GOI[y['goi']]['ten']} {y['so_thang']} tháng là {dv._so_gon(dung)} đ.", "Đối chiếu sao kê ngân hàng.", y["ma_kho"], ten))
    sdt = {}
    for k in khach:
        p = PhamVi(kho, k["ma_kho"])
        toi_da, n = gdv.GOI[k["goi"]]["toi_da_chu_hang"], len(gdv.chu_hang_dang_gui(p))
        if toi_da is not None and n > toi_da:
            ra.append(_p("canh_bao", "vuot_chu_hang", f"{k['ten']} có {n} chủ hàng đang gửi, vượt giới hạn {toi_da} của gói {gdv.GOI[k['goi']]['ten']}.",
                         "Liên hệ khách nâng gói.", k["ma_kho"], k["ten"]))
        if phe_duyet.trang_thai(k) == "cho_duyet":
            ngay_dk = k.get("ngay_dang_ky") or k.get("ngay_bat_dau")
            if ngay_dk and (hn - pd.Timestamp(ngay_dk)).days >= phe_duyet.NGAY_CHO_LAU:
                ra.append(_p("luu_y", "cho_duyet_lau", f"{k['ten']} đăng ký từ {dv.ngay_vn(ngay_dk)} vẫn chờ duyệt.",
                             "Duyệt hoặc từ chối ở màn hình Tài khoản & phê duyệt.", k["ma_kho"], k["ten"]))
        if k.get("sdt_lien_he"):
            sdt.setdefault(k["sdt_lien_he"], []).append(k["ten"])
        l = gdv.luot_ai(kho, k, hn)
        if l["gioi_han"] and l["da_dung"] >= 0.9 * l["gioi_han"]:
            ra.append(_p("luu_y", "gan_het_luot_ai", f"{k['ten']} đã dùng {l['da_dung']}/{l['gioi_han']} lượt AI tháng này.",
                         "Có thể mời khách lên gói cao hơn hoặc giải thích hạn mức.", k["ma_kho"], k["ten"]))
    for so, ten in sdt.items():
        if len(ten) > 1:
            ra.append(_p("luu_y", "trung_lien_he", f"{len(ten)} kho dùng chung số liên hệ {so}: {', '.join(ten)}.",
                         "Có thể là một người đăng ký nhiều kho để dùng thử lại; kiểm tra trước khi duyệt."))
    bi_khoa = [t for t in kho.tim("tai_khoan") if t.get("khoa_den") and t["khoa_den"][:10] >= dv.chuoi_ngay(hn - pd.Timedelta(days=1))]
    if bi_khoa:
        ra.append(_p("luu_y", "sai_mat_khau", f"{len(bi_khoa)} tài khoản bị khoá tạm vì nhập sai mật khẩu nhiều lần: "
                     + ", ".join(t.get("dinh_danh") or t["ten"] for t in bi_khoa[:5]) + ".", "Nếu lặp lại nhiều, có thể có người dò mật khẩu."))
    return ra


def bao_cao_ngay(kho, hn):
    """Doanh số hàng theo kho: số lượng xuất / bán hôm qua và hôm nay so với trung bình 28 ngày. Chỉ số lượng, không có tiền."""
    hom_nay, hom_qua = dv.chuoi_ngay(hn), dv.chuoi_ngay(hn - pd.Timedelta(days=1))
    tu_28 = [dv.chuoi_ngay(hn - pd.Timedelta(days=i)) for i in range(2, 30)]
    ra = []
    for k in kho.tim("khach"):
        mat_hang = {m["ma"]: m for m in kho.tim("mat_hang", ma_kho=k["ma_kho"])}
        if not mat_hang:
            continue
        ds = kho.tim("doanh_so", ma_kho=k["ma_kho"])
        tong = lambda ngay: sum(float((d.get("chuoi") or {}).get(ngay) or 0) for d in ds if d["ma_mat_hang"] in mat_hang)  # noqa: E731
        co_ghi = lambda ngay: sum(ngay in (d.get("chuoi") or {}) for d in ds if d["ma_mat_hang"] in mat_hang)  # noqa: E731
        tb28 = float(np.mean([tong(n) for n in tu_28]))
        top = sorted(((float((d.get("chuoi") or {}).get(hom_qua) or 0), mat_hang[d["ma_mat_hang"]]["ten"]) for d in ds
                      if d["ma_mat_hang"] in mat_hang), reverse=True)[:3]
        ra.append({"ma_kho": k["ma_kho"], "ten_kho": k["ten"], "so_mat_hang": len(mat_hang), "hom_qua": tong(hom_qua), "hom_nay": tong(hom_nay),
                   "ghi_hom_qua": co_ghi(hom_qua), "ghi_hom_nay": co_ghi(hom_nay), "trung_binh_28": tb28,
                   "so_voi_tb": (tong(hom_qua) / tb28 - 1) if tb28 > 0 else None, "ban_chay": [t for x, t in top if x > 0]})
    return ra


def quet(kho, hn):
    ds = _he_thong(kho, hn)
    for k in kho.tim("khach"):
        if phe_duyet.trang_thai(k) == "da_duyet":
            ds += _kho(kho, k, hn)
    return sorted(ds, key=lambda p: (THU_TU[p["muc"]], p["ten_kho"]))


def tom_tat_mau(phat_hien, bao_cao, hn):
    dem = {m: sum(p["muc"] == m for p in phat_hien) for m in MUC}
    dong = [f"Kiểm tra ngày {dv.ngay_vn(hn)}: {dem['nghiem_trong']} nghiêm trọng, {dem['canh_bao']} cảnh báo, {dem['luu_y']} lưu ý."]
    for p in phat_hien[:5]:
        dong.append(f"- [{p['ten_muc']}] {p['ten_kho']}: {p['mo_ta']}")
    if not phat_hien:
        dong.append("Không thấy điểm bất thường nào.")
    ghi = [b for b in bao_cao if b["ghi_hom_qua"]]
    dong.append(f"Doanh số hôm qua: {len(ghi)}/{len(bao_cao)} kho có ghi số.")
    return "\n".join(dong)


def chay(kho, hn, viet_lai=None, nguoi="Hệ thống"):
    """Chạy kiểm tra, lưu bản của ngày hôm nay, gửi thông báo. viet_lai: hàm AI viết tóm tắt (None = chỉ dùng mẫu)."""
    phat_hien, bao_cao = quet(kho, hn), bao_cao_ngay(kho, hn)
    mau = tom_tat_mau(phat_hien, bao_cao, hn)
    tom = {"van_ban": mau, "nguon": "mau"}
    if viet_lai and phat_hien:
        tom = viet_lai("Viết tóm tắt kiểm tra cuối ngày cho admin dịch vụ Bánh Kẹo Chợ: tối đa 6 gạch đầu dòng, việc nghiêm trọng trước, "
                       "mỗi dòng nói kho nào và nên làm gì. Không thêm điểm bất thường nào ngoài danh sách.",
                       {"phat_hien": phat_hien[:30], "bao_cao_doanh_so": bao_cao}, mau)
    dem = {m: sum(p["muc"] == m for p in phat_hien) for m in MUC}
    ngay = dv.chuoi_ngay(hn)
    cu = kho.tim_mot("kiem_tra", ngay=ngay) or {}
    lan_truoc = {p["ma"]: p for p in cu.get("phat_hien", []) if p.get("ma")}
    for p in phat_hien:                                             # chạy lại trong ngày: giữ "đã nhắc lúc …" và "đã báo" của lần trước
        c = lan_truoc.get(p["ma"]) or {}
        if c.get("nhac"):
            p.update(nhac=c["nhac"], nhac_chu_sap=c.get("nhac_chu_sap", False))
        if c.get("bao_tu_dong"):
            p["bao_tu_dong"] = c["bao_tu_dong"]
        if c.get("bao_chu_sap"):
            p["bao_chu_sap"] = True
    kho.xoa("kiem_tra", ngay=ngay)
    ban = {"ngay": ngay, "luc": nhat_ky.luc(hn), "nguoi_chay": nguoi, "phat_hien": phat_hien, "bao_cao": bao_cao, "dem": dem,
           "tom_tat": tom["van_ban"], "nguon": tom["nguon"]}
    theo_kho = {}
    for p in phat_hien:
        if not p["chi_admin"]:
            theo_kho.setdefault(p["ma_kho"], []).append(p)
    for mk, ds in theo_kho.items():
        moi = [p for p in ds if not p.get("bao_tu_dong")]              # điểm đã báo ở lần chạy trước trong ngày thì không báo lại
        if moi:
            tb.gui(kho, "kho", f"Kiểm tra cuối ngày: {len(moi)} điểm cần xem trong kho", "\n".join(f"- {p['mo_ta']} {p['goi_y']}" for p in moi[:8]),
                   "kiem_tra", hn, ma_kho=mk, lien_ket="#/lich-su")
        for p in moi[:8]:
            p["bao_tu_dong"] = ban["luc"]                               # đã nằm trong thông báo gộp gửi kho
        theo_ch = {}
        for p in ds:                                                   # chủ sạp chỉ được báo điểm dính tới hàng của mình
            if p.get("ma_chu_hang") and p["loai"] in BAO_CHU_SAP - {"de_xuat_qua_han"} and not p.get("bao_chu_sap"):
                theo_ch.setdefault(p["ma_chu_hang"], []).append(p)
        for ch, ds_ch in theo_ch.items():
            if tb.gui_chu_hang(kho, mk, ch, f"Kiểm tra cuối ngày: {len(ds_ch)} điểm về hàng của bạn", "\n".join(f"- {p['mo_ta']}" for p in ds_ch[:6]),
                               "kiem_tra", hn, "Hệ thống", nguon="he_thong"):
                for p in ds_ch[:6]:
                    p["bao_chu_sap"] = True
    kho.them("kiem_tra", ban)
    tb.gui(kho, "quan_tri", f"Kiểm tra cuối ngày {dv.ngay_vn(hn)}: {dem['nghiem_trong']} nghiêm trọng, {dem['canh_bao']} cảnh báo",
           tom["van_ban"], "kiem_tra", hn, lien_ket="#/kiem-tra")
    ghi = [b for b in bao_cao if b["ghi_hom_qua"]]
    tb.gui(kho, "quan_tri", f"Báo cáo doanh số ngày {dv.ngay_vn(hn - pd.Timedelta(days=1))}",
           f"{len(ghi)}/{len(bao_cao)} kho có ghi số. " + "; ".join(
               f"{b['ten_kho']}: {dv._so_gon(b['hom_qua'])} đơn vị" + (f" ({'+' if b['so_voi_tb'] >= 0 else ''}{b['so_voi_tb'] * 100:.0f}% so với TB 28 ngày)"
                                                                      if b["so_voi_tb"] is not None else "") for b in bao_cao),
           "bao_cao", hn, lien_ket="#/kiem-tra")
    return ban


def nhac(kho, tk, ngay, ma_diem, hn):
    """Admin nhắc lại ĐÚNG MỘT điểm cho kho (thông báo riêng, màu admin, mở đúng màn hình cần sửa); điểm dính tới hàng / việc của một
    chủ sạp thì báo luôn chủ sạp đó. Mỗi điểm một lần mỗi ngày. Nội dung chỉ là câu "chuyện gì" + "nên làm" đã có (không có giá, tiền)."""
    ban = kho.tim_mot("kiem_tra", ngay=str(ngay or ""))
    p = next((x for x in (ban or {}).get("phat_hien", []) if x.get("ma") == ma_diem), None)
    if not p:
        raise dv.LoiNhap("Không tìm thấy điểm này (có thể kiểm tra vừa chạy lại). Tải lại trang rồi thử lại.")
    if p.get("chi_admin"):
        raise dv.LoiNhap("Điểm này là việc của admin (thanh toán, duyệt, gói), không gửi cho kho.")
    hom_nay = dv.chuoi_ngay(hn)
    if (p.get("nhac") or "")[:10] == hom_nay:
        raise dv.LoiNhap(f"Đã nhắc kho lúc {p['nhac'][11:16]} hôm nay. Mỗi điểm chỉ nhắc lại một lần mỗi ngày.")
    luc = nhat_ky.luc(hn)
    tb.gui(kho, "kho", f"Admin nhắc: {p['mo_ta'][:110]}", f"{p['mo_ta']}\nNên làm: {p['goi_y']}", "kiem_tra", hn, ma_kho=p["ma_kho"],
           lien_ket=LIEN_KET_KHO.get(p["loai"], "#/kho"), nguoi_gui=tk["ten"], nguon="quan_tri")
    gui_sap = bool(p.get("ma_chu_hang") and p["loai"] in BAO_CHU_SAP and tb.gui_chu_hang(
        kho, p["ma_kho"], p["ma_chu_hang"], f"Admin nhắc: {p['mo_ta'][:110]}",
        p["mo_ta"] + ("\nHãy trả lời đề xuất nhập hàng ở màn hình Hàng của tôi." if p["loai"] == "de_xuat_qua_han" else ""),
        "kiem_tra", hn, tk["ten"], nguon="quan_tri", lien_ket="#/hang-cua-toi"))
    p.update(nhac=luc, nhac_chu_sap=gui_sap)
    kho.sua("kiem_tra", {"ngay": ban["ngay"]}, {"phat_hien": ban["phat_hien"]})
    nhat_ky.ghi(kho, p["ma_kho"], nhat_ky.nguoi(tk), "nhac_kho", f"Nhắc {p['ten_kho']}: {p['mo_ta']}" + (" (kèm chủ sạp)" if gui_sap else ""), hn)
    return {"luc": luc, "nhac_chu_sap": gui_sap}


def xem(kho):
    ds = sorted(kho.tim("kiem_tra"), key=lambda x: x["ngay"], reverse=True)
    return {"gan_nhat": ds[0] if ds else None, "lich_su": [{"ngay": x["ngay"], "dem": x["dem"], "luc": x["luc"]} for x in ds[:30]], "muc": MUC}
