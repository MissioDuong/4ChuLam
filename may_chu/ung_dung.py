# -*- coding: utf-8 -*-
"""
MÁY CHỦ SmartStock AI (FastAPI): điểm vào của ứng dụng web.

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
  /api/so-ban, /api/doanh-so/tai-len, /api/lo-hang          nhập liệu              (người quản lý kho)
  /api/don-hang...                                          đơn hàng               (người quản lý kho, gói Nâng cao)
  /api/ban-tin, /api/ai/..., /api/nhan-dien                 bản tin + trợ lý AI    (người quản lý kho)
  /api/quan-tri/tong-quan                                   thu nhập bán dịch vụ, gia hạn, lượt AI (admin)
  /api/quan-tri/du-lieu                                     dữ liệu từng kho và từng chủ hàng để lọc / sắp xếp (admin, chỉ đếm)
  /api/quan-tri/...                                         khách, thanh toán, liên hệ, trợ lý AI (admin)
  /api/ncc/{liên kết}                                       cổng nhà cung cấp      (không cần tài khoản)

Quyền theo gói (goi_dich_vu): gói hết hạn → mọi thao tác GHI của người quản lý kho bị chặn (trừ mua gói, đổi mật khẩu);
tính năng không có trong gói → 403 kèm {"loi", "can_nang_cap": true}.
"""
import base64
import os

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from tinh_toan import nganh
from tro_ly_ai import nhan_dien as nd
from tro_ly_ai import tro_ly_web as tlw

from . import cong_cu_ai as cc
from . import dich_vu as dv
from . import du_lieu_mau, xac_thuc
from . import goi_dich_vu as gdv
from .kho_du_lieu import PhamVi, mo_kho

THU_MUC_WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

app = FastAPI(title="SmartStock AI", docs_url="/api/docs", openapi_url="/api/openapi.json")
_kho = None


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
    return JSONResponse({"loi": str(e)}, status_code=400)


def _token(authorization):
    return authorization.removeprefix("Bearer ").strip()


def tai_khoan(authorization: str = Header(default="")):
    tk = xac_thuc.nguoi_dung(kho(), _token(authorization))
    if not tk:
        raise HTTPException(401, "Chưa đăng nhập hoặc phiên đã hết.")
    return tk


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
                     "con_ngay": goi["con_ngay"], "nganh": khach.get("nganh"), "ten_nganh": g["ten"], "nganh_minh_hoa": g["minh_hoa"]}
        ra["goi"] = dict(goi, luot_ai=gdv.luot_ai(kho(), khach, dv.hom_nay()),
                         so_chu_hang=len(gdv.chu_hang_dang_gui(PhamVi(kho(), khach["ma_kho"]))))
    return ra


def _vao(tk_token):
    token, tk = tk_token
    return {"token": token, "tai_khoan": _thong_tin(tk)}


@app.get("/api/demo")
def demo():
    """Tài khoản mẫu cho trang đăng nhập user (không có admin) + ngành để chọn khi đăng ký."""
    return {"tai_khoan": xac_thuc.ds_tai_khoan_demo(kho()), "mat_khau_demo": du_lieu_mau.MAT_KHAU_DEMO if xac_thuc.che_do_demo() else None,
            "nganh": [{"ma": m, "ten": g["ten"]} for m, g in nganh.GOI.items()], "noi_luu": kho().mo_ta(),
            "ngay_dung_thu": gdv.NGAY_DUNG_THU}


@app.post("/api/dang-nhap")
def dang_nhap(d: dict = Body(...)):
    return _vao(xac_thuc.dang_nhap(kho(), d.get("dinh_danh"), d.get("mat_khau"), "user"))


@app.post("/api/quan-tri/dang-nhap")
def qt_dang_nhap(d: dict = Body(...)):
    return _vao(xac_thuc.dang_nhap(kho(), d.get("dinh_danh"), d.get("mat_khau"), "quan_tri"))


@app.post("/api/dang-ky")
def dang_ky(d: dict = Body(...)):
    xac_thuc.dang_ky_quan_ly_kho(kho(), d, dv.hom_nay())
    return _vao(xac_thuc.dang_nhap(kho(), d.get("dinh_danh"), d.get("mat_khau"), "user"))


@app.get("/api/ma-moi/{ma}/kiem-tra")
def kiem_tra_ma_moi(ma: str):
    m, khach = xac_thuc.xem_ma_moi(kho(), ma, dv.hom_nay())
    return {"ten_kho": khach.get("ten", ""), "ten_chu_hang": m["ten_chu_hang"]}


@app.post("/api/dang-ky-chu-hang")
def dang_ky_chu_hang(d: dict = Body(...)):
    xac_thuc.dang_ky_chu_hang(kho(), d, dv.hom_nay())
    return _vao(xac_thuc.dang_nhap(kho(), d.get("dinh_danh"), d.get("mat_khau"), "user"))


@app.get("/api/toi")
def toi(tk=Depends(tai_khoan)):
    return _thong_tin(tk)


@app.post("/api/doi-mat-khau")
def doi_mat_khau(d: dict = Body(...), tk=Depends(tai_khoan)):
    xac_thuc.doi_mat_khau(kho(), tk, d.get("mat_khau_cu"), d.get("mat_khau_moi"))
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
    return {"ok": True}


@app.get("/api/goi-cua-toi")
def goi_cua_toi(tk=Depends(CHU_KHO)):
    k = khach_cua(tk)
    goi = dict(gdv.thong_tin(k, dv.hom_nay()), luot_ai=gdv.luot_ai(kho(), k, dv.hom_nay()), so_chu_hang=len(gdv.chu_hang_dang_gui(pv(tk))))
    return {"goi": goi, "yeu_cau": gdv.yeu_cau_cua_toi(pv(tk)),
            "chuyen_khoan": gdv.thong_tin_chuyen_khoan()}


@app.post("/api/goi-cua-toi/yeu-cau")
def tao_yeu_cau(d: dict = Body(...), tk=Depends(CHU_KHO)):
    return gdv.tao_yeu_cau(pv(tk), d.get("goi"), d.get("so_thang"), dv.hom_nay())


@app.post("/api/goi-cua-toi/yeu-cau/{ma}/huy")
def huy_yeu_cau(ma: str, tk=Depends(CHU_KHO)):
    gdv.huy_yeu_cau(pv(tk), ma)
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
    return dv.chi_tiet(p, ma, dv.hom_nay(), csl)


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
                    "mac_dinh": g["mac_dinh"], "nganh": {"ten": g["ten"], "rang_buoc": g["rang_buoc"], "minh_hoa": g["minh_hoa"],
                                                         "su_kien": list(g["su_kien"])}})


def _crud(duong, luu, xoa, kiem_them=None):
    @app.post(f"/api/{duong}", name=f"them_{duong}")
    def them(d: dict = Body(...), tk=Depends(ghi())):
        if kiem_them:
            kiem_them(pv(tk), khach_cua(tk), dv.hom_nay(), d)
        return {"ma": luu(pv(tk), d)}

    @app.put(f"/api/{duong}/{{ma}}", name=f"sua_{duong}")
    def sua(ma: str, d: dict = Body(...), tk=Depends(ghi())):
        if kiem_them:
            kiem_them(pv(tk), khach_cua(tk), dv.hom_nay(), d, ma)
        return {"ma": luu(pv(tk), d, ma)}

    @app.delete(f"/api/{duong}/{{ma}}", name=f"xoa_{duong}")
    def xoa_(ma: str, tk=Depends(ghi())):
        xoa(pv(tk), ma)
        return {"ok": True}


_crud("mat-hang", dv.luu_mat_hang, dv.xoa_mat_hang, gdv.kiem_them_mat_hang)
_crud("nha-cung-cap", dv.luu_nha_cung_cap, dv.xoa_nha_cung_cap)
_crud("chu-hang", dv.luu_chu_hang, dv.xoa_chu_hang)


@app.get("/api/ma-moi")
def ds_ma_moi(tk=Depends(CHU_KHO)):
    return {"ma_moi": xac_thuc.ds_ma_moi(pv(tk), dv.hom_nay()), "ngay_hieu_luc": xac_thuc.NGAY_MA_MOI}


@app.post("/api/ma-moi")
def tao_ma_moi(d: dict = Body(...), tk=Depends(ghi("chu_hang"))):
    return {"ma": xac_thuc.tao_ma_moi(pv(tk), d.get("ma_chu_hang"), dv.hom_nay())}


@app.delete("/api/ma-moi/{ma}")
def thu_hoi_ma_moi(ma: str, tk=Depends(CHU_KHO)):
    xac_thuc.thu_hoi_ma_moi(pv(tk), ma)
    return {"ok": True}


# ------------------------------------------------------------------ nhập liệu (người quản lý kho)
@app.get("/api/so-ban")
def so_ban(ngay: str | None = None, tk=Depends(CHU_KHO)):
    ngay = ngay or dv.chuoi_ngay(dv.hom_nay())
    return {"ngay": ngay, "dong": dv.so_ban_ngay(pv(tk), ngay)}


@app.post("/api/so-ban")
def ghi_so_ban(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    n = dv.ghi_so_ban(pv(tk), d.get("ngay") or dv.hom_nay(), d.get("dong") or [], dv.hom_nay(), d.get("tru_ton", True))
    return {"so_dong": n}


@app.post("/api/doanh-so/tai-len")
def tai_len(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    try:
        du_lieu = base64.b64decode(d.get("noi_dung_b64") or "")
    except Exception:                                        # noqa: BLE001
        raise dv.LoiNhap("Không đọc được file tải lên.") from None
    return dv.sach(dv.tai_len_doanh_so(pv(tk), d.get("ten_file"), du_lieu))


@app.get("/api/lo-hang")
def lo_hang(tk=Depends(CHU_KHO)):
    p, hn = pv(tk), dv.hom_nay()
    ten = {m["ma"]: m for m in p.tim("mat_hang")}
    return [dict(b, ten=ten[b["ma_mat_hang"]]["ten"], don_vi=ten[b["ma_mat_hang"]]["don_vi"],
                 con_ngay=(dv.doc_ngay(b["han_su_dung"]) - hn).days) for b in dv.lo_cua(p) if b["ma_mat_hang"] in ten]


@app.post("/api/lo-hang")
def them_lo(d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    return {"ma": dv.them_lo(pv(tk), d, dv.hom_nay())}


@app.put("/api/lo-hang/{ma}")
def sua_lo(ma: str, d: dict = Body(...), tk=Depends(ghi("nhap_lieu"))):
    dv.sua_lo(pv(tk), ma, d.get("so_luong"))
    return {"ok": True}


# ------------------------------------------------------------------ đơn hàng (người quản lý kho, gói có "don_hang")
@app.get("/api/don-hang")
def don_hang(tk=Depends(CHU_KHO)):
    return dv.sach(dv.ds_don(pv(tk), dv.hom_nay()))


@app.post("/api/don-hang/tao-nhap")
def tao_don_nhap(tk=Depends(ghi("don_hang"))):
    return {"so_don": dv.tao_don_nhap(pv(tk), dv.hom_nay())}


@app.put("/api/don-hang/{ma}")
def sua_don(ma: str, d: dict = Body(...), tk=Depends(ghi("don_hang"))):
    dv.sua_don(pv(tk), ma, d.get("so_luong") or {})
    return {"ok": True}


@app.post("/api/don-hang/{ma}/dat")
def dat_don(ma: str, tk=Depends(ghi("don_hang"))):
    return dv.dat_don(pv(tk), ma, dv.hom_nay())


@app.post("/api/don-hang/{ma}/nhan")
def nhan_don(ma: str, d: dict = Body(default={}), tk=Depends(ghi("don_hang"))):
    dv.nhan_don(pv(tk), ma, d.get("ngay_ve"), dv.hom_nay())
    return {"ok": True}


@app.post("/api/don-hang/{ma}/huy")
def huy_don(ma: str, tk=Depends(ghi("don_hang"))):
    dv.huy_don(pv(tk), ma)
    return {"ok": True}


def _tieu_luot_ai(tk):
    """Trừ một lượt AI của kho nếu AI đang dùng được. Trả về câu báo hết lượt (str) hoặc None nếu còn lượt / không có AI."""
    if not nd.trang_thai()[0]:
        return None                                            # không có khoá: chỗ gọi tự dùng câu mẫu, không tính lượt
    try:
        gdv.tieu_luot_ai(kho(), khach_cua(tk), dv.hom_nay())
    except gdv.LoiGoi as x:
        return str(x)
    return None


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
        return {"van_ban": mau, "nguon": "mau", "loi": het}
    so_lieu = {"nha_cung_cap": d["ten_ncc"], "nguoi_gui": tk["ten"], "cua_hang": k["ten"], "ngay_dat": d["ngay_dat"],
               "hang": [{"ten": x["ten"], "so_luong": x["so_luong"], "don_vi": x.get("don_vi")} for x in d["dong"]], "lien_ket": lk}
    return tlw.viet_lai("Viết tin nhắn Zalo đặt hàng lịch sự, ngắn, gửi nhà cung cấp; giữ nguyên danh sách hàng, số lượng và liên kết.",
                        so_lieu, mau)


# ------------------------------------------------------------------ bản tin + AI (người quản lý kho)
@app.get("/api/ban-tin")
def ban_tin(tk=Depends(CHU_KHO)):
    """Bản tin việc cần làm hôm nay. Câu mẫu luôn có; gói có AI thì AI viết lại (lưu theo nội dung để khỏi gọi lại)."""
    p, hn, k = pv(tk), dv.hom_nay(), khach_cua(tk)
    tq = dv.tong_quan(p, hn)
    mau = cc.ban_tin_mau(tq)
    if not gdv.co_quyen(k, "ai", hn):
        return {"van_ban": mau, "nguon": "mau", "ngay": dv.chuoi_ngay(hn)}
    so_lieu = {"kpi": tq["kpi"], "su_kien": tq["su_kien"],
               "viec": [{"ten": m["ten"], "viec": m["cau_viec"], "ly_do": m["cau_ly_do"]} for m in tq["mat_hang"]
                        if m.get("co_du_lieu") and m["mau"] in ("do", "cam")][:8]}
    van_tay = cc.dau_van_tay(so_lieu)
    da_luu = p.tim_mot("ban_tin", ngay=dv.chuoi_ngay(hn), dau_van_tay=van_tay)
    if da_luu:
        return {"van_ban": da_luu["van_ban"], "nguon": "ai", "ngay": dv.chuoi_ngay(hn)}
    het = _tieu_luot_ai(tk)
    if het:
        return {"van_ban": mau, "nguon": "mau", "loi": het, "ngay": dv.chuoi_ngay(hn)}
    kq = tlw.viet_lai("Viết bản tin buổi sáng cho người quản lý kho: tối đa 6 gạch đầu dòng, việc gấp nhất trước, câu cuối động viên ngắn.",
                      so_lieu, mau)
    if kq["nguon"] == "ai":
        p.xoa("ban_tin", ngay=dv.chuoi_ngay(hn))
        p.them("ban_tin", {"ngay": dv.chuoi_ngay(hn), "dau_van_tay": van_tay, "van_ban": kq["van_ban"]})
    return dict(kq, ngay=dv.chuoi_ngay(hn))


@app.get("/api/ai/trang-thai")
def ai_trang_thai(tk=Depends(tai_khoan)):
    san_sang, mo_hinh = nd.trang_thai()
    co_goi = tk["vai_tro"] == "quan_tri" or (tk["vai_tro"] == "chu_kho" and gdv.co_quyen(khach_cua(tk), "ai", dv.hom_nay()))
    return {"san_sang": san_sang, "mo_hinh": mo_hinh if san_sang else None, "co_trong_goi": co_goi}


@app.post("/api/ai/chat")
def ai_chat(request: Request, d: dict = Body(...), tk=Depends(dung("ai"))):
    k = khach_cua(tk)
    if str(d.get("cau_hoi") or "").strip():
        het = _tieu_luot_ai(tk)
        if het:
            return {"san_sang": False, "loi": het}
    cong_cu = cc.CongCuKho(pv(tk), dv.hom_nay(), tk["ten"], k["ten"], _goc_url(request))
    boi_canh = f"Kho: {k['ten']} (ngành {nganh.lay(k.get('nganh'))['ten']}). Người dùng: {tk['ten']}."
    return tlw.tro_ly("kho", d.get("lich_su") or [], d.get("cau_hoi"), cong_cu.thuc_thi, boi_canh, dv.chuoi_ngay(dv.hom_nay()))


@app.post("/api/nhan-dien")
def nhan_dien(d: dict = Body(...), tk=Depends(dung("ai"))):
    het = _tieu_luot_ai(tk)
    if het:
        raise gdv.LoiGoi(het)
    danh_muc = [{"ma": m["ma"], "ten": m["ten"]} for m in pv(tk).tim("mat_hang")]
    return nd.nhan_dien(str(d.get("anh_b64") or ""), str(d.get("mime") or "image/jpeg"), danh_muc)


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
    return nd.giai_thich({"khuyen_nghi": {x: k.get(x) for x in giu}, "du_lieu_mo_phong": True})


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
    return {"ngay_het_han": gdv.gia_han(kho(), ma_kho, d.get("so_thang"), dv.hom_nay(), d.get("goi") or None)}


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
    return {"ngay_het_han": gdv.xac_nhan_thanh_toan(kho(), ma, dv.hom_nay())}


@app.post("/api/quan-tri/thanh-toan/{ma}/tu-choi")
def qt_tu_choi(ma: str, d: dict = Body(default={}), tk=Depends(QUAN_TRI)):
    gdv.tu_choi_thanh_toan(kho(), ma, d.get("ly_do"), dv.hom_nay())
    return {"ok": True}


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
    return dv.don_cho_ncc(kho(), ma_lien_ket)


# ------------------------------------------------------------------ giao diện web (file tĩnh)
@app.get("/")
def trang_chu():
    return FileResponse(os.path.join(THU_MUC_WEB, "index.html"), headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=THU_MUC_WEB), name="web")
