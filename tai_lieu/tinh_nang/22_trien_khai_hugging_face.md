# Đưa app lên Hugging Face Spaces (ZeroGPU)

> **Ai dùng:** người phát triển / nhóm vận hành khi đưa bản demo lên mạng · **Gói cần:** không · **Màn hình:** không có màn hình riêng (Space mở thẳng giao diện web của app)

## Tính năng này làm gì
Thư mục `trien_khai_hf/` chứa điểm vào, danh sách phụ thuộc và header của một **Gradio Space** trên Hugging Face. Tài khoản free chỉ host được
Gradio Space trên phần cứng **ZeroGPU** (CPU Basic và Docker đòi gói PRO), mà ZeroGPU bắt buộc thấy một hàm `@spaces.GPU` lúc `demo.launch()` chạy.
App không dùng GPU, nên `app.py` chỉ khởi động Gradio để qua bước kiểm tra đó, còn cổng Space mở ra ngoài (7860) dành cho FastAPI của app.
Theo `tai_lieu/DU_AN.md` (lịch sử V1.3), bản đã chạy là Space công khai `zuongziy/banh-keo-cho`.

## Cách dùng
1. Space dùng SDK `gradio`, `app_file: app.py` (header YAML trong `README_space.md`, dùng làm `README.md` của Space).
2. Đặt `trien_khai_hf/app.py` làm `app.py` ở gốc repo của Space, cùng chỗ với các gói `may_chu/`, `tinh_toan/`, `tro_ly_ai/`, `web/`
   (`app.py` import `may_chu.ung_dung`) và cả `nghien_cuu/` (dữ liệu mẫu gọi `nghien_cuu.pipeline.sinh_nhu_cau`). Dùng `trien_khai_hf/requirements.txt` làm `requirements.txt` của Space.
3. Ở **Settings → Variables and secrets** của Space đặt:
   - `OPENAI_API_KEY` (secret): khoá OpenAI cho trợ lý AI; không có thì AI trả câu mẫu.
   - `SMARTSTOCK_MONGO_URI` (secret): chuỗi kết nối MongoDB Atlas; thiếu thì dữ liệu mất mỗi lần Space khởi động lại.
   - `OPENAI_MODEL` (biến, không bí mật): tên mô hình (chú thích trong `app.py` gợi ý `gpt-4o` hoặc `gpt-4o-mini`).
4. Space chạy `python app.py`; mở trang Space là thấy giao diện web của app (FastAPI phục vụ `web/index.html` ở `/`).
5. **Đưa bản mới lên** (không có script trong repo): dựng một thư mục tạm ngoài dự án đúng bố cục của Space rồi
   `huggingface_hub.HfApi().upload_folder(repo_id="zuongziy/banh-keo-cho", repo_type="space", folder_path=<thư mục tạm>, delete_patterns=[…])`.
   Bố cục: `trien_khai_hf/app.py` → `app.py` · `trien_khai_hf/requirements.txt` → `requirements.txt` · `trien_khai_hf/README_space.md` → `README.md` ·
   `README.md` của dự án → `README_du_an.md` · `AGENTS.md`, `CLAUDE.md` · các thư mục `may_chu/`, `tinh_toan/`, `tro_ly_ai/`, `web/`, `nghien_cuu/`,
   `du_lieu_thu/`, `tai_lieu/` (chỉ file git đang theo dõi). KHÔNG đưa lên `.streamlit/`, `du_lieu_cua_toi/`, `tests/`, `.git/`.

## Cách hoạt động

```mermaid
flowchart LR
  subgraph SP["Hugging Face Space (ZeroGPU)"]
    A["app.py: import spaces → gradio → uvicorn"] --> G["demo.launch(127.0.0.1:7861)<br/>chỉ để ZeroGPU thấy @spaces.GPU"]
    A --> U["uvicorn.run(may_chu.ung_dung.app, 0.0.0.0:PORT hoặc 7860)"]
  end
  NG["Người dùng"] -->|"cổng 7860 của Space"| U
  U --> DB["MongoDB Atlas (SMARTSTOCK_MONGO_URI)"]
  U --> OA["OpenAI (OPENAI_API_KEY)"]
```

- `import spaces` phải đứng **trước** `import gradio` (yêu cầu của ZeroGPU).
- `_dung_cho_zerogpu` mang `@spaces.GPU(duration=5)`, không bao giờ được gọi: chỉ để ZeroGPU nhận ra có hàm GPU lúc khởi động.
- `demo` là một `gr.Blocks` nhỏ; `demo.launch(server_name="127.0.0.1", server_port=7861, prevent_thread_lock=True, quiet=True)` chạy Gradio ở **cổng phụ trong máy**
  và không giữ luồng chính.
- Sau đó `uvicorn.run(api, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))` chạy app FastAPI thật ở cổng 7860, cổng duy nhất Spaces mở ra ngoài.
- Nơi lưu chọn theo `kho_du_lieu.mo_kho` như ở máy ([21_luu_tru_du_lieu.md](21_luu_tru_du_lieu.md)): có `SMARTSTOCK_MONGO_URI` dùng được thì lưu MongoDB Atlas,
  không thì rơi về file `du_lieu_cua_toi/smartstock.json` trong Space (mất khi Space khởi động lại). Lần đầu trống thì tự nạp dữ liệu mẫu.

**Vì sao không làm cách khác** (theo `tai_lieu/DU_AN.md`, lịch sử "V1.3 web, đưa lên Hugging Face"): chỉ dựng uvicorn mà không gọi `launch()` → ZeroGPU báo
`No @spaces.GPU function detected during startup`; thêm hàm `@spaces.GPU` nhưng vẫn không `launch()` → vẫn không nhận; gắn FastAPI vào máy chủ của Gradio bằng
`mount` (kể cả chèn lên đầu `routes`) → Gradio 6 chặn mọi đường dẫn ở tầng middleware nên bị nuốt hết.

## Quy tắc và ràng buộc
- **Đừng gắn FastAPI vào máy chủ của Gradio** (mount, chèn route): Gradio 6 nuốt mọi đường dẫn ở tầng middleware. Giữ hai máy chủ tách cổng như hiện tại.
- Giữ `import spaces` trước `import gradio`, giữ một hàm `@spaces.GPU` và lời gọi `demo.launch()`.
- **Khoá và chuỗi MongoDB chỉ đặt ở Secrets của Space**, không commit vào repo, không ghi vào tài liệu. Code chỉ lấy khoá qua `tro_ly_ai.ket_noi.doc_cau_hinh()`.
- Dữ liệu mẫu trên Space là giả định minh hoạ (`README_space.md` ghi rõ). Muốn chặn tài khoản demo trên một bản công khai thì đặt `SMARTSTOCK_DEMO=0`.
- `trien_khai_hf/requirements.txt` là danh sách riêng cho Space: như `requirements.txt` gốc nhưng bỏ `pytest`, thêm `gradio`, `spaces`. Thêm thư viện cho app thì sửa cả hai file.

## Dữ liệu
| Biến / file | Loại | Ý nghĩa |
|---|---|---|
| `OPENAI_API_KEY` | secret | Khoá OpenAI |
| `SMARTSTOCK_MONGO_URI` | secret | MongoDB Atlas; thiếu thì dữ liệu không bền |
| `OPENAI_MODEL` | biến | Tên mô hình OpenAI |
| `PORT` | biến (Spaces có thể đặt) | Cổng uvicorn, mặc định 7860 |
| `README_space.md` | file | Header YAML: `title`, `emoji`, `colorFrom`, `colorTo`, `sdk: gradio`, `app_file: app.py`, `pinned`, `short_description` |

## Code
| File | Hàm / hằng | Vai trò |
|---|---|---|
| [`trien_khai_hf/app.py`](../../trien_khai_hf/app.py) | `_dung_cho_zerogpu`, `demo`, khối `__main__` | Điểm vào Space: Gradio ở 127.0.0.1:7861, uvicorn ở 7860 |
| [`trien_khai_hf/requirements.txt`](../../trien_khai_hf/requirements.txt) | | Phụ thuộc của Space |
| [`trien_khai_hf/README_space.md`](../../trien_khai_hf/README_space.md) | header YAML | Cấu hình Space |
| [`may_chu/ung_dung.py`](../../may_chu/ung_dung.py) | `app`, `trang_chu` | App FastAPI được chạy |
| [`may_chu/kho_du_lieu.py`](../../may_chu/kho_du_lieu.py) | `mo_kho` | Chọn MongoDB Atlas hoặc file dự phòng |
| [`tro_ly_ai/ket_noi.py`](../../tro_ly_ai/ket_noi.py) | `doc_cau_hinh` | Đọc `OPENAI_API_KEY`, `OPENAI_MODEL` từ biến môi trường |

## Kiểm thử
- Không có test tự động cho `trien_khai_hf/` (bộ test không cài `gradio`, `spaces`).
- `tests/test_duyet_va_nhap_file.py::test_don_nhap_ghi_duoc_ra_file_json_va_van_nhan_duoc_hang` khoá một lỗi thật gặp trên Space: kho file JSON hỏng mọi lệnh ghi
  khi lưu `pd.Timestamp` (xem [21_luu_tru_du_lieu.md](21_luu_tru_du_lieu.md)).
- Kiểm thủ công sau mỗi lần đưa lên (như ghi trong `DU_AN.md`): `/` trả `index.html`, `/kieu.css` trả `text/css`, `POST /api/dang-nhap` 200, `GET /api/tong-quan` 200.

## Muốn sửa thì
- Đổi cổng, cách khởi động → khối `if __name__ == "__main__"` trong `trien_khai_hf/app.py`.
- Thêm thư viện → `trien_khai_hf/requirements.txt` (và `requirements.txt` gốc nếu app cần).
- Đổi tên, mô tả, biểu tượng Space → header của `README_space.md`.
- Máy chủ Space chạy giờ UTC; app không dựa vào giờ máy chủ: "hôm nay", giờ ghi nhật ký và giờ kiểm tra cuối ngày đều lấy từ
  `dich_vu.bay_gio` (giờ Việt Nam, lệch cố định +7). Cần "bây giờ" ở chỗ mới thì gọi hàm đó, đừng gọi `datetime.now()`.
- Đổi biến môi trường / secret → Settings của Space; cách code đọc chúng: `kho_du_lieu.mo_kho`, `ket_noi.doc_cau_hinh`.

## Giới hạn hiện tại
- Trang Gradio (`demo`, có liên kết "Mở ứng dụng") chỉ chạy ở `127.0.0.1:7861` nên người dùng không bao giờ thấy.
- `app.py` và `README_space.md` ghi thẳng mật khẩu tài khoản demo trong chữ hiển thị; tài liệu này không chép lại.
- Không có MongoDB Atlas thì mọi thay đổi trên Space mất khi Space khởi động lại.
- Chưa có kịch bản tự động chép file lên Space; repo không ghi lại cách chép.
