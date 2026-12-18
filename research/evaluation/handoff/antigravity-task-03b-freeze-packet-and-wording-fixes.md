# NHIỆM VỤ 03b CHO ANTIGRAVITY: Đóng băng packet đã gửi người chấm và sửa câu chữ slide/tài liệu

## Kết quả review nhiệm vụ 03

Reviewer đã tự chạy 26/26 test, xem 6 ảnh slide, đọc script và doc 08.

**Đạt:**
- Mọi số trên slide khớp JSON và doc 11.
- Bố cục slide sạch.
- Placeholder vòng 2 đúng.
- Doc 08 đã bỏ NDCG và "3 người chấm".
- Cụm từ cấm không xuất hiện.
- Hai test tier2 sửa bằng `monkeypatch`/`tmp_path` được chấp nhận.

**Lỗi nghiêm trọng (phải sửa trước 23/12):**
- `tests/test_vignette_packet.py` gọi `build_all()` và **ghi đè** `evaluation/data/vignettes/*` (key, packet HTML, scoresheet, `vignettes_full.json`) **mỗi lần chạy pytest**. Packet được dựng từ DB production đang chạy.
- Nếu DB có bài làm mới trước 23/12, một lần chạy test sẽ làm `key_round*.json` hoặc packet vòng 2 **khác bản người chấm đã chấm ở vòng 1**. Khi đó việc ghép vòng 1 với vòng 2 để đo độ ổn định bị sai, và việc giải mã nhãn vòng 1 cũng có thể sai.
- Reviewer đã kiểm tra: DB không đổi kể từ 17/12 17:32 (+07), nên dữ liệu hiện tại vẫn đúng. Reviewer đã **đóng băng** bản đúng vào `evaluation/data/vignettes_frozen_2026-12-18/`, kèm `SHA256SUMS.txt`.

## A. Bảo vệ packet đã gửi người chấm

1. **Test không được ghi vào `data/vignettes/`.**
   - Sửa `build_all()` (và nơi gọi) để nhận tham số `out_dir`.
   - Mọi test dựng packet vào `tmp_path`.
   - Chỉ khi người dùng chạy tay `python build_vignette_packet.py` thì mới ghi vào thư mục thật.
2. **Chống ghi đè:** khi chạy tay `build_vignette_packet.py` mà `data/vignettes_frozen_2026-12-18/SHA256SUMS.txt` tồn tại, script **từ chối** ghi vào `data/vignettes/` và in hướng dẫn, trừ khi có cờ `--force`. Ghi rõ trong thông báo: "packet đã gửi người chấm, ghi đè sẽ phá ghép cặp vòng 1–2".
3. **Phân tích dùng bản đóng băng:** đổi `DEFAULT_KEY1`, `DEFAULT_KEY2` và `DEFAULT_FULL` trong `run_tier2_vignette_analysis.py` sang `data/vignettes_frozen_2026-12-18/…`.
4. **Thêm test (chỉ đọc):** sha256 của các file trong thư mục đóng băng khớp `SHA256SUMS.txt`. Thư mục không tồn tại thì `pytest.skip`.
5. **Test chống ghi đè:** chạy toàn bộ `pytest tests -q` không làm đổi mtime của bất kỳ file nào trong `data/vignettes/`, `data/vignettes_frozen_2026-12-18/`, `data/expert/`, `reports/`. Thêm một test chụp mtime đầu phiên và kiểm tra cuối phiên, dùng fixture `session` trong `conftest.py`.
6. **Không sửa, không xoá** bất kỳ file nào trong `data/vignettes_frozen_2026-12-18/`.

## B. Sửa câu chữ (pptx sinh từ script, nên sửa trong code sinh rồi dựng lại)

| # | Chỗ | Hiện tại | Sửa thành |
|---|---|---|---|
| 1 | Script slide 3 | "chỉ có 4 tài khoản kiểm thử của nhóm" | "4 người học, chủ yếu là tài khoản test của nhóm" |
| 2 | Slide 3 bullet 3 + script slide 3 + doc 08 §4.1 | Logistic "phát hiện đáng chú ý … nhỉnh hơn Elo … hướng hiệu chỉnh" | "Trên dữ liệu test, logistic nhỉnh hơn Elo (Δ +0,109, CI [+0,001; +0,303]) nhưng trên mô phỏng hai mô hình gần như ngang nhau (0,767 so với 0,770). Đây là giả thuyết cần kiểm tra lại trên người học thật." Số lấy từ JSON |
| 3 | Slide 3 bullet 2 | "4 tài khoản test" | "4 người học (chủ yếu tài khoản test)" |
| 4 | Doc 08 §5 Q3 | "573 câu của 4 tài khoản test" | "573 câu của 4 người học, chủ yếu là tài khoản test" |
| 5 | Script slide 4 | "chấm mù hoàn toàn" | "chấm mù" (tính mù không tuyệt đối, đã nêu ở giới hạn) |
| 6 | Slide 4 bullet 2 | "A−B: -0,54" (gạch nối ASCII) | dùng dấu trừ "−" như các số khác; kiểm tra mọi số âm trong slide, script và biểu đồ |
| 7 | Doc 08 §5 Q13 | "Bằng chứng thực nghiệm chỉ ra cụ thể nguyên nhân khác biệt…" | "Phát hiện từ đánh giá mù cho thấy khác biệt giữa hai engine gắn với cách đóng gói danh sách và giai đoạn khởi động nguội (chưa phải kết luận nhân quả)." |
| 8 | Doc 08 §5 Q11 | "Có snapshot dữ liệu…" | Thêm: "Packet và key gửi người chấm được đóng băng kèm SHA-256 (`data/vignettes_frozen_2026-12-18/`)." |

- Thêm "chấm mù hoàn toàn" và "tài khoản kiểm thử của nhóm" vào danh sách cụm từ cấm của `test_defense_slides.py`.
- Không sửa gì khác trong slide, script và doc 08.

## C. Nghiệm thu

- [ ] `python -m pytest tests -q` pass. Sau đó `ls -la --time-style=+%m-%d_%H:%M data/vignettes data/vignettes_frozen_2026-12-18` cho thấy **không có file nào đổi mtime** so với trước khi chạy. Dán output trước và sau.
- [ ] `python build_vignette_packet.py` (không có `--force`) thì từ chối, in thông báo, không ghi file. Dán output và exit code.
- [ ] `python run_tier2_vignette_analysis.py` chạy lại ra **cùng số** như report 13:52: composite 3,73 / 3,18 / 2,54 và 12/20. Đọc từ bản đóng băng.
- [ ] `python build_defense_evaluation_slides.py` dựng lại slide; xuất lại 6 ảnh preview.
- [ ] `cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt` báo OK cả 7 file.
- [ ] `git status --short` không có thay đổi ngoài `evaluation/` và `research/`.

## D. Báo cáo gửi lại

```
**Status:** …
**Files changed:** (kèm số dòng)
**pytest output + ls trước/sau:** …
**build_vignette_packet.py không --force:** …
**sha256sum -c:** …
**Số tier2 sau khi chạy lại:** …
**git status --short:** …
**Deviations / Concerns / Questions:** …
```
