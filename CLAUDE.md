# LogSentinel — CS461 Final Project (Claude Code Guide)

## Project Overview
**LogSentinel** is a Deep Learning-based Log Anomaly Detection system for Security Operations Centers (SOC).
- **Goal**: Binary classification at session level (`Normal = 0`, `Anomaly = 1`).
- **Primary Target**: F1-Score ≥ 80% on the HDFS dataset (**Achieved: 99.04%** with Transformer Encoder).
- **Prototype**: Interactive Streamlit web application (`app/app.py`) combining Hybrid 2-Tier SOC triage (Transformer + DeepLog) with event-level explainability.

## Team
- ธนกร จำนงประโคน (1660701168)
- ศิวกร สุภาวงค์ (1660700251)
- นิธิสิทธิ์ เสนาหาญ (1660701317)
- ภูวดล ผิวบางกูล (1660702067)

## Repository Layout
- `app/`: Streamlit SOC dashboard (`app.py`, `components/visuals.py`, `samples/*.log`)
- `src/data/`: `log_parser.py` (read-only Drain3 raw `.log` / `.csv` session parser for HDFS & BGL)
- `src/models/`: `networks.py`, `loaders.py`, `explainer.py`
- `notebooks/`: `01_eda.ipynb` → `06_comparison.ipynb` (all completed)
- `results/`: `metrics/*.json`, `comparison_{hdfs,bgl}.csv`, `figures/01..17_*.png`
- `checkpoints/`: `drain3_{hdfs,bgl}.bin`, `*_hdfs.pt`, `*_bgl.pt` (git-ignored)
- `tests/`: `test_app_backend.py` (end-to-end backend + headless Streamlit `AppTest`)
- `docs/`: Final project form, final report (`.md`/`.docx`/`.pdf`), slides (`.pptx`/`.pdf`), and scripts

## Verified Results Summary
- **HDFS Test Set (86,260 sessions, 2,526 anomalies)**:
  - Transformer Encoder (`th=0.728` plateau center): **F1 99.04%**, P 98.13%, R 99.96%, PR-AUC 99.97% (1 FN, 48 FP)
  - Supervised Session LSTM (`th=0.950`): F1 98.71%, P 97.64%, R 99.80%, PR-AUC 99.96% (5 FN, 61 FP)
  - Logistic Regression: F1 98.02%, P 96.12%, R 100.00%, PR-AUC 97.69% (0 FN, 102 FP)
  - DeepLog (`+EOS`, $\tau=1.88\times 10^{-4}$, Normal-only): F1 92.78%, P 95.94%, R 89.83%, PR-AUC 98.42% (257 FN, 96 FP)
  - Isolation Forest: F1 63.69%, P 64.74%, R 62.67%, PR-AUC 73.36% (943 FN, 862 FP)
- **BGL Cross-System Test (237,398 fixed 20-line windows, chronological 70/15/15)**:
  - Stable validation split (`3.02%` unseen tokens): Transformer **Val F1 = 98.07%** (LSTM 79.71%, DeepLog 75.08%)
  - Future test split under firmware Concept Drift (`61.06%` unseen tokens): Transformer F1 35.14% (**P 96.27%**, 25 FP), LR F1 34.67% (**P 97.39%**, 17 FP), LSTM F1 22.74% (**R 98.20%**, 54 FN), DeepLog F1 21.84% (**R 96.37%**, 109 FN), Isolation Forest F1 2.14%.

## Coding & Teaching Conventions
- Always include Python type hints and docstrings; fix `SEED = 42`.
- Teaching Mode: explain motivation & SOC/IDS analogies in Thai before dumping large code blocks.
