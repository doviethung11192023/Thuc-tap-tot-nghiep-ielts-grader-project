# NHIỆM VỤ 02b CHO ANTIGRAVITY: Sửa lỗi bảng mã khi in tiếng Việt (nhỏ, khoảng 15 phút)

## Kết quả review nhiệm vụ 02

**Đạt:**
- Công thức Holm, rank-biserial, Wilcoxon (xử lý trường hợp mọi hiệu bằng 0), Friedman và Kendall's W, bootstrap, Wilson, ICC(A,1) theo ANOVA đều đúng.
- Reviewer đã chạy thử toàn bộ quy trình bằng scoresheet thật điền số ngẫu nhiên trong thư mục tạm:
  - đủ 20 kịch bản;
  - Friedman p = 0,81 (đúng kỳ vọng với dữ liệu ngẫu nhiên);
  - có phần độ ổn định;
  - mục Giới hạn đúng nguyên văn;
  - không có câu kết luận.
- Không sinh file trong `data/expert` hay `reports/`.

**Lỗi (phải sửa):** reviewer chạy lại trên cùng máy Windows nhưng trong terminal có bảng mã cp1252:
1. `python run_tier2_vignette_analysis.py` lỗi `UnicodeEncodeError` ở dòng `print` tiếng Việt và **thoát mã 1 thay vì 2**. Khi có dữ liệu thật, dòng `print("Đã sinh báo cáo…")` cũng sẽ lỗi tương tự.
2. `test_missing_round1_exits_code_2_without_output` **fail**. `subprocess.run(..., text=True)` giải mã stdout theo bảng mã của máy (cp1252), trong khi script in ra UTF-8, nên chuỗi tiếng Việt không khớp.

## Việc cần làm

1. Trong `run_tier2_vignette_analysis.py`, ở đầu `main()`, thêm:
   ```python
   if hasattr(sys.stdout, "reconfigure"):
       sys.stdout.reconfigure(encoding="utf-8")
   ```
   Kiểm tra `build_vignette_packet.py` và các script khác trong `evaluation/` có in tiếng Việt không; nếu có, sửa giống vậy.
2. Trong `tests/test_tier2_analysis.py`, sửa lời gọi `subprocess.run` để dùng `encoding="utf-8"` thay cho `text=True`, và truyền `env={**os.environ, "PYTHONIOENCODING": "utf-8"}`.
3. Không thay đổi gì khác.

## Nghiệm thu

Chạy cả 3 lệnh dưới đây trong **Git Bash**, không đặt `PYTHONIOENCODING`:

```bash
cd evaluation
python -m pytest tests/test_tier2_analysis.py tests/test_vignette_packet.py -q
python run_tier2_vignette_analysis.py; echo "exit=$?"     # phải in câu tiếng Việt đúng và exit=2
ls data/expert reports                                     # không có tier2_* và không có data/expert
```

## Báo cáo gửi lại

```
**Status:** …
**Files changed:** …
**Output 3 lệnh trên (Git Bash):** …
**git status --short:** …
```
