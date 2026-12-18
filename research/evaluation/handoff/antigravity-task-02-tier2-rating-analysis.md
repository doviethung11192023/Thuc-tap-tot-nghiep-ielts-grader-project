# NHIỆM VỤ 02 CHO ANTIGRAVITY: Script phân tích kết quả chấm mù (Tầng 2)

## 0. Bối cảnh

- Nhiệm vụ 01/01b đã được reviewer **nghiệm thu**. Packet đã sẵn sàng. Một người đánh giá (IELTS 8.0) sẽ chấm vòng 1 vào ngày 19–20/12 và vòng 2 vào ngày 23/12.
- Nhiệm vụ này là **viết sẵn** script phân tích để khi có file chấm thật thì chạy ngay.
- **Hiện CHƯA có dữ liệu chấm thật.** Script phải:
  1. **Từ chối chạy** (thoát với thông báo rõ ràng) nếu chưa có file chấm thật;
  2. được kiểm thử bằng dữ liệu giả **chỉ sinh trong thư mục tạm của pytest** (`tmp_path`), **không bao giờ** ghi file chấm giả hay report giả vào `evaluation/data/` hoặc `evaluation/reports/`.
- Luật giữ nguyên:
  - chỉ sửa trong `evaluation/`; không sửa `backend/`, `frontend/`, DB; không commit;
  - mỗi file Python < 200 dòng;
  - không bịa số.
- Thư viện có sẵn: pandas, numpy, scipy, openpyxl. **Không** có pingouin hay statsmodels, nên ICC phải tự cài bằng công thức ANOVA (mục 4).

## 1. Đầu vào

| File | Mô tả |
|---|---|
| `evaluation/data/expert/round1_filled.xlsx` | Scoresheet vòng 1 người chấm đã điền (bạn của chủ dự án sẽ chép vào đây) |
| `evaluation/data/expert/round2_filled.xlsx` | Vòng 2 (có thể chưa có, khi đó bỏ qua phần độ ổn định) |
| `evaluation/data/vignettes/key_round1.json`, `key_round2.json` | Giải mã nhãn → phương pháp; `key_round2` có mapping về V-id |
| `evaluation/data/vignettes/vignettes_full.json` | `intent`, `is_practice` của từng kịch bản |

Đọc file key **đúng cấu trúc thật** do `build_vignette_packet.py` sinh ra. Mở file để xem, không đoán.

## 2. Đầu ra

```text
evaluation/
  tier2_rating_loader.py            # đọc + kiểm tra hợp lệ + giải mã nhãn
  tier2_statistics.py               # Friedman, Wilcoxon, rank-biserial, bootstrap, Holm, binomial, ICC
  run_tier2_vignette_analysis.py    # entrypoint
  tests/test_tier2_analysis.py
evaluation/reports/tier2_results.json  # chỉ sinh khi có dữ liệu thật
evaluation/reports/tier2_report.md     # chỉ sinh khi có dữ liệu thật
```

## 3. Kiểm tra hợp lệ dữ liệu (`tier2_rating_loader.py`)

- Cột bắt buộc: `scenario_no, label, relevance, personalization, progression, completeness, feasibility, goal_alignment, best_in_scenario, note`.
- Loại các kịch bản luyện tập (`is_practice=True`). Phân tích **chỉ 20 kịch bản chính**.
- Mỗi kịch bản chính: đủ 3 nhãn X/Y/Z; 6 điểm là số nguyên 1–5; có đúng 1 giá trị `best_in_scenario` ∈ {X, Y, Z}.
- Thiếu hoặc sai thì **dừng** và in danh sách lỗi cụ thể (kịch bản nào, cột nào). **Không** tự điền hay tự bỏ dòng.
- Giải mã: (scenario_no, label) → (V-id, method ∈ {engine_a, engine_b, b1}).

## 4. Phân tích (`tier2_statistics.py` + entrypoint)

Gọi `composite` = trung bình 6 tiêu chí của một danh sách.

**4.1 Mô tả:** với mỗi phương pháp × (6 tiêu chí + composite), tính mean, median, SD, min, max.

**4.2 So sánh chính (trên composite, khối = 20 kịch bản):**
1. Friedman test cho 3 phương pháp (`scipy.stats.friedmanchisquare`). Effect size Kendall's W = χ² / (n·(k−1)).
2. Post-hoc Wilcoxon signed-rank ghép cặp cho 3 cặp: A–B1, B–B1, A–B.
   - `scipy.stats.wilcoxon`, `zero_method="pratt"`, `alternative="two-sided"`.
   - **Hiệu chỉnh Holm** trên 3 p-value.
3. Effect size mỗi cặp: **matched-pairs rank-biserial** r = (ΣR⁺ − ΣR⁻)/(ΣR⁺ + ΣR⁻). Tự tính: xếp hạng |d| của các hiệu khác 0, hạng trung bình khi hoà.
4. **Bootstrap CI 95%** của hiệu trung bình composite từng cặp: lấy mẫu lại 20 kịch bản có hoàn lại, 5000 lần, `seed=20261218`, percentile.

**4.3 So sánh phụ (từng tiêu chí):** Wilcoxon cho 3 cặp × 6 tiêu chí = 18 kiểm định. Holm hiệu chỉnh **trên cả 18**. Kèm rank-biserial. Gắn nhãn "phân tích phụ".

**4.4 Lựa chọn tốt nhất:** đếm số lần mỗi phương pháp được chọn trên 20 kịch bản. Kiểm định nhị thức hai phía so với p = 1/3 (`scipy.stats.binomtest`). Báo cả tỉ lệ kèm CI Wilson 95%.

**4.5 Theo nhóm tình huống (chỉ mô tả, không kiểm định):** composite trung bình theo phương pháp cho các nhóm:

| Nhóm | Kịch bản |
|---|---|
| Sắp thi | V04, V18 |
| Ít dữ liệu hoặc chưa có band | V01, V02, V12 |
| Writing/Speaking | V06, V07, V08, V17, V18 |
| Listening/Reading | các kịch bản còn lại |
| Dạng yếu thay đổi theo thời gian | V13, V14 |
| Độ khó câu | V19 |

Thêm bảng **từng kịch bản**: V-id, ý đồ, composite A/B/B1, phương pháp được chọn, ghi chú của người chấm. Bảng này giúp reviewer tìm tình huống mà thuật toán gợi ý kém.

**4.6 Độ ổn định của người chấm (nếu có vòng 2):**
- Ghép mỗi (V-id, method) ở vòng 2 với cùng (V-id, method) ở vòng 1.
- **ICC(A,1)**: two-way, absolute agreement, single measure (Koo & Li 2016, dạng test–retest).
  - Tính trên **15 composite**, và tính riêng trên **90 điểm tiêu chí**.
  - Cài bằng công thức ANOVA hai chiều: với n đối tượng, k = 2 lần đo, MSR (hàng), MSC (cột), MSE (sai số):
    ICC(A,1) = (MSR − MSE) / (MSR + (k−1)·MSE + k·(MSC − MSE)/n).
  - Kèm CI 95% bằng bootstrap theo đối tượng (5000 lần).
- % điểm tiêu chí **trùng khớp tuyệt đối**, % lệch ≤ 1.
- Số kịch bản giữ nguyên lựa chọn "tốt nhất" (x/5).
- Diễn giải tự động theo Koo & Li: < 0,5 kém; 0,5–0,75 trung bình; 0,75–0,9 tốt; > 0,9 rất tốt.

**4.7 Ghi chú định tính:** liệt kê nguyên văn mọi `note`, nhóm theo phương pháp được chọn tốt nhất.

## 5. Report (`tier2_report.md`, tự sinh)

Thứ tự các mục:
1. Thông tin chạy: thời gian, git commit, sha256 của 2 file chấm.
2. Mô tả.
3. So sánh chính.
4. Phụ.
5. Lựa chọn tốt nhất.
6. Theo nhóm.
7. Bảng từng kịch bản.
8. Độ ổn định.
9. Định tính.
10. **Mục "Giới hạn" cố định nguyên văn:**

> - Chỉ có 1 người đánh giá (IELTS 8.0, không phải chuyên gia giảng dạy); không đo được độ đồng thuận giữa nhiều người chấm.
> - 20 kịch bản là hồ sơ **giả định** (vignette), không phải người học thật; kết quả đánh giá mức hợp lý của gợi ý, **không** đánh giá hiệu quả học tập.
> - Cỡ mẫu 20 không đủ power để khẳng định khác biệt cỡ trung bình (cần khoảng 33 kịch bản cho dz = 0,5); ưu tiên đọc effect size và khoảng tin cậy.
> - Định dạng gợi ý (theo phần đề hay cả đề, vị trí bài thi thử, trộn kỹ năng) có thể giúp người chấm đoán được phương pháp; tính mù không tuyệt đối.
> - Packet không có thông tin độ khó đề (hệ thống chưa có độ khó hiệu chỉnh), nên không đánh giá tiêu chí độ khó.

**Không** viết câu kết luận kiểu "Engine A tốt hơn". Chỉ báo số liệu, p sau Holm, effect size và CI. Reviewer sẽ diễn giải.

## 6. Hành vi khi chưa có dữ liệu

`python run_tier2_vignette_analysis.py` khi chưa có `round1_filled.xlsx` thì in:
`Chưa có file chấm thật: evaluation/data/expert/round1_filled.xlsx. Không sinh report.` rồi thoát mã 2. **Không** sinh file nào.

Có vòng 1 mà chưa có vòng 2 thì chạy mọi phần trừ 4.6, và ghi trong report "Vòng 2 chưa có".

## 7. Test (`tests/test_tier2_analysis.py`), mọi dữ liệu giả chỉ trong `tmp_path`

1. **Chưa có file thì thoát mã 2**, không sinh report.
2. **Kiểm tra hợp lệ:** thiếu 1 điểm, hoặc điểm = 6, thì loader báo lỗi đúng kịch bản và cột.
3. **Hướng đúng:** dữ liệu giả có A luôn 5, B luôn 3, B1 luôn 1. Kết quả phải cho: Friedman p < 0,05; rank-biserial A–B1 = +1; hiệu bootstrap A–B1 = +4; A được chọn 20/20.
4. **Không có khác biệt:** ba phương pháp cùng điểm thì Wilcoxon không lỗi khi mọi hiệu bằng 0 (xử lý ca đặc biệt, báo p = 1, r = 0).
5. **ICC:**
   - vòng 2 trùng vòng 1 thì ICC = 1,0;
   - dữ liệu test–retest có giá trị biết trước thì ICC khớp giá trị tính tay (ghi phép tính tay trong comment của test, với n = 5, k = 2).
6. **Holm** khớp ví dụ tính tay: p = [0,01; 0,04; 0,03] cho ra [0,03; 0,06; 0,06].
7. **Rank-biserial** khớp ví dụ tính tay nhỏ (ghi rõ trong comment).
8. **Giải mã nhãn:** dùng một key giả nhỏ, kiểm tra (scenario_no, label) ánh xạ đúng sang method.
9. Test chạy xong **không** để lại file nào trong `evaluation/data/expert/` và `evaluation/reports/tier2_*`.

## 8. Tiêu chí nghiệm thu

- [ ] `python -m pytest tests/test_tier2_analysis.py -q` pass; test cũ `tests/test_vignette_packet.py` vẫn pass.
- [ ] `python run_tier2_vignette_analysis.py` hiện tại (chưa có dữ liệu) thì thoát mã 2, không sinh file.
- [ ] Không tồn tại `evaluation/data/expert/*filled*` hay `evaluation/reports/tier2_*` sau khi bạn làm xong.
- [ ] Mỗi file Python < 200 dòng; `git status` không thay đổi ngoài `evaluation/`.
- [ ] ICC, Holm, rank-biserial tự cài có test so với tính tay.

## 9. Báo cáo gửi lại

```
**Status:** …
**Files created/changed:** (kèm số dòng)
**Test output:** (cả 2 file test)
**Run without data output:** (dán + exit code)
**git status --short:** …
**ls evaluation/data/expert evaluation/reports:** …
**Deviations / Concerns / Questions:** …
```
