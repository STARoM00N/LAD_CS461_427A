---
title: "LogSentinel: ระบบตรวจจับความผิดปกติใน System Log ด้วย Deep Learning สำหรับศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (SOC)"
subtitle: "รายงานโครงงานปลายภาค รายวิชา CS461 Deep Learning"
author:
  - "ธนกร จำนงประโคน (1660701168)"
  - "ศิวกร สุภาวงค์ (1660700251)"
  - "นิธิสิทธิ์ เสนาหาญ (1660701317)"
  - "ภูวดล ผิวบางกูล (1660702067)"
date: "ธันวาคม 2569"
---

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทคัดย่อ

ระบบคอมพิวเตอร์และโครงสร้างพื้นฐานสารสนเทศในองค์กรยุคใหม่สร้างข้อมูลบันทึกเหตุการณ์ (System Log) ในปริมาณมหาศาลหลายสิบล้านบรรทัดต่อวัน ทำให้นักวิเคราะห์ประจำศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (Security Operations Center: SOC) ไม่สามารถตรวจสอบด้วยตนเองได้อย่างทั่วถึง ขณะที่การตรวจจับด้วยกฎเกณฑ์แบบเดิม (Rule-based หรือ Regular Expression) มีข้อจำกัดในการรับมือกับความผิดปกติรูปแบบใหม่และมักก่อให้เกิดการแจ้งเตือนผิดพลาดจำนวนมากจนนำไปสู่ภาวะเหนื่อยล้าจากการแจ้งเตือน (Alert Fatigue)

โครงงานนี้จึงพัฒนาระบบ **LogSentinel** ซึ่งเป็นระบบตรวจจับและอธิบายความผิดปกติใน System Log ระดับ Session ด้วยเทคนิคการเรียนรู้เชิงลึก (Deep Learning) โดยเริ่มต้นจากการแปลงข้อความ Log ดิบให้เป็นรหัสเหตุการณ์มาตรฐาน (Event Template) ด้วยอัลกอริทึม **Drain3** ร่วมกับการปกปิดตัวแปรผันแปร (Regex Masking) จากนั้นพัฒนาและเปรียบเทียบแบบจำลองจำนวน 5 รูปแบบ ครอบคลุมทั้งแบบจำลองพื้นฐาน (Logistic Regression, Isolation Forest), แบบจำลองเชิงลำดับแบบมีผู้สอน (Supervised Session LSTM, Transformer Encoder) และแบบจำลองเชิงพฤติกรรมที่ฝึกสอนจากข้อมูลปกติเพียงอย่างเดียว (DeepLog Next-Event Prediction) พร้อมประยุกต์ใช้กลไก Self-Attention และความน่าจะเป็นของเหตุการณ์ถัดไปในการชี้เป้าบรรทัดต้นตอของความผิดปกติ

ผลการทดลองบนชุดข้อมูลหลัก **HDFS_v1** (11,175,629 บรรทัด จัดกลุ่มได้ 575,061 sessions โดยมีสัดส่วนความผิดปกติเพียง 2.93%) พบว่า **Transformer Encoder** ทำประสิทธิภาพสูงสุดด้วยค่า **F1-Score 99.04%**, Precision 98.13%, Recall 99.96% และ PR-AUC 99.97% (หลุดรอดเพียง 1 เคส และแจ้งเตือนผิด 48 เคส จากชุดทดสอบ 86,260 sessions) ซึ่งสูงกว่าเป้าหมายที่กำหนดไว้ (F1-Score ≥ 80%) อย่างมีนัยสำคัญ ขณะที่ **DeepLog** หลังการปรับปรุงด้วยโทเคนจบช่วงการทำงาน (`<EOS>`) และเกณฑ์ความน่าจะเป็น (Probability Threshold) สามารถยกระดับ F1-Score จาก 67.93% เป็น **92.78%** โดยไม่ต้องใช้ฉลากข้อมูลการโจมตีในการฝึกสอน นอกจากนี้ การทดสอบความสามารถในการปรับใช้ข้ามระบบบนชุดข้อมูล **BGL** (4,747,963 บรรทัด แบ่งตามลำดับเวลาจริง 70/15/15) พิสูจน์ว่าในช่วงที่ระบบมีเสถียรภาพ Transformer ทำค่า Validation F1 ได้สูงถึง **98.07%** แต่เมื่อเกิดปรากฏการณ์ **Concept Drift** จากการอัปเดตเฟิร์มแวร์ในช่วงท้าย (พบคำศัพท์ใหม่ 61.06%) โมเดลแบบมีผู้สอนและแบบเรียนรู้พฤติกรรมปกติแสดงจุดแข็งที่เกื้อหนุนกันชัดเจน (Transformer รักษา Precision ได้ 96.27% ขณะที่ DeepLog รักษา Recall ได้ 96.37%) โครงงานจึงบูรณาการทั้งสองแนวทางเข้าสู่เว็บแอปพลิเคชันต้นแบบด้วย **Streamlit** ในโหมด **Hybrid 2-Tier SOC** เพื่อรองรับการอัปโหลด Log จริง การคัดกรองแจ้งเตือน และการสืบสวนต้นตอเหตุการณ์ได้อย่างมีประสิทธิภาพ

**คำสำคัญ:** การตรวจจับความผิดปกติของล็อก, การเรียนรู้เชิงลึก, ศูนย์ปฏิบัติการความปลอดภัยไซเบอร์, Drain3, DeepLog, Transformer, ความสามารถในการอธิบายผล, Concept Drift

---

# Abstract

Modern enterprise computing infrastructures generate tens of millions of system log lines daily, overwhelming Security Operations Center (SOC) analysts who rely on manual inspection or static rule-based signatures. Traditional rule-based approaches struggle to detect novel failure patterns or zero-day behaviors and frequently induce severe alert fatigue due to high false-positive rates.

This project presents **LogSentinel**, an end-to-end Deep Learning log anomaly detection and explainability system designed for SOC triage. Raw unstructured logs are first converted into structured event templates using **Drain3** with domain-specific regex masking. Five models spanning three learning paradigms are implemented and systematically benchmarked: traditional baselines (Logistic Regression and Isolation Forest), supervised sequence classifiers (Supervised Session LSTM and Transformer Encoder), and a normal-only behavioral predictor (DeepLog Next-Event Prediction). Furthermore, event-level explainability is provided through last-layer `[CLS]` self-attention weights and per-step next-event probability diagnostics.

Evaluated on the primary **HDFS_v1** dataset (11,175,629 lines grouped into 575,061 sessions with 2.93% anomalies), the **Transformer Encoder** achieves the best overall performance with an **F1-Score of 99.04%**, Precision of 98.13%, Recall of 99.96%, and PR-AUC of 99.97% on 86,260 unseen test sessions (only 1 missed anomaly and 48 false alarms), far exceeding the 80% F1 target. Enhancing **DeepLog** with an End-of-Session (`<EOS>`) token and a continuous probability threshold elevates its label-free F1-Score from 67.93% to **92.78%**. Cross-system testing on the **BGL** supercomputer dataset (4,747,963 lines split chronologically into 237,398 fixed 20-line windows) confirms strong pipeline transferability during stable periods (Transformer Validation F1 = **98.07%**), while exposing real-world **Concept Drift** in the final chronological split (61.06% unseen tokens), where Transformer preserves 96.27% Precision and DeepLog preserves 96.37% Recall. Finally, both paradigms are unified into an interactive **Streamlit** SOC web prototype featuring **Hybrid 2-Tier Triage**, live log parsing, and highlighted suspicious log-line inspection.

**Keywords:** Log Anomaly Detection, Deep Learning, Security Operations Center (SOC), Drain3, DeepLog, Transformer Encoder, Explainability, Concept Drift

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 1 บทนำ

## 1.1 ที่มาและความสำคัญของปัญหา

ในปัจจุบัน ระบบสารสนเทศระดับองค์กร เช่น ระบบจัดเก็บข้อมูลแบบกระจาย (Distributed File Systems) เครื่องแม่ข่ายคลาวด์ และระบบคอมพิวเตอร์สมรรถนะสูง สร้างไฟล์บันทึกเหตุการณ์ (System Log) ในปริมาณมหาศาลตลอดเวลา ตัวอย่างเช่น ชุดข้อมูลมาตรฐาน HDFS เพียงระบบเดียวสามารถสร้างบันทึกเหตุการณ์ได้มากกว่า 11.17 ล้านบรรทัดภายในระยะเวลาเพียง 38.7 ชั่วโมง การเฝ้าระวังความผิดปกติและความปลอดภัยไซเบอร์ในระดับปฏิบัติการจึงเผชิญกับปัญหาคอขวดสำคัญ 3 ประการ ได้แก่

1. **ปริมาณข้อมูลเกินขีดความสามารถในการตรวจสอบด้วยมนุษย์:** นักวิเคราะห์ประจำศูนย์ปฏิบัติการความปลอดภัยไซเบอร์ (SOC) โดยเฉพาะระดับ Tier 1 ไม่สามารถไล่อ่านข้อความ Log ดิบจำนวนหลายล้านบรรทัดเพื่อค้นหาสัญญาณการขัดข้องหรือการบุกรุกได้ทันเวลา
2. **ความไม่สมดุลของข้อมูลอย่างรุนแรง (Severe Class Imbalance):** เหตุการณ์ผิดปกติมีสัดส่วนน้อยมากเมื่อเทียบกับปริมาณการทำงานปกติทั้งหมด (เช่น ประมาณ 2.93% ของจำนวน Session ใน HDFS) ทำให้ร่องรอยความผิดปกติถูกกลบอยู่ใต้ข้อความปกติจำนวนมหาศาล
3. **ข้อจำกัดของการตรวจจับด้วยกฎเกณฑ์ตายตัว (Rule-based / Regex):** ระบบแจ้งเตือนแบบดั้งเดิมจำเป็นต้องให้ผู้เชี่ยวชาญเขียนและปรับปรุงกฎเกณฑ์ด้วยมืออย่างต่อเนื่อง ทำให้ไม่สามารถตรวจจับความผิดปกติรูปแบบใหม่ที่ไม่เคยเขียนกฎรองรับ (Zero-day Behaviors) อีกทั้งยังก่อให้เกิดการแจ้งเตือนผิดพลาด (False Alarms) จำนวนมากจนเกิดภาวะเหนื่อยล้าจากการแจ้งเตือน (Alert Fatigue)

จากปัญหาดังกล่าว การนำเทคนิคการเรียนรู้เชิงลึก (Deep Learning) ที่สามารถเรียนรู้โครงสร้างและลำดับเหตุการณ์ใน System Log ได้โดยอัตโนมัติ พร้อมอธิบายจุดที่น่าสงสัยให้นักวิเคราะห์สืบสวนต่อได้ทันที จึงเป็นแนวทางสำคัญในการยกระดับประสิทธิภาพการเฝ้าระวังและลดระยะเวลาในการตรวจพบเหตุการณ์ผิดปกติ (Mean Time to Detect: MTTD)

## 1.2 วัตถุประสงค์ของโครงงาน

1. เพื่อพัฒนาและฝึกสอนแบบจำลอง Deep Learning สำหรับการตรวจจับความผิดปกติใน System Log แบบจำแนกสองกลุ่มระดับ Session (`Normal = 0`, `Anomaly = 1`) บนชุดข้อมูลมาตรฐาน HDFS ให้มีประสิทธิภาพระดับ **F1-Score ไม่ต่ำกว่า 80%**
2. เพื่อเปรียบเทียบประสิทธิภาพของแบบจำลอง Deep Learning ได้แก่ **LSTM** (ทั้งรูปแบบ Supervised Session Classifier และแนวทาง **DeepLog** Next-Event Prediction) และ **Transformer Encoder** เทียบกับแบบจำลองพื้นฐานทาง Machine Learning (**Logistic Regression** และ **Isolation Forest**) รวมถึงทดสอบความสามารถในการปรับใช้กระบวนการ (Pipeline) ข้ามระบบบนชุดข้อมูล **BGL**
3. เพื่อพัฒนาเว็บแอปพลิเคชันต้นแบบ (Web Prototype) ด้วย **Streamlit** ที่เปิดโอกาสให้นักวิเคราะห์ SOC อัปโหลดไฟล์ `.log` / `.csv` หรือวางข้อความ Log ดิบ เพื่อแสดงผลการทำนายระดับ Session พร้อมค่า Anomaly Score และไฮไลต์บรรทัดเหตุการณ์ที่น่าสงสัยได้อย่างชัดเจน

## 1.3 ขอบเขตของโครงงาน

- **ชุดข้อมูลที่ใช้ทดลอง:** ใช้ชุดข้อมูลสาธารณะจากคลังข้อมูลมาตรฐาน Loghub จำนวน 2 ชุด ได้แก่
  - **HDFS_v1 (ชุดข้อมูลหลัก):** ไฟล์ `HDFS.log` ฉบับเต็ม จำนวน 11,175,629 บรรทัด (ขนาด ~1.47 GiB) จัดกลุ่มเป็น Session ตาม `block_id`
  - **BGL (ชุดข้อมูลเสริมสำหรับทดสอบข้ามระบบ):** ไฟล์ `BGL.log` จากซูเปอร์คอมพิวเตอร์ BlueGene/L จำนวน 4,747,963 บรรทัด (ขนาด ~709 MiB) ครอบคลุมระยะเวลา 214.7 วัน
- **แบบจำลองและแนวทางการเรียนรู้:** ครอบคลุม 3 แนวทางหลัก ได้แก่ Supervised ML/DL (Logistic Regression, Supervised LSTM, Transformer Encoder), Normal-Only Behavioral Detection (DeepLog) และ Unsupervised ML (Isolation Forest)
- **เกณฑ์การประเมินผล:** ยึดเกณฑ์มาตรฐานสำหรับงาน SOC บนข้อมูลไม่สมดุล ได้แก่ **F1-Score (ตัวชี้วัดหลัก)**, **Precision**, **Recall**, **PR-AUC** และ **Confusion Matrix** (ไม่ใช้ Accuracy เพียงอย่างเดียว)
- **ต้นแบบเว็บแอปพลิเคชัน:** พัฒนาด้วย Streamlit โดยแยกส่วนประมวลผลและแบบจำลองไว้ในแพ็กเกจ `src/` เพื่อให้สามารถนำไปทดสอบและต่อยอดใช้งานจริงได้

## 1.4 ประโยชน์ที่คาดว่าจะได้รับ

1. ช่วยลดเวลาในการตรวจพบเหตุผิดปกติ (MTTD) และลดภาระการคัดกรอง Log ด้วยมือสำหรับนักวิเคราะห์ SOC Tier 1 และทีมผู้ดูแลระบบ (DevOps/SRE)
2. แสดงให้เห็นกลไกการทำงานร่วมกันระหว่างการตรวจจับเชิงลายเซ็นความแม่นยำสูง (Transformer) และการตรวจจับเชิงพฤติกรรมที่ไม่ต้องอาศัยฉลากการโจมตี (DeepLog) รวมถึงผลกระทบจริงของ Concept Drift ในระบบปฏิบัติการระยะยาว
3. มีระบบต้นแบบพร้อมตัวอธิบายผลระดับบรรทัด (Attention Lift และ Next-Event Surprise) ที่ช่วยเร่งกระบวนการสืบสวนหลังเหตุการณ์ (Incident Investigation)

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 2 ทฤษฎีและงานวิจัยที่เกี่ยวข้อง

## 2.1 การแปลงโครงสร้างบันทึกเหตุการณ์ (Log Parsing) ด้วย Drain3

ข้อความ System Log ที่ระบบผลิตออกมามักอยู่ในรูปแบบกึ่งโครงสร้าง (Semi-structured Text) ซึ่งประกอบด้วย 2 ส่วนคือ **ส่วนคงที่ (Event Template)** ที่อธิบายประเภทของการกระทำ และ **ส่วนแปรผัน (Dynamic Parameters)** เช่น หมายเลข IP, หมายเลข Block ID หรือค่าตำแหน่งหน่วยความจำ หากนำข้อความดิบเข้าสู่แบบจำลองโดยตรงจะเกิดปัญหาจำนวนคำศัพท์ขยายตัวมหาศาล (Vocabulary Explosion)

**Drain** (He et al., 2017) เป็นอัลกอริทึมแบบออนไลน์ (Online Log Parser) ที่ใช้โครงสร้างต้นไม้ความลึกคงที่ (Fixed-Depth Parse Tree) โดยจัดกลุ่มข้อความตามความยาวของจำนวนคำ (Token Length) และคำขึ้นต้น จากนั้นวัดความคล้ายคลึงของโทเคนเพื่อรวมข้อความรูปแบบเดียวกันเข้าสู่กลุ่มแม่แบบเดียว (Cluster) และแทนที่ส่วนแปรผันด้วยเครื่องหมาย `<*>` ไลบรารี **Drain3** พัฒนาต่อยอดให้รองรับการปกปิดข้อความด้วย Regular Expression ล่วงหน้า (`MaskingInstruction`) และการบันทึกสถานะต้นไม้ลงดิสก์ (`FilePersistence`) ทำให้ประมวลผลได้รวดเร็วในระดับ $O(1)$ ต่อบรรทัดและนำไปใช้ในระดับ Production ได้ทันที

## 2.2 ปัญหาความไม่สมดุลของข้อมูลและ Accuracy Paradox

ในบริบทด้านความปลอดภัยไซเบอร์ การทำงานปกติของระบบมีสัดส่วนสูงกว่าความผิดปกติมาก (เช่น 97.07% ต่อ 2.93% ใน HDFS) หากประเมินแบบจำลองด้วยค่า **Accuracy** เพียงอย่างเดียว แบบจำลองที่ทำนายว่า "ปกติ" ทุกครั้งจะยังได้ Accuracy สูงถึง 97.07% ทั้งที่ไม่สามารถตรวจจับเหตุผิดปกติได้เลยแม้แต่ครั้งเดียว ปรากฏการณ์นี้เรียกว่า **Accuracy Paradox** โครงงานนี้จึงประเมินผลด้วย 4 ตัวชี้วัดหลักที่สะท้อนงาน SOC โดยตรง:

- **Precision** $= \frac{TP}{TP + FP}$ : วัดความแม่นยำของการแจ้งเตือน (ลดภาวะ Alert Fatigue จาก False Positives)
- **Recall** $= \frac{TP}{TP + FN}$ : วัดความครบถ้วนในการจับเหตุผิดปกติจริง (ลดความเสี่ยงจากการปล่อยให้เหตุร้ายหลุดรอดจาก False Negatives)
- **F1-Score** $= \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$ : ค่าเฉลี่ยฮาร์โมนิกที่ถ่วงสมดุลระหว่าง Precision และ Recall
- **PR-AUC (Precision-Recall Area Under Curve):** วัดศักยภาพของคะแนนความผิดปกติในทุกจุดตัดเกณฑ์ (Threshold-independent) ซึ่งสะท้อนความสามารถบนข้อมูลไม่สมดุลได้ดีกว่า ROC-AUC

## 2.3 แบบจำลองพื้นฐานทาง Machine Learning และข้อจำกัดด้านลำดับเวลา

แนวทางดั้งเดิมในการวิเคราะห์ Log (เช่นในงานของ Xu et al., 2009 และชุดเครื่องมือ Loglizer) นิยมแปลงลำดับเหตุการณ์ในแต่ละ Session เป็น **Event Count Vector** ด้วย `CountVectorizer` (คล้าย Bag-of-Words) แล้วนำไปฝึกสอนด้วย:

- **Logistic Regression:** แบบจำลองจำแนกประเภทเชิงเส้นแบบมีผู้สอนที่สามารถถ่วงน้ำหนักคลาส (`class_weight='balanced'`) เพื่อชดเชยความไม่สมดุล
- **Isolation Forest:** แบบจำลองแบบไม่มีผู้สอน (Unsupervised) ที่อาศัยหลักการว่าข้อมูลผิดปกติจะถูกแบ่งแยกออกจากกลุ่มหลักได้ด้วยการสุ่มตัดแบ่งพื้นที่ (Random Partitioning) น้อยครั้งกว่าข้อมูลปกติ

อย่างไรก็ตาม วิธีการนับความถี่มีข้อจำกัดสำคัญเชิงความปลอดภัยคือ **ไม่รับรู้ลำดับก่อน-หลังของเหตุการณ์ (Order-agnostic)** ตัวอย่างเช่น เหตุการณ์ *"สอดบัตร → ใส่รหัสผ่าน → ถอนเงิน"* กับ *"สอดบัตร → ถอนเงิน → ใส่รหัสผ่าน"* มีเวกเตอร์จำนวนครั้งเหมือนกันทุกประการแต่ความหมายเชิงความปลอดภัยแตกต่างกันอย่างสิ้นเชิง

## 2.4 โครงข่ายประสาทเทียมเชิงลำดับ (LSTM) และสถาปัตยกรรม DeepLog

**Long Short-Term Memory (LSTM)** เป็นสถาปัตยกรรมกลุ่ม Recurrent Neural Network (RNN) ที่มีกลไกประตูควบคุมข้อมูล (Forget Gate, Input Gate และ Output Gate) ช่วยให้จดจำความสัมพันธ์ของเหตุการณ์ตามลำดับเวลาได้ยาวขึ้นโดยลดปัญหา Gradient สูญหาย (Vanishing Gradient) โครงงานนี้ศึกษาการประยุกต์ใช้ LSTM ใน 2 แนวทางที่ต่างกัน:

1. **Supervised Session-level LSTM:** รับลำดับเหตุการณ์ทั้ง Session ผ่านชั้น Embedding และ LSTM แล้วทำนายความน่าจะเป็นของความผิดปกติโดยตรง พร้อมใช้ Loss Function แบบถ่วงน้ำหนัก (`BCEWithLogitsLoss` พร้อมค่า `pos_weight`)
2. **DeepLog (Du et al., ACM CCS 2017):** ออกแบบมาเพื่อแก้ปัญหาที่ระบบ SOC จริงมักไม่มีฉลากการโจมตี โดยฝึกสอน LSTM ด้วย **ข้อมูลปกติเพียงอย่างเดียว (Normal-only)** ในลักษณะการทำนายเหตุการณ์ถัดไป (Next-Event Prediction) จากหน้าต่างย้อนหลัง $w$ เหตุการณ์ หากเหตุการณ์จริงที่เกิดขึ้นอยู่นอกกลุ่มตัวเลือกที่เป็นไปได้ (Top-$k$ หรือมีความน่าจะเป็นต่ำกว่าเกณฑ์ $\tau$) ระบบจะแจ้งเตือนความผิดปกติทันที ทำให้มีศักยภาพในการตรวจจับภัยคุกคามรูปแบบใหม่ที่ไม่เคยปรากฏในชุดฝึกสอนมาก่อน

## 2.5 Transformer Encoder และความสามารถในการอธิบายผล

**Transformer** (Vaswani et al., NeurIPS 2017) เปลี่ยนจากการอ่านลำดับทีละขั้นตอนแบบ RNN มาใช้กลไก **Multi-Head Self-Attention** ซึ่งช่วยให้ทุกตำแหน่งใน Session สามารถเชื่อมโยงและเปรียบเทียบบริบทกับทุกตำแหน่งอื่นได้พร้อมกันแบบขนาน โดยอาศัย **Positional Encoding** ในการระบุลำดับตำแหน่ง เมื่อเพิ่มโทเคนพิเศษ `<CLS>` ไว้ต้นลำดับ (แนวคิดเดียวกับ BERT และ LogBERT ของ Guo et al., 2021) ค่าน้ำหนัก Attention ที่ `<CLS>` มอบให้แต่ละเหตุการณ์ในชั้นสุดท้ายสามารถนำมาตีความเป็น **Attention Lift** เพื่อชี้เป้าให้นักวิเคราะห์ SOC ทราบว่าบรรทัดใดใน Log มีอิทธิพลต่อการตัดสินใจมากที่สุด

## 2.6 ปัญหา Concept Drift ในการเฝ้าระวังระบบระยะยาว

ในสภาพแวดล้อมปฏิบัติการจริง ซอฟต์แวร์ เฟิร์มแวร์ และรูปแบบงานที่รันบนระบบมีการเปลี่ยนแปลงตามกาลเวลา ส่งผลให้เกิดข้อความ Log รูปแบบใหม่ที่ไม่เคยปรากฏในชุดข้อมูลฝึกสอนในอดีต ปรากฏการณ์นี้เรียกว่า **Concept Drift** หากประเมินแบบจำลองด้วยการสุ่มแบ่งข้อมูล (Random Split) แบบจำลองอาจแอบเห็นรูปแบบจากอนาคตและให้ผลลัพธ์สูงเกินจริง การประเมินแบบเรียงตามลำดับเวลาจริง (Chronological Split) จึงมีความจำเป็นเพื่อสะท้อนความทนทานของแบบจำลองและวางกลยุทธ์การอัปเดตฐานความรู้ (Re-baselining) ในงาน SOC จริง

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 3 วิธีดำเนินงานและสถาปัตยกรรมระบบ

## 3.1 ภาพรวมกระบวนการทำงาน (End-to-End Pipeline)

กระบวนการทำงานของระบบ **LogSentinel** แบ่งออกเป็น 5 ขั้นตอนต่อเนื่อง โดยกำหนดค่าสุ่มเริ่มต้น `SEED = 42` ทุกขั้นตอนเพื่อความสามารถในการทำซ้ำ (Reproducibility):

1. **การสำรวจข้อมูล (EDA):** ตรวจสอบรูปแบบบรรทัด อัตราส่วนระดับ Log สัดส่วนความผิดปกติ และความยาวของ Session
2. **การแปลง Log และจัดกลุ่ม (Drain3 Parsing & Grouping):** ตัดส่วนหัวและปกปิดตัวแปรผันแปรก่อนแปลงเป็น Event ID (`E1..En`) จากนั้นจัดกลุ่มเป็นลำดับเหตุการณ์
3. **การแบ่งชุดข้อมูลอย่างยุติธรรม (Data Splitting):** แบ่งเป็น Train 70% / Validation 15% / Test 15% (Stratified สำหรับ HDFS และ Chronological สำหรับ BGL) โดยสร้างพจนานุกรมคำศัพท์และปรับจูนเกณฑ์ตัดสินจากชุด Train/Validation เท่านั้น (ไม่สัมผัสชุด Test ระหว่างพัฒนา)
4. **การฝึกสอนและเปรียบเทียบ 5 แบบจำลอง:** ครอบคลุม Baseline ML, Supervised DL และ Normal-only DL พร้อมบันทึกไฟล์น้ำหนักใน `checkpoints/` และผลวัดใน `results/metrics/`
5. **การอธิบายผลและเว็บแอปพลิเคชันต้นแบบ (SOC Prototype):** แยกโค้ดหลังบ้านไว้ในแพ็กเกจ `src/` เชื่อมต่อกับหน้าเว็บ `app/app.py` เพื่อใช้งานจริงในโหมด Hybrid 2-Tier

## 3.2 ชุดข้อมูลและการเตรียมข้อมูล

### 3.2.1 ชุดข้อมูลหลัก HDFS_v1

จากไฟล์ `HDFS.log` จำนวน 11,175,629 บรรทัด (ไม่พบบรรทัดที่แปลงไม่ได้เลย: 0 บรรทัด) มี Log ระดับ `INFO` 96.75% และ `WARN` 3.25% เมื่อจัดกลุ่มตามหมายเลข `block_id` ได้ทั้งหมด **575,061 sessions** แบ่งเป็น Normal 558,223 sessions (97.07%) และ Anomaly 16,838 sessions (2.93%) ดังแสดงในรูปที่ 3.1 และความยาว Session เฉลี่ยของกลุ่ม Normal อยู่ที่ 22.0 บรรทัด ขณะที่กลุ่ม Anomaly สั้นกว่าอยู่ที่ 19.2 บรรทัด (หลายเคสสิ้นสุดก่อนกำหนดเมื่อเกิดข้อผิดพลาด) ดังแสดงในรูปที่ 3.2

![สัดส่วนความไม่สมดุลของคลาส Normal (97.07%) เทียบกับ Anomaly (2.93%) ในชุดข้อมูล HDFS](../results/figures/02_label_distribution.png){ width=78% }

![การกระจายตัวของความยาว Session เปรียบเทียบระหว่าง Normal และ Anomaly ในชุดข้อมูล HDFS](../results/figures/04_session_length_normal_vs_anomaly.png){ width=84% }

การตั้งค่า Drain3 สำหรับ HDFS กำหนดกฎ Masking 3 รายการ ได้แก่ `blk_-?\d+` → `<BLK>`, `(\d{1,3}\.){3}\d{1,3}(:\d+)?` → `<IP>` และ `\b\d+\b` → `<NUM>` ผลลัพธ์ได้แม่แบบเหตุการณ์ทั้งหมด **45 templates (`E1..E45`)** และเมื่อตรวจสอบความถูกต้องเทียบกับ `Event_traces.csv` ของ Loghub พบว่าความยาวของทุก Session ตรงกัน **100.00%** (ไม่พบ Session สูญหายแม้แต่รายการเดียว) จากนั้นแบ่งข้อมูลด้วย `train_test_split(..., stratify=Label)` ได้ Train 402,542 sessions (Anomaly 11,787), Validation 86,259 sessions (Anomaly 2,525) และ Test 86,260 sessions (Anomaly 2,526)

### 3.2.2 ชุดข้อมูลเสริม BGL (BlueGene/L Supercomputer)

ไฟล์ `BGL.log` ประกอบด้วยข้อมูลจำนวน 4,747,963 บรรทัด (บรรทัดแจ้งเตือน 348,460 บรรทัด หรือ 7.34%) ซึ่งมีโครงสร้างต่างจาก HDFS อย่างมีนัยสำคัญ โครงงานจึงออกแบบขั้นตอนเตรียมข้อมูลเพื่อป้องกันการรั่วไหลของข้อมูล (Data Leakage) ดังนี้

1. **ป้องกัน Label Leakage:** คอลัมน์แรกของ BGL คือป้ายเฉลย (`-` = ปกติ, อื่นๆ เช่น `KERNDTLB`, `APPREAD` = แจ้งเตือน) รวมถึงคอลัมน์ระดับความรุนแรง (`INFO`, `FATAL`, `ERROR`) จึงใช้ Regular Expression ตัดส่วนหัวทั้งหมดออกและส่งเข้า Drain3 **เฉพาะข้อความเนื้อหา (`Content`)** (จับคู่ครบ 4,747,963 บรรทัด หลุด 0 บรรทัด; บรรทัดว่าง 34,470 บรรทัดแทนด้วย `<EMPTY>`)
2. **Masking เฉพาะระบบซูเปอร์คอมพิวเตอร์:** แทนค่าชื่อโหนด (`R\d{2}-M\d-...` → `<NODE>`), เลขฐานสิบหกและ Register Dump (`<HEX>`), IP (`<IP>`) และตัวเลข (`<NUM>`) ได้ทั้งหมด **400 templates**
3. **การตัดหน้าต่างคงที่ (Fixed Windowing):** เนื่องจาก BGL ไม่มี Session ID จึงจัดกลุ่มทุก 20 บรรทัดติดกันเป็น 1 หน้าต่าง ได้ **237,398 windows** โดยกำหนดว่าหากมีบรรทัดแจ้งเตือน ≥ 1 บรรทัด หน้าต่างนั้นคือ `Anomaly = 1` (8.53%)
4. **การแบ่งตามลำดับเวลาจริง (Chronological Split 70/15/15):** ป้องกัน Temporal Leakage โดยแบ่งเป็น Train 166,178 windows (Anomaly 9.00%), Validation 35,610 windows (Anomaly 6.48%) และ Test 35,610 windows (Anomaly 8.44%)

## 3.3 การออกแบบแบบจำลองและการปรับจูนเกณฑ์ตัดสิน

รายละเอียดสถาปัตยกรรมและไฮเปอร์พารามิเตอร์ของแบบจำลองทั้ง 5 ตัวสรุปไว้ในตารางที่ 3.1

| แบบจำลอง | แนวทางการเรียนรู้ | สถาปัตยกรรม / การตั้งค่าหลัก | การจัดการ Imbalance / เกณฑ์ตัดสิน (เลือกจาก Validation) |
|---|---|---|---|
| **Isolation Forest** | Unsupervised | `CountVectorizer` + 100 trees, `contamination` = อัตรา Anomaly ใน Train | ใช้คะแนน `-score_samples` จัดอันดับความผิดปกติ |
| **Logistic Regression** | Supervised | `CountVectorizer` + `max_iter=1000` | `class_weight='balanced'` (HDFS th=0.50; BGL จูน th=0.960) |
| **Supervised Session LSTM** | Supervised | Embedding(32) → 2-layer LSTM(64, dropout 0.2) → Linear(1) (59,937 params) | `BCEWithLogitsLoss(pos_weight=33.15` HDFS / `10.11` BGL); จูน Max Val F1 (HDFS th=0.950, BGL th=0.805) |
| **DeepLog (Next-Event)** | Normal-only | Embedding(32) → 2-layer LSTM(64, dropout 0.2) → Linear(Vocab), window $w=10$ | ฝึกจาก Normal เท่านั้น; HDFS ใช้ `<EOS>` + Prob. Threshold $\tau = 1.88 \times 10^{-4}$; BGL ใช้ `use_eos=False` (หน้าต่างคงที่ 20 บรรทัด) $\tau = 8.97 \times 10^{-8}$ |
| **Transformer Encoder** | Supervised | Embedding(64) + Sinusoidal PE + 2 Layers × 4 Heads (`ff_dim=128`, dropout 0.1) + `<CLS>` pooling (70,081 params) | `BCEWithLogitsLoss(pos_weight)` + AdamW + Grad Clip 1.0; เลือก **Validation Plateau Center** ภายในระยะ 0.01 จากค่าสูงสุด (HDFS th=0.728, BGL th=0.733) |

**เหตุผลของกฎ Plateau Center Threshold (สำหรับ Transformer):** บนชุด Validation ของ HDFS พบว่าช่วง Threshold 0.465–0.990 ให้ค่า F1 ใกล้เคียงค่าสูงสุดในระยะ ±0.01 ทั้งหมด แต่จุดสูงสุดเดี่ยว (0.99) อยู่ที่ขอบกริดซึ่งเสี่ยงต่อการปล่อย Anomaly หลุดเมื่อคะแนนขยับเล็กน้อย การเลือกจุดกึ่งกลางของช่วงราบ (**0.728**) จึงช่วยรักษาความเสถียรและให้ความสำคัญกับ Recall ตามหลักการของ SOC

## 3.4 กลไกการอธิบายผลระดับเหตุการณ์ (Event-Level Explainability)

โครงงานออกแบบกลไกการอธิบายผล 2 รูปแบบที่บรรจุอยู่ในโมดูล `src/models/explainer.py`:

1. **Transformer `[CLS]` Attention Lift:** ดึงค่าน้ำหนัก Attention ของโทเคน `<CLS>` ที่มีต่อแต่ละเหตุการณ์ในชั้น Encoder สุดท้าย (เฉลี่ยทั้ง 4 Heads และปรับมาตรฐานให้ผลรวมเท่ากับ 1) แล้วคูณด้วยความยาวของ Session ($\text{Lift}_i = w_i \times L$) ค่า Lift มากกว่า 1.0× หมายถึงโมเดลเพ่งเล็งเหตุการณ์นั้นมากกว่าค่าเฉลี่ย และแสดงควบคู่กับข้อความแม่แบบจาก Drain3
2. **DeepLog Step-by-Step Surprise:** สำหรับแต่ละตำแหน่งใน Session คำนวณค่าความน่าจะเป็นของเหตุการณ์ที่เกิดจริง $P(e_t \mid e_{t-w \dots t-1})$ พร้อมค่าความประหลาดใจ $-\log_{10} P$ เทียบกับเกณฑ์ $\tau$ และดึง **Top-3 เหตุการณ์ที่แบบจำลองคาดว่าควรจะเกิดขึ้นแทน** เพื่อช่วยนักวิเคราะห์เข้าใจทันทีว่าเหตุใดก้าวนั้นจึงผิดปกติ

## 3.5 สถาปัตยกรรมเว็บแอปพลิเคชันต้นแบบ SOC (`Streamlit`)

เพื่อรองรับการสาธิตและปูทางสู่การใช้งานจริง โครงงานแยกส่วนประมวลผล AI ออกจากส่วนติดต่อผู้ใช้อย่างชัดเจน:

- **ชั้นหลังบ้าน (`src/`):** ประกอบด้วย `src/data/log_parser.py` (โหลดไฟล์ `drain3_*.bin` แบบ Read-Only ผ่านสำเนาชั่วคราวเพื่อไม่ให้ไฟล์ต้นฉบับเสียหาย), `src/models/networks.py`, `src/models/loaders.py` (ปรับสเกลคะแนนทุกโมเดลให้ค่าสูงหมายถึงความน่าสงสัยสูงเหมือนกัน) และ `src/models/explainer.py`
- **ชั้นหน้าเว็บ (`app/app.py` และ `app/components/visuals.py`):** พัฒนาด้วย Streamlit ร่วมกับ `@st.cache_resource` เพื่อแคชโมเดลในหน่วยความจำ และใช้ Matplotlib `Figure` (Agg Backend) แบบ Thread-safe พร้อม `html.escape()` ป้องกันแท็ก `<BLK>`, `<HEX>`, `<EOS>` สูญหาย รองรับ 3 ช่องทางนำเข้าข้อมูล (ชุดตัวอย่างจริง 1-Click, อัปโหลด `.log`/`.csv`, วางข้อความดิบ) และจัดระดับการแจ้งเตือนในโหมด **Hybrid 2-Tier SOC** ออกเป็น 4 ระดับ ได้แก่ **CRITICAL** (ยืนยันตรงกันทั้งสองด่าน), **HIGH** (Transformer ยืนยัน), **MEDIUM** (DeepLog พบพฤติกรรมแปลกใหม่/Drift) และ **NORMAL**

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 4 ผลการทดลองและวิเคราะห์ผล

## 4.1 ผลการเปรียบเทียบทั้ง 5 แบบจำลองบนชุดข้อมูล HDFS

การประเมินผลทั้งหมดดำเนินการบนชุดทดสอบ HDFS ชุดเดียวกันจำนวน **86,260 sessions** (Normal 83,734 sessions, Anomaly 2,526 sessions) โดยทุกโมเดลใช้จุดตัดเกณฑ์ที่กำหนดไว้ล่วงหน้าจากชุด Validation ผลลัพธ์แสดงในตารางที่ 4.1

| แบบจำลอง | F1-Score | Precision | Recall | PR-AUC | FN | FP | ms/1k |
|----------------------|------:|-------:|------:|------:|----:|----:|----:|
| **Transformer Encoder** | **99.04%** | **98.13%** | 99.96% | **99.97%** | 1 | **48** | 98 |
| **Supervised LSTM** | 98.71% | 97.64% | 99.80% | 99.96% | 5 | 61 | 32 |
| **Logistic Regression** | 98.02% | 96.12% | **100.00%** | 97.69% | **0** | 102 | **7** |
| **DeepLog (+EOS, tau)** | 92.78% | 95.94% | 89.83% | 98.42% | 257 | 96 | 175 |
| **Isolation Forest** | 63.69% | 64.74% | 62.67% | 73.36% | 943 | 862 | 9 |

ตารางที่ 4.1ข สรุปคุณลักษณะเชิงปฏิบัติการของแต่ละแบบจำลองในมุมมอง SOC:

| แบบจำลอง | แนวทางการเรียนรู้ | ความต้องการ Label การโจมตี | ความสามารถในการอธิบายผล |
|---|---|---|---|
| **Transformer Encoder** | Supervised | ต้องมี | ระดับเหตุการณ์ (`[CLS]` Attention Lift) |
| **Supervised LSTM** | Supervised | ต้องมี | ไม่มี (Black Box) |
| **Logistic Regression** | Supervised | ต้องมี | ระดับประเภทเหตุการณ์ (Weights/Coefficients) |
| **DeepLog (+EOS, tau)** | Normal-only | **ไม่ต้องมี** | ระดับเหตุการณ์ ($P < \tau$ และ `<EOS>`) |
| **Isolation Forest** | Unsupervised | ไม่ต้องมี | ต่ำ |

![เส้นโค้ง Precision-Recall ของทั้ง 5 แบบจำลองบนชุดทดสอบ HDFS (ซ้าย: ภาพรวมเต็ม, ขวา: ขยายมุมขวาบนช่วง 0.85–1.0)](../results/figures/14_comparison_pr_curves.png){ width=94% }

![การเปรียบเทียบความผิดพลาดในมุมมอง SOC ระหว่างจำนวนเคสที่หลุดรอด (FN) และจำนวนการแจ้งเตือนผิดพลาด (FP) บนชุดทดสอบ HDFS](../results/figures/15_comparison_soc_errors.png){ width=94% }

**ข้อค้นพบสำคัญจากตารางที่ 4.1 และรูปที่ 4.1–4.2:**

1. **Transformer Encoder ให้ผลดีที่สุดโดยรวม:** ทำคะแนน F1-Score ได้ **99.04%** (สูงกว่าเป้าหมาย 80% ถึง +19.04%) ปล่อยให้เหตุผิดปกติหลุดรอดเพียง **1 เคส** จาก 2,526 เคส และลดการแจ้งเตือนผิดพลาดเหลือเพียง **48 เคส** (ลดลงมากกว่าครึ่งเมื่อเทียบกับ Logistic Regression ที่มี 102 เคส) ดังเห็นได้จากมุมขวาบนของรูปที่ 4.1 ว่าในช่วง Recall สูงกว่า 0.98 ซึ่งเป็นย่านการทำงานจริงของ SOC โมเดล Transformer รักษา Precision ได้ดีกว่าทุกโมเดล
2. **ข้อได้เปรียบที่แท้จริงของ Deep Learning บน HDFS:** Logistic Regression ทำคะแนนได้สูงถึง 98.02% (ไม่หลุดเลย) เนื่องจากบน HDFS การปรากฏของเหตุการณ์ผิดปกติบางประเภทแยกแยะได้มากอยู่แล้ว ข้อได้เปรียบที่ชัดเจนของ Deep Learning จึงไม่ได้อยู่ที่ตัวเลข F1 เพียงอย่างเดียว แต่อยู่ที่ **การลด Alert Fatigue ลงกว่า 50%, ความสามารถในการอธิบายผลระดับบรรทัดของ Transformer และความสามารถในการทำงานโดยไม่ต้องใช้ฉลากการโจมตีของ DeepLog**
3. **DeepLog เหนือกว่า Isolation Forest อย่างขาดลอยในกลุ่มไม่ใช้ฉลาก:** แม้จะฝึกด้วยข้อมูลปกติเพียงอย่างเดียว DeepLog ทำ F1-Score ได้ถึง **92.78%** (PR-AUC 98.42%) เทียบกับ Isolation Forest ที่ได้เพียง 63.69% และทุกโมเดลมีความเร็วในการประมวลผลต่ำกว่า 0.2 วินาทีต่อ 1,000 sessions บน CPU ซึ่งเพียงพอสำหรับการใช้งานในระบบ SOC

## 4.2 การวิเคราะห์การปรับปรุง DeepLog (Ablation Study)

ในการทดลองรอบแรกตามกติกาต้นฉบับของ DeepLog (Top-$k$, $k=5$, $w=10$) พบว่าได้ F1-Score เพียง **67.93%** (Recall 54.43%) และการเพิ่มข้อมูลฝึกสอนอย่างเดียวไม่ช่วยให้ดีขึ้น ทีมงานจึงวิเคราะห์สาเหตุเชิงลึกและพบปัญหาที่กฎการตัดสิน 2 ประการ ได้แก่

1. **ขาดโทเคนสิ้นสุด Session (`<EOS>`):** Session ที่ผิดปกติจำนวนมากเกิดจากการทำงานตายกลางคัน (Early Termination) โดยมีเพียงเหตุการณ์ปกติสั้นๆ เช่น `E1 E2` เมื่อไม่มี `<EOS>` โมเดลจึงไม่มีโอกาสลงโทษการจบก่อนกำหนด
2. **ข้อจำกัดของลำดับ Top-$k$ แบบไม่ต่อเนื่อง:** หลังเหตุการณ์ที่เป็นไปได้หลัก 2–3 อันดับแรก อันดับที่ 4–5 มักมีความน่าจะเป็นใกล้ศูนย์และเปลี่ยนแปลงสุ่มได้ง่าย ทำให้ค่า Recall ตกลงเมื่อเพิ่มค่า $k$

การทดลองแยกองค์ประกอบ (Ablation Study บน CPU 25,000 sessions × 5 epochs) และการฝึกสอนเต็มชุดข้อมูลบน GPU A100 (390,755 normal sessions) แสดงผลดังตารางที่ 4.2 และรูปที่ 4.3–4.4

| รูปแบบการทดลอง DeepLog | ข้อมูลฝึกสอน (Normal) | กฎการตัดสิน | Precision | Recall | F1-Score |
|---|---|---|---:|---:|---:|
| Baseline Original (Top-$k$, $k=5$) | 25,000 sessions (CPU) | Top-$k$ | 86.77% | 56.85% | 68.69% |
| Baseline Original (A100 run) | 44,703 sessions (A100) | Top-$k$ | 90.34% | 54.43% | 67.93% |
| + Probability Threshold ($\tau$) | 25,000 sessions (CPU) | $P < \tau$ | — | — | 81.68% |
| + `<EOS>` Token | 25,000 sessions (CPU) | Top-$k$ + `<EOS>` | — | — | 83.87% |
| + `<EOS>` + Probability Threshold | 25,000 sessions (CPU) | $P < \tau$ + `<EOS>` | — | — | 91.34% |
| **+ `<EOS>` + Prob. Threshold (Full)** | **390,755 sessions (A100)** | **$P < 1.88 \times 10^{-4}$ + `<EOS>`** | **95.94%** | **89.83%** | **92.78%** |

![การปรับจูนเกณฑ์ความน่าจะเป็น (tau) บนชุด Validation ของ DeepLog (+EOS) เทียบกับจุดดีที่สุดของวิธี Top-k](../results/figures/08_deeplog_val_tau_tuning_eos_prob.png){ width=82% }

![Confusion Matrix ของ DeepLog ฉบับปรับปรุง (+EOS + Probability Threshold) บนชุดทดสอบ HDFS](../results/figures/08_confusion_matrix_deeplog_eos_prob.png){ width=60% }

## 4.3 การวิเคราะห์ Transformer Encoder และความสามารถในการอธิบายผล

รูปที่ 4.5 แสดง Confusion Matrix ของ Transformer Encoder บนชุดทดสอบ HDFS (TN = 83,686, FP = 48, FN = 1, TP = 2,525) เพื่อตรวจสอบความน่าเชื่อถือของเหตุผลเบื้องหลังคำทำนาย โครงงานได้วิเคราะห์ค่าน้ำหนัก `[CLS]` Attention ใน 3 ระดับ ได้แก่ การทบทวนเคสรายกรณี (Post-Incident Review), ค่าเฉลี่ย Attention Lift ทั้งชุดทดสอบ และการแยกมุมมองของ Attention Heads ทั้ง 4 หัว ดังรูปที่ 4.6–4.8

![Confusion Matrix ของ Transformer Encoder (threshold = 0.728) บนชุดทดสอบ HDFS](../results/figures/10_transformer_confusion_matrix.png){ width=56% }

![ตัวอย่าง `[CLS]` Attention Heatmap ใน 4 กรณีศึกษา: True Positive, False Negative, False Positive และ True Negative](../results/figures/11_transformer_attention_examples.png){ width=92% }

![ค่าเฉลี่ย Attention Lift แยกตามประเภทเหตุการณ์ระหว่าง Session ปกติ (สีน้ำเงิน) และผิดปกติ (สีแดง) บนชุดทดสอบ HDFS](../results/figures/12_transformer_attention_by_event.png){ width=92% }

![แผนที่ความร้อนของ Self-Attention แยกตามทั้ง 4 Heads ในชั้นสุดท้ายของ Transformer สำหรับเคส True Positive](../results/figures/13_transformer_attention_heads.png){ width=88% }

**ผลการวิเคราะห์เชิงลึกจาก Attention Explainability:**

- **การทบทวน 4 กรณี (รูปที่ 4.6):** ในเคส True Positive (คะแนน 1.000) โมเดลให้น้ำหนักสูงสุดที่ `E33` (*Unexpected error trying to delete block — BlockInfo not found*, Lift 7.4×) ซึ่งตรงกับต้นตอข้อผิดพลาดจริงใน Log สำหรับเคส False Negative เพียง 1 เคสในชุดทดสอบ (คะแนน 0.649 ใกล้เกณฑ์ 0.728) เป็น Session ยาว 43 เหตุการณ์ที่มีการโอนย้ายบล็อกหลายรอบ ส่วนเคส True Negative (คะแนน 0.000) โมเดลตรวจสอบเหตุการณ์ยืนยันความสำเร็จ (`E5: blockMap updated`, `E4: Received block`) คล้ายนักวิเคราะห์ที่ตรวจเช็กความครบถ้วนของ Handshake
- **ความสอดคล้องเชิงโดเมน (รูปที่ 4.7):** เหตุการณ์ที่ได้รับ Attention Lift สูงสุดในกลุ่ม Anomaly ล้วนเป็นข้อผิดพลาดเชิงระบบที่สมเหตุสมผล ได้แก่ `E34` (addStoredBlock ที่ไม่มีเจ้าของ, 15.6×), `E21` (Redundant addStoredBlock, 14.6×), `E33` (BlockInfo not found, 7.4×), `E18` (empty packet) และ `E16` (writeBlock IOException) ทั้งนี้ `E34` และ `E33` ยังได้รับความสนใจสูงใน Session ปกติบางกรณีด้วย จึงยืนยันหลักการสำคัญว่า **Attention ทำหน้าที่เป็น "ตัวชี้เบาะแส" เพื่อช่วยสืบสวน ไม่ใช่หลักฐานชี้ขาดโดยลำพัง**
- **ความเชี่ยวชาญเฉพาะด้านของ Multi-Head (รูปที่ 4.8):** Head 2 และ Head 3 ทำหน้าที่คล้ายตัวตรวจจับข้อผิดพลาดโดยเพ่งเล็งไปที่ `E33` เกือบทุกตำแหน่ง, Head 1 เปรียบเทียบระหว่างเหตุการณ์สำเร็จ (`E5`) กับความล้มเหลว (`E33`) ขณะที่ Head 4 ตรวจสอบโครงสร้างการทำสำเนาข้อมูล (`E3`/`E5`)

## 4.4 ผลการทดสอบข้ามระบบบนชุดข้อมูล BGL และปรากฏการณ์ Concept Drift

เมื่อนำ Pipeline เดียวกันไปทดสอบกับข้อมูลซูเปอร์คอมพิวเตอร์ **BGL** แบบแบ่งตามลำดับเวลาจริง (Chronological 70/15/15) พบข้อค้นพบที่มีคุณค่าสูงต่อการประยุกต์ใช้ในงาน SOC จริง โดยเปรียบเทียบระหว่างช่วงเวลาที่ระบบมีเสถียรภาพ (`Validation` — พบคำศัพท์ใหม่เพียง **3.02%**) กับช่วงเวลาอนาคตท้ายปี (`Test` — เกิดการอัปเดตเฟิร์มแวร์และงานชุดใหม่จนคำศัพท์ที่ไม่เคยพบในอดีตพุ่งขึ้นเป็น **61.06%** ปรากฏใน 63.47% ของหน้าต่างปกติ และ 82.27% ของหน้าต่างผิดปกติ) ผลลัพธ์แสดงในตารางที่ 4.3 และรูปที่ 4.9–4.10

| แบบจำลอง | Val F1 | Test F1 | Prec. | Recall | PR-AUC | FN / FP |
|----------------------|------:|-------:|------:|------:|------:|----------:|
| **Transformer Encoder** | **98.07%** | **35.14%** | 96.27% | 21.49% | **33.34%** | 2,360 / 25 |
| **Logistic Regression** | — | 34.67% | **97.39%** | 21.09% | 31.37% | 2,372 / **17** |
| **Supervised LSTM** | 79.71% | 22.74% | 12.86% | **98.20%** | 18.78% | **54** / 20,009 |
| **DeepLog** (`no EOS`) | 75.08% | 21.84% | 12.32% | 96.37% | 12.20% | 109 / 20,621 |
| **Isolation Forest** | — | 2.14% | 2.18% | 2.10% | 7.24% | 2,943 / 2,824 |

![เส้นโค้ง Precision-Recall ของทั้ง 5 แบบจำลองบนชุดทดสอบอนาคตของ BGL ภายใต้ภาวะ Concept Drift](../results/figures/16_comparison_bgl_pr_curves.png){ width=84% }

![การเปรียบเทียบ F1-Score และ PR-AUC ข้ามระบบระหว่าง HDFS (ระบบเสถียร) และ BGL (ช่วงอนาคตที่มี Concept Drift 61%)](../results/figures/17_comparison_hdfs_vs_bgl.png){ width=94% }

**การอภิปรายผลเชิงลึกบน BGL:**

1. **การยืนยันความสามารถในการย้าย Pipeline ข้ามระบบ:** ในช่วงที่ระบบเสถียร (`Validation`, Drift 3.02%) **Transformer ทำค่า F1 ได้สูงถึง 98.07%** (LSTM 79.71%, DeepLog 75.08%) ยืนยันว่ากระบวนการ Drain3 + Sequence Classification ของ LogSentinel ไม่ได้จำกัดอยู่เพียงระบบ HDFS
2. **พฤติกรรม 2 ขั้วภายใต้ภาวะ Concept Drift รุนแรง (Test Split, Drift 61.06%):**
   - **กลุ่มความแม่นยำสูง (Transformer & Logistic Regression):** ไม่เกิดอาการตื่นตูมแจ้งเตือนผิดพลาดเมื่อพบข้อความเฟิร์มแวร์ปกติชนิดใหม่ (Transformer มี FP เพียง **25 เคส** จาก 32,604 หน้าต่างปกติ รักษา Precision ได้ **96.27%**) และในเคสที่ตรวจพบ (`W202272`) กลไก `[CLS]` Attention ยังสามารถชี้เป้าข้อผิดพลาดระดับฮาร์ดแวร์ได้แม่นยำที่บรรทัด #4 `E22: machine check status register: <HEX>` (Lift **16.8×**) และบรรทัด #9 `E26: tlb error` (Lift 2.4×) อย่างไรก็ตาม โมเดลพลาดความผิดปกติรูปแบบใหม่ที่ไม่เคยปรากฏในชุดฝึกสอน (Recall 21.49%)
   - **กลุ่มเฝ้าระวังสูง (DeepLog & Supervised LSTM):** เนื่องจากโทเคนไม่คุ้นเคย (`<UNK>`) มีความน่าจะเป็นเข้าใกล้ศูนย์ในพฤติกรรมปกติของอดีต **DeepLog จึงสามารถดักจับความผิดปกติรูปแบบใหม่ในอนาคตได้สูงถึง 96.37%** (หลุดรอดเพียง 109 เคส) แต่ต้องแลกกับ False Alarms สูงถึง 20,621 ครั้งจากข้อความปกติของเฟิร์มแวร์ใหม่
3. **นัยสำคัญต่อการออกแบบระบบ SOC:** ผลการทดลองนี้เป็นหลักฐานเชิงประจักษ์ว่าแบบจำลองคงที่เพียงตัวเดียวไม่สามารถรับมือระบบปฏิบัติการระยะยาวได้สมบูรณ์ การใช้งานจริงจึงควรออกแบบเป็น **Hybrid 2-Tier Triage** (ให้ Transformer ออก High-Confidence Alert ที่ความแม่นยำ >96% ควบคู่กับ DeepLog ทำหน้าที่เตือน Zero-day / Drift Watch) ร่วมกับการกำหนดรอบ **Re-baselining** หลังการอัปเดตระบบหรือแพตช์ซอฟต์แวร์ทุกครั้ง

## 4.5 ผลการทดสอบเว็บแอปพลิเคชันต้นแบบ (`Streamlit`)

การทดสอบระบบอัตโนมัติผ่านชุดทดสอบ `tests/test_app_backend.py` (ครอบคลุม End-to-End Parsing, การให้คะแนนโมเดลบนข้อมูลจริงของทั้ง HDFS และ BGL และการจำลองการสลับโปรไฟล์บนหน้าเว็บด้วย `streamlit.testing.v1.AppTest`) ผ่านครบทั้ง 3 กรณีทดสอบภายในเวลา **2.22 วินาที** โดยไม่พบข้อผิดพลาดหรือคำเตือนใดๆ

จากการทดสอบกับชุดข้อมูลตัวอย่างจริงที่ดึงจาก Test Set (`app/samples/hdfs_mixed_demo.log` จำนวน 7 sessions: ปกติ 3, ผิดปกติ 4) พบว่าระบบในโหมด **Hybrid 2-Tier** จำแนกได้ถูกต้องครบ **100%** (F1 = 100%, TP = 4, FP = 0, FN = 0) โดยเฉพาะกรณีศึกษาสำคัญ `blk_10161372395851679` ซึ่งประกอบด้วยบรรทัดระดับ `INFO` เพียง 2 บรรทัดโดยไม่มีคำว่า `ERROR` หรือ `Exception` ปรากฏเลย (กฎ Regex ทั่วไปไม่สามารถตรวจจับได้) แต่ทั้ง Transformer และ DeepLog (ผ่านสัญญาณ `<EOS>` ที่มีความน่าจะเป็นต่ำกว่า $\tau$) สามารถแจ้งเตือนและไฮไลต์สาเหตุ *"Session จบลงกลางคันก่อนครบขั้นตอนปกติ"* ได้อย่างชัดเจน ส่วนบนชุดตัวอย่าง BGL (`bgl_mixed_demo.log`) ระบบแสดงให้เห็นการทำงานประสานกันชัดเจน โดย Transformer จับหน้าต่างฮาร์ดแวร์พัง `W202272` เป็นระดับวิกฤต ขณะที่ DeepLog ดักจับหน้าต่าง Drift รูปแบบใหม่ `W202856` ขึ้นเป็นระดับ Drift Watch ได้ทันที

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# บทที่ 5 สรุปผล ข้อจำกัด และข้อเสนอแนะ

## 5.1 สรุปผลการดำเนินงาน

โครงงาน **LogSentinel** บรรลุวัตถุประสงค์ครบถ้วนทุกประการดังนี้:

1. พัฒนาและประเมินแบบจำลอง Deep Learning ตรวจจับความผิดปกติระดับ Session บนชุดข้อมูล HDFS ได้สำเร็จ โดยมี **Transformer Encoder** ทำคะแนนสูงสุดที่ **F1-Score 99.04%** (Precision 98.13%, Recall 99.96%, PR-AUC 99.97%) เกินกว่าเป้าหมาย 80% ที่ตั้งไว้อย่างชัดเจน และปรับปรุง **DeepLog** แบบไม่ใช้ฉลากการโจมตีให้ทำคะแนนได้สูงถึง **92.78%**
2. เปรียบเทียบแบบจำลองทั้ง 5 รูปแบบอย่างเป็นระบบทั้งด้านความแม่นยำ, ความเสี่ยงเชิง SOC (FN vs FP), ความเร็วในการประมวลผล, ความต้องการฉลาก และความสามารถในการอธิบายผล พร้อมพิสูจน์การย้าย Pipeline ข้ามระบบบนชุดข้อมูล BGL (Validation F1 = **98.07%** ช่วงระบบนิ่ง) และวิเคราะห์ผลกระทบของ **Concept Drift** บนชุดทดสอบตามลำดับเวลาจริง
3. พัฒนาเว็บแอปพลิเคชันต้นแบบด้วย **Streamlit** ที่รวมโหมด **Hybrid 2-Tier (Transformer + DeepLog)** การแปลง Log ดิบด้วย Drain3 แบบ Read-Only และหน้าต่างสืบสวนเชิงลึกพร้อมไฮไลต์บรรทัด Log ต้องสงสัยได้ครบถ้วน

## 5.2 ข้อจำกัดของระบบในปัจจุบัน

1. **การผูกติดกับพจนานุกรมเฉพาะระบบ (System-Specific Event IDs):** แบบจำลองเรียนรู้จากดัชนีรหัสเหตุการณ์ (`E1..En`) ที่ Drain3 สกัดจากระบบนั้นๆ จึงไม่สามารถนำไฟล์น้ำหนักของ HDFS ไปตรวจระบบอื่น เช่น Linux Syslog หรือ Windows Event Log โดยตรงได้ จำเป็นต้องฝึกสอนไฟล์น้ำหนักชุดใหม่สำหรับแต่ละระบบ
2. **ความอ่อนไหวต่อ Concept Drift เมื่อระบบอัปเดต:** ดังที่พบในชุดทดสอบท้ายปีของ BGL เมื่อระบบมีการอัปเดตเฟิร์มแวร์จนเกิดรูปแบบ Log ใหม่จำนวนมาก แบบจำลองที่ไม่ได้อัปเดตจะเกิด Recall ลดลง (ฝั่ง Supervised) หรือเกิด False Alarms เพิ่มขึ้น (ฝั่ง Normal-only)
3. **ขอบเขตการตีความของ Attention Weights:** น้ำหนัก Attention ของ Transformer ชี้ตำแหน่งเหตุการณ์ที่โมเดลให้ความสนใจ แต่ไม่ได้ยืนยันสาเหตุเชิงตรรกะ 100% นักวิเคราะห์ SOC ยังคงต้องใช้ร่วมกับบริบทของทั้ง Session และหลักฐานอื่นประกอบ

## 5.3 แนวทางการนำไปใช้กับระบบใหม่และข้อเสนอแนะเพื่อการพัฒนาต่อยอด

1. **แนวทางการขยายสู่ระบบ Linux / Windows ในองค์กรจริง (2 ระยะ):**
   - **ระยะที่ 1 (วันแรกที่ยังไม่มีประวัติการโจมตี):** เก็บ Log ภาวะปกติ 1–2 สัปดาห์ สร้าง Drain3 state สำหรับระบบนั้น (หรือใช้ `EventID` มาตรฐานของ Windows Event Log โดยตรง) แล้วฝึกสอน **DeepLog (Normal-only)** เพื่อเปิดเฝ้าระวังพฤติกรรมผิดแผกได้ตั้งแต่วันแรก
   - **ระยะที่ 2 (เมื่อสะสมเคส Incident ที่ยืนยันแล้ว):** นำข้อมูลที่มีฉลากมาฝึกสอน **Transformer Encoder** เพิ่มเติมเป็นด่านตรวจความแม่นยำสูงพร้อม Attention Explainability และกำหนดรอบ **Periodic Re-baselining** หลังรอบการอัปเดตแพตช์ระบบทุกครั้งเพื่อควบคุม Concept Drift
2. **การใช้ Semantic Log Embeddings เพื่อลดการฝึกสอนซ้ำข้ามระบบ:** ในอนาคตสามารถแทนที่ดัชนี `E1..En` ด้วยเวกเตอร์ความหมายจาก Pre-trained Language Model (เช่น BERT, RoBERTa หรือ LLM ขนาดเล็ก) เพื่ออ่านความหมายภาษาอังกฤษของข้อความแม่แบบโดยตรง (เช่น คำว่า `failed`, `denied`, `panic`, `unauthorized`) ซึ่งช่วยให้แบบจำลองเข้าใจเหตุการณ์ใหม่ (`<UNK>`) และถ่ายทอดความรู้ข้ามระบบได้ดีขึ้น
3. **การต่อยอดสู่ระดับ Production:** เนื่องจากโครงงานแยกส่วนหลังบ้านไว้ในแพ็กเกจ `src/` อิสระจาก Streamlit แล้ว ในอนาคตสามารถนำ `src/` ไปครอบด้วย **FastAPI** และเชื่อมต่อรับ-ส่งเหตุการณ์แบบสตรีมมิง (เช่น Kafka) เข้าสู่ระบบ SIEM จริงขององค์กรอย่าง Wazuh, Elastic SIEM หรือ Splunk ได้ทันที

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# เอกสารอ้างอิง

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

# ภาคผนวก

## ภาคผนวก ก: คู่มือการติดตั้งและใช้งานเว็บแอปพลิเคชัน LogSentinel

### ขั้นตอนการติดตั้งและเปิดใช้งาน
```bash
# 1. ติดตั้งไลบรารีที่จำเป็น
pip install -r requirements.txt

# 2. รันชุดทดสอบอัตโนมัติ (ตรวจสอบทั้ง HDFS, BGL และหน้าเว็บ Streamlit)
python3 tests/test_app_backend.py

# 3. เปิดหน้าเว็บ SOC Dashboard (เข้าถึงที่ http://localhost:8501)
streamlit run app/app.py
```

### คู่มือการใช้งานสำหรับนักวิเคราะห์ SOC
1. **เลือกโปรไฟล์ระบบ (Sidebar ซ้ายบน):** สลับระหว่าง `HDFS (Block Session)` และ `BGL (20-Line Window)` ได้ทันทีโดยระบบจะโหลดไฟล์ `drain3_*.bin` และไฟล์น้ำหนัก `.pt` ที่ตรงกันให้อัตโนมัติ
2. **เลือกโหมดการตรวจจับ:** แนะนำ **`Hybrid 2-Tier (Transformer + DeepLog)`** สำหรับงานเฝ้าระวังจริง หรือเลือกโหมดเดี่ยว (`Transformer Only`, `DeepLog Only`, `Supervised LSTM Only`) เพื่อเปรียบเทียบผล
3. **นำเข้าข้อมูล Log:** เลือกได้ 3 ช่องทาง ได้แก่ กดปุ่มโหลด **ชุดตัวอย่างจริง (1-Click Demo)**, **อัปโหลดไฟล์ `.log` / `.csv`**, หรือ **วางข้อความ Log ดิบ**
4. **การคัดกรองและสืบสวน:** ตรวจสอบตาราง Alert Queue (กรองดูเฉพาะ Alert และส่งออก `.csv` ได้) จากนั้นคลิกเลือก Session ในหน้าต่าง **Explainable Incident Inspector** เพื่อดูไฮไลต์สีบรรทัด Log, กราฟ Attention Lift (และ 4 Heads) และตารางเปรียบเทียบ Top-3 เหตุการณ์ที่ DeepLog คาดการณ์ไว้

## ภาคผนวก ข: โครงสร้างคลังโค้ด (Repository Structure)

```text
LAD_CS461_427A/
├── app/                      # เว็บแอป Streamlit SOC Dashboard
│   ├── app.py                #   หน้าเว็บหลัก (Hybrid 2-Tier, HDFS & BGL)
│   ├── components/visuals.py #   กราฟ Matplotlib แบบ Thread-safe และตัวไฮไลต์ HTML
│   └── samples/              #   ไฟล์ Log ตัวอย่างจริงจาก Test Set สำหรับสาธิต
├── src/                      # แพ็กเกจ Python หลังบ้าน (แยกอิสระจาก UI)
│   ├── data/log_parser.py    #   Drain3 Parser แบบ Read-Only รองรับ .log และ .csv
│   └── models/               #   networks.py, loaders.py, explainer.py
├── notebooks/                # สมุดบันทึกการทดลองครบทุกขั้นตอน (01_eda -> 06_comparison)
├── tests/                    # ชุดทดสอบอัตโนมัติ (test_app_backend.py)
├── results/                  # ไฟล์ Metrics (.json/.csv) และรูปกราฟ 01..17 (.png)
├── checkpoints/              # ไฟล์น้ำหนักโมเดล (.pt) และ Drain3 (.bin)
└── docs/                     # แบบฟอร์มเสนอหัวข้อ, รายงานฉบับสมบูรณ์, สไลด์ และสคริปต์
```
