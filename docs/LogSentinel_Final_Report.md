---
title: "LogSentinel: ระบบตรวจจับความผิดปกติใน System Log ด้วย Deep Learning สำหรับศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (SOC)"
subtitle: "กลุ่ม LogSentinel | รายวิชา CS461 Neural Networks and Deep Learning (Section 427A) · ภาคเรียนที่ 1/2569"
author:
  - "ธนกร จำนงประโคน (1660701168)"
  - "ศิวกร สุภาวงค์ (1660700251)"
  - "นิธิสิทธิ์ เสนาหาญ (1660701317)"
  - "ภูวดล ผิวบางกูล (1660702067)"
date: "ลิงก์คลิปนำเสนอ: [ใส่ลิงก์ YouTube / Google Drive คลิปนำเสนอที่นี่ก่อนส่ง PDF]"
---

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทคัดย่อ (Abstract)

ระบบองค์กรสร้าง System Log หลายสิบล้านบรรทัดต่อวัน จนเกินกำลังนักวิเคราะห์ SOC ขณะที่กฎ Rule-based มักพลาดความผิดปกติใหม่และสร้าง Alert Fatigue โครงงาน **LogSentinel** จึงแปลง Log ดิบเป็นรหัสเหตุการณ์ด้วย **Drain3** แล้วเปรียบเทียบ 5 แบบจำลอง ได้แก่ Logistic Regression, Isolation Forest, Supervised LSTM, **DeepLog** (ฝึกเฉพาะ Log ปกติ) และ **Transformer Encoder** บนชุดข้อมูล **HDFS_v1** (575,061 sessions, Anomaly 2.93%) ผลพบว่า **Transformer** ทำคะแนนสูงสุดด้วย **F1 99.04%** (หลุด 1, ผิด 48 จาก 86,260 test sessions) พร้อมอธิบายบรรทัดต้นตอด้วย `[CLS]` Attention ส่วน **DeepLog** ปรับปรุงด้วย `<EOS>` และ Probability Threshold ได้ **F1 92.78%** โดยไม่ใช้ฉลากโจมตี การทดสอบข้ามระบบบน **BGL** ได้ Val F1 **98.07%** ช่วงนิ่งและเผยผล **Concept Drift** (61.1%) จนนำไปสู่เว็บแอป **Streamlit** โหมด **Hybrid 2-Tier SOC**

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 1 Introduction

*(ผู้รับผิดชอบเขียนบทนี้: ธนกร จำนงประโคน 1660701168)*

## 1.1 ภาพรวมโปรเจกต์

**LogSentinel** เป็นระบบตรวจจับความผิดปกติใน System Log ระดับ Session ด้วยเทคนิคการเรียนรู้เชิงลึก (Deep Learning) ที่ออกแบบมาเพื่อสนับสนุนการทำงานของนักวิเคราะห์ประจำศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (Security Operations Center: SOC) ระบบทำงานแบบครบวงจรตั้งแต่การแปลงข้อความ Log ดิบที่ไม่มีโครงสร้างด้วย **Drain3**, การจำแนก Session ที่ผิดปกติด้วยแบบจำลองเชิงลำดับ (**Transformer Encoder** และ **DeepLog**), การชี้เป้าบรรทัดต้นตอความผิดปกติ (Explainability) ไปจนถึงการนำเสนอผ่านเว็บแอปพลิเคชันต้นแบบด้วย **Streamlit**

## 1.2 ที่มาและความสำคัญของปัญหา

ในสภาพแวดล้อมด้านความปลอดภัยไซเบอร์และการปฏิบัติการไอที (Cybersecurity & IT Operations) เครื่องแม่ข่ายและระบบกระจายข้อมูลสร้าง Log ปริมาณมหาศาล ตัวอย่างเช่น ชุดข้อมูล HDFS เพียงระบบเดียวผลิต Log มากกว่า 11.17 ล้านบรรทัดภายในเวลาไม่ถึง 2 วัน ปัญหาหลักที่เกิดขึ้นหน้างานมี 3 ประการ ได้แก่

1. **ปริมาณข้อมูลเกินกำลังคน:** นักวิเคราะห์ SOC Tier 1 ไม่สามารถไล่อ่าน Log ดิบจำนวนหลายล้านบรรทัดเพื่อค้นหาเหตุขัดข้องหรือการโจมตีได้ทันเวลา
2. **ความผิดปกติถูกกลบในข้อมูลไม่สมดุล:** สัดส่วนเหตุการณ์ผิดปกติมีน้อยมาก (ประมาณ 2.93% ใน HDFS) ทำให้ร่องรอยอันตรายซ่อนตัวอยู่ท่ามกลางข้อความปกติจำนวนมหาศาล
3. **ข้อจำกัดของกฎแบบดั้งเดิม (Rule-based / Regex):** การเขียนกฎด้วยมือตามไม่ทันความผิดปกติรูปแบบใหม่ (Zero-day Behaviors) และมักสร้างการแจ้งเตือนผิดพลาดจำนวนมากจนเกิดภาวะเหนื่อยล้าจากการแจ้งเตือน (Alert Fatigue)

## 1.3 วัตถุประสงค์ของโครงงาน

1. พัฒนาแบบจำลอง Deep Learning สำหรับตรวจจับความผิดปกติระดับ Session (`Normal = 0`, `Anomaly = 1`) บนชุดข้อมูล HDFS ให้ได้ค่า **F1-Score ไม่ต่ำกว่า 80%**
2. เปรียบเทียบประสิทธิภาพของแบบจำลอง Deep Learning (Supervised LSTM, DeepLog และ Transformer Encoder) กับแบบจำลองพื้นฐานทาง Machine Learning (Logistic Regression และ Isolation Forest) พร้อมทดสอบความสามารถในการปรับใช้กระบวนการข้ามระบบบนชุดข้อมูล **BGL**
3. สร้างเว็บแอปพลิเคชันต้นแบบด้วย **Streamlit** ที่รองรับการอัปโหลดไฟล์ `.log` / `.csv` หรือวางข้อความ Log ดิบ เพื่อแสดงผลระดับ Session พร้อม Anomaly Score และไฮไลต์บรรทัดเหตุการณ์ที่น่าสงสัย

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 2 Problem

*(ผู้รับผิดชอบเขียนบทนี้: ธนกร จำนงประโคน 1660701168)*

## 2.1 นิยามโจทย์ (Problem Formulation: Input / Output)

โครงงานนี้นิยามปัญหาเป็น **การจำแนกประเภทแบบสองกลุ่มระดับลำดับเหตุการณ์ (Session-Level Binary Classification)** ควบคู่กับการระบุเหตุการณ์ต้นตอ:

- **Input (ข้อมูลนำเข้า):** ลำดับรหัสเหตุการณ์ของหนึ่ง Session หรือหนึ่งหน้าต่างเวลา $S = (e_1, e_2, \dots, e_L)$ โดย $e_t \in \mathcal{V}$ เป็นรหัส Event Template (`E1..En`) ที่แปลงมาจากข้อความ Log ดิบด้วย Drain3
  - สำหรับ **HDFS:** หนึ่งหน่วยคือ 1 Block Session ที่จัดกลุ่มจาก `block_id` (ความยาว $L$ แปรผันตั้งแต่ 2 ถึง 310 เหตุการณ์)
  - สำหรับ **BGL:** หนึ่งหน่วยคือ 1 หน้าต่างเวลาคงที่ (Fixed Window) จำนวน $L = 20$ บรรทัดติดกัน
- **Output (ผลลัพธ์):**
  1. คะแนนความผิดปกติ (Anomaly Score) และผลการตัดสินระดับ Session: $\hat{y} \in \{0 \text{ (Normal)}, 1 \text{ (Anomaly)}\}$
  2. คำอธิบายระดับบรรทัด (Event-Level Explanation): ค่า `Attention Lift` ของแต่ละเหตุการณ์ $e_t$ (จาก Transformer) และความน่าจะเป็นรายก้าว $P(e_t \mid e_{t-w \dots t-1})$ พร้อม Top-3 เหตุการณ์ที่คาดว่าจะเกิดแทน (จาก DeepLog)

## 2.2 ข้อมูลที่ใช้ แหล่งที่มา และการแบ่งชุดข้อมูล

โครงงานใช้ชุดข้อมูลสาธารณะมาตรฐานจากคลังข้อมูล **Loghub** (Zhu et al., 2023; Zenodo Record 8196385) จำนวน 2 ชุด ดังสรุปในตารางที่ 2.1

| คุณสมบัติ | ชุดข้อมูลหลัก: HDFS_v1 | ชุดข้อมูลเสริมข้ามระบบ: BGL |
|---|---|---|
| **แหล่งที่มา** | Hadoop Distributed File System (Loghub / Zenodo) | BlueGene/L Supercomputer, LLNL (Loghub / Zenodo) |
| **ขนาดและจำนวนบรรทัด** | 11,175,629 บรรทัด (~1.47 GiB, ครอบคลุม 38.7 ชม.) | 4,747,963 บรรทัด (~709 MiB, ครอบคลุม 214.7 วัน) |
| **หน่วยการจัดกลุ่ม** | Block Session ตาม `block_id` → **575,061 sessions** | Fixed Window ละ 20 บรรทัด → **237,398 windows** |
| **สัดส่วน Anomaly รวม** | 16,838 sessions (**2.93%**) · Normal 558,223 (**97.07%**) | 20,261 windows (**8.53%**) · Normal 217,137 (**91.47%**) |
| **จำนวน Drain3 Templates** | **45 templates** (`E1..E45`, ตรง Loghub 100.00%) | **400 templates** (สกัดเฉพาะ `Content` กัน Label รั่ว) |
| **วิธีแบ่ง Train / Val / Test** | **Stratified Split (70 / 15 / 15)** (`SEED = 42`) | **Chronological Split (70 / 15 / 15)** เรียงตามเวลาจริง |
| **จำนวนข้อมูลแต่ละชุด** | Train 402,542 (2.93%) · Val 86,259 (2.93%) · Test 86,260 (2.93%) | Train 166,178 (9.00%) · Val 35,610 (6.48%) · Test 35,610 (8.44%) |

![สัดส่วนความไม่สมดุลของคลาส Normal (97.07%) เทียบกับ Anomaly (2.93%) ในชุดข้อมูล HDFS](../results/figures/02_label_distribution.png){ width=76% }

![การกระจายตัวของความยาว Session ระหว่าง Normal (เฉลี่ย 22.0 บรรทัด) และ Anomaly (เฉลี่ย 19.2 บรรทัด) ใน HDFS](../results/figures/04_session_length_normal_vs_anomaly.png){ width=84% }

**เหตุผลของการเลือกวิธีแบ่งข้อมูลต่างกันระหว่าง 2 ชุด:** บน HDFS แต่ละ `block_id` เป็นงานจัดการไฟล์ที่เป็นอิสระต่อกัน การทำ Stratified Split จึงช่วยรักษาสัดส่วน Anomaly 2.93% ให้เท่ากันทุกชุด ส่วนบน BGL ข้อความ Log ไหลต่อเนื่องยาวนานถึง 7 เดือน หากสุ่มแบ่งข้อมูล (Random Split) หน้าต่างเวลาติดกันของเหตุการณ์ขัดข้องครั้งเดียวกันจะหลุดไปอยู่ทั้ง Train และ Test (Temporal Leakage) จึงต้องแบ่งแบบ **Chronological Split** เพื่อจำลองการใช้งานจริงที่แบบจำลองต้องทำนายเหตุการณ์ในอนาคต

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 3 Solution & Method

*(ผู้รับผิดชอบเขียนบทนี้: ศิวกร สุภาวงค์ 1660700251)*

## 3.1 แนวทางแก้ปัญหาและเหตุผล

เพื่อแก้จุดอ่อนของการเขียนกฎ Regex และข้อจำกัดของแบบจำลองนับความถี่ที่ไม่เข้าใจลำดับเหตุการณ์ โครงงานจึงออกแบบโซลูชันแบบ **สองแนวทางผสานกัน (Dual-Paradigm Hybrid Solution)**:

1. **แปลงข้อความดิบเป็นเหตุการณ์มาตรฐานด้วย Drain3:** ใช้ต้นไม้ความลึกคงที่ (Fixed-Depth Parse Tree) ร่วมกับ Regex Masking แปลง Log หลายล้านบรรทัดด้วยความเร็ว $O(1)$ ต่อบรรทัด โดยไม่เกิดปัญหาคำศัพท์ระเบิดจาก IP หรือเลขหน่วยความจำ
2. **ผสาน Supervised Sequence Classification กับ Normal-Only Behavioral Detection:**
   - **Transformer Encoder** ทำหน้าที่ด่านหลักความแม่นยำสูง (เหมือน Signature-based IDS อัจฉริยะ) ที่เข้าใจบริบททั้ง Session พร้อมชี้บรรทัดต้นตอด้วย `[CLS]` Attention
   - **DeepLog (Next-Event Prediction)** ทำหน้าที่ด่านเสริมโดยฝึกจาก **Log ปกติเพียงอย่างเดียว** (เหมือน Anomaly-based IDS) เพื่อดักจับรูปแบบที่ไม่เคยมีฉลากการโจมตี (Zero-day) และจับ Session ที่ตายกลางคันผ่านโทเคน `<EOS>`
3. **รวมศูนย์เป็นเว็บแอป SOC (`Streamlit`) แบบแยกส่วน:** แยกโค้ดหลังบ้านไว้ในแพ็กเกจ `src/` อิสระจากหน้าเว็บ `app/app.py` เพื่อใช้งานได้จริงและพร้อมต่อยอดเชื่อมต่อ API กับระบบ SIEM ในอนาคต

## 3.2 ขั้นตอนการเตรียมข้อมูล (Data Preprocessing)

- **ชุดข้อมูล HDFS (`02_log_parsing.ipynb`):** สกัดส่วน `Content` ด้วย Regex ตัด Date/Time/PID/Component ออก แล้วปกปิดตัวแปรด้วยกฎ Masking 3 ข้อ (`blk_-?\d+` → `<BLK>`, IP/Port → `<IP>`, ตัวเลข → `<NUM>`) ก่อนเข้า `Drain3 TemplateMiner` บันทึกสถานะไว้ที่ `checkpoints/drain3_hdfs.bin` เพื่อใช้ซ้ำแบบ Read-Only ในเว็บแอป จากนั้นจัดกลุ่ม Event ID ตาม `block_id` และตรวจสอบความยาวเทียบกับ `Event_traces.csv` ของ Loghub ได้ความตรงกัน **100.00%**
- **ชุดข้อมูล BGL (`06_comparison.ipynb` Part B):** เพื่อป้องกัน **Label Leakage** โครงงานตัดคอลัมน์ที่ 1 (ป้ายเฉลย `-` vs รหัส alert) และคอลัมน์ระดับความรุนแรง (`INFO`, `FATAL`, `ERROR`) ทิ้งทั้งหมด ส่งเข้า Drain3 **เฉพาะข้อความเนื้อหา (`Content`)** (จับคู่ครบ 4,747,963 บรรทัด หลุด 0 บรรทัด) พร้อมกฎ Masking สำหรับซูเปอร์คอมพิวเตอร์ (`<NODE>`, `<HEX>`, `<IP>`, `<NUM>`) ได้ 400 templates แล้วตัดหน้าต่างคงที่ 20 บรรทัด (มีบรรทัด alert ≥ 1 → Label = 1)
- **การสร้างพจนานุกรมคำศัพท์ (Vocabulary Construction):** สร้างพจนานุกรมจากชุด **Train เท่านั้น** (`<PAD>=0`, `<UNK>=1` และ `<CLS>=2` หรือ `<EOS>=2`) เหตุการณ์ที่ไม่เคยพบในชุด Train จะถูกแปลงเป็น `<UNK>` โดยอัตโนมัติ

## 3.3 การฝึกสอนแบบจำลอง (Training Setup & Hyperparameters)

ทุกการทดลองกำหนด `SEED = 42` และคัดเลือก Checkpoint จาก epoch ที่ได้ Validation Loss ต่ำสุด พร้อมจูนจุดตัดเกณฑ์ (Threshold) บนชุด Validation เท่านั้น รายละเอียดสรุปในตารางที่ 3.1

| แบบจำลอง | Loss Function | Optimizer & LR | Batch Size / Epochs | การจัดการ Imbalance / การเลือก Threshold |
|---|---|---|---|---|
| **Logistic Regression** | Logistic Loss (L2) | `lbfgs`, `max_iter=1000` | Full sparse matrix | `class_weight='balanced'` (HDFS th=0.50; BGL Val th=0.960) |
| **Isolation Forest** | Path-length isolation | 100 trees, `n_jobs=-1` | Full sparse matrix | `contamination` = อัตรา Anomaly ของ Train (0.0293 / 0.0900) |
| **Supervised LSTM** | `BCEWithLogitsLoss` | Adam (`lr=1e-3`) | Batch 256 / 10 ep (HDFS), 6 ep (BGL) | `pos_weight=33.15` (HDFS) / `10.11` (BGL); เลือก Max Val F1 (0.950 / 0.805) |
| **DeepLog (+EOS, $\tau$)** | `CrossEntropyLoss` | Adam (`lr=1e-3`) | Batch 512 (HDFS) / 1024 (BGL), 5 ep | ฝึก Normal เท่านั้น; จูน $\tau$ บน Val (`1.88e-4` HDFS, `8.97e-8` BGL) |
| **Transformer Encoder** | `BCEWithLogitsLoss` | AdamW (`lr=1e-3`, `wd=1e-2`), Grad Clip 1.0 | Batch 256 / 5 ep (HDFS, best ep 4), 6 ep (BGL, best ep 4) | `pos_weight=33.15` / `10.11`; เลือก **Validation Plateau Center** (0.728 / 0.733) |

**การออกแบบกฎ Validation Plateau Center (สำหรับ Transformer):** แทนการเลือกจุดสูงสุดเดี่ยวที่ขอบกริด (`0.99` ซึ่งเสี่ยงปล่อย Anomaly ที่คะแนนต่ำกว่า 0.99 หลุดรอด) โครงงานหาช่วง Threshold ต่อเนื่องที่กว้างที่สุดซึ่งให้ Validation F1 อยู่ภายในระยะ 0.01 จากค่าสูงสุด (บน HDFS คือช่วง `0.465–0.990`) แล้วเลือกจุดกึ่งกลาง (`0.728`) เพื่อสร้างระยะปลอดภัย (Margin) และคงค่า Recall สูงสุดตามหลัก SOC

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 4 Model Architecture

*(ผู้รับผิดชอบเขียนบทนี้: ศิวกร สุภาวงค์ 1660700251 — ส่วนเน้นพิเศษที่ 1)*

โครงงานพัฒนาสถาปัตยกรรมโครงข่ายประสาทเทียมเชิงลึกหลัก 3 รูปแบบในโมดูล `src/models/networks.py` เพื่อให้สอดคล้องกับโจทย์ที่ต่างกันทั้งด้านความแม่นยำ ความสามารถในการอธิบายผล และการตรวจจับแบบไม่ใช้ฉลากการโจมตี

## 4.1 สถาปัตยกรรมหลัก: Transformer Encoder (`TransformerClassifier`)

รูปที่ 4.1 แสดงแผนผังโครงสร้างและมิติของ Tensor ในแบบจำลอง `TransformerClassifier` ซึ่งมีจำนวนพารามิเตอร์ที่ฝึกสอนได้ทั้งหมด **70,081 พารามิเตอร์** (สำหรับ HDFS Vocab = 48)

![แผนผังสถาปัตยกรรม Transformer Encoder ของระบบ LogSentinel พร้อมมิติข้อมูลและจำนวนพารามิเตอร์แต่ละชั้น (รวม 70,081 พารามิเตอร์)](../docs/figures/arch_01_transformer_encoder.png){ width=96% }

### หน้าที่ของแต่ละส่วนประกอบใน Transformer Encoder
1. **Input Tokenization + `<CLS>` Token:** เติมโทเคนพิเศษ `<CLS>` (`id = 2`) ไว้ตำแหน่งแรกสุดของทุก Session (`[<CLS>, E1, ..., E_L]`, จำกัดความยาวสูงสุด `max_len = 64` บน HDFS ซึ่งครอบคลุม 99.99% ของ Session และ `20` บน BGL) โทเคน `<CLS>` ทำหน้าที่เป็นตัวแทนสรุปบริบททั้ง Session (เปรียบเหมือนหัวหน้ากะ SOC ที่อ่านบันทึกทุกบรรทัดก่อนออกคำตัดสิน)
2. **Event Embedding Layer (`nn.Embedding(48, 64)`):** แปลงรหัส Event ID ให้เป็นเวกเตอร์ความหมายต่อเนื่องขนาด `d_model = 64` คูณด้วย $\sqrt{d_{\text{model}}} = 8$ และตรึง `<PAD>` (`padding_idx = 0`) เป็นเวกเตอร์ศูนย์
3. **Sinusoidal Positional Encoding:** บวกสัญญาณคลื่นไซน์และโคไซน์แบบคงที่ (0 พารามิเตอร์ฝึกสอน) เข้ากับ Embedding เพื่อให้โมเดลรับรู้ลำดับก่อน-หลังของเหตุการณ์แม้ประมวลผลแบบขนานทั้งหมดพร้อมกัน
4. **Transformer Encoder Block (ซ้อนกัน 2 ชั้น):** แต่ละชั้นประกอบด้วย
   - **Multi-Head Self-Attention (4 Heads, $d_k = 16$ ต่อหัว):** เปิดให้ทุก Event แลกเปลี่ยนข้อมูลกับทุก Event อื่นใน Session โดยใช้ `key_padding_mask` ปิดกั้นไม่ให้มอง `<PAD>` พร้อมคืนค่าเมทริกซ์ Attention `(B, 4, L+1, L+1)` สำหรับสร้างคำอธิบาย
   - **Residual Connection + LayerNorm (2 จุดต่อชั้น):** ป้องกัน Gradient สูญหายและทำให้การฝึกเสถียร
   - **Position-wise Feed-Forward Network (`64 -> 128 -> 64` + GELU + Dropout 0.1):** แปลงคุณลักษณะเชิงไม่เชิงเส้นในแต่ละตำแหน่ง
5. **`[CLS]` Classification Head (`Linear(64, 1)`):** ดึงเวกเตอร์ผลลัพธ์เฉพาะตำแหน่งที่ 0 (`x[:, 0]`) ผ่านชั้นเชิงเส้นและ Sigmoid เพื่อคืนความน่าจะเป็น `P(Anomaly)`

### ตารางแจกแจงจำนวนพารามิเตอร์ของ Transformer Encoder (HDFS, V = 48)

| ส่วนประกอบ (Layer) | มิติขาเข้า -> ขาออก | สูตรคำนวณพารามิเตอร์ | จำนวนพารามิเตอร์ |
|---|---|---|---:|
| `Event Embedding` | `(B, L+1)` -> `(B, L+1, 64)` | `48 x 64` | 3,072 |
| `Sinusoidal Positional Encoding` | `(B, L+1, 64)` -> `(B, L+1, 64)` | Fixed buffer (non-trainable) | 0 |
| `EncoderBlock` (ต่อ 1 ชั้น): `MultiheadAttention` | `d=64, 4 heads` | `Q,K,V (3x64x64+192) + Out (64x64+64)` | 16,640 |
| `EncoderBlock` (ต่อ 1 ชั้น): `Feed-Forward (FFN)` | `64 -> 128 -> 64` | `(64x128+128) + (128x64+64)` | 16,576 |
| `EncoderBlock` (ต่อ 1 ชั้น): `2 x LayerNorm` | `d=64` | `2 x (64 + 64)` | 256 |
| **รวม 2 Encoder Blocks (`2 x 33,472`)** | **2 Layers** | **`2 x (16,640 + 16,576 + 256)`** | **66,944** |
| `Classifier Head (Linear)` | `64 -> 1` | `64 x 1 + 1` | 65 |
| **รวมทั้งหมด (`TransformerClassifier`)** | | | **70,081** |

## 4.2 สถาปัตยกรรมเชิงลำดับ RNN: Supervised LSTM และ Pure DeepLog

รูปที่ 4.2 แสดงโครงสร้างเปรียบเทียบระหว่าง `SessionLSTM`, `DeepLogLSTM` และการเชื่อมต่อเข้าสู่ระบบคัดกรอง **Hybrid 2-Tier SOC**

![แผนผังเปรียบเทียบสถาปัตยกรรม Supervised Session LSTM (59,937 พารามิเตอร์), Pure DeepLog Next-Event LSTM (63,024 พารามิเตอร์) และการผสานเป็น Hybrid 2-Tier SOC](../docs/figures/arch_02_lstm_vs_deeplog_hybrid.png){ width=96% }

### ตารางเปรียบเทียบโครงสร้างและจำนวนพารามิเตอร์ของ 3 สถาปัตยกรรม Deep Learning (HDFS)

| สถาปัตยกรรม | Embedding | Core Layers | Output Head | จำนวนพารามิเตอร์รวม |
|---|---|---|---|---:|
| **Supervised Session LSTM** (`SessionLSTM`) | `Embedding(47, 32)` (1,504) | 2-Layer LSTM `h=64` + `pack_padded_sequence` (25,088 + 33,280) | `Linear(64 -> 1)` (65) | **59,937** |
| **Pure DeepLog** (`DeepLogLSTM`, `+EOS`) | `Embedding(48, 32)` (1,536) | 2-Layer LSTM `h=64`, sliding window $w=10$ (58,368) | `Linear(64 -> 48)` (3,120) | **63,024** |
| **Transformer Encoder** (`TransformerClassifier`) | `Embedding(48, 64)` (3,072) | 2 Encoder Blocks × 4 Heads, `ff_dim=128` (66,944) | `Linear(64 -> 1)` จาก `[CLS]` (65) | **70,081** |

- **หน้าที่ของ LSTM Gates ใน `SessionLSTM` และ `DeepLogLSTM`:** กลไก Forget Gate, Input Gate และ Output Gate ช่วยควบคุมการจดจำและลืมสถานะในหน่วยความจำ ($c_t, h_t$) ตลอดลำดับ Log โดย `SessionLSTM` ใช้ `pack_padded_sequence` เพื่อข้าม `<PAD>` แล้วดึงสถานะสุดท้าย $h_T$ ไปจำแนกทั้ง Session ส่วน `DeepLogLSTM` ใช้ `Linear(64 -> Vocab)` + Softmax ทำนายความน่าจะเป็นของเหตุการณ์ถัดไป $P(e_t \mid e_{t-10 \dots t-1})$ และแปลงเป็นคะแนนความผิดปกติระดับ Session ด้วย $-\ln(\min_t P(e_t) + 10^{-12})$

## 4.3 เหตุผลที่เลือกสถาปัตยกรรมเหล่านี้

1. **เหตุผลที่เลือก Transformer Encoder เป็นแบบจำลองหลัก:** (ก) กลไก Self-Attention เชื่อมโยงเหตุการณ์ต้นและท้าย Session ได้โดยตรงใน 1 ก้าวโดยไม่เสื่อมสภาพตามระยะทางเหมือน RNN (ข) ประมวลผลทุกตำแหน่งแบบขนานได้รวดเร็วด้วยพารามิเตอร์ขนาดกะทัดรัดเพียง 70k (ทำงานบน CPU ได้ < 0.1 วินาทีต่อ 1,000 sessions) และ (ค) ค่าน้ำหนัก Attention ของ `<CLS>` มอบ **Explainability ระดับบรรทัด** ที่จำเป็นอย่างยิ่งสำหรับนักวิเคราะห์ SOC
2. **เหตุผลที่เลือก DeepLog เป็นแบบจำลองเสริม (และผสานเป็น Hybrid 2-Tier):** ในโลกความเป็นจริงขององค์กร ระบบใหม่จำนวนมากไม่มีฉลากการโจมตี (`Anomaly = 1`) ให้ฝึกสอน สถาปัตยกรรม Next-Event LSTM ของ DeepLog ที่เรียนรู้เฉพาะพฤติกรรมปกติจึงช่วยอุดช่องโหว่ในการดักจับเหตุการณ์ที่ไม่เคยเห็นมาก่อน (`<UNK>` / Zero-day) และ Session ที่จบก่อนกำหนด (`<EOS>`)
3. **เหตุผลที่มี Supervised LSTM:** ใช้เป็นตัวแทนสถาปัตยกรรม RNN แบบมีผู้สอนเพื่อเปรียบเทียบให้เห็นชัดเจนถึงข้อได้เปรียบของ Self-Attention เหนือ Recurrent State ทั้งด้านการลด False Alarm และความสามารถในการอธิบายผล

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 5 Result

*(ผู้รับผิดชอบเขียนบทนี้: นิธิสิทธิ์ เสนาหาญ 1660701317)*

## 5.1 กราฟ Loss ระหว่างการฝึกสอน (Training & Validation Curves)

แบบจำลอง Deep Learning ทั้ง 3 รูปแบบลู่เข้าอย่างรวดเร็วและเสถียรโดยไม่เกิดอาการ Overfitting รุนแรง ดังแสดงในรูปที่ 5.1–5.3

- **Transformer Encoder (รูปที่ 5.1):** Weighted BCE Loss ของ Train ลดจาก `0.055` เหลือ `0.010` ภายใน 5 epochs โดยได้ Validation Loss ต่ำสุดที่ **Epoch 4** (ซึ่งถูกโหลดกลับมาเป็นโมเดลสุดท้าย)
- **Supervised Session LSTM (รูปที่ 5.2):** Weighted BCE Loss ลดลงอย่างรวดเร็วตั้งแต่ Epoch 1 และคงที่ต่ำกว่า `0.01` ตลอดช่วง Epoch 2–10
- **DeepLog Next-Event (`+EOS`, รูปที่ 5.3):** Next-Event Cross-Entropy Loss บน Normal sessions ทั้ง 390,755 sessions ลดลงต่อเนื่องจาก `0.266` เหลือ `0.238` พร้อมกราฟการจูนค่า Probability Threshold $\tau = 1.88 \times 10^{-4}$ บนชุด Validation (รูปที่ 5.4) ที่ให้คะแนนสูงกว่าวิธี Top-$k$ ต้นฉบับอย่างชัดเจน

![กราฟ Training และ Validation Weighted BCE Loss ของ Transformer Encoder บน HDFS (ดีที่สุดที่ Epoch 4)](../results/figures/09_transformer_training_loss.png){ width=80% }

![กราฟ Training และ Validation Weighted BCE Loss ของ Supervised Session LSTM บน HDFS](../results/figures/05_lstm_training_loss.png){ width=80% }

![กราฟ Next-Event Cross-Entropy Training Loss ของ DeepLog (+EOS) บน Normal Sessions ทั้งหมด 390,755 sessions](../results/figures/07_deeplog_training_loss_eos_prob.png){ width=78% }

![การจูนเกณฑ์ Probability Threshold (tau) บนชุด Validation ของ DeepLog (+EOS) เทียบกับจุดดีที่สุดของ Top-k](../results/figures/08_deeplog_val_tau_tuning_eos_prob.png){ width=78% }

## 5.2 ตารางผลลัพธ์หลักและ Confusion Matrix

ตารางที่ 5.1 แสดงผลลัพธ์ของทั้ง 5 แบบจำลองบนชุดทดสอบ HDFS (`86,260` sessions) และรูปที่ 5.5–5.6 แสดง Confusion Matrix ของสองแบบจำลองหลักในระบบ Hybrid (Transformer และ DeepLog)

| แบบจำลอง | F1-Score | Precision | Recall | PR-AUC | TN / FP / FN / TP | เวลา (ms/1k) |
|----------------------|------:|-------:|------:|------:|------------------------:|----:|
| **Transformer Encoder** | **99.04%** | **98.13%** | 99.96% | **99.97%** | 83,686 / **48** / 1 / 2,525 | 98 |
| **Supervised LSTM** | 98.71% | 97.64% | 99.80% | 99.96% | 83,673 / 61 / 5 / 2,521 | 32 |
| **Logistic Regression** | 98.02% | 96.12% | **100.00%** | 97.69% | 83,632 / 102 / **0** / 2,526 | **7** |
| **DeepLog (+EOS, tau)** | 92.78% | 95.94% | 89.83% | 98.42% | 83,638 / 96 / 257 / 2,269 | 175 |
| **Isolation Forest** | 63.69% | 64.74% | 62.67% | 73.36% | 82,872 / 862 / 943 / 1,583 | 9 |

![Confusion Matrix ของ Transformer Encoder บน HDFS Test Set (หลุดรอดเพียง 1 เคส, แจ้งเตือนผิด 48 เคส)](../results/figures/10_transformer_confusion_matrix.png){ width=52% }

![Confusion Matrix ของ DeepLog ฉบับปรับปรุง (+EOS + Probability Threshold) บน HDFS Test Set](../results/figures/08_confusion_matrix_deeplog_eos_prob.png){ width=56% }

สำหรับชุดข้อมูลข้ามระบบ **BGL** (Chronological 70/15/15) ช่วง **Validation** (ระบบนิ่ง, unseen tokens 3.02%) **Transformer ทำ F1 ได้สูงถึง 98.07%** (LSTM 79.71%, DeepLog 75.08%) ขณะที่ช่วง **Test** ท้ายปี (พบ unseen tokens พุ่งเป็น 61.06%) ได้ผลดังตารางที่ 5.2

| แบบจำลอง (BGL) | Val F1 | Test F1 | Prec. | Recall | PR-AUC | FN / FP |
|----------------------|------:|-------:|------:|------:|------:|----------:|
| **Transformer Encoder** | **98.07%** | **35.14%** | 96.27% | 21.49% | **33.34%** | 2,360 / 25 |
| **Logistic Regression** | — | 34.67% | **97.39%** | 21.09% | 31.37% | 2,372 / **17** |
| **Supervised LSTM** | 79.71% | 22.74% | 12.86% | **98.20%** | 18.78% | **54** / 20,009 |
| **DeepLog** (`no EOS`) | 75.08% | 21.84% | 12.32% | 96.37% | 12.20% | 109 / 20,621 |
| **Isolation Forest** | — | 2.14% | 2.18% | 2.10% | 7.24% | 2,943 / 2,824 |

## 5.3 ตัวอย่างผลลัพธ์จริงจากระบบและเว็บแอป Streamlit

ตัวอย่างคำอธิบายการแจ้งเตือนอัตโนมัติ (`alert_explanation`) ที่ระบบสร้างขึ้นสำหรับนักวิเคราะห์ SOC:

- **ตัวอย่างที่ 1 — HDFS Block Delete Error (`blk_6279226377833208445`):**
  - Verdict: `CRITICAL (Confirmed)` | Transformer `P = 1.000` (th = 0.728) | DeepLog Surprise = `12.4`
  - Top Attention Pointer: บรรทัด `#18 | Lift 7.4x | E33: Unexpected error trying to delete block <BLK>. BlockInfo not found in volumeMap.`
- **ตัวอย่างที่ 2 — HDFS Silent Early Termination (`blk_10161372395851679`, ยาวเพียง 2 บรรทัด `INFO` ไร้คำว่า Error):**
  - กฎ Regex ทั่วไปตรวจไม่พบเพราะไม่มีคำว่า `ERROR`/`Exception` แต่ในเว็บแอป Streamlit ทั้ง Transformer และ DeepLog (ผ่านสัญญาณ `<EOS>` ที่ $P < \tau$) แจ้งเตือนได้ทันทีพร้อมระบุ *"Session จบลงกลางคันก่อนครบขั้นตอนปกติ"*
- **ตัวอย่างที่ 3 — BGL Hardware Fault (`W202272`):**
  - Verdict: `HIGH` | Transformer `P = 1.000` (th = 0.733)
  - Top Attention Pointer: บรรทัด `#4 | Lift 16.8x | E22: machine check status register: <HEX>` และ `#9 | Lift 2.4x | E26: tlb error`
- **การทดสอบเว็บแอปอัตโนมัติ (`tests/test_app_backend.py`):** ผ่านครบ 3/3 (HDFS demo 7 sessions ได้ F1 = 100%, BGL demo 5 windows และ Headless Streamlit UI) ภายในเวลา **2.22 วินาที**

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 6 Evaluation

*(ผู้รับผิดชอบเขียนบทนี้: นิธิสิทธิ์ เสนาหาญ 1660701317 และ ภูวดล ผิวบางกูล 1660702067 — ส่วนเน้นพิเศษที่ 2)*

## 6.1 การเลือก Metric และเหตุผล (ทำไมไม่ใช้ Accuracy)

เนื่องจากชุดข้อมูล HDFS มีความไม่สมดุลสูงมาก (Normal 97.07% vs Anomaly 2.93%) หากแบบจำลองทำนายว่าทุก Session เป็น Normal จะได้ Accuracy สูงถึง **97.07%** แต่ตรวจจับภัยคุกคามได้ 0% (**Accuracy Paradox**) โครงงานจึงประเมินผลด้วยตัวชี้วัดที่สะท้อนความเสี่ยงของศูนย์ SOC โดยตรง ได้แก่

- **Recall (ความครบถ้วน):** สำคัญสูงสุดต่อความมั่นคง เพราะ False Negative (FN) 1 ครั้งหมายถึงเหตุผิดปกติหรือการบุกรุกหลุดรอดสายตา
- **Precision (ความแม่นยำของการเตือน):** สำคัญต่อประสิทธิภาพทีม เพราะ False Positive (FP) จำนวนมากนำไปสู่ภาวะ Alert Fatigue
- **F1-Score (ตัวชี้วัดหลัก):** ค่าเฉลี่ยฮาร์โมนิกที่ถ่วงสมดุลระหว่าง Precision และ Recall และเป็นมาตรฐานเปรียบเทียบกับงานวิจัย DeepLog/LogBERT
- **PR-AUC:** วัดคุณภาพการจัดอันดับคะแนนความผิดปกติในทุกจุดตัดเกณฑ์โดยไม่อิง Threshold เดียว

## 6.2 การเปรียบเทียบกับ Baseline และ DeepLog Ablation Study

รูปที่ 6.1 และ 6.2 เปรียบเทียบทุกแบบจำลองบน HDFS Test Set ในมุมมองเส้นโค้ง Precision–Recall และจำนวนความผิดพลาดจริงในห้อง SOC

![เส้นโค้ง Precision-Recall ของทั้ง 5 แบบจำลองบน HDFS Test Set (ซ้าย: เต็มกราฟ, ขวา: ขยายช่วง Recall 0.85–1.00)](../results/figures/14_comparison_pr_curves.png){ width=94% }

![การเปรียบเทียบจำนวนเหตุผิดปกติที่หลุดรอด (FN) และแจ้งเตือนผิดพลาด (FP) ในมุมมอง SOC บน HDFS Test Set](../results/figures/15_comparison_soc_errors.png){ width=94% }

- **เทียบ Deep Learning กับ Baseline (Logistic Regression & Isolation Forest):** แม้ Logistic Regression จะเป็น Baseline ที่แข็งแรงมากบน HDFS (F1 98.02%, 0 FN) แต่สร้าง False Alarm ถึง **102 เคส** ขณะที่ **Transformer Encoder** ลด False Alarm ลงมากกว่าครึ่งเหลือเพียง **48 เคส** (FN เพียง 1) และรักษา Precision สูงกว่าทุกโมเดลในช่วง Recall > 0.98 (รูปที่ 6.1 ขวา) พร้อมให้คำอธิบายรายบรรทัด ในกลุ่มไม่ใช้ฉลาก **DeepLog (92.78%)** ทิ้งห่าง **Isolation Forest (63.69%)** อย่างขาดลอย (+29.09% F1)
- **DeepLog Ablation Study (วิเคราะห์สาเหตุที่คะแนนพุ่งจาก 67.93% → 92.78%):** การเพิ่มข้อมูลฝึกสอนอย่างเดียวในวิธี Top-$k$ เดิมไม่ช่วยให้คะแนนดีขึ้น (`68.69%` → `67.93%`) แต่เมื่อแยกทดสอบทีละองค์ประกอบบนชุดควบคุม (25,000 sessions × 5 epochs บน CPU) พบว่า (1) เปลี่ยนจาก Top-$k$ เป็น Probability Threshold อย่างเดียวได้ **81.68%**, (2) เพิ่มโทเคน `<EOS>` อย่างเดียวได้ **83.87%**, (3) ใช้ทั้งคู่ร่วมกันได้ **91.34%** และเมื่อฝึกเต็ม 390,755 normal sessions บน A100 ได้ **92.78%** ยืนยันว่าการแก้กฎการตัดสิน 2 จุดคือปัจจัยชี้ขาด

## 6.3 การประเมินข้ามระบบบน BGL และผลกระทบของ Concept Drift

![เส้นโค้ง Precision-Recall ของทั้ง 5 แบบจำลองบนชุดทดสอบอนาคต BGL ภายใต้ภาวะ Concept Drift](../results/figures/16_comparison_bgl_pr_curves.png){ width=80% }

![การเปรียบเทียบ F1-Score และ PR-AUC ข้ามระบบระหว่าง HDFS (ระบบนิ่ง) และ BGL (อนาคตที่มี Concept Drift 61%)](../results/figures/17_comparison_hdfs_vs_bgl.png){ width=94% }

การแบ่งข้อมูลแบบเรียงตามเวลาจริงบน BGL เผยให้เห็นสองความจริงสำคัญ (รูปที่ 6.3–6.4):
1. **เมื่อระบบเสถียร (`Val`, unseen tokens 3.02%):** Pipeline เดิมทำ F1 ได้ถึง **98.07%** (Transformer) ยืนยันความสามารถข้ามระบบ
2. **เมื่อระบบอัปเดตเฟิร์มแวร์ (`Test`, unseen tokens พุ่งเป็น 61.06%):** โมเดลแยกพฤติกรรมออกเป็น 2 ขั้ว คือ **Transformer & LR** รักษา Precision ได้ **96.27%–97.39%** (แทบไม่แจ้งเตือนมั่วแม้เจอ Log เฟิร์มแวร์ใหม่) แต่พลาดความผิดปกติชนิดใหม่ (Recall ~21%) ส่วน **DeepLog & LSTM** ดักจับความผิดปกติใหม่ได้สูงถึง **96.37%–98.20%** แต่เกิด False Alarms ~20,000 ครั้งจากข้อความเฟิร์มแวร์ปกติชนิดใหม่

## 6.4 การวิเคราะห์ตัวอย่างที่ทายผิดอย่างละเอียด (Error Analysis)

การเจาะลึกเคสที่แบบจำลองตัดสินผิดพลาดช่วยให้เข้าใจจุดแข็งและจุดอ่อนเชิงลึกของระบบ ดังแสดงในรูปที่ 6.5–6.7

![Post-Incident Review: แผนที่ความร้อน `[CLS]` Attention ของ Transformer ใน 4 กรณีศึกษา (TP, FN, FP, TN) บน HDFS](../results/figures/11_transformer_attention_examples.png){ width=92% }

![ค่าเฉลี่ย Attention Lift แยกตามประเภทเหตุการณ์ระหว่าง Session ปกติ (สีน้ำเงิน) และผิดปกติ (สีแดง) บน HDFS](../results/figures/12_transformer_attention_by_event.png){ width=92% }

![ความเชี่ยวชาญแยกตาม 4 Attention Heads ของ Transformer ในชั้นสุดท้ายสำหรับเคส True Positive](../results/figures/13_transformer_attention_heads.png){ width=88% }

| กรณีความผิดพลาด | จำนวน / โมเดล | รายละเอียดตัวอย่างจริงและสาเหตุเชิงลึก | บทเรียนสำหรับ SOC |
|---|---|---|---|
| **False Negative (หลุดรอดเพียง 1 เคส)** | 1 / 2,526 (Transformer HDFS) | Session ยาว 43 เหตุการณ์ที่มีการโอนย้ายบล็อกซ้ำหลายรอบ โมเดลให้คะแนน **0.649** (เกือบถึงเกณฑ์ 0.728) โดยเพ่งเล็งที่ `E8: Starting thread to transfer block` (Lift 7.9x) และ `E7` | รูปแบบที่เกิดน้อยมากและไม่มี Error Event เด่นชัดจะมีคะแนนใกล้เส้นแบ่งเกณฑ์ หาก SOC ต้องการจับ 100% สามารถลด Threshold ลงเล็กน้อยได้ (แลกกับ FP เพิ่มขึ้นเล็กน้อย) |
| **False Positive (แจ้งเตือนผิด)** | 48 / 83,734 (Transformer HDFS) | ตัวอย่างคะแนน **1.000** มีเหตุการณ์ `E32: added to invalidSet` ซ้ำ 3 ครั้ง ตามด้วย `E35` (exception while serving) ซึ่งเป็นรูปแบบที่เหมือน Anomaly มากจนน่าสงสัยว่าเป็นความกำกวมของฉลาก (Label Noise) | การแสดง `[CLS]` Attention ช่วยให้ Analyst ตัดสินใจปิดเคสหรือยืนยันความเสี่ยงได้อย่างรวดเร็ว และจากรูปที่ 6.6 พบว่า `E34`/`E33` ปรากฏใน Normal บ้าง จึงต้องใช้ Attention เป็น **เบาะแส** ไม่ใช่ข้อพิสูจน์เด็ดขาด |
| **DeepLog False Negatives** | 257 / 2,526 (DeepLog HDFS) | เกิดใน Session ที่เหตุการณ์ผิดปกติแต่ละก้าวยังมีความน่าจะเป็นสูงกว่าเกณฑ์ $\tau = 1.88 \times 10^{-4}$ แต่ความผิดปกติอยู่ที่โครงสร้างภาพรวมทั้ง Session | DeepLog เก่งด้านจับ "ก้าวที่ผิดคาด" และ "การจบก่อนกำหนด" จึงควรใช้คู่กับ Transformer ที่มองภาพรวมทั้ง Session |
| **BGL Drift Errors (FN vs FP)** | 2,360 FN (Transformer) vs 20,621 FP (DeepLog) | ข้อความเฟิร์มแวร์ใหม่ `<UNK>` ปรากฏใน 63.47% ของ Normal windows (≈ 20,693 หน้าต่าง) และ 82.27% ของ Anomaly windows ทำให้ Transformer พลาดท่าพังใหม่ ขณะที่ DeepLog แจ้งเตือนหน้าต่างปกติที่มี `<UNK>` แทบทั้งหมด | พิสูจน์ว่าไม่มีโมเดลคงที่ตัวใดรอดจาก Concept Drift ได้ 100% ต้องใช้ **Hybrid 2-Tier** แยก Alert ความมั่นใจสูงออกจาก Drift Watch และทำ **Re-baselining** หลังอัปเดตระบบ |

## 6.5 ข้อจำกัดที่ค้นพบจากการประเมินผล

1. **การยึดติดกับพจนานุกรม Event ID เฉพาะระบบ:** โมเดลเรียนรู้ดัชนี `E1..En` ของแต่ละระบบ จึงนำไฟล์น้ำหนักข้ามไปยังระบบปฏิบัติการใหม่ (เช่น Linux หรือ Windows) โดยไม่ฝึกสอนใหม่ไม่ได้
2. **ความอ่อนไหวต่อ Concept Drift ระยะยาว:** การอัปเดตซอฟต์แวร์หรือเฟิร์มแวร์ที่สร้าง Log รูปแบบใหม่จำนวนมากจะลดความแม่นยำลงหากไม่ฝึกปรับฐานความรู้ใหม่ตามรอบ
3. **ข้อจำกัดการตีความ Attention:** น้ำหนัก Attention แสดงตำแหน่งที่โมเดลให้ความสนใจ แต่ไม่ได้ยืนยันเหตุและผลเชิงตรรกะโดยสมบูรณ์

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 7 Conclusion

*(ผู้รับผิดชอบเขียนบทนี้: ภูวดล ผิวบางกูล 1660702067)*

## 7.1 สรุปผลการดำเนินงาน

โครงงาน **LogSentinel** บรรลุวัตถุประสงค์ทุกข้ออย่างครบถ้วน โดยพัฒนาและเปรียบเทียบ 5 แบบจำลองบนชุดข้อมูล HDFS และ BGL พร้อมสร้างเว็บแอปต้นแบบสำหรับ SOC ที่ผ่านการทดสอบอัตโนมัติสมบูรณ์:

- **เป้าหมายหลัก (F1 >= 80% บน HDFS):** **Transformer Encoder** ทำได้สูงถึง **99.04% F1** (PR-AUC 99.97%, หลุดรอดเพียง 1 เคส, แจ้งเตือนผิดเพียง 48 เคส จาก 86,260 sessions) พร้อมชี้บรรทัดต้นตอด้วย `[CLS]` Attention
- **การตรวจจับแบบไม่ใช้ฉลากการโจมตี:** การปรับปรุง **DeepLog** ด้วย `<EOS>` และ Probability Threshold ยกระดับ F1 จาก 67.93% เป็น **92.78%**
- **การทดสอบข้ามระบบบน BGL:** ยืนยันว่า Pipeline ย้ายข้ามระบบได้จริงในช่วงเสถียร (**98.07% Val F1**) และชี้ให้เห็นความจำเป็นของ **Hybrid 2-Tier Triage + Periodic Re-baselining** เมื่อเกิด Concept Drift
- **เว็บแอปต้นแบบ (`app/app.py`):** ใช้งานได้จริงด้วย Streamlit รองรับทั้ง HDFS และ BGL, การอัปโหลด `.log`/`.csv`, การปรับ Threshold สด และหน้าต่างสืบสวนรายบรรทัด

## 7.2 แนวทางพัฒนาต่อในอนาคต (Future Work)

1. **การขยายสู่ระบบ Linux Syslog และ Windows Event Log ในองค์กรจริง (2 ระยะ):**
   - *ระยะที่ 1 (วันแรกที่ไม่มีฉลากการโจมตี):* เก็บ Log ภาวะปกติ 1–2 สัปดาห์ รัน Drain3 (หรือใช้ `EventID` ของ Windows โดยตรง) แล้วฝึก **DeepLog** เปิดเฝ้าระวังทันที
   - *ระยะที่ 2 (เมื่อสะสม Incident ที่มีเฉลย):* ฝึก **Transformer Encoder** เสริมเป็นด่านความแม่นยำสูง พร้อมทำ **Periodic Re-baselining** หลังรอบอัปเดตแพตช์ทุกครั้ง
2. **Semantic Log Embeddings (BERT / LLM):** เปลี่ยนจากการแทน Event ด้วยดัชนี `E1..En` เป็นเวกเตอร์ความหมายจากโมเดลภาษาที่อ่านข้อความแม่แบบโดยตรง (เช่น `failed`, `denied`, `panic`) เพื่อลดผลกระทบของ `<UNK>` และถ่ายทอดความรู้ข้ามระบบแบบ Zero-shot / Few-shot
3. **การเชื่อมต่อระดับ Production:** นำแพ็กเกจหลังบ้าน `src/` ที่แยกอิสระไว้แล้วไปครอบด้วย **FastAPI** และระบบสตรีมมิง (เช่น Kafka) เพื่อส่งแจ้งเตือนเข้าสู่ SIEM จริงขององค์กร (Wazuh, Elastic SIEM หรือ Splunk)

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# อ้างอิง (References)

1. Du, M., Li, F., Zheng, G., & Srikumar, V. (2017). DeepLog: Anomaly Detection and Diagnosis from System Logs through Deep Learning. *Proceedings of the 2017 ACM SIGSAC Conference on Computer and Communications Security (ACM CCS 2017)*, 1285–1298. https://doi.org/10.1145/3133956.3134015
2. Zhu, J., He, S., He, P., Liu, J., & Lyu, M. R. (2023). Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics. *IEEE International Symposium on Software Reliability Engineering (ISSRE 2023)*. https://arxiv.org/abs/2008.06448
3. Guo, H., Yuan, S., & Wu, X. (2021). LogBERT: Log Anomaly Detection via BERT. *International Joint Conference on Neural Networks (IJCNN 2021)*. https://arxiv.org/abs/2103.04475
4. He, P., Zhu, J., Zheng, Z., & Lyu, M. R. (2017). Drain: An Online Log Parsing Approach with Fixed Depth Tree. *IEEE International Conference on Web Services (ICWS 2017)*, 33–40.
5. Xu, W., Huang, L., Fox, A., Patterson, D., & Jordan, M. I. (2009). Detecting Large-Scale System Problems by Mining Console Logs. *Proceedings of the ACM SIGOPS 22nd Symposium on Operating Systems Principles (SOSP 2009)*, 117–132.
6. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention Is All You Need. *Advances in Neural Information Processing Systems (NeurIPS 2017)*, 30. https://arxiv.org/abs/1706.03762
7. Loghub Repository (GitHub). https://github.com/logpai/loghub
8. Loglizer — Machine Learning-based Log Analysis Toolkit (GitHub). https://github.com/logpai/loglizer
9. Drain3 — Streaming Log Template Miner (PyPI). https://pypi.org/project/drain3/

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# ภาคผนวก: Contribution และคู่มือการใช้งานระบบ

## ตารางหน้าที่ของสมาชิก (Contribution)

| ชื่อ-สกุล | รหัสนักศึกษา | บทที่รับผิดชอบเขียน | ส่วนที่นำเสนอในคลิป |
|--------------------|------------------|-------------------|-----------------------------------|
| ธนกร จำนงประโคน | 1660701168 | บทที่ 1, บทที่ 2 | Introduction / Guide, Problem |
| ศิวกร สุภาวงค์ | 1660700251 | บทที่ 3, บทที่ 4 | Solution, Method & Model Architecture (เน้นพิเศษ #1) |
| นิธิสิทธิ์ เสนาหาญ | 1660701317 | บทที่ 5, บทที่ 6 (ส่วน 6.1–6.3) | Result & Evaluation — Metrics, Baseline, BGL (เน้นพิเศษ #2) |
| ภูวดล ผิวบางกูล | 1660702067 | บทที่ 6 (ส่วน 6.4–6.5), บทที่ 7 | Error Analysis, Limitations, Live Demo & Conclusion |

## คู่มือการติดตั้งและเปิดใช้งานเว็บแอป LogSentinel

```bash
# 1. ติดตั้งไลบรารีที่จำเป็น
pip install -r requirements.txt

# 2. รันชุดทดสอบอัตโนมัติครบระบบ (HDFS, BGL และ Headless Streamlit UI)
python3 tests/test_app_backend.py

# 3. เปิดหน้าเว็บ SOC Dashboard ที่ http://localhost:8501
streamlit run app/app.py
```

- **โครงสร้างคลังโค้ด GitHub:** `app/` (Streamlit SOC Dashboard + `samples/*.log`), `src/data/log_parser.py` (Read-Only Drain3), `src/models/` (`networks.py`, `loaders.py`, `explainer.py`), `notebooks/01_eda.ipynb` → `06_comparison.ipynb`, `tests/test_app_backend.py`, `results/` (`metrics/*.json`, `comparison_*.csv`, `figures/01..17_*.png`) และ `docs/`
