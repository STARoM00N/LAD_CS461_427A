# LogSentinel — CS461 Final Project (Gemini CLI Guide)

## Project Overview
**LogSentinel** is a Deep Learning-based Log Anomaly Detection system for Security Operations Centers (SOC).
- **Goal**: Binary classification at session level (`Normal = 0`, `Anomaly = 1`).
- **Primary Target**: F1-Score ≥ 80% on the HDFS dataset.
- **Prototype**: Interactive Streamlit web application for log analysis & anomaly explanation.

## Team
- ธนกร จำนงประโคน (1660701168)
- ศิวกร สุภาวงค์ (1660700251)
- นิธิสิทธิ์ เสนาหาญ (1660701317)
- ภูวดล ผิวบางกูล (1660702067)

## Tech Stack & Tools
- **Language**: Python 3.10+
- **Deep Learning / ML**: PyTorch, Scikit-learn
- **Log Parsing**: Drain3 (tree-based online parser with regex masking)
- **Data Manipulation**: Pandas, NumPy
- **Visualization**: Matplotlib, Seaborn
- **Web App**: Streamlit (Week 7)
- **Compute**: Local CUDA GPU / Google Colab
- **Tracking & Storage**: JSON metrics in `results/metrics/`, figures in `results/figures/`, weights in `checkpoints/`
- **VCS**: Git & GitHub (`origin/main`, feature branches)

## Repository Layout
```
app/            Streamlit SOC dashboard (`app.py`, `components/visuals.py`, `samples/*.log`)
checkpoints/    drain3_{hdfs,bgl}.bin, {lstm_deeplog,deeplog_next_event*,transformer}_hdfs.pt, *_bgl.pt
configs/        (empty) — YAML configs planned
data/raw/       HDFS.log, BGL.log, anomaly_label.csv (git-ignored)
data/processed/ HDFS/{train,val,test}.csv, BGL/{train,val,test}.csv
docs/           Project form, progress presentation (HTML/MD/PDF), script
notebooks/      01_eda → 06_comparison (one notebook per week)
results/        metrics/*.json & comparison_*.csv, figures/01..17_*.png
src/data/       log_parser.py (read-only Drain3 raw .log / .csv session parser for HDFS & BGL)
src/models/     networks.py + loaders.py + explainer.py (Transformer [CLS] attention & DeepLog step surprise)
tests/          test_app_backend.py (end-to-end backend + headless Streamlit AppTest)
```

## Datasets
1. **HDFS_v1** (Primary): 11,175,629 lines (~1.47 GiB), ~575,061 sessions grouped by `block_id`, ~2.9% anomaly.
   - Raw: `data/raw/HDFS/HDFS.log`, `data/raw/HDFS/preprocessed/anomaly_label.csv`
   - Splits (70/15/15 stratified): train 402,542 · val 86,259 · test 86,260
2. **BGL** (Secondary — Week 6): 4,747,963 lines from BlueGene/L (Loghub), for cross-system generalization.

## Roadmap & Status
| Week | Deliverable | Status |
|------|-------------|--------|
| 1 | EDA — `notebooks/01_eda.ipynb` | ✅ Done |
| 2 | Drain3 parsing (45 templates, 100% match with Loghub) — `02_log_parsing.ipynb` | ✅ Done |
| 3 | Baselines: Logistic Regression, Isolation Forest — `03_baseline_models.ipynb` | ✅ Done |
| 4 | Supervised LSTM — `04_lstm_deeplog.ipynb`; Pure DeepLog — `04b_deeplog_next_event.ipynb` | ✅ Done |
| 5 | Transformer Encoder + attention explainability — `05_transformer.ipynb`; DeepLog fixes in `04b` | ✅ Done |
| 6 | Comparison (`06_comparison.ipynb` Part A HDFS + Part B BGL cross-system test) | ✅ Done |
| 7 | Streamlit SOC app — `app/app.py` + `src/data/log_parser.py` + `src/models/explainer.py` | ✅ Done |
| 8 | Final report (`.md`/`.docx`/`.pdf`), final slides (`.pptx`/`.pdf`), 4-speaker script, repo cleanup | ✅ Done |

## Results So Far (HDFS test set, 86,260 sessions)
| Model | Paradigm | F1 | Precision | Recall | PR-AUC |
|-------|----------|----|-----------|--------|--------|
| Transformer Encoder (threshold 0.728) | Supervised | **99.04%** | 98.13% | 99.96% | 99.97% |
| Supervised Session LSTM | Supervised | 98.71% | 97.64% | 99.80% | 99.96% |
| Logistic Regression | Supervised | 98.02% | 96.12% | 100% | 97.53% |
| DeepLog + `<EOS>` + prob. threshold (A100, full data, τ=1.88e-4) | Normal-only | 92.78% | 95.94% | 89.83% | 98.42% |
| DeepLog original (top-k, k=5, w=10; A100 run, 44,703 sessions) | Normal-only | 67.93% | 90.34% | 54.43% | — |
| Isolation Forest | Unsupervised | 63.69% | 64.74% | 62.67% | 73.36% |

Notes:
- Transformer: 70,081 params, trained on CPU with full data (best epoch 4). 48 false alarms / 1 missed on test.
  Threshold rule (team decision, SOC recall priority): center of the widest contiguous region where validation F1 is
  within 0.01 of the best → 0.728 (plateau 0.465–0.990). The max-F1 point (0.99) was a one-point spike at the grid
  edge: F1 99.58% but 9 missed, with the weakest anomalies scoring just above the threshold.
- DeepLog fixes in `04b` (flags `USE_EOS`, `USE_PROB_THRESHOLD`; each combo saves to `deeplog_next_event[_eos][_prob]_hdfs.json`).
  More data alone did not help (68.69% → 67.93%). Two decision-rule problems did:
  (1) no end-of-session token, so early-terminated anomalous sessions looked normal;
  (2) top-k ranks beyond the 2–3 plausible events are near-random after longer training, so recall fell as k grew.
  Ablation on CPU (25k sessions × 5 epochs, test F1): baseline 68.69%, +prob 81.68%, +EOS 83.87%, both 91.34%.
  A100 run (EOS+prob, all 390,755 normal sessions): F1 92.78%, 96 false alarms / 257 missed. Checkpoint re-verified locally.
- Explainability (05 Part 3): last-layer [CLS] attention, heads averaged; `explain_session()` / `alert_explanation()` give the top events with Drain3 template text.
  Event IDs E1–E45 come from Drain3 (`checkpoints/drain3_hdfs.bin`), NOT Loghub's `HDFS.log_templates.csv` (29 templates, different numbering).
  Highest attention lift in anomalies: E34 (15.6×), E21 (14.6×), E33 (7.4×), E18, E16 — block errors/inconsistencies. E34/E33 also get high attention in normal sessions, so attention is a pointer for analysts, not proof.
  Figures 11–13: attention examples (TP/FN/FP/TN), lift by event type, per-head maps.
- Week 6 Part A (HDFS, same test set): all recomputed metrics match the saved JSONs; table in `results/metrics/comparison_hdfs.csv`, figures 14 (PR curves) and 15 (missed vs false alarms).
  Logistic Regression is a very strong HDFS baseline (0 missed, 102 false alarms). The DL advantage on HDFS is fewer false alarms, explainability and (DeepLog) no labels, not F1.
- Week 6 Part B (BGL, 4,747,963 lines → 400 Drain3 templates, Content-only to prevent label leakage; 237,398 fixed 20-line windows, 8.53% anomalous; chronological 70/15/15 split: 166,178 / 35,610 / 35,610):
  - When system is stable (`val`, 3.02% unseen tokens): **Transformer achieves Val F1 = 98.07%** (LSTM 79.71%, DeepLog 75.08%), proving the pipeline generalizes across systems.
  - Under severe chronological **Concept Drift** (`test`, last 15% of period: unseen tokens jump to **61.06%**, appearing in 63.47% of normal windows & 82.27% of anomaly windows due to new firmware/job logs):
    - **Transformer** (Test F1 35.14%, P **96.27%**, R 21.49%, 25 FP / 2,360 FN) & **Logistic Regression** (F1 34.67%, P **97.39%**, R 21.09%, 17 FP) avoid false alarms on new normal logs, and Transformer `[CLS]` attention still pinpoints hardware faults (`E22: machine check status register` 16.8× lift), but miss unseen failure templates.
    - **DeepLog** (`use_eos=False`, τ=8.97e-8: Test F1 21.84%, P 12.32%, R **96.37%**, 109 FN / 20,621 FP) & **Supervised LSTM** (F1 22.74%, R **98.20%**, 54 FN) catch >96% of future anomalies because `<UNK>` has near-zero normal probability, at the cost of alert fatigue whenever system updates introduce new benign logs — motivating **periodic re-baselining + Hybrid 2-Tier SOC triage**.
  - Saved `results/metrics/comparison_bgl.csv`, `*_bgl.json`, `checkpoints/*_bgl.*`, `data/processed/BGL/*.csv`, and figures `16_comparison_bgl_pr_curves.png` & `17_comparison_hdfs_vs_bgl.png`.
- Data integrity: an earlier Colab run read a partially uploaded train.csv (212,278 normals). Resolved; `04b` and `05` now
  stop with an error unless train/val/test have 402,542 / 86,259 / 86,260 rows. Local md5 of train.csv: f8aa54339c4ee65b2c4e8b1a4e3ffd94.
- Supervised LSTM threshold = 0.95 (chosen on validation F1), anomaly class weight ≈ 33.15.

## Evaluation Metrics (SOC Focused)
- **Primary**: F1-Score.
- **Secondary**: Recall (don't miss intrusions/failures), Precision (limit alert fatigue), PR-AUC, Confusion Matrix.
- **Accuracy Warning**: Never rely on Accuracy alone — predicting all Normal yields 97.1% accuracy (Accuracy Paradox).

## Coding Guidelines & Conventions
- Always include Python type hints (`from typing import ...`).
- Provide docstrings for all functions, classes, and pipeline steps.
- Organize notebooks with structured Markdown headers, Thai conceptual explanations, and visual charts.
- Reproducibility: fixed seed `SEED = 42` across Python, NumPy, and PyTorch.
- Save metrics as JSON in `results/metrics/<model>_hdfs.json` and figures in `results/figures/` (numbered prefix, e.g. `09_...png`).

## Teaching Mode (Strict Rule for AI Assistance)
- ทีมมาจากสาย Cyber Security ไม่มีพื้นฐาน ML/DL มาก่อน
- อธิบายหลักการ + เหตุผล (motivation) ก่อนเขียน code ทุกครั้ง
- ใช้ analogy ที่ทีมคุ้นเคย เช่น SOC, SIEM, Snort/YARA rules, IDS
- สอนทีละขั้น ไม่ dump code ก้อนใหญ่ที่ไม่มีคำอธิบาย
- ใช้ภาษาไทยอธิบายแนวคิด
