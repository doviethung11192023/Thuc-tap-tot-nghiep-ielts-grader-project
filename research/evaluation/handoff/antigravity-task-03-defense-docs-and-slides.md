# NHIỆM VỤ 03 CHO ANTIGRAVITY: Điền số liệu thật vào tài liệu bảo vệ và dựng 6 slide "Đánh giá hệ gợi ý"

## 0. Bối cảnh và vai trò

- Buổi bảo vệ lại diễn ra ngày **26/12/2026**. Hội đồng chê "chưa đánh giá hệ gợi ý". Nhóm đã có:
  - **Tầng 1:** đánh giá offline mô hình người học. Dữ liệu thật phần lớn là tài khoản test của nhóm, nên **chỉ minh hoạ quy trình**. Mô phỏng dùng để kiểm chứng code.
  - **Tầng 2, vòng 1:** 1 người đánh giá có IELTS 8.0 chấm mù 20 hồ sơ giả định. **Đã có kết quả thật.**
  - **Tầng 2, vòng 2** (chấm lại 5 hồ sơ để đo độ ổn định): **chưa có**, dự kiến ngày 23/12.
  - **Tầng 3, 4:** mới thiết kế, chưa triển khai.
- Bạn (Antigravity) làm việc; reviewer (Claude) kiểm tra từng con số.

**Nguyên tắc tối thượng:** mọi con số trong slide và tài liệu phải **lấy từ file kết quả** (mục 2). Không được làm tròn đổi nghĩa, không ước đoán, không "làm đẹp". Số nào chưa có thì ghi đúng placeholder `[chờ vòng 2 – 23/12]`.

## 1. Phạm vi được sửa

| Được tạo/sửa | Không được đụng |
|---|---|
| `evaluation/build_defense_evaluation_slides.py` (mới) và module con nếu cần (mỗi file < 200 dòng) | `backend/`, `frontend/`, `supabase/`, `ai-engine/`, DB |
| `evaluation/tests/test_defense_slides.py` (mới) | Mọi file `evaluation/reports/*`, `evaluation/data/*` (**chỉ đọc**) |
| `research/evaluation/defense/` (mới): pptx, ảnh biểu đồ, kịch bản nói | `research/evaluation/01–07`, `10`, `11`, thư mục `handoff/` |
| `research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`: sửa §4, §5, §6 theo mục 5 | `docs/` (bộ 42 slide cũ của nhóm) |
| `research/evaluation/09_PRELIMINARY_RESULTS_AND_PLAN_TO_DEFENSE.md`: chỉ **thêm** một mục cập nhật ở đầu | |

- Không commit.
- Không đọc `.env`.
- Không mở hay in nội dung `key_round*.json`, ngoài việc đọc gián tiếp qua `tier2_results.json`.

## 2. Nguồn số liệu (chỉ đọc)

| Nội dung | File |
|---|---|
| Tầng 2: mọi số | `evaluation/reports/tier2_results.json` (+ `tier2_report.md`) |
| Tầng 2: diễn giải và bảng đặc điểm danh sách | `research/evaluation/11_TIER2_ROUND1_RESULTS_AND_INTERPRETATION.md` |
| Tầng 1, dữ liệu thật | `evaluation/reports/tier1_results.json` (+ `tier1_report.md`) |
| Mô phỏng | `evaluation/reports/simulated_verification.json` (+ `.md`) |
| Cỡ mẫu Tầng 3, 4 | `research/evaluation/05_EXPERIMENTAL_DESIGN.md` |

**Bảng đối chiếu cho reviewer.** Script phải ra **đúng** các số này khi đọc từ JSON. Chúng là kiểm tra chéo, **không** được gõ tay vào code.
- Composite: A 3,18; B 3,73; B1 2,54.
- Được chọn tốt nhất: B 12/20, A 5/20, B1 3/20.
- Friedman: χ² 17,2; p 0,0002; W 0,43.
- B−B1: +1,18 [+0,68; +1,63], p(Holm) 0,0025.
- A−B1: +0,64 [+0,10; +1,12], p(Holm) 0,035.
- A−B: −0,54 [−0,83; −0,26], p(Holm) 0,013.

## 3. Script dựng slide: `evaluation/build_defense_evaluation_slides.py`

- **Đọc JSON** ở mục 2 và sinh vào `research/evaluation/defense/`:
  - `chart_tier2_composite.png`: cột composite TB 3 phương pháp, kèm thanh sai số. Thanh sai số dùng **SD** từ `descriptive`, chú thích rõ "SD".
  - `chart_tier2_criteria.png`: nhóm cột 6 tiêu chí × 3 phương pháp.
  - `chart_tier2_best_choice.png`: số lần được chọn tốt nhất, kèm đường tham chiếu 1/3 (≈ 6,67/20).
  - `chart_tier1_sim_vs_real.png`: AUC các mô hình trên dữ liệu **mô phỏng** và **thật** (split 0,7, kịch bản main). Hai bảng con riêng, tiêu đề ghi rõ "MÔ PHỎNG" và "DỮ LIỆU THẬT (chủ yếu tài khoản test – chỉ minh hoạ)".
  - `evaluation-chapter.pptx`: 6 slide, 16:9 (mục 4).
  - `evaluation-chapter-script.md`: lời nói cho từng slide (mục 4).
- **Nhãn phương pháp hiển thị:**
  - `engine_a` → "Engine A – Bước tiếp theo";
  - `engine_b` → "Engine B – Lộ trình cá nhân";
  - `b1` → "B1 – Giáo trình chung".
- **Định dạng số:** dấu phẩy thập phân kiểu Việt (3,73); p < 0,001 ghi "p < 0,001".
- **Vòng 2:** nếu `stability` trong `tier2_results.json` là null hoặc rỗng, mọi chỗ ICC, % trùng khớp và độ ổn định ghi `[chờ vòng 2 – 23/12]`. Khi có vòng 2, reviewer chạy lại `run_tier2_vignette_analysis.py` rồi chạy script này; số phải **tự điền**, không cần sửa code.
- matplotlib dùng backend `Agg`, font hỗ trợ tiếng Việt (DejaVu Sans hoặc Arial), seed không cần.
- python-pptx đã có sẵn. Thiết kế đơn giản, chữ ≥ 18pt, tối đa khoảng 6 dòng chữ mỗi slide, mỗi slide có tiêu đề. Biểu đồ chiếm phần lớn slide có số liệu.

## 4. Nội dung 6 slide

Mỗi slide có tiêu đề, ý chính trên slide, và **lời nói** khoảng 30–45 giây trong `evaluation-chapter-script.md`. Lời nói xưng "em", hướng tới "quý thầy cô", giọng văn giống `docs/learning-features-defense-slide-script.md` (đọc file đó để học giọng văn, **không sửa**).

**Slide 1: Câu hỏi đánh giá.** Hội đồng hỏi "gợi ý có đúng và có giúp người học không". Tách thành 4 câu hỏi, mỗi câu một tầng:
1. Mô hình đo năng lực có dự đoán đúng không?
2. Gợi ý có hợp lý trong mắt người có chuyên môn không?
3. Người học có dùng gợi ý không?
4. Người học có tiến bộ hơn không?

**Slide 2: Khung 4 tầng và trạng thái.** Bảng 4 hàng: tầng | câu hỏi | phương pháp | trạng thái.
- Tầng 1: "Đã chạy – minh hoạ quy trình + kiểm chứng mô phỏng".
- Tầng 2: "Đã chạy – vòng 1".
- Tầng 3, 4: "Đã thiết kế – cần người học thật".

**Slide 3: Tầng 1.** Biểu đồ `chart_tier1_sim_vs_real.png`. Ý chính:
- (a) Mô phỏng: pipeline đúng, Elo gần mô hình Oracle (lấy số từ JSON).
- (b) Dữ liệu thật: quá ít người, phần lớn là tài khoản test, CI rất rộng, nên **không** kết luận Elo tốt hơn hay kém hơn.
- (c) Đánh giá offline cho thấy logistic regression nhỉnh hơn Elo, là hướng cải tiến (lấy số từ JSON, ghi kèm CI).

**Slide 4: Tầng 2, chấm mù.**
- Biểu đồ composite và biểu đồ lựa chọn tốt nhất.
- Ý chính: thiết kế (1 người đánh giá IELTS 8.0; 20 hồ sơ giả định; 3 danh sách gắn nhãn ẩn X/Y/Z, xáo thứ tự; 6 tiêu chí 1–5), Friedman p, 3 cặp với hiệu, CI và p sau Holm.
- **Câu kết luận bắt buộc dùng nguyên văn:** "Theo một người đánh giá có IELTS 8.0 chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá được chấm hợp lý hơn giáo trình chung; Engine B được chọn tốt nhất ở 12/20 hồ sơ."
- Độ ổn định người chấm: `[chờ vòng 2 – 23/12]` hoặc số thật.

**Slide 5: Phát hiện và hướng cải tiến.**
- Biểu đồ `chart_tier2_criteria.png`.
- Ý chính lấy từ doc 11, mục 3–4 và 7:
  - A và B chọn cùng kỹ năng ở 20/20 hồ sơ; khác ở cách đóng gói danh sách;
  - A khả thi nhất nhưng thiếu thi thử, lặp đề cũ, thứ tự phần chưa hợp lý;
  - người học mới thì lộ trình chẩn đoán đa kỹ năng được chấm cao hơn.
- Liệt kê 4 hướng cải tiến quan trọng nhất trong bảng mục 7 của doc 11.

**Slide 6: Giới hạn và kế hoạch Tầng 3–4.**
- Giới hạn (5 ý trong mục 6 doc 11, rút gọn).
- Kế hoạch: Tầng 3 (log hiển thị → bấm → làm → xong); Tầng 4: MRT khoảng 180 người học, RCT pilot 33–89 người mỗi nhóm (lấy đúng số trong doc 05).
- Câu chốt: "Nhóm không tuyên bố hệ thống đã chứng minh giúp người học tiến bộ; đó là mục tiêu của Tầng 4."

**Cụm từ cấm** (trong pptx, script và doc 08). Test phải quét các cụm này:
- "chuyên gia" (thay bằng "người đánh giá có IELTS 8.0"). Ngoại lệ được phép: "không phải chuyên gia".
- "đã chứng minh hệ thống giúp", "chứng minh hiệu quả", "người học tiến bộ nhờ".
- "NDCG".
- "3 người chấm".
- "Engine A tốt hơn", "Engine B tốt hơn". Diễn đạt bằng "được chấm cao hơn".

## 5. Sửa tài liệu 08 và 09

`08_THESIS_DEFENSE_PREPARATION.md` hiện có nội dung lỗi thời (NDCG@3, "3 người chấm độc lập", "đã chứng minh mô hình đo năng lực tốt hơn baseline"). Sửa như sau:

- **§4 Kịch bản trình bày kết quả:** viết lại thành 4 ý tương ứng slide 3–6, với số thật lấy từ nguồn mục 2. Bỏ NDCG. Bỏ câu "Bỏ độ khó câu thì AUC giảm…, chứng tỏ…", trừ khi số thật ủng hộ và có ghi rõ là dữ liệu test.
- **§5 Câu hỏi phản biện:** sửa đúng các câu sau theo thực tế:
  - Q1 "rốt cuộc có hiệu quả không": trả lời theo tầng; Tầng 2 dùng câu kết luận nguyên văn ở slide 4.
  - Q2 "chủ quan": chỉ 1 người đánh giá, đã chấm mù, xáo nhãn, có kiểm tra thao tác (B1 bị chấm cá nhân hoá thấp nhất), chấm lại vòng 2 để đo độ ổn định (`[chờ vòng 2 – 23/12]`).
  - Q3 Naive Bayes/Decision Tree: số AUC thật của M6, M7 từ tier1, kèm ghi chú dữ liệu test.
  - **Thêm Q mới:** "Vì sao có 2 engine và vì sao A được chấm thấp hơn B?" Trả lời theo doc 11 mục 3: cùng chẩn đoán kỹ năng, khác cách đóng gói; nêu hướng hợp nhất.
  - **Thêm Q mới:** "Vì sao người học mới lại thấy giáo trình chung tốt hơn?" Trả lời theo doc 11 mục 4, cải tiến số 1.
  - Các Q khác: giữ nguyên nội dung, chỉ thay placeholder bằng số thật nếu có nguồn. Không có nguồn thì xoá câu chứa số đó, không bịa.
- **§6 Giới hạn:** thêm 3 ý: chỉ 1 người đánh giá; hồ sơ giả định; tính mù không tuyệt đối do định dạng.
- **Doc 09:** thêm ở **đầu file** (sau tiêu đề) một khối:
  `> **Cập nhật 18/12:** Tầng 2 vòng 1 đã có kết quả – xem 11_TIER2_ROUND1_RESULTS_AND_INTERPRETATION.md và defense/evaluation-chapter.pptx.`
  Không sửa gì khác trong 09.

## 6. Test: `evaluation/tests/test_defense_slides.py`

Dựng slide vào `tmp_path` (script phải nhận tham số thư mục đầu ra).

1. pptx có **đúng 6 slide**, slide nào cũng có tiêu đề.
2. **Số khớp JSON:** đọc `tier2_results.json`, định dạng 3 composite theo kiểu Việt, và kiểm tra mỗi số xuất hiện trong text của slide 4 hoặc script. Tương tự với "12/20".
3. **Cụm từ cấm** (mục 4) không xuất hiện trong pptx (mọi text frame và notes), script `.md`, và doc 08.
4. Khi `stability` rỗng: text có `[chờ vòng 2 – 23/12]`. Khi đưa vào một JSON giả có `stability` (chỉ trong `tmp_path`): placeholder biến mất và số ICC xuất hiện.
5. 4 file PNG tồn tại và kích thước > 10 KB.
6. Không có file nào bị tạo hoặc sửa trong `evaluation/reports/` và `evaluation/data/`. Kiểm tra bằng mtime trước và sau.

## 7. Nghiệm thu

- [ ] `python build_defense_evaluation_slides.py` chạy được trong Git Bash, sinh đủ 7 file trong `research/evaluation/defense/`.
- [ ] `python -m pytest tests -q` pass toàn bộ (cũ và mới). Dán output.
- [ ] Ảnh chụp 6 slide (xuất PNG từng slide, hoặc chụp màn hình) để reviewer xem bố cục.
- [ ] Diff của doc 08 và 09 (dán `git diff --no-index` hoặc trích đoạn trước/sau từng mục đã sửa).
- [ ] `git status --short`: không có thay đổi ngoài `evaluation/` và `research/`.

## 8. Báo cáo gửi lại

```
**Status:** …
**Files created/changed:** (kèm số dòng)
**Test output:** …
**Số liệu đã dùng (bảng: chỗ dùng | giá trị | đường dẫn JSON key):** …
**Doc 08 – tóm tắt từng mục đã sửa:** …
**git status --short:** …
**Deviations / Concerns / Questions:** …
```
