# -*- coding: utf-8 -*-
"""
TẦNG DỊCH VỤ: nối dữ liệu đã lưu (qua PhamVi) với lõi tính toán trong tinh_toan/.

Không import FastAPI ở đây (để kiểm thử được bằng hàm thường). Lỗi do người dùng nhập sai ném `LoiNhap`
với câu tiếng Việt; tầng API đổi thành mã 400.

Các nhóm hàm:
  1. Tiện ích ngày, đổi kiểu sang JSON
  2. Danh mục: chủ hàng, nhà cung cấp, mặt hàng
  3. Sổ bán hàng (ghi cuối ngày, tải file) và lô hàng tồn kho
  4. Tính: dự báo → khuyến nghị cho từng mặt hàng, tổng quan kho, chi tiết một mặt hàng
  5. Đơn hàng: gộp theo nhà cung cấp → đặt → nhà cung cấp xác nhận qua liên kết → nhận hàng (đo lead time)
  (Gói dịch vụ và quản trị khách: may_chu/goi_dich_vu.py; tài khoản: may_chu/xac_thuc.py)
"""
import difflib
import hashlib
import io
import json
import math
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from tinh_toan import du_bao_ai
from tinh_toan import khuyen_nghi as kn
from tinh_toan import loi
from tinh_toan import nganh

SO_NGAY_DU_BAO = 150
DON_DANG_VE = ("da_dat", "ncc_xac_nhan")
TEN_TRANG_THAI_DON = {"nhap": "Đơn nháp", "da_dat": "Đã đặt, chờ nhà cung cấp xác nhận", "ncc_xac_nhan": "Nhà cung cấp đã xác nhận",
                      "da_ve": "Hàng đã về", "huy": "Đã huỷ"}


class LoiNhap(ValueError):
    """Người dùng nhập sai hoặc thao tác không hợp lệ: thông báo hiển thị nguyên văn.
    truong: ô bị sai (vd. "gia_von") để giao diện tô đỏ đúng ô; None nếu lỗi không gắn với ô nào."""

    def __init__(self, cau="", truong=None):
        super().__init__(cau)
        self.truong = truong


class CanXacNhan(LoiNhap):
    """Dữ liệu hợp lệ nhưng có điểm hay do gõ nhầm (giá bán thấp hơn giá vốn…): chỉ lưu khi người dùng xác nhận,
    tức gửi lại kèm "xac_nhan_canh_bao": true. canh_bao = [{truong, cau}]."""

    def __init__(self, canh_bao):
        super().__init__("Kiểm tra lại trước khi lưu: " + " ".join(c["cau"] for c in canh_bao), canh_bao[0]["truong"])
        self.canh_bao = canh_bao


# ----------------------------------------------------------------------------
# 1. TIỆN ÍCH
# ----------------------------------------------------------------------------
GIO_VIET_NAM = timezone(timedelta(hours=7))                  # Việt Nam không đổi giờ mùa hè nên lệch cố định +7


def bay_gio():
    """Giờ Việt Nam (không kèm múi giờ, để so được với mốc đã lưu). MỌI chỗ cần "bây giờ" gọi hàm này: máy chủ đặt ở múi giờ
    khác (Hugging Face chạy giờ UTC) thì "hôm nay" vẫn đổi lúc nửa đêm Việt Nam và kiểm tra cuối ngày vẫn chạy lúc 21h Việt Nam."""
    return datetime.now(GIO_VIET_NAM).replace(tzinfo=None)


def hom_nay():
    """Ngày hôm nay theo giờ Việt Nam; đặt SMARTSTOCK_HOM_NAY=YYYY-MM-DD để cố định khi kiểm thử."""
    return pd.Timestamp(os.environ.get("SMARTSTOCK_HOM_NAY") or bay_gio()).normalize()


def chuoi_ngay(d):
    return pd.Timestamp(d).strftime("%Y-%m-%d")


def luc_nay(hn):
    """Thời điểm ghi: ngày của app (có thể bị đặt cố định khi chạy thử) + giờ thật. nhat_ky.luc dùng chung hàm này."""
    return f"{chuoi_ngay(hn)}T{bay_gio():%H:%M:%S}"


def chuoi_ngay_hoac_none(d):
    """Ngày để LƯU: None / NaT giữ nguyên None, còn lại thành chuỗi "YYYY-MM-DD".
    Lưu thẳng pd.Timestamp sẽ hỏng khi kho dữ liệu là file JSON (MongoDB thì nhận, nên lỗi chỉ lộ ra trên Spaces)."""
    return None if d is None or pd.isna(d) else chuoi_ngay(d)


def doc_ngay(s, ten="Ngày"):
    try:
        return pd.Timestamp(str(s)).normalize()
    except Exception:                                        # noqa: BLE001
        raise LoiNhap(f"{ten} '{s}' không hợp lệ. Dùng dạng năm-tháng-ngày, ví dụ 2026-11-24.") from None


def ngay_vn(d):
    return pd.Timestamp(d).strftime("%d/%m")


def sach(o):
    """Đổi kiểu numpy / pandas sang kiểu JSON ghi được."""
    if isinstance(o, dict):
        return {k: sach(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray, pd.Index)):
        return [sach(v) for v in o]
    if isinstance(o, (pd.Timestamp, np.datetime64)):
        return chuoi_ngay(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return float(o) if np.isfinite(o) else None
    return o


def _ma(tien_to):
    return f"{tien_to}-{secrets.token_hex(4)}"


def _so(v, ten, thap=None, cao=None, nguyen=False, trong=False, truong=None):
    if v in (None, "") and trong:
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise LoiNhap(f"{ten} phải là một con số.", truong) from None
    if not np.isfinite(x) or (thap is not None and x < thap) or (cao is not None and x > cao):
        khoang = f"từ {_so_gon_g(thap)} đến {_so_gon_g(cao)}" if thap is not None and cao is not None else f"không nhỏ hơn {_so_gon_g(thap)}"
        raise LoiNhap(f"{ten} phải {khoang}.", truong)
    if nguyen and abs(x - round(x)) > 1e-9:
        raise LoiNhap(f"{ten} phải là số nguyên (không có phần lẻ).", truong)
    return int(round(x)) if nguyen else x


def _so_gon_g(x):
    """Số trong câu báo lỗi: 100000000 → "100.000.000", 0.999 → "0,999"."""
    return _so_gon(x) if float(x).is_integer() and abs(x) >= 1000 else f"{x:g}".replace(".", ",")


# ----------------------------------------------------------------------------
# 2. DANH MỤC
# ----------------------------------------------------------------------------
def goi_nganh(pv):
    khach = pv.kho.tim_mot("khach", ma_kho=pv.ma_kho) or {}
    return khach.get("nganh") or nganh.MAC_DINH


def _ten_chua_dung(pv, bang, ten, ma, goi_la):
    """Chủ hàng / nhà cung cấp trùng tên (không kể hoa thường, dấu) thì file Excel và trợ lý AI, vốn tìm theo TÊN, sẽ chọn bừa một."""
    trung = next((x for x in pv.tim(bang) if x["ma"] != ma and loi._bo_dau(x["ten"]) == loi._bo_dau(ten)), None)
    if trung:
        raise LoiNhap(f"Đã có {goi_la} tên '{trung['ten']}'. Hãy đặt tên khác để phân biệt (vd. thêm số sạp, tên chợ).")


def luu_chu_hang(pv, d, ma=None):
    ten = str(d.get("ten") or "").strip()
    if not ten:
        raise LoiNhap("Cần nhập tên chủ hàng.")
    _ten_chua_dung(pv, "chu_hang", ten, ma, "chủ hàng")
    gt = {"ten": ten, "dien_thoai": str(d.get("dien_thoai") or "").strip()}
    if ma:
        if not pv.sua("chu_hang", {"ma": ma}, gt):
            raise LoiNhap("Không tìm thấy chủ hàng.")
        return ma
    ma = _ma("ch")
    pv.them("chu_hang", dict(gt, ma=ma))
    return ma


def xoa_chu_hang(pv, ma):
    """Chỉ xoá chủ hàng không còn gì gắn với họ: không còn mặt hàng, không có tài khoản đăng nhập (kể cả phần hàng của chính
    chủ kho). Mã mời chưa dùng của họ bị thu hồi luôn, để không ai đăng ký được tài khoản cho một chủ hàng đã xoá."""
    ch = pv.tim_mot("chu_hang", ma=ma)
    if not ch:
        raise LoiNhap("Không tìm thấy chủ hàng.")
    if pv.tim("mat_hang", ma_chu_hang=ma):
        raise LoiNhap("Chủ hàng này còn mặt hàng trong kho. Hãy chuyển hoặc xoá các mặt hàng đó trước.")
    tk = pv.kho.tim("tai_khoan", ma_kho=pv.ma_kho, ma_chu_hang=ma)                  # tài khoản của CHÍNH kho này
    if any(t["vai_tro"] == "chu_kho" for t in tk):
        raise LoiNhap(f"'{ch['ten']}' là phần hàng của chính kho (gắn với tài khoản quản lý kho) nên không xoá được.")
    if tk:
        raise LoiNhap(f"{ch['ten']} đã có tài khoản xem hàng nên không xoá được: lịch sử và tài khoản của họ gắn với tên này. "
                      "Không còn gửi hàng thì cứ để nguyên, chủ hàng không có mặt hàng không tính vào giới hạn của gói.")
    pv.xoa("ma_moi", ma_chu_hang=ma, da_dung=False)
    pv.xoa("chu_hang", ma=ma)


def luu_nha_cung_cap(pv, d, ma=None):
    ten = str(d.get("ten") or "").strip()
    if not ten:
        raise LoiNhap("Cần nhập tên nhà cung cấp.")
    _ten_chua_dung(pv, "nha_cung_cap", ten, ma, "nhà cung cấp")
    gt = {"ten": ten, "lien_he": str(d.get("lien_he") or "").strip(),
          "lead_time_ngay": _so(d.get("lead_time_ngay"), "Số ngày hàng về", 0.5, 60),
          "do_lech_lead_time": _so(d.get("do_lech_lead_time", 0.5), "Độ lệch số ngày hàng về", 0, 30)}
    if ma:
        if not pv.sua("nha_cung_cap", {"ma": ma}, gt):
            raise LoiNhap("Không tìm thấy nhà cung cấp.")
        return ma
    ma = _ma("ncc")
    pv.them("nha_cung_cap", dict(gt, ma=ma))
    return ma


def _don_chua_xong(pv, **loc):
    """Đơn nháp và đơn đang về (chưa nhận, chưa huỷ): thứ gì còn nằm trong đó thì chưa xoá được."""
    return [d for d in pv.tim("don_hang", **loc) if d["trang_thai"] in ("nhap",) + DON_DANG_VE]


def xoa_nha_cung_cap(pv, ma):
    if not pv.tim_mot("nha_cung_cap", ma=ma):
        raise LoiNhap("Không tìm thấy nhà cung cấp.")
    if pv.tim("mat_hang", ma_ncc=ma):
        raise LoiNhap("Còn mặt hàng nhập từ nhà cung cấp này. Hãy đổi nhà cung cấp cho các mặt hàng đó trước.")
    if _don_chua_xong(pv, ma_ncc=ma):                         # xoá rồi thì đơn nháp không đặt được, đơn đang về mất tên nơi giao
        raise LoiNhap("Nhà cung cấp này còn đơn nháp hoặc đơn đang về. Vào Đơn hàng để nhận hàng hoặc huỷ các đơn đó trước.")
    pv.xoa("nha_cung_cap", ma=ma)


def chuan_ma_vach(v):
    """Mã vạch dạng chuỗi gọn. Excel hay đọc EAN-13 thành số thực (8934563138165.0) nên bỏ phần .0."""
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return ""
    if isinstance(v, (int, np.integer)) or (isinstance(v, (float, np.floating)) and float(v).is_integer()):
        return str(int(v))
    return str(v).strip().replace(" ", "")


def _ma_vach_hop_le(pv, v, ma_chu_hang, ma=None):
    """Mã vạch tuỳ chọn. Cùng một mã có thể thuộc nhiều chủ hàng (hai sạp cùng bán một loại kẹo), nhưng không trùng
    trong hàng của MỘT chủ hàng, vì quét mã phải ra đúng một mặt hàng."""
    mv = chuan_ma_vach(v)
    if not mv:
        return None
    if not re.fullmatch(r"[0-9A-Za-z.\-]{4,64}", mv):
        raise LoiNhap(f"Mã vạch '{mv}' không hợp lệ: chỉ gồm chữ số hoặc chữ cái, từ 4 đến 64 ký tự.")
    trung = [m for m in pv.tim("mat_hang", ma_vach=mv, ma_chu_hang=ma_chu_hang) if m["ma"] != ma]
    if trung:
        raise LoiNhap(f"Mã vạch {mv} đã dùng cho '{trung[0]['ten']}' của cùng chủ hàng.")
    return mv


def tim_ma_vach(pv, ma_vach, ma_chu_hang=None):
    """Mặt hàng mang mã vạch này (chủ hàng: chỉ hàng của mình), kèm tên chủ hàng để chọn khi trùng mã."""
    mv = chuan_ma_vach(ma_vach)
    if not mv:
        return []
    ten_ch = {c["ma"]: c["ten"] for c in pv.tim("chu_hang")}
    ds = [m for m in pv.tim("mat_hang", ma_vach=mv) if not ma_chu_hang or m.get("ma_chu_hang") == ma_chu_hang]
    return [{"ma": m["ma"], "ten": m["ten"], "don_vi": m["don_vi"], "ma_chu_hang": m.get("ma_chu_hang"),
             "ten_chu_hang": ten_ch.get(m.get("ma_chu_hang"), "")} for m in sorted(ds, key=lambda m: m["ten"])]


# LUẬT NHẬP MẶT HÀNG: một nguồn cho kiểm tra ở máy chủ, chú thích trên form (gửi qua /api/danh-muc) và sheet "Hướng dẫn"
# của file Excel mẫu. thap / cao: khoảng cho phép; nguyen: phải là số nguyên; goi_y: một dòng dưới ô; giai_thich + vi_du: phần "?".
GIA_TOI_DA = 100_000_000
DON_VI_GOI_Y = ["gói", "hộp", "cái", "chai", "lon", "hũ", "bịch", "túi", "kg", "bó", "cành", "chục"]
LUAT_MAT_HANG = {
    "ten": {"nhan": "Tên mặt hàng", "bat_buoc": True, "ky_tu": (2, 80),
            "goi_y": "2–80 ký tự, có chữ; không trùng mặt hàng đã có.",
            "giai_thich": "Ghi tên kèm cỡ gói nếu có nhiều loại để không lẫn khi ghi số bán hay quét mã. App so tên cả khi viết thiếu dấu, "
                          "nên 'Keo dua' và 'Kẹo dừa' là trùng. Tên gần giống mặt hàng đã có thì app hỏi lại trước khi lưu.",
            "vi_du": "Kẹo dừa Bến Tre (gói 200g)"},
    "don_vi": {"nhan": "Đơn vị", "ky_tu": (1, 20), "goi_y": "Đơn vị bán ra và đếm tồn: gói, hộp, cái…",
               "giai_thich": "Số bán, tồn kho và lượng nên đặt đều tính theo đơn vị này. Mua theo thùng nhưng bán từng gói thì ghi 'gói' "
                             "và điền Quy cách = số gói trong 1 thùng.",
               "vi_du": "gói"},
    "ma_chu_hang": {"nhan": "Hàng này của ai", "bat_buoc": True, "goi_y": "Chủ sạp gửi hàng này ở kho.",
                    "giai_thich": "Chủ sạp có tài khoản chỉ thấy mặt hàng ghi tên mình, và chỉ hàng của họ mới cần họ duyệt khi đặt. "
                                  "Hàng của chính kho thì chọn dòng '(chủ kho)'.",
                    "vi_du": "Sạp chị Mai"},
    "ma_ncc": {"nhan": "Nhập từ nhà cung cấp", "bat_buoc": True, "goi_y": "Nơi kho đặt hàng này.",
               "giai_thich": "Dùng để gộp đơn theo nhà cung cấp và tính số ngày hàng về (đo từ các đơn đã nhận).",
               "vi_du": "Chợ đầu mối Bình Tây"},
    "gia_von": {"nhan": "Giá vốn (đ)", "bat_buoc": True, "thap": 1, "cao": GIA_TOI_DA, "nguyen": False,
                "goi_y": "Giá nhập của 1 đơn vị (không phải 1 thùng).",
                "giai_thich": "Dùng tính tiền vốn nằm trong kho, tiền có thể mất vì hết hạn và lượng nên đặt mỗi lần. "
                              "Thùng 24 gói giá 240.000 đ thì giá vốn 1 gói là 10.000 đ. Dưới 500 đ app hỏi lại (hay do gõ thiếu số 0).",
                "vi_du": "10000"},
    "gia_ban": {"nhan": "Giá bán (đ)", "thap": 0, "cao": GIA_TOI_DA, "goi_y": "Giá bán ra 1 đơn vị; 0 nếu chưa biết.",
                "giai_thich": "Dùng tính tiền lãi mất đi khi hết hàng. App hỏi lại khi giá bán bằng 0, thấp hơn giá vốn (bán lỗ) "
                              "hoặc gấp hơn 5 lần giá vốn (hay do gõ thừa số 0).",
                "vi_du": "15000"},
    "han_dung_ngay": {"nhan": "Hạn dùng (ngày)", "thap": 1, "cao": 3650, "nguyen": True,
                      "goi_y": "Số ngày từ lúc hàng về tới khi hết hạn.",
                      "giai_thich": "App không đề xuất nhập nhiều hơn lượng bán kịp trước hạn. Ví dụ: bánh tươi 3 ngày, bánh pía 45 ngày, "
                                    "kẹo gói 180–365 ngày. App hỏi lại nếu hạn dùng không dài hơn số ngày hàng về của nhà cung cấp.",
                      "vi_du": "180"},
    "quy_cach": {"nhan": "Quy cách (mua theo bội số)", "thap": 1, "cao": 10000, "nguyen": True,
                 "goi_y": "Số đơn vị trong 1 kiện nhà cung cấp bán; mua lẻ ghi 1.",
                 "giai_thich": "Lượng nên đặt luôn là bội số của số này. Thùng 24 gói ghi 24: cần 137 gói thì app đề xuất 120 gói (5 thùng). "
                               "App hỏi lại nếu 1 kiện bán không hết trước hạn dùng.",
                 "vi_du": "24"},
    "ma_vach": {"nhan": "Mã vạch (tuỳ chọn)", "ky_tu": (4, 64), "goi_y": "Bấm vào ô rồi quét, hoặc gõ số in dưới vạch.",
                "giai_thich": "Quét mã để chọn nhanh mặt hàng khi ghi số bán hay nhập lô. Chỉ gồm chữ số / chữ cái, 4–64 ký tự; "
                              "hai mặt hàng của cùng một chủ sạp không được trùng mã. Mã EAN 8 / 12 / 13 số mà sai số kiểm tra thì app hỏi lại.",
                "vi_du": "8936100000010"},
    "uoc_luong": {"nhan": "Ước lượng bán mỗi ngày", "thap": 0, "cao": 100_000,
                  "goi_y": "Chỉ cần khi chưa có số bán: ít nhất ≤ thường ≤ nhiều nhất.",
                  "giai_thich": "Hàng mới chưa có số bán thì app dùng 3 con số này để tính; có số bán thật rồi app tự chuyển dần sang số đo. "
                                "Ngày nhiều nhất phải lớn hơn 0; gấp hơn 10 lần ngày thường thì app hỏi lại.",
                  "vi_du": "3 / 6 / 12"},
    "chi_phi_dat_hang": {"nhan": "Chi phí mỗi lần đặt hàng (đ)", "thap": 1, "cao": 50_000_000, "nang_cao": True,
                         "goi_y": "Tiền xe, công đi lấy cho 1 lần đặt.",
                         "giai_thich": "Đặt càng tốn công thì app đề xuất mỗi lần đặt nhiều hơn để ít lần đặt hơn.", "vi_du": "50000"},
    "ty_le_giu_hang_nam": {"nhan": "Tỷ lệ giữ hàng mỗi năm", "thap": 0.01, "cao": 2, "nang_cao": True,
                           "goi_y": "Chi phí giữ hàng 1 năm so với giá vốn (0,25 = 25 %).",
                           "giai_thich": "Gồm tiền vốn nằm chết, chỗ để, hao hụt. Tỷ lệ cao thì app đề xuất mỗi lần đặt ít hơn.", "vi_du": "0.25"},
    "muc_phuc_vu": {"nhan": "Mức yên tâm không hết hàng", "thap": 0.5, "cao": 0.999, "nang_cao": True,
                    "goi_y": "0,95 = 95 % số lần không hết hàng trước khi hàng mới về.",
                    "giai_thich": "Mức cao thì giữ thêm hàng dự phòng. 0,99 tốn vốn hơn 0,95 khá nhiều; hàng chủ lực mới nên để cao.",
                    "vi_du": "0.95"},
    "alpha": {"nhan": "Hệ số hạn dùng", "thap": kn.ALPHA_KHOANG[0], "cao": kn.ALPHA_KHOANG[1], "nang_cao": True,
              "goi_y": "Mỗi lần chỉ nhập lượng bán kịp trong phần này của hạn dùng.",
              "giai_thich": "0,6 nghĩa là hàng hạn 100 ngày thì mỗi lần nhập không quá lượng bán trong 60 ngày.", "vi_du": "0.6"},
    "ngan_sach": {"nhan": "Ngân sách tối đa mỗi lần đặt (đ)", "thap": 0, "nang_cao": True,
                  "goi_y": "Để trống nếu không giới hạn.",
                  "giai_thich": "Phải đủ mua ít nhất 1 kiện (giá vốn × quy cách), nếu không app không bao giờ đặt được.", "vi_du": "2000000"},
    "giu_cho": {"nhan": "Hàng khách đã đặt giữ", "thap": 0, "cao": 1_000_000, "nang_cao": True,
                "goi_y": "Số hàng đã hứa cho khách, không bán cho người khác.",
                "giai_thich": "App trừ số này khỏi hàng bán được khi tính có cần đặt thêm không.", "vi_du": "0"},
}


def _so_luat(v, k, trong=False):
    l = LUAT_MAT_HANG[k]
    return _so(v, l["nhan"], l.get("thap"), l.get("cao"), nguyen=l.get("nguyen", False), trong=trong, truong=k)


def _chu_luat(v, k, mac_dinh=""):
    """Chữ gọn một dòng theo luật số ký tự; phải có ít nhất một chữ cái."""
    l, s = LUAT_MAT_HANG[k], " ".join(str(v or "").split())
    if not s:
        if l.get("bat_buoc"):
            raise LoiNhap(f"Cần nhập {l['nhan'].lower()}.", k)
        return mac_dinh
    it, nhieu = l["ky_tu"]
    if not it <= len(s) <= nhieu:
        raise LoiNhap(f"{l['nhan']} cần từ {it} đến {nhieu} ký tự (đang có {len(s)}).", k)
    if not any(c.isalpha() for c in s):
        raise LoiNhap(f"{l['nhan']} cần có chữ, không chỉ số hay ký hiệu.", k)
    if s[0] in "=+@":
        raise LoiNhap(f"{l['nhan']} không được bắt đầu bằng = + @ (Excel sẽ hiểu là công thức).", k)
    return s


def _mat_hang_hop_le(pv, d, cu=None):
    """Kiểm từng ô theo LUAT_MAT_HANG; sai thì ném LoiNhap(câu, ô). Dùng chung cho form, nhập file Excel và thẻ đề xuất của AI."""
    md = nganh.lay(goi_nganh(pv))["mac_dinh"]
    lay = lambda k, mac=None: d.get(k, (cu or {}).get(k, mac))                # noqa: E731
    ten = _chu_luat(lay("ten"), "ten")
    if not pv.tim_mot("chu_hang", ma=lay("ma_chu_hang")):
        raise LoiNhap("Cần chọn chủ hàng (hàng này của ai).", "ma_chu_hang")
    if not pv.tim_mot("nha_cung_cap", ma=lay("ma_ncc")):
        raise LoiNhap("Cần chọn nhà cung cấp.", "ma_ncc")
    if lay("gia_von") in (None, ""):
        raise LoiNhap("Cần nhập giá vốn (giá nhập của 1 đơn vị).", "gia_von")
    gt = {"ten": ten, "don_vi": _chu_luat(lay("don_vi"), "don_vi", "cái"), "ma_chu_hang": lay("ma_chu_hang"), "ma_ncc": lay("ma_ncc"),
          "gia_von": _so_luat(lay("gia_von"), "gia_von"),
          "gia_ban": _so_luat(lay("gia_ban", 0) or 0, "gia_ban"),
          "han_dung_ngay": _so_luat(lay("han_dung_ngay", md["han_dung_ngay"]), "han_dung_ngay"),
          "chi_phi_dat_hang": _so_luat(lay("chi_phi_dat_hang", md["chi_phi_dat_hang"]), "chi_phi_dat_hang"),
          "ty_le_giu_hang_nam": _so_luat(lay("ty_le_giu_hang_nam", md["ty_le_giu_hang_nam"]), "ty_le_giu_hang_nam"),
          "muc_phuc_vu": _so_luat(lay("muc_phuc_vu", md["muc_phuc_vu"]), "muc_phuc_vu"),
          "quy_cach": _so_luat(lay("quy_cach", 1), "quy_cach"),
          "alpha": _so_luat(lay("alpha", kn.ALPHA_MAC_DINH), "alpha"),
          "ngan_sach": _so_luat(lay("ngan_sach"), "ngan_sach", trong=True) or None,
          "giu_cho": _so_luat(lay("giu_cho", 0) or 0, "giu_cho")}
    if gt["ngan_sach"] and gt["ngan_sach"] < gt["gia_von"] * gt["quy_cach"]:
        raise LoiNhap(f"Ngân sách mỗi lần đặt {_so_gon(gt['ngan_sach'])} đ chưa đủ mua 1 kiện "
                      f"(giá vốn × quy cách = {_so_gon(gt['gia_von'] * gt['quy_cach'])} đ). Tăng ngân sách hoặc để trống.", "ngan_sach")
    try:
        gt["ma_vach"] = _ma_vach_hop_le(pv, lay("ma_vach"), gt["ma_chu_hang"], (cu or {}).get("ma"))
    except LoiNhap as e:
        raise LoiNhap(str(e), "ma_vach") from None
    ul = lay("uoc_luong")
    if ul:
        if not isinstance(ul, (list, tuple)) or len(ul) != 3:
            raise LoiNhap("Ước lượng bán cần đủ 3 ô: ít nhất, thường, nhiều nhất.", "uoc_luong")
        it, thuong, nhieu = (_so_luat(x, "uoc_luong") for x in ul)
        if not it <= thuong <= nhieu:
            raise LoiNhap("Ước lượng bán mỗi ngày phải theo thứ tự: ít nhất ≤ thường ≤ nhiều nhất.", "uoc_luong")
        if nhieu <= 0:
            raise LoiNhap("Ước lượng bán: ngày nhiều nhất phải lớn hơn 0 (hàng không bán được thì không cần ước lượng).", "uoc_luong")
        gt["uoc_luong"] = [it, thuong, nhieu]
    else:
        gt["uoc_luong"] = None
    return gt


def _ten_so_sanh(s):
    return re.sub(r"[^0-9a-z]+", " ", loi._bo_dau(s).replace("_", " ")).strip()


def _ean_sai_so_kiem(mv):
    """Mã toàn số dài 8 / 12 / 13 (EAN-8, UPC-A, EAN-13) mà số kiểm tra (số cuối) không khớp: hay do quét / gõ nhầm."""
    if not (mv and mv.isdigit() and len(mv) in (8, 12, 13)):
        return False
    so = [int(c) for c in mv]
    tong = sum(x * (3 if i % 2 == 0 else 1) for i, x in enumerate(reversed(so[:-1])))
    return (10 - tong % 10) % 10 != so[-1]


def _ban_ngay_gan_day(pv, cu, gt):
    """Số bán thường mỗi ngày để so với quy cách: ước lượng 'thường' nếu có, không thì trung bình 28 ngày có ghi gần nhất."""
    if gt.get("uoc_luong"):
        return gt["uoc_luong"][1]
    if not cu:
        return None
    chuoi = _so_ban_doc(pv, cu["ma"])["chuoi"]
    gan = [float(chuoi[k]) for k in sorted(chuoi)[-28:]]
    return sum(gan) / len(gan) if gan else None


def canh_bao_mat_hang(pv, gt, cu=None):
    """Những điểm HỢP LỆ nhưng hay do gõ nhầm → [{truong, cau}]. Sửa mặt hàng cũ thì chỉ hỏi điểm dính tới ô vừa đổi,
    để không hỏi lại mãi một điều người dùng đã chấp nhận."""
    ra = []

    def them(truong, cau, lien_quan=()):
        if cu is not None and all(gt.get(k) == cu.get(k) for k in (truong, *lien_quan)):
            return
        ra.append({"truong": truong, "cau": cau})

    dvi, gv, gb, qc, hd = gt["don_vi"], gt["gia_von"], gt["gia_ban"], gt["quy_cach"], gt["han_dung_ngay"]
    if cu is None or _ten_so_sanh(cu["ten"]) != _ten_so_sanh(gt["ten"]):
        k = _ten_so_sanh(gt["ten"])
        for m in pv.tim("mat_hang"):
            if cu and m["ma"] == cu["ma"]:
                continue
            km = _ten_so_sanh(m["ten"])
            ngan, dai = sorted((k, km), key=len)
            if difflib.SequenceMatcher(None, k, km).ratio() >= 0.85 or (len(ngan) >= 5 and ngan in dai):
                ra.append({"truong": "ten", "cau": f"Tên gần giống '{m['ten']}' đã có. Nếu là cùng một hàng thì dùng mặt hàng đó, đừng tạo thêm."})
                break
    if gv < 500:
        them("gia_von", f"Giá vốn {_so_gon(gv)} đ cho 1 {dvi} khá thấp: có gõ thiếu số 0 không?")
    if gb == 0:
        them("gia_ban", "Chưa có giá bán: app chưa tính được tiền lãi mất đi khi hết hàng.")
    elif gb < gv:
        them("gia_ban", f"Giá bán {_so_gon(gb)} đ thấp hơn giá vốn {_so_gon(gv)} đ: bán 1 {dvi} là lỗ.", ("gia_von",))
    elif gb > 5 * gv:
        them("gia_ban", f"Giá bán gấp {gb / gv:.0f} lần giá vốn: có gõ thừa số 0 ở giá bán hoặc thiếu ở giá vốn không?", ("gia_von",))
    if _ten_so_sanh(dvi) in ("thung", "loc", "ket", "kien", "bao", "xau") and qc > 1:
        them("don_vi", f"Đơn vị là '{dvi}' mà quy cách {qc}: đơn vị nên là thứ bán ra và đếm tồn (gói, hộp…), "
                       f"còn quy cách là số đơn vị trong 1 kiện.", ("quy_cach",))
    ncc = pv.tim_mot("nha_cung_cap", ma=gt["ma_ncc"])
    lt = lead_time_ncc(pv, ncc)["tb"] if ncc else 0
    if hd <= lt:
        them("han_dung_ngay", f"Hạn dùng {hd} ngày không dài hơn số ngày hàng về của {ncc['ten']} (khoảng {lt:.0f} ngày): "
                              f"hàng về tới nơi đã gần hết hạn.", ("ma_ncc",))
    ban = _ban_ngay_gan_day(pv, cu, gt)
    if ban and qc > 1 and qc > ban * hd * gt["alpha"]:
        them("quy_cach", f"1 kiện {qc} {dvi} nhưng chỉ bán kịp khoảng {ban * hd * gt['alpha']:.0f} {dvi} trước hạn dùng "
                         f"(bán khoảng {ban:g} {dvi}/ngày, hạn {hd} ngày): mỗi lần nhập sẽ có hàng hết hạn.",
             ("han_dung_ngay", "uoc_luong", "alpha"))
    ul = gt.get("uoc_luong")
    if ul and ul[1] > 0 and ul[2] > 10 * ul[1]:
        them("uoc_luong", f"Ngày bán nhiều nhất ({ul[2]:g}) gấp hơn 10 lần ngày thường ({ul[1]:g}): có gõ nhầm không?")
    if cu is not None and gt["giu_cho"] > 0:
        co = sum(b["so_luong"] for b in lo_cua(pv, cu["ma"])) + sum(float(x["so_luong"]) for dh in pv.tim("don_hang") if dh["trang_thai"] in DON_DANG_VE
                                                                     for x in dh["dong"] if x["ma_mat_hang"] == cu["ma"])
        if gt["giu_cho"] > co:
            them("giu_cho", f"Hàng khách đặt giữ {_so_gon(gt['giu_cho'])} {dvi} nhiều hơn hàng đang có và đang về ({_so_gon(co)} {dvi}): "
                            f"app sẽ đề xuất đặt bù cả phần thiếu. Có gõ thừa số không?")
    if _ean_sai_so_kiem(gt.get("ma_vach")):
        them("ma_vach", f"Mã vạch {gt['ma_vach']} có số kiểm tra (số cuối) không khớp: hay do quét thiếu hoặc gõ nhầm một số.")
    return ra


def loi_luat_mat_hang(pv, m):
    """Mặt hàng đang lưu còn vi phạm luật hiện tại (thường là dữ liệu cũ, trước khi siết luật): câu lỗi để hiện nhãn "cần sửa"."""
    try:
        _mat_hang_hop_le(pv, {}, m)
    except LoiNhap as e:
        return str(e)
    return None


def kiem_doi_chu_ncc(pv, cu, gt):
    """Mặt hàng còn trong đơn nháp / đơn đang về thì không đổi chủ hàng, nhà cung cấp. Dòng đơn mang sẵn chủ hàng (ai duyệt) và nằm
    trong đơn của nhà cung cấp cũ: đổi lúc này thì người cũ vẫn bị hỏi duyệt hàng không còn của mình, hàng vẫn đặt ở nhà cung cấp cũ.
    Bản xem trước file (nhap_file) gọi cùng hàm này để lỗi hiện TRƯỚC khi ghi dòng nào."""
    if cu and (gt["ma_chu_hang"] != cu.get("ma_chu_hang") or gt["ma_ncc"] != cu.get("ma_ncc")):
        if any(x["ma_mat_hang"] == cu["ma"] for dh in _don_chua_xong(pv) for x in dh["dong"]):
            raise LoiNhap(f"'{cu['ten']}' đang nằm trong đơn nháp hoặc đơn đang về. Bỏ dòng đó khỏi đơn nháp (hoặc nhận hàng xong) "
                          "rồi mới đổi chủ hàng / nhà cung cấp.", "ma_chu_hang" if gt["ma_chu_hang"] != cu.get("ma_chu_hang") else "ma_ncc")


def luu_mat_hang(pv, d, ma=None, bo_qua_canh_bao=False):
    """Thêm (ma=None) hoặc sửa mặt hàng. Có cảnh báo mà d chưa có "xac_nhan_canh_bao" thì ném CanXacNhan, chưa ghi gì.
    bo_qua_canh_bao: nhập file (cảnh báo đã hiện ở bản xem trước) và dữ liệu mẫu."""
    cu = None
    if ma:
        cu = pv.tim_mot("mat_hang", ma=ma)
        if not cu:
            raise LoiNhap("Không tìm thấy mặt hàng.")
    gt = _mat_hang_hop_le(pv, d, cu)
    kiem_doi_chu_ncc(pv, cu, gt)
    trung = next((m for m in pv.tim("mat_hang") if m["ma"] != ma and loi._bo_dau(m["ten"]) == loi._bo_dau(gt["ten"])), None)
    if trung:
        raise LoiNhap(f"Đã có mặt hàng tên '{trung['ten']}'.", "ten")
    if not bo_qua_canh_bao and not d.get("xac_nhan_canh_bao"):
        cb = canh_bao_mat_hang(pv, gt, cu)
        if cb:
            raise CanXacNhan(cb)
    if cu:
        pv.sua("mat_hang", {"ma": ma}, dict(gt, can_bo_sung=False))
        return ma
    ma = _ma("mh")
    pv.them("mat_hang", dict(gt, ma=ma, can_bo_sung=bool(d.get("can_bo_sung"))))
    return ma


def gop_mat_hang(pv, ma_giu, ma_bo):
    """Gộp hai mặt hàng thật ra là một (gõ hai tên cho cùng một thứ): sổ bán cộng theo ngày, lô và dòng đơn chuyển sang mặt hàng
    giữ lại, rồi xoá mặt hàng kia. Chỉ gộp hàng của cùng một chủ hàng."""
    if not ma_bo or ma_giu == ma_bo:
        raise LoiNhap("Chọn hai mặt hàng khác nhau để gộp.")
    giu, bo = pv.tim_mot("mat_hang", ma=ma_giu), pv.tim_mot("mat_hang", ma=ma_bo)
    if not giu or not bo:
        raise LoiNhap("Không tìm thấy mặt hàng.")
    if giu.get("ma_chu_hang") != bo.get("ma_chu_hang"):
        raise LoiNhap("Hai mặt hàng thuộc hai chủ hàng khác nhau nên không gộp được.")
    a, b = _so_ban_doc(pv, ma_giu), _so_ban_doc(pv, ma_bo)
    tru = {ng: _dau_vet(a, ng) + _dau_vet(b, ng) for ng in set(a.get("tru") or {}) | set(b.get("tru") or {})}   # trước khi cộng sổ
    for ng, x in b["chuoi"].items():
        a["chuoi"][ng] = float(a["chuoi"].get(ng) or 0.0) + float(x)
    a["het_hang"] = sorted(set(a["het_hang"]) | set(b["het_hang"]))
    if tru:
        a["tru"] = tru
    _so_ban_ghi(pv, a)
    so_lo = 0
    for lo in pv.tim("lo_hang", ma_mat_hang=ma_bo):
        pv.sua("lo_hang", {"ma": lo["ma"]}, {"ma_mat_hang": ma_giu})
        so_lo += 1
    for d in pv.tim("don_hang"):
        if not any(x["ma_mat_hang"] == ma_bo for x in d["dong"]):
            continue
        dong = []
        for x in d["dong"]:
            x = dict(x, ma_mat_hang=ma_giu, ten=giu["ten"]) if x["ma_mat_hang"] == ma_bo else x
            cung = next((y for y in dong if y["ma_mat_hang"] == x["ma_mat_hang"]), None)
            if cung:
                cung["so_luong"] = float(cung["so_luong"]) + float(x["so_luong"])
            else:
                dong.append(x)
        pv.sua("don_hang", {"ma": d["ma"]}, {"dong": dong})
    for yc in pv.tim("yeu_cau_chu_hang", ma_mat_hang=ma_bo):          # yêu cầu của chủ sạp đi theo mặt hàng giữ lại
        pv.sua("yeu_cau_chu_hang", {"ma": yc["ma"]}, {"ma_mat_hang": ma_giu, **({"ten_mat_hang": giu["ten"]} if "ten_mat_hang" in yc else {})})
    if bo.get("ma_vach") and not giu.get("ma_vach"):
        pv.sua("mat_hang", {"ma": ma_giu}, {"ma_vach": bo["ma_vach"]})
    pv.xoa("doanh_so", ma_mat_hang=ma_bo)
    pv.xoa("mat_hang", ma=ma_bo)
    return {"giu": giu["ten"], "bo": bo["ten"], "so_ngay_ban": len(b["chuoi"]), "so_lo": so_lo}


def xoa_mat_hang(pv, ma):
    """Xoá mặt hàng cùng sổ bán và lô tồn của nó. Còn nằm trong đơn nháp / đơn đang về thì chưa xoá được: xoá rồi thì dòng đó vẫn
    được đặt, và hàng về không có mặt hàng nào để nhập kho."""
    mh = pv.tim_mot("mat_hang", ma=ma)
    if not mh:
        raise LoiNhap("Không tìm thấy mặt hàng.")
    don = [d for d in _don_chua_xong(pv) if any(x["ma_mat_hang"] == ma for x in d["dong"])]
    nhap = [x for d in don if d["trang_thai"] == "nhap" for x in d["dong"] if x["ma_mat_hang"] == ma]
    viec = []
    if any(duyet_cua(x) in DA_GUI_DUYET for x in nhap):      # kho không sửa được số của dòng đã gửi chủ sạp (xem sua_don)
        viec.append("bỏ đơn nháp có dòng này (dòng đã gửi chủ sạp duyệt nên không bỏ riêng được)")
    elif nhap:
        viec.append("sửa số lượng dòng này trong đơn nháp về 0 rồi bấm Lưu số lượng đã sửa")
    if any(d["trang_thai"] in DON_DANG_VE for d in don):
        viec.append("nhận hàng hoặc huỷ đơn đang về")
    if viec:
        raise LoiNhap(f"'{mh['ten']}' đang nằm trong đơn hàng chưa xong. Trước khi xoá, vào Đơn hàng: {'; '.join(viec)}.")
    pv.xoa("mat_hang", ma=ma)
    pv.xoa("doanh_so", ma_mat_hang=ma)
    pv.xoa("lo_hang", ma_mat_hang=ma)


# ----------------------------------------------------------------------------
# 3. SỔ BÁN HÀNG VÀ LÔ HÀNG
# ----------------------------------------------------------------------------
SO_LUONG_TOI_DA = 1_000_000      # trần chung cho một ô số lượng (số bán một ngày, một lô, một dòng đơn): chặn gõ thừa nhiều số 0
NGAY_GHI_LUI = 180               # sổ bán ghi tay (có trừ tồn hiện tại) chỉ nhận ngày trong chừng này ngày; cũ hơn thường là gõ nhầm năm
NGAY_NHO_TRU = 45                # nhớ "số bán ngày đó đã trừ vào lô nào" trong chừng này ngày (cũ hơn thì bỏ cho sổ khỏi phình)


def _so_ban_doc(pv, ma):
    return pv.tim_mot("doanh_so", ma_mat_hang=ma) or {"ma_mat_hang": ma, "chuoi": {}, "het_hang": []}


def _so_ban_ghi(pv, doc):
    gt = {"chuoi": doc["chuoi"], "het_hang": sorted(set(doc["het_hang"]))}
    if "tru" in doc:
        gt["tru"] = doc["tru"]
    if not pv.sua("doanh_so", {"ma_mat_hang": doc["ma_mat_hang"]}, gt):
        pv.them("doanh_so", dict(gt, ma_mat_hang=doc["ma_mat_hang"]))


def _dau_vet(doc, ngay):
    """Dấu vết trừ lô của một ngày: số bán ngày đó đã lấy ở lô nào bao nhiêu [{ma, han_su_dung, ngay_nhap, so_luong}].
    Ngày chưa có dấu vết (ghi trước khi có tính năng này, nhập từ file, đã quá NGAY_NHO_TRU): coi như đã trừ đủ số bán, không rõ lô."""
    vet = (doc.get("tru") or {}).get(ngay)
    if vet is None:
        cu = doc["chuoi"].get(ngay)
        vet = [{"so_luong": float(cu)}] if cu else []
    return [dict(x) for x in vet]


def chuoi_ban(pv, mh, hn):
    """Chuỗi bán theo ngày tới HẾT HÔM QUA (NaN = chưa ghi hoặc hôm đó hết hàng). None nếu chưa có gì để dự báo."""
    doc = _so_ban_doc(pv, mh["ma"])
    qua = hn - pd.Timedelta(days=1)
    ngay = sorted(k for k in doc["chuoi"] if pd.Timestamp(k) <= qua)
    ban_hom_nay = float(doc["chuoi"].get(chuoi_ngay(hn)) or 0.0)    # đã ghi và đã trừ tồn: phần dự báo của hôm nay phải bớt đi
    if not ngay:
        if not mh.get("uoc_luong"):
            return None
        y = pd.Series([np.nan], index=pd.DatetimeIndex([qua]), name=mh["ten"])
        y.attrs["ban_hom_nay"] = ban_hom_nay
        return y
    idx = pd.date_range(ngay[0], qua)
    y = pd.Series([doc["chuoi"].get(chuoi_ngay(d), np.nan) for d in idx], index=idx, name=mh["ten"], dtype=float)
    y.loc[[d for d in pd.to_datetime(doc["het_hang"]) if d in y.index]] = np.nan      # hết hàng: lượng bán < nhu cầu thật
    y.attrs["ghi_cuoi"] = pd.Timestamp(ngay[-1])                   # ngày cuối ĐÃ GHI, kể cả ngày đánh dấu hết hàng (NaN trong chuỗi)
    y.attrs["ban_hom_nay"] = ban_hom_nay
    return y


def lo_cua(pv, ma_mat_hang=None):
    lo = pv.tim("lo_hang", **({"ma_mat_hang": ma_mat_hang} if ma_mat_hang else {}))
    return sorted((x for x in lo if x["so_luong"] > 0), key=lambda x: x["han_su_dung"])


def them_lo(pv, d, hn):
    mh = pv.tim_mot("mat_hang", ma=d.get("ma_mat_hang"))
    if not mh:
        raise LoiNhap("Cần chọn mặt hàng.")
    sl = _so(d.get("so_luong"), "Số lượng", 0.001, SO_LUONG_TOI_DA)
    han = doc_ngay(d["han_su_dung"], "Hạn sử dụng") if d.get("han_su_dung") else hn + pd.Timedelta(days=int(mh["han_dung_ngay"]))
    if han <= hn:                                              # nhập hàng mới mà hạn đã qua: gần như chắc là gõ nhầm năm
        raise LoiNhap(f"Hạn sử dụng {han:%d/%m/%Y} đã qua (hôm nay {hn:%d/%m/%Y}): hàng quá hạn không bán được nên không nhập vào tồn kho. "
                      "Hãy kiểm tra lại ngày, nhất là năm.")
    if han > hn + pd.Timedelta(days=LUAT_MAT_HANG["han_dung_ngay"]["cao"]):
        raise LoiNhap(f"Hạn sử dụng {han:%d/%m/%Y} xa hơn 10 năm kể từ hôm nay. Hãy kiểm tra lại năm.")
    lo = {"ma": _ma("lo"), "ma_mat_hang": mh["ma"], "so_luong": sl, "han_su_dung": chuoi_ngay(han), "ngay_nhap": chuoi_ngay(hn)}
    pv.them("lo_hang", lo)
    return lo["ma"]


def sua_lo(pv, ma, so_luong):
    sl = _so(so_luong, "Số lượng", 0, SO_LUONG_TOI_DA)
    if sl <= 0:
        pv.xoa("lo_hang", ma=ma)
    elif not pv.sua("lo_hang", {"ma": ma}, {"so_luong": sl}):
        raise LoiNhap("Không tìm thấy lô hàng.")


def _tru_ton(pv, ma_mat_hang, luong, hn=None):
    """Trừ tồn kho, lấy lô gần hết hạn trước (FEFO). Chỉ trừ vào lô CÒN HẠN: lô đã quá hạn không bán được nên giữ nguyên trong sổ
    để người dùng loại ra khi đếm lại (trừ vào đó là app tự ghi nhận đã bán hàng hỏng). Bán vượt tồn thì chỉ trừ được phần đang có.
    Trả về DẤU VẾT của lần trừ này (xem `_dau_vet`), để sau này sửa số bán thì trả về đúng lô đã lấy."""
    da_lay = []
    for b in lo_cua(pv, ma_mat_hang):
        if luong <= 1e-9:
            break
        if hn is not None and pd.Timestamp(b["han_su_dung"]) <= hn:
            continue
        lay = min(b["so_luong"], luong)
        luong -= lay
        sua_lo(pv, b["ma"], b["so_luong"] - lay)
        da_lay.append({"ma": b["ma"], "han_su_dung": b["han_su_dung"], "ngay_nhap": b.get("ngay_nhap"), "so_luong": lay})
    return da_lay


def _tra_ton(pv, mh, luong, vet, hn):
    """Trả `luong` về kho khi số bán một ngày bị sửa GIẢM, ngược theo dấu vết `vet` của ngày đó (lô lấy sau cùng trả trước; sửa
    `vet` tại chỗ). Lô nào đã lấy thì trả về đúng lô đó, kể cả khi nay nó đã quá hạn (hàng chưa bán vẫn là hàng của lô ấy); lô đã
    bị xoá vì bán hết thì dựng lại với hạn dùng cũ. Phần không rõ lô: về lô CÒN HẠN gần hết hạn nhất, không có thì tạo lô mới.
    Không cộng vào lô quá hạn chỉ vì nó đứng đầu danh sách: hàng trả về sẽ thành hàng không bán được."""
    while luong > 1e-9 and vet:
        x = vet[-1]
        tra = min(luong, x["so_luong"])
        luong -= tra
        x["so_luong"] -= tra
        if x["so_luong"] <= 1e-9:
            vet.pop()
        lo = pv.tim_mot("lo_hang", ma=x["ma"]) if x.get("ma") else next(
            (b for b in lo_cua(pv, mh["ma"]) if pd.Timestamp(b["han_su_dung"]) > hn), None)
        if lo:
            pv.sua("lo_hang", {"ma": lo["ma"]}, {"so_luong": lo["so_luong"] + tra})
        elif x.get("ma"):
            pv.them("lo_hang", {"ma": x["ma"], "ma_mat_hang": mh["ma"], "so_luong": tra, "han_su_dung": x["han_su_dung"],
                                "ngay_nhap": x.get("ngay_nhap")})
        else:
            pv.them("lo_hang", {"ma": _ma("lo"), "ma_mat_hang": mh["ma"], "so_luong": tra, "ngay_nhap": chuoi_ngay(hn),
                                "han_su_dung": chuoi_ngay(hn + pd.Timedelta(days=int(mh["han_dung_ngay"])))})


def so_ban_ngay(pv, ngay, hn):
    """ton_kho: hàng CÒN HẠN (thứ ghi số bán trừ vào được); lô quá hạn tách riêng ở qua_han, không cộng vào."""
    ngay = chuoi_ngay(doc_ngay(ngay))
    ra, ten_ch = [], {c["ma"]: c["ten"] for c in pv.tim("chu_hang")}
    for mh in sorted(pv.tim("mat_hang"), key=lambda m: (ten_ch.get(m.get("ma_chu_hang"), ""), m["ten"])):
        doc, lo = _so_ban_doc(pv, mh["ma"]), lo_cua(pv, mh["ma"])
        con = sum(b["so_luong"] for b in lo if pd.Timestamp(b["han_su_dung"]) > hn)
        ra.append({"ma": mh["ma"], "ten": mh["ten"], "don_vi": mh["don_vi"], "so_luong": doc["chuoi"].get(ngay),
                   "ma_chu_hang": mh.get("ma_chu_hang"), "ten_chu_hang": ten_ch.get(mh.get("ma_chu_hang"), ""),
                   "het_hang": ngay in doc["het_hang"], "ton_kho": con, "qua_han": sum(b["so_luong"] for b in lo) - con})
    return ra


def ghi_so_ban(pv, ngay, dong, hn, tru_ton=True, thay_doi=None):
    """Ghi số bán cuối ngày. dong = [{ma, so_luong, het_hang}]. Ghi lại cùng ngày thì chỉ trừ tồn phần chênh lệch: sửa TĂNG thì trừ
    thêm (FEFO), sửa GIẢM thì trả về đúng lô đã lấy (`_tra_ton`) và chỉ trả phần đã thật sự trừ (gõ nhầm 140 khi kho còn 14
    rồi sửa lại 14 thì không có gì để trả). thay_doi: danh sách nhận từng dòng đã đổi (cho nhật ký): {mh, ngay, cu, moi, ton_truoc}."""
    ngay = doc_ngay(ngay)
    if ngay > hn:
        raise LoiNhap("Không ghi số bán cho ngày chưa tới.")
    if tru_ton and (hn - ngay).days > NGAY_GHI_LUI:
        raise LoiNhap(f"Ngày {ngay:%d/%m/%Y} cách nay hơn {NGAY_GHI_LUI} ngày: sổ bán ghi tay trừ vào tồn kho HIỆN TẠI nên chỉ nhận ngày gần đây. "
                      "Kiểm tra lại năm; số bán cũ thì nhập bằng file Excel (không trừ tồn).")
    k, n = chuoi_ngay(ngay), 0
    moc = chuoi_ngay(hn - pd.Timedelta(days=NGAY_NHO_TRU))
    for d in dong:
        mh = pv.tim_mot("mat_hang", ma=d.get("ma"))
        if not mh or d.get("so_luong") in (None, ""):
            continue
        sl = _so(d["so_luong"], f"Số bán của '{mh['ten']}'", 0, SO_LUONG_TOI_DA)
        doc = _so_ban_doc(pv, mh["ma"])
        cu = doc["chuoi"].get(k)
        chenh = sl - float(cu or 0)
        if thay_doi is not None and (cu is None or abs(chenh) > 1e-9):
            thay_doi.append({"mh": mh, "ngay": k, "cu": cu, "moi": sl, "ton_truoc": sum(b["so_luong"] for b in lo_cua(pv, mh["ma"]) if pd.Timestamp(b["han_su_dung"]) > hn)})   # chỉ hàng còn hạn, như _tru_ton
        vet = _dau_vet(doc, k)                                           # đọc TRƯỚC khi đổi chuoi[k]
        if tru_ton and chenh > 1e-9:
            # File ghi đè một ngày đã ghi tay thì sổ đổi mà tồn (và dấu vết) không đổi: phần đã trừ rồi không trừ lần nữa.
            them = min(chenh, sl - sum(x["so_luong"] for x in vet))
            if them > 1e-9:
                vet += _tru_ton(pv, mh["ma"], them, hn)
        elif tru_ton and chenh < -1e-9:
            _tra_ton(pv, mh, min(-chenh, sum(x["so_luong"] for x in vet) - sl), vet, hn)
        doc["chuoi"][k] = sl
        doc["het_hang"] = [x for x in doc["het_hang"] if x != k] + ([k] if d.get("het_hang") else [])
        doc["tru"] = {ng: v for ng, v in dict(doc.get("tru") or {}, **{k: vet}).items() if ng >= moc or ng == k}
        _so_ban_ghi(pv, doc)
        n += 1
    return n


class _Tep(io.BytesIO):
    name = ""


def mat_hang_tu_cot(ten, ch, ncc):
    """Mặt hàng tạo từ một cột của file doanh số kiểu cũ: chủ hàng, nhà cung cấp đầu tiên, giá mặc định (người dùng sửa sau)."""
    return {"ten": ten, "ma_chu_hang": ch[0]["ma"], "ma_ncc": ncc[0]["ma"], "gia_von": 10000, "gia_ban": 15000, "can_bo_sung": True}


def tai_len_doanh_so(pv, ten_file, du_lieu, kiem_them=None):
    """Nhập file CSV / Excel doanh số (dạng dài hoặc rộng). Mặt hàng chưa có thì tạo mới với tham số mặc định của ngành.
    kiem_them(danh sách mặt hàng mới): kiểm giới hạn gói cho cả file trước khi ghi dòng nào (nhap_file.nhap truyền vào)."""
    f = _Tep(du_lieu)
    f.name = ten_file or "doanh_so.csv"
    try:
        rong, canh_bao = loi.chuan_hoa_ban_hang(loi.doc_file(f))
    except ValueError as e:
        raise LoiNhap(str(e)) from None
    except Exception as e:                                   # noqa: BLE001
        raise LoiNhap(f"Không đọc được file: {e}") from None
    da_co = {loi._bo_dau(m["ten"]): m for m in pv.tim("mat_hang")}
    moi, cap_nhat = [], []
    ch, ncc = pv.tim("chu_hang"), pv.tim("nha_cung_cap")
    se_tao = [t for t in rong.columns if loi._bo_dau(t) not in da_co]
    if se_tao and (not ch or not ncc):
        raise LoiNhap("Cần có ít nhất một chủ hàng và một nhà cung cấp trước khi tải file doanh số.")
    if se_tao and kiem_them:
        kiem_them([{"ten": t, "ma_chu_hang": ch[0]["ma"]} for t in se_tao])
    for ten in se_tao:                                               # kiểm HẾT trước khi ghi cột nào: lỗi ở cột sau không để lại file ghi dở
        _mat_hang_hop_le(pv, mat_hang_tu_cot(ten, ch, ncc), None)
    for ten in rong.columns:
        mh = da_co.get(loi._bo_dau(ten))
        if not mh:
            ma = luu_mat_hang(pv, mat_hang_tu_cot(ten, ch, ncc), bo_qua_canh_bao=True)
            mh = pv.tim_mot("mat_hang", ma=ma)
            moi.append(ten)
        else:
            cap_nhat.append(mh["ten"])
        doc = _so_ban_doc(pv, mh["ma"])
        doc["chuoi"].update({chuoi_ngay(d): float(v) for d, v in rong[ten].items() if np.isfinite(v)})
        _so_ban_ghi(pv, doc)
    if moi:
        canh_bao.append(f"Đã tạo {len(moi)} mặt hàng mới với giá và hạn dùng MẶC ĐỊNH: {moi}. "
                        "Hãy vào Nhập liệu › Mặt hàng để sửa lại cho đúng, nếu không khuyến nghị sẽ sai.")
    return {"so_ngay": len(rong), "tu_ngay": rong.index[0], "den_ngay": rong.index[-1], "mat_hang_moi": moi,
            "mat_hang_cap_nhat": cap_nhat, "canh_bao": canh_bao}


# ----------------------------------------------------------------------------
# 4. TÍNH: DỰ BÁO → KHUYẾN NGHỊ
# ----------------------------------------------------------------------------
_NHO_DU_BAO = {}


def _du_bao(pv, mh, hn, ma_nganh):
    """Dự báo SO_NGAY_DU_BAO ngày kể từ hôm nay; nhớ kết quả theo nội dung sổ bán (học lại chỉ khi sổ đổi)."""
    y = chuoi_ban(pv, mh, hn)
    if y is None:
        return None, None
    khoa = hashlib.md5(json.dumps([pv.ma_kho, mh["ma"], chuoi_ngay(hn), ma_nganh, mh.get("uoc_luong"),
                                   [None if np.isnan(v) else v for v in y.values], chuoi_ngay(y.index[0])]).encode()).hexdigest()
    if khoa in _NHO_DU_BAO:
        return _NHO_DU_BAO[khoa], y
    goi = nganh.lay(ma_nganh)
    try:
        db = du_bao_ai.du_bao(y, SO_NGAY_DU_BAO, su_kien=goi["su_kien"], uoc_luong=mh.get("uoc_luong"), co_mua_vu=ma_nganh == "banh_keo")
    except ValueError:
        db = None
    if len(_NHO_DU_BAO) > 500:
        _NHO_DU_BAO.clear()
    _NHO_DU_BAO[khoa] = db           # trả biến cục bộ: yêu cầu khác xoá bộ nhớ đúng lúc này cũng không làm hỏng kết quả
    return db, y


def lead_time_ncc(pv, ncc):
    """Số ngày hàng về của nhà cung cấp, ước lượng từ các đơn đã về (ít lần giao thì co về giá trị mặc định)."""
    cac_lan = [(pd.Timestamp(d["ngay_ve"]) - pd.Timestamp(d["ngay_dat"])).days
               for d in pv.tim("don_hang", ma_ncc=ncc["ma"], trang_thai="da_ve") if d.get("ngay_ve") and d.get("ngay_dat")]
    return kn.uoc_luong_lead_time(cac_lan, ncc["lead_time_ngay"], ncc["do_lech_lead_time"])


def _boi_canh(pv, hn):
    """Đọc một lần những thứ dùng chung khi tính nhiều mặt hàng."""
    cua_kho = {t.get("ma_chu_hang") for t in pv.kho.tim("tai_khoan", ma_kho=pv.ma_kho, vai_tro="chu_kho")}
    ncc = {n["ma"]: n for n in pv.tim("nha_cung_cap")}
    dang_ve, don_ve, nhap = {}, {}, {}
    for trang_thai in DON_DANG_VE:
        for don in pv.tim("don_hang", trang_thai=trang_thai):
            k = max(0, (pd.Timestamp(don["ngay_giao_du_kien"]) - hn).days)
            for d in don["dong"]:
                dang_ve.setdefault(d["ma_mat_hang"], []).append((k, float(d["so_luong"])))
                don_ve.setdefault(d["ma_mat_hang"], []).append(don)
    for don in pv.tim("don_hang", trang_thai="nhap"):
        for d in don["dong"]:
            nhap[d["ma_mat_hang"]] = (don, d)
    lo = {}
    for b in lo_cua(pv):
        lo.setdefault(b["ma_mat_hang"], []).append(b)
    return {"hn": hn, "nganh": goi_nganh(pv), "ncc": ncc, "lt": {m: lead_time_ncc(pv, n) for m, n in ncc.items()},
            "chu_hang": {c["ma"]: dict(c, la_chu_kho=c["ma"] in cua_kho) for c in pv.tim("chu_hang")}, "dang_ve": dang_ve, "lo": lo,
            "don_ve": don_ve, "nhap": nhap}


def _viec_xu_ly(mh, kq, bc, chua_ghi, ghi_cuoi, qua_han, sap_het_han):
    """Các việc kho làm được ngay cho một mặt hàng, theo đúng NGUYÊN NHÂN của cảnh báo (quan trọng trước).
    Mỗi việc: {ma, nhan, ...dữ liệu}; giao diện chỉ vẽ nút và gọi đường dẫn tương ứng, không tự suy luận."""
    hn, dv_ = bc["hn"], mh["don_vi"]
    ra = []
    if chua_ghi and chua_ghi >= 2:                                   # sổ thiếu ngày: mọi số khác có thể sai, làm trước
        ra.append({"ma": "ghi_so_ban", "nhan": f"Ghi số bán {chua_ghi} ngày còn thiếu",
                   "ngay": chuoi_ngay(ghi_cuoi + pd.Timedelta(days=1)), "ma_chu_hang": mh.get("ma_chu_hang")})
    for don in bc["don_ve"].get(mh["ma"], []):                       # hàng đã tới hẹn về: ghi nhận thì tồn kho mới đúng
        if pd.Timestamp(don["ngay_giao_du_kien"]) <= hn:
            tre = pd.Timestamp(don["ngay_giao_du_kien"]) < hn
            ra.append({"ma": "nhan_hang", "nhan": "Ghi đã nhận hàng" + (" (đơn trễ hẹn)" if tre else " về hôm nay"), "ma_don": don["ma"],
                       "ten_ncc": (bc["ncc"].get(don["ma_ncc"]) or {}).get("ten", ""), "so_dong": len(don["dong"]),
                       "hang": ", ".join(f"{_so_gon(x['so_luong'])} {x.get('don_vi', '')} {x['ten']}" for x in don["dong"][:5])})
            break
    if qua_han > 0 or kq["mau"] == "do" or (chua_ghi and chua_ghi >= 2):
        ra.append({"ma": "dem_lai", "nhan": "Loại hàng quá hạn, đếm lại tồn" if qua_han > 0 else "Đếm lại tồn kho"})
    if kq["nen_dat"]:
        don, dong = bc["nhap"].get(mh["ma"], (None, None))
        duyet = duyet_cua(dong) if dong else None
        if dong is None:
            ra.append({"ma": "dat_ngay", "nhan": f"Thêm {_so_gon(kq['so_luong_dat'])} {dv_} vào đơn nháp"})
        elif duyet == "chua_gui":
            ra.append({"ma": "gui_duyet", "nhan": "Gửi chủ sạp duyệt (đã có trong đơn nháp)"})
        elif duyet == "cho_duyet":
            ra.append({"ma": "nhac_duyet", "nhan": "Nhắc chủ sạp duyệt"})
        elif duyet in ("kho", "dong_y"):
            ra.append({"ma": "mo_don", "nhan": "Đặt đơn nháp với nhà cung cấp"})
    elif kq["ton_kho"] <= 0 and kq["hang_dang_ve"] and not any(v["ma"] == "nhan_hang" for v in ra):
        don = bc["don_ve"][mh["ma"]][0]
        ra.append({"ma": "mo_don", "nhan": f"Hàng về {ngay_vn(don['ngay_giao_du_kien'])}: xem đơn đang về"})
    la_kho = (bc["chu_hang"].get(mh.get("ma_chu_hang")) or {}).get("la_chu_kho")
    if (sap_het_han or kq["luong_co_the_het_han"] >= 0.5) and not la_kho:
        ra.append({"ma": "bao_het_han", "nhan": "Báo chủ sạp bán trước hàng sắp hết hạn"})
    return ra


def _tham_so(mh, lt):
    return {"lead_time_ngay": lt["tb"], "do_lech_lead_time": lt["do_lech"], "muc_phuc_vu": mh["muc_phuc_vu"],
            "ty_le_giu_hang_nam": mh["ty_le_giu_hang_nam"], "gia_von": mh["gia_von"], "chi_phi_dat_hang": mh["chi_phi_dat_hang"],
            "han_dung_ngay": mh["han_dung_ngay"], "quy_cach": mh.get("quy_cach", 1)}


def _so_gon(x):
    return f"{x:,.0f}".replace(",", ".")


def _loi_noi(mh, kq, bc):
    """Ba câu trả lời cho màn hình đầu: tình trạng, việc nên làm, lý do; kèm rủi ro nói bằng lời."""
    dv, hn, L = mh["don_vi"], bc["hn"], kq["L"]
    du = kq["so_ngay_du_ban"]
    con = f"Còn đủ bán khoảng {du} ngày" if du is not None else f"Còn đủ bán hơn {SO_NGAY_DU_BAO} ngày"
    if kq["ton_kho"] <= 0:
        tinh_trang = "Đã hết hàng" + (f", {_so_gon(kq['hang_dang_ve'])} {dv} đang về" if kq["hang_dang_ve"] else "")
    elif kq["mau"] == "do":
        tinh_trang = f"Chỉ còn {_so_gon(kq['ton_kho'])} {dv}, dưới mức hàng dự phòng ({_so_gon(kq['ss'])} {dv})"
    else:
        tinh_trang = con + (", đã tới mức báo đặt hàng" if kq["mau"] == "cam" else "")
    if kq["nen_dat"]:
        muon = kq["ngay_dat_muon_nhat"]
        khi = "đặt ngay hôm nay" if muon is None or muon <= hn else f"đặt chậm nhất ngày {ngay_vn(muon)}"
        viec = f"Nên đặt {_so_gon(kq['so_luong_dat'])} {dv}, {khi}"
    elif kq["so_ngay_toi_muc_bao"] is not None:
        viec = f"Chưa cần đặt. Dự kiến cần đặt khoảng ngày {ngay_vn(hn + pd.Timedelta(days=kq['so_ngay_toi_muc_bao']))}"
    else:
        viec = f"Chưa cần đặt trong {SO_NGAY_DU_BAO} ngày tới"
    sk = nganh.su_kien_sap_toi(bc["nganh"], hn, 60)
    a, b = kq["ban_7_ngay"]
    ly_do = (f"{sk[0][0]} còn {sk[0][1]} ngày nữa" if sk else f"Đang bán khoảng {_so_gon(a)}–{_so_gon(b)} {dv} mỗi ngày")
    ly_do += f", hàng về mất khoảng {L} ngày"
    if kq["nen_dat"] and kq.get("dat_bi_chan"):                    # đã cắt về trần: nói thật là lượng này chưa đủ tới mức báo đặt hàng
        ly_do += ("; hạn dùng ngắn nên chỉ đặt được chừng này, chưa đủ tới mức báo đặt hàng: đặt đều và sớm hơn" if kq["dat_bi_chan"] == "han_dung"
                  else "; ngân sách bạn nhập chỉ đủ đặt chừng này, chưa đủ tới mức báo đặt hàng")
    elif kq["nen_dat"] and kq["rang_buoc"] == "han_dung":
        ly_do += "; lượng đặt được giới hạn để bán kịp trước hạn dùng"
    elif kq["nen_dat"] and kq["rang_buoc"] == "ngan_sach":
        ly_do += "; lượng đặt được giới hạn theo ngân sách bạn nhập"
    k = int(round(kq["xac_suat_het_hang"] * 20))
    rui_ro = ("Nếu hôm nay không đặt thêm: gần như không lo hết hàng trước khi kịp nhập đợt mới." if k == 0 else
              "Nếu hôm nay không đặt thêm: gần như chắc chắn sẽ hết hàng trước khi hàng mới về." if k >= 19 else
              f"Nếu hôm nay không đặt thêm: trong 20 lần thì khoảng {k} lần sẽ hết hàng trước khi hàng mới về.")
    het_han = (f"Khoảng {_so_gon(kq['luong_co_the_het_han'])} {dv} có thể hết hạn trước khi bán kịp, tương đương "
               f"{_so_gon(kq['tien_co_the_mat'])} đ." if kq["luong_co_the_het_han"] >= 0.5 else None)
    du_bao = f"Dự báo bán khoảng {_so_gon(a)}–{_so_gon(b)} {dv} mỗi ngày trong 7 ngày tới. Dự báo có thể sai."
    return {"cau_tinh_trang": tinh_trang, "cau_viec": viec, "cau_ly_do": ly_do, "cau_rui_ro": rui_ro, "cau_het_han": het_han,
            "cau_du_bao": du_bao}


def tinh_mat_hang(pv, mh, bc, csl=None):
    """Khuyến nghị của một mặt hàng. Trả về (kết quả gọn cho giao diện, dữ liệu thô để vẽ chi tiết)."""
    hn = bc["hn"]
    ncc = bc["ncc"].get(mh["ma_ncc"]) or {"ma": None, "ten": "(chưa chọn)", "lead_time_ngay": 2, "do_lech_lead_time": 0.7}
    lt = bc["lt"].get(mh["ma_ncc"]) or kn.uoc_luong_lead_time([], 2, 0.7)
    lo = bc["lo"].get(mh["ma"], [])
    goc = {"ma": mh["ma"], "ten": mh["ten"], "don_vi": mh["don_vi"], "ma_chu_hang": mh["ma_chu_hang"],
           "ten_chu_hang": (bc["chu_hang"].get(mh["ma_chu_hang"]) or {}).get("ten", ""), "ma_ncc": mh["ma_ncc"],
           "ten_ncc": ncc["ten"], "gia_von": mh["gia_von"], "can_bo_sung": bool(mh.get("can_bo_sung")),
           "ton_kho": sum(b["so_luong"] for b in lo if pd.Timestamp(b["han_su_dung"]) > hn)}   # hàng quá hạn tính riêng
    db, y = _du_bao(pv, mh, hn, bc["nganh"])
    if db is None:
        return dict(goc, co_du_lieu=False, mau="xam", nen_dat=False, cau_tinh_trang="Chưa có số bán nên chưa tính được",
                    cau_viec="Hãy ghi số bán cuối ngày, tải file doanh số, hoặc nhập ước lượng bán mỗi ngày",
                    cau_ly_do="Cần ít nhất một ước lượng ban đầu để bắt đầu"), None
    tp = _tham_so(mh, lt)
    lo_tinh = [(b["so_luong"], (pd.Timestamp(b["han_su_dung"]) - hn).days) for b in lo]
    qua_han = sum(sl for sl, con in lo_tinh if con <= 0)
    kq = kn.tinh(db["d_hat"], db["var"], tp, lo_tinh, bc["dang_ve"].get(mh["ma"], ()), mh.get("giu_cho", 0), csl,
                 mh.get("ngan_sach"), mh.get("alpha", kn.ALPHA_MAC_DINH), hn, da_ban_hom_nay=y.attrs.get("ban_hom_nay", 0.0))
    ton = kq.pop("ton_du_phong")
    ghi_cuoi = y.attrs.get("ghi_cuoi")                              # ngày hết hàng cũng là ngày đã ghi (xem chuoi_ban)
    chua_ghi = int((hn - pd.Timedelta(days=1) - ghi_cuoi).days) if ghi_cuoi is not None else None
    sap_het_han = [b for b in lo if 0 < (pd.Timestamp(b["han_su_dung"]) - hn).days <= max(3, 0.2 * mh["han_dung_ngay"])]
    canh_bao = []
    if qua_han > 0:
        canh_bao.append(f"Có {_so_gon(qua_han)} {mh['don_vi']} đã quá hạn dùng trong sổ tồn kho: hãy kiểm tra và loại ra.")
    if chua_ghi and chua_ghi >= 2:
        canh_bao.append(f"Đã {chua_ghi} ngày chưa ghi số bán: tồn kho trong sổ có thể không còn đúng.")
    so_ngay_do = int(y.notna().sum())
    if so_ngay_do < loi.NGAY_DAY_DU:                                # dự báo khởi động: nói thẳng là số còn mỏng
        canh_bao.append(f"Mới có {so_ngay_do} ngày số bán (cần {loi.NGAY_DAY_DU} ngày mới học được mùa vụ): "
                        "con số dưới đây là ước lượng ban đầu, càng ghi đều càng sát.")
    if mh.get("can_bo_sung"):
        canh_bao.append("Giá vốn và hạn dùng đang là số mặc định: hãy sửa lại cho đúng.")
    ra = dict(goc, co_du_lieu=True, **kq, **_loi_noi(mh, kq, bc), canh_bao=canh_bao, mo_hinh=db["meta"]["mo_hinh"],
              viec_xu_ly=_viec_xu_ly(mh, kq, bc, chua_ghi, ghi_cuoi, qua_han, sap_het_han),
              ten_mo_hinh=du_bao_ai.TEN_MO_HINH[db["meta"]["mo_hinh"]], so_ngay_chua_ghi=chua_ghi,
              gia_tri_ton=goc["ton_kho"] * mh["gia_von"], so_lo_sap_het_han=len(sap_het_han),
              luong_sap_het_han=sum(b["so_luong"] for b in sap_het_han))
    return ra, {"db": db, "y": y, "tp": tp, "lt": lt, "ton": ton, "lo": lo}


def tong_quan(pv, hn, ma_chu_hang=None):
    """Tình trạng kho + tình trạng từng mặt hàng. ma_chu_hang: chỉ lấy hàng của một chủ hàng (vai trò chủ hàng)."""
    bc = _boi_canh(pv, hn)
    ds = [m for m in pv.tim("mat_hang") if not ma_chu_hang or m["ma_chu_hang"] == ma_chu_hang]
    mat_hang = [tinh_mat_hang(pv, m, bc)[0] for m in ds]
    if ma_chu_hang:                                                  # nút xử lý là việc của KHO và mang tên hàng của cả đơn (hàng người khác)
        mat_hang = [dict(r, viec_xu_ly=[]) for r in mat_hang]
    thu_tu = {"do": 0, "cam": 1, "xam": 2, "xanh": 3}
    mat_hang.sort(key=lambda r: (thu_tu[r["mau"]], r["ten"]))
    co = [r for r in mat_hang if r["co_du_lieu"]]
    kpi = {"so_mat_hang": len(mat_hang), "gia_tri_ton": sum(r["gia_tri_ton"] for r in co),
           "so_can_dat": sum(r["nen_dat"] for r in co), "so_nguy_cap": sum(r["mau"] == "do" for r in co),
           "so_sap_het_han": sum(r["so_lo_sap_het_han"] > 0 for r in co),
           "tien_co_the_mat": sum(r["tien_co_the_mat"] for r in co), "tien_can_dat": sum(r["tien_dat"] for r in co)}
    g = nganh.lay(bc["nganh"])
    return sach({"hom_nay": hn, "nganh": {"ma": bc["nganh"], "ten": g["ten"], "minh_hoa": g["minh_hoa"]},
                 "su_kien": [{"ten": t, "con_ngay": n} for t, n in nganh.su_kien_sap_toi(bc["nganh"], hn)],
                 "kpi": kpi, "mat_hang": mat_hang})


def _so_ngay_ve(ton):
    """Biểu đồ tồn kho: vẽ tới vài ngày sau khi hết hàng (tối thiểu 10, tối đa 45 ngày) cho khỏi toàn số 0."""
    het = np.nonzero(ton <= 1e-9)[0]
    return int(min(45, max(10, het[0] + 4))) if len(het) else 45


NGAY_BIEU_DO = 1095                                                         # gửi tối đa 3 năm số bán cho biểu đồ


def chi_tiet(pv, ma, hn, csl=None, chu_hang=False):
    """Mọi thứ của mục "Xem chi tiết": what-if CSL, bảng WAPE, công thức với số thật, biểu đồ, CSL thực tế từ mô phỏng."""
    mh = pv.tim_mot("mat_hang", ma=ma)
    if not mh:
        raise LoiNhap("Không tìm thấy mặt hàng.")
    bc = _boi_canh(pv, hn)
    kq, tho = tinh_mat_hang(pv, mh, bc, csl)
    if chu_hang:                                                     # như tong_quan: chủ sạp không nhận việc xử lý của kho
        kq = dict(kq, viec_xu_ly=[])
    if tho is None:
        return sach({"ket_qua": kq, "mat_hang": mh})
    db, y, tp = tho["db"], tho["y"], tho["tp"]
    d, v = db["d_hat"], db["var"]
    them = max(0, 90 + loi.can_them_ngay(tp) - len(d))                       # hạn dùng dài: nối thêm mức trung bình
    d_mp, v_mp = np.r_[d, np.full(them, d.mean())], np.r_[v, np.full(them, v.mean())]
    wi, SO_LAN_MP = [], 60                                                  # 60 lần × ~90 ngày ≈ 200–300 lần nhập hàng mỗi mức
    for w in kn.what_if(d, v, tp):
        mp = kn.do_muc_phuc_vu(d_mp, v_mp, tp, w["csl"], so_lan=SO_LAN_MP)
        wi.append({"csl": w["csl"], "z": w["z"], "ss": w["ss"], "rop": w["rop"], "chi_phi_giu_ss_nam": w["chi_phi_giu_ss_nam"],
                   "trong_20_lan": int(round((1 - w["csl"]) * 20)), "mo_phong": mp})
    lich_su = y.iloc[-NGAY_BIEU_DO:]                                        # giao diện tự cắt ngắn lại; gửi dài để xem được cả năm
    sd = np.sqrt(v[:30])
    meta = db["meta"]
    return sach({
        "ket_qua": kq, "mat_hang": mh, "what_if": wi,
        # Sổ bán có thể tới hàng trăm ngày mà biểu đồ chỉ vẽ đoạn cuối: nói thẳng trong sổ đang có bao nhiêu
        "so_ban": {"so_ngay": int(len(y)), "tu": y.index[0], "den": y.index[-1], "tong": float(y.sum())} if len(y) else None,
        "mo_phong": next((w["mo_phong"] for w in wi if abs(w["csl"] - kq["csl"]) < 1e-9), None)
        or kn.do_muc_phuc_vu(d_mp, v_mp, tp, kq["csl"], so_lan=SO_LAN_MP),
        "du_bao": {"mo_hinh": meta["mo_hinh"], "ten_mo_hinh": du_bao_ai.TEN_MO_HINH[meta["mo_hinh"]], "ghi_chu": meta.get("ghi_chu"),
                   "wape": [{"ma": k, "ten": du_bao_ai.TEN_MO_HINH[k], "wape": w} for k, w in meta.get("wape", {}).items()],
                   "so_ngay_do": meta.get("so_ngay_do"), "ngoai_mau": meta.get("ngoai_mau", False),
                   "he_so_phuong_sai": meta.get("he_so_phuong_sai")},
        "bieu_do": {"lich_su": [{"ngay": i, "ban": x} for i, x in lich_su.items()],
                    "du_bao": [{"ngay": db["ngay"][i], "d": d[i], "thap": max(0.0, d[i] - 1.28 * sd[i]), "cao": d[i] + 1.28 * sd[i]}
                               for i in range(30)],
                    "ton": [{"ngay": hn + pd.Timedelta(days=i), "ton": tho["ton"][i]} for i in range(_so_ngay_ve(tho["ton"]))]},
        "lead_time": dict(tho["lt"], mac_dinh=bc["ncc"].get(mh["ma_ncc"], {}).get("lead_time_ngay")),
        "lo": [dict(b, con_ngay=(pd.Timestamp(b["han_su_dung"]) - hn).days) for b in tho["lo"]],
        "dang_ve": [{"sau_ngay": k, "so_luong": sl} for k, sl in bc["dang_ve"].get(ma, ())],
        "tham_so": tp,
    })


# ----------------------------------------------------------------------------
# 5. ĐƠN HÀNG
# ----------------------------------------------------------------------------
def ds_don(pv, hn):
    ncc = {n["ma"]: n["ten"] for n in pv.tim("nha_cung_cap")}
    ra = []
    for d in pv.tim("don_hang"):
        tre = d["trang_thai"] in DON_DANG_VE and pd.Timestamp(d["ngay_giao_du_kien"]) < hn
        dong = [dict(x, duyet=duyet_cua(x), ten_duyet=TEN_DUYET[duyet_cua(x)]) for x in d["dong"]]
        ra.append(dict(d, dong=dong, ten_ncc=ncc.get(d["ma_ncc"], "?"), ten_trang_thai=TEN_TRANG_THAI_DON[d["trang_thai"]], tre_hen=tre,
                       tong_tien=sum(x["so_luong"] * x["don_gia"] for x in d["dong"] if duyet_cua(x) != "khong_dat")))
    thu_tu = {"nhap": 0, "da_dat": 1, "ncc_xac_nhan": 1, "da_ve": 2, "huy": 3}
    return sorted(ra, key=lambda d: (thu_tu[d["trang_thai"]], d.get("ngay_tao", "")), reverse=False)


# Duyệt của chủ sạp (V1.3): hàng của ai thì người đó quyết định có nhập hay không.
#   kho        hàng của chính chủ kho: không cần ai duyệt
#   chua_gui   app đề xuất, kho đang xem / sửa, chưa gửi chủ sạp
#   cho_duyet  đã gửi, chờ chủ sạp trả lời
#   dong_y     chủ sạp đồng ý (có thể đã sửa số)        → kho đặt được
#   khong_dat  chủ sạp không đặt (kèm lý do)              → bị bỏ khi kho đặt đơn
TEN_DUYET = {"kho": "Hàng của kho", "chua_gui": "Chưa gửi chủ sạp", "cho_duyet": "Chờ chủ sạp duyệt", "dong_y": "Chủ sạp đồng ý",
             "khong_dat": "Chủ sạp không đặt"}
DA_GUI_DUYET = ("cho_duyet", "dong_y", "khong_dat")


NGAY_NHO_TU_CHOI = 14            # chủ sạp không đặt trong chừng này ngày: đề xuất mới ghi kèm lần không đặt đó


def lan_khong_dat(mh, hn):
    """Lần chủ sạp không đặt mặt hàng này gần đây (trong NGAY_NHO_TU_CHOI ngày), hoặc None."""
    t = (mh or {}).get("tu_choi_gan_nhat")
    return t if t and (hn - pd.Timestamp(t["ngay"])).days <= NGAY_NHO_TU_CHOI else None


def duyet_cua(x):
    return x.get("duyet") or "kho"                                   # đơn nháp tạo trước V1.3: coi như hàng của kho


def tao_don_nhap(pv, hn, cua_kho=()):
    """Gom mọi mặt hàng đang "nên đặt" thành đơn NHÁP, mỗi nhà cung cấp một đơn (đơn nháp cũ được làm mới).
    cua_kho: mã chủ hàng là phần hàng của chính chủ kho (không cần duyệt). Dòng đã gửi chủ sạp được GIỮ NGUYÊN khi gộp lại,
    để quyết định của chủ sạp không bị mất."""
    giu = {}
    for d in pv.tim("don_hang", trang_thai="nhap"):
        for x in d["dong"]:
            if duyet_cua(x) in DA_GUI_DUYET:
                giu[x["ma_mat_hang"]] = (d["ma_ncc"], x)
    theo_ncc, ds_mh = {}, {m["ma"]: m for m in pv.tim("mat_hang")}
    da_tinh = tong_quan(pv, hn)["mat_hang"]
    for r in da_tinh:
        if r["co_du_lieu"] and r["nen_dat"] and r["ma_ncc"] and r["ma"] not in giu:
            ch = r.get("ma_chu_hang")
            theo_ncc.setdefault(r["ma_ncc"], []).append({"ma_mat_hang": r["ma"], "ten": r["ten"], "don_vi": r["don_vi"],
                                                         "so_luong": r["so_luong_dat"], "so_luong_de_xuat": r["so_luong_dat"],
                                                         "don_gia": r["gia_von"], "ma_chu_hang": ch, "ten_chu_hang": r["ten_chu_hang"],
                                                         "duyet": "kho" if ch in cua_kho else "chua_gui",
                                                         "lan_truoc_khong_dat": lan_khong_dat(ds_mh.get(r["ma"]), hn),
                                                         "dat_muon_nhat": chuoi_ngay_hoac_none(r["ngay_dat_muon_nhat"]), "ly_do": r["cau_ly_do"]})
    for ma_ncc, x in giu.values():
        theo_ncc.setdefault(ma_ncc, []).append(x)
    # MUA KÈM: nhà cung cấp nào đã có chuyến thì kéo thêm mặt hàng sắp chạm mức báo đặt hàng của chính nhà cung cấp đó
    # (nghiên cứu: đi một chuyến chung rẻ hơn hai chuyến). Chủ sạp vẫn duyệt từng dòng như thường.
    da_co = {x["ma_mat_hang"] for ds in theo_ncc.values() for x in ds}
    for r in da_tinh:
        if not (r["co_du_lieu"] and r.get("nen_mua_kem") and r.get("so_luong_mua_kem")):
            continue
        if r["ma_ncc"] not in theo_ncc or r["ma"] in da_co:
            continue
        ch = r.get("ma_chu_hang")
        con = r.get("so_ngay_toi_muc_bao")
        theo_ncc[r["ma_ncc"]].append({"ma_mat_hang": r["ma"], "ten": r["ten"], "don_vi": r["don_vi"],
                                      "so_luong": r["so_luong_mua_kem"], "so_luong_de_xuat": r["so_luong_mua_kem"],
                                      "don_gia": r["gia_von"], "ma_chu_hang": ch, "ten_chu_hang": r["ten_chu_hang"],
                                      "duyet": "kho" if ch in cua_kho else "chua_gui", "mua_kem": True,
                                      "lan_truoc_khong_dat": lan_khong_dat(ds_mh.get(r["ma"]), hn),
                                      "dat_muon_nhat": chuoi_ngay_hoac_none(r["ngay_dat_muon_nhat"]),
                                      "ly_do": ("Mua kèm chuyến này: " + (f"khoảng {con} ngày nữa là tới mức báo đặt hàng"
                                                if con else "sắp tới mức báo đặt hàng")
                                                + ", đi chung đơn thì đỡ một lần đặt và một lần giao.")})
    pv.xoa("don_hang", trang_thai="nhap")
    for ma_ncc, dong in theo_ncc.items():
        pv.them("don_hang", {"ma": _ma("don"), "ma_ncc": ma_ncc, "trang_thai": "nhap", "dong": dong, "ngay_tao": chuoi_ngay(hn),
                             "ngay_dat": None, "ngay_giao_du_kien": None, "ngay_ve": None, "ma_lien_ket": None, "ghi_chu_ncc": ""})
    return len(theo_ncc)


def them_vao_don_nhap(pv, ma, hn, cua_kho=()):
    """Nút "Thêm vào đơn nháp" trên thẻ mặt hàng: đưa đúng mặt hàng này vào đơn nháp của nhà cung cấp, với số lượng app gợi ý.
    Hàng của chủ sạp vào ở trạng thái 'chua_gui' (kho xem rồi gửi chủ sạp duyệt)."""
    mh = pv.tim_mot("mat_hang", ma=ma)
    if not mh:
        raise LoiNhap("Không tìm thấy mặt hàng.")
    bc = _boi_canh(pv, hn)
    if ma in bc["nhap"]:
        raise LoiNhap(f"'{mh['ten']}' đã có trong đơn nháp. Xem ở màn hình Đơn hàng.")
    r = tinh_mat_hang(pv, mh, bc)[0]
    if not r.get("co_du_lieu") or not r.get("so_luong_dat"):
        raise LoiNhap(f"Chưa có số lượng gợi ý cho '{mh['ten']}': app chưa thấy cần đặt, hoặc chưa có số bán để tính. "
                      "Khi tới mức báo đặt hàng, mặt hàng sẽ có số gợi ý và vào đơn nháp.")
    ch = mh.get("ma_chu_hang")
    dong = {"ma_mat_hang": ma, "ten": mh["ten"], "don_vi": mh["don_vi"], "so_luong": r["so_luong_dat"], "so_luong_de_xuat": r["so_luong_dat"],
            "don_gia": mh["gia_von"], "ma_chu_hang": ch, "ten_chu_hang": r["ten_chu_hang"], "duyet": "kho" if ch in cua_kho else "chua_gui",
            "lan_truoc_khong_dat": lan_khong_dat(mh, hn),
            "dat_muon_nhat": chuoi_ngay_hoac_none(r["ngay_dat_muon_nhat"]), "ly_do": r["cau_ly_do"]}
    don = pv.tim_mot("don_hang", trang_thai="nhap", ma_ncc=mh["ma_ncc"])
    if don:
        pv.sua("don_hang", {"ma": don["ma"]}, {"dong": don["dong"] + [dong]})
        return dict(dong, ma_don=don["ma"])
    ma_don = _ma("don")
    pv.them("don_hang", {"ma": ma_don, "ma_ncc": mh["ma_ncc"], "trang_thai": "nhap", "dong": [dong], "ngay_tao": chuoi_ngay(hn),
                         "ngay_dat": None, "ngay_giao_du_kien": None, "ngay_ve": None, "ma_lien_ket": None, "ghi_chu_ncc": ""})
    return dict(dong, ma_don=ma_don)


def lo_sap_het_han(pv, ma, hn):
    """Các lô CÒN HẠN của một mặt hàng còn dưới 20 % hạn dùng (ít nhất 3 ngày), để báo chủ sạp bán trước.
    Lô đã quá hạn không nằm ở đây: hàng đó phải loại ra, không được khuyên "bày bán trước" (cùng điều kiện với tinh_mat_hang)."""
    mh = pv.tim_mot("mat_hang", ma=ma)
    if not mh:
        raise LoiNhap("Không tìm thấy mặt hàng.")
    nguong = max(3, 0.2 * mh["han_dung_ngay"])
    return mh, [b for b in lo_cua(pv, ma) if 0 < (pd.Timestamp(b["han_su_dung"]) - hn).days <= nguong]


def gui_duyet(pv, hn, nhac=False):
    """Gửi chủ sạp các dòng 'chua_gui' (nhac=True: lấy các dòng đang chờ để nhắc lại). Trả về {mã chủ hàng: [dòng]}."""
    theo_ch = {}
    for d in pv.tim("don_hang", trang_thai="nhap"):
        doi = False
        for x in d["dong"]:
            if duyet_cua(x) == ("cho_duyet" if nhac else "chua_gui"):
                if not nhac:
                    x.update(duyet="cho_duyet", ngay_gui_duyet=chuoi_ngay(hn))
                    doi = True
                theo_ch.setdefault(x.get("ma_chu_hang"), []).append(dict(x, ma_don=d["ma"]))
        if doi:
            pv.sua("don_hang", {"ma": d["ma"]}, {"dong": d["dong"]})
    if not theo_ch:
        raise LoiNhap("Không có dòng nào đang chờ chủ sạp trả lời." if nhac else
                      "Không có dòng hàng nào của chủ sạp cần gửi duyệt. Bấm Gộp đơn nháp ở màn hình Khuyến nghị trước.")
    return theo_ch


def quyet_dinh_dong(pv, ma_don, ma_mat_hang, quyet_dinh, hn, so_luong=None, ly_do="", ma_chu_hang=None, ghi_thay=False):
    """Chủ sạp (ma_chu_hang = của mình) hoặc kho ghi thay (ghi_thay=True, sau khi hỏi qua điện thoại) trả lời một dòng đề xuất.
    Đổi ý được cho tới khi kho đặt đơn."""
    d = _don(pv, ma_don, ("nhap",))
    x = next((x for x in d["dong"] if x["ma_mat_hang"] == ma_mat_hang), None)
    if not x:
        raise LoiNhap("Không tìm thấy dòng hàng này trong đơn chờ đặt (có thể kho vừa đặt hoặc huỷ).")
    if ma_chu_hang is not None and x.get("ma_chu_hang") != ma_chu_hang:
        raise LoiNhap("Bạn chỉ trả lời được đề xuất cho hàng của mình.")
    if duyet_cua(x) not in DA_GUI_DUYET:
        raise LoiNhap("Dòng này chưa được kho gửi để duyệt.")
    if quyet_dinh == "dong_y":
        sl = _so(x["so_luong"] if so_luong in (None, "") else so_luong, f"Số lượng '{x['ten']}'", 0.001)
        if so_luong not in (None, ""):                             # số tự nhập đi thẳng vào đơn gửi nhà cung cấp: giữ trong khoảng
            mh = pv.tim_mot("mat_hang", ma=ma_mat_hang)            # của thanh kéo (cùng hàm với giao diện) và chẵn theo quy cách
            if mh:
                muc = _khoang_so_luong(mh, tinh_mat_hang(pv, mh, _boi_canh(pv, hn))[0], x.get("so_luong_de_xuat") or x["so_luong"])
                if sl > muc["toi_da"] + 1e-9:
                    raise LoiNhap(f"Số lượng '{x['ten']}' nhiều nhất là {_so_gon(muc['toi_da'])} {mh['don_vi']} cho lần nhập này. "
                                  "Cần nhiều hơn thì nhắn kho để tính lại đề xuất.")
                if abs(sl / muc["buoc"] - round(sl / muc["buoc"])) > 1e-9:
                    raise LoiNhap(f"'{x['ten']}' nhập theo kiện {_so_gon(muc['buoc'])} {mh['don_vi']}: "
                                  f"hãy chọn số chia hết cho {_so_gon(muc['buoc'])}.")
        x.update(duyet="dong_y", so_luong=sl, ly_do_chu_hang="")
        pv.sua("mat_hang", {"ma": ma_mat_hang}, {"tu_choi_gan_nhat": None})
    elif quyet_dinh == "khong_dat":
        x.update(duyet="khong_dat", ly_do_chu_hang=str(ly_do or "").strip()[:200])
        pv.sua("mat_hang", {"ma": ma_mat_hang}, {"tu_choi_gan_nhat": {"ngay": chuoi_ngay(hn), "ly_do": x["ly_do_chu_hang"],
                                                                    "so_luong": x["so_luong"], "ghi_thay": bool(ghi_thay)}})
    else:
        raise LoiNhap("Chỉ chọn Đồng ý hoặc Không đặt.")
    x.update(ghi_thay=bool(ghi_thay), ngay_quyet_dinh=chuoi_ngay(hn), luc_quyet_dinh=luc_nay(hn))
    pv.sua("don_hang", {"ma": ma_don}, {"dong": d["dong"]})
    return dict(x, ma_don=ma_don)


def de_xuat_cho_chu_hang(pv, ma_chu_hang, hn):
    """Các dòng đề xuất nhập hàng đã gửi cho một chủ sạp, đang chờ kho đặt (chưa trả lời xếp trước)."""
    ncc = {n["ma"]: n["ten"] for n in pv.tim("nha_cung_cap")}
    ra = [dict(x, ma_don=d["ma"], ten_ncc=ncc.get(d["ma_ncc"], "?"), ten_duyet=TEN_DUYET[duyet_cua(x)],
               tre=bool(x.get("dat_muon_nhat")) and pd.Timestamp(x["dat_muon_nhat"]) <= hn)
          for d in pv.tim("don_hang", trang_thai="nhap") for x in d["dong"]
          if x.get("ma_chu_hang") == ma_chu_hang and duyet_cua(x) in DA_GUI_DUYET]
    if ra:                                                                # khoảng chỉnh số cho thanh kéo của chủ sạp
        bc = _boi_canh(pv, hn)
        for x in ra:
            mh = pv.tim_mot("mat_hang", ma=x["ma_mat_hang"])
            if mh:
                x["muc"] = _khoang_so_luong(mh, tinh_mat_hang(pv, mh, bc)[0], x.get("so_luong_de_xuat") or x["so_luong"])
    return sorted(ra, key=lambda x: (duyet_cua(x) != "cho_duyet", x.get("dat_muon_nhat") or "9999", x["ten"]))


def _khoang_so_luong(mh, r, de_xuat):
    """Khoảng để chủ sạp chỉnh số theo điều kiện của mình (thanh kéo, nút + / −), tính ở máy chủ:
    buoc = quy cách đóng gói; toi_thieu = lượng ít nhất để hàng khả dụng vượt mức báo đặt hàng (ít hơn dễ hết hàng trước lần nhập sau);
    tran_han_dung = lượng bán kịp trước hạn dùng (nhiều hơn dễ có hàng hết hạn); toi_da = đầu kia của thanh kéo."""
    qc = max(1, int(mh.get("quy_cach") or 1))
    if not r.get("co_du_lieu"):
        return {"buoc": qc, "toi_thieu": None, "tran_han_dung": None, "toi_da": max(qc, int(math.ceil(2 * float(de_xuat) / qc)) * qc)}
    thieu = max(0.0, float(r["rop"]) - float(r["kha_dung"]))
    toi_thieu = int(math.ceil(thieu / qc - 1e-9)) * qc
    tran = int(math.floor(float(r["tran_han_dung"]) / qc)) * qc
    toi_da = max(qc, int(math.ceil(max(2 * float(de_xuat), tran * 1.25, toi_thieu * 1.5) / qc)) * qc)
    return {"buoc": qc, "toi_thieu": toi_thieu, "tran_han_dung": tran, "toi_da": toi_da}


# Yêu cầu của chủ sạp gửi kho (V1.3): lưu ở bảng yeu_cau_chu_hang, kho trả lời được.
#   cho_xu_ly → da_nhan (nhập thêm: thêm vào đơn nháp như dòng chủ sạp đã đồng ý) · tu_choi (kèm lý do) · da_xu_ly (số tồn sai, việc khác)
LOAI_YEU_CAU = {"nhap_them": "Cần nhập thêm", "sai_ton": "Số tồn chưa đúng", "khac": "Việc khác"}
TEN_TT_YEU_CAU = {"cho_xu_ly": "Chờ kho trả lời", "da_nhan": "Kho đã nhận đặt", "tu_choi": "Kho không đặt", "da_xu_ly": "Kho đã xử lý"}


def ds_yeu_cau(pv, ma_chu_hang=None, gioi_han=50):
    """Yêu cầu của chủ sạp (chủ sạp: chỉ của mình). Chờ trả lời xếp trước, rồi mới nhất trước."""
    ten_ch = {c["ma"]: c["ten"] for c in pv.tim("chu_hang")}
    ds = [dict(x, ten_loai=LOAI_YEU_CAU.get(x["loai"], x["loai"]), ten_trang_thai=TEN_TT_YEU_CAU[x["trang_thai"]],
               ten_chu_hang=ten_ch.get(x.get("ma_chu_hang"), x.get("nguoi_gui", "")))
          for x in pv.tim("yeu_cau_chu_hang", **({"ma_chu_hang": ma_chu_hang} if ma_chu_hang else {}))]
    ds.sort(key=lambda x: x.get("luc", ""), reverse=True)
    ds.sort(key=lambda x: x["trang_thai"] != "cho_xu_ly")
    return ds[:gioi_han]


def viec_dang_cho(pv, hn):
    """Việc giữa kho và chủ sạp đang chờ: yêu cầu của chủ sạp chưa trả lời, đề xuất chủ sạp chưa duyệt, dòng chưa gửi duyệt."""
    ten_ch = {c["ma"]: c["ten"] for c in pv.tim("chu_hang")}
    yc = [{"ma": x["ma"], "ten_chu_hang": ten_ch.get(x.get("ma_chu_hang"), x.get("nguoi_gui", "")), "loai": LOAI_YEU_CAU.get(x["loai"], x["loai"]),
           "mo_ta": x.get("mo_ta", ""), "ngay": x.get("ngay"), "so_ngay_cho": (hn - pd.Timestamp(x["ngay"])).days if x.get("ngay") else 0}
          for x in pv.tim("yeu_cau_chu_hang", trang_thai="cho_xu_ly")]
    dx, chua_gui = [], 0
    for d in pv.tim("don_hang", trang_thai="nhap"):
        for x in d["dong"]:
            if duyet_cua(x) == "chua_gui":
                chua_gui += 1
            elif duyet_cua(x) == "cho_duyet":
                dx.append({"ten": x["ten"], "ten_chu_hang": x.get("ten_chu_hang", ""), "so_luong": x["so_luong"], "don_vi": x.get("don_vi", ""),
                           "dat_muon_nhat": x.get("dat_muon_nhat"),
                           "qua_han": bool(x.get("dat_muon_nhat")) and pd.Timestamp(x["dat_muon_nhat"]) <= hn})
    return {"yeu_cau_cho": sorted(yc, key=lambda x: -x["so_ngay_cho"]), "de_xuat_cho": dx, "so_dong_chua_gui": chua_gui}


def _yeu_cau_cho(pv, ma):
    yc = pv.tim_mot("yeu_cau_chu_hang", ma=ma)
    if not yc:
        raise LoiNhap("Không tìm thấy yêu cầu.")
    if yc["trang_thai"] != "cho_xu_ly":
        raise LoiNhap(f"Yêu cầu này đã được trả lời ({TEN_TT_YEU_CAU[yc['trang_thai']].lower()}).")
    return yc


def nhan_yeu_cau(pv, ma, hn, so_luong=None, tao_don=True, tra_loi=""):
    """Kho nhận đặt một yêu cầu "cần nhập thêm": thêm vào đơn nháp của nhà cung cấp mặt hàng đó, coi như chủ sạp đã đồng ý
    (chính chủ sạp yêu cầu). tao_don=False (gói không có màn hình Đơn hàng): chỉ ghi là đã nhận, kho tự đặt ngoài app."""
    yc = _yeu_cau_cho(pv, ma)
    if yc["loai"] != "nhap_them" or not yc.get("ma_mat_hang"):
        raise LoiNhap("Chỉ yêu cầu nhập thêm một mặt hàng cụ thể mới nhận đặt được. Việc khác thì bấm Đã xử lý.")
    mh = pv.tim_mot("mat_hang", ma=yc["ma_mat_hang"])
    if not mh:
        raise LoiNhap("Mặt hàng trong yêu cầu không còn trong kho.")
    sl = _so(yc.get("so_luong") if so_luong in (None, "") else so_luong, "Số lượng nhận đặt", 0.001, SO_LUONG_TOI_DA)
    qc = max(1, int(mh.get("quy_cach") or 1))
    if tao_don and abs(sl / qc - round(sl / qc)) > 1e-9:       # số này đi thẳng vào đơn gửi nhà cung cấp, như mọi dòng khác phải chẵn kiện
        raise LoiNhap(f"'{mh['ten']}' nhập theo kiện {_so_gon(qc)} {mh['don_vi']}: hãy nhận đặt số chia hết cho {_so_gon(qc)} "
                      f"(vd. {_so_gon(max(qc, math.ceil(sl / qc) * qc))}).")
    ma_don = None
    hoi_lai = False
    if tao_don:
        ch = pv.tim_mot("chu_hang", ma=mh.get("ma_chu_hang")) or {}
        don = pv.tim_mot("don_hang", trang_thai="nhap", ma_ncc=mh["ma_ncc"])
        cu = next((x for x in (don or {}).get("dong", []) if x["ma_mat_hang"] == mh["ma"]), None)
        # Chủ sạp đã trả lời "không đặt" SAU khi gửi yêu cầu này: hai câu ngược nhau, không được âm thầm coi là đồng ý.
        # Dòng quay lại "chờ chủ sạp duyệt" để chính chủ sạp chốt (kho muốn đặt ngay thì hỏi rồi bấm Ghi thay).
        hoi_lai = bool(cu and duyet_cua(cu) == "khong_dat"
                       and (cu.get("luc_quyet_dinh") or (cu.get("ngay_quyet_dinh") or "") + "T23:59:59") >= str(yc.get("luc") or ""))
        # Dòng đang có là của một yêu cầu KHÁC kho đã nhận đặt: hai lần "cần nhập thêm" cộng lại, không để lần sau đè mất lần trước
        # (yêu cầu trước vẫn ghi "kho đã nhận đặt" trong khi số của nó đã biến khỏi đơn).
        # Dòng chủ sạp đã ĐỒNG Ý từ đề xuất của app cũng vậy: "cần nhập THÊM 20" sau khi đồng ý 400 là 420, không phải còn 20.
        cong = bool(cu and duyet_cua(cu) == "dong_y")
        gop = [cu["ma_yeu_cau"]] + list(cu.get("yeu_cau_gop") or []) if cong and cu.get("ma_yeu_cau") else []
        sl_dong = sl + (float(cu["so_luong"]) if cong else 0.0)
        dong = {"ma_mat_hang": mh["ma"], "ten": mh["ten"], "don_vi": mh["don_vi"], "so_luong": sl_dong, "so_luong_de_xuat": sl_dong, "yeu_cau_gop": gop,
                "don_gia": mh["gia_von"], "ma_chu_hang": mh.get("ma_chu_hang"), "ten_chu_hang": ch.get("ten", ""),
                "duyet": "cho_duyet" if hoi_lai else "dong_y",
                "dat_muon_nhat": None, "ly_do": "Chủ sạp yêu cầu nhập thêm" + (f": {yc['noi_dung']}" if yc.get("noi_dung") else "")
                                             + (f" (chủ sạp đã trả lời không đặt ngày {ngay_vn(cu['ngay_quyet_dinh'])}, kho gửi lại để chốt)"
                                                if hoi_lai and cu.get("ngay_quyet_dinh") else ""),
                "ma_yeu_cau": ma, "ngay_quyet_dinh": None if hoi_lai else chuoi_ngay(hn)}
        if don:
            ma_don = don["ma"]
            pv.sua("don_hang", {"ma": ma_don}, {"dong": [x for x in don["dong"] if x["ma_mat_hang"] != mh["ma"]] + [dong]})
        else:
            ma_don = _ma("don")
            pv.them("don_hang", {"ma": ma_don, "ma_ncc": mh["ma_ncc"], "trang_thai": "nhap", "dong": [dong], "ngay_tao": chuoi_ngay(hn),
                                 "ngay_dat": None, "ngay_giao_du_kien": None, "ngay_ve": None, "ma_lien_ket": None, "ghi_chu_ncc": ""})
    gt = {"trang_thai": "da_nhan", "so_luong_nhan": sl, "ma_don": ma_don, "ngay_xu_ly": chuoi_ngay(hn), "tra_loi": str(tra_loi or "").strip()[:200]}
    pv.sua("yeu_cau_chu_hang", {"ma": ma}, gt)
    return dict(yc, **gt, ten_mat_hang=mh["ten"], don_vi=mh["don_vi"], hoi_lai_chu_sap=hoi_lai)


def tra_loi_yeu_cau(pv, ma, hn, trang_thai, tra_loi=""):
    """Kho không đặt (tu_choi) hoặc đã xử lý xong (da_xu_ly) một yêu cầu, kèm lời nhắn cho chủ sạp."""
    if trang_thai not in ("tu_choi", "da_xu_ly"):
        raise LoiNhap("Chỉ chọn Không đặt hoặc Đã xử lý.")
    yc = _yeu_cau_cho(pv, ma)
    gt = {"trang_thai": trang_thai, "ngay_xu_ly": chuoi_ngay(hn), "tra_loi": str(tra_loi or "").strip()[:200]}
    pv.sua("yeu_cau_chu_hang", {"ma": ma}, gt)
    return dict(yc, **gt)


def _don(pv, ma, trang_thai):
    d = pv.tim_mot("don_hang", ma=ma)
    if not d:
        raise LoiNhap("Không tìm thấy đơn hàng.")
    if d["trang_thai"] not in trang_thai:
        raise LoiNhap(f"Đơn đang ở trạng thái '{TEN_TRANG_THAI_DON[d['trang_thai']]}' nên không làm được việc này.")
    return d


def sua_don(pv, ma, so_luong):
    """Sửa số lượng từng dòng của đơn nháp. so_luong = {ma_mat_hang: số lượng}; 0 = bỏ dòng.
    Dòng đã gửi chủ sạp thì kho không sửa số nữa (số do chủ sạp quyết định), chỉ bỏ được cả dòng; chủ sạp được báo."""
    d = _don(pv, ma, ("nhap",))
    dong = []
    for x in d["dong"]:
        sl = _so(so_luong.get(x["ma_mat_hang"], x["so_luong"]), f"Số lượng '{x['ten']}'", 0, SO_LUONG_TOI_DA)
        doi = abs(sl - float(x["so_luong"])) > 1e-9
        if duyet_cua(x) in DA_GUI_DUYET and sl > 0 and doi:                                       # bỏ dòng (0) thì vẫn được
            raise LoiNhap(f"'{x['ten']}' đã gửi chủ sạp duyệt nên kho không sửa số được; chủ sạp sửa khi trả lời.")
        if sl > 0 and doi:                                           # số kho tự sửa cũng phải chẵn kiện như số app gợi ý
            qc = max(1, int((pv.tim_mot("mat_hang", ma=x["ma_mat_hang"]) or {}).get("quy_cach") or 1))
            if abs(sl / qc - round(sl / qc)) > 1e-9:
                raise LoiNhap(f"'{x['ten']}' nhập theo kiện {_so_gon(qc)} {x.get('don_vi', '')}: hãy nhập số chia hết cho {_so_gon(qc)} "
                              f"(vd. {_so_gon(max(qc, math.ceil(sl / qc) * qc))}).")
        if sl > 0:
            dong.append(dict(x, so_luong=sl))
    if not dong:
        pv.xoa("don_hang", ma=ma)
    else:
        pv.sua("don_hang", {"ma": ma}, {"dong": dong})
    giu = {x["ma_mat_hang"] for x in dong}
    return [x for x in d["dong"] if x["ma_mat_hang"] not in giu]            # các dòng bị bỏ (để mở lại yêu cầu của chủ sạp)


def dat_don(pv, ma, hn):
    """Kho xác nhận đơn nháp: từ lúc này hàng được tính là "đang về". Sinh liên kết cho nhà cung cấp.
    Chỉ gửi các dòng hàng của kho và các dòng chủ sạp đã đồng ý. Dòng chưa trả lời ở lại thành đơn nháp mới;
    dòng chủ sạp không đặt bị bỏ."""
    d = _don(pv, ma, ("nhap",))
    duoc = [x for x in d["dong"] if duyet_cua(x) in ("kho", "dong_y")]
    cho = [x for x in d["dong"] if duyet_cua(x) in ("chua_gui", "cho_duyet")]
    bo = [x for x in d["dong"] if duyet_cua(x) == "khong_dat"]
    if not duoc:
        raise LoiNhap("Chưa có dòng nào đặt được: hàng của chủ sạp cần chủ sạp đồng ý trước. Gửi duyệt, hoặc ghi thay khi đã hỏi "
                      "chủ sạp qua điện thoại.")
    ncc = pv.tim_mot("nha_cung_cap", ma=d["ma_ncc"])
    if not ncc:                                               # dữ liệu cũ: nhà cung cấp bị xoá khi đơn nháp còn đó
        raise LoiNhap("Nhà cung cấp của đơn nháp này không còn trong danh mục. Hãy bỏ đơn nháp này rồi gộp lại đơn ở màn hình Khuyến nghị.")
    L = max(1, int(round(lead_time_ncc(pv, ncc)["tb"])))
    gt = {"trang_thai": "da_dat", "ngay_dat": chuoi_ngay(hn), "ngay_giao_du_kien": chuoi_ngay(hn + pd.Timedelta(days=L)),
          "ma_lien_ket": secrets.token_urlsafe(16), "dong": duoc}
    pv.sua("don_hang", {"ma": ma}, gt)
    if cho:
        pv.them("don_hang", dict({k: v for k, v in d.items() if k not in ("ma", "dong", "ma_kho")}, ma=_ma("don"), dong=cho))
    mo_lai_yeu_cau(pv, bo, hn)                                # dòng "không đặt" đến từ yêu cầu của chủ sạp: đóng yêu cầu đó
    return dict(gt, so_dong_cho=len(cho), dong_bo=[{"ten": x["ten"], "ten_chu_hang": x.get("ten_chu_hang", ""),
                                                    "ly_do": x.get("ly_do_chu_hang", "")} for x in bo])


def nhan_don(pv, ma, ngay_ve, hn):
    """Ghi hàng đã về: tạo lô tồn kho mới và lưu ngày về để đo số ngày hàng về của nhà cung cấp.
    Trả về các dòng KHÔNG nhập kho được vì mặt hàng không còn trong danh mục (dữ liệu cũ; nay mặt hàng còn trong đơn thì không
    xoá được), để người dùng được báo thay vì tưởng hàng đã vào kho."""
    d = _don(pv, ma, DON_DANG_VE)
    ngay_ve = doc_ngay(ngay_ve or hn, "Ngày hàng về")
    if ngay_ve < pd.Timestamp(d["ngay_dat"]) or ngay_ve > hn:
        raise LoiNhap("Ngày hàng về phải từ ngày đặt đến hôm nay.")
    khong_nhap = []
    for x in d["dong"]:
        mh = pv.tim_mot("mat_hang", ma=x["ma_mat_hang"])
        if mh:
            pv.them("lo_hang", {"ma": _ma("lo"), "ma_mat_hang": mh["ma"], "so_luong": float(x["so_luong"]), "ngay_nhap": chuoi_ngay(ngay_ve),
                                "han_su_dung": chuoi_ngay(ngay_ve + pd.Timedelta(days=int(mh["han_dung_ngay"])))})
        else:
            khong_nhap.append(x)
    pv.sua("don_hang", {"ma": ma}, {"trang_thai": "da_ve", "ngay_ve": chuoi_ngay(ngay_ve)})
    return khong_nhap


def huy_don(pv, ma):
    d = _don(pv, ma, ("nhap",) + DON_DANG_VE)
    if d["trang_thai"] == "nhap":
        pv.xoa("don_hang", ma=ma)
    else:
        pv.sua("don_hang", {"ma": ma}, {"trang_thai": "huy"})
    return d["dong"]


def mo_lai_yeu_cau(pv, dong_bo, hn):
    """Dòng hàng đến từ yêu cầu của chủ sạp ("Nhận đặt") bị bỏ khỏi đơn / đơn bị huỷ: yêu cầu quay lại "chờ kho trả lời",
    để chủ sạp không thấy "kho đã nhận đặt" trong khi thực tế không đặt. Trả về các yêu cầu đã mở lại.
    Riêng dòng mà chính chủ sạp đã trả lời KHÔNG ĐẶT: yêu cầu đóng hẳn ("kho không đặt", kèm lý do), không mở lại để kho khỏi
    phải trả lời một yêu cầu mà người gửi đã rút."""
    ra = []
    for x, ma_yc in ((x, m) for x in dong_bo for m in [x.get("ma_yeu_cau")] + list(x.get("yeu_cau_gop") or []) if m):
        yc = pv.tim_mot("yeu_cau_chu_hang", ma=ma_yc)
        if yc and yc["trang_thai"] == "da_nhan" and duyet_cua(x) == "khong_dat":
            pv.sua("yeu_cau_chu_hang", {"ma": yc["ma"]}, {"trang_thai": "tu_choi", "ma_don": None, "so_luong_nhan": None, "ngay_xu_ly": chuoi_ngay(hn),
                                                          "tra_loi": "Không đặt, theo câu trả lời 'không đặt' của bạn cho đề xuất này"})
        elif yc and yc["trang_thai"] == "da_nhan":
            gt = {"trang_thai": "cho_xu_ly", "ma_don": None, "so_luong_nhan": None,
                  "tra_loi": f"Kho đã bỏ khỏi đơn ngày {ngay_vn(hn)}, sẽ trả lời lại"}
            pv.sua("yeu_cau_chu_hang", {"ma": yc["ma"]}, gt)
            ra.append(dict(yc, **gt))
    return ra


def don_cho_ncc(kho, ma_lien_ket):
    """Cổng nhà cung cấp: liên kết chính là chìa khoá, chỉ lộ đúng một đơn và không lộ giá vốn hay tồn kho của khách."""
    d = kho.tim_mot("don_hang", ma_lien_ket=ma_lien_ket) if ma_lien_ket else None
    if not d:
        raise LoiNhap("Liên kết không đúng hoặc đơn đã bị xoá.")
    khach = kho.tim_mot("khach", ma_kho=d["ma_kho"]) or {}
    ncc = kho.tim_mot("nha_cung_cap", ma_kho=d["ma_kho"], ma=d["ma_ncc"]) or {}
    return {"ten_khach": khach.get("ten", ""), "ten_ncc": ncc.get("ten", ""), "trang_thai": d["trang_thai"],
            "ten_trang_thai": TEN_TRANG_THAI_DON[d["trang_thai"]], "ngay_dat": d["ngay_dat"],
            "ngay_giao_du_kien": d["ngay_giao_du_kien"], "ngay_ve": d["ngay_ve"], "ghi_chu_ncc": d.get("ghi_chu_ncc", ""),
            "dong": [{"ten": x["ten"], "don_vi": x.get("don_vi", ""), "so_luong": x["so_luong"]} for x in d["dong"]]}


def ncc_xac_nhan(kho, ma_lien_ket, ngay_giao, ghi_chu=""):
    d = kho.tim_mot("don_hang", ma_lien_ket=ma_lien_ket) if ma_lien_ket else None
    if not d:
        raise LoiNhap("Liên kết không đúng hoặc đơn đã bị xoá.")
    if d["trang_thai"] not in DON_DANG_VE:
        raise LoiNhap("Đơn này không còn chờ xác nhận.")
    ngay = doc_ngay(ngay_giao, "Ngày giao")
    if ngay < pd.Timestamp(d["ngay_dat"]):
        raise LoiNhap("Ngày giao không thể trước ngày đặt.")
    kho.sua("don_hang", {"ma_kho": d["ma_kho"], "ma": d["ma"]},
            {"trang_thai": "ncc_xac_nhan", "ngay_giao_du_kien": chuoi_ngay(ngay), "ghi_chu_ncc": str(ghi_chu or "")[:300]})
