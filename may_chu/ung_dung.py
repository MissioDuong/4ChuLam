# -*- coding: utf-8 -*-
"""
MÁY CHỦ Bánh Kẹo Chợ (FastAPI): điểm vào của ứng dụng web.

    python -m uvicorn may_chu.ung_dung:app --port 8600        (chạy trong thư mục aie_project)

File này CHỈ khai báo đường dẫn API, kiểm tra vai trò + gói dịch vụ rồi gọi tầng dịch vụ; không chứa công thức.
Mỗi yêu cầu: token → tài khoản (xac_thuc) → PhamVi(ma_kho của tài khoản) → dich_vu / goi_dich_vu / cong_cu_ai → JSON.

Nhóm đường dẫn:
  /api/dang-nhap, /api/dang-ky, /api/dang-ky-chu-hang, /api/demo, /api/toi   tài khoản (người quản lý kho, chủ hàng)
  /api/quan-tri/dang-nhap                                   đăng nhập admin (cổng riêng)
  /api/goi, /api/lien-he                                    bảng giá, liên hệ gói Doanh nghiệp (công khai)
  /api/goi-cua-toi/...                                      mua / gia hạn gói      (người quản lý kho)
  /api/tong-quan, /api/mat-hang/{ma}/chi-tiet               xem (quản lý kho: cả kho; chủ hàng: chỉ hàng của mình)
  /api/mat-hang, /api/nha-cung-cap, /api/chu-hang, /api/ma-moi   danh mục, mã mời chủ hàng  (người quản lý kho)
  /api/so-ban, /api/nhap-file/..., /api/lo-hang          nhập liệu              (người quản lý kho)
  /api/nhap-file/mau, /api/nhap-file/xem-truoc, /api/nhap-file/nhap   file Excel mẫu, xem trước rồi mới nhập (người quản lý kho)
  /api/nhap-file/ai-sap-xep, /api/nhap-file/ke-hoach[/tai|/nhap]    AI sắp xếp file lộn xộn về mẫu: liệt kê từng chỗ đổi, người dùng
                                                            bỏ chọn được, tải file đã sắp xếp hoặc bấm nhập (gói có AI)
  /api/nhap-file/bang/kiem, /bang/tai, /bang/nhap            bảng sửa trực tiếp sau khi AI sắp xếp: kiểm lại, tải về, nhập
  /api/don-hang...                                          đơn hàng               (người quản lý kho, gói Nâng cao)
  /api/don-hang/gui-duyet, /api/don-hang/{mã}/ghi-thay       gửi chủ sạp duyệt dòng hàng của họ; kho ghi thay khi đã hỏi qua điện thoại
  /api/de-xuat-dat, /api/de-xuat-dat/tra-loi                 chủ sạp xem và trả lời đề xuất nhập hàng của mình (Đồng ý / Sửa số / Không đặt)
  /api/ban-tin, /api/ai/...                                 bản tin + trợ lý AI    (người quản lý kho)
  /api/ma-vach/{mã}                                         tra mặt hàng theo mã vạch (quản lý kho: cả kho; chủ hàng: hàng của mình)
  /api/quan-tri/tong-quan                                   thu nhập bán dịch vụ, gia hạn, lượt AI (admin)
  /api/quan-tri/du-lieu                                     dữ liệu từng kho và từng chủ hàng để lọc / sắp xếp (admin, chỉ đếm)
  /api/quan-tri/tai-khoan                                   tài khoản bên mua, phê duyệt / từ chối / khoá (admin)
  /api/quan-tri/kiem-tra                                    kiểm tra cuối ngày: điểm bất thường + báo cáo doanh số (admin)
  /api/quan-tri/thong-bao                                   admin gửi thông báo cho mọi kho hoặc một kho
  /api/thong-bao, /api/lich-su                              chuông thông báo riêng từng vai trò; nhật ký giao dịch theo quyền (ai, làm gì, lúc nào)
  /api/yeu-cau-chu-hang                                     chủ sạp gửi yêu cầu cho kho (cần nhập thêm, số tồn sai, việc khác)
  /api/quan-tri/hoat-dong                                   admin: toàn bộ luồng việc của mọi kho, tô màu theo nguồn
  /api/quan-tri/...                                         khách, thanh toán, liên hệ, trợ lý AI (admin)
  /api/ncc/{liên kết}                                       cổng nhà cung cấp      (không cần tài khoản)

Quyền theo gói (goi_dich_vu): gói hết hạn → mọi thao tác GHI của người quản lý kho bị chặn (trừ mua gói, đổi mật khẩu);
tính năng không có trong gói → 403 kèm {"loi", "can_nang_cap": true}.
"""
import base64
import contextlib
import contextvars
import logging
import os
import threading
import time

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from tinh_toan import nganh
from tro_ly_ai import giai_thich as gt
from tro_ly_ai import ket_noi
from tro_ly_ai import sap_xep_file as sxf
from tro_ly_ai import tro_ly_web as tlw

from . import cong_cu_ai as cc
from . import dich_vu as dv
from . import du_lieu_mau, xac_thuc
from . import goi_dich_vu as gdv
from . import kiem_tra as kt
from . import nhap_file as nf
from . import nhat_ky as nk
from . import phe_duyet
from . import thong_bao as tbao
from .kho_du_lieu import PhamVi, mo_kho

_TU_AI = contextvars.ContextVar("tu_ai", default=False)

THU_MUC_WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")


def _ban_giao_dien():
    """Mã phiên bản giao diện = dấu vân tay thời điểm sửa các file trong web/. Tab mở từ trước khi cập nhật thấy mã khác thì báo tải lại."""
    import hashlib
    h = hashlib.sha1()
    for goc, _, tep in sorted(os.walk(THU_MUC_WEB)):
        for t in sorted(tep):
            duong = os.path.join(goc, t)
            h.update(f"{os.path.relpath(duong, THU_MUC_WEB)}:{os.path.getmtime(duong)}".encode())
    return h.hexdigest()[:12]


BAN_GIAO_DIEN = _ban_giao_dien()

def _toi_gio_kiem_tra():
    """Đã tới giờ kiểm tra cuối ngày chưa, theo giờ Việt Nam (máy chủ có thể đặt ở múi giờ khác)."""
    return dv.bay_gio().hour >= int(os.environ.get("SMARTSTOCK_GIO_KIEM_TRA", "21"))


def _kiem_tra_tu_dong():
    """Mỗi 10 phút xem đã tới giờ kiểm tra cuối ngày (SMARTSTOCK_GIO_KIEM_TRA, mặc định 21h) mà hôm nay chưa chạy thì chạy.
    Tắt bằng SMARTSTOCK_KIEM_TRA_TU_DONG=0. Chỉ chạy khi máy chủ khởi động bình thường (test không khởi động luồng này)."""
    while True:
        time.sleep(600)
        try:
            if os.environ.get("SMARTSTOCK_KIEM_TRA_TU_DONG", "1") == "0":
                continue
            hn = dv.hom_nay()
            if _toi_gio_kiem_tra() and \
                    not kho().tim_mot("kiem_tra", ngay=dv.chuoi_ngay(hn)):
                kt.chay(kho(), hn, tlw.viet_lai)
        except Exception:                                    # noqa: BLE001  (lỗi một lần không được làm chết luồng)
            logging.exception("Kiểm tra cuối ngày tự động bị lỗi")


@contextlib.asynccontextmanager
async def _vong_doi(_app):
    threading.Thread(target=_kiem_tra_tu_dong, daemon=True, name="kiem-tra-cuoi-ngay").start()
    yield


app = FastAPI(title="Bánh Kẹo Chợ", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=_vong_doi)
_kho = None


@app.middleware("http")
async def _khong_giu_ban_cu(request: Request, call_next):
    """File giao diện (JS, CSS) luôn bắt trình duyệt hỏi lại máy chủ: cập nhật app không bị kẹt bản cũ (màn hình trắng)."""
    _TU_AI.set(request.headers.get("x-smartstock-ai") == "1")              # thao tác bấm từ thẻ đề xuất của trợ lý AI
    r = await call_next(request)
    if not request.url.path.startswith("/api/"):
        r.headers["Cache-Control"] = "no-cache"
    else:
        r.headers["X-SmartStock-Ban"] = BAN_GIAO_DIEN
    return r


def kho():
    """Kho dữ liệu dùng chung; lần đầu mở thì nạp dữ liệu mẫu nếu còn trống."""
    global _kho
    if _kho is None:
        _kho = mo_kho()
        du_lieu_mau.nap_neu_trong(_kho)
    return _kho


@app.exception_handler(gdv.LoiGoi)
async def _loi_goi(_: Request, e: gdv.LoiGoi):
    return JSONResponse({"loi": str(e), "can_nang_cap": True}, status_code=403)


@app.exception_handler(dv.LoiNhap)
async def _loi_nhap(_: Request, e: dv.LoiNhap):
    """400 {loi, truong?}: truong là ô bị sai để giao diện tô đỏ đúng ô. Chỉ còn cảnh báo (CanXacNhan): thêm can_xac_nhan + canh_bao,
    giao diện hỏi "Vẫn lưu" rồi gửi lại kèm xac_nhan_canh_bao."""
    d = {"loi": str(e)}
    if getattr(e, "truong", None):
        d["truong"] = e.truong
    if isinstance(e, dv.CanXacNhan):
        d.update(can_xac_nhan=True, canh_bao=e.canh_bao)
    return JSONResponse(d, status_code=400)


def _token(authorization):
    return authorization.removeprefix("Bearer ").strip()


def tai_khoan_tho(authorization: str = Header(default="")):
    """Tài khoản đang đăng nhập, CHƯA xét phê duyệt (dùng cho /toi, đổi mật khẩu, thông báo)."""
    tk = xac_thuc.nguoi_dung(kho(), _token(authorization))
    if not tk:
        raise HTTPException(401, "Chưa đăng nhập hoặc phiên đã hết.")
    return tk


def tai_khoan(tk=Depends(tai_khoan_tho)):
    """Tài khoản dùng được app: kho của người quản lý / chủ hàng phải đã được admin duyệt và không bị khoá."""
    if tk["vai_tro"] != "quan_tri":
        chan = phe_duyet.cau_chan(khach_cua(tk))
        if chan:
            raise HTTPException(403, chan)
    return tk


def _nk(tk, hanh_dong, mo_ta, **them):
    """Ghi nhật ký giao dịch cho thao tác của tài khoản đang đăng nhập. Thao tác bấm từ thẻ đề xuất của AI được ghi rõ."""
    if _TU_AI.get():
        duoi = f" · theo đề xuất của trợ lý AI, {tk['ten']} bấm xác nhận"
        mo_ta += duoi
        if them.get("mo_ta_rieng"):
            them["mo_ta_rieng"] = {c: cau + duoi for c, cau in them["mo_ta_rieng"].items()}
    return nk.ghi(kho(), tk.get("ma_kho"), nk.nguoi(tk), hanh_dong, mo_ta, dv.hom_nay(), **them)


def _sl(x, dv_tinh=""):
    return f"{dv._so_gon(x)} {dv_tinh}".strip()


def can(*vai_tro):
    def kiem(tk=Depends(tai_khoan)):
        if tk["vai_tro"] not in vai_tro:
            raise HTTPException(403, "Tài khoản của bạn không có quyền làm việc này.")
        return tk
    return kiem


CHU_KHO, XEM_KHO, QUAN_TRI = can("chu_kho"), can("chu_kho", "chu_hang"), can("quan_tri")


def khach_cua(tk):
    return kho().tim_mot("khach", ma_kho=tk["ma_kho"])


def ghi(tinh_nang=None):
    """Người quản lý kho ghi dữ liệu: gói phải còn hạn; tinh_nang: tính năng phải có trong gói."""
    def kiem(tk=Depends(CHU_KHO)):
        k = khach_cua(tk)
        if tinh_nang:
            gdv.kiem_quyen(k, tinh_nang, dv.hom_nay())
        else:
            gdv.kiem_ghi(k, dv.hom_nay())
        return tk
    return kiem


def dung(tinh_nang):
    """Người quản lý kho dùng một tính năng chỉ đọc (vd. AI): cần có trong gói và gói còn hạn."""
    return ghi(tinh_nang)


def pv(tk):
    return PhamVi(kho(), tk["ma_kho"])


def _chi_cua_toi(tk):
    """Chủ hàng chỉ được thấy hàng của mình; người quản lý kho thấy cả kho."""
    return tk["ma_chu_hang"] if tk["vai_tro"] == "chu_hang" else None


# ------------------------------------------------------------------ tài khoản, đăng nhập
def _thong_tin(tk):
    khach = khach_cua(tk) if tk.get("ma_kho") else None
    ra = {"ma": tk["ma"], "ten": tk["ten"], "vai_tro": tk["vai_tro"], "ten_vai_tro": xac_thuc.TEN_VAI_TRO[tk["vai_tro"]],
          "dinh_danh": tk.get("dinh_danh"), "ma_chu_hang": tk.get("ma_chu_hang"), "hom_nay": dv.chuoi_ngay(dv.hom_nay()),
          "demo": bool(tk.get("demo"))}
    if khach:
        g = nganh.lay(khach.get("nganh"))
        goi = gdv.thong_tin(khach, dv.hom_nay())
        ra["kho"] = {"ma_kho": khach["ma_kho"], "ten": khach["ten"], "ten_goi": goi["ten"], "ngay_het_han": khach["ngay_het_han"],
                     "con_ngay": goi["con_ngay"], "nganh": khach.get("nganh"), "ten_nganh": g["ten"], "nganh_minh_hoa": g["minh_hoa"],
                     "trang_thai_duyet": phe_duyet.trang_thai(khach), "cau_chan": phe_duyet.cau_chan(khach)}
        ra["goi"] = dict(goi, luot_ai=gdv.luot_ai(kho(), khach, dv.hom_nay()),
                         so_chu_hang=len(gdv.chu_hang_dang_gui(PhamVi(kho(), khach["ma_kho"]))))
    return ra


def _vao(tk_token):
    token, tk = tk_token
    return {"token": token, "tai_khoan": _thong_tin(tk)}


@app.get("/api/demo")
def demo():
    """Tài khoản mẫu cho trang đăng nhập user (không có admin), kèm gói và gợi ý thử gì + bảng các gói + ngành để chọn khi đăng ký."""
    hn, ds = dv.hom_nay(), xac_thuc.ds_tai_khoan_demo(kho())
    for t in ds:
        g, duyet, han = gdv.GOI.get(t.pop("ma_goi") or ""), t.pop("trang_thai_duyet"), t.pop("ngay_het_han")
        n = gdv.con_ngay({"ngay_het_han": han}, hn) if g and han else None
        t["goi"] = None if not g else {"ten": g["ten"], "con_ngay": n,
                                         "trang_thai": "cho_duyet" if duyet == "cho_duyet" else "het_han" if n is not None and n < 0 else "con_han"}
        t["thu_gi"] = du_lieu_mau.THU_GI_DEMO.get(t["dinh_danh"], "")
    bang_goi = [{"ten": g["ten"], "gia_thang": g["gia_thang"], "danh_cho": g["danh_cho"], "luot_ai": g["luot_ai"], "token_ai": g.get("token_ai"),
                 "tai_khoan": [t["dinh_danh"] for t in ds if t["goi"] and t["goi"]["ten"] == g["ten"] and t["goi"]["trang_thai"] == "con_han"]}
                for g in gdv.GOI.values()] if ds else []
    return {"tai_khoan": ds, "goi": bang_goi, "mat_khau_demo": du_lieu_mau.MAT_KHAU_DEMO if xac_thuc.che_do_demo() else None,
            "nganh": [{"ma": m, "ten": g["ten"]} for m, g in nganh.GOI.items()], "noi_luu": kho().mo_ta(),
            "ngay_dung_thu": gdv.NGAY_DUNG_THU}


def _dang_nhap(d, cong):
    token, tk = xac_thuc.dang_nhap(kho(), d.get("dinh_danh"), d.get("mat_khau"), cong)
    _nk(tk, "dang_nhap", f"{tk['ten']} đăng nhập")
    return _vao((token, tk))


@app.post("/api/dang-nhap")
def dang_nhap(d: dict = Body(...)):
    return _dang_nhap(d, "user")


@app.post("/api/quan-tri/dang-nhap")
def qt_dang_nhap(d: dict = Body(...)):
    return _dang_nhap(d, "quan_tri")


@app.post("/api/dang-ky")
def dang_ky(d: dict = Body(...)):
    hn = dv.hom_nay()
    tk = kho().tim_mot("tai_khoan", ma=xac_thuc.dang_ky_quan_ly_kho(kho(), d, hn))
    k = khach_cua(tk)
    _nk(tk, "dang_ky", f"{tk['ten']} đăng ký kho {k['ten']} (chờ duyệt)")
    tbao.gui(kho(), "quan_tri", f"Tài khoản mới chờ duyệt: {k['ten']}",
             f"{tk['ten']} · {tk['dinh_danh']} · liên hệ {k.get('sdt_lien_he') or '–'} · địa chỉ {k.get('dia_chi') or '–'} · "
             f"dự kiến {k.get('so_chu_hang_du_kien') if k.get('so_chu_hang_du_kien') is not None else '?'} chủ hàng.",
             "dang_ky", hn, lien_ket="#/tai-khoan-kh")
    return _dang_nhap(d, "user")


@app.get("/api/ma-moi/{ma}/kiem-tra")
def kiem_tra_ma_moi(ma: str):
    m, khach = xac_thuc.xem_ma_moi(kho(), ma, dv.hom_nay())
    return {"ten_kho": khach.get("ten", ""), "ten_chu_hang": m["ten_chu_hang"]}


@app.post("/api/dang-ky-chu-hang")
def dang_ky_chu_hang(d: dict = Body(...)):
    tk = kho().tim_mot("tai_khoan", ma=xac_thuc.dang_ky_chu_hang(kho(), d, dv.hom_nay()))
    ch = kho().tim_mot("chu_hang", ma_kho=tk["ma_kho"], ma=tk["ma_chu_hang"]) or {}
    _nk(tk, "dang_ky_chu_hang", f"{tk['ten']} tạo tài khoản chủ hàng cho {ch.get('ten', '')} bằng mã mời", ma_chu_hang=tk["ma_chu_hang"])
    return _dang_nhap(d, "user")


@app.get("/api/toi")
def toi(tk=Depends(tai_khoan_tho)):
    return _thong_tin(tk)


@app.get("/api/thong-bao")
def thong_bao(tk=Depends(tai_khoan_tho)):
    kq = tbao.cua_toi(kho(), tk)
    if tk["vai_tro"] == "quan_tri":                                     # việc admin cần xử lý, tính tại chỗ
        hn, khach = dv.hom_nay(), kho().tim("khach")
        kq["can_xu_ly"] = {"cho_duyet": sum(phe_duyet.trang_thai(k) == "cho_duyet" for k in khach),
                           "thanh_toan_cho": len(kho().tim("yeu_cau_thanh_toan", trang_thai="cho_xac_nhan")),
                           "sap_het_han": sum(0 <= gdv.con_ngay(k, hn) <= 7 for k in khach),
                           "lien_he": len(kho().tim("lien_he", da_xu_ly=False))}
    return kq


@app.post("/api/thong-bao/da-doc")
def thong_bao_da_doc(d: dict = Body(default={}), tk=Depends(tai_khoan_tho)):
    return {"so": tbao.danh_dau_da_doc(kho(), tk, d.get("ma"))}


@app.get("/api/lich-su")
def lich_su(tu: str | None = None, den: str | None = None, nhom: str | None = None, ma_kho: str | None = None,
            vai_tro: str | None = None, tk=Depends(tai_khoan)):
    return nk.xem(kho(), tk, tu, den, nhom, ma_kho if tk["vai_tro"] == "quan_tri" else None, vai_tro=vai_tro)


LOAI_YEU_CAU = dv.LOAI_YEU_CAU


@app.post("/api/yeu-cau-chu-hang")
def yeu_cau_chu_hang(d: dict = Body(...), tk=Depends(can("chu_hang"))):
    """Chủ sạp báo kho: cần nhập thêm, số tồn sai, việc khác. Ghi nhật ký (màu chủ sạp) và báo chuông của chủ kho."""
    loai = d.get("loai") if d.get("loai") in LOAI_YEU_CAU else "khac"
    noi_dung = str(d.get("noi_dung") or "").strip()[:300]
    mh = None
    if d.get("ma_mat_hang"):
        mh = pv(tk).tim_mot("mat_hang", ma=d.get("ma_mat_hang"))
        if not mh or mh.get("ma_chu_hang") != tk["ma_chu_hang"]:
            raise dv.LoiNhap("Chỉ gửi yêu cầu cho mặt hàng của bạn.")
    sl = dv._so(d.get("so_luong"), "Số lượng", 0, dv.SO_LUONG_TOI_DA, trong=True) if d.get("so_luong") not in (None, "") else None
    if not mh and len(noi_dung) < 3:
        raise dv.LoiNhap("Hãy chọn mặt hàng hoặc ghi rõ nội dung yêu cầu.")
    phan = [LOAI_YEU_CAU[loai]] + ([f"{_sl(sl, mh['don_vi']) + ' ' if sl else ''}{mh['ten']}"] if mh else []) + ([noi_dung] if noi_dung else [])
    mo_ta = ": ".join(phan[:2]) + (f" · {noi_dung}" if mh and noi_dung else "")
    dong_nk = _nk(tk, "yeu_cau_chu_hang", mo_ta, ma_mat_hang=mh["ma"] if mh else None, ten_mat_hang=mh["ten"] if mh else None,
                  ma_chu_hang=tk["ma_chu_hang"], so_luong=sl, chi_tiet={"loai": loai, "noi_dung": noi_dung})
    ma = dv._ma("ych")
    pv(tk).them("yeu_cau_chu_hang", {"ma": ma, "ma_nk": dong_nk["ma"], "ma_chu_hang": tk["ma_chu_hang"], "loai": loai,
                                     "ma_mat_hang": mh["ma"] if mh else None, "ten_mat_hang": mh["ten"] if mh else None, "so_luong": sl,
                                     "noi_dung": noi_dung, "mo_ta": mo_ta, "nguoi_gui": tk["ten"], "luc": dong_nk["luc"], "ngay": dong_nk["ngay"],
                                     "trang_thai": "cho_xu_ly"})
    ch = pv(tk).tim_mot("chu_hang", ma=tk["ma_chu_hang"]) or {}
    tbao.gui(kho(), "kho", f"{ch.get('ten') or tk['ten']}: {LOAI_YEU_CAU[loai].lower()}", mo_ta + ". Bấm để trả lời.", "yeu_cau", dv.hom_nay(),
             ma_kho=tk["ma_kho"], nguoi_gui=tk["ten"], nguon="chu_hang", lien_ket="#/kho")
    return {"ok": True, "ma": ma}


@app.get("/api/yeu-cau")
def ds_yeu_cau(tk=Depends(XEM_KHO)):
    """Yêu cầu của chủ sạp: kho thấy tất cả, chủ sạp thấy của mình (kèm câu trả lời của kho)."""
    return dv.sach(dv.ds_yeu_cau(pv(tk), tk["ma_chu_hang"] if tk["vai_tro"] == "chu_hang" else None))


def _bao_tra_loi(tk, yc, viec):
    ten = yc.get("ten_mat_hang") or yc.get("mo_ta") or ""
    _nk(tk, "xu_ly_yeu_cau", f"{viec}: {ten}" + (f" · {yc['tra_loi']}" if yc.get("tra_loi") else ""), ma_mat_hang=yc.get("ma_mat_hang"),
        ten_mat_hang=yc.get("ten_mat_hang"), ma_chu_hang=yc.get("ma_chu_hang"), chi_tiet={"ma_yeu_cau": yc["ma"], "trang_thai": yc["trang_thai"]})
    tbao.gui_chu_hang(kho(), tk["ma_kho"], yc.get("ma_chu_hang"), f"Kho đã trả lời yêu cầu của bạn: {viec.lower()}",
                      ten + (f" · {yc['tra_loi']}" if yc.get("tra_loi") else "") + f" · bởi {tk['ten']}", "yeu_cau", dv.hom_nay(), tk["ten"],
                      lien_ket="#/hang-cua-toi")


@app.post("/api/yeu-cau/{ma}/nhan")
def nhan_yeu_cau(ma: str, d: dict = Body(default={}), tk=Depends(ghi())):
    """Kho nhận đặt yêu cầu nhập thêm: thêm vào đơn nháp (gói có Đơn hàng), chờ kho bấm Đặt ở màn hình Đơn hàng."""
    hn = dv.hom_nay()
    tao_don = gdv.co_quyen(khach_cua(tk), "don_hang", hn)
    yc = dv.nhan_yeu_cau(pv(tk), ma, hn, d.get("so_luong"), tao_don, d.get("tra_loi"))
    sl_txt = _sl(yc["so_luong_nhan"], yc.get("don_vi", ""))
    if yc.get("hoi_lai_chu_sap"):                                   # chủ sạp đã trả lời "không đặt" sau khi gửi yêu cầu: để họ chốt lại
        _bao_tra_loi(tk, yc, f"Nhận đặt {sl_txt}, gửi lại chủ sạp duyệt")
        tbao.gui_chu_hang(kho(), tk["ma_kho"], yc.get("ma_chu_hang"), "Kho hỏi lại: đặt hay không đặt?",
                          f"{sl_txt} {yc.get('ten_mat_hang') or ''} — bạn vừa yêu cầu nhập thêm nhưng trước đó trả lời không đặt. "
                          f"Bấm vào đây để chốt · bởi {tk['ten']}", "don", hn, tk["ten"], lien_ket="#/hang-cua-toi")
    else:
        _bao_tra_loi(tk, yc, f"Nhận đặt {sl_txt}" + (" (đã vào đơn nháp)" if tao_don else ""))
    return dv.sach(dict(yc, vao_don_nhap=tao_don))


@app.post("/api/yeu-cau/{ma}/tra-loi")
def tra_loi_yeu_cau(ma: str, d: dict = Body(...), tk=Depends(ghi())):
    """Kho không đặt (tu_choi) hoặc đã xử lý xong (da_xu_ly) một yêu cầu, kèm lời nhắn."""
    yc = dv.tra_loi_yeu_cau(pv(tk), ma, dv.hom_nay(), d.get("trang_thai"), d.get("tra_loi"))
    _bao_tra_loi(tk, yc, "Không đặt" if yc["trang_thai"] == "tu_choi" else "Đã xử lý")
    return dv.sach(yc)


@app.post("/api/doi-mat-khau")
def doi_mat_khau(d: dict = Body(...), tk=Depends(tai_khoan_tho), authorization: str = Header(default="")):
    xac_thuc.doi_mat_khau(kho(), tk, d.get("mat_khau_cu"), d.get("mat_khau_moi"), token_giu=_token(authorization))
    return {"ok": True}


@app.post("/api/dang-xuat")
def dang_xuat(authorization: str = Header(default="")):
    xac_thuc.dang_xuat(kho(), _token(authorization))
    return {"ok": True}


# ------------------------------------------------------------------ gói dịch vụ
@app.get("/api/goi")
def bang_gia():
    return {"goi": gdv.bang_gia(), "tinh_nang": gdv.TINH_NANG, "ngay_dung_thu": gdv.NGAY_DUNG_THU, "thang": list(gdv.THANG_HOP_LE)}


@app.post("/api/lien-he")
def lien_he(d: dict = Body(...)):
    gdv.gui_lien_he(kho(), d, dv.hom_nay())
    tbao.gui(kho(), "quan_tri", f"Liên hệ gói Doanh nghiệp: {str(d.get('ten') or '')[:80]}",
             f"{str(d.get('lien_he') or '')[:120]} · {str(d.get('loi_nhan') or '')[:300]}", "lien_he", dv.hom_nay(), lien_ket="#/thanh-toan")
    return {"ok": True}


@app.get("/api/goi-cua-toi")
def goi_cua_toi(tk=Depends(CHU_KHO)):
    k = khach_cua(tk)
    goi = dict(gdv.thong_tin(k, dv.hom_nay()), luot_ai=gdv.luot_ai(kho(), k, dv.hom_nay()), so_chu_hang=len(gdv.chu_hang_dang_gui(pv(tk))))
    return {"goi": goi, "yeu_cau": gdv.yeu_cau_cua_toi(pv(tk)),
            "chuyen_khoan": gdv.thong_tin_chuyen_khoan()}


@app.post("/api/goi-cua-toi/yeu-cau")
def tao_yeu_cau(d: dict = Body(...), tk=Depends(CHU_KHO)):
    yc = gdv.tao_yeu_cau(pv(tk), d.get("goi"), d.get("so_thang"), dv.hom_nay())
    k = khach_cua(tk)
    _nk(tk, "yeu_cau_mua_goi", f"Yêu cầu mua gói {yc['ten_goi']} {yc['so_thang']} tháng, {_sl(yc['so_tien'], 'đ')} (mã {yc['ma']})")
    tbao.gui(kho(), "quan_tri", f"Yêu cầu thanh toán mới: {k['ten']}",
             f"Gói {yc['ten_goi']} {yc['so_thang']} tháng · {_sl(yc['so_tien'], 'đ')} · nội dung CK {yc['noi_dung_ck']}.",
             "thanh_toan", dv.hom_nay(), lien_ket="#/thanh-toan")
    return yc


@app.post("/api/goi-cua-toi/yeu-cau/{ma}/huy")
def huy_yeu_cau(ma: str, tk=Depends(CHU_KHO)):
    gdv.huy_yeu_cau(pv(tk), ma)
    _nk(tk, "huy_yeu_cau", f"Huỷ yêu cầu mua gói mã {ma}")
    return {"ok": True}


# ------------------------------------------------------------------ xem tình trạng, khuyến nghị
@app.get("/api/tong-quan")
def tong_quan(tk=Depends(XEM_KHO)):
    return dv.tong_quan(pv(tk), dv.hom_nay(), _chi_cua_toi(tk))


@app.get("/api/mat-hang/{ma}/chi-tiet")
def chi_tiet(ma: str, csl: float | None = None, tk=Depends(XEM_KHO)):
    p = pv(tk)
    mh = p.tim_mot("mat_hang", ma=ma)
    if not mh or (_chi_cua_toi(tk) and mh["ma_chu_hang"] != tk["ma_chu_hang"]):
        raise HTTPException(404, "Không tìm thấy mặt hàng.")
    luat = dv.LUAT_MAT_HANG["muc_phuc_vu"]
    if csl is not None and not luat["thap"] <= csl <= luat["cao"]:      # cùng khoảng với ô "Mức yên tâm" của mặt hàng
        raise dv.LoiNhap(f"Mức yên tâm phải từ {luat['thap'] * 100:g}% đến {luat['cao'] * 100:g}%.")
    return dv.chi_tiet(p, ma, dv.hom_nay(), csl, chu_hang=bool(_chi_cua_toi(tk)))


# ------------------------------------------------------------------ danh mục (người quản lý kho)
@app.get("/api/danh-muc")
def danh_muc(tk=Depends(CHU_KHO)):
    p = pv(tk)
    g = nganh.lay(dv.goi_nganh(p))
    lt = {n["ma"]: dv.lead_time_ncc(p, n) for n in p.tim("nha_cung_cap")}
    co_tk = {t["ma_chu_hang"] for t in kho().tim("tai_khoan", ma_kho=tk["ma_kho"], vai_tro="chu_hang")}
    return dv.sach({"mat_hang": sorted(p.tim("mat_hang"), key=lambda m: m["ten"]),
                    "chu_hang": [dict(c, co_tai_khoan=c["ma"] in co_tk, la_chu_kho=c["ma"] == tk["ma_chu_hang"]) for c in p.tim("chu_hang")],
                    "nha_cung_cap": [dict(n, do_duoc=lt[n["ma"]]) for n in p.tim("nha_cung_cap")],
                    "luat_mat_hang": dv.LUAT_MAT_HANG, "don_vi_goi_y": dv.DON_VI_GOI_Y,
                    "loi_luat": {m["ma"]: x for m in p.tim("mat_hang") if (x := dv.loi_luat_mat_hang(p, m))},
                    "mac_dinh": g["mac_dinh"], "nganh": {"ten": g["ten"], "rang_buoc": g["rang_buoc"], "minh_hoa": g["minh_hoa"],
                                                         "su_kien": list(g["su_kien"])}})


def _crud(duong, luu, xoa, kiem_them=None):
    bang = duong.replace("-", "_")
    ten_bang = {"mat_hang": "mặt hàng", "nha_cung_cap": "nhà cung cấp", "chu_hang": "chủ hàng"}[bang]

    def _ghi_nk(tk, viec, doc):
        ch = doc.get("ma_chu_hang") if bang == "mat_hang" else doc.get("ma") if bang == "chu_hang" else None
        _nk(tk, f"{viec}_{bang}", f"{ {'them': 'Thêm', 'sua': 'Sửa', 'xoa': 'Xoá'}[viec] } {ten_bang} {doc.get('ten', '')}",
            ma_mat_hang=doc.get("ma") if bang == "mat_hang" else None, ten_mat_hang=doc.get("ten") if bang == "mat_hang" else None,
            ma_chu_hang=ch)

    @app.post(f"/api/{duong}", name=f"them_{duong}")
    def them(d: dict = Body(...), tk=Depends(ghi())):
        if kiem_them:
            kiem_them(pv(tk), khach_cua(tk), dv.hom_nay(), d)
        ma = luu(pv(tk), d)
        _ghi_nk(tk, "them", pv(tk).tim_mot(bang, ma=ma) or dict(d, ma=ma))
        return {"ma": ma}

    @app.put(f"/api/{duong}/{{ma}}", name=f"sua_{duong}")
    def sua(ma: str, d: dict = Body(...), tk=Depends(ghi())):
        if kiem_them:
            kiem_them(pv(tk), khach_cua(tk), dv.hom_nay(), d, ma)
        kq = luu(pv(tk), d, ma)
        _ghi_nk(tk, "sua", pv(tk).tim_mot(bang, ma=ma) or dict(d, ma=ma))
        return {"ma": kq}

    @app.delete(f"/api/{duong}/{{ma}}", name=f"xoa_{duong}")
    def xoa_(ma: str, tk=Depends(ghi())):
        cu = pv(tk).tim_mot(bang, ma=ma) or {"ma": ma}
        xoa(pv(tk), ma)
        _ghi_nk(tk, "xoa", cu)
        return {"ok": True}


_crud("mat-hang", dv.luu_mat_hang, dv.xoa_mat_hang, gdv.kiem_them_mat_hang)
_crud("nha-cung-cap", dv.luu_nha_cung_cap, dv.xoa_nha_cung_cap)
_crud("chu-hang", dv.luu_chu_hang, dv.xoa_chu_hang)


@app.post("/api/mat-hang/{ma}/gop")
def gop_mat_hang(ma: str, d: dict = Body(...), tk=Depends(ghi())):
    """Gộp mặt hàng ma_bo vào mặt hàng {ma} (hai tên cho cùng một thứ)."""
    kq = dv.gop_mat_hang(pv(tk), ma, d.get("ma_bo"))
    giu = pv(tk).tim_mot("mat_hang", ma=ma) or {}
    _nk(tk, "gop_mat_hang", f"Gộp '{kq['bo']}' vào '{kq['giu']}': {kq['so_ngay_ban']} ngày số bán, {kq['so_lo']} lô chuyển sang",
        ma_mat_hang=ma, ten_mat_hang=kq["giu"], ma_chu_hang=giu.get("ma_chu_hang"))
    return kq


@app.get("/api/ma-moi")
def ds_ma_moi(tk=Depends(CHU_KHO)):
    return {"ma_moi": xac_thuc.ds_ma_moi(pv(tk), dv.hom_nay()), "ngay_hieu_luc": xac_thuc.NGAY_MA_MOI}


@app.post("/api/ma-moi")
def tao_ma_moi(d: dict = Body(...), tk=Depends(ghi("chu_hang"))):
    ma = xac_thuc.tao_ma_moi(pv(tk), d.get("ma_chu_hang"), dv.hom_nay())
    ch = pv(tk).tim_mot("chu_hang", ma=d.get("ma_chu_hang")) or {}
    _nk(tk, "tao_ma_moi", f"Tạo mã mời cho {ch.get('ten', '')}", ma_chu_hang=d.get("ma_chu_hang"))
    return {"ma": ma}


@app.delete("/api/ma-moi/{ma}")
def thu_hoi_ma_moi(ma: str, tk=Depends(CHU_KHO)):
    m = pv(tk).tim_mot("ma_moi", ma=ma) or {}
    xac_thuc.thu_hoi_ma_moi(pv(tk), ma)
    _nk(tk, "thu_hoi_ma_moi", f"Thu hồi mã mời của {m.get('ten_chu_hang', '')}", ma_chu_hang=m.get("ma_chu_hang"))
    return {"ok": True}


# ------------------------------------------------------------------ nhập liệu (người quản lý kho)
@app.get("/api/so-ban")
def so_ban(ngay: str | None = None, tk=Depends(CHU_KHO)):
    ngay = ngay or dv.chuoi_ngay(dv.hom_nay())
    return {"ngay": ngay, "dong": dv.so_ban_ngay(pv(tk), ngay, dv.hom_nay())}


@app.post("/api/so-ban")
def ghi_so_ban(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    thay_doi, tru_ton = [], bool(d.get("tru_ton", True))
    n = dv.ghi_so_ban(pv(tk), d.get("ngay") or dv.hom_nay(), d.get("dong") or [], dv.hom_nay(), tru_ton, thay_doi)
    nguoi_lay = str(d.get("nguoi_lay") or "").strip()[:80]
    for x in thay_doi:
        mh, cu = x["mh"], x["cu"]
        _nk(tk, "xuat_ban", f"Ghi xuất / bán {_sl(x['moi'], mh['don_vi'])} {mh['ten']} ngày {dv.ngay_vn(x['ngay'])}"
            + (f" (sửa từ {_sl(cu)})" if cu is not None else "") + (f" · người lấy hàng: {nguoi_lay}" if nguoi_lay else ""),
            ma_mat_hang=mh["ma"], ten_mat_hang=mh["ten"], ma_chu_hang=mh.get("ma_chu_hang"), so_luong=x["moi"],
            chi_tiet={"ngay_ban": x["ngay"], "cu": cu, "moi": x["moi"], "tang": x["moi"] - float(cu or 0), "ton_truoc": x["ton_truoc"],
                      "nguoi_lay": nguoi_lay, "tru_ton": tru_ton})
    theo_ch = {}
    for x in thay_doi:
        theo_ch.setdefault(x["mh"].get("ma_chu_hang"), []).append(x)
    for ch, ds in theo_ch.items():                                       # mỗi chủ sạp nhận một thông báo cho phiếu của mình
        tbao.gui_chu_hang(kho(), tk["ma_kho"], ch, f"Kho đã ghi xuất / bán hàng của bạn ngày {dv.ngay_vn(ds[0]['ngay'])}",
                          ", ".join(f"{_sl(x['moi'], x['mh']['don_vi'])} {x['mh']['ten']}" for x in ds)
                          + (f" · người lấy hàng: {nguoi_lay}" if nguoi_lay else "") + f" · ghi bởi {tk['ten']}", "hang", dv.hom_nay(), tk["ten"])
    vuot = [{"ten": x["mh"]["ten"], "don_vi": x["mh"]["don_vi"], "ban": x["moi"], "ton": x["ton_truoc"]} for x in thay_doi
            if tru_ton and x["moi"] - float(x["cu"] or 0) > x["ton_truoc"] + 1e-9]      # cùng điều kiện với luật "bán vượt tồn" của kiểm tra cuối ngày
    return {"so_dong": n, "vuot_ton": vuot}



TEP_TOI_DA_MB = 10                                                  # file Excel / CSV sổ kho thường dưới 1 MB


def _ghep_ten(d):
    """{tên viết trong file: tên mặt hàng trong app} người dùng tự chỉ ở bản xem trước. Chỉ nhận chuỗi, tối đa 200 cặp."""
    g = d.get("ghep_ten")
    return {str(k)[:200]: str(v)[:200] for k, v in list(g.items())[:200] if v} if isinstance(g, dict) else {}


def _tep_tai_len(d):
    if len(d.get("noi_dung_b64") or "") > TEP_TOI_DA_MB * 1024 * 1024 * 4 // 3 + 4:
        raise dv.LoiNhap(f"File lớn hơn {TEP_TOI_DA_MB} MB. Hãy bỏ các sheet không cần, hoặc chia nhỏ theo tháng.")
    try:
        du_lieu = base64.b64decode(d.get("noi_dung_b64") or "")
    except Exception:                                        # noqa: BLE001
        raise dv.LoiNhap("Không đọc được file tải lên.") from None
    if not du_lieu:
        raise dv.LoiNhap("File trống.")
    return str(d.get("ten_file") or "doanh_so.csv")[:120], du_lieu


def _kiem_them(tk):
    """Hàm kiểm giới hạn gói cho cả loạt mặt hàng mới của một file; dùng chung cho bản xem trước và lúc ghi."""
    return lambda ds: gdv.kiem_them_nhieu(pv(tk), khach_cua(tk), ds)

@app.get("/api/nhap-file/mau")
def file_mau(tk=Depends(CHU_KHO)):
    """File Excel mẫu riêng của kho (điền sẵn mặt hàng, ô chọn chủ hàng / nhà cung cấp)."""
    noi_dung = nf.tao_file_mau(pv(tk), dv.hom_nay())
    return Response(noi_dung, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="banh-keo-cho-file-mau.xlsx"'})


@app.post("/api/nhap-file/xem-truoc")
def xem_truoc_file(d: dict = Body(...), tk=Depends(CHU_KHO)):
    ten, du_lieu = _tep_tai_len(d)
    return dv.sach(nf.xem_truoc(pv(tk), ten, du_lieu, dv.hom_nay(), _ghep_ten(d), kiem_them=_kiem_them(tk)))


@app.post("/api/nhap-file/nhap")
def nhap_file(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    ten, du_lieu = _tep_tai_len(d)
    p, hn = pv(tk), dv.hom_nay()
    gt = _ghep_ten(d)
    kq = dv.sach(nf.nhap(p, ten, du_lieu, hn, kiem_them=_kiem_them(tk), ghep_ten=gt))
    if gt:                                                           # người dùng tự chỉ tên nào là hàng nào: phải thấy trong nhật ký
        _nk(tk, "tai_file", "Khi nhập file, " + tk["ten"] + " chỉ rõ: " + " · ".join(f"'{k}' là {v}" for k, v in gt.items())[:400])
    _nk(tk, "tai_file", f"Nhập file {ten[:80]}: {len(kq.get('mat_hang_moi') or [])} mặt hàng mới, {kq.get('so_mat_hang_sua', 0)} mặt hàng sửa, "
        f"{kq.get('so_ngay', 0)} ngày số bán, {kq.get('so_lo', 0)} lô", chi_tiet={k: v for k, v in kq.items() if isinstance(v, (int, float, str))})
    return kq


@app.post("/api/nhap-file/ai-sap-xep")
def ai_sap_xep_file(d: dict = Body(...), tk=Depends(dung("ai"))):
    """AI đọc phần đầu file và đề xuất cách chuyển về mẫu; máy chủ làm theo bằng code và trả về từng chỗ đổi. Chưa ghi gì."""
    ten, du_lieu = _tep_tai_len(d)
    p = pv(tk)
    tom = nf.tom_tat_file(p, ten, du_lieu)
    het = _tieu_luot_ai(tk)
    if het:
        raise gdv.LoiGoi(het)
    try:
        r = sxf.lap_ke_hoach(tom)
    finally:
        _ghi_token_ai(tk)
    if not r["san_sang"] or r.get("loi"):
        return {"san_sang": r["san_sang"], "loi": r.get("loi"), "han_muc": _han_muc(tk)}
    kq, _ = nf.xem_ke_hoach(p, ten, du_lieu, r["ke_hoach"], dv.hom_nay(), kiem_them=_kiem_them(tk))
    return dv.sach(dict(kq, san_sang=True, han_muc=_han_muc(tk)))


def _ke_hoach_tu(d):
    ke_hoach = d.get("ke_hoach")
    if not isinstance(ke_hoach, dict):
        raise dv.LoiNhap("Thiếu kế hoạch sắp xếp. Hãy bấm lại 'Nhờ AI sắp xếp file'.")
    return ke_hoach, [str(x) for x in (d.get("bo_qua") or [])][:2000]


@app.post("/api/nhap-file/ke-hoach")
def xem_ke_hoach(d: dict = Body(...), tk=Depends(CHU_KHO)):
    """Xem lại sau khi người dùng bỏ chọn một số chỗ đổi (không gọi AI, không tốn lượt)."""
    ten, du_lieu = _tep_tai_len(d)
    ke_hoach, bo_qua = _ke_hoach_tu(d)
    return dv.sach(nf.xem_ke_hoach(pv(tk), ten, du_lieu, ke_hoach, dv.hom_nay(), bo_qua, kiem_them=_kiem_them(tk))[0])


@app.post("/api/nhap-file/ke-hoach/tai")
def tai_ke_hoach(d: dict = Body(...), tk=Depends(CHU_KHO)):
    """Tải file đã sắp xếp theo mẫu để tự xem / sửa tiếp trong Excel."""
    ten, du_lieu = _tep_tai_len(d)
    ke_hoach, bo_qua = _ke_hoach_tu(d)
    tep = nf.ap_ke_hoach(pv(tk), ten, du_lieu, ke_hoach, bo_qua)[0]
    return Response(tep, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="banh-keo-cho-file-da-sap-xep.xlsx"'})


@app.post("/api/nhap-file/ke-hoach/nhap")
def nhap_ke_hoach(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    ten, du_lieu = _tep_tai_len(d)
    ke_hoach, bo_qua = _ke_hoach_tu(d)
    p, hn = pv(tk), dv.hom_nay()
    tep, doi, *_ = nf.ap_ke_hoach(p, ten, du_lieu, ke_hoach, bo_qua)
    kq = dv.sach(nf.nhap(p, "file_da_sap_xep.xlsx", tep, hn, kiem_them=_kiem_them(tk)))
    dong_y = [x for x in doi if x["dong_y"]]
    _nk(tk, "tai_file", f"Nhập file {ten[:80]} do AI sắp xếp ({len(dong_y)} chỗ đổi được {tk['ten']} đồng ý, bỏ {len(doi) - len(dong_y)}): "
        f"{len(kq.get('mat_hang_moi') or [])} mặt hàng mới, {kq.get('so_mat_hang_sua', 0)} mặt hàng sửa, {kq.get('so_ngay', 0)} ngày số bán, "
        f"{kq.get('so_lo', 0)} lô", chi_tiet={"ai_sap_xep": True, "so_cho_doi": len(dong_y),
                                             "cho_doi": [{k: x[k] for k in ("o_dau", "cu", "moi", "ten_loai")} for x in dong_y[:200]]})
    return kq


def _bang_tu(d):
    b = d.get("bang")
    if not isinstance(b, dict):
        raise dv.LoiNhap("Thiếu bảng dữ liệu. Hãy bấm lại 'Nhờ AI sắp xếp file'.")
    return b


@app.post("/api/nhap-file/bang/kiem")
def kiem_bang(d: dict = Body(...), tk=Depends(CHU_KHO)):
    """Kiểm lại bảng người dùng đã sửa trực tiếp (không gọi AI, không ghi gì)."""
    return dv.sach(nf.kiem_bang(pv(tk), _bang_tu(d), dv.hom_nay(), kiem_them=_kiem_them(tk)))


@app.post("/api/nhap-file/bang/tai")
def tai_bang(d: dict = Body(...), tk=Depends(CHU_KHO)):
    """Tải bảng đang sửa về dạng file mẫu .xlsx."""
    tep = nf.tep_tu_bang(_bang_tu(d))[0]
    return Response(tep, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="banh-keo-cho-file-da-sap-xep.xlsx"'})


@app.post("/api/nhap-file/bang/nhap")
def nhap_bang(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    """Nhập bảng đã sửa trực tiếp. Cần cả file gốc và kế hoạch để so với bảng AI: nhật ký ghi rõ ô nào người dùng sửa tay."""
    ten, du_lieu = _tep_tai_len(d)
    ke_hoach, bo_qua = _ke_hoach_tu(d)
    bang = _bang_tu(d)
    p, hn = pv(tk), dv.hom_nay()
    _, doi, _, _, _, goc = nf.ap_ke_hoach(p, ten, du_lieu, ke_hoach, bo_qua)
    tep = nf.tep_tu_bang(bang)[0]
    kq = dv.sach(nf.nhap(p, "file_da_sap_xep.xlsx", tep, hn, kiem_them=_kiem_them(tk)))
    dong_y, ss = [x for x in doi if x["dong_y"]], nf.so_sanh_bang(goc, bang)
    sua_tay = f", {tk['ten']} sửa tay {ss['so_o_sua']} ô" if ss["so_o_sua"] else ""
    sua_tay += f", bỏ {ss['so_dong_bo']} dòng" if ss["so_dong_bo"] else ""
    sua_tay += f", thêm {ss['so_dong_them']} dòng" if ss["so_dong_them"] else ""
    _nk(tk, "tai_file", f"Nhập file {ten[:80]} do AI sắp xếp ({len(dong_y)} chỗ đổi được {tk['ten']} đồng ý, bỏ {len(doi) - len(dong_y)}{sua_tay}): "
        f"{len(kq.get('mat_hang_moi') or [])} mặt hàng mới, {kq.get('so_mat_hang_sua', 0)} mặt hàng sửa, {kq.get('so_ngay', 0)} ngày số bán, "
        f"{kq.get('so_lo', 0)} lô", chi_tiet={"ai_sap_xep": True, "so_cho_doi": len(dong_y),
                                             "cho_doi": [{k: x[k] for k in ("o_dau", "cu", "moi", "ten_loai")} for x in dong_y[:200]],
                                             "sua_tay": dv.sach(ss["sua"][:200]), "so_dong_bo": ss["so_dong_bo"], "so_dong_them": ss["so_dong_them"]})
    return kq


@app.get("/api/ma-vach/{ma}")
def tra_ma_vach(ma: str, tk=Depends(XEM_KHO)):
    """Các mặt hàng mang mã vạch này. Có thể nhiều mặt hàng (cùng loại kẹo của nhiều chủ hàng): giao diện hỏi chọn."""
    return {"ma_vach": dv.chuan_ma_vach(ma), "mat_hang": dv.tim_ma_vach(pv(tk), ma, tk["ma_chu_hang"] if tk["vai_tro"] == "chu_hang" else None)}


@app.get("/api/lo-hang")
def lo_hang(tk=Depends(CHU_KHO)):
    p, hn = pv(tk), dv.hom_nay()
    ten = {m["ma"]: m for m in p.tim("mat_hang")}
    return [dict(b, ten=ten[b["ma_mat_hang"]]["ten"], don_vi=ten[b["ma_mat_hang"]]["don_vi"],
                 con_ngay=(dv.doc_ngay(b["han_su_dung"]) - hn).days) for b in dv.lo_cua(p) if b["ma_mat_hang"] in ten]


@app.post("/api/lo-hang")
def them_lo(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    p = pv(tk)
    ma = dv.them_lo(p, d, dv.hom_nay())
    lo = p.tim_mot("lo_hang", ma=ma)
    mh = p.tim_mot("mat_hang", ma=lo["ma_mat_hang"])
    _nk(tk, "nhap_lo", f"Nhập lô {_sl(lo['so_luong'], mh['don_vi'])} {mh['ten']}, hạn {dv.ngay_vn(lo['han_su_dung'])}",
        ma_mat_hang=mh["ma"], ten_mat_hang=mh["ten"], ma_chu_hang=mh.get("ma_chu_hang"), so_luong=lo["so_luong"])
    tbao.gui_chu_hang(kho(), tk["ma_kho"], mh.get("ma_chu_hang"), "Hàng của bạn đã nhập kho",
                      f"{_sl(lo['so_luong'], mh['don_vi'])} {mh['ten']}, hạn dùng {dv.ngay_vn(lo['han_su_dung'])} · nhập bởi {tk['ten']}", "hang",
                      dv.hom_nay(), tk["ten"])
    return {"ma": ma}


@app.put("/api/lo-hang/{ma}")
def sua_lo(ma: str, d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    p = pv(tk)
    cu = p.tim_mot("lo_hang", ma=ma)
    dv.sua_lo(p, ma, d.get("so_luong"))
    if cu:
        mh = p.tim_mot("mat_hang", ma=cu["ma_mat_hang"]) or {"ma": cu["ma_mat_hang"], "ten": "?", "don_vi": ""}
        moi = float(d.get("so_luong") or 0)
        _nk(tk, "sua_lo", f"Sửa lô {mh['ten']} (hạn {dv.ngay_vn(cu['han_su_dung'])}) từ {_sl(cu['so_luong'])} thành {_sl(moi, mh['don_vi'])}",
            ma_mat_hang=mh["ma"], ten_mat_hang=mh["ten"], ma_chu_hang=mh.get("ma_chu_hang"), so_luong=moi,
            chi_tiet={"cu": cu["so_luong"], "moi": moi, "han_su_dung": cu["han_su_dung"]})
        tbao.gui_chu_hang(kho(), tk["ma_kho"], mh.get("ma_chu_hang"), "Kiểm kho hàng của bạn",
                          f"Lô {mh['ten']} (hạn {dv.ngay_vn(cu['han_su_dung'])}) sửa từ {_sl(cu['so_luong'])} thành {_sl(moi, mh['don_vi'])} · bởi {tk['ten']}",
                          "hang", dv.hom_nay(), tk["ten"])
    return {"ok": True}


# ------------------------------------------------------------------ đơn hàng (người quản lý kho, gói có "don_hang")
@app.get("/api/don-hang")
def don_hang(tk=Depends(CHU_KHO)):
    ds = dv.sach(dv.ds_don(pv(tk), dv.hom_nay()))
    co_tk = {t.get("ma_chu_hang") for t in kho().tim("tai_khoan", ma_kho=tk["ma_kho"], vai_tro="chu_hang")}
    for d in ds:
        for x in d["dong"]:
            x["co_tai_khoan"] = x.get("ma_chu_hang") in co_tk          # chưa có tài khoản: kho gọi điện rồi ghi thay
    return ds


def _nk_don(tk, d, hanh_dong, dau, them="", chi_kho=""):
    """Nhật ký một đơn: liệt kê hàng, ghi kèm các chủ hàng có hàng trong đơn (để chủ hàng thấy trong lịch sử của mình).
    Mỗi chủ hàng có câu riêng chỉ gồm dòng hàng của mình (mo_ta_rieng): chủ sạp này không đọc được hàng và số lượng của chủ sạp
    khác. chi_kho: phần chỉ người quản lý kho đọc (vd. số dòng các chủ sạp không đặt)."""
    p = pv(tk)
    ncc = (p.tim_mot("nha_cung_cap", ma=d["ma_ncc"]) or {}).get("ten", "?")
    cua = {}
    for x in d["dong"]:
        c = (p.tim_mot("mat_hang", ma=x["ma_mat_hang"]) or {}).get("ma_chu_hang")
        if c:
            cua.setdefault(c, []).append(x)

    def hang(ds, toi_da=6):
        return ", ".join(f"{_sl(x['so_luong'], x.get('don_vi', ''))} {x['ten']}" for x in ds[:toi_da]) + ("…" if len(ds) > toi_da else "")

    _nk(tk, hanh_dong, f"{dau} {ncc}: {hang(d['dong'])}{them}{chi_kho}", cac_chu_hang=sorted(cua),
        mo_ta_rieng={c: f"{dau} {ncc}: {hang(ds)}{them}" for c, ds in cua.items()}, chi_tiet={"ma_don": d["ma"]})
    tieu_de = {"dat_don": "Kho đã đặt thêm hàng của bạn", "nhan_don": "Hàng của bạn đã nhập kho", "huy_don": "Đơn có hàng của bạn đã huỷ"}.get(hanh_dong)
    if tieu_de:
        for c, ds in cua.items():                                        # chủ sạp chỉ thấy dòng hàng của mình trong đơn
            if hanh_dong == "huy_don" and d["trang_thai"] == "nhap":     # đơn nháp: chỉ báo dòng chủ sạp đã từng được hỏi
                ds = [x for x in ds if dv.duyet_cua(x) in dv.DA_GUI_DUYET]
                if not ds:
                    continue
            tbao.gui_chu_hang(kho(), tk["ma_kho"], c, tieu_de, hang(ds, len(ds)) + f" · nhà cung cấp {ncc}{them} · bởi {tk['ten']}", "don",
                              dv.hom_nay(), tk["ten"])


def _don_cua(tk, ma):
    d = pv(tk).tim_mot("don_hang", ma=ma)
    if not d:
        raise dv.LoiNhap("Không tìm thấy đơn hàng.")
    return d


@app.post("/api/don-hang/tao-nhap")
def tao_don_nhap(tk=Depends(ghi("don_hang"))):
    n = dv.tao_don_nhap(pv(tk), dv.hom_nay(), gdv.ma_chu_hang_cua_chu_kho(kho(), tk["ma_kho"]))
    _nk(tk, "tao_don_nhap", f"Gộp {n} đơn nháp từ các mặt hàng nên đặt")
    return {"so_don": n}


def _hang_cua(ds):
    return ", ".join(f"{_sl(x['so_luong'], x.get('don_vi', ''))} {x['ten']}" for x in ds[:8]) + ("…" if len(ds) > 8 else "")


@app.post("/api/don-hang/them-dong")
def them_dong_don(d: dict = Body(...), tk=Depends(ghi("don_hang"))):
    """Nút "Thêm vào đơn nháp" trên thẻ mặt hàng cần xử lý."""
    x = dv.them_vao_don_nhap(pv(tk), d.get("ma_mat_hang"), dv.hom_nay(), gdv.ma_chu_hang_cua_chu_kho(kho(), tk["ma_kho"]))
    _nk(tk, "tao_don_nhap", f"Thêm {_sl(x['so_luong'], x['don_vi'])} {x['ten']} vào đơn nháp", ma_mat_hang=x["ma_mat_hang"], ten_mat_hang=x["ten"],
        ma_chu_hang=x.get("ma_chu_hang"), chi_tiet={"ma_don": x["ma_don"]})
    return dv.sach(x)


@app.post("/api/mat-hang/{ma}/bao-het-han")
def bao_het_han(ma: str, d: dict = Body(default={}), tk=Depends(ghi())):
    """Báo chủ sạp các lô sắp hết hạn của họ để bán trước / giảm giá / lấy về."""
    mh, lo = dv.lo_sap_het_han(pv(tk), ma, dv.hom_nay())
    if not lo:
        raise dv.LoiNhap(f"'{mh['ten']}' không có lô còn hạn nào sắp hết hạn. Lô đã quá hạn thì loại ra ở Đếm lại tồn kho, không báo bán.")
    hn = dv.chuoi_ngay(dv.hom_nay())
    if any(x["hanh_dong"] == "bao_het_han" and x.get("ma_mat_hang") == mh["ma"] for x in kho().tim("nhat_ky", ma_kho=tk["ma_kho"], ngay=hn)):
        raise dv.LoiNhap(f"Hôm nay đã báo chủ sạp về hàng sắp hết hạn của '{mh['ten']}' rồi. Mai còn thì báo lại.")
    noi = "; ".join(f"{_sl(b['so_luong'], mh['don_vi'])} hạn {dv.ngay_vn(b['han_su_dung'])}" for b in lo)
    loi_nhan = str(d.get("loi_nhan") or "").strip()[:200]
    tbao.gui_chu_hang(kho(), tk["ma_kho"], mh.get("ma_chu_hang"), f"Hàng sắp hết hạn: {mh['ten']}",
                      f"{noi}. Nên bày bán trước, giảm giá hoặc lấy về" + (f" · {loi_nhan}" if loi_nhan else "") + f" · báo bởi {tk['ten']}",
                      "hang", dv.hom_nay(), tk["ten"], lien_ket=f"#/mat-hang/{mh['ma']}")
    _nk(tk, "bao_het_han", f"Báo chủ sạp hàng sắp hết hạn {mh['ten']}: {noi}", ma_mat_hang=mh["ma"], ten_mat_hang=mh["ten"],
        ma_chu_hang=mh.get("ma_chu_hang"))
    return {"so_lo": len(lo)}


@app.post("/api/don-hang/gui-duyet")
def gui_duyet(d: dict = Body(default={}), tk=Depends(ghi("don_hang"))):
    """Gửi mỗi chủ sạp các dòng đề xuất cho hàng của họ (nhac=True: nhắc lại các dòng chưa trả lời)."""
    nhac, hn = bool(d.get("nhac")), dv.hom_nay()
    theo_ch = dv.gui_duyet(pv(tk), hn, nhac)
    ten_ch = {c["ma"]: c["ten"] for c in pv(tk).tim("chu_hang")}
    chua_co_tk = []
    for ch, ds in theo_ch.items():
        tbao.gui_chu_hang(kho(), tk["ma_kho"], ch, ("Nhắc: " if nhac else "") + "Kho đề nghị nhập thêm hàng của bạn, chờ bạn duyệt",
                          _hang_cua(ds) + f". Bấm vào đây để Đồng ý, sửa số hoặc Không đặt · gửi bởi {tk['ten']}", "don", hn, tk["ten"],
                          lien_ket="#/hang-cua-toi")
        if not kho().tim("tai_khoan", ma_kho=tk["ma_kho"], vai_tro="chu_hang", ma_chu_hang=ch):
            chua_co_tk.append(ten_ch.get(ch, "?"))
    so_dong = sum(len(ds) for ds in theo_ch.values())
    viec = "Nhắc" if nhac else "Gửi"
    _nk(tk, "gui_duyet", f"{viec} {len(theo_ch)} chủ sạp duyệt {so_dong} dòng hàng: "
        + "; ".join(f"{ten_ch.get(ch, '?')} ({len(ds)})" for ch, ds in theo_ch.items()), cac_chu_hang=sorted(c for c in theo_ch if c),
        mo_ta_rieng={ch: f"{viec} {ten_ch.get(ch, 'chủ sạp')} duyệt {len(ds)} dòng hàng: {_hang_cua(ds)}" for ch, ds in theo_ch.items() if ch})
    return {"so_chu_hang": len(theo_ch), "so_dong": so_dong, "chua_co_tai_khoan": chua_co_tk}


@app.post("/api/don-hang/{ma}/ghi-thay")
def ghi_thay(ma: str, d: dict = Body(...), tk=Depends(ghi("don_hang"))):
    """Kho ghi thay câu trả lời của chủ sạp (chủ sạp chưa có tài khoản, hoặc đã trả lời qua điện thoại)."""
    x = dv.quyet_dinh_dong(pv(tk), ma, d.get("ma_mat_hang"), d.get("quyet_dinh"), dv.hom_nay(), d.get("so_luong"), d.get("ly_do"),
                           ghi_thay=True)
    viec = f"đồng ý {_sl(x['so_luong'], x.get('don_vi', ''))}" if x["duyet"] == "dong_y" else "không đặt" + (f" ({x['ly_do_chu_hang']})" if x.get("ly_do_chu_hang") else "")
    _nk(tk, "ghi_thay_duyet", f"Ghi thay {x.get('ten_chu_hang', '')}: {viec} {x['ten']}", ma_mat_hang=x["ma_mat_hang"], ten_mat_hang=x["ten"],
        ma_chu_hang=x.get("ma_chu_hang"), chi_tiet={"ma_don": ma, "quyet_dinh": x["duyet"]})
    tbao.gui_chu_hang(kho(), tk["ma_kho"], x.get("ma_chu_hang"), "Kho đã ghi ý của bạn cho đề xuất nhập hàng",
                      f"{x['ten']}: {viec} · ghi bởi {tk['ten']}. Sai thì bấm vào đây để đổi trước khi kho đặt.", "don", dv.hom_nay(), tk["ten"],
                      lien_ket="#/hang-cua-toi")
    return dv.sach(x)


@app.get("/api/de-xuat-dat")
def de_xuat_dat(tk=Depends(can("chu_hang"))):
    return dv.sach(dv.de_xuat_cho_chu_hang(pv(tk), tk["ma_chu_hang"], dv.hom_nay()))


@app.post("/api/de-xuat-dat/tra-loi")
def tra_loi_de_xuat(d: dict = Body(...), tk=Depends(can("chu_hang"))):
    """Chủ sạp trả lời một dòng đề xuất cho hàng của mình. Báo chuông của kho (màu chủ sạp)."""
    hn = dv.hom_nay()
    x = dv.quyet_dinh_dong(pv(tk), d.get("ma_don"), d.get("ma_mat_hang"), d.get("quyet_dinh"), hn, d.get("so_luong"), d.get("ly_do"),
                           ma_chu_hang=tk["ma_chu_hang"])
    sua = x["duyet"] == "dong_y" and abs(float(x["so_luong"]) - float(x.get("so_luong_de_xuat") or x["so_luong"])) > 1e-9
    viec = (f"đồng ý {_sl(x['so_luong'], x.get('don_vi', ''))}" + (f" (đề xuất {_sl(x['so_luong_de_xuat'])})" if sua else "")
            if x["duyet"] == "dong_y" else "không đặt" + (f": {x['ly_do_chu_hang']}" if x.get("ly_do_chu_hang") else ""))
    _nk(tk, "tra_loi_de_xuat", f"{x['ten']}: {viec}", ma_mat_hang=x["ma_mat_hang"], ten_mat_hang=x["ten"], ma_chu_hang=tk["ma_chu_hang"],
        chi_tiet={"ma_don": x["ma_don"], "quyet_dinh": x["duyet"], "so_luong": x["so_luong"]})
    tbao.gui(kho(), "kho", f"{x.get('ten_chu_hang') or tk['ten']} đã trả lời đề xuất nhập hàng", f"{x['ten']}: {viec}", "don", hn,
             ma_kho=tk["ma_kho"], lien_ket="#/don", nguoi_gui=tk["ten"], nguon="chu_hang")
    return dv.sach(x)


@app.put("/api/don-hang/{ma}")
def sua_don(ma: str, d: dict = Body(...), tk=Depends(ghi("don_hang"))):
    bo = dv.sua_don(pv(tk), ma, d.get("so_luong") or {})
    moi = pv(tk).tim_mot("don_hang", ma=ma)
    if moi:
        _nk_don(tk, moi, "sua_don", "Sửa đơn nháp gửi")
    _bao_mo_lai(tk, bo)
    for x in bo:                                                       # dòng chủ sạp đã được hỏi / đã đồng ý mà kho bỏ: báo chủ sạp
        if dv.duyet_cua(x) in dv.DA_GUI_DUYET and not x.get("ma_yeu_cau"):
            tbao.gui_chu_hang(kho(), tk["ma_kho"], x.get("ma_chu_hang"), "Kho đã bỏ một đề xuất nhập hàng của bạn",
                              f"{x['ten']}: kho bỏ khỏi đơn nháp, không đặt lần này · bởi {tk['ten']}", "don", dv.hom_nay(), tk["ten"],
                              lien_ket="#/hang-cua-toi")
    return {"ok": True}


def _bao_mo_lai(tk, dong_bo):
    """Dòng từ yêu cầu của chủ sạp bị bỏ: yêu cầu về lại "chờ kho trả lời" và báo chủ sạp."""
    for yc in dv.mo_lai_yeu_cau(pv(tk), dong_bo, dv.hom_nay()):
        tbao.gui_chu_hang(kho(), tk["ma_kho"], yc.get("ma_chu_hang"), "Kho đã bỏ hàng bạn yêu cầu khỏi đơn",
                          f"{yc.get('ten_mat_hang') or yc.get('mo_ta', '')}: yêu cầu của bạn quay lại chờ kho trả lời · bởi {tk['ten']}",
                          "yeu_cau", dv.hom_nay(), tk["ten"], lien_ket="#/hang-cua-toi")


@app.post("/api/don-hang/{ma}/dat")
def dat_don(ma: str, tk=Depends(ghi("don_hang"))):
    kq = dv.dat_don(pv(tk), ma, dv.hom_nay())
    bo = f" · bỏ {len(kq['dong_bo'])} dòng chủ sạp không đặt" if kq["dong_bo"] else ""
    _nk_don(tk, _don_cua(tk, ma), "dat_don", "Đặt hàng", f" · hẹn giao {dv.ngay_vn(kq['ngay_giao_du_kien'])}", chi_kho=bo)
    return dv.sach(kq)


@app.post("/api/don-hang/{ma}/nhan")
def nhan_don(ma: str, d: dict = Body(default={}), tk=Depends(ghi("don_hang"))):
    khong_nhap = [x["ten"] for x in dv.nhan_don(pv(tk), ma, d.get("ngay_ve"), dv.hom_nay())]
    don = _don_cua(tk, ma)
    thieu = f" · CHƯA nhập kho được vì mặt hàng không còn trong danh mục: {', '.join(khong_nhap)}" if khong_nhap else ""
    _nk_don(tk, don, "nhan_don", "Nhận hàng về từ", f" · ngày về {dv.ngay_vn(don['ngay_ve'])}", chi_kho=thieu)
    return {"ok": True, "khong_nhap": khong_nhap}


@app.post("/api/don-hang/{ma}/huy")
def huy_don(ma: str, tk=Depends(ghi("don_hang"))):
    cu = _don_cua(tk, ma)
    bo = dv.huy_don(pv(tk), ma)
    _nk_don(tk, cu, "huy_don", "Huỷ đơn gửi")
    _bao_mo_lai(tk, bo)
    return {"ok": True}


def _tieu_luot_ai(tk):
    """Trừ một lượt AI của kho nếu AI đang dùng được, và bắt đầu đếm token của lượt này.
    Trả về câu báo hết lượt / hết token (str), hoặc None nếu còn hạn mức / không có AI."""
    if not gt.trang_thai()[0]:
        return None                                            # không có khoá: chỗ gọi tự dùng câu mẫu, không tính lượt
    try:
        gdv.tieu_luot_ai(kho(), khach_cua(tk), dv.hom_nay())
    except gdv.LoiGoi as x:
        return str(x)
    ket_noi.dat_lai_token()
    return None


def _han_muc(tk):
    """Câu "mức AI còn lại tháng này" của kho (giao diện hiện ngay chỗ vừa dùng AI). Admin / chủ hàng: None."""
    if tk.get("vai_tro") != "chu_kho":
        return None
    return dv.sach(gdv.muc_dung_ai(kho(), khach_cua(tk), dv.hom_nay()))


def _ghi_token_ai(tk):
    """Ghi số token THẬT lượt vừa rồi đã dùng vào hạn mức tháng. Gọi trong finally: lỗi giữa chừng vẫn tốn tiền OpenAI."""
    if gt.trang_thai()[0]:
        gdv.ghi_token_ai(kho(), khach_cua(tk), dv.hom_nay(), ket_noi.token_da_dung())
        ket_noi.dat_lai_token()                                # đã ghi xong: lượt sau (kể cả của người khác trên luồng này) đếm từ 0


def _goc_url(request: Request):
    return str(request.base_url).rstrip("/")


@app.post("/api/don-hang/{ma}/soan-tin")
def soan_tin(ma: str, request: Request, tk=Depends(CHU_KHO)):
    """Tin nhắn đặt hàng: câu mẫu luôn có; gói có AI và có khoá thì AI viết lại cho tự nhiên hơn."""
    p = pv(tk)
    d = next((x for x in dv.sach(dv.ds_don(p, dv.hom_nay())) if x["ma"] == ma), None)
    if not d or d["trang_thai"] not in dv.DON_DANG_VE:
        raise dv.LoiNhap("Chỉ soạn tin cho đơn đã đặt (đang về).")
    k = khach_cua(tk)
    lk = f"{_goc_url(request)}/#/ncc/{d['ma_lien_ket']}"
    mau = cc.tin_dat_hang_mau(d, tk["ten"], k["ten"], lk)
    if not gdv.co_quyen(k, "ai", dv.hom_nay()):
        return {"van_ban": mau, "nguon": "mau"}
    het = _tieu_luot_ai(tk)
    if het:
        return {"van_ban": mau, "nguon": "mau", "loi": het, "han_muc": _han_muc(tk)}
    so_lieu = {"nha_cung_cap": d["ten_ncc"], "nguoi_gui": tk["ten"], "cua_hang": k["ten"], "ngay_dat": d["ngay_dat"],
               "hang": [{"ten": x["ten"], "so_luong": x["so_luong"], "don_vi": x.get("don_vi")} for x in d["dong"]], "lien_ket": lk}
    try:
        kq = tlw.viet_lai("Viết tin nhắn Zalo đặt hàng lịch sự, ngắn, gửi nhà cung cấp; giữ nguyên danh sách hàng, số lượng và liên kết.",
                          so_lieu, mau)
    finally:
        _ghi_token_ai(tk)
    return dict(kq, han_muc=_han_muc(tk))


# ------------------------------------------------------------------ bản tin + AI (người quản lý kho)
@app.get("/api/ban-tin")
def ban_tin(tk=Depends(CHU_KHO)):
    """Bản tin việc cần làm hôm nay. Câu mẫu luôn có; gói có AI thì AI viết lại (lưu theo nội dung để khỏi gọi lại)."""
    p, hn, k = pv(tk), dv.hom_nay(), khach_cua(tk)
    tq = dv.tong_quan(p, hn)
    viec = dv.viec_dang_cho(p, hn)
    mau = cc.ban_tin_mau(tq, viec)
    if not gdv.co_quyen(k, "ai", hn):
        return {"van_ban": mau, "nguon": "mau", "ngay": dv.chuoi_ngay(hn)}
    # AI chỉ nhận ĐÚNG những thứ bản tin nói tới (như câu mẫu), và dấu vân tay tính trên chính phần đó: số không liên quan đổi
    # (giá trị tồn, số còn lại sau mỗi lần ghi bán…) thì dùng lại bản đã viết, không tốn thêm lượt AI.
    so_lieu = {"kpi": {x: tq["kpi"].get(x) for x in cc.KPI_BAN_TIN}, "su_kien": tq["su_kien"],
               "so_ngay_chua_ghi": max((m.get("so_ngay_chua_ghi") or 0 for m in tq["mat_hang"]), default=0),
               "viec": [{"ten": m["ten"], "viec": m["cau_viec"]} for m in tq["mat_hang"]
                        if m.get("co_du_lieu") and m["mau"] in ("do", "cam")][:8],
               "yeu_cau_chu_sap_cho": [{"chu_sap": x["ten_chu_hang"], "noi_dung": x["mo_ta"], "so_ngay_cho": x["so_ngay_cho"]} for x in viec["yeu_cau_cho"][:5]],
               "de_xuat_cho_chu_sap_duyet": [{"mat_hang": x["ten"], "chu_sap": x["ten_chu_hang"], "qua_ngay_dat": x["qua_han"]} for x in viec["de_xuat_cho"][:5]],
               "dong_chua_gui_duyet": viec["so_dong_chua_gui"]}
    van_tay = cc.dau_van_tay(so_lieu)
    da_luu = p.tim_mot("ban_tin", ngay=dv.chuoi_ngay(hn), dau_van_tay=van_tay)
    if da_luu:
        return {"van_ban": da_luu["van_ban"], "nguon": "ai", "ngay": dv.chuoi_ngay(hn), "han_muc": _han_muc(tk)}
    het = _tieu_luot_ai(tk)
    if het:
        return {"van_ban": mau, "nguon": "mau", "loi": het, "ngay": dv.chuoi_ngay(hn), "han_muc": _han_muc(tk)}
    try:
        kq = tlw.viet_lai("Viết bản tin buổi sáng cho người quản lý kho: tối đa 6 gạch đầu dòng, việc gấp nhất trước, câu cuối động viên ngắn.",
                          so_lieu, mau)
    finally:
        _ghi_token_ai(tk)
    if kq["nguon"] == "ai":
        for cu in p.tim("ban_tin"):                                 # giữ mọi bản của HÔM NAY: số liệu quay về như cũ thì dùng lại
            if cu.get("ngay") != dv.chuoi_ngay(hn):
                p.xoa("ban_tin", ngay=cu.get("ngay"))
        p.them("ban_tin", {"ngay": dv.chuoi_ngay(hn), "dau_van_tay": van_tay, "van_ban": kq["van_ban"]})
    return dict(kq, ngay=dv.chuoi_ngay(hn), han_muc=_han_muc(tk))


@app.get("/api/ai/trang-thai")
def ai_trang_thai(tk=Depends(tai_khoan)):
    san_sang, mo_hinh = gt.trang_thai()
    co_goi = tk["vai_tro"] == "quan_tri" or (tk["vai_tro"] == "chu_kho" and gdv.co_quyen(khach_cua(tk), "ai", dv.hom_nay()))
    # Hạn mức để NGƯỜI DÙNG thấy ngay trong bảng trợ lý, không phải vào màn hình Gói mới biết. Admin dùng AI của bên bán
    # dịch vụ nên không có hạn mức theo gói.
    han_muc = gdv.muc_dung_ai(kho(), khach_cua(tk), dv.hom_nay()) if tk["vai_tro"] == "chu_kho" else None
    return {"san_sang": san_sang, "mo_hinh": mo_hinh if san_sang else None, "co_trong_goi": co_goi, "han_muc": dv.sach(han_muc) if han_muc else None}


@app.post("/api/ai/chat")
def ai_chat(request: Request, d: dict = Body(...), tk=Depends(dung("ai"))):
    k = khach_cua(tk)
    if not str(d.get("cau_hoi") or "").strip():                 # không hỏi gì: không gọi AI, không trừ lượt, không ghi token
        return {"san_sang": True, "tra_loi": "Bạn muốn hỏi gì?", "de_xuat": [], "han_muc": _han_muc(tk)}
    het = _tieu_luot_ai(tk)
    if het:
        return {"san_sang": False, "loi": het, "han_muc": dv.sach(gdv.muc_dung_ai(kho(), k, dv.hom_nay()))}
    cong_cu = cc.CongCuKho(pv(tk), dv.hom_nay(), tk["ten"], k["ten"], _goc_url(request))
    boi_canh = f"Kho: {k['ten']} (ngành {nganh.lay(k.get('nganh'))['ten']}). Người dùng: {tk['ten']}."
    try:
        kq = tlw.tro_ly("kho", d.get("lich_su") or [], d.get("cau_hoi"), cong_cu.thuc_thi, boi_canh, dv.chuoi_ngay(dv.hom_nay()))
    finally:
        _ghi_token_ai(tk)
    return dict(kq, han_muc=dv.sach(gdv.muc_dung_ai(kho(), k, dv.hom_nay())))      # lượt vừa hỏi đã trừ: bảng trợ lý cập nhật ngay


@app.post("/api/ai/giai-thich")
def ai_giai_thich(d: dict = Body(...), tk=Depends(dung("ai"))):
    ct = chi_tiet(str(d.get("ma")), None, tk)
    k = ct["ket_qua"]
    if not k.get("co_du_lieu"):
        raise dv.LoiNhap("Mặt hàng này chưa có số liệu để giải thích.")
    het = _tieu_luot_ai(tk)
    if het:
        raise gdv.LoiGoi(het)
    giu = ["ten", "don_vi", "ton_kho", "hang_dang_ve", "ss", "rop", "csl", "L", "so_luong_dat", "q", "rang_buoc", "tien_dat",
           "ngay_dat_muon_nhat", "so_ngay_du_ban", "xac_suat_het_hang", "luong_co_the_het_han", "tien_co_the_mat", "ban_7_ngay",
           "cau_tinh_trang", "cau_viec", "cau_ly_do", "ten_mo_hinh"]
    try:
        kq = gt.giai_thich({"khuyen_nghi": {x: k.get(x) for x in giu}, "du_lieu_mo_phong": True})
    finally:
        _ghi_token_ai(tk)
    return dict(kq, han_muc=_han_muc(tk))


# ------------------------------------------------------------------ quản trị (admin)
@app.get("/api/quan-tri/khach")
def qt_khach(tk=Depends(QUAN_TRI)):
    hn = dv.hom_nay()
    return {"hom_nay": dv.chuoi_ngay(hn), "khach": gdv.ds_khach(kho(), hn), "thong_ke": gdv.thong_ke(kho(), hn),
            "goi": [{"ma": g["ma"], "ten": g["ten"]} for g in gdv.bang_gia()], "noi_luu": kho().mo_ta()}


@app.get("/api/quan-tri/tong-quan")
def qt_tong_quan(tk=Depends(QUAN_TRI)):
    return gdv.bao_cao_tong(kho(), dv.hom_nay())


@app.get("/api/quan-tri/du-lieu")
def qt_du_lieu(tk=Depends(QUAN_TRI)):
    return gdv.du_lieu_khach(kho(), dv.hom_nay())


@app.post("/api/quan-tri/khach/{ma_kho}/gia-han")
def qt_gia_han(ma_kho: str, d: dict = Body(...), tk=Depends(QUAN_TRI)):
    hn = dv.hom_nay()
    moi = gdv.gia_han(kho(), ma_kho, d.get("so_thang"), hn, d.get("goi") or None)
    k = kho().tim_mot("khach", ma_kho=ma_kho)
    nk.ghi(kho(), ma_kho, nk.nguoi(tk), "gia_han_tay", f"Gia hạn tay {k['ten']}: gói {gdv.GOI[k['goi']]['ten']}, hạn mới {dv.ngay_vn(moi)}", hn)
    tbao.gui(kho(), "kho", "Gói dịch vụ đã được gia hạn", f"Gói {gdv.GOI[k['goi']]['ten']}, hạn mới {dv.ngay_vn(moi)}.", "goi", hn,
             ma_kho=ma_kho, nguoi_gui=tk["ten"])
    return {"ngay_het_han": moi}


@app.post("/api/quan-tri/khach/{ma_kho}/da-nhac")
def qt_da_nhac(ma_kho: str, tk=Depends(QUAN_TRI)):
    gdv.ghi_da_nhac(kho(), ma_kho, dv.hom_nay())
    return {"ok": True}


@app.post("/api/quan-tri/khach/{ma_kho}/soan-nhac")
def qt_soan_nhac(ma_kho: str, tk=Depends(QUAN_TRI)):
    k = next((x for x in gdv.ds_khach(kho(), dv.hom_nay()) if x["ma_kho"] == ma_kho), None)
    if not k:
        raise dv.LoiNhap("Không tìm thấy khách.")
    so_lieu = {x: k[x] for x in ("ten", "chu", "ten_goi", "ngay_het_han", "con_ngay")}
    so_lieu["gia"] = {g["ten"]: g["gia_thang"] for g in gdv.bang_gia() if g["mua_duoc"]}
    return tlw.viet_lai("Viết tin nhắn Zalo nhắc khách gia hạn gói dịch vụ: lịch sự, ngắn, không ép buộc.", so_lieu,
                        cc.tin_nhac_gia_han_mau(k))


@app.get("/api/quan-tri/thanh-toan")
def qt_thanh_toan(tk=Depends(QUAN_TRI)):
    return {"yeu_cau": gdv.ds_yeu_cau(kho()), "lien_he": gdv.ds_lien_he(kho())}


@app.post("/api/quan-tri/thanh-toan/{ma}/xac-nhan")
def qt_xac_nhan(ma: str, tk=Depends(QUAN_TRI)):
    hn = dv.hom_nay()
    moi = gdv.xac_nhan_thanh_toan(kho(), ma, hn)
    yc = kho().tim_mot("yeu_cau_thanh_toan", ma=ma)
    ten_goi = gdv.GOI[yc["goi"]]["ten"]
    nk.ghi(kho(), yc["ma_kho"], nk.nguoi(tk), "xac_nhan_thanh_toan",
           f"Xác nhận đã nhận {_sl(yc['so_tien'], 'đ')} (mã {ma}): gói {ten_goi} {yc['so_thang']} tháng, hạn mới {dv.ngay_vn(moi)}", hn)
    tbao.gui(kho(), "kho", f"Gói {ten_goi} đã được kích hoạt", f"Đã nhận {_sl(yc['so_tien'], 'đ')} (mã {ma}). Hạn mới: {dv.ngay_vn(moi)}.",
             "goi", hn, ma_kho=yc["ma_kho"], nguoi_gui=tk["ten"], lien_ket="#/goi")
    return {"ngay_het_han": moi}


@app.post("/api/quan-tri/thanh-toan/{ma}/tu-choi")
def qt_tu_choi(ma: str, d: dict = Body(default={}), tk=Depends(QUAN_TRI)):
    hn = dv.hom_nay()
    gdv.tu_choi_thanh_toan(kho(), ma, d.get("ly_do"), hn)
    yc = kho().tim_mot("yeu_cau_thanh_toan", ma=ma)
    nk.ghi(kho(), yc["ma_kho"], nk.nguoi(tk), "tu_choi_thanh_toan", f"Từ chối yêu cầu {ma}: {yc.get('ly_do') or 'không ghi lý do'}", hn)
    tbao.gui(kho(), "kho", "Yêu cầu thanh toán bị từ chối", f"Mã {ma}. Lý do: {yc.get('ly_do') or 'không ghi'}.", "thanh_toan", hn,
             ma_kho=yc["ma_kho"], nguoi_gui=tk["ten"], lien_ket="#/goi")
    return {"ok": True}


@app.get("/api/quan-tri/tai-khoan")
def qt_tai_khoan(tk=Depends(QUAN_TRI)):
    return {"kho": phe_duyet.ds_tai_khoan(kho(), dv.hom_nay()), "ten_trang_thai": phe_duyet.TEN_TRANG_THAI}


@app.post("/api/quan-tri/tai-khoan/{ma_kho}/{viec}")
def qt_doi_trang_thai(ma_kho: str, viec: str, d: dict = Body(default={}), tk=Depends(QUAN_TRI)):
    return {"trang_thai_duyet": phe_duyet.doi_trang_thai(kho(), tk, ma_kho, viec.replace("-", "_"), d.get("ly_do"), dv.hom_nay())}


@app.post("/api/quan-tri/thong-bao")
def qt_gui_thong_bao(d: dict = Body(...), tk=Depends(QUAN_TRI)):
    return tbao.admin_gui(kho(), tk, d, dv.hom_nay())


@app.get("/api/quan-tri/thong-bao/da-gui")
def qt_thong_bao_da_gui(tk=Depends(QUAN_TRI)):
    return {"thong_bao": tbao.da_gui(kho()), "kho": [{"ma_kho": k["ma_kho"], "ten": k["ten"]} for k in kho().tim("khach")]}


@app.get("/api/quan-tri/hoat-dong")
def qt_hoat_dong(nguon: str | None = None, ma_kho: str | None = None, tk=Depends(QUAN_TRI)):
    return tbao.hoat_dong(kho(), nguon, ma_kho)


@app.get("/api/quan-tri/kiem-tra")
def qt_kiem_tra(tk=Depends(QUAN_TRI)):
    return dict(kt.xem(kho()), gio_tu_dong=int(os.environ.get("SMARTSTOCK_GIO_KIEM_TRA", "21")))


@app.post("/api/quan-tri/kiem-tra/chay")
def qt_chay_kiem_tra(tk=Depends(QUAN_TRI)):
    return kt.chay(kho(), dv.hom_nay(), tlw.viet_lai, tk["ten"])


@app.post("/api/quan-tri/kiem-tra/nhac")
def qt_nhac_kho(d: dict = Body(...), tk=Depends(QUAN_TRI)):
    """Nhắc lại một điểm của Kiểm tra cuối ngày cho kho (và chủ sạp liên quan). Thân {ngay, ma}."""
    return kt.nhac(kho(), tk, d.get("ngay"), d.get("ma"), dv.hom_nay())


@app.post("/api/quan-tri/lien-he/{ma}/da-xu-ly")
def qt_lien_he(ma: str, tk=Depends(QUAN_TRI)):
    gdv.xu_ly_lien_he(kho(), ma)
    return {"ok": True}


@app.post("/api/quan-tri/ai/chat")
def qt_ai_chat(d: dict = Body(...), tk=Depends(QUAN_TRI)):
    cong_cu = cc.CongCuQuanTri(kho(), dv.hom_nay())
    return tlw.tro_ly("quan_tri", d.get("lich_su") or [], d.get("cau_hoi"), cong_cu.thuc_thi, f"Admin: {tk['ten']}.",
                      dv.chuoi_ngay(dv.hom_nay()))


# ------------------------------------------------------------------ cổng nhà cung cấp (liên kết = chìa khoá)
@app.get("/api/ncc/{ma_lien_ket}")
def ncc_xem(ma_lien_ket: str):
    return dv.don_cho_ncc(kho(), ma_lien_ket)


@app.post("/api/ncc/{ma_lien_ket}/xac-nhan")
def ncc_xac_nhan(ma_lien_ket: str, d: dict = Body(...)):
    dv.ncc_xac_nhan(kho(), ma_lien_ket, d.get("ngay_giao"), d.get("ghi_chu"))
    don = kho().tim_mot("don_hang", ma_lien_ket=ma_lien_ket)
    ten_ncc = (kho().tim_mot("nha_cung_cap", ma_kho=don["ma_kho"], ma=don["ma_ncc"]) or {}).get("ten", "Nhà cung cấp")
    ch = sorted({(kho().tim_mot("mat_hang", ma_kho=don["ma_kho"], ma=x["ma_mat_hang"]) or {}).get("ma_chu_hang") for x in don["dong"]} - {None})
    cau = (f"{ten_ncc} xác nhận đơn đặt ngày {dv.ngay_vn(don['ngay_dat'])}, giao ngày {dv.ngay_vn(don['ngay_giao_du_kien'])}"
           + (f" · lời nhắn: {don.get('ghi_chu_ncc')}" if don.get("ghi_chu_ncc") else ""))
    nk.ghi(kho(), don["ma_kho"], {"ten_nguoi": ten_ncc, "vai_tro": "nha_cung_cap"}, "ncc_xac_nhan", cau, dv.hom_nay(), cac_chu_hang=ch,
           mo_ta_rieng={c: cau for c in ch}, chi_tiet={"ma_don": don["ma"]})          # câu này không kể hàng của ai: chủ sạp nào cũng đọc được
    tbao.gui(kho(), "kho", f"{ten_ncc} đã xác nhận đơn", f"Giao ngày {dv.ngay_vn(don['ngay_giao_du_kien'])}"
             + (f" · lời nhắn: {don.get('ghi_chu_ncc')}" if don.get("ghi_chu_ncc") else ""), "don", dv.hom_nay(), ma_kho=don["ma_kho"],
             nguoi_gui=ten_ncc, nguon="nha_cung_cap", lien_ket="#/don")
    return dv.don_cho_ncc(kho(), ma_lien_ket)


# ------------------------------------------------------------------ giao diện web (file tĩnh)
@app.get("/")
def trang_chu():
    return FileResponse(os.path.join(THU_MUC_WEB, "index.html"), headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=THU_MUC_WEB), name="web")
