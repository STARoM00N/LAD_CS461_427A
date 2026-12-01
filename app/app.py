"""LogSentinel — Interactive SOC Log Anomaly Detection & Explainability Dashboard.

Run from the project root:
    streamlit run app/app.py
"""
from pathlib import Path
import sys
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
for path_entry in (str(ROOT_DIR), str(APP_DIR)):
    if path_entry not in sys.path:
        sys.path.insert(0, path_entry)

from components.visuals import (  # noqa: E402
    plot_attention_lifts,
    plot_deeplog_steps,
    plot_multihead_heatmap,
    render_highlighted_log_html,
)
from src.data.log_parser import LogParserEngine, ParsedSession  # noqa: E402
from src.models.explainer import (  # noqa: E402
    explain_deeplog_session,
    explain_transformer_session,
)
from src.models.loaders import LoadedModel, load_profile_models, score_sessions  # noqa: E402

SAMPLE_DIR = ROOT_DIR / "app" / "samples"

# Official Loghub ground-truth labels for the 7 unseen test blocks in hdfs_mixed_demo.log
DEMO_HDFS_LABELS: Dict[str, int] = {
    "blk_6279226377833208445": 1,
    "blk_-7247421860583020514": 0,
    "blk_-1014865944005847876": 1,
    "blk_4609193020729643794": 0,
    "blk_7387631781778889611": 1,
    "blk_4316745810043427580": 0,
    "blk_10161372395851679": 1,
}


@st.cache_resource
def get_parser(system: str) -> LogParserEngine:
    """Load and cache the read-only Drain3 parser for HDFS or BGL."""
    return LogParserEngine(ROOT_DIR / "checkpoints", system=system)


@st.cache_resource
def get_models(system: str) -> Dict[str, LoadedModel]:
    """Load and cache all trained PyTorch checkpoints for HDFS or BGL."""
    return load_profile_models(ROOT_DIR, system=system)


def classify_tier(
    mode: str,
    tf_flag: bool,
    dl_flag: bool,
    lstm_flag: bool,
) -> Tuple[int, str]:
    """Return (binary_prediction, human_readable_soc_tier) according to the active detection mode."""
    if mode.startswith("Hybrid"):
        if tf_flag and dl_flag:
            return 1, "🚨 CRITICAL (Confirmed)"
        if tf_flag:
            return 1, "🔴 HIGH (Signature Match)"
        if dl_flag:
            return 1, "🟠 MEDIUM (Zero-Day / Drift)"
        return 0, "🟢 NORMAL"
    if mode == "Transformer Only":
        return (1, "🔴 ANOMALY (Transformer)") if tf_flag else (0, "🟢 NORMAL")
    if mode == "DeepLog Only":
        return (1, "🟠 ANOMALY (DeepLog)") if dl_flag else (0, "🟢 NORMAL")
    return (1, "🔴 ANOMALY (LSTM)") if lstm_flag else (0, "🟢 NORMAL")


def load_input_sessions(
    parser: LogParserEngine,
    system: str,
    input_method: str,
) -> Tuple[List[ParsedSession], Optional[Dict[str, int]], str]:
    """Collect sessions from the chosen UI input channel (Demo Sample, File Upload, or Paste Text)."""
    if input_method == "🎯 ชุดข้อมูลตัวอย่าง (1-Click Demo)":
        if system == "HDFS":
            choice = st.radio(
                "เลือกชุดตัวอย่าง HDFS (ดึงจาก Test Set จริงที่โมเดลไม่เคยเห็นตอนเทรน):",
                options=[
                    "Mixed SOC Queue (7 sessions: 3 ปกติ + 4 ผิดปกติหลายรูปแบบ รวมถึงเคสจบกลางคันไร้ Error)",
                    "Single Incident (1 session: ลบบล็อกผิดพลาด E33 สำหรับสืบสวนรายเคส)",
                ],
                horizontal=False,
            )
            sample_path = (
                SAMPLE_DIR / "hdfs_mixed_demo.log"
                if choice.startswith("Mixed")
                else SAMPLE_DIR / "hdfs_single_attack.log"
            )
            sessions, stats = parser.parse_raw_text(sample_path.read_text(encoding="utf-8"))
            for sess in sessions:
                if sess.session_id in DEMO_HDFS_LABELS:
                    sess.label = DEMO_HDFS_LABELS[sess.session_id]
            return sessions, stats, sample_path.name

        sample_path = SAMPLE_DIR / "bgl_mixed_demo.log"
        st.info("โหลดตัวอย่าง BGL Test Set จริง 100 บรรทัด (5 Windows: ปกติ 3 + ฮาร์ดแวร์พัง W202272 + เคส Drift ใหม่ W202856)")
        sessions, stats = parser.parse_raw_text(sample_path.read_text(encoding="utf-8"))
        return sessions, stats, sample_path.name

    if input_method == "📂 อัปโหลดไฟล์ (.log / .csv)":
        uploaded = st.file_uploader(
            f"อัปโหลดไฟล์ Log ดิบ (.log/.txt) หรือไฟล์ที่แปลงแล้ว (.csv) สำหรับโปรไฟล์ {system}",
            type=["log", "txt", "csv"],
        )
        if uploaded is None:
            return [], None, ""
        if uploaded.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded)
            max_rows = 10_000
            if len(df) > max_rows:
                st.warning(f"ไฟล์ CSV มี {len(df):,} แถว — แสดงผล {max_rows:,} แถวแรกเพื่อความรวดเร็วในการตอบสนอง")
                df = df.iloc[:max_rows].copy()
            sessions, stats = parser.parse_csv_dataframe(df)
            return sessions, stats, uploaded.name
        raw_text = uploaded.getvalue().decode("utf-8", errors="replace")
        sessions, stats = parser.parse_raw_text(raw_text)
        return sessions, stats, uploaded.name

    default_text = (
        (SAMPLE_DIR / "hdfs_single_attack.log").read_text(encoding="utf-8")
        if system == "HDFS"
        else "\n".join((SAMPLE_DIR / "bgl_mixed_demo.log").read_text(encoding="utf-8").splitlines()[40:60])
    )
    pasted = st.text_area(
        f"วางข้อความ Log ดิบของ {system} ด้านล่าง (แก้ไขหรือวางทับได้ทันที):",
        value=default_text,
        height=190,
    )
    if not pasted.strip():
        return [], None, ""
    sessions, stats = parser.parse_raw_text(pasted)
    return sessions, stats, "Pasted Log Snippet"


def main() -> None:
    """Render the main LogSentinel Streamlit SOC interface."""
    st.set_page_config(page_title="LogSentinel — SOC Log Anomaly Detection", page_icon="🛡️", layout="wide")

    st.title("🛡️ LogSentinel — Deep Learning Log Anomaly Detection for SOC")
    st.caption(
        "ระบบคัดกรองและอธิบายความผิดปกติของ System Log ระดับ Session ด้วย **Transformer Self-Attention** "
        "ควบคู่กับ **DeepLog Behavioral Detection** (CS461 Final Project)"
    )

    # ==================== SIDEBAR ====================
    with st.sidebar:
        st.header("⚙️ ตั้งค่าระบบเฝ้าระวัง (SOC Config)")
        system = st.selectbox(
            "1. โปรไฟล์ระบบเป้าหมาย (System Profile)",
            options=["HDFS", "BGL"],
            format_func=lambda s: "HDFS (Distributed Storage — Block Session)"
            if s == "HDFS"
            else "BGL (Supercomputer — 20-Line Window)",
        )
        detection_mode = st.selectbox(
            "2. โหมดโมเดลตรวจจับ (Detection Mode)",
            options=[
                "Hybrid 2-Tier (Transformer + DeepLog)",
                "Transformer Only",
                "DeepLog Only",
                "Supervised LSTM Only",
            ],
        )

        parser = get_parser(system)
        models = get_models(system)
        tf_default = float(models["Transformer"].threshold)
        dl_default_tau = float(np.exp(-models["DeepLog"].threshold))
        lstm_default = float(models["Supervised LSTM"].threshold)

        with st.expander("🎚️ ปรับเกณฑ์ตัดสิน (Threshold Tuning)", expanded=False):
            st.caption("ค่าเริ่มต้นคือจุดที่จูนจาก Validation Set (ปรับเลื่อนเพื่อทดสอบความไวต่อ False Alarm ได้สดๆ)")
            tf_th = st.slider("Transformer Prob. Threshold", 0.05, 0.99, round(tf_default, 3), 0.01)
            dl_log10_tau = st.slider(
                "DeepLog -log10(tau) Surprise Cutoff",
                1.0,
                9.0,
                round(float(-np.log10(dl_default_tau)), 2),
                0.1,
            )
            dl_th = float(dl_log10_tau * np.log(10.0))
            lstm_th = st.slider("Supervised LSTM Prob. Threshold", 0.05, 0.99, round(lstm_default, 3), 0.01)

        st.divider()
        st.markdown(
            f"**สถานะคลังความรู้ ({system}):**\n"
            f"- Drain3 Templates: **`{len(parser.templates)}`** รูปแบบ\n"
            f"- Transformer Val Threshold: **`{tf_default:.3f}`**\n"
            f"- DeepLog Default $\\tau$: **`{dl_default_tau:.2e}`**"
        )

    # ==================== INPUT CHANNEL ====================
    input_method = st.radio(
        "ช่องทางนำเข้าข้อมูล Log:",
        options=[
            "🎯 ชุดข้อมูลตัวอย่าง (1-Click Demo)",
            "📂 อัปโหลดไฟล์ (.log / .csv)",
            "📋 วางข้อความ Log ดิบ (Paste Raw Logs)",
        ],
        horizontal=True,
    )

    sessions, parse_stats, source_label = load_input_sessions(parser, system, input_method)
    if not sessions:
        st.info("👆 กรุณาเลือกไฟล์ `.log` / `.csv` หรือวางข้อความ Log เพื่อเริ่มวิเคราะห์")
        return

    # ==================== BATCH SCORING ====================
    t_start = time.perf_counter()
    sequences = [s.sequence for s in sessions]
    tf_scores = score_sessions(models["Transformer"], sequences)
    dl_scores = score_sessions(models["DeepLog"], sequences)
    lstm_scores = score_sessions(models["Supervised LSTM"], sequences)
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    rows = []
    binary_preds: List[int] = []
    for idx, sess in enumerate(sessions):
        tf_flag = bool(tf_scores[idx] >= tf_th)
        dl_flag = bool(dl_scores[idx] > dl_th)
        lstm_flag = bool(lstm_scores[idx] >= lstm_th)
        pred_bin, tier_text = classify_tier(detection_mode, tf_flag, dl_flag, lstm_flag)
        binary_preds.append(pred_bin)

        unk_in_sess = sum(ev == "<UNK>" or ev not in models["Transformer"].event_to_id for ev in sess.events)
        row_item = {
            "Index": idx,
            "Session ID": sess.session_id,
            "SOC Tier / Verdict": tier_text,
            "Transformer P(Anomaly)": round(float(tf_scores[idx]), 4),
            "DeepLog Surprise (-ln P)": round(float(dl_scores[idx]), 2),
            "LSTM P(Anomaly)": round(float(lstm_scores[idx]), 4),
            "Events": len(sess.events),
            "Unseen (<UNK>)": unk_in_sess,
            "Actual Label": ("Anomaly (1)" if sess.label == 1 else "Normal (0)") if sess.label is not None else "—",
            "Sequence Preview": " ".join(sess.events[:10]) + (" …" if len(sess.events) > 10 else ""),
        }
        rows.append(row_item)

    summary_df = pd.DataFrame(rows)
    n_total = len(summary_df)
    n_flagged = int(sum(binary_preds))
    n_high = int(sum(r["SOC Tier / Verdict"].startswith(("🚨", "🔴")) for r in rows))
    n_drift = int(sum(r["SOC Tier / Verdict"].startswith("🟠") for r in rows))

    # ==================== KPI METRICS ====================
    st.divider()
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Sessions ทั้งหมด", f"{n_total:,}", f"{parse_stats['parsed_lines']:,} บรรทัด" if parse_stats else None)
    k2.metric("ตรวจพบความผิดปกติรวม", f"{n_flagged:,}", f"{n_flagged / n_total:.1%} ของทั้งหมด", delta_color="inverse")
    k3.metric("High-Confidence Alerts", f"{n_high:,}", "ยืนยันด้วย Signature/Attention", delta_color="off")
    k4.metric("Zero-Day / Drift Watch", f"{n_drift:,}", "DeepLog จับพฤติกรรมแปลกใหม่", delta_color="off")
    k5.metric("เวลาประมวลผลรวม", f"{elapsed_ms:.0f} ms", f"แหล่งข้อมูล: {source_label}", delta_color="off")

    # If ground-truth labels exist for all sessions, show live verification metrics
    if all(s.label is not None for s in sessions):
        y_true = np.array([int(s.label) for s in sessions], dtype=int)
        y_pred = np.asarray(binary_preds, dtype=int)
        f1_v = f1_score(y_true, y_pred, zero_division=0)
        prec_v = precision_score(y_true, y_pred, zero_division=0)
        rec_v = recall_score(y_true, y_pred, zero_division=0)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        st.success(
            f"✅ **ตรวจสอบเทียบกับเฉลยจริง (Ground-Truth Verification):**  "
            f"**F1 = {f1_v:.2%}** · Precision = {prec_v:.2%} · Recall = {rec_v:.2%}  |  "
            f"จับได้จริง (TP) = **{tp:,}** · หลุดรอด (FN) = **{fn:,}** · แจ้งเตือนผิด (FP) = **{fp:,}**"
        )

    # ==================== ALERT QUEUE TABLE ====================
    st.subheader("📋 ตารางคัดกรองเหตุการณ์ระดับ Session (SOC Alert Triage Queue)")
    f_col1, f_col2 = st.columns([3, 1])
    with f_col1:
        only_alerts = st.checkbox("แสดงเฉพาะ Session ที่แจ้งเตือนผิดปกติ (ซ่อน Normal)", value=False)
    with f_col2:
        st.download_button(
            "⬇️ ดาวน์โหลดผลวิเคราะห์ (.csv)",
            data=summary_df.drop(columns=["Index"]).to_csv(index=False).encode("utf-8"),
            file_name=f"logsentinel_{system.lower()}_predictions.csv",
            mime="text/csv",
        )

    visible_df = summary_df[np.asarray(binary_preds, dtype=bool)] if only_alerts else summary_df
    st.dataframe(visible_df.drop(columns=["Index"]), width="stretch", hide_index=True)

    # ==================== SESSION DEEP-DIVE INSPECTOR ====================
    st.divider()
    st.subheader("🔬 หน้าต่างสืบสวนเชิงลึกราย Session (Explainable Incident Inspector)")

    # Sort selector options so flagged anomalies appear at the top for immediate triage
    ordered_indices = sorted(
        range(len(sessions)),
        key=lambda i: (binary_preds[i], float(tf_scores[i]), float(dl_scores[i])),
        reverse=True,
    )
    selected_idx = st.selectbox(
        "คลิกเลือก Session ที่ต้องการสืบสวน (เรียงเคสเสี่ยงสูงสุดไว้ด้านบนอัตโนมัติ):",
        options=ordered_indices,
        format_func=lambda i: (
            f"{rows[i]['SOC Tier / Verdict']} | {sessions[i].session_id} "
            f"(Transformer={tf_scores[i]:.3f}, DeepLog={dl_scores[i]:.2f}, {len(sessions[i].events)} events)"
        ),
    )

    target_session = sessions[selected_idx]
    tf_exp = explain_transformer_session(models["Transformer"], target_session.sequence)
    dl_exp = explain_deeplog_session(models["DeepLog"], target_session.sequence)
    # Apply active slider cutoffs to explanation verdicts
    tf_is_anom = tf_exp.probability >= tf_th
    dl_is_anom = dl_exp.score > dl_th
    dl_exp.tau = float(np.exp(-dl_th))
    for step_item in dl_exp.steps:
        step_item.is_flagged = step_item.actual_prob < dl_exp.tau

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown(
            f"**🧠 ด่านที่ 1 — Transformer Encoder (`{'🚨 ANOMALY' if tf_is_anom else '✅ NORMAL'}`)**\n"
            f"- คะแนนความน่าจะเป็น: **`{tf_exp.probability:.4f}`** (เกณฑ์ตัดสิน `{tf_th:.3f}`)\n"
            f"- **Top-3 บรรทัดที่ `[CLS]` Attention เพ่งเล็งสูงสุด:**"
        )
        top_attn_idx = np.argsort(tf_exp.lifts)[::-1][:3]
        for rank, pos in enumerate(top_attn_idx, start=1):
            ev_id = tf_exp.events[int(pos)]
            st.markdown(
                f"  {rank}. บรรทัด `#{int(pos) + 1}` | Lift **`{tf_exp.lifts[int(pos)]:.1f}x`** — "
                f"`{parser.format_template(ev_id, 68)}`"
            )

    with c_right:
        worst_step = dl_exp.steps[dl_exp.worst_step_index]
        expected_preview = ", ".join(f"{ev} ({p:.0%})" for ev, p in worst_step.top_expected)
        st.markdown(
            f"**🔮 ด่านที่ 2 — DeepLog Behavioral (`{'⚠️ UNEXPECTED' if dl_is_anom else '✅ EXPECTED'}`)**\n"
            f"- คะแนนความประหลาดใจสูงสุด ($-\\ln P$): **`{dl_exp.score:.2f}`** (เกณฑ์ `{dl_th:.2f}`, $\\tau={dl_exp.tau:.1e}$)\n"
            f"- **จังหวะที่ผิดคาดที่สุด:** ก้าวที่ `#{worst_step.position}` เกิด **`{worst_step.event}`** "
            f"($P = {worst_step.actual_prob:.2e}$)\n"
            f"- **สิ่งที่ระบบปกติคาดว่าควรเกิดแทน:** `{expected_preview}`"
        )

    tab_log, tab_attn, tab_dl, tab_bench = st.tabs([
        "📜 ไฮไลต์บรรทัด Log ต้องสงสัย",
        "🧠 กราฟ Transformer Attention",
        "🔮 กราฟ DeepLog Next-Event",
        "📊 ตารางอ้างอิงประสิทธิภาพโมเดล",
    ])

    with tab_log:
        st.caption(
            "แถบสีแดง/ส้ม = บรรทัดที่ Transformer ให้น้ำหนัก Attention สูง (≥ 2.0x) หรือ DeepLog ชี้ว่าผิดไปจากพฤติกรรมปกติ (P < tau)"
        )
        html_block = render_highlighted_log_html(
            events=target_session.events,
            raw_lines=target_session.raw_lines,
            templates=parser.templates,
            tf_exp=tf_exp,
            dl_exp=dl_exp,
        )
        st.markdown(html_block, unsafe_allow_html=True)

    with tab_attn:
        fig_lift = plot_attention_lifts(tf_exp)
        st.pyplot(fig_lift, width="stretch")
        if st.checkbox("แสดงมุมมองแยกทั้ง 4 Attention Heads (Multi-Head Specialist View)", value=False):
            fig_heads = plot_multihead_heatmap(tf_exp)
            st.pyplot(fig_heads, width="stretch")

    with tab_dl:
        fig_dl = plot_deeplog_steps(dl_exp)
        st.pyplot(fig_dl, width="stretch")
        dl_table = pd.DataFrame([
            {
                "Step #": s.position,
                "Actual Event": s.event,
                "Template": parser.format_template(s.event, 65),
                "P(Actual)": f"{s.actual_prob:.2e}" if s.actual_prob < 0.01 else f"{s.actual_prob:.3f}",
                "Status": "⚠️ Unexpected (< tau)" if s.is_flagged else "✅ Normal",
                "Top-3 Expected by Normal Baseline": ", ".join(f"{e} ({p:.0%})" for e, p in s.top_expected),
            }
            for s in dl_exp.steps
        ])
        st.dataframe(dl_table, width="stretch", hide_index=True)

    with tab_bench:
        st.markdown("**ผลเปรียบเทียบมาตรฐานบนชุดทดสอบเต็ม (HDFS 86,260 sessions & BGL 35,610 windows):**")
        b_col1, b_col2 = st.columns(2)
        hdfs_bench = ROOT_DIR / "results" / "metrics" / "comparison_hdfs.csv"
        bgl_bench = ROOT_DIR / "results" / "metrics" / "comparison_bgl.csv"
        if hdfs_bench.exists():
            with b_col1:
                st.markdown("##### HDFS Test Set (86,260 sessions)")
                st.dataframe(pd.read_csv(hdfs_bench), width="stretch", hide_index=True)
        if bgl_bench.exists():
            with b_col2:
                st.markdown("##### BGL Test Set (35,610 future windows)")
                st.dataframe(pd.read_csv(bgl_bench), width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
