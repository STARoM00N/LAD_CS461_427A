# Notebooks

Jupyter Notebooks ของโปรเจกต์ LogSentinel เรียงตามลำดับการทดลองตั้งแต่การสำรวจข้อมูลจนถึงการเปรียบเทียบข้ามระบบ (ทุก notebook ใช้ path แบบ relative เช่น `../data/...` จึงควรรันจากโฟลเดอร์ `notebooks/` ยกเว้น `06_comparison.ipynb` Part B ที่รองรับการรันบน Google Colab อัตโนมัติ)

## สถานะความคืบหน้า (ครบทุกขั้น 100%)

| # | Notebook | สถานะ | เนื้อหาและผลลัพธ์หลัก |
|---|----------|-------|----------------------|
| 1 | `01_eda.ipynb` | ✅ เสร็จสมบูรณ์ | สำรวจ HDFS log 11.17M บรรทัด, ปัญหา Imbalance 2.93% และ Accuracy Paradox |
| 2 | `02_log_parsing.ipynb` | ✅ เสร็จสมบูรณ์ | Drain3 parsing + masking (`<BLK>`, `<IP>`, `<NUM>`) ได้ 45 templates ตรง Loghub 100%, แบ่ง Stratified 70/15/15 |
| 3 | `03_baseline_models.ipynb` | ✅ เสร็จสมบูรณ์ | Event Count Vector + Logistic Regression (**98.02%**) และ Isolation Forest (**63.69%**) |
| 4 | `04_lstm_deeplog.ipynb` | ✅ เสร็จสมบูรณ์ | Supervised Session-level LSTM (`pos_weight=33.15`, `th=0.95`) ได้ **98.71% F1**, **99.80% Recall** |
| 4b | `04b_deeplog_next_event.ipynb` | ✅ เสร็จสมบูรณ์ | Pure DeepLog (Normal-only) + Ablation แก้ 2 จุด (`<EOS>` + Prob. Threshold $\tau$) ดัน F1 จาก **67.93% → 92.78%** |
| 5 | `05_transformer.ipynb` | ✅ เสร็จสมบูรณ์ | Transformer Encoder (`th=0.728` plateau center) ได้อันดับ 1 บน HDFS (**99.04% F1**, หลุดแค่ 1) + `[CLS]` Attention Explainability |
| 6 | `06_comparison.ipynb` | ✅ เสร็จสมบูรณ์ | **Part A:** เปรียบเทียบครบ 5 โมเดลบน HDFS test · **Part B:** ทดสอบข้ามระบบบน BGL (Chronological split & Concept Drift) |

## สรุปผล HDFS Test Set (86,260 sessions · Anomaly 2,526)

| โมเดล | Notebook | Precision | Recall | F1 | PR-AUC | TN / FP / FN / TP |
|---|---|---:|---:|---:|---:|---|
| **Transformer Encoder** (`th=0.728`) | 05 | **98.13%** | 99.96% | **99.04%** | **99.97%** | 83,686 / **48** / 1 / 2,525 |
| **Supervised LSTM** (`th=0.950`) | 04 | 97.64% | 99.80% | 98.71% | 99.96% | 83,673 / 61 / 5 / 2,521 |
| **Logistic Regression** | 03 | 96.12% | **100.00%** | 98.02% | 97.69% | 83,632 / 102 / **0** / 2,526 |
| **DeepLog (`+EOS`, $\tau=1.88\times 10^{-4}$)** | 04b | 95.94% | 89.83% | 92.78% | 98.42% | 83,638 / 96 / 257 / 2,269 |
| DeepLog Original (Top-$k$, $k=5$) | 04b | 90.34% | 54.43% | 67.93% | — | 83,587 / 147 / 1,151 / 1,375 |
| **Isolation Forest** | 03 | 64.74% | 62.67% | 63.69% | 73.36% | 82,872 / 862 / 943 / 1,583 |

## สรุปผล BGL Cross-System Test (`06_comparison.ipynb` Part B)

Parse 4,747,963 บรรทัด (เฉพาะฟิลด์ `Content` เพื่อกัน Label Leakage) ได้ **400 templates** → ตัด Fixed Window ละ 20 บรรทัดได้ **237,398 windows** (Anomaly 8.53%) → แบ่งตามเวลาจริง **Chronological 70 / 15 / 15**:
- **ช่วงระบบนิ่ง (`Val` — 35,610 windows, unseen tokens 3.02%):** **Transformer ได้ `Val F1 = 98.07%`** (LSTM `79.71%`, DeepLog `75.08%`)
- **ช่วงเกิด Concept Drift (`Test` — 35,610 windows ท้ายปี, unseen tokens พุ่งเป็น 61.06%):**
  - **Transformer:** F1 `35.14%`, Precision **`96.27%`** (FP แค่ `25`), Recall `21.49%` (FN `2,360`), PR-AUC `33.34%` — `[CLS]` Attention ชี้ฮาร์ดแวร์พัง `E22: machine check status register` (16.8× lift)
  - **Logistic Regression:** F1 `34.67%`, Precision **`97.39%`** (FP `17`), Recall `21.09%`, PR-AUC `31.37%`
  - **Supervised LSTM:** F1 `22.74%`, Precision `12.86%`, Recall **`98.20%`** (FN `54`, FP `20,009`), PR-AUC `18.78%`
  - **DeepLog (`use_eos=False`, $\tau=8.97\times 10^{-8}$):** F1 `21.84%`, Precision `12.32%`, Recall **`96.37%`** (FN `109`, FP `20,621`), PR-AUC `12.20%`
  - **Isolation Forest:** F1 `2.14%`, PR-AUC `7.24%`

## โค้ดที่ใช้ร่วมกันนอก Notebook (`src/`)
คลาสโมเดลและการโหลด checkpoint ถูกแยกออกมาเป็นแพ็กเกจมาตรฐานใน `src/` เพื่อใช้ร่วมกันระหว่าง `06_comparison.ipynb` และแอป `app/app.py`:
- `src/data/log_parser.py` — Read-only Drain3 parser สำหรับ `.log` ดิบและ `.csv`
- `src/models/networks.py` — `SessionLSTM`, `TransformerClassifier`, `DeepLogLSTM`
- `src/models/loaders.py` — โหลด checkpoint และคำนวณ anomaly score สเกลเดียวกัน
- `src/models/explainer.py` — ดึง `[CLS]` attention lift และ DeepLog next-event surprise
