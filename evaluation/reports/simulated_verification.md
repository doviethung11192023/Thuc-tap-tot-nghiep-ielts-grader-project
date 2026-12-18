# SIMULATED — kiểm chứng kỹ thuật, KHÔNG phải bằng chứng hiệu quả với người thật

## 1. Kiểm tra pipeline (dữ liệu Rasch, 60 learner ảo, split 0.7)

| Model | AUC | AUC CI95 (learner bootstrap) | Log-loss | Brier | ECE | ΔAUC vs Elo [CI95] |
|---|---|---|---|---|---|---|
| ORACLE (true theta, b) | 0.814 | [0.791, 0.835] | 0.519 | 0.173 | 0.025 | +0.044 [+0.032, +0.056] |
| M0 global mean | 0.500 | [0.500, 0.500] | 0.683 | 0.245 | 0.011 | -0.269 [-0.295, -0.244] |
| M1 item difficulty | 0.660 | [0.632, 0.687] | 0.646 | 0.227 | 0.022 | -0.109 [-0.143, -0.078] |
| M2 learner accuracy | 0.687 | [0.640, 0.725] | 0.625 | 0.219 | 0.024 | -0.085 [-0.118, -0.056] |
| M3 EWMA by type (Engine B) | 0.699 | [0.660, 0.735] | 0.651 | 0.221 | 0.069 | -0.072 [-0.097, -0.048] |
| M4 Elo (production) | 0.770 | [0.744, 0.795] | 0.565 | 0.192 | 0.026 | — |
| M5 logistic (PFA-like) | 0.767 | [0.741, 0.793] | 0.572 | 0.194 | 0.036 | -0.003 [-0.007, +0.002] |
| M6 decision tree | 0.701 | [0.673, 0.729] | 0.622 | 0.215 | 0.052 | -0.068 [-0.090, -0.049] |
| M7 naive Bayes | 0.762 | [0.736, 0.786] | 0.599 | 0.201 | 0.067 | -0.008 [-0.015, -0.001] |

## 2. Tìm đúng dạng câu yếu nhất (4 dạng, ngẫu nhiên = 25%)

| Số câu mỗi dạng | Elo production | Tỉ lệ đúng thô |
|---|---|---|
| 3 | 42% | 40% |
| 6 | 57% | 52% |
| 10 | 63% | 59% |
| 20 | 68% | 66% |
| 40 | 78% | 76% |