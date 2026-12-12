# -*- coding: utf-8 -*-
"""
GÓI DỊCH VỤ, QUYỀN THEO GÓI, MUA GÓI BẰNG CHUYỂN KHOẢN và phần QUẢN TRỊ khách (bên bán dịch vụ).

Không import FastAPI (kiểm thử bằng hàm thường). Mô hình đã chốt: CÁCH B, KHO DỊCH VỤ (đặc tả mục 1.2, 6).
  Người trả tiền là người quản lý kho dịch vụ (một kho cho nhiều chủ hàng / sạp gửi hàng). Giá theo SỐ CHỦ HÀNG ĐANG GỬI HÀNG,
  giống cách phần mềm kho cho thuê (3PL) tính phí theo khách gửi; giá vẫn là giả thuyết cần kiểm chứng:
  Dùng thử 30 ngày 0đ (quyền như Nâng cao, đủ một vòng nhập hàng để có số trước / sau)
  Cơ bản 199.000đ/tháng: tối đa 5 chủ hàng gửi, 150 mặt hàng, không AI
  Nâng cao 449.000đ/tháng: tối đa 20 chủ hàng gửi, không giới hạn mặt hàng, đơn hàng + cổng nhà cung cấp, 300 lượt AI / tháng
  Doanh nghiệp: trên 20 chủ hàng hoặc nhiều kho, liên hệ. Trả 12 tháng = giá 10 tháng.
  "Chủ hàng đang gửi" = chủ hàng có ít nhất một mặt hàng trong kho, không tính phần hàng của chính chủ kho. Chủ hàng thời vụ
  (chỉ gửi trước Tết, Trung thu) rút hết hàng thì tự thôi bị tính.

Lượt AI: mỗi câu hỏi trợ lý, lần giải thích, lần AI sắp xếp file, bản tin hay tin nhắn do AI viết là một lượt. Hết lượt thì
câu mẫu thay cho AI viết; hỏi đáp và sắp xếp file báo hết lượt. Chỉ đếm khi AI thật sự dùng được (có khoá).

Mua gói: người quản lý kho tạo YÊU CẦU (mã đơn + số tiền + nội dung chuyển khoản) → chuyển khoản → admin bấm
"Đã nhận tiền" → gói được đặt và gia hạn. App không giữ tiền, không nối cổng thanh toán.
Tài khoản nhận tiền đọc từ biến môi trường SMARTSTOCK_NGAN_HANG, SMARTSTOCK_SO_TAI_KHOAN, SMARTSTOCK_CHU_TAI_KHOAN.

Quản trị thấy thông tin GÓI, TIỀN THU và MỨC HOẠT ĐỘNG (đếm: chủ hàng, mặt hàng, lô, số ngày có ghi, lượt AI).
Không đọc số liệu kinh doanh của khách (số bán, giá vốn, giá bán, giá trị tồn).
"""
import os

import pandas as pd

from tinh_toan import nganh

from . import dich_vu as dv

NGAY_DUNG_THU = 30
NGAY_SAP_HET = 14
THANG_HOP_LE = (1, 3, 6, 12)

TINH_NANG = {
    "nhap_lieu": "Nhập liệu: ghi hàng xuất / bán theo phiếu từng chủ hàng, tải file doanh số, tồn kho theo lô",
    "khuyen_nghi": "Tình trạng kho, tình trạng hàng, khuyến nghị đặt bao nhiêu và muộn nhất ngày nào",
    "muc_yen_tam": "Chọn mức yên tâm 90% / 95% / 99% và xem chi phí giữ hàng dự phòng",
    "ban_tin": "Bản tin việc cần làm mỗi sáng",
    "chu_hang": "Tài khoản cho từng chủ hàng: mời bằng mã, mỗi chủ hàng chỉ thấy hàng của mình",
    "don_hang": "Gộp đơn theo nhà cung cấp, theo dõi hàng đang về, đo số ngày hàng về",
    "cong_ncc": "Cổng nhà cung cấp: gửi liên kết để họ xác nhận đơn và ngày giao",
    "ai": "Trợ lý AI: hỏi đáp số liệu, sửa dữ liệu và sắp xếp file có hỏi trước, soạn tin đặt hàng",
}
_CO_BAN = ["nhap_lieu", "khuyen_nghi", "muc_yen_tam", "ban_tin", "chu_hang"]
_TAT_CA = list(TINH_NANG)

GOI = {
    "dung_thu": {"ten": "Dùng thử", "gia_thang": 0, "mua_duoc": False, "toi_da_chu_hang": 20, "toi_da_mat_hang": None, "luot_ai": 100, "token_ai": 600_000,
                 "tinh_nang": _TAT_CA, "danh_cho": "Mọi kho",
                 "mo_ta": f"Miễn phí {NGAY_DUNG_THU} ngày, đủ tính năng gói Nâng cao: đủ một vòng nhập hàng để so trước và sau."},
    "co_ban": {"ten": "Cơ bản", "gia_thang": 199_000, "mua_duoc": True, "toi_da_chu_hang": 5, "toi_da_mat_hang": 150, "luot_ai": 0, "token_ai": 0,
               "tinh_nang": _CO_BAN, "danh_cho": "Kho nhỏ, tối đa 5 chủ hàng gửi",
               "mo_ta": "Mỗi chủ hàng xem được hàng của mình; kho biết mỗi ngày nên báo ai nhập gì, bao nhiêu, muộn nhất ngày nào."},
    "nang_cao": {"ten": "Nâng cao", "gia_thang": 449_000, "mua_duoc": True, "toi_da_chu_hang": 20, "toi_da_mat_hang": None, "luot_ai": 300, "token_ai": 2_000_000,
                 "tinh_nang": _TAT_CA, "danh_cho": "Kho dịch vụ, tối đa 20 chủ hàng gửi",
                 "mo_ta": "Thêm gộp đơn theo nhà cung cấp, cổng nhà cung cấp và trợ lý AI (300 lượt mỗi tháng)."},
    "doanh_nghiep": {"ten": "Doanh nghiệp", "gia_thang": None, "mua_duoc": False, "toi_da_chu_hang": None, "toi_da_mat_hang": None,
                     "luot_ai": None, "token_ai": None, "tinh_nang": _TAT_CA, "danh_cho": "Trên 20 chủ hàng hoặc nhiều kho",
                     "mo_ta": "Nhiều kho, tích hợp phần mềm bán hàng, hợp đồng riêng. Báo giá theo nhu cầu."},
}
# Chi phí ước tính một lượt AI (đồng). gpt-4o-mini: 0,15 USD / 1 triệu token vào, 0,60 USD / 1 triệu token ra (bảng giá OpenAI);
# một lượt hỏi có gọi công cụ ~5.000 token vào + 500 token ra ≈ 0,001 USD ≈ 30đ (tỷ giá ~26.000đ/USD). Dùng mô hình lớn hơn
# (gpt-4o, đắt hơn ~17 lần) thì 300 lượt ≈ 150.000đ, tức 1/3 giá gói: vì vậy giữ mô hình rẻ và có hạn mức lượt.
CHI_PHI_LUOT_AI = 30
# Gói còn có HẠN MỨC TOKEN mỗi tháng (token_ai): một lượt hỏi có gọi công cụ tốn ~5.500 token, nên 300 lượt ≈ 2 triệu
# token. Hết token là KHOÁ mọi tính năng AI tới đầu tháng sau, dù còn lượt — đây mới là thứ quyết định tiền trả OpenAI.
# Giá ước tính: gpt-4o-mini ~0,15 USD vào + 0,60 USD ra cho 1 triệu token, trộn lại ~0,3 USD ≈ 8.000đ / 1 triệu token.
CHI_PHI_TRIEU_TOKEN = 8_000
TEN_TRANG_THAI_YC = {"cho_xac_nhan": "Chờ xác nhận tiền", "da_xac_nhan": "Đã kích hoạt", "tu_choi": "Bị từ chối", "huy": "Đã huỷ"}


class LoiGoi(dv.LoiNhap):
    """Tính năng không có trong gói hiện tại hoặc gói đã hết hạn (API trả 403, giao diện mời nâng cấp)."""


def thoi_gian_dung_thu():
    return pd.Timedelta(days=NGAY_DUNG_THU)


def gia(ma_goi, so_thang):
    """Số tiền phải trả: 12 tháng chỉ tính 10 tháng."""
    g = GOI[ma_goi]
    return g["gia_thang"] * (10 if so_thang == 12 else so_thang)


def bang_gia():
    return [{"ma": ma, **{k: g[k] for k in ("ten", "gia_thang", "mua_duoc", "toi_da_chu_hang", "toi_da_mat_hang", "luot_ai", "mo_ta",
                                          "danh_cho", "tinh_nang")},
             "gia_nam": gia(ma, 12) if g["gia_thang"] else g["gia_thang"]} for ma, g in GOI.items()]


# ------------------------------------------------------------------ quyền theo gói
def con_ngay(khach, hn):
    return (pd.Timestamp(khach["ngay_het_han"]) - hn).days


def het_han(khach, hn):
    return con_ngay(khach, hn) < 0


def co_quyen(khach, tinh_nang, hn):
    return bool(khach) and not het_han(khach, hn) and tinh_nang in GOI[khach["goi"]]["tinh_nang"]


def kiem_ghi(khach, hn):
    if het_han(khach, hn):
        raise LoiGoi(f"Gói {GOI[khach['goi']]['ten']} đã hết hạn ngày {dv.ngay_vn(khach['ngay_het_han'])}: bạn vẫn xem được số liệu "
                     "nhưng chưa ghi thêm được. Hãy gia hạn ở trang Gói dịch vụ.")


def kiem_quyen(khach, tinh_nang, hn):
    kiem_ghi(khach, hn)
    if tinh_nang not in GOI[khach["goi"]]["tinh_nang"]:
        can = next(GOI[m]["ten"] for m in ("co_ban", "nang_cao") if tinh_nang in GOI[m]["tinh_nang"])
        raise LoiGoi(f"Gói {GOI[khach['goi']]['ten']} chưa có: {TINH_NANG[tinh_nang].split(':')[0].lower()}. "
                     f"Nâng lên gói {can} ở trang Gói dịch vụ để dùng.")


def ma_chu_hang_cua_chu_kho(kho, ma_kho):
    """Phần hàng của chính chủ kho (không tính vào số chủ hàng gửi)."""
    return {t.get("ma_chu_hang") for t in kho.tim("tai_khoan", ma_kho=ma_kho, vai_tro="chu_kho")} - {None}


def chu_hang_dang_gui(pv, bo_mat_hang=None):
    """Mã các chủ hàng đang gửi hàng: có ít nhất một mặt hàng trong kho, không tính chủ kho. bo_mat_hang: bỏ qua mặt hàng đang sửa."""
    co_hang = {m.get("ma_chu_hang") for m in pv.tim("mat_hang") if m.get("ma") != bo_mat_hang} - {None}
    return co_hang - ma_chu_hang_cua_chu_kho(pv.kho, pv.ma_kho)


def kiem_them_mat_hang(pv, khach, hn, d=None, ma=None):
    """Thêm / sửa mặt hàng: không vượt số mặt hàng và số chủ hàng gửi của gói. d: dữ liệu mặt hàng, ma: mặt hàng đang sửa."""
    g = GOI[khach["goi"]]
    toi_da = g["toi_da_mat_hang"]
    if ma is None and toi_da is not None and len(pv.tim("mat_hang")) >= toi_da:
        raise LoiGoi(f"Gói {g['ten']} quản lý tối đa {toi_da} mặt hàng. Nâng lên gói Nâng cao để thêm.")
    ch, toi_da_ch = (d or {}).get("ma_chu_hang"), g["toi_da_chu_hang"]
    if not ch or toi_da_ch is None or ch in ma_chu_hang_cua_chu_kho(pv.kho, pv.ma_kho):
        return
    dang_gui = chu_hang_dang_gui(pv, bo_mat_hang=ma)
    if ch not in dang_gui and len(dang_gui) >= toi_da_ch:
        raise LoiGoi(f"Gói {g['ten']} cho tối đa {toi_da_ch} chủ hàng gửi hàng cùng lúc; kho đang có {len(dang_gui)}. "
                     "Chủ hàng đã rút hết hàng thì không còn bị tính. Cần thêm thì nâng gói ở trang Gói dịch vụ.")


def kiem_them_nhieu(pv, khach, ds):
    """Nhập file: kiểm giới hạn gói cho CẢ LOẠT mặt hàng mới (ds: dữ liệu từng mặt hàng) TRƯỚC khi ghi dòng nào, để không có
    chuyện tạo được vài mặt hàng rồi mới báo vượt giới hạn."""
    g = GOI[khach["goi"]]
    toi_da, da_co = g["toi_da_mat_hang"], len(pv.tim("mat_hang"))
    if ds and toi_da is not None and da_co + len(ds) > toi_da:
        raise LoiGoi(f"Gói {g['ten']} quản lý tối đa {toi_da} mặt hàng; kho đang có {da_co}, file thêm {len(ds)} mặt hàng mới. "
                     "Bớt mặt hàng mới trong file, hoặc nâng lên gói Nâng cao ở trang Gói dịch vụ.")
    toi_da_ch = g["toi_da_chu_hang"]
    if toi_da_ch is None:
        return
    dang_gui = chu_hang_dang_gui(pv)
    them = {d.get("ma_chu_hang") for d in ds} - {None} - ma_chu_hang_cua_chu_kho(pv.kho, pv.ma_kho) - dang_gui
    if them and len(dang_gui) + len(them) > toi_da_ch:
        raise LoiGoi(f"Gói {g['ten']} cho tối đa {toi_da_ch} chủ hàng gửi hàng cùng lúc; kho đang có {len(dang_gui)}, file thêm hàng cho "
                     f"{len(them)} chủ hàng nữa. Cần thêm thì nâng gói ở trang Gói dịch vụ.")


# ------------------------------------------------------------------ lượt AI theo tháng
def _thang(hn):
    return dv.chuoi_ngay(hn)[:7]


def luot_ai(kho, khach, hn):
    """Mức dùng AI tháng này: số lượt và số TOKEN (gioi_han None = không giới hạn, gói Doanh nghiệp theo hợp đồng)."""
    doc = kho.tim_mot("luot_ai", ma_kho=khach["ma_kho"], thang=_thang(hn)) or {}
    g = GOI[khach["goi"]]
    da, gh = int(doc.get("so_luot", 0)), g["luot_ai"]
    da_tk, gh_tk = int(doc.get("so_token", 0)), g.get("token_ai")
    return {"da_dung": da, "gioi_han": gh, "con": None if gh is None else max(0, gh - da),
            "token_da_dung": da_tk, "token_gioi_han": gh_tk, "token_con": None if gh_tk is None else max(0, gh_tk - da_tk)}


def tieu_luot_ai(kho, khach, hn):
    """Trừ một lượt AI. Hết lượt HOẶC hết token của gói: ném LoiGoi (nơi gọi có câu mẫu thì bắt lỗi và dùng câu mẫu)."""
    l = luot_ai(kho, khach, hn)
    if l["token_con"] is not None and l["token_con"] <= 0:
        raise LoiGoi(f"Kho đã dùng hết {dv._so_gon(l['token_gioi_han'])} token AI của tháng này nên trợ lý AI tạm khoá; sang tháng sẽ có lại, "
                     "hoặc nâng gói để có thêm. Các màn hình khác vẫn dùng bình thường, bản tin và tin nhắn dùng câu mẫu.")
    if l["con"] is not None and l["con"] <= 0:
        raise LoiGoi(f"Kho đã dùng hết {l['gioi_han']} lượt AI của tháng này; sang tháng sẽ có lại. Các màn hình vẫn dùng được, "
                     "bản tin và tin nhắn dùng câu mẫu.")
    loc = {"ma_kho": khach["ma_kho"], "thang": _thang(hn)}
    if not kho.sua("luot_ai", loc, {"so_luot": l["da_dung"] + 1}):
        kho.them("luot_ai", dict(loc, so_luot=1))


def _token_gon(n):
    """Số token cho người thường đọc: 1.992.673 → "1,99 triệu"; 95.400 → "95 nghìn"; dưới 10.000 thì ghi đủ."""
    n = int(n or 0)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}".replace(".", ",").rstrip("0").rstrip(",") + " triệu"
    if n >= 10_000:
        return f"{round(n / 1000)} nghìn"
    return dv._so_gon(n)


def muc_dung_ai(kho, khach, hn):
    """Mức AI còn lại tháng này, viết sẵn thành CÂU cho người dùng (giao diện chỉ hiện, không tự tính).
    muc: khong_co (gói không có AI) · du · sap_het (còn dưới 20 %) · het (khoá tới đầu tháng sau)."""
    l = luot_ai(kho, khach, hn)
    if not co_quyen(khach, "ai", hn):
        return dict(l, muc="khong_co", cau="Gói hiện tại chưa có trợ lý AI.")
    if l["gioi_han"] is None and l["token_gioi_han"] is None:
        return dict(l, muc="du", cau="Gói Doanh nghiệp: không giới hạn trợ lý AI.")
    con = []
    if l["gioi_han"]:
        con.append((l["con"] / l["gioi_han"], f"{dv._so_gon(l['con'])} lượt hỏi"))
    if l["token_gioi_han"]:
        con.append((l["token_con"] / l["token_gioi_han"], f"{_token_gon(l['token_con'])} token"))
    it_nhat = min(x[0] for x in con) if con else 1.0
    ds = " và ".join(x[1] for x in con)
    if it_nhat <= 0:
        sang_thang = (hn + pd.offsets.MonthBegin(1)).strftime("%d/%m")
        return dict(l, muc="het", cau=f"Đã dùng hết mức AI của tháng này. Trợ lý mở lại ngày {sang_thang}; "
                    "các màn hình khác vẫn dùng bình thường, bản tin và tin nhắn dùng câu mẫu.")
    if it_nhat <= 0.2:
        return dict(l, muc="sap_het", cau=f"Sắp hết mức AI tháng này: chỉ còn {ds}.")
    return dict(l, muc="du", cau=f"Mức AI tháng này còn {ds}.")


def ghi_token_ai(kho, khach, hn, so_token):
    """Cộng số token THẬT vừa dùng vào mức dùng tháng này (gọi sau khi dịch vụ AI trả lời, kể cả khi lỗi giữa chừng)."""
    so_token = int(so_token or 0)
    if so_token <= 0:
        return
    loc = {"ma_kho": khach["ma_kho"], "thang": _thang(hn)}
    doc = kho.tim_mot("luot_ai", **loc) or {}
    if not kho.sua("luot_ai", loc, {"so_token": int(doc.get("so_token", 0)) + so_token}):
        kho.them("luot_ai", dict(loc, so_luot=0, so_token=so_token))


def thong_tin(khach, hn):
    """Gói của một khách, để giao diện biết hiện / khoá tính năng nào."""
    g, n = GOI[khach["goi"]], con_ngay(khach, hn)
    return {"ma": khach["goi"], "ten": g["ten"], "ngay_het_han": khach["ngay_het_han"], "con_ngay": n, "het_han": n < 0,
            "toi_da_mat_hang": g["toi_da_mat_hang"], "toi_da_chu_hang": g["toi_da_chu_hang"], "luot_ai_thang": g["luot_ai"],
            "token_ai_thang": g.get("token_ai"),
            "tinh_nang": [] if n < 0 else list(g["tinh_nang"])}


# ------------------------------------------------------------------ mua gói (người quản lý kho)
def thong_tin_chuyen_khoan():
    ngan_hang, so_tk, chu_tk = (os.environ.get(k, "").strip() for k in
                                ("SMARTSTOCK_NGAN_HANG", "SMARTSTOCK_SO_TAI_KHOAN", "SMARTSTOCK_CHU_TAI_KHOAN"))
    return {"da_cau_hinh": bool(ngan_hang and so_tk), "ngan_hang": ngan_hang, "so_tai_khoan": so_tk, "chu_tai_khoan": chu_tk}


def _yc_ra(yc):
    return dict(yc, ten_goi=GOI[yc["goi"]]["ten"], ten_trang_thai=TEN_TRANG_THAI_YC[yc["trang_thai"]])


def tao_yeu_cau(pv, ma_goi, so_thang, hn):
    """Tạo yêu cầu mua / gia hạn. Yêu cầu cũ còn chờ của kho này bị huỷ (mỗi lúc chỉ một yêu cầu chờ)."""
    if ma_goi not in GOI or not GOI[ma_goi]["mua_duoc"]:
        raise dv.LoiNhap("Gói này không mua trực tiếp được. Gói Doanh nghiệp hãy gửi liên hệ.")
    n = dv._so(so_thang, "Số tháng", 1, 12, nguyen=True)
    if n not in THANG_HOP_LE:
        raise dv.LoiNhap("Hãy chọn 1, 3, 6 hoặc 12 tháng.")
    g = GOI[ma_goi]                                           # hạ gói khi đang dùng vượt giới hạn gói mới: nói trước, không để trả tiền rồi kẹt
    so_mh, so_ch = len(pv.tim("mat_hang")), len(chu_hang_dang_gui(pv))
    if g["toi_da_mat_hang"] is not None and so_mh > g["toi_da_mat_hang"]:
        raise dv.LoiNhap(f"Kho đang có {so_mh} mặt hàng, gói {g['ten']} chỉ quản lý tối đa {g['toi_da_mat_hang']}. "
                         "Hãy chọn gói cao hơn, hoặc bớt mặt hàng trước khi chuyển gói.")
    if g["toi_da_chu_hang"] is not None and so_ch > g["toi_da_chu_hang"]:
        raise dv.LoiNhap(f"Kho đang có {so_ch} chủ hàng gửi hàng, gói {g['ten']} chỉ cho tối đa {g['toi_da_chu_hang']}. Hãy chọn gói cao hơn.")
    khach = pv.kho.tim_mot("khach", ma_kho=pv.ma_kho)
    pv.sua("yeu_cau_thanh_toan", {"trang_thai": "cho_xac_nhan"}, {"trang_thai": "huy"})
    ma = dv._ma("tt").upper().replace("TT-", "")
    yc = {"ma": ma, "goi": ma_goi, "so_thang": n, "so_tien": gia(ma_goi, n), "noi_dung_ck": f"SS {ma}", "trang_thai": "cho_xac_nhan",
          "ngay_tao": dv.chuoi_ngay(hn), "luc_tao": dv.bay_gio().isoformat(), "ngay_xu_ly": None, "ly_do": "",
          "han_du_kien": han_moi(khach, ma_goi, n, hn) if khach else None}     # nếu được xác nhận hôm nay: để kho thấy trước khi chuyển tiền
    pv.them("yeu_cau_thanh_toan", yc)
    return _yc_ra(dict(yc, ma_kho=pv.ma_kho))


def yeu_cau_cua_toi(pv):
    return sorted((_yc_ra(y) for y in pv.tim("yeu_cau_thanh_toan")), key=lambda y: (y["ngay_tao"], y.get("luc_tao", "")), reverse=True)[:10]


def huy_yeu_cau(pv, ma):
    if not pv.sua("yeu_cau_thanh_toan", {"ma": ma, "trang_thai": "cho_xac_nhan"}, {"trang_thai": "huy"}):
        raise dv.LoiNhap("Không có yêu cầu nào đang chờ với mã này.")


def gui_lien_he(kho, d, hn):
    """Liên hệ gói Doanh nghiệp (trang bảng giá, không cần đăng nhập)."""
    ten, lien_he = str(d.get("ten") or "").strip()[:80], str(d.get("lien_he") or "").strip()[:120]
    if len(ten) < 2 or len(lien_he) < 6:
        raise dv.LoiNhap("Cần nhập tên và email hoặc số điện thoại để chúng tôi liên hệ lại.")
    kho.them("lien_he", {"ma": dv._ma("lh"), "ten": ten, "lien_he": lien_he, "loi_nhan": str(d.get("loi_nhan") or "").strip()[:500],
                         "ngay": dv.chuoi_ngay(hn), "da_xu_ly": False})


# ------------------------------------------------------------------ quản trị (admin)
def ds_khach(kho, hn):
    ra = []
    for k in kho.tim("khach"):
        n = con_ngay(k, hn)
        ra.append({"ma_kho": k["ma_kho"], "ten": k["ten"], "chu": k.get("chu", ""), "goi": k["goi"], "ten_goi": GOI[k["goi"]]["ten"],
                   "nganh": nganh.lay(k.get("nganh"))["ten"], "ngay_bat_dau": k.get("ngay_bat_dau"), "ngay_het_han": k["ngay_het_han"],
                   "con_ngay": n, "trang_thai": "het_han" if n < 0 else "sap_het" if n <= NGAY_SAP_HET else "con_han",
                   "so_tai_khoan": len(kho.tim("tai_khoan", ma_kho=k["ma_kho"])),
                   "so_mat_hang": len(kho.tim("mat_hang", ma_kho=k["ma_kho"])), "da_nhac": k.get("da_nhac")})
    return sorted(ra, key=lambda r: r["con_ngay"])


def han_moi(khach, ma_goi, so_thang, hn):
    """Ngày hết hạn sau khi mua so_thang tháng gói ma_goi. Cùng gói: nối tiếp ngày hết hạn cũ (hết hạn rồi / đang dùng thử thì từ
    hôm nay). ĐỔI GÓI giữa kỳ: số ngày còn lại của gói cũ được QUY ĐỔI THEO GIÁ TRỊ sang gói mới (ngày × giá cũ ÷ giá mới), nếu
    không thì trả 12 tháng gói rẻ rồi 1 tháng gói đắt là cả 13 tháng thành gói đắt, và mua 1 tháng gói rẻ làm mất giá trị đã trả."""
    if khach["goi"] == "dung_thu":
        goc = hn
    else:
        goc = max(pd.Timestamp(khach["ngay_het_han"]), hn)
        gia_cu, gia_moi = GOI[khach["goi"]]["gia_thang"], GOI[ma_goi]["gia_thang"]
        if khach["goi"] != ma_goi and gia_cu and gia_moi:
            goc = hn + pd.Timedelta(days=int(round(max(0, con_ngay(khach, hn)) * gia_cu / gia_moi)))
    return dv.chuoi_ngay(goc + pd.DateOffset(months=so_thang))


def _dat_goi(kho, khach, ma_goi, so_thang, hn):
    moi = han_moi(khach, ma_goi, so_thang, hn)
    kho.sua("khach", {"ma_kho": khach["ma_kho"]}, {"goi": ma_goi, "ngay_het_han": moi, "da_nhac": None})
    return moi


def gia_han(kho, ma_kho, so_thang, hn, ma_goi=None):
    """Admin gia hạn tay (vd. khách gói Doanh nghiệp đã ký hợp đồng). ma_goi: đổi gói cùng lúc (tuỳ chọn)."""
    k = kho.tim_mot("khach", ma_kho=ma_kho)
    if not k:
        raise dv.LoiNhap("Không tìm thấy khách.")
    n = dv._so(so_thang, "Số tháng gia hạn", 1, 36, nguyen=True)
    if ma_goi and ma_goi not in GOI:
        raise dv.LoiNhap("Gói không hợp lệ.")
    goc = max(pd.Timestamp(k["ngay_het_han"]), hn)                         # hết hạn rồi thì tính từ hôm nay
    moi = dv.chuoi_ngay(goc + pd.DateOffset(months=n))
    kho.sua("khach", {"ma_kho": ma_kho}, {"ngay_het_han": moi, "da_nhac": None, **({"goi": ma_goi} if ma_goi else {})})
    return moi


def ghi_da_nhac(kho, ma_kho, hn):
    if not kho.sua("khach", {"ma_kho": ma_kho}, {"da_nhac": dv.chuoi_ngay(hn)}):
        raise dv.LoiNhap("Không tìm thấy khách.")


def ds_yeu_cau(kho):
    ten = {k["ma_kho"]: k["ten"] for k in kho.tim("khach")}
    thu_tu = {"cho_xac_nhan": 0, "da_xac_nhan": 1, "tu_choi": 2, "huy": 3}
    ds = [dict(_yc_ra(y), ten_khach=ten.get(y["ma_kho"], "?")) for y in kho.tim("yeu_cau_thanh_toan") if y["trang_thai"] != "huy"]
    return sorted(ds, key=lambda y: (thu_tu[y["trang_thai"]], y["ngay_tao"]), reverse=False)


def _yc_cho(kho, ma):
    yc = kho.tim_mot("yeu_cau_thanh_toan", ma=ma)
    if not yc or yc["trang_thai"] != "cho_xac_nhan":
        raise dv.LoiNhap("Không có yêu cầu nào đang chờ với mã này.")
    return yc


def xac_nhan_thanh_toan(kho, ma, hn):
    """Admin xác nhận đã nhận đủ tiền: đặt gói và gia hạn cho kho đó."""
    yc = _yc_cho(kho, ma)
    khach = kho.tim_mot("khach", ma_kho=yc["ma_kho"])
    loai = "mua_moi" if khach["goi"] == "dung_thu" else "gia_han" if khach["goi"] == yc["goi"] else "doi_goi"
    moi = _dat_goi(kho, khach, yc["goi"], yc["so_thang"], hn)
    kho.sua("yeu_cau_thanh_toan", {"ma_kho": yc["ma_kho"], "ma": ma},
            {"trang_thai": "da_xac_nhan", "ngay_xu_ly": dv.chuoi_ngay(hn), "loai": loai})
    return moi


def tu_choi_thanh_toan(kho, ma, ly_do, hn):
    yc = _yc_cho(kho, ma)
    kho.sua("yeu_cau_thanh_toan", {"ma_kho": yc["ma_kho"], "ma": ma},
            {"trang_thai": "tu_choi", "ngay_xu_ly": dv.chuoi_ngay(hn), "ly_do": str(ly_do or "").strip()[:200]})


def ds_lien_he(kho):
    return sorted(kho.tim("lien_he"), key=lambda x: (x["da_xu_ly"], x["ngay"]), reverse=False)


def xu_ly_lien_he(kho, ma):
    if not kho.sua("lien_he", {"ma": ma}, {"da_xu_ly": True}):
        raise dv.LoiNhap("Không tìm thấy liên hệ.")


def thong_ke(kho, hn):
    """Số liệu VẬN HÀNH dịch vụ (không phải số liệu kinh doanh của khách): khách theo gói, doanh thu gói ước tính."""
    khach = kho.tim("khach")
    con = [k for k in khach if not het_han(k, hn)]
    thang = dv.chuoi_ngay(hn)[:7]
    da_thu = [y for y in kho.tim("yeu_cau_thanh_toan", trang_thai="da_xac_nhan") if (y.get("ngay_xu_ly") or "")[:7] == thang]
    return {"so_khach": len(khach), "con_han": len(con),
            "theo_goi": {GOI[m]["ten"]: sum(k["goi"] == m for k in con) for m in GOI},
            "doanh_thu_thang_uoc_tinh": sum(GOI[k["goi"]]["gia_thang"] or 0 for k in con),
            "da_thu_thang_nay": sum(y["so_tien"] for y in da_thu),
            "yeu_cau_cho": len(kho.tim("yeu_cau_thanh_toan", trang_thai="cho_xac_nhan")),
            "lien_he_chua_xu_ly": len(kho.tim("lien_he", da_xu_ly=False))}


# ------------------------------------------------------------------ admin: tổng quan thu nhập, gia hạn, dữ liệu
TEN_LOAI_TT = {"mua_moi": "Mua mới (từ dùng thử)", "gia_han": "Gia hạn", "doi_goi": "Đổi gói"}


def _da_thu(kho):
    return [y for y in kho.tim("yeu_cau_thanh_toan", trang_thai="da_xac_nhan") if y.get("ngay_xu_ly")]


def _thang_lui(hn, n):
    dau = pd.Timestamp(hn).to_period("M")
    return [str(dau - i) for i in range(n - 1, -1, -1)]


def bao_cao_tong(kho, hn):
    """Thu nhập bán dịch vụ, gia hạn và lượt AI. Doanh thu chỉ tính tiền ĐÃ XÁC NHẬN (không tính yêu cầu đang chờ)."""
    khach, thu = kho.tim("khach"), _da_thu(kho)
    nam_nay = dv.chuoi_ngay(hn)[:4]
    theo_thang = [{"thang": t, "so_tien": sum(y["so_tien"] for y in thu if y["ngay_xu_ly"][:7] == t),
                   "so_giao_dich": sum(y["ngay_xu_ly"][:7] == t for y in thu)} for t in _thang_lui(hn, 12)]
    tt_cuoi = {}
    for y in sorted(thu, key=lambda y: (y["ngay_xu_ly"], y.get("luc_tao", ""))):
        tt_cuoi[y["ma_kho"]] = y
    tra_phi = [k for k in khach if k["goi"] != "dung_thu" and not het_han(k, hn)]

    def thang_quy_doi(k):                                      # MRR: tiền mỗi tháng theo lần trả gần nhất (trả năm được giảm)
        y = tt_cuoi.get(k["ma_kho"])
        if y and y["goi"] == k["goi"]:
            return y["so_tien"] / y["so_thang"]
        return GOI[k["goi"]]["gia_thang"] or 0

    mrr = round(sum(thang_quy_doi(k) for k in tra_phi))
    theo_goi = [{"ma": m, "ten": GOI[m]["ten"], "so_khach": sum(k["goi"] == m and not het_han(k, hn) for k in khach),
                 "mrr": round(sum(thang_quy_doi(k) for k in tra_phi if k["goi"] == m)),
                 "da_thu_nam": sum(y["so_tien"] for y in thu if y["goi"] == m and y["ngay_xu_ly"][:4] == nam_nay)} for m in GOI]
    loai = {ten: sum(y.get("loai", "gia_han") == ten for y in thu) for ten in TEN_LOAI_TT}
    # Giữ chân 90 ngày: số lần gia hạn / đổi gói trong 90 ngày qua so với số khách từng trả tiền đã quá hạn (trong 90 ngày) mà chưa trả lại
    da_tung_tra = {y["ma_kho"] for y in thu}
    de_mat = [k for k in khach if k["ma_kho"] in da_tung_tra and -90 <= con_ngay(k, hn) < 0]
    gia_han_90 = [y for y in thu if y.get("loai", "gia_han") in ("gia_han", "doi_goi") and (hn - pd.Timestamp(y["ngay_xu_ly"])).days <= 90]
    het_dung_thu = [k for k in khach if k["goi"] == "dung_thu" and het_han(k, hn)]
    mua_tu_dung_thu = {y["ma_kho"] for y in thu if y.get("loai") == "mua_moi"}
    luot = [dict(luot_ai(kho, k, hn), ma_kho=k["ma_kho"], ten=k["ten"], ten_goi=GOI[k["goi"]]["ten"]) for k in khach]
    tong_luot = sum(x["da_dung"] for x in luot)
    tong_token = sum(x["token_da_dung"] for x in luot)
    return {
        "hom_nay": dv.chuoi_ngay(hn),
        "thu_nhap": {"mrr": mrr, "arr": mrr * 12, "thang_nay": theo_thang[-1]["so_tien"], "thang_truoc": theo_thang[-2]["so_tien"],
                     "nam_nay": sum(y["so_tien"] for y in thu if y["ngay_xu_ly"][:4] == nam_nay),
                     "tong": sum(y["so_tien"] for y in thu), "theo_thang": theo_thang, "theo_goi": theo_goi,
                     "arpa": round(mrr / len(tra_phi)) if tra_phi else 0, "so_khach_tra_phi": len(tra_phi),
                     "cho_xac_nhan": sum(y["so_tien"] for y in kho.tim("yeu_cau_thanh_toan", trang_thai="cho_xac_nhan"))},
        "gia_han": {"so_lan": loai, "ten_loai": TEN_LOAI_TT,
                    "sap_het": sum(0 <= con_ngay(k, hn) <= NGAY_SAP_HET for k in khach),
                    "het_han_30": sum(-30 <= con_ngay(k, hn) < 0 for k in khach),
                    "da_nhac": sum(bool(k.get("da_nhac")) and con_ngay(k, hn) <= NGAY_SAP_HET for k in khach),
                    "gia_han_90_ngay": len(gia_han_90), "de_mat_90_ngay": len(de_mat),
                    "ty_le_giu_chan": (len(gia_han_90) / (len(gia_han_90) + len(de_mat))) if (gia_han_90 or de_mat) else None,
                    "dung_thu_dang_chay": sum(k["goi"] == "dung_thu" and not het_han(k, hn) for k in khach),
                    "ty_le_chuyen_doi": (len(mua_tu_dung_thu) / (len(mua_tu_dung_thu) + len(het_dung_thu)))
                    if (mua_tu_dung_thu or het_dung_thu) else None},
        "ai": {"tong_luot_thang": tong_luot, "tong_token_thang": tong_token,
               # tiền trả OpenAI tính theo TOKEN thật; ước tính theo lượt chỉ để so sánh khi kho chưa dùng mô hình nào khác
               "chi_phi_uoc_tinh": round(tong_token * CHI_PHI_TRIEU_TOKEN / 1_000_000) or tong_luot * CHI_PHI_LUOT_AI,
               "chi_phi_trieu_token": CHI_PHI_TRIEU_TOKEN, "chi_phi_mot_luot": CHI_PHI_LUOT_AI,
               "theo_kho": sorted(luot, key=lambda x: -x["da_dung"])},
        "ngay_dung_thu": NGAY_DUNG_THU,
    }


def _hoat_dong(doanh_so, ma_mat_hang, hn, so_ngay=30):
    """(số ngày có ghi số bán trong so_ngay ngày trước hôm nay, ngày ghi gần nhất) của một nhóm mặt hàng.
    Hôm nay chưa hết ngày nên không tính vào cửa sổ. Chỉ đếm NGÀY, không đọc số lượng."""
    tu, den = dv.chuoi_ngay(hn - pd.Timedelta(days=so_ngay)), dv.chuoi_ngay(hn)
    ngay = set()
    for d in doanh_so:
        if d["ma_mat_hang"] in ma_mat_hang:
            ngay.update(n for n in d.get("chuoi", {}) if n <= den)
    return sum(tu <= n < den for n in ngay), (max(ngay) if ngay else None)


def du_lieu_khach(kho, hn):
    """Dữ liệu từng kho và từng chủ hàng (sạp) để admin lọc / sắp xếp. Chỉ có ĐẾM và MỨC HOẠT ĐỘNG, không có số bán hay tiền hàng."""
    thu, kho_ra, ch_ra = _da_thu(kho), [], []
    han_7 = dv.chuoi_ngay(hn + pd.Timedelta(days=7))
    for k in kho.tim("khach"):
        mk, n = k["ma_kho"], con_ngay(k, hn)
        mat_hang, lo = kho.tim("mat_hang", ma_kho=mk), [x for x in kho.tim("lo_hang", ma_kho=mk) if x["so_luong"] > 0]
        doanh_so, tai_khoan = kho.tim("doanh_so", ma_kho=mk), kho.tim("tai_khoan", ma_kho=mk)
        cua_chu_kho = ma_chu_hang_cua_chu_kho(kho, mk)
        co_tk = {t.get("ma_chu_hang") for t in tai_khoan if t["vai_tro"] == "chu_hang"} - {None}
        ngay_ghi, ghi_cuoi = _hoat_dong(doanh_so, {m["ma"] for m in mat_hang}, hn)
        dang_gui = {m.get("ma_chu_hang") for m in mat_hang} - {None} - cua_chu_kho
        l = luot_ai(kho, k, hn)
        chung = {"ma_kho": mk, "ten_kho": k["ten"], "goi": k["goi"], "ten_goi": GOI[k["goi"]]["ten"],
                 "trang_thai": "het_han" if n < 0 else "sap_het" if n <= NGAY_SAP_HET else "con_han"}
        kho_ra.append(dict(chung, chu=k.get("chu", ""), nganh=nganh.lay(k.get("nganh"))["ten"], ngay_bat_dau=k.get("ngay_bat_dau"),
                           ngay_het_han=k["ngay_het_han"], con_ngay=n, so_chu_hang=len(dang_gui),
                           toi_da_chu_hang=GOI[k["goi"]]["toi_da_chu_hang"], so_tk_chu_hang=len(co_tk),
                           so_mat_hang=len(mat_hang), so_lo=len(lo), so_lo_sap_het_han=sum(x["han_su_dung"] <= han_7 for x in lo),
                           ngay_ghi_30=ngay_ghi, ghi_cuoi=ghi_cuoi, luot_ai=l["da_dung"], gioi_han_ai=l["gioi_han"],
                           da_tra=sum(y["so_tien"] for y in thu if y["ma_kho"] == mk), so_lan_tra=sum(y["ma_kho"] == mk for y in thu)))
        mh_cua = {}
        for m in mat_hang:
            mh_cua.setdefault(m.get("ma_chu_hang"), set()).add(m["ma"])
        for ch in kho.tim("chu_hang", ma_kho=mk):
            ma_mh = mh_cua.get(ch["ma"], set())
            lo_ch = [x for x in lo if x["ma_mat_hang"] in ma_mh]
            ng, cuoi = _hoat_dong(doanh_so, ma_mh, hn)
            ch_ra.append(dict(chung, ma=ch["ma"], ten=ch["ten"], la_chu_kho=ch["ma"] in cua_chu_kho, co_tai_khoan=ch["ma"] in co_tk,
                              dang_gui=bool(ma_mh), so_mat_hang=len(ma_mh), so_lo=len(lo_ch),
                              so_lo_sap_het_han=sum(x["han_su_dung"] <= han_7 for x in lo_ch), ngay_ghi_30=ng, ghi_cuoi=cuoi))
    return {"hom_nay": dv.chuoi_ngay(hn), "kho": kho_ra, "chu_hang": ch_ra}
