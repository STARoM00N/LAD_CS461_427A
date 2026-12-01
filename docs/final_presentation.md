---
title: "LogSentinel: ระบบตรวจจับความผิดปกติใน System Log ด้วย Deep Learning สำหรับ SOC"
subtitle: "การนำเสนอโครงงานปลายภาค — รายวิชา CS461 Deep Learning"
author: "ธนกร จำนงประโคน (1660701168) · ศิวกร สุภาวงค์ (1660700251) · นิธิสิทธิ์ เสนาหาญ (1660701317) · ภูวดล ผิวบางกูล (1660702067)"
date: "ธันวาคม 2569"
---

# 1. ที่มาของปัญหาและวัตถุประสงค์โครงงาน

- **ปัญหาในศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (SOC):**
  - ปริมาณ Log มหาศาลเกินมนุษย์อ่านทัน (HDFS เพียงระบบเดียวมี **11.17 ล้านบรรทัด** ใน 38.7 ชม.)
  - ความผิดปกติถูกกลบอยู่ใต้ข้อมูลปกติ (**Class Imbalance 2.93%**)
  - กฎ Rule/Regex แบบเดิมตามไม่ทันภัยคุกคามใหม่ และสร้าง **Alert Fatigue**
- **วัตถุประสงค์หลักทั้ง 3 ข้อ (บรรลุครบ 100%):**
  1. พัฒนาโมเดล Deep Learning ระดับ Session บน HDFS ให้ได้ **F1-Score >= 80%** *(ทำได้จริง **99.04%**)*
  2. เปรียบเทียบ **5 โมเดล 3 แนวทาง** (ML Baseline, Supervised DL, Normal-Only DeepLog) พร้อมทดสอบข้ามระบบบน **BGL**
  3. สร้างเว็บแอปต้นแบบด้วย **Streamlit** อัปโหลด Log จริง พร้อมไฮไลต์บรรทัดต้นตอความผิดปกติ

# 2. ภาพรวมสถาปัตยกรรมระบบ (LogSentinel Pipeline)

- **ขั้นตอนที่ 1 — Log Parsing (Drain3 + Regex Masking):**
  - ปกปิดตัวแปร (`<BLK>`, `<IP>`, `<NUM>`, `<HEX>`, `<NODE>`) แล้วแปลงข้อความดิบเป็นรหัสเหตุการณ์ (`E1..En`)
- **ขั้นตอนที่ 2 — Sessionization & Fair Split (70 / 15 / 15):**
  - HDFS: จัดกลุ่มตาม `block_id` (575,061 sessions, Stratified Split)
  - BGL: ตัด Fixed Window 20 บรรทัด (237,398 windows, Chronological Split ห้ามแอบดูอนาคต)
- **ขั้นตอนที่ 3 — Dual-Paradigm Deep Learning Engine (`src/models/`):**
  - ด่านหลัก: **Transformer Encoder** (แม่นยำสูง + `[CLS]` Attention)
  - ด่านเสริม: **DeepLog** (ฝึกเฉพาะ Log ปกติ จับ Zero-day / Early Termination / Drift)
- **ขั้นตอนที่ 4 — Explainable SOC Web Dashboard (`app/app.py`):**
  - คัดกรอง Alert 4 ระดับ (CRITICAL / HIGH / MEDIUM / NORMAL) พร้อมสืบสวนรายบรรทัด

# 3. ชุดข้อมูล HDFS, Accuracy Paradox และ Drain3 Parsing

:::::::::::::: {.columns}
::: {.column width="52%"}
- **Accuracy Paradox:**
  - Normal **97.07%** vs Anomaly **2.93%**
  - เดา "ปกติ" 100% ได้ Accuracy **97.1%** แต่ Recall = 0%
  - จึงใช้ **F1-Score, Recall, Precision, PR-AUC** แทน
- **ผลลัพธ์ Drain3 Parsing:**
  - แปลงครบ 11.17M บรรทัด (หลุด 0) -> **45 Templates (`E1..E45`)**
  - ความยาว Session ตรง Loghub **100.00%**
  - Stratified 70/15/15: Train `402k` · Val `86k` · Test `86k`
:::
::: {.column width="48%"}
![](../results/figures/02_label_distribution.png)
:::
::::::::::::::

# 4. Baseline Models และจุดบอดเรื่องลำดับเวลา

- **แนวทาง Baseline (`03_baseline_models.ipynb`):**
  - แปลง Session เป็นเวกเตอร์นับความถี่ (`CountVectorizer` 45 มิติ)
  - **Logistic Regression (`class_weight='balanced'`):** F1 = **98.02%** (Recall 100%, FP = 102)
  - **Isolation Forest (Unsupervised):** F1 = **63.69%** (FN = 943, FP = 862)
- **จุดบอดสำคัญเชิง Security — Analogy ตู้ ATM:**
  - ปกติ: `สอดบัตร -> ใส่รหัสผ่าน -> ถอนเงิน -> รับเงิน`
  - ถูกแฮก: `สอดบัตร -> ถอนเงิน -> ใส่รหัสผ่าน -> รับเงิน`
  - ตัวนับความถี่มองว่าเหมือนกันเป๊ะ เพราะ **ไม่เข้าใจลำดับก่อน-หลัง (Order-agnostic)** และอธิบายรายบรรทัดไม่ได้
  - จึงต้องก้าวสู่โมเดลลำดับเวลา: **LSTM, DeepLog และ Transformer**

# 5. Supervised Session LSTM (`04_lstm_deeplog.ipynb`)

- **สถาปัตยกรรม:** `Embedding(32)` -> `2-Layer LSTM(64, dropout 0.2)` -> `Linear(1)` (59,937 params)
- **กลไกจัดการ Imbalance — `pos_weight = 33.15`:**
  - คำนวณจากอัตราส่วน Normal / Anomaly (`390,755 / 11,787 = 33.15`)
  - ลงโทษใน `BCEWithLogitsLoss` หนักขึ้น **33 เท่า** หากปล่อย Anomaly หลุดรอด
- **การจูนเกณฑ์ตัดสินบน Validation:** เลือก `threshold = 0.950`
- **ผลลัพธ์บน HDFS Test (86,260 sessions):**
  - **F1 = 98.71%** | Precision = **97.64%** | Recall = **99.80%** | PR-AUC = **99.96%**
  - หลุดรอดเพียง **5 เคส** · แจ้งเตือนผิด **61 เคส** (ลด FP ลง 40% จาก Logistic Regression)
  - **ข้อจำกัด:** เป็น Black Box อธิบายบรรทัดไม่ได้ และต้องมี Label การโจมตีในการฝึกสอน

# 6. Pure DeepLog (Normal-Only) & Ablation แก้ปัญหา 2 จุด

:::::::::::::: {.columns}
::: {.column width="54%"}
- **แนวคิด:** ฝึกด้วย **Normal Sessions เท่านั้น** ทายเหตุการณ์ถัดไปจากประวัติ $w = 10$ ก้าว (เหมือนคีย์บอร์ดเดาคำถัดไป)
- **ทำไมรอบแรกได้ F1 แค่ 67.93%?** พบจุดอ่อน 2 จุดที่กฎตัดสิน:
  1. **ไม่มี `<EOS>`:** Session ที่ตายกลางคัน (เช่น `E1 E2`) ไม่ถูกลงโทษ
  2. **Top-$k$ ไม่ต่อเนื่อง:** อันดับ 4–5 มักเป็นสัญญาณรบกวน
- **ผล Ablation (CPU 25k -> A100 Full 390,755 normals):**
  - Original Top-$k$: `68.69%` -> `+Prob` `81.68%` -> `+EOS` `83.87%`
  - **`+EOS + Prob (tau=1.88e-4)` บน A100: F1 = 92.78%**
  - Precision **95.94%** | Recall **89.83%** | PR-AUC **98.42%**
:::
::: {.column width="46%"}
![](../results/figures/08_deeplog_val_tau_tuning_eos_prob.png)
:::
::::::::::::::

# 7. Transformer Encoder & Validation Plateau Thresholding

- **สถาปัตยกรรม (`05_transformer.ipynb`):**
  - `Embedding(64)` + `Sinusoidal Positional Encoding` + **2 Encoder Layers x 4 Heads** (`ff_dim=128`, 70,081 params)
  - ใช้โทเคน **`<CLS>`** เป็น "หัวหน้ากะ SOC" สรุปบริบทของทุก Event พร้อมกันแบบขนาน
- **กฎเลือก Threshold เพื่อความเสถียรของ SOC (Validation Plateau Center):**
  - บน Validation ช่วง `0.465 - 0.990` ให้ค่า F1 สูงใกล้เคียงกันมาก (ต่างไม่เกิน 0.01)
  - จุดสูงสุดเดี่ยว (`0.99`) อยู่ขอบกริด เสี่ยงปล่อยเคสอ่อนหลุดรอด -> จึงเลือกจุดกึ่งกลางช่วงราบ **`threshold = 0.728`**
- **ผลลัพธ์อันดับ 1 บน HDFS Test Set:**
  - **F1 = 99.04%** | Precision = **98.13%** | Recall = **99.96%** | PR-AUC = **99.97%**
  - จาก 86,260 sessions: **หลุดรอดแค่ 1 เคส** และ **แจ้งเตือนผิดน้อยที่สุดเพียง 48 เคส!**

# 8. เปรียบเทียบ 5 โมเดลบน HDFS Test Set (86,260 Sessions)

| โมเดล | F1 | Precision | Recall | PR-AUC | FN | FP | ms/1k |
|-----------------------|------:|-------:|------:|------:|----:|----:|----:|
| **Transformer** | **99.04%** | **98.13%** | 99.96% | **99.97%** | 1 | **48** | 98 |
| **Supervised LSTM** | 98.71% | 97.64% | 99.80% | 99.96% | 5 | 61 | 32 |
| **Logistic Reg.** | 98.02% | 96.12% | **100.00%** | 97.69% | **0** | 102 | **7** |
| **DeepLog (+EOS)** | 92.78% | 95.94% | 89.83% | 98.42% | 257 | 96 | 175 |
| **Isolation Forest** | 63.69% | 64.74% | 62.67% | 73.36% | 943 | 862 | 9 |

# 9. เส้นโค้ง Precision-Recall (HDFS Test Set)

![](../results/figures/14_comparison_pr_curves.png)

# 10. มุมมองความเสี่ยง SOC: เคสหลุดรอด (FN) vs แจ้งเตือนผิด (FP)

![](../results/figures/15_comparison_soc_errors.png)

# 11. Explainability: Transformer ชี้เป้าบรรทัดต้นตอให้ SOC

:::::::::::::: {.columns}
::: {.column width="44%"}
- ดึง **`[CLS]` Attention** ชั้นสุดท้ายคู่กับแม่แบบ Drain3
- เหตุการณ์ที่มี **Attention Lift สูงสุดใน Anomaly** ล้วนเป็น Error จริงเชิงระบบ:
  - `E34` unowned block (**15.6x**)
  - `E21` redundant block (**14.6x**)
  - `E33` BlockInfo not found (**7.4x**)
  - `E16` writeBlock IOException
- **Multi-Head:** ทั้ง 4 Heads แบ่งหน้าที่ตรวจ Error, เทียบความสำเร็จ/ล้มเหลว และเช็กการ Replicate
- *ข้อพึงระวัง:* ใช้เป็น **เบาะแสชี้เป้า** ให้ Analyst สืบสวนต่อ ไม่ใช่หลักฐานชี้ขาดเดี่ยวๆ
:::
::: {.column width="56%"}
![](../results/figures/11_transformer_attention_examples.png)
:::
::::::::::::::

# 12. ทดสอบข้ามระบบบน BGL & บทเรียน Concept Drift

:::::::::::::: {.columns}
::: {.column width="46%"}
- **BGL (4.75M บรรทัด, 215 วัน):** ตัดเฉลยคอลัมน์ 1 -> 400 templates -> 237,398 windows (20 บรรทัด) -> **Chronological 70/15/15**
- **ช่วงระบบนิ่ง (`Val`, Drift 3.0%):**
  - **Transformer Val F1 = 98.07%** (LSTM 79.71%, DeepLog 75.08%) -> *ย้าย Pipeline ข้ามระบบได้จริง!*
- **ช่วงอนาคต (`Test`, Drift 61.1%):**
  - **Transformer:** Precision **96.27%** (FP แค่ 25) + ชี้ `E22: machine check` (16.8x) แต่ Recall 21.5%
  - **DeepLog:** Recall **96.37%** (FN แค่ 109) จับของใหม่ได้เกือบหมด แต่ FP พุ่งจาก Log เฟิร์มแวร์ใหม่
:::
::: {.column width="54%"}
![](../results/figures/17_comparison_hdfs_vs_bgl.png)
:::
::::::::::::::

# 13. เว็บแอปต้นแบบ SOC (`Streamlit`) และโหมด Hybrid 2-Tier

- **ทำไมเลือก Streamlit + แยกหลังบ้าน `src/` อิสระ?**
  - Python ล้วน 100% เชื่อมตรงกับ PyTorch & Drain3 พร้อมแคช `@st.cache_resource` ตอบสนองในหลักสิบมิลลิวินาที
  - แยก `src/` (`log_parser.py`, `loaders.py`, `explainer.py`) อิสระจาก UI -> ต่อยอดครอบด้วย **FastAPI + SIEM** ใน Production ได้ทันที
- **โหมดคัดกรอง Hybrid 2-Tier (Transformer + DeepLog ทำงานร่วมกัน):**
  - **CRITICAL (Confirmed):** ทั้งสองด่านยืนยันตรงกัน
  - **HIGH (Signature Match):** Transformer เตือน (ความแม่นยำ >96–98%) พร้อมไฮไลต์ Attention
  - **MEDIUM (Zero-Day / Drift Watch):** DeepLog เตือนตัวเดียว (เตือนเหตุแปลกใหม่หรือต้อง Re-baseline)
  - **NORMAL:** ปกติทั้งสองด่าน
- **การทดสอบอัตโนมัติ (`tests/test_app_backend.py`):** ผ่านครบ 3/3 (HDFS, BGL, Headless UI) ใน 2.2 วินาที

# 14. Live Demo Showcase: สาธิตระบบจริง (`streamlit run app/app.py`)

- **เคสสาธิตที่ 1 — HDFS Mixed SOC Queue (7 Unseen Test Sessions):**
  - แยก 3 ปกติ vs 4 ผิดปกติถูกต้อง **100%** (`F1 = 100%, FP = 0, FN = 0`)
  - ไฮไลต์เคส `blk_6279226377833208445`: Attention ชี้ตรงจุดที่ `E33` (BlockInfo not found)
  - **เคสเด็ด `blk_10161372395851679`:** มีแค่ 2 บรรทัด `INFO` ไม่มีคำว่า Error เลย -> กฎ Regex ทั่วไปพลาด 100% แต่ DeepLog ชี้ `<EOS>` จบห้วนและ Transformer จับได้ทันที!
- **เคสสาธิตที่ 2 — สลับโปรไฟล์เป็น BGL Supercomputer Logs:**
  - `W000002` (ฮาร์ดแวร์พัง `W202272`): Transformer ยืนยันพร้อมไฮไลต์ `E22: machine check status register` (16.8x)
  - `W000004` (Drift ใหม่ `W202856`): DeepLog ดักขึ้นเป็น **MEDIUM (Zero-Day / Drift Watch)** เสริมให้ทันที
- **เคสสาธิตที่ 3 — ปรับ Slider Threshold สด & อัปโหลดไฟล์ `.log` / `.csv`**

# 15. ข้อจำกัด การขยายสู่ Linux/Windows และแนวทางต่อยอด

- **ข้อจำกัดสำคัญ:**
  - รหัส Event ID (`E1..En`) ผูกกับแต่ละระบบ และโมเดลคงที่อ่อนไหวต่อ **Concept Drift** เมื่อระบบอัปเดตแพตช์
- **วิธีนำไปใช้กับระบบใหม่ (Linux Syslog / Windows Event Log):**
  1. **วันแรก (ไม่มี Label โจมตี):** เก็บ Log ปกติ 1–2 สัปดาห์ -> รัน Drain3 -> เทรน **DeepLog (Normal-only)** เปิดเฝ้าระวังได้ทันที
  2. **ระยะสะสม Incident:** นำเคสที่ยืนยันแล้วมาเทรน **Transformer** เสริมเป็นด่านความแม่นยำสูง
  3. **การดูแลระยะยาว:** ทำ **Periodic Re-baselining** หลังการอัปเดตซอฟต์แวร์ทุกครั้ง
- **แนวทางวิจัยต่อยอด (Future Work):**
  - ใช้ **Semantic Log Embedding (BERT/LLM)** อ่านความหมายภาษาอังกฤษของ Template เพื่อให้ถ่ายทอดความรู้ข้ามระบบ (Zero-shot Transfer) และรับมือ `<UNK>` ได้ดีขึ้น

# 16. สรุปผลความสำเร็จ & ถาม-ตอบ (Q&A)

- **บรรลุครบทุกเป้าหมายของโครงงาน LogSentinel:**
  - **Transformer Encoder (HDFS):** **F1 = 99.04%** (หลุดแค่ 1 จาก 2,526, แจ้งเตือนผิดแค่ 48) — เกินเป้า 80% ขาดลอย
  - **DeepLog ปรับปรุงใหม่ (ไม่ใช้ Label):** ยกระดับจาก 67.93% -> **92.78% F1**
  - **Cross-System BGL:** ยืนยัน **98.07% Val F1** ช่วงระบบนิ่ง และเปิดเผยกลยุทธ์รับมือ **Concept Drift** ด้วย Hybrid 2-Tier
  - **Streamlit SOC App:** ใช้งานได้จริง รองรับ `.log`/`.csv` พร้อม Explainability ครบทั้ง 2 โมเดล
- **ขอบคุณคณะกรรมการทุกท่านครับ — พร้อมเปิดรับคำถาม (Q&A)**
