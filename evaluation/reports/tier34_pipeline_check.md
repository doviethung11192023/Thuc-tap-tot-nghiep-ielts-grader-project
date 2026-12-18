> ⚠️ DỮ LIỆU MÔ PHỎNG — chỉ kiểm chứng pipeline phân tích. KHÔNG phải kết quả hiệu quả của hệ thống trên người học thật.

# Kiểm chứng kỹ thuật pipeline Tầng 3–4 (dữ liệu mô phỏng)

- **Phiên bản `statsmodels`:** `0.15.0` | **Seed:** `20261218` | **Nguồn dữ liệu:** `simulated`

| Kiểm chứng | Kết quả đo được | Ngưỡng kỳ vọng | Đạt |
|---|---|---|---|
| 1. Sai số loại I MRT (`true_or=1`, n=200) | `0.045` | `[0,02; 0,09]` | Có |
| 2. Độ phủ CI & bias MRT (`true_or=1,5`, n=200) | phủ `0.925`, bias `-0.0061` | `[0,90; 0,98]`, `|bias| < 0,1` | Có |
| 3. Power RCT (`true_d=0,5`, 33/nhóm, ρ=0,7, n=500) | `0.788` | `[0,70; 0,90]` | Có |
| 4. Sai số loại I RCT (`true_d=0`, n=500) | `0.040` | `[0,02; 0,09]` | Có |
| 5. SRM (60/40 vs 50/50) | 60/40 alert=`True` (p=2.54e-10); 50/50 alert=`False` | 60/40 báo, 50/50 không | Có |
| 6. Funnel (start=0,45; follow=0,60) | start `0.467` [0.435; 0.497]; follow `0.610` [0.582; 0.639] | Giá trị thật trong CI 95% | Có |
