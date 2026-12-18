# NHIỆM VỤ 01b CHO ANTIGRAVITY: Sửa packet kịch bản trước khi giao người chấm

## Kết quả review nhiệm vụ 01

Reviewer đã đọc code và tự chạy lại test (6/6 pass); `git status` sạch phần production.

**Đạt:**
- Adapter gọi đúng code production: `build_next_step`, `compute_personalized_roadmap`. Chỉ mock phần đọc DB, đóng băng `datetime` ở cả `roadmap_aggregator` và `roadmap_matcher`.
- Cấu trúc file gọn, mỗi file < 200 dòng.
- Danh mục đề khớp DB 100%.
- Không có từ cấm trong HTML.
- Việc đặt biến môi trường giả để import `config.py` được **chấp nhận**: không đọc `.env`, và mọi đường đọc DB đã được mock.

**Chưa đạt (phải sửa trước khi giao người chấm):**
1. **B1 cho cùng một danh sách ở cả 20 kịch bản** (Listening Test 6/7/8). Người chấm sẽ nhận ra "danh sách không bao giờ đổi" sau vài trang, nên đánh giá mù bị phá. Nguyên nhân là đặc tả B1 cũ của reviewer chưa tính đến việc này. Lỗi của đặc tả, không phải lỗi của bạn.
2. **"Độ khó thực nghiệm" là nhiễu.** Dữ liệu đến từ tài khoản test của nhóm. Kể cả khi bỏ câu trống, tỉ lệ đúng theo đề vẫn phân cực vô lý (0,08 đến 0,94), và `tests.difficulty` gần như toàn bộ là `medium`. Hiển thị các số này sẽ khiến người chấm đánh giá sai.
3. Trang hướng dẫn vòng 2 sai nội dung ("25 hồ sơ", "5 hồ sơ đầu là luyện tập").

## Trả lời câu hỏi của bạn

- **Câu hỏi 1 (hướng dẫn vòng 2):** đổi. Dùng nguyên văn bản vòng 2 ở mục C dưới đây.
- **Câu hỏi 2 (lọc bài trắng khi tính độ khó hiển thị):** không lọc nữa. **Bỏ hẳn** hiển thị độ khó (mục B). Giữ `difficulty_map` cho Engine A **nguyên như production**: ta đánh giá hệ thống đúng như nó đang chạy.

## Việc cần làm

### A. Định nghĩa lại B1: "khoá học tuyến tính có tiến độ"

Sửa `run_b1_default` trong `vignette_engine_adapters.py`:

1. **Giáo trình cố định chung cho mọi người.** Lấy đề practice (`allowed_mode` ∈ practice/both) của từng kỹ năng, sắp theo `created_at` rồi `id`. Ghép xen kẽ theo vòng L → R → W → S: `[L1, R1, W1, S1, L2, R2, W2, S2, …]`. Kỹ năng nào hết đề thì bỏ qua kỹ năng đó trong các vòng sau.
2. **Tiến độ:** bỏ khỏi giáo trình các đề learner **đã từng làm** (mọi attempt đã nộp, không giới hạn 14 ngày).
3. **Gợi ý = 3 đề kế tiếp** trong giáo trình còn lại, cả đề, đúng thứ tự.
4. **Không dùng** mục tiêu, band, điểm yếu hay ngày thi. Docstring ghi rõ: "giáo trình tuyến tính giống nhau cho mọi người, chỉ tiến theo các bài đã làm; đại diện cho khoá học không cá nhân hoá".
5. Nếu sau khi sửa, **lịch sử trong kịch bản ít dùng đề practice thật** khiến B1 vẫn gần như trùng nhau, thì kiểm tra `vignette_skill_synthesizers.py`. Lịch sử phải dùng test_id practice thật (đã yêu cầu ở mục 5.1 nhiệm vụ 01). **Không** được sửa B1 cho "đa dạng" bằng ngẫu nhiên.
6. Báo cáo: **số danh sách B1 khác nhau** trên 20 kịch bản chính. Không đặt ngưỡng ép buộc, chỉ báo đúng con số.

### B. Bỏ thông tin độ khó và tiêu chí "Độ khó"

1. Trong HTML, **bỏ** mọi hiển thị `empirical_p_correct` và nhãn độ khó. Mỗi gợi ý chỉ ghi:
   - thứ tự, loại (cả đề / phần k / thi thử ngẫu nhiên);
   - kỹ năng, tên đề;
   - số câu theo dạng câu (L/R), hoặc task/dạng đề (W), hoặc số phần (S).
2. **Bỏ tiêu chí "Độ khó"** khỏi hướng dẫn và scoresheet, còn **6 tiêu chí**. Lý do (reviewer ghi trong luận văn): hệ thống chưa có độ khó đề đã hiệu chỉnh trên người học thật, nên người chấm không có căn cứ đánh giá tiêu chí này.
3. Giữ `empirical_p_correct` trong `vignettes_full.json` (để audit), nhưng **không** đưa vào HTML hay Excel.
4. Scoresheet: cột còn lại là `scenario_no, label, relevance, personalization, progression, completeness, feasibility, goal_alignment, best_in_scenario, note`.

### C. Hướng dẫn chấm (thay mục 8 cũ)

**Vòng 1** (trang đầu `rater_packet_round1.html`, nguyên văn):

> Bạn sẽ xem 25 hồ sơ người học IELTS **giả định**. Mỗi hồ sơ có 3 danh sách gợi ý "các bài nên làm tiếp theo", gọi là X, Y, Z.
> Với **mỗi danh sách**, chấm 1–5 cho 6 tiêu chí (1 = rất kém, 5 = rất tốt):
> 1. **Phù hợp:** nhắm đúng nhu cầu hiện tại của người học?
> 2. **Cá nhân hoá:** dựa trên dữ liệu riêng của người này, chứ không phải ai cũng nhận như vậy?
> 3. **Trình tự:** thứ tự các bài hợp lý?
> 4. **Đầy đủ:** không bỏ sót nhu cầu quan trọng (ví dụ sắp thi mà chưa thi thử)?
> 5. **Khả thi:** làm được trong thời gian còn lại?
> 6. **Hướng mục tiêu:** đưa người học tới band mục tiêu?
>
> Sau đó chọn **1 danh sách tốt nhất** cho hồ sơ đó và ghi một câu lý do.
> Packet không có thông tin độ khó của từng đề; hãy chấm dựa trên thông tin đang có.
> 5 hồ sơ đầu là **luyện tập** để quen cách chấm. Không cần tra cứu thêm và không bàn với ai. Nếu phân vân, chọn theo cảm nhận chuyên môn của bạn.

**Vòng 2** (trang đầu `rater_packet_round2.html`, nguyên văn):

> Bạn sẽ xem 5 hồ sơ người học IELTS **giả định**, mỗi hồ sơ có 3 danh sách gợi ý X, Y, Z. Cách chấm giống lần trước: chấm 1–5 cho 6 tiêu chí (Phù hợp, Cá nhân hoá, Trình tự, Đầy đủ, Khả thi, Hướng mục tiêu), chọn 1 danh sách tốt nhất và ghi một câu lý do. Không có hồ sơ luyện tập. Không xem lại bài chấm lần trước.

Lưu ý: **không** nói với người chấm rằng đây là các hồ sơ cũ.

### D. Cập nhật test (`tests/test_vignette_packet.py`)

1. Thêm test **B1 không cá nhân hoá:** hai kịch bản có cùng lịch sử attempt nhưng khác mục tiêu, band và điểm yếu (tạo bằng cách sao chép kịch bản và chỉ đổi goal) thì B1 trả về **cùng** danh sách.
2. Thêm test **B1 tiến theo lịch sử:** thêm một attempt của đề đầu tiên trong danh sách B1 thì đề đó biến mất khỏi danh sách mới.
3. Thêm test **HTML không có độ khó:** không chứa ký tự `%` trong phần danh sách gợi ý, không chứa các cụm "độ khó", "người làm đúng", "easy", "medium", "hard". Phần hồ sơ người học **được** có `%` (tỉ lệ đúng theo dạng câu), nên test phải chỉ quét khối danh sách.
4. Thêm test **scoresheet có đúng 6 cột tiêu chí**, và vòng 2 có đúng 15 dòng dữ liệu.
5. Thêm test **hướng dẫn vòng 2** chứa "5 hồ sơ" và **không** chứa "25 hồ sơ", "luyện tập để quen".
6. Giữ 6 test cũ. Cập nhật test "không lộ nhãn" cho định nghĩa B1 mới nếu cần.

### E. Cập nhật báo cáo build

Thêm vào `vignette_packet_build_report.md`:
- cột "Ưu tiên B1" theo định nghĩa mới;
- dòng tổng: số danh sách khác nhau của A, B và B1 trên 20 kịch bản;
- mục "Quan sát định dạng có thể lộ phương pháp". Liệt kê khách quan các khác biệt hình thức giữa 3 phương pháp, ví dụ: một phương pháp hay gợi ý theo phần đề, một phương pháp luôn đặt Mock ở vị trí 3, B1 trộn nhiều kỹ năng. Reviewer sẽ ghi các điểm này là giới hạn của tính mù. **Không** sửa engine để che các khác biệt này.

## Ràng buộc (giữ nguyên từ nhiệm vụ 01)

- Chỉ sửa trong `evaluation/`. Không sửa `backend/`, `frontend/`, DB, không commit.
- Mỗi file Python < 200 dòng.
- Không bịa số.
- Seed giữ nguyên `20261218`.

## Tiêu chí nghiệm thu

- [ ] `python build_vignette_packet.py` và `python -m pytest tests/test_vignette_packet.py -q` pass. Dán output.
- [ ] B1 có nhiều hơn 1 danh sách khác nhau trên 20 kịch bản (báo đúng con số), và 2 test B1 mới pass.
- [ ] HTML và Excel không còn thông tin độ khó; còn đúng 6 tiêu chí.
- [ ] Hướng dẫn vòng 1 và vòng 2 đúng nguyên văn mục C.
- [ ] `git status --short` không có thay đổi ngoài `evaluation/` (file `backend/scripts/seed_lan_demo.py` có từ trước, bỏ qua).
- [ ] Ảnh chụp 1 trang kịch bản mới.

## Báo cáo gửi lại (giữ định dạng cũ)

```
**Status:** …
**Files changed:** (kèm số dòng)
**Test output:** …
**git status --short:** …
**B1 distinct lists (20 main):** … | A: … | B: …
**Build report:** (dán)
**Deviations / Concerns / Questions:** …
```
