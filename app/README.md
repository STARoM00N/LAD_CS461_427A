# LogSentinel — SOC Streamlit Dashboard

Interactive web prototype for session-level log anomaly detection and event-level explainability.

## Quick Start (run from the project root)
```bash
# 1. Run end-to-end backend smoke tests (HDFS + BGL)
python3 tests/test_app_backend.py

# 2. Launch the SOC web dashboard
streamlit run app/app.py
```

## Key Capabilities
- **Dual System Profiles**: Switch seamlessly between **HDFS** (`block_id` sessions, 45 Drain3 templates) and **BGL** (20-line fixed windows, 400 Drain3 templates).
- **Hybrid 2-Tier SOC Detection**: Combines **Transformer Encoder** (high-precision supervised signature + `[CLS]` self-attention) with **DeepLog** (normal-only next-event probability threshold $\tau$ for zero-day / drift watch), plus standalone **Supervised LSTM** comparison.
- **3 Input Channels**: 1-Click unseen test samples (`app/samples/`), `.log` / `.csv` file upload, or live raw log paste.
- **Explainable Incident Inspector**: Highlighted raw log lines, per-event `[CLS]` Attention Lift & 4-Head heatmap, and DeepLog step-by-step surprise vs. Top-3 expected events.
