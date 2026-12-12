# -*- coding: utf-8 -*-
"""
NHẬP FILE EXCEL THEO MẪU của Bánh Kẹo Chợ (V1.3).

  tao_file_mau(pv, hn)                  file .xlsx mẫu RIÊNG của kho: Hướng dẫn · Doanh số · Mặt hàng (điền sẵn hàng đang có) ·
                                        Tồn kho · Danh sách (ẩn, làm ô chọn chủ hàng / nhà cung cấp)
  xem_truoc(pv, ten_file, du_lieu, hn)  đọc file, kiểm tra từng ô, trả về bản xem trước: sẽ tạo / sửa gì, ghi bao nhiêu ngày bán,
                                        thay tồn kho ra sao; lỗi ghi rõ sheet · dòng · cột. KHÔNG ghi gì.
  nhap(pv, ten_file, du_lieu, hn, ...)  đọc lại đúng file đó và ghi (chỉ khi không có lỗi nào).
  tom_tat_file / ap_ke_hoach / xem_ke_hoach   AI sắp xếp file lộn xộn: phần mẫu gửi AI; làm theo kế hoạch AI bằng code, ghi từng chỗ
                                        đổi kèm vị trí trong file gốc; người dùng bỏ chọn được chỗ ghép tên / bỏ dòng.
  tep_tu_bang / kiem_bang / so_sanh_bang   bảng sửa trực tiếp: người dùng sửa bảng đã sắp xếp, máy chủ dựng lại file mẫu rồi
                                        kiểm / nhập như mọi file mẫu; so với bảng AI để ghi nhật ký những ô người dùng sửa tay.

Không lưu file giữa hai bước: bước nhập đọc lại file, nên kết quả ghi luôn khớp đúng bản xem trước của cùng file.
File không theo mẫu (CSV / một sheet doanh số dạng dài hoặc rộng như trước) vẫn nhận, qua dich_vu.tai_len_doanh_so.

Quy ước của file mẫu:
  - Doanh số: mỗi dòng là lượng một mặt hàng xuất / bán trong một ngày. Nhiều dòng cùng ngày cùng mặt hàng thì cộng lại
    (nhiều phiếu xuất). Không cần đủ 60 ngày: số mới được nối vào sổ bán đã có. Nhập file KHÔNG trừ tồn kho.
  - Mặt hàng: tên trùng hàng đã có thì chỉ sửa các ô có ghi; ô để trống giữ nguyên. Tên mới thì tạo mặt hàng mới.
  - Tồn kho: là số ĐẾM LẠI. Mặt hàng nào có dòng trong sheet này thì các lô cũ của nó được thay bằng các lô trong file.
"""
import csv
import io
import re
import unicodedata
from datetime import date, datetime

import numpy as np
import pandas as pd

from tinh_toan import loi

from . import dich_vu as dv

TEN_SHEET = {"huong_dan": "Hướng dẫn", "doanh_so": "Doanh số", "mat_hang": "Mặt hàng", "ton_kho": "Tồn kho", "danh_sach": "Danh sách"}
# (khoá, tiêu đề cột trong file, các tên khác được chấp nhận, bắt buộc)
COT = {
    "doanh_so": [("ngay", "Ngày *", {"ngayban", "date", "thoigian"}, True),
                 ("chu_hang", "Chủ hàng", {"chusap", "sap"}, False),
                 ("mat_hang", "Mặt hàng *", {"tenmathang", "tenhang", "sanpham", "item", "sku"}, True),
                 ("so_luong", "Số lượng xuất / bán *", {"soluong", "soluongban", "sl", "qty", "ban", "xuat", "slxuat", "slban", "soluongxuat", "xuatban", "soluongxuatban", "daban", "daxuat"}, True),
                 ("het_hang", "Hết hàng (ghi x)", {"hethang", "stockout"}, False)],
    "mat_hang": [("ten", "Tên mặt hàng *", {"mathang", "ten", "tenhang", "sanpham"}, True),
                 ("ma_vach", "Mã vạch", {"barcode", "ean", "mavachean"}, False),
                 ("chu_hang", "Chủ hàng *", {"chusap", "sap"}, False),
                 ("ncc", "Nhà cung cấp *", {"ncc", "nguonhang"}, False),
                 ("don_vi", "Đơn vị", {"dvt", "donvitinh"}, False),
                 ("gia_von", "Giá vốn (đ) *", {"giavon", "gianhap"}, False),
                 ("gia_ban", "Giá bán (đ)", {"giaban"}, False),
                 ("han_dung_ngay", "Hạn dùng (ngày)", {"handung", "hansudungngay"}, False),
                 ("quy_cach", "Quy cách đóng gói", {"quycach"}, False),
                 ("ul_it", "Bán ít nhất / ngày", {"banitnhat"}, False),
                 ("ul_thuong", "Bán thường / ngày", {"banthuong"}, False),
                 ("ul_nhieu", "Bán nhiều nhất / ngày", {"bannhieunhat"}, False)],
    "ton_kho": [("chu_hang", "Chủ hàng", {"chusap", "sap"}, False),
                ("mat_hang", "Mặt hàng *", {"tenmathang", "tenhang", "sanpham"}, True),
                ("so_luong", "Số lượng đếm được *", {"soluong", "sl", "ton", "tonkho", "sldem", "soluongdem", "demduoc"}, True),
                ("han_su_dung", "Hạn sử dụng", {"hsd", "handung"}, False),
                ("ngay_nhap", "Ngày nhập", {"ngaynhap"}, False)],
}
_COT_MH = {k for k, *_ in COT["mat_hang"]}
_TRUONG_CUA_COT = {"chu_hang": "ma_chu_hang", "ncc": "ma_ncc", "ul_it": "uoc_luong", "ul_thuong": "uoc_luong", "ul_nhieu": "uoc_luong"}


def _dieu_kien(l):
    """Điều kiện hợp lệ của một ô bằng lời (cho file Excel mẫu)."""
    if l.get("ky_tu"):
        return f"{l['ky_tu'][0]}–{l['ky_tu'][1]} ký tự."
    if l.get("thap") is not None:
        cao = f" đến {dv._so_gon_g(l['cao'])}" if l.get("cao") is not None else " trở lên"
        return f"Số từ {dv._so_gon_g(l['thap'])}{cao}" + (", số nguyên." if l.get("nguyen") else ".")
    return "Chọn tên đã có trong app."
_COT_CUA_TRUONG = {"ma_chu_hang": "chu_hang", "ma_ncc": "ncc", "uoc_luong": "ul_it"}   # ô lỗi của luật mặt hàng → cột của file mẫu
TEN_TRUONG = {"ma_vach": "Mã vạch", "ma_chu_hang": "Chủ hàng", "ma_ncc": "Nhà cung cấp", "don_vi": "Đơn vị", "gia_von": "Giá vốn",
              "gia_ban": "Giá bán", "han_dung_ngay": "Hạn dùng (ngày)", "quy_cach": "Quy cách", "uoc_luong": "Ước lượng bán / ngày"}
SO_DONG_TOI_DA = 20000
_CO = {"x", "1", "co", "yes", "y", "true", "het"}


def khoa(s):
    """Tên cột / tên sheet → chữ thường không dấu, chỉ chữ và số ('Giá vốn (đ) *' → 'giavond')."""
    s = unicodedata.normalize("NFD", str(s)).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if unicodedata.category(c) != "Mn" and c.isalnum()).lower()


def _ten(s):
    return loi._bo_dau(s)


def _ten_long(s):
    """Khoá tên DỄ KHỚP: bỏ dấu, bỏ phần trong ngoặc, bỏ mọi thứ không phải chữ số.
    'Kẹo dừa Bến Tre', 'keo dua ben tre' và 'Kẹo dừa Bến Tre (gói 200g)' cùng ra 'keoduabentre'."""
    return re.sub(r"[^0-9a-z]", "", loi._bo_dau(re.sub(r"\([^)]*\)", " ", str(s))))


def _khoa_long(ten):
    """Các khoá dễ khớp của MỘT tên: cả tên, và từng vế nếu tên có '/'.
    'Kẹo lạc/mè xửng' → ['keolacmexung', 'keolac', 'mexung']."""
    t = re.sub(r"\([^)]*\)", " ", str(ten))
    ra = [_ten_long(t)] + ([_ten_long(x) for x in t.split("/")] if "/" in t else [])
    return [k for k in dict.fromkeys(ra) if k]


def _bang_ten_long(ds_mat_hang):
    """{khoá dễ khớp: mặt hàng} cho cả tên đầy đủ và từng vế của tên có '/'.
    Khoá nào trỏ tới hai mặt hàng khác nhau thì BỎ: thà báo lỗi còn hơn ghép nhầm hàng của chủ sạp này sang chủ sạp khác."""
    bang = {}
    for m in ds_mat_hang:
        for k in _khoa_long(m["ten"]):
            bang[k] = None if (k in bang and (bang[k] or {}).get("ma") != m["ma"]) else m
    return {k: v for k, v in bang.items() if v}


def _tim_ten_gan(ten, bang):
    """Mặt hàng ứng với tên viết trong file, qua bảng khoá dễ khớp. Hai mặt hàng cùng ứng → None (không đoán bừa)."""
    thay = {m["ma"]: m for m in (bang.get(k) for k in _khoa_long(ten)) if m}
    return next(iter(thay.values())) if len(thay) == 1 else None


def _rong(v):
    return v is None or (isinstance(v, float) and not np.isfinite(v)) or (isinstance(v, str) and not v.strip()) or v is pd.NaT


# ----------------------------------------------------------------------------- tạo file mẫu
def tao_file_mau(pv, hn):
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    ch = sorted(pv.tim("chu_hang"), key=lambda x: x["ten"])
    ncc = sorted(pv.tim("nha_cung_cap"), key=lambda x: x["ten"])
    ten_ch, ten_ncc = {c["ma"]: c["ten"] for c in ch}, {n["ma"]: n["ten"] for n in ncc}
    mh = sorted(pv.tim("mat_hang"), key=lambda m: (ten_ch.get(m.get("ma_chu_hang"), ""), m["ten"]))
    nen, chu = PatternFill("solid", fgColor="2F6F6A"), Font(bold=True, color="FFFFFF")
    wb = Workbook()

    hd = wb.active
    hd.title = TEN_SHEET["huong_dan"]
    dong_hd = [
        ("FILE NHẬP LIỆU BÁNH KẸO CHỢ", True),
        (f"Tạo ngày {hn:%d/%m/%Y} cho kho này. Điền các sheet rồi tải lên ở Nhập liệu › Tải file. App luôn cho xem trước, "
         "bạn bấm Nhập thì mới ghi.", False), ("", False),
        ("Sheet Doanh số: lượng hàng mỗi chủ hàng lấy ra / bán trong ngày", True),
        ("• Mỗi dòng: Ngày (dd/mm/yyyy), Chủ hàng, Mặt hàng, Số lượng. Nhiều phiếu cùng ngày cùng mặt hàng thì ghi nhiều dòng, app cộng lại.", False),
        ("• Không cần đủ 60 ngày: số mới được nối vào sổ bán đã có. Ngày đã có số trong app thì số trong file ghi đè (bản xem trước báo rõ).", False),
        ("• Hôm hết hàng giữa chừng thì ghi x ở cột Hết hàng, để app không hiểu nhầm là khách không hỏi mua.", False),
        ("• Nhập file KHÔNG tự trừ tồn kho. Muốn sửa tồn kho thì điền sheet Tồn kho.", False), ("", False),
        ("Sheet Mặt hàng: danh mục hàng (đã điền sẵn hàng đang có trong app)", True),
        ("• Sửa ô nào thì ô đó được cập nhật; ô để trống giữ nguyên. Thêm dòng mới để tạo mặt hàng mới (cần Chủ hàng, Nhà cung cấp, Giá vốn).", False),
        ("• Chủ hàng và Nhà cung cấp chọn trong danh sách (phải có sẵn trong app). Mã vạch tuỳ chọn, dùng cho máy quét.", False),
        ("• Hàng mới chưa có số bán: điền Bán ít nhất / thường / nhiều nhất mỗi ngày để app tạm tính trong 60 ngày đầu.", False), ("", False),
        ("Sheet Tồn kho: số đếm lại theo lô", True),
        ("• Mặt hàng nào có dòng ở đây thì các lô cũ của nó được THAY bằng các lô trong file. Mặt hàng không có dòng nào thì giữ nguyên.", False),
        ("• Hạn sử dụng để trống: tính bằng ngày nhập + hạn dùng của mặt hàng. Ngày nhập để trống: hôm nay.", False), ("", False),
        ("Ví dụ một dòng Doanh số: 24/11/2026 | Sạp chị Mai | Mứt Tết (hộp) | 12 | (trống)", False),
        ("Cột có dấu * là bắt buộc. Đừng đổi tên sheet và tên cột.", False),
    ]
    for i, (t, dam) in enumerate(dong_hd, 1):
        hd.cell(i, 1, t).font = Font(bold=dam, size=14 if i == 1 else 11)
    hd.column_dimensions["A"].width = 130
    # Bảng từng cột của sheet Mặt hàng: lấy từ dich_vu.LUAT_MAT_HANG (cùng luật app dùng để kiểm khi nhập)
    r0 = len(dong_hd) + 2
    hd.cell(r0, 1, "Các cột của sheet Mặt hàng: ý nghĩa, điều kiện hợp lệ, ví dụ").font = Font(bold=True, size=12)
    hd.append(["Cột", "Bắt buộc", "Điều kiện hợp lệ", "Ý nghĩa và ví dụ"])
    for j in range(1, 5):
        hd.cell(r0 + 1, j).fill, hd.cell(r0 + 1, j).font = nen, chu
    for k, _ten_cot, *_ in COT["mat_hang"]:
        l = dv.LUAT_MAT_HANG[_TRUONG_CUA_COT.get(k, k)]
        hd.append([_ten_cot, "có" if l.get("bat_buoc") else "", _dieu_kien(l),
                   f"{l['goi_y']} {l['giai_thich']}" + (f" Ví dụ: {l['vi_du']}." if l.get("vi_du") else "")])
    for r in range(r0 + 2, hd.max_row + 1):
        for j in range(1, 5):
            hd.cell(r, j).alignment = Alignment(wrap_text=True, vertical="top")
    for c, w in zip("BCD", (10, 30, 90)):
        hd.column_dimensions[c].width = w
    hd.column_dimensions["A"].width = 26

    ds = wb.create_sheet(TEN_SHEET["danh_sach"])
    ds.append(["Chủ hàng", "Nhà cung cấp"])
    for i in range(max(len(ch), len(ncc))):
        ds.append([ch[i]["ten"] if i < len(ch) else None, ncc[i]["ten"] if i < len(ncc) else None])
    ds.sheet_state = "hidden"
    ds_ch = f"'{TEN_SHEET['danh_sach']}'!$A$2:$A${max(2, len(ch) + 1)}"
    ds_ncc = f"'{TEN_SHEET['danh_sach']}'!$B$2:$B${max(2, len(ncc) + 1)}"
    ds_mh = f"'{TEN_SHEET['mat_hang']}'!$A$2:$A$2000"

    def bang(ten, rong_cot, chon):
        ws = wb.create_sheet(ten)
        ws.append([c[1] for c in COT[{v: k for k, v in TEN_SHEET.items()}[ten]]])
        for j, w in enumerate(rong_cot, 1):
            ws.cell(1, j).fill, ws.cell(1, j).font = nen, chu
            ws.cell(1, j).alignment = Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[ws.cell(1, j).column_letter].width = w
        ws.freeze_panes = "A2"
        for cot, nguon in chon:                                  # ô chọn gợi ý; vẫn cho gõ tên khác (app kiểm tra khi nhập)
            v = DataValidation(type="list", formula1=nguon, allow_blank=True, showErrorMessage=False)
            ws.add_data_validation(v)
            v.add(f"{cot}2:{cot}2000")
        return ws

    ws = bang(TEN_SHEET["doanh_so"], [14, 24, 34, 16, 14], [("B", ds_ch), ("C", ds_mh)])
    for r in range(2, 400):
        ws.cell(r, 1).number_format = "DD/MM/YYYY"
    ws = bang(TEN_SHEET["mat_hang"], [34, 16, 24, 26, 10, 13, 13, 12, 12, 12, 12, 13], [("C", ds_ch), ("D", ds_ncc)])
    for m in mh:
        ul = m.get("uoc_luong") or [None, None, None]
        ws.append([m["ten"], m.get("ma_vach"), ten_ch.get(m.get("ma_chu_hang")), ten_ncc.get(m.get("ma_ncc")), m.get("don_vi"),
                   m.get("gia_von"), m.get("gia_ban"), m.get("han_dung_ngay"), m.get("quy_cach"), *ul])
    for r in range(2, len(mh) + 200):
        ws.cell(r, 2).number_format = "@"                        # mã vạch là chữ, không để Excel đổi thành số 8.9E+12
    for j, (k, *_) in enumerate(COT["mat_hang"], 1):              # rê chuột vào tiêu đề cột: điều kiện hợp lệ của cột
        l = dv.LUAT_MAT_HANG[_TRUONG_CUA_COT.get(k, k)]
        ws.cell(1, j).comment = Comment(f"{l['goi_y']} {_dieu_kien(l)}".strip(), "Bánh Kẹo Chợ", width=260, height=110)
    ws = bang(TEN_SHEET["ton_kho"], [24, 34, 14, 14, 14], [("A", ds_ch), ("B", ds_mh)])
    for r in range(2, 400):
        ws.cell(r, 4).number_format = ws.cell(r, 5).number_format = "DD/MM/YYYY"
    wb.move_sheet(TEN_SHEET["danh_sach"], offset=10)
    f = io.BytesIO()
    wb.save(f)
    return f.getvalue()


# ----------------------------------------------------------------------------- đọc file
def _doc_sheet(ten_file, du_lieu):
    """{tên sheet: DataFrame thô không tiêu đề}. CSV coi là một sheet tên 'CSV'."""
    ten = str(ten_file or "").lower()
    if ten.endswith((".xlsx", ".xlsm", ".xls")):
        try:
            return pd.read_excel(io.BytesIO(du_lieu), sheet_name=None, header=None)
        except Exception as e:                                   # noqa: BLE001
            raise dv.LoiNhap(f"Không mở được file Excel: {e}") from None
    return {"CSV": None}


def _loai_sheet(ten):
    k = khoa(ten)
    for loai in ("doanh_so", "mat_hang", "ton_kho"):
        if k == khoa(TEN_SHEET[loai]):
            return loai
    return None


def dang_mau(sheets):
    return any(_loai_sheet(t) for t in sheets)


def _tieu_de(df, loai):
    """Tìm dòng tiêu đề trong 10 dòng đầu. Trả về (chỉ số dòng, {khoá: chỉ số cột}) hoặc (None, thiếu)."""
    bang_ten = {}
    for k, nhan, khac, _ in COT[loai]:
        for t in {khoa(nhan), khoa(k)} | khac:
            bang_ten[t] = k
    tot = (None, {})
    for i in range(min(10, len(df))):
        cot = {}
        for j, v in enumerate(df.iloc[i].tolist()):
            k = bang_ten.get(khoa(v)) if not _rong(v) else None
            if k and k not in cot:
                cot[k] = j
        if len(cot) > len(tot[1]):
            tot = (i, cot)
    return tot


def _so_o(v, nhan, loi_ds, vi_tri, thap=0, nguyen=False):
    if _rong(v):
        return None
    try:
        x = float(str(v).strip().replace(" ", "")) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        loi_ds.append(dict(vi_tri, noi_dung=f"{nhan} '{v}' không phải con số."))
        return None
    if np.isfinite(x) and x > dv.SO_LUONG_TOI_DA and nhan.startswith("Số lượng"):
        loi_ds.append(dict(vi_tri, noi_dung=f"{nhan} {dv._so_gon(x)} lớn hơn {dv._so_gon(dv.SO_LUONG_TOI_DA)}: có gõ thừa số 0 không?"))
        return None
    if not np.isfinite(x) or x < thap:
        loi_ds.append(dict(vi_tri, noi_dung=f"{nhan} phải là số không nhỏ hơn {thap:g}."))
        return None
    return int(round(x)) if nguyen else x


def _ngay_o(v):
    if _rong(v):
        return None
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(v).normalize()
    s = str(v).strip()
    try:
        return pd.Timestamp(pd.to_datetime(s, dayfirst="/" in s or "." in s)).normalize()
    except (ValueError, TypeError):
        return None


class _Doc:
    """Đọc các sheet theo mẫu thành danh sách dòng đã kiểm tra, kèm lỗi có vị trí."""

    def __init__(self, pv, sheets, hn, ghep_ten=None):
        self.pv, self.hn, self.loi, self.canh_bao = pv, hn, [], []
        self.ten_la = {}                                           # tên trong file không ra mặt hàng nào: {tên: số dòng}
        self.ch = {_ten(c["ten"]): c for c in pv.tim("chu_hang")}
        self.ncc = {_ten(n["ten"]): n for n in pv.tim("nha_cung_cap")}
        ds_mh = pv.tim("mat_hang")
        self.mh = {_ten(m["ten"]): m for m in ds_mh}
        self.mh_gan, self.da_bao_ghep = _bang_ten_long(ds_mh), set()
        # Người dùng tự chỉ "tên này là mặt hàng nào" ở bản xem trước (viết tắt, tên riêng của sạp): {tên trong file: mặt hàng}
        self.ghep_tay = {_ten(k): self.mh[_ten(v)] for k, v in (ghep_ten or {}).items() if _ten(v) in self.mh}
        self.sheets = {}
        for ten, df in sheets.items():
            loai = _loai_sheet(ten)
            if loai and df is not None:
                self.sheets[loai] = (ten, df)

    def dong(self, loai):
        """Các dòng có dữ liệu: [(số dòng Excel, {khoá: giá trị}, {khoá: tên cột chữ cái})]."""
        if loai not in self.sheets:
            return []
        ten, df = self.sheets[loai]
        i, cot = _tieu_de(df, loai)
        thieu = [nhan for k, nhan, _, bb in COT[loai] if bb and k not in cot]
        if i is None or thieu:
            if df.dropna(how="all").shape[0] > 1 or (i is not None and cot):
                self.loi.append({"sheet": ten, "dong": (i or 0) + 1, "cot": "", "noi_dung": f"Thiếu cột {', '.join(thieu)}. Đừng đổi tên cột của file mẫu."})
            return []
        ra = []
        for r in range(i + 1, len(df)):
            gt = {k: df.iat[r, j] for k, j in cot.items()}
            if all(_rong(v) for v in gt.values()):
                continue
            ra.append((r + 1, gt, {k: _chu_cot(j) for k, j in cot.items()}))
        if len(ra) > SO_DONG_TOI_DA:
            self.loi.append({"sheet": ten, "dong": "", "cot": "", "noi_dung": f"Sheet có {len(ra)} dòng, quá {SO_DONG_TOI_DA} dòng. Hãy chia nhỏ file."})
            return []
        return ra

    def vt(self, loai, dong, cot_chu, k):
        return {"sheet": self.sheets[loai][0], "dong": dong, "cot": cot_chu.get(k, "")}


def _chu_cot(j):
    s, j = "", j + 1
    while j:
        j, r = divmod(j - 1, 26)
        s = chr(65 + r) + s
    return s


def _gia_tri_hien(k, v, d):
    if k == "ma_chu_hang":
        return d.ch_ma.get(v, v)
    if k == "ma_ncc":
        return d.ncc_ma.get(v, v)
    if k == "uoc_luong":
        return " / ".join(f"{x:g}" for x in v) if v else "không có"
    return v


# ----------------------------------------------------------------------------- lập kế hoạch (xem trước)
def _ke_hoach_mau(pv, sheets, hn, ghep_ten=None):
    d = _Doc(pv, sheets, hn, ghep_ten)
    d.ch_ma = {c["ma"]: c["ten"] for c in d.ch.values()}
    d.ncc_ma = {n["ma"]: n["ten"] for n in d.ncc.values()}
    mh_moi, mh_sua, ghi_mh = [], [], []
    ten_moi = {}                                                   # tên đã chuẩn hoá → dữ liệu mặt hàng sắp tạo
    ma_vach_file = {}

    # --- Mặt hàng
    for so_dong, gt, cot in d.dong("mat_hang"):
        vt = lambda k: d.vt("mat_hang", so_dong, cot, k)           # noqa: E731
        ten = str(gt.get("ten") or "").strip() if not _rong(gt.get("ten")) else ""
        if not ten:
            d.loi.append(dict(vt("ten"), noi_dung="Thiếu tên mặt hàng."))
            continue
        k_ten = _ten(ten)
        if k_ten in ten_moi or any(x[0] == k_ten for x in ghi_mh):
            d.loi.append(dict(vt("ten"), noi_dung=f"Tên '{ten}' bị lặp trong sheet Mặt hàng."))
            continue
        cu = d.mh.get(k_ten)
        moi = {"ten": cu["ten"] if cu else ten}
        if not _rong(gt.get("chu_hang")):
            c = d.ch.get(_ten(gt["chu_hang"]))
            if not c:
                d.loi.append(dict(vt("chu_hang"), noi_dung=f"Chủ hàng '{gt['chu_hang']}' chưa có trong app. Thêm ở Nhập liệu › Chủ hàng, hoặc chọn trong danh sách."))
                continue
            moi["ma_chu_hang"] = c["ma"]
        if not _rong(gt.get("ncc")):
            n = d.ncc.get(_ten(gt["ncc"]))
            if not n:
                d.loi.append(dict(vt("ncc"), noi_dung=f"Nhà cung cấp '{gt['ncc']}' chưa có trong app. Thêm ở Nhập liệu › Nhà cung cấp, hoặc chọn trong danh sách."))
                continue
            moi["ma_ncc"] = n["ma"]
        so_truoc = len(d.loi)
        for k, nhan, nguyen in [("gia_von", "Giá vốn", False), ("gia_ban", "Giá bán", False), ("han_dung_ngay", "Hạn dùng", True), ("quy_cach", "Quy cách", True)]:
            x = _so_o(gt.get(k), nhan, d.loi, vt(k), nguyen=nguyen)
            if x is not None:
                moi[k] = x
        if not _rong(gt.get("don_vi")):
            moi["don_vi"] = str(gt["don_vi"]).strip()
        if not _rong(gt.get("ma_vach")):
            moi["ma_vach"] = dv.chuan_ma_vach(gt["ma_vach"])
        ul = [_so_o(gt.get(k), "Ước lượng bán", d.loi, vt(k)) for k in ("ul_it", "ul_thuong", "ul_nhieu")]
        if any(x is not None for x in ul):
            if any(x is None for x in ul):
                d.loi.append(dict(vt("ul_it"), noi_dung="Ước lượng bán cần đủ 3 ô: ít nhất, thường, nhiều nhất."))
            else:
                moi["uoc_luong"] = ul
        if len(d.loi) > so_truoc:
            continue
        if not cu:
            for k, nhan in [("ma_chu_hang", "Chủ hàng"), ("ma_ncc", "Nhà cung cấp"), ("gia_von", "Giá vốn")]:
                if k not in moi:
                    d.loi.append(dict(vt({"ma_chu_hang": "chu_hang", "ma_ncc": "ncc"}.get(k, k)), noi_dung=f"Mặt hàng mới '{ten}' cần {nhan}."))
            if len(d.loi) > so_truoc:
                continue
        elif not any(k != "ten" and moi[k] != cu.get(k) and not (moi[k] in (None, "") and cu.get(k) in (None, "")) for k in moi):
            continue                                                # dòng điền sẵn không đổi gì: mặt hàng cũ trái luật mới không chặn cả file
        try:
            hop_le = dv._mat_hang_hop_le(pv, moi, cu)               # cùng luật với khi sửa trên màn hình
            dv.kiem_doi_chu_ncc(pv, cu, hop_le)
        except dv.LoiNhap as e:
            d.loi.append(dict(vt(_COT_CUA_TRUONG.get(e.truong, e.truong if e.truong in _COT_MH else "ten")), noi_dung=str(e)))
            continue
        for c in dv.canh_bao_mat_hang(pv, hop_le, cu):             # hợp lệ nhưng hay do gõ nhầm: hiện ở bản xem trước, không chặn
            o = vt(_COT_CUA_TRUONG.get(c["truong"], c["truong"] if c["truong"] in _COT_MH else "ten"))
            cot_chu = f" (cột {o['cot']})" if o["cot"] else ""
            d.canh_bao.append(f"Dòng {so_dong} sheet Mặt hàng{cot_chu}: {c['cau']}")
        mv = hop_le.get("ma_vach")
        if mv:
            khoa_mv = (mv, hop_le["ma_chu_hang"])
            if khoa_mv in ma_vach_file:
                d.loi.append(dict(vt("ma_vach"), noi_dung=f"Mã vạch {mv} lặp với dòng {ma_vach_file[khoa_mv]} của cùng chủ hàng."))
                continue
            ma_vach_file[khoa_mv] = so_dong
        if cu:
            thay = [{"truong": TEN_TRUONG.get(k, k), "cu": _gia_tri_hien(k, cu.get(k), d), "moi": _gia_tri_hien(k, moi[k], d)}
                    for k in moi if k != "ten" and moi[k] != cu.get(k) and not (moi[k] in (None, "") and cu.get(k) in (None, ""))]
            if thay:
                mh_sua.append({"ten": cu["ten"], "dong": so_dong, "thay_doi": thay})
                ghi_mh.append((k_ten, cu["ma"], moi))
        else:
            ten_moi[k_ten] = dict(moi, ten=ten)
            mh_moi.append({"ten": ten, "dong": so_dong, "chu_hang": d.ch_ma.get(moi["ma_chu_hang"]), "ncc": d.ncc_ma.get(moi["ma_ncc"]),
                           "gia_von": moi["gia_von"], "han_dung_ngay": hop_le["han_dung_ngay"], "ma_vach": mv})
            ghi_mh.append((k_ten, None, dict(moi, ten=ten)))

    def tim_mh(loai, so_dong, gt, cot):
        vt = lambda k: d.vt(loai, so_dong, cot, k)                  # noqa: E731
        ten = "" if _rong(gt.get("mat_hang")) else str(gt["mat_hang"]).strip()
        if not ten:
            d.loi.append(dict(vt("mat_hang"), noi_dung="Thiếu tên mặt hàng."))
            return None
        k_ten = _ten(ten)
        m = d.mh.get(k_ten) or ten_moi.get(k_ten)
        if not m:
            # Sổ tay viết thiếu dấu hoặc thiếu phần trong ngoặc ('Kẹo dừa Bến Tre' ↔ 'Kẹo dừa Bến Tre (gói 200g)'):
            # khớp bằng khoá dễ khớp, chỉ khi CHỈ MỘT mặt hàng ứng với tên đó, và báo cho người dùng thấy.
            gan = d.ghep_tay.get(k_ten) or _tim_ten_gan(ten, d.mh_gan)
            if gan:
                m, k_ten = gan, _ten(gan["ten"])
                if ten not in d.da_bao_ghep:
                    d.da_bao_ghep.add(ten)
                    d.canh_bao.append(f"Tên '{ten}' trong file được hiểu là '{gan['ten']}'. Sai thì sửa tên trong file rồi chọn lại.")
            else:
                d.ten_la[ten] = d.ten_la.get(ten, 0) + 1
                d.loi.append(dict(vt("mat_hang"), noi_dung=f"Mặt hàng '{ten}' chưa có trong app. Chọn mặt hàng đã có ứng với tên này, "
                                                           f"hoặc thêm một dòng ở sheet Mặt hàng."))
                return None
        if not _rong(gt.get("chu_hang")):
            c = d.ch.get(_ten(gt["chu_hang"]))
            if not c or c["ma"] != m.get("ma_chu_hang"):
                d.loi.append(dict(vt("chu_hang"), noi_dung=f"'{m['ten']}' là hàng của {d.ch_ma.get(m.get('ma_chu_hang'), '?')}, không phải '{gt['chu_hang']}'."))
                return None
        return k_ten, m

    # --- Doanh số
    ban = {}                                                        # k_ten → {ngày: số}
    het = {}
    ngay_cu = []
    for so_dong, gt, cot in d.dong("doanh_so"):
        vt = lambda k: d.vt("doanh_so", so_dong, cot, k)            # noqa: E731
        ng = _ngay_o(gt.get("ngay"))
        if ng is None:
            d.loi.append(dict(vt("ngay"), noi_dung=f"Ngày '{'' if _rong(gt.get('ngay')) else gt['ngay']}' không đọc được. Dùng dạng 24/11/2026."))
            continue
        if ng > hn:
            d.loi.append(dict(vt("ngay"), noi_dung=f"Ngày {ng:%d/%m/%Y} chưa tới."))
            continue
        if (hn - pd.Timestamp(ng)).days > dv.NGAY_BIEU_DO:          # không chặn (có kho giữ sổ lâu năm), nhưng hay là gõ nhầm năm
            ngay_cu.append(pd.Timestamp(ng))
        sl = _so_o(gt.get("so_luong"), "Số lượng", d.loi, vt("so_luong"))
        if sl is None:
            if _rong(gt.get("so_luong")):
                d.loi.append(dict(vt("so_luong"), noi_dung="Thiếu số lượng (ghi 0 nếu hôm đó không xuất)."))
            continue
        r = tim_mh("doanh_so", so_dong, gt, cot)
        if not r:
            continue
        k = dv.chuoi_ngay(ng)
        ban.setdefault(r[0], {})[k] = ban.get(r[0], {}).get(k, 0.0) + sl
        if not _rong(gt.get("het_hang")) and khoa(gt["het_hang"]) in _CO:
            het.setdefault(r[0], set()).add(k)
    if ngay_cu:
        d.canh_bao.append(f"Sheet Doanh số có {len(ngay_cu)} dòng ghi ngày cách nay hơn 3 năm (sớm nhất {min(ngay_cu):%d/%m/%Y}). "
                          "Nếu gõ nhầm năm thì sửa lại trước khi nhập: một ngày sai năm làm lệch dự báo.")
    tom_ban = []
    for k_ten, chuoi in ban.items():
        m = d.mh.get(k_ten)
        cu = dv._so_ban_doc(pv, m["ma"])["chuoi"] if m else {}
        ghi_de = sum(1 for ng, x in chuoi.items() if ng in cu and abs(cu[ng] - x) > 1e-9)
        so_ngay_sau = len(set(cu) | set(chuoi))
        tom_ban.append({"ten": (m or ten_moi[k_ten])["ten"], "so_ngay": len(chuoi), "tu": min(chuoi), "den": max(chuoi), "tong": sum(chuoi.values()),
                        "ghi_de": ghi_de, "so_ngay_sau": so_ngay_sau, "het_hang": len(het.get(k_ten, ()))})
        if so_ngay_sau < loi.NGAY_DAY_DU:
            d.canh_bao.append(f"'{(m or ten_moi[k_ten])['ten']}' mới có {so_ngay_sau} ngày số bán (dưới {loi.NGAY_DAY_DU}): app dùng ước lượng ban đầu trộn với số đo.")

    # --- Tồn kho
    lo = {}
    for so_dong, gt, cot in d.dong("ton_kho"):
        vt = lambda k: d.vt("ton_kho", so_dong, cot, k)             # noqa: E731
        sl = _so_o(gt.get("so_luong"), "Số lượng", d.loi, vt("so_luong"))
        if sl is None:
            if _rong(gt.get("so_luong")):
                d.loi.append(dict(vt("so_luong"), noi_dung="Thiếu số lượng đếm được (ghi 0 nếu đã hết)."))
            continue
        r = tim_mh("ton_kho", so_dong, gt, cot)
        if not r:
            continue
        nhap_ngay = _ngay_o(gt.get("ngay_nhap")) or hn
        han = _ngay_o(gt.get("han_su_dung"))
        if not _rong(gt.get("han_su_dung")) and han is None:
            d.loi.append(dict(vt("han_su_dung"), noi_dung=f"Hạn sử dụng '{gt['han_su_dung']}' không đọc được. Dùng dạng 24/11/2026."))
            continue
        if nhap_ngay > hn:
            d.loi.append(dict(vt("ngay_nhap"), noi_dung=f"Ngày nhập {nhap_ngay:%d/%m/%Y} chưa tới (hôm nay {hn:%d/%m/%Y}). Kiểm tra lại ngày, nhất là năm."))
            continue
        han = han or nhap_ngay + pd.Timedelta(days=int(r[1].get("han_dung_ngay") or dv.nganh.lay(dv.goi_nganh(pv))["mac_dinh"]["han_dung_ngay"]))
        if han > hn + pd.Timedelta(days=dv.LUAT_MAT_HANG["han_dung_ngay"]["cao"]):       # cùng luật với thêm lô bằng tay (dv.them_lo)
            d.loi.append(dict(vt("han_su_dung"), noi_dung=f"Hạn sử dụng {han:%d/%m/%Y} xa hơn 10 năm kể từ hôm nay. Kiểm tra lại năm."))
            continue
        if han <= hn and sl > 0:
            d.canh_bao.append(f"Dòng {so_dong} sheet Tồn kho: lô '{r[1]['ten']}' đã quá hạn ({han:%d/%m/%Y}).")
        lo.setdefault(r[0], []).append({"so_luong": sl, "han_su_dung": dv.chuoi_ngay(han), "ngay_nhap": dv.chuoi_ngay(nhap_ngay)})
    tom_ton = []
    for k_ten, ds_lo in lo.items():
        m = d.mh.get(k_ten)
        cu = sum(b["so_luong"] for b in dv.lo_cua(pv, m["ma"])) if m else 0.0
        tom_ton.append({"ten": (m or ten_moi[k_ten])["ten"], "cu": cu, "moi": sum(b["so_luong"] for b in ds_lo), "so_lo": sum(1 for b in ds_lo if b["so_luong"] > 0)})

    if not (ghi_mh or ban or lo) and not d.loi:
        co_dong = any(d.dong(loai) for loai in d.sheets)
        d.loi.append({"sheet": "", "dong": "", "cot": "", "noi_dung": "File không có gì khác với dữ liệu đang có trong app: chưa có dòng Doanh số, "
                      "Tồn kho nào và các dòng Mặt hàng giữ nguyên." if co_dong else
                      "File không có dòng dữ liệu nào ở các sheet Doanh số, Mặt hàng, Tồn kho."})
    # Doanh số từ file chỉ NỐI VÀO SỔ, không trừ tồn (khác hẳn ghi số bán cuối ngày): nói trước để không ai tưởng
    # tồn kho đã tự khớp sau khi nhập.
    if tom_ban:
        d.canh_bao.append("Số bán nhập từ file chỉ ghi vào sổ, KHÔNG trừ tồn kho. Nếu đây là hàng vừa bán ra thì sau khi nhập "
                          "hãy đếm lại tồn (nút \u0110ếm lại tồn kho) hoặc điền sheet Tồn kho.")
    xem = {"dang": "mau", "loi": d.loi, "canh_bao": d.canh_bao, "mat_hang_moi": mh_moi, "mat_hang_sua": mh_sua,
           "doanh_so": tom_ban, "ton_kho": tom_ton,
           # Tên app không hiểu (viết tắt, tên riêng của sạp): người dùng tự chỉ là mặt hàng nào ở bản xem trước
           "ten_la": [{"ten": t, "so_dong": n} for t, n in sorted(d.ten_la.items(), key=lambda x: -x[1])],
           "mat_hang_chon": sorted(m["ten"] for m in d.mh.values())}
    return xem, {"mat_hang": ghi_mh, "ban": ban, "het": het, "lo": lo}


def _ke_hoach_cu(pv, ten_file, du_lieu):
    """File doanh số kiểu cũ (CSV hoặc một sheet): chỉ xem trước; ghi qua dich_vu.tai_len_doanh_so như trước."""
    f = dv._Tep(du_lieu)
    f.name = ten_file or "doanh_so.csv"
    try:
        rong, canh_bao = loi.chuan_hoa_ban_hang(loi.doc_file(f))
    except ValueError as e:
        return {"dang": "doanh_so", "loi": [{"sheet": "", "dong": "", "cot": "", "noi_dung": str(e)}], "canh_bao": [], "ten_la": [], "mat_hang_chon": [],
                "mat_hang_moi": [], "mat_hang_sua": [], "doanh_so": [], "ton_kho": []}
    da_co = {_ten(m["ten"]): m for m in pv.tim("mat_hang")}
    moi = [t for t in rong.columns if _ten(t) not in da_co]
    if moi:
        canh_bao.append(f"File không theo mẫu nên {len(moi)} mặt hàng mới sẽ được tạo với giá, hạn dùng MẶC ĐỊNH và gán cho chủ hàng "
                        "đầu tiên. Dùng file mẫu (có sheet Mặt hàng) để ghi đúng chủ hàng và giá.")
    loi_ten = []
    ch, ncc = pv.tim("chu_hang"), pv.tim("nha_cung_cap")
    for t in moi if ch and ncc else []:                              # cùng luật tên với lúc ghi (dv.tai_len_doanh_so), báo ngay ở bản xem trước
        try:
            dv._mat_hang_hop_le(pv, dv.mat_hang_tu_cot(t, ch, ncc), None)
        except dv.LoiNhap as e:
            loi_ten.append({"sheet": "", "dong": "", "cot": str(t), "noi_dung": f"Cột '{t}': {e}"})
    tom = []
    for t in rong.columns:
        s = rong[t].dropna()
        m = da_co.get(_ten(t))
        cu = dv._so_ban_doc(pv, m["ma"])["chuoi"] if m else {}
        tom.append({"ten": m["ten"] if m else t, "so_ngay": int(len(s)), "tu": dv.chuoi_ngay(s.index.min()), "den": dv.chuoi_ngay(s.index.max()),
                    "tong": float(s.sum()), "ghi_de": int(sum(1 for ng, x in s.items() if dv.chuoi_ngay(ng) in cu and abs(cu[dv.chuoi_ngay(ng)] - x) > 1e-9)),
                    "so_ngay_sau": len(set(cu) | {dv.chuoi_ngay(x) for x in s.index}), "het_hang": 0})
    return {"dang": "doanh_so", "loi": loi_ten, "canh_bao": canh_bao, "ten_la": [], "mat_hang_chon": [], "doanh_so": tom, "ton_kho": [], "mat_hang_sua": [],
            "mat_hang_moi": [{"ten": t, "dong": "", "chu_hang": None, "ncc": None, "gia_von": None, "han_dung_ngay": None, "ma_vach": None} for t in moi]}


def xem_truoc(pv, ten_file, du_lieu, hn, ghep_ten=None, kiem_them=None):
    """ghep_ten: {tên viết trong file: tên mặt hàng trong app} do NGƯỜI DÙNG chỉ ở bản xem trước, cho những tên app không đoán được.
    kiem_them(danh sách mặt hàng mới): giới hạn gói, cùng hàm với nhap(); vượt thì thành một lỗi của bản xem trước, để người dùng
    biết TRƯỚC khi bấm Nhập (và nút Nhập bị khoá)."""
    sheets = _doc_sheet(ten_file, du_lieu)
    if dang_mau(sheets):
        xem, ghi = _ke_hoach_mau(pv, sheets, hn, ghep_ten)
        moi = [m for _, ma, m in ghi["mat_hang"] if ma is None]
    else:
        xem = _ke_hoach_cu(pv, ten_file, du_lieu)
        ch = pv.tim("chu_hang")
        moi = [{"ten": m["ten"], "ma_chu_hang": ch[0]["ma"] if ch else None} for m in xem["mat_hang_moi"]]
    if kiem_them and moi:
        try:
            kiem_them(moi)
        except dv.LoiNhap as e:
            xem["loi"].append({"sheet": "", "dong": "", "cot": "", "noi_dung": str(e)})
            xem["can_nang_cap"] = True
    xem["co_the_nhap"] = not xem["loi"]
    return xem


# ----------------------------------------------------------------------------- ghi
def nhap(pv, ten_file, du_lieu, hn, kiem_them=None, ghep_ten=None):
    """Ghi file đã xem trước. kiem_them(danh sách mặt hàng mới) kiểm giới hạn gói cho CẢ file trước khi ghi (truyền từ máy chủ).
    Có lỗi hoặc vượt giới hạn thì ném LoiNhap và không ghi gì."""
    sheets = _doc_sheet(ten_file, du_lieu)
    if not dang_mau(sheets):
        kq = dv.tai_len_doanh_so(pv, ten_file, du_lieu, kiem_them)
        return dict(kq, dang="doanh_so", so_mat_hang_sua=0, so_lo=0)
    xem, ghi = _ke_hoach_mau(pv, sheets, hn, ghep_ten)
    if xem["loi"]:
        x = xem["loi"][0]
        raise dv.LoiNhap(f"File còn {len(xem['loi'])} lỗi, chưa nhập. Lỗi đầu tiên: {x['sheet']} dòng {x['dong']} {x['cot']}: {x['noi_dung']}")
    them = [m for _, ma, m in ghi["mat_hang"] if ma is None]
    if them and kiem_them:
        kiem_them(them)
    ma_theo_ten = {_ten(m["ten"]): m["ma"] for m in pv.tim("mat_hang")}
    for k_ten, ma, moi in ghi["mat_hang"]:
        ma_theo_ten[k_ten] = dv.luu_mat_hang(pv, moi, ma, bo_qua_canh_bao=True)   # cảnh báo đã hiện ở bản xem trước
    for k_ten, chuoi in ghi["ban"].items():
        doc = dv._so_ban_doc(pv, ma_theo_ten[k_ten])
        doc["chuoi"].update(chuoi)
        doc["het_hang"] = [x for x in doc["het_hang"] if x not in chuoi] + sorted(ghi["het"].get(k_ten, ()))
        dv._so_ban_ghi(pv, doc)
    so_lo = 0
    for k_ten, ds_lo in ghi["lo"].items():
        ma = ma_theo_ten[k_ten]
        pv.xoa("lo_hang", ma_mat_hang=ma)
        for b in ds_lo:
            if b["so_luong"] > 0:
                pv.them("lo_hang", dict(b, ma=dv._ma("lo"), ma_mat_hang=ma))
                so_lo += 1
    return {"dang": "mau", "mat_hang_moi": [m["ten"] for m in xem["mat_hang_moi"]], "so_mat_hang_sua": len(xem["mat_hang_sua"]),
            "mat_hang_cap_nhat": [b["ten"] for b in xem["doanh_so"]], "so_ngay": len({ng for c in ghi["ban"].values() for ng in c}),
            "so_lo": so_lo, "canh_bao": xem["canh_bao"]}


# ----------------------------------------------------------------------------- AI sắp xếp file (V1.3)
# AI chỉ trả về KẾ HOẠCH (cột nào là gì, dòng nào bỏ, tên nào ghép với tên nào). Mọi giá trị do code dưới đây đọc và đổi,
# mỗi chỗ đổi được ghi lại kèm vị trí trong file gốc. Người dùng bỏ chọn được các chỗ đổi mang tính phán đoán (ghép tên, bỏ dòng).
MAU_TOI_DA, COT_TOI_DA, KY_TU_TOI_DA = 25, 20, 40
LOAI_BANG = ("doanh_so", "mat_hang", "ton_kho")
KHOA_SO = {"so_luong", "gia_von", "gia_ban", "han_dung_ngay", "quy_cach"}
KHOA_NGAY = {"ngay", "han_su_dung", "ngay_nhap"}
KHOA_TEN = {"mat_hang": "mat_hang", "ten": "mat_hang", "chu_hang": "chu_hang", "ncc": "ncc"}
TEN_LOAI_DOI = {"doi_ten": "Ghép tên", "bo_dong": "Bỏ dòng", "doi_so": "Đọc số", "doi_ngay": "Đọc ngày", "dien_xuong": "Lấy ô dòng trên"}
TEN_NHOM_TEN = {"mat_hang": "mặt hàng", "chu_hang": "chủ hàng", "ncc": "nhà cung cấp"}


def _o_chu(v):
    if _rong(v):
        return ""
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(v).strftime("%d/%m/%Y")
    return str(v).strip()[:KY_TU_TOI_DA]


def _la_so(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool)


def _sheet_tho(ten_file, du_lieu):
    """{tên sheet: DataFrame thô} cho cả Excel lẫn CSV (CSV thử các bảng mã thường gặp)."""
    sheets = _doc_sheet(ten_file, du_lieu)
    if "CSV" in sheets and sheets["CSV"] is None:
        for enc in ("utf-8-sig", "cp1258", "latin-1"):
            try:
                chu = du_lieu.decode(enc)
            except UnicodeDecodeError:
                continue
            try:                                                 # sổ tay hay có dòng tiêu đề ngắn ở đầu: đọc từng dòng, không bắt đủ cột
                kieu = csv.Sniffer().sniff(chu[:5000], delimiters=",;\t|")
            except csv.Error:
                kieu = csv.excel
            dong = [r for r in csv.reader(io.StringIO(chu), kieu)]
            rong = max((len(r) for r in dong), default=0)
            return {"CSV": pd.DataFrame([[x if x.strip() else None for x in r] + [None] * (rong - len(r)) for r in dong])}
        raise dv.LoiNhap("Không đọc được file (sai bảng mã).")
    return sheets


def tom_tat_file(pv, ten_file, du_lieu):
    """Phần mẫu gửi cho AI: vài chục dòng đầu + vài dòng cuối của mỗi sheet, các giá trị chữ hay gặp của từng cột, và danh mục của app."""
    ra = []
    for ten, df in _sheet_tho(ten_file, du_lieu).items():
        if df is None or df.dropna(how="all").empty:
            continue
        df = df.iloc[:, :COT_TOI_DA]

        def dong(idx, df=df):
            return [[int(i) + 1, [_o_chu(v) for v in df.iloc[i].tolist()]] for i in idx]
        hay_gap = {}
        for j in range(df.shape[1]):
            chu = [s for s in (_o_chu(v) for v in df.iloc[:, j].tolist()) if s and _doc_so_ban(s, ",") is None]
            if chu:
                hay_gap[_chu_cot(j)] = pd.Series(chu).value_counts().index[:40].tolist()
        ra.append({"sheet": ten, "so_dong": int(len(df)), "so_cot": int(df.shape[1]), "dong_dau": dong(range(min(MAU_TOI_DA, len(df)))),
                   "dong_cuoi": dong(range(max(MAU_TOI_DA, len(df) - 3), len(df))), "gia_tri_chu_hay_gap": hay_gap})
    if not ra:
        raise dv.LoiNhap("File trống.")
    return {"file": str(ten_file)[:80], "sheet": ra,
            "app_da_co": {"mat_hang": [m["ten"] for m in pv.tim("mat_hang")][:300], "chu_hang": [c["ten"] for c in pv.tim("chu_hang")],
                          "ncc": [n["ten"] for n in pv.tim("nha_cung_cap")]}}


def _so_cot(chu):
    """'A' → 0, 'AB' → 27. Sai → None."""
    chu = str(chu or "").strip().upper()
    if not chu.isalpha() or len(chu) > 2:
        return None
    n = 0
    for c in chu:
        n = n * 26 + ord(c) - 64
    return n - 1


def _doc_so_ban(s, dau_tp):
    """Số từ ô chữ: '12 gói' → 12, '1.200' → 1200 (dấu chấm phân nghìn), '12,5' → 12.5. Ô chỉ có chữ (tên hàng) → None."""
    t = str(s).strip()
    m = re.search(r"-?\d[\d.,\s]*", t)
    if not m or re.search(r"[^\W\d_]", t[:m.start()]):            # có chữ đứng trước con số: là tên, không phải số lượng
        return None
    t = m.group().replace(" ", "").rstrip(".,")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", t) or re.fullmatch(r"-?\d{1,3}(,\d{3}){2,}", t):
        return float(re.sub(r"[.,]", "", t))                         # 1.200 · 1.200.000 · 1,200,000: dấu phân nghìn
    nghin, tp = (".", ",") if dau_tp == "," else (",", ".")
    if tp not in t and nghin in t and not re.fullmatch(r"-?\d{1,3}(%s\d{3})+" % re.escape(nghin), t):
        nghin, tp = tp, nghin                                    # '12.5' khi chọn dấu phẩy: chấm này là thập phân, không phải nghìn
    try:
        return float(t.replace(nghin, "").replace(tp, "."))
    except ValueError:
        return None


def _doc_ngay_ban(v, kieu):
    """(ngày, có phải đổi cách viết không). Không đọc được → (None, False)."""
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(v).normalize(), False
    if _la_so(v) and 20000 < float(v) < 80000:
        return (pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(v))).normalize(), True          # số ngày kiểu Excel
    s = str(v).strip()
    try:
        nam_truoc = kieu == "ymd" or re.match(r"\d{4}[-/.]", s)
        t = pd.to_datetime(s, yearfirst=True) if nam_truoc else pd.to_datetime(s, dayfirst=kieu != "mdy")
    except (ValueError, TypeError, OverflowError):
        return None, False
    if pd.isna(t):
        return None, False
    chuan = re.fullmatch(r"\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2}", s)
    return pd.Timestamp(t).normalize(), not chuan


def _bang_khoa(loai):
    """Tên cột (đã bỏ dấu, gộp chữ) → khoá của mẫu, gồm cả các tên khác được chấp nhận."""
    ra = {}
    for k, nhan, khac, _ in COT[loai]:
        for t in {khoa(nhan), khoa(k)} | khac:
            ra[t] = k
    return ra


def _doc_cot(cot_ai, loai, df, dong_tieu_de):
    """{khoá: chỉ số cột} từ phần "cot" của AI. Thử thật cho thấy AI có lúc trả ngược ({"B": "Ngày"}) hoặc dùng tên cột trong file
    làm giá trị; cả ba cách đều được hiểu. Cột không ứng với khoá nào của mẫu (STT, Ghi chú…) thì bỏ."""
    bang = _bang_khoa(loai)
    tieu_de = {}
    if dong_tieu_de and dong_tieu_de <= len(df):
        for j, v in enumerate(df.iloc[dong_tieu_de - 1].tolist()):
            if not _rong(v):
                tieu_de[khoa(v)] = j
    ra = {}
    for a, b in (cot_ai or {}).items():
        if not b:
            continue
        a_j, b_j = _so_cot(a), _so_cot(b)
        if a in {k for k, *_ in COT[loai]} and b_j is not None:          # {"ngay": "B"}
            k, j = a, b_j
        elif a_j is not None and bang.get(khoa(b)):                     # {"B": "Ngày"}
            k, j = bang[khoa(b)], a_j
        elif a in {k for k, *_ in COT[loai]} and khoa(b) in tieu_de:   # {"ngay": "Ngày bán"} (tên cột trong file)
            k, j = a, tieu_de[khoa(b)]
        else:
            continue
        if j < df.shape[1] and k not in ra:
            ra[k] = j
    return ra


def _tim_ten(co, den):
    """Tên đích AI đưa: trùng hẳn, hoặc là phần đầu / phần chứa của đúng MỘT tên đã có ('Sạp cô Lan' → 'Sạp cô Lan (chủ kho)')."""
    k = _ten(den)
    if k in co:
        return co[k]
    gan = [v for t, v in co.items() if k and (t.startswith(k) or k in t)]
    return gan[0] if len(gan) == 1 else None


def kiem_ke_hoach(ke_hoach, sheets, pv):
    """Chỉ giữ phần hợp lệ của kế hoạch AI trả về; ghi chú những gì bị bỏ. Trả về (kế hoạch sạch, các ghi chú)."""
    ke_hoach = ke_hoach if isinstance(ke_hoach, dict) else {}
    bo, sach = [], {"bang": [], "dinh_dang_ngay": "dmy", "dau_thap_phan": ",", "doi_ten": {"mat_hang": {}, "chu_hang": {}, "ncc": {}},
                    "ghi_chu": str(ke_hoach.get("ghi_chu") or "")[:600]}
    if ke_hoach.get("dinh_dang_ngay") in ("dmy", "mdy", "ymd"):
        sach["dinh_dang_ngay"] = ke_hoach["dinh_dang_ngay"]
    if ke_hoach.get("dau_thap_phan") in (",", "."):
        sach["dau_thap_phan"] = ke_hoach["dau_thap_phan"]
    co = {"mat_hang": {_ten(m["ten"]): m["ten"] for m in pv.tim("mat_hang")}, "chu_hang": {_ten(c["ten"]): c["ten"] for c in pv.tim("chu_hang")},
          "ncc": {_ten(n["ten"]): n["ten"] for n in pv.tim("nha_cung_cap")}}
    for b in ke_hoach.get("bang") or []:
        if not isinstance(b, dict) or b.get("sheet") not in sheets or b.get("loai") not in LOAI_BANG or sheets[b["sheet"]] is None:
            bo.append(f"Bỏ một bảng AI đề xuất vì không có sheet '{(b or {}).get('sheet')}' hoặc loại bảng không hợp lệ.")
            continue
        df = sheets[b["sheet"]]
        try:
            dtd = max(0, min(int(b.get("dong_tieu_de") or 1), len(df)))
        except (TypeError, ValueError):
            dtd = 1
        cot = _doc_cot(b.get("cot"), b["loai"], df, dtd)
        rong = b["loai"] == "doanh_so" and b.get("dang") == "rong"
        if rong:                                                         # dạng rộng: cột mặt hàng không phải cột của mẫu
            cot = {k: j for k, j in cot.items() if k == "ngay"}
        cot_mh = [j for j in (_so_cot(x) for x in b.get("cot_mat_hang") or []) if j is not None and j < df.shape[1] and j not in cot.values()] if rong else []
        can = {"doanh_so": ["ngay"] + ([] if rong else ["mat_hang", "so_luong"]), "mat_hang": ["ten"], "ton_kho": ["mat_hang", "so_luong"]}[b["loai"]]
        for k in ("chu_hang", "ncc"):                                    # cột TÊN: xem giá trị thật có đúng là tên trong app không
            if cot.get(k) is None:
                continue
            gt = [t for t in (str(v).strip() for v in df.iloc[dtd:, cot[k]].tolist()[:200]) if t and t.lower() != "nan"]
            if gt and sum(1 for t in gt if _tim_ten(co[k], t)) * 2 < len(gt):
                bo.append(f"Sheet '{b['sheet']}': bỏ cột AI hiểu là {TEN_NHOM_TEN[k]} (vd. '{gt[0][:30]}') vì phần lớn giá trị "
                          f"không phải {TEN_NHOM_TEN[k]} nào trong app.")
                cot.pop(k)                                               # mặt hàng đã cho biết chủ sạp rồi, bỏ cột này vẫn nhập được
        thieu = [k for k in can if k not in cot] + (["các cột mặt hàng"] if rong and not cot_mh else [])
        if thieu:
            bo.append(f"Sheet '{b['sheet']}': AI chưa chỉ ra cột {', '.join(thieu)} nên bỏ qua sheet này.")
            continue
        xuong = []
        for x in b.get("dien_xuong") or []:                              # nhận cả khoá ("ngay") lẫn chữ cái cột ("B")
            k = x if x in cot else next((k for k, j in cot.items() if j == _so_cot(x)), None)
            if k and k not in xuong:
                xuong.append(k)
        sach["bang"].append({"sheet": b["sheet"], "loai": b["loai"], "dang": "rong" if rong else "dai", "dong_tieu_de": dtd, "cot": cot,
                             "cot_mat_hang": cot_mh, "dien_xuong": xuong,
                             "bo_dong_chua": [str(x)[:30] for x in (b.get("bo_dong_chua") or []) if str(x).strip()][:10]})
    for loai, ghep in (ke_hoach.get("doi_ten") or {}).items():
        if loai not in co or not isinstance(ghep, dict):
            continue
        for tu, den in list(ghep.items())[:300]:
            dich = _tim_ten(co[loai], den)
            if dich and _ten(tu) != _ten(dich):
                sach["doi_ten"][loai][str(tu).strip()] = dich
            elif not dich:
                bo.append(f"Không ghép '{tu}' → '{den}' vì '{den}' chưa có trong app.")
    return sach, bo


def ap_ke_hoach(pv, ten_file, du_lieu, ke_hoach, bo_qua=()):
    """Làm theo kế hoạch: đọc file gốc, đổi về đúng mẫu, ghi từng chỗ đổi. Trả về (file mẫu mới dạng bytes, các chỗ đổi, ghi chú,
    bảng tra (sheet mẫu, dòng mới) → vị trí trong file gốc, kế hoạch đã kiểm). bo_qua: id các chỗ đổi người dùng không đồng ý."""
    from openpyxl import Workbook
    sheets = _sheet_tho(ten_file, du_lieu)
    kh, ghi_chu = kiem_ke_hoach(ke_hoach, sheets, pv)
    bo_qua = set(bo_qua or ())
    doi, dem_ten, ra = [], {}, {loai: [] for loai in LOAI_BANG}
    dtp, kieu_ngay = kh["dau_thap_phan"], kh["dinh_dang_ngay"]
    dau = {}                                   # ô của dòng đang làm mà code đã đổi: {khoá: {cu, moi, ly_do, ten_loai}} (bảng sửa trực tiếp tô vàng)

    def them(loai_doi, id_, o_dau, cu, moi, ly_do, bo_duoc=False, khoa_o=None):
        doi.append({"id": id_, "loai": loai_doi, "ten_loai": TEN_LOAI_DOI[loai_doi], "o_dau": o_dau, "cu": cu, "moi": moi, "ly_do": ly_do,
                    "bo_duoc": bo_duoc, "dong_y": id_ not in bo_qua})
        if khoa_o and id_ not in bo_qua:
            dau[khoa_o] = {"cu": cu, "moi": moi, "ly_do": ly_do, "ten_loai": TEN_LOAI_DOI[loai_doi]}

    def ten_moi(loai_ten, v, o_dau, khoa_o=None):
        s = "" if _rong(v) else str(v).strip()
        dich = kh["doi_ten"][loai_ten].get(s)
        if dich:
            k = f"ten:{loai_ten}:{s}"
            dem_ten.setdefault(k, [loai_ten, s, dich, []])[3].append(o_dau)
            if k not in bo_qua:
                if khoa_o:
                    dau[khoa_o] = {"cu": s, "moi": dich, "ly_do": f"cùng một {TEN_NHOM_TEN[loai_ten]} đã có trong app", "ten_loai": TEN_LOAI_DOI["doi_ten"]}
                return dich
        return s

    def so(v, o_dau, id_, khoa_o=None):
        if _la_so(v):
            return float(v)
        x = _doc_so_ban(v, dtp)
        if x is None:
            return v                                               # để bước xem trước báo lỗi đúng chỗ
        try:
            da_la_so = float(str(v).strip()) == x                  # ô chữ "1250000": đã là con số, không phải chỗ đổi
        except ValueError:
            da_la_so = False
        if not da_la_so:
            them("doi_so", id_, o_dau, _o_chu(v), x, "bỏ chữ / dấu phân cách, giữ con số", khoa_o=khoa_o)
        return x

    for b in kh["bang"]:
        df, ten_sh, loai, cot = sheets[b["sheet"]], b["sheet"], b["loai"], b["cot"]
        truoc = {}
        tieu_de = df.iloc[b["dong_tieu_de"] - 1].tolist() if b["dong_tieu_de"] else [None] * df.shape[1]
        for i in range(b["dong_tieu_de"], len(df)):
            so_dong, hang = i + 1, df.iloc[i].tolist()
            dau = {}
            gt = {k: hang[j] for k, j in cot.items()}
            o_mh = {j: hang[j] for j in b["cot_mat_hang"]}
            if all(_rong(v) for v in list(gt.values()) + list(o_mh.values())):
                continue
            chu_dong = " ".join(_o_chu(v) for v in hang if not _rong(v))
            khop = next((t for t in b["bo_dong_chua"] if khoa(t) and khoa(t) in khoa(chu_dong)), None)
            if khop:
                id_ = f"bo:{ten_sh}:{so_dong}"
                them("bo_dong", id_, f"{ten_sh} · dòng {so_dong}", chu_dong[:80], "(bỏ dòng)", f"dòng có chữ '{khop}'", True)
                if id_ not in bo_qua:
                    continue

            def vt(k, so_dong=so_dong, ten_sh=ten_sh, cot=cot):
                return f"{ten_sh} · dòng {so_dong} · cột {_chu_cot(cot[k])}"
            for k in b["dien_xuong"]:
                if _rong(gt.get(k)) and not _rong(truoc.get(k)):
                    them("dien_xuong", f"dx:{ten_sh}:{so_dong}:{k}", vt(k), "trống", _o_chu(truoc[k]), "ô gộp hoặc để trống: lấy giá trị của dòng trên",
                         khoa_o=k)
                    gt[k] = truoc[k]
                elif not _rong(gt.get(k)):
                    truoc[k] = gt[k]
            sach = {}
            for k, v in gt.items():
                if _rong(v):
                    continue
                if k in KHOA_NGAY:
                    ng, da_doi = _doc_ngay_ban(v, kieu_ngay)
                    if ng is not None and da_doi:
                        them("doi_ngay", f"ng:{ten_sh}:{so_dong}:{k}", vt(k), _o_chu(v), ng.strftime("%d/%m/%Y"), "đọc theo cách viết ngày của file",
                             khoa_o=k)
                    sach[k] = v if ng is None else ng
                elif k in KHOA_SO:
                    sach[k] = so(v, vt(k), f"so:{ten_sh}:{so_dong}:{k}", k)
                elif k in KHOA_TEN:
                    sach[k] = ten_moi(KHOA_TEN[k], v, vt(k), k)
                elif k == "ma_vach":
                    sach[k] = dv.chuan_ma_vach(v)
                else:
                    sach[k] = v
            if b["dang"] == "rong":
                dau_chung = dau
                for j, v in o_mh.items():
                    if _rong(v):
                        continue
                    dau = dict(dau_chung)                          # mỗi ô của bảng ngang thành một dòng riêng, có dấu riêng
                    o_dau = f"{ten_sh} · dòng {so_dong} · cột {_chu_cot(j)}"
                    mh = ten_moi("mat_hang", tieu_de[j], f"{ten_sh} · dòng {b['dong_tieu_de']} · cột {_chu_cot(j)}", "mat_hang")
                    ra["doanh_so"].append((dict(sach, mat_hang=mh, so_luong=so(v, o_dau, f"so:{ten_sh}:{so_dong}:{j}", "so_luong")), o_dau, dau))
            else:
                ra[loai].append((sach, f"{ten_sh} · dòng {so_dong}", dau))
            if sum(len(x) for x in ra.values()) > SO_DONG_TOI_DA:
                raise dv.LoiNhap(f"File có quá {SO_DONG_TOI_DA} dòng dữ liệu. Hãy chia nhỏ file.")
    for k, (loai_ten, tu, den, cac) in dem_ten.items():
        cot_cua = sorted({c.rsplit(" · dòng", 1)[0] + " · cột " + c.rsplit("cột ", 1)[-1] for c in cac})
        them("doi_ten", k, f"{', '.join(cot_cua)} · {len(cac)} ô", tu, den, f"cùng một {TEN_NHOM_TEN[loai_ten]} đã có trong app", True)

    wb, tra_vt = Workbook(), {}
    wb.remove(wb.active)
    for loai in LOAI_BANG:
        ws = wb.create_sheet(TEN_SHEET[loai])
        ws.append([nhan for _, nhan, *_ in COT[loai]])
        for n, (sach, nguon, _) in enumerate(ra[loai], 2):
            ws.append([sach.get(k).to_pydatetime() if isinstance(sach.get(k), pd.Timestamp) else sach.get(k) for k, *_ in COT[loai]])
            _o_cong_thuc_la_chu(ws)
            tra_vt[(TEN_SHEET[loai], n)] = nguon
    f = io.BytesIO()
    wb.save(f)
    if not kh["bang"]:
        ghi_chu.append("AI không nhận ra bảng dữ liệu nào trong file.")
    elif not any(ra.values()):
        ghi_chu.append("Không lấy được dòng dữ liệu nào theo kế hoạch này.")
    bang = {loai: [{"id": f"{loai}:{n}", "nguon": nguon, "o": {k: _gia_tri_bang(sach.get(k)) for k, *_ in COT[loai]}, "ai": d}
                   for n, (sach, nguon, d) in enumerate(ra[loai])] for loai in LOAI_BANG}
    return f.getvalue(), doi, ghi_chu, tra_vt, kh, bang


def xem_ke_hoach(pv, ten_file, du_lieu, ke_hoach, hn, bo_qua=(), kiem_them=None):
    """Bản xem trước của file sau khi sắp xếp: các chỗ đổi + bản xem trước như file mẫu (lỗi chỉ về vị trí trong file gốc).
    Trả về (kết quả, file mẫu mới dạng bytes). Kế hoạch trả về đúng như nhận vào để giao diện gửi lại khi người dùng bỏ chọn."""
    tep, doi, ghi_chu, tra_vt, kh, bang = ap_ke_hoach(pv, ten_file, du_lieu, ke_hoach, bo_qua)
    xem = xem_truoc(pv, "file_da_sap_xep.xlsx", tep, hn, kiem_them=kiem_them)
    _gan_o_loi(xem, bang)
    dem = {}
    for d in doi:
        dem[d["ten_loai"]] = dem.get(d["ten_loai"], 0) + 1
    return {"ke_hoach": ke_hoach, "ghi_chu_ai": kh["ghi_chu"], "ghi_chu": ghi_chu, "thay_doi": doi[:400], "so_thay_doi": len(doi),
            "dem_thay_doi": dem, "xem": xem, "bang": bang, "cot_bang": cot_bang(), "danh_sach": danh_sach_ten(pv)}, tep


# ----------------------------------------------------------------------------- bảng sửa trực tiếp (V1.3)
# Sau khi AI sắp xếp, người dùng sửa thẳng trên bảng theo mẫu (ba bảng Doanh số / Mặt hàng / Tồn kho). Từ lúc đó BẢNG là bản chính:
# máy chủ dựng lại file mẫu từ bảng rồi kiểm bằng đúng xem_truoc / nhap như file người dùng tự điền, nên không có đường tắt nào
# bỏ qua bước kiểm. Mỗi dòng giữ "nguon" (vị trí trong file gốc) để đối chiếu; "ai" là các ô code đã đổi theo kế hoạch của AI.
SO_BANG = KHOA_SO | {"ul_it", "ul_thuong", "ul_nhieu"}
KIEU_O = {**{k: "so" for k in SO_BANG}, **{k: "ngay" for k in KHOA_NGAY}, "chu_hang": "chu_hang", "ncc": "ncc", "mat_hang": "mat_hang"}
KY_TU_O_TOI_DA = 200


def cot_bang():
    """Cột của từng bảng cho giao diện: khoá, tiêu đề như file mẫu, kiểu ô (số, ngày, chọn tên…)."""
    return {loai: [{"khoa": k, "nhan": nhan, "kieu": KIEU_O.get(k, "chu")} for k, nhan, *_ in COT[loai]] for loai in LOAI_BANG}


def danh_sach_ten(pv):
    """Tên đã có trong app, làm gợi ý cho các ô Chủ hàng / Nhà cung cấp / Mặt hàng."""
    return {"chu_hang": sorted(c["ten"] for c in pv.tim("chu_hang")), "ncc": sorted(n["ten"] for n in pv.tim("nha_cung_cap")),
            "mat_hang": sorted(m["ten"] for m in pv.tim("mat_hang"))}


def _gia_tri_bang(v):
    """Giá trị một ô của file đã sắp xếp → giá trị JSON hiện trong bảng (ngày viết dd/mm/yyyy)."""
    if _rong(v):
        return None
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(v).strftime("%d/%m/%Y")
    if _la_so(v):
        x = float(v)
        return int(x) if x.is_integer() and abs(x) < 1e15 else x
    return str(v).strip()


def _o_cong_thuc_la_chu(ws):
    """Ô chữ bắt đầu bằng '=' của dòng vừa ghi: giữ là chữ, không để Excel hiểu thành công thức."""
    for c in ws[ws.max_row]:
        if isinstance(c.value, str) and c.value.startswith("="):
            c.data_type = "s"


def _o_bang(k, v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        if not np.isfinite(v):
            raise dv.LoiNhap("Bảng có ô số không hợp lệ.")
        return v
    if not isinstance(v, str):
        raise dv.LoiNhap("Bảng dữ liệu không đúng dạng. Hãy bấm lại 'Nhờ AI sắp xếp file'.")
    s = v.strip()[:KY_TU_O_TOI_DA]
    if not s:
        return None
    if k in SO_BANG:
        x = _doc_so_ban(s, ",")                                    # người dùng gõ theo kiểu Việt: 1.200 = một nghìn hai trăm, 6,5 = sáu rưỡi
        return s if x is None else x
    return s


def tep_tu_bang(bang):
    """Bảng người dùng gửi lên → file mẫu .xlsx. Trả về (bytes, {loại: [id dòng theo thứ tự]}). Chỉ nhận đúng các cột của mẫu."""
    from openpyxl import Workbook
    if not isinstance(bang, dict):
        raise dv.LoiNhap("Thiếu bảng dữ liệu. Hãy bấm lại 'Nhờ AI sắp xếp file'.")
    wb, ids, tong = Workbook(), {}, 0
    wb.remove(wb.active)
    for loai in LOAI_BANG:
        ds = bang.get(loai) or []
        if not isinstance(ds, list):
            raise dv.LoiNhap("Bảng dữ liệu không đúng dạng. Hãy bấm lại 'Nhờ AI sắp xếp file'.")
        tong += len(ds)
        if tong > SO_DONG_TOI_DA:
            raise dv.LoiNhap(f"Bảng có quá {SO_DONG_TOI_DA} dòng. Hãy chia nhỏ file.")
        ws, ids[loai] = wb.create_sheet(TEN_SHEET[loai]), []
        ws.append([nhan for _, nhan, *_ in COT[loai]])
        for d in ds:
            if not isinstance(d, dict) or not isinstance(d.get("o"), dict):
                raise dv.LoiNhap("Bảng dữ liệu không đúng dạng. Hãy bấm lại 'Nhờ AI sắp xếp file'.")
            hang = [_o_bang(k, d["o"].get(k)) for k, *_ in COT[loai]]
            if all(v is None for v in hang):
                continue                                           # dòng trống: bỏ, để số dòng của file khớp danh sách id
            ws.append(hang)
            _o_cong_thuc_la_chu(ws)
            ids[loai].append({"id": str(d.get("id") or "")[:40], "nguon": str(d.get("nguon") or "")[:120]})
    f = io.BytesIO()
    wb.save(f)
    return f.getvalue(), ids


def _gan_o_loi(xem, bang):
    """Lỗi của file dựng từ bảng (sheet mẫu · dòng · cột chữ cái) → ô trong bảng: thêm id dòng, khoá cột, vị trí trong file gốc."""
    loai_cua = {TEN_SHEET[loai]: loai for loai in LOAI_BANG}
    for x in xem["loi"]:
        loai = loai_cua.get(x.get("sheet"))
        if not loai or not isinstance(x.get("dong"), int):
            continue
        ds, i = bang.get(loai) or [], x["dong"] - 2
        if not 0 <= i < len(ds):
            continue
        x["id"], x["bang"] = ds[i]["id"], loai
        if ds[i].get("nguon"):
            x["nguon"] = ds[i]["nguon"]
        j = _so_cot(x.get("cot"))
        if j is not None and j < len(COT[loai]):
            x["khoa"] = COT[loai][j][0]
    def vi_tri(m):                                                 # cảnh báo theo dòng: chỉ về file gốc, không về file dựng lại
        loai = {"Tồn kho": "ton_kho", "Mặt hàng": "mat_hang"}[m.group(2)]
        ds, i = bang.get(loai) or [], int(m.group(1)) - 2
        return f"{ds[i].get('nguon') or 'Dòng thêm tay'} ({m.group(2)}){m.group(3)}:" if 0 <= i < len(ds) else m.group(0)
    xem["canh_bao"] = [re.sub(r"^Dòng (\d+) sheet (Tồn kho|Mặt hàng)( \(cột [A-Z]+\))?:", vi_tri, c) for c in xem["canh_bao"]]


def kiem_bang(pv, bang, hn, kiem_them=None):
    """Bản xem trước của bảng người dùng đã sửa. KHÔNG ghi gì."""
    tep, ids = tep_tu_bang(bang)
    xem = xem_truoc(pv, "file_da_sap_xep.xlsx", tep, hn, kiem_them=kiem_them)
    _gan_o_loi(xem, ids)
    return xem


def _chuan_o(v):
    s = "" if v is None else str(v).strip()
    try:
        return f"{float(s.replace(',', '.')):g}" if s else ""
    except ValueError:
        return s


def so_sanh_bang(goc, moi):
    """Những gì người dùng sửa tay so với bảng code dựng theo kế hoạch AI (để ghi nhật ký): ô sửa, số dòng bỏ, số dòng thêm."""
    sua, bo, them = [], 0, 0
    for loai in LOAI_BANG:
        cu, nhan, con = {d["id"]: d for d in goc.get(loai, [])}, {k: n for k, n, *_ in COT[loai]}, set()
        for d in (moi.get(loai) or []) if isinstance(moi, dict) else []:
            c = cu.get(str(d.get("id") or "")) if isinstance(d, dict) else None
            if not c:
                them += 1
                continue
            con.add(c["id"])
            o = d.get("o") if isinstance(d.get("o"), dict) else {}
            for k in nhan:
                if _chuan_o(c["o"].get(k)) != _chuan_o(o.get(k)):
                    sua.append({"o_dau": f"{c['nguon']} · {nhan[k].rstrip(' *')}", "cu": c["o"].get(k), "moi": o.get(k)})
        bo += len(set(cu) - con)
    return {"sua": sua, "so_o_sua": len(sua), "so_dong_bo": bo, "so_dong_them": them}
