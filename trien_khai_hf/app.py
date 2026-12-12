# -*- coding: utf-8 -*-
"""
ĐIỂM VÀO CHO HUGGING FACE SPACES (SDK gradio, phần cứng ZeroGPU).

ZeroGPU chỉ nhận ra hàm @spaces.GPU khi tiến trình Gradio khởi động bằng demo.launch(); nếu ta tự dựng uvicorn thì
Space chết với "No @spaces.GPU function detected during startup". Vì vậy Gradio vẫn được launch(), nhưng ở cổng phụ
127.0.0.1:7861 (chỉ để qua bước kiểm tra đó); cổng 7860, cổng Spaces mở ra ngoài, dành cho uvicorn chạy app thật
(FastAPI + web tĩnh của Bánh Kẹo Chợ). Không gắn FastAPI vào máy chủ của Gradio: Gradio 6 chặn mọi đường dẫn ở middleware.

App KHÔNG dùng GPU (dự báo chạy scikit-learn trên CPU,
phần AI gọi API OpenAI); hàm GPU bên dưới chỉ để qua được bước kiểm tra của ZeroGPU.

Biến môi trường đặt ở Settings → Variables and secrets của Space:
  OPENAI_API_KEY        (secret)  khoá OpenAI cho trợ lý AI
  SMARTSTOCK_MONGO_URI  (secret)  chuỗi kết nối MongoDB Atlas; thiếu thì dữ liệu mất mỗi lần Space khởi động lại
  OPENAI_MODEL          (biến)    gpt-4o hoặc gpt-4o-mini
"""
import os

import spaces              # phải import TRƯỚC gradio (yêu cầu của ZeroGPU)
import gradio as gr
import uvicorn

from may_chu.ung_dung import app as api


@spaces.GPU(duration=5)
def _dung_cho_zerogpu():
    """Không bao giờ được gọi: chỉ để ZeroGPU thấy có hàm GPU lúc khởi động."""
    return "ok"


with gr.Blocks(title="Bánh Kẹo Chợ") as demo:
    gr.Markdown("# 🍬 Bánh Kẹo Chợ\n\n### 👉 [Mở ứng dụng](index.html)\n\n"
                "Gợi ý nhập hàng cho kho bánh kẹo ở chợ: còn bao nhiêu, có cần đặt không, đặt bao nhiêu, muộn nhất ngày nào.\n\n"
                "Tài khoản mẫu: `lan@smartstock.demo` / `demo1234` (quản lý kho) · `hung@smartstock.demo` (chủ hàng).")

if __name__ == "__main__":
    # ZeroGPU chỉ nhận ra hàm @spaces.GPU khi Gradio khởi động, nên vẫn phải gọi launch(); nhưng Gradio 6 chặn mọi
    # đường dẫn ở tầng middleware (chèn route lên đầu không ăn thua), vì thế đẩy nó sang cổng phụ trong máy.
    # Cổng 7860 — cổng Spaces mở ra ngoài — dành cho FastAPI của Bánh Kẹo Chợ.
    demo.launch(server_name="127.0.0.1", server_port=7861, prevent_thread_lock=True, quiet=True)
    uvicorn.run(api, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
