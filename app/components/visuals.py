"""Reusable visualization and safe HTML log-highlighting helpers for the SOC dashboard."""
import html
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
import numpy as np

from src.models.explainer import DeepLogExplanation, TransformerExplanation


def plot_attention_lifts(explanation: TransformerExplanation) -> Figure:
    """Plot per-position [CLS] attention lift (weight * L) for a single session."""
    n_events = len(explanation.events)
    positions = np.arange(1, n_events + 1)
    lifts = explanation.lifts
    colors = ["#d9383a" if val >= 2.0 else ("#f08c2e" if val >= 1.2 else "#4a7bd0") for val in lifts]

    fig = Figure(figsize=(min(12.0, max(6.5, n_events * 0.34)), 3.2))
    ax = fig.subplots()
    ax.bar(positions, lifts, color=colors, width=0.72, edgecolor="white", linewidth=0.6)
    ax.axhline(1.0, color="#6b7280", linestyle="--", linewidth=1.0, label="Uniform average (1.0x)")
    ax.set_xticks(positions)
    ax.set_xticklabels(
        [f"{pos}\n{ev}" for pos, ev in zip(positions, explanation.events)],
        fontsize=7.5 if n_events <= 28 else 6.0,
        rotation=0 if n_events <= 22 else 45,
    )
    ax.set_ylabel("Attention Lift (x avg)")
    ax.set_xlabel("Position & Event ID in Session")
    ax.set_title("Transformer Last-Layer [CLS] Attention Lift per Event", loc="left", fontsize=10.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=True, fontsize=8)
    fig.tight_layout()
    return fig


def plot_multihead_heatmap(explanation: TransformerExplanation) -> Figure:
    """Plot per-head [CLS] attention weights (num_heads x L) to show head specialization."""
    heads, n_events = explanation.head_weights.shape
    head_lifts = explanation.head_weights * n_events

    fig = Figure(figsize=(min(12.0, max(6.5, n_events * 0.34)), 2.5))
    ax = fig.subplots()
    im = ax.imshow(head_lifts, aspect="auto", cmap="YlOrRd", vmin=0.0, vmax=max(2.5, float(head_lifts.max())))
    ax.set_yticks(range(heads))
    ax.set_yticklabels([f"Head {h + 1}" for h in range(heads)], fontsize=8.5)
    ax.set_xticks(range(n_events))
    ax.set_xticklabels(explanation.events, fontsize=7.5 if n_events <= 28 else 6.0,
                       rotation=0 if n_events <= 22 else 45)
    ax.set_xlabel("Event Sequence")
    ax.set_title("Multi-Head [CLS] Attention Lift (4 Specialist Heads)", loc="left", fontsize=10)
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Lift (x)", fontsize=8)
    fig.tight_layout()
    return fig


def plot_deeplog_steps(explanation: DeepLogExplanation) -> Figure:
    """Plot DeepLog step-by-step surprise (-log10 P(actual)) against threshold (-log10 tau)."""
    steps = explanation.steps
    n_steps = len(steps)
    positions = np.arange(1, n_steps + 1)
    surprise = np.array([-np.log10(max(s.actual_prob, 1e-12)) for s in steps])
    th_line = float(-np.log10(max(explanation.tau, 1e-12)))
    colors = ["#d9383a" if s.is_flagged else "#16a34a" for s in steps]

    fig = Figure(figsize=(min(12.0, max(6.5, n_steps * 0.34)), 3.2))
    ax = fig.subplots()
    ax.bar(positions, surprise, color=colors, width=0.72, edgecolor="white", linewidth=0.6)
    ax.axhline(th_line, color="#dc2626", linestyle="--", linewidth=1.2,
               label=f"Anomaly threshold (-log10 tau = {th_line:.2f})")
    ax.set_xticks(positions)
    ax.set_xticklabels(
        [f"{s.position}\n{s.event}" for s in steps],
        fontsize=7.5 if n_steps <= 28 else 6.0,
        rotation=0 if n_steps <= 22 else 45,
    )
    ax.set_ylabel("Surprise: -log10 P(actual)")
    ax.set_xlabel("Step & Actual Event (including <EOS> if enabled)")
    ax.set_title("DeepLog Step-by-Step Surprise Score (Red = Unexpected Transition, P < tau)", loc="left", fontsize=10.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=True, fontsize=8)
    fig.tight_layout()
    return fig


def render_highlighted_log_html(
    events: List[str],
    raw_lines: List[str],
    templates: Dict[str, str],
    tf_exp: Optional[TransformerExplanation],
    dl_exp: Optional[DeepLogExplanation],
) -> str:
    """Build an escaped, color-highlighted HTML log table combining Attention Lift and DeepLog flags."""
    rows_html: List[str] = []
    max_shown = len(events)

    for idx in range(max_shown):
        ev = events[idx]
        raw = raw_lines[idx] if idx < len(raw_lines) else templates.get(ev, "<Unseen event template>")
        lift_val = float(tf_exp.lifts[idx]) if (tf_exp is not None and idx < len(tf_exp.lifts)) else 0.0
        dl_flagged = bool(dl_exp.steps[idx].is_flagged) if (dl_exp is not None and idx < len(dl_exp.steps)) else False
        dl_prob = float(dl_exp.steps[idx].actual_prob) if (dl_exp is not None and idx < len(dl_exp.steps)) else 1.0

        # Background highlight intensity from attention lift and DeepLog violation
        if dl_flagged and lift_val >= 2.0:
            bg, border = "#fee2e2", "#dc2626"
        elif lift_val >= 2.0 or dl_flagged:
            bg, border = "#ffedd5", "#ea580c"
        elif lift_val >= 1.25:
            bg, border = "#fef9c3", "#ca8a04"
        else:
            bg, border = "#f8fafc", "#cbd5e1"

        badges: List[str] = []
        if tf_exp is not None and idx < len(tf_exp.lifts):
            badges.append(f"Attn {lift_val:.1f}x")
        if dl_exp is not None and idx < len(dl_exp.steps):
            flag_mark = "⚠️ " if dl_flagged else ""
            badges.append(f"{flag_mark}P={dl_prob:.1e}" if dl_prob < 0.01 else f"P={dl_prob:.2f}")

        badge_str = " · ".join(badges)
        rows_html.append(
            f"<div style='background:{bg}; border-left:4px solid {border}; padding:6px 10px; "
            f"margin-bottom:4px; border-radius:4px; font-family:monospace; font-size:12.5px; color:#0f172a;'>"
            f"<span style='color:#64748b; font-weight:600;'>#{idx + 1:02d}</span> "
            f"<span style='background:#e2e8f0; color:#1e293b; padding:1px 6px; border-radius:3px; font-weight:700;'>"
            f"{html.escape(ev)}</span> "
            f"<span style='color:#b45309; font-size:11.5px;'>[{html.escape(badge_str)}]</span><br/>"
            f"<span style='color:#1e293b; word-break:break-all;'>{html.escape(raw)}</span>"
            f"</div>"
        )

    # If DeepLog flagged <EOS> (silent early session termination!), append an explicit banner row
    if dl_exp is not None and len(dl_exp.steps) > len(events):
        eos_step = dl_exp.steps[-1]
        if eos_step.event == "<EOS>" and eos_step.is_flagged:
            rows_html.append(
                f"<div style='background:#fee2e2; border-left:4px solid #dc2626; padding:6px 10px; "
                f"margin-bottom:4px; border-radius:4px; font-family:monospace; font-size:12.5px; color:#7f1d1d;'>"
                f"<strong>#{eos_step.position:02d} &lt;EOS&gt; [⚠️ P={eos_step.actual_prob:.1e} &lt; tau]</strong> — "
                f"Session จบลงกลางคันก่อนครบขั้นตอนปกติ (Unexpected Early Termination)!"
                f"</div>"
            )

    return "\n".join(rows_html)
