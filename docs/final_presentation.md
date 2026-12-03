---
title: "LogSentinel: ระบบตรวจจับความผิดปกติใน System Log ด้วย Deep Learning สำหรับ SOC"
subtitle: "CS461 Neural Networks and Deep Learning (Section 427A) · Semester 1/2569"
author: "ธนกร จำนงประโคน (1660701168) · ศิวกร สุภาวงค์ (1660700251) · นิธิสิทธิ์ เสนาหาญ (1660701317) · ภูวดล ผิวบางกูล (1660702067)"
date: "กลุ่ม LogSentinel · ธันวาคม 2569"
---

# 1. Introduction / Guide — ภาพรวมโครงงานและลำดับการนำเสนอ

- **LogSentinel คืออะไร?** ระบบ Deep Learning ตรวจจับและอธิบายความผิดปกติใน System Log ระดับ Session สำหรับศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (SOC)
- **เป้าหมายหลัก:** F1-Score >= 80% บน HDFS *(ทำได้จริง **99.04%**)* + ทดสอบข้ามระบบบน BGL + เว็บแอปต้นแบบ **Streamlit**
- **ลำดับการนำเสนอทั้ง 5 ส่วน (สมาชิก 4 คน):**
  1. **Introduction & Problem** — ธนกร จำนงประโคน (`1660701168`)
  2. **Solution, Method & Model Architecture *(เน้นพิเศษ #1)*** — ศิวกร สุภาวงค์ (`1660700251`)
  3. **Result & Evaluation: Metrics, Baselines, BGL *(เน้นพิเศษ #2)*** — นิธิสิทธิ์ เสนาหาญ (`1660701317`)
  4. **Error Analysis, Live Demo & Conclusion** — ภูวดล ผิวบางกูล (`1660702067`)

# 2. Problem — ทำไมโจทย์นี้จึงสำคัญในงาน SOC?

- **ปัญหาคอขวด 3 ประการของนักวิเคราะห์ SOC Tier 1:**
  - **ปริมาณ Log มหาศาล:** HDFS เพียงระบบเดียวผลิต **11.17 ล้านบรรทัด** ภายใน 38.7 ชม. เกินกำลังมนุษย์อ่านทัน
  - **ความไม่สมดุลรุนแรง (Class Imbalance):** Anomaly มีเพียง **2.93%** ถูกกลบอยู่ใต้ Log ปกติ 97.07%
  - **ข้อจำกัดของ Rule / Regex แบบเดิม:** ต้องเขียนด้วยมือ ตามไม่ทันความผิดปกติใหม่ (Zero-day) และสร้าง **Alert Fatigue**
- **นิยามโจทย์ (Input / Output):**
  - **Input:** ลำดับ Event ID ของ 1 Session (`[E1, E2, ..., E_L]`) ที่แปลงจาก Log ดิบด้วย Drain3
  - **Output:** (1) คำตัดสินระดับ Session (`Normal = 0` / `Anomaly = 1`) พร้อม Anomaly Score และ (2) คำอธิบายชี้เป้าบรรทัดต้นตอ

# 2. Problem — ชุดข้อมูล แหล่งที่มา และการแบ่ง Train / Val / Test

:::::::::::::: {.columns}
::: {.column width="54%"}
- **แหล่งที่มา:** คลังข้อมูลสาธารณะ **Loghub** (Zenodo 8196385)
- **ชุดหลัก — HDFS_v1 (38.7 ชม.):**
  - 11,175,629 บรรทัด -> จัดกลุ่มตาม `block_id` ได้ **575,061 sessions** (Anomaly **2.93%**)
  - แบ่ง **Stratified 70/15/15**: Train `402,542` · Val `86,259` · Test `86,260`
- **ชุดเสริมข้ามระบบ — BGL (214.7 วัน):**
  - 4,747,963 บรรทัด -> ตัดหน้าต่างคงที่ 20 บรรทัดได้ **237,398 windows** (Anomaly **8.53%**)
  - แบ่ง **Chronological 70/15/15** เรียงตามเวลาจริง (ป้องกัน Temporal Leakage): `166k / 35.6k / 35.6k`
:::
::: {.column width="46%"}
![](../results/figures/02_label_distribution.png)
:::
::::::::::::::

# 3. Solution — แนวทางแก้ปัญหาและเหตุผลที่เลือกวิธีนี้

- **ทำไมวิธีนับความถี่แบบเดิมไม่พอ? (ATM Sequence Analogy):**
  - `สอดบัตร -> ใส่รหัส -> ถอนเงิน` กับ `สอดบัตร -> ถอนเงิน -> ใส่รหัส` มีจำนวนครั้งของ Event เท่ากันเป๊ะ แต่ความหมายเชิง Security ต่างกันสิ้นเชิง!
- **แนวทาง 3 ชั้นของ LogSentinel:**
  1. **Drain3 + Regex Masking:** แปลง Log ดิบเป็นแม่แบบมาตรฐานด้วยความเร็ว O(1) โดยไม่เกิดคำศัพท์ระเบิด
  2. **Dual-Paradigm Deep Learning:**
     - **Transformer Encoder (Supervised):** จับความสัมพันธ์ทั้ง Session แบบขนาน แม่นยำสูง พร้อม `[CLS]` Attention อธิบายผล
     - **DeepLog (Normal-Only):** ฝึกเฉพาะ Log ปกติ จับความผิดปกติที่ไม่มี Label (Zero-day) และเคสจบกลางคัน (`<EOS>`)
  3. **Hybrid 2-Tier SOC Web App (`Streamlit`):** แยกหลังบ้าน `src/` อิสระจาก UI คัดกรองแจ้งเตือน 4 ระดับพร้อมสืบสวนรายบรรทัด

# 4. Method — การเตรียมข้อมูลและการฝึกสอนโมเดล

- **การเตรียมข้อมูลและป้องกัน Data Leakage:**
  - **HDFS:** Mask `<BLK>`, `<IP>`, `<NUM>` -> Drain3 ได้ **45 templates** (ความยาวตรง Loghub **100.00%**)
  - **BGL:** ตัดคอลัมน์เฉลยที่ 1 และระดับ `FATAL/INFO` ทิ้งทั้งหมด (กัน Label Leakage) + Mask `<NODE>`, `<HEX>`, `<IP>`, `<NUM>` -> **400 templates**
  - สร้างพจนานุกรมจากชุด **Train เท่านั้น** (`<PAD>=0, <UNK>=1`); คำศัพท์ใหม่ในอนาคตแปลงเป็น `<UNK>`
- **การฝึกสอน (`SEED = 42`, เก็บ Checkpoint ที่ Val Loss ต่ำสุด):**
  - **Supervised LSTM & Transformer:** `BCEWithLogitsLoss(pos_weight=33.15 HDFS / 10.11 BGL)` ลงโทษหนักขึ้น 33 เท่าเมื่อปล่อย Anomaly หลุด; AdamW (`lr=1e-3, wd=1e-2`), Batch 256, Grad Clip 1.0, 5–6 Epochs
  - **DeepLog:** ฝึกเฉพาะ Normal sessions ด้วย `CrossEntropyLoss`, Adam (`lr=1e-3`), Window w = 10, 5 Epochs
  - **Validation Thresholding:** Transformer ใช้ **Validation Plateau Center** (`0.728`) เพื่อสร้าง Margin ความเสถียรด้าน Recall; DeepLog จูน tau บน Val (`1.88e-4`)

# 4. Model Architecture [เน้นพิเศษ] — Transformer Encoder (70,081 Params)

![](../docs/figures/arch_01_transformer_encoder.png)

# 4. Model Architecture [เน้นพิเศษ] — หน้าที่แต่ละชั้น & พารามิเตอร์

| ส่วนประกอบ (Transformer V=48) | หน้าที่หลัก | พารามิเตอร์ |
|------------------------|-----------------------------------------------|---------:|
| **Event Embedding (`48->64`)** | แปลง Event ID เป็นเวกเตอร์ความหมาย (คูณ sqrt(64), `<PAD>=0`) | 3,072 |
| **Sinusoidal Positional Enc.** | ระบุลำดับก่อน-หลังของเหตุการณ์เมื่ออ่านแบบขนาน | 0 (Fixed) |
| **2x Multi-Head Attn (4H)** | ทุก Event เชื่อมโยงบริบทกัน + คืนเมทริกซ์ Attention อธิบายผล | 33,280 |
| **2x FFN (`64->128->64`) + LN** | แปลงคุณลักษณะไม่เชิงเส้น (GELU) + Residual/LayerNorm | 33,664 |
| **`[CLS]` Classifier (`64->1`)** | สรุปบริบททั้ง Session ที่ตำแหน่ง 0 ออกเป็น `P(Anomaly)` | 65 |
| **รวมทั้งหมด** | **ขนาดกะทัดรัด รันบน CPU < 0.1 วินาที / 1k sessions** | **70,081** |

# 4. Model Architecture [เน้นพิเศษ] — LSTM, DeepLog & Hybrid 2-Tier

![](../docs/figures/arch_02_lstm_vs_deeplog_hybrid.png)

# 5. Result — กราฟ Training & Validation Loss ของโมเดล Deep Learning

:::::::::::::: {.columns}
::: {.column width="50%"}
![](../results/figures/09_transformer_training_loss.png)
:::
::: {.column width="50%"}
![](../results/figures/07_deeplog_training_loss_eos_prob.png)
:::
::::::::::::::

# 5. Result — ผลลัพธ์หลักบน HDFS Test Set (86,260 Sessions)

| โมเดล | F1 | Precision | Recall | PR-AUC | FN | FP | ms/1k |
|-----------------------|------:|-------:|------:|------:|----:|----:|----:|
| **Transformer** | **99.04%** | **98.13%** | 99.96% | **99.97%** | 1 | **48** | 98 |
| **Supervised LSTM** | 98.71% | 97.64% | 99.80% | 99.96% | 5 | 61 | 32 |
| **Logistic Reg.** | 98.02% | 96.12% | **100.00%** | 97.69% | **0** | 102 | **7** |
| **DeepLog (+EOS)** | 92.78% | 95.94% | 89.83% | 98.42% | 257 | 96 | 175 |
| **Isolation Forest** | 63.69% | 64.74% | 62.67% | 73.36% | 943 | 862 | 9 |

# 5. Evaluation [เน้นพิเศษ] — Metric ที่ใช้ & PR Curve เทียบ Baseline

:::::::::::::: {.columns}
::: {.column width="42%"}
- **ทำไมไม่ใช้ Accuracy?**
  - **Accuracy Paradox:** เดาปกติทุกครั้งได้ **97.1%** แต่จับเหตุร้ายได้ **0%**
  - ใช้ **F1-Score (หลัก), Recall, Precision, PR-AUC** สะท้อนงาน SOC จริง
- **ผลจาก PR Curve (ขวา):**
  - ช่วง **Recall > 0.98** (ย่านใช้งานจริงของ SOC ที่ห้ามพลาด) **Transformer** รักษา Precision สูงกว่าทุกโมเดล (PR-AUC **99.97%**)
  - กลุ่มไม่ใช้ Label: **DeepLog (98.42%)** ชนะ **Isolation Forest (73.36%)** ขาดลอย
:::
::: {.column width="58%"}
![](../results/figures/14_comparison_pr_curves.png)
:::
::::::::::::::

# 5. Evaluation [เน้นพิเศษ] — มุมมอง SOC (FN vs FP) & DeepLog Ablation

:::::::::::::: {.columns}
::: {.column width="46%"}
- **ข้อได้เปรียบจริงของ DL บน HDFS:**
  - **Transformer** ลด False Alarm ลงมากกว่าครึ่งเมื่อเทียบกับ Logistic Regression (**48 vs 102**) และหลุดแค่ **1 เคส**
- **DeepLog Ablation (แก้จาก 67.93% -> 92.78%):**
  - Baseline Top-k (`k=5`): **68.69%** (A100: 67.93%)
  - `+ Probability Threshold (tau)`: **81.68%**
  - `+ <EOS> Token` (จับจบกลางคัน): **83.87%**
  - **`+ <EOS> + tau` (CPU 25k)**: **91.34%**
  - **`+ <EOS> + tau` (A100 Full 390k)**: **92.78%**
:::
::: {.column width="54%"}
![](../results/figures/15_comparison_soc_errors.png)
:::
::::::::::::::

# 5. Evaluation [เน้นพิเศษ] — ข้ามระบบ BGL & บทเรียน Concept Drift

:::::::::::::: {.columns}
::: {.column width="46%"}
- **ช่วงระบบนิ่ง (`Val`, Drift 3.0%):**
  - **Transformer Val F1 = 98.07%** (LSTM 79.71%, DeepLog 75.08%) -> *ยืนยันย้าย Pipeline ข้ามระบบได้จริง!*
- **ช่วงอนาคต (`Test`, Drift 61.1% จากอัปเดตเฟิร์มแวร์):**
  - **Transformer:** Precision **96.27%** (FP แค่ 25) + ชี้ `E22: machine check` (16.8x) แต่ Recall 21.5%
  - **DeepLog:** Recall **96.37%** (FN แค่ 109) จับของใหม่ได้เกือบหมด แต่ FP พุ่งจาก Log เฟิร์มแวร์ใหม่
  - -> *เหตุผลสำคัญที่ต้องใช้ **Hybrid 2-Tier + Re-baselining***
:::
::: {.column width="54%"}
![](../results/figures/17_comparison_hdfs_vs_bgl.png)
:::
::::::::::::::

# 5. Evaluation [เน้นพิเศษ] — Error Analysis: วิเคราะห์ตัวอย่างที่ทายผิด

:::::::::::::: {.columns}
::: {.column width="46%"}
- **False Negative เดียวของ Transformer (1 / 2,526):**
  - Session ยาว 43 events มีการโอนย้ายบล็อกหลายรอบ คะแนน **0.649** (เกือบถึง `0.728`), มอง `E8` (Lift 7.9x)
- **False Positive ตัวอย่าง (48 / 83,734):**
  - คะแนน **1.000** มี `E32: added to invalidSet` ซ้ำ 3 ครั้ง + `E35` (exception) คล้าย Anomaly มาก (อาจเป็น Label Noise)
- **DeepLog FN (257) & BGL Drift Errors:**
  - DeepLog พลาดเมื่อแต่ละก้าว P > tau แต่โครงสร้างรวมผิด; บน BGL `<UNK>` ใน 63.5% ของ Normal windows ก่อให้เกิด 20,621 FP
- *ข้อสังเกต:* Attention เป็น **เบาะแสชี้เป้า** ไม่ใช่หลักฐานชี้ขาดเดี่ยวๆ
:::
::: {.column width="54%"}
![](../results/figures/11_transformer_attention_examples.png)
:::
::::::::::::::

# 5. Result & Live Demo — เว็บแอปต้นแบบ SOC (`streamlit run app/app.py`)

- **สถาปัตยกรรมแยกส่วน:** แพ็กเกจหลังบ้าน `src/` (`log_parser.py` Read-Only Drain3 + `loaders.py` + `explainer.py`) แยกอิสระจากหน้าเว็บ `app/app.py` (ทดสอบอัตโนมัติผ่าน 3/3 ใน 2.2 วินาที)
- **คิวสาธิตสดบนหน้าเว็บ (Live Demo):**
  1. **HDFS Mixed Queue (7 Unseen Test Sessions):** แยก 3 ปกติ vs 4 ผิดปกติได้ **100%** (F1 = 100%)
  2. **เคส `blk_6279226377833208445`:** ไฮไลต์สีแดงบรรทัด `E33: BlockInfo not found` + กราฟ Attention Lift & 4 Heads + Top-3 Expected ของ DeepLog
  3. **เคสเด็ด `blk_10161372395851679`:** มีแค่ 2 บรรทัด `INFO` ไร้คำว่า Error -> DeepLog ชี้ `<EOS>` จบห้วนและ Transformer จับได้!
  4. **สลับโปรไฟล์เป็น `BGL`:** Transformer จับฮาร์ดแวร์พัง `W202272` (`E22`, 16.8x) ส่วน DeepLog ดักเคส Drift `W202856` ขึ้นเป็น **MEDIUM (Zero-Day / Drift)**!

# 5. Limitations, Future Work & Conclusion

- **ข้อจำกัดสำคัญ:**
  - พจนานุกรม `E1..En` ผูกเฉพาะระบบ (เปลี่ยนระบบต้องฝึกน้ำหนักใหม่) และโมเดลคงที่อ่อนไหวต่อ **Concept Drift** เมื่อระบบอัปเดตแพตช์
- **แนวทางพัฒนาต่อ (Linux / Windows & Production):**
  - **2-Stage Rollout:** วันแรกใช้ **DeepLog** (Log ปกติ 1–2 สัปดาห์, ไม่ต้องมี Label โจมตี) -> สะสม Incident แล้วเสริม **Transformer** + ทำ **Periodic Re-baselining** หลังอัปเดตแพตช์
  - **Semantic Log Embedding (BERT/LLM):** อ่านความหมายภาษาอังกฤษใน Template เพื่อรับมือ `<UNK>` และถ่ายทอดความรู้ข้ามระบบ
  - **Production Integration:** นำ `src/` ครอบด้วย **FastAPI** เชื่อมต่อ SIEM จริง (Wazuh / Splunk / Elastic)
- **บทสรุป:** บรรลุครบทุกเป้าหมาย — **Transformer 99.04% F1**, **DeepLog 92.78% F1**, **BGL Val 98.07% F1** และ **Streamlit Hybrid SOC App** ที่ใช้งานได้จริง ขอบคุณครับ!
