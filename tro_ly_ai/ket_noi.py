# -*- coding: utf-8 -*-
"""
KẾT NỐI DỊCH VỤ AI (OpenAI) dùng chung cho tro_ly_web.py và giai_thich.py: đọc khoá, tạo client, đổi lỗi sang tiếng Việt.

Khoá đọc từ biến môi trường OPENAI_API_KEY (mô hình: OPENAI_MODEL), hoặc file .streamlit/secrets.toml ở thư mục gốc dự án
(tên thư mục giữ từ bản cũ để khoá đang đặt sẵn vẫn dùng được; file này không đưa lên git). Không bao giờ in khoá ra.
"""
import os
import threading

THU_MUC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục gốc dự án
MO_HINH_MAC_DINH = "gpt-4o-mini"        # mô hình rẻ: chi phí mỗi lượt ~30 đ (đặc tả mục 6.3)


# ĐẾM TOKEN THẬT ĐÃ DÙNG của một lượt AI, để may_chu trừ vào hạn mức token của gói. Mỗi yêu cầu web chạy trên một
# luồng riêng nên bộ đếm để theo luồng: hai người dùng hỏi cùng lúc không cộng nhầm của nhau.
_DEM = threading.local()


def dat_lai_token():
    """Bắt đầu đếm cho MỘT lượt dùng AI (gọi ngay trước khi vào lượt)."""
    _DEM.token = 0


def ghi_token(r):
    """Cộng token của một lần gọi OpenAI (r.usage) vào lượt đang đếm. Lượt có gọi công cụ thì cộng nhiều lần."""
    u = getattr(r, "usage", None)
    try:
        so = int(getattr(u, "total_tokens", 0) or 0)
    except (TypeError, ValueError):
        so = 0
    _DEM.token = getattr(_DEM, "token", 0) + so


def token_da_dung():
    """Số token lượt hiện tại đã dùng (0 nếu chưa gọi dịch vụ AI lần nào)."""
    return int(getattr(_DEM, "token", 0))


def doc_cau_hinh():
    """Trả về (api_key hoặc None, tên mô hình)."""
    key, mo_hinh = os.environ.get("OPENAI_API_KEY"), os.environ.get("OPENAI_MODEL")
    for duong in (os.path.join(THU_MUC, ".streamlit", "secrets.toml"), os.path.join(os.getcwd(), ".streamlit", "secrets.toml")):
        if (key and mo_hinh) or not os.path.exists(duong):
            continue
        try:
            import tomllib
            with open(duong, "rb") as f:
                cfg = tomllib.load(f)
            key = key or cfg.get("OPENAI_API_KEY")
            mo_hinh = mo_hinh or cfg.get("OPENAI_MODEL")
        except Exception:                                     # noqa: BLE001  (file hỏng thì coi như chưa có khoá)
            pass
    return key, mo_hinh or MO_HINH_MAC_DINH


def tao_client(api_key):
    from openai import OpenAI
    return OpenAI(api_key=api_key, timeout=60)


def loi_than_thien(e):
    """Đổi lỗi API thành câu tiếng Việt dễ hiểu."""
    ten, s = type(e).__name__, str(e)
    if "insufficient_quota" in s or "no credits" in s.lower() or "quota" in s.lower():
        return ("Tài khoản OpenAI đã **hết tín dụng**. Vào https://platform.openai.com/settings/organization/billing "
                "để nạp thêm, rồi thử lại. Các chức năng tính toán của ứng dụng vẫn dùng bình thường.")
    if ten == "AuthenticationError" or "invalid_api_key" in s:
        return "API key không hợp lệ hoặc đã bị thu hồi. Kiểm tra lại OPENAI_API_KEY."
    if ten == "NotFoundError" or "model_not_found" in s:
        return "Tài khoản không dùng được mô hình đã chọn. Hãy đặt OPENAI_MODEL khác."
    if ten == "RateLimitError":
        return "OpenAI đang giới hạn tốc độ (gọi quá nhanh). Đợi vài giây rồi thử lại."
    if ten in ("APIConnectionError", "APITimeoutError"):
        return "Không kết nối được tới OpenAI. Kiểm tra mạng internet."
    return f"Lỗi khi gọi AI: {ten}: {s[:200]}"
