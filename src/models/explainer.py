"""Event-level explainability utilities for LogSentinel SOC triage.

Provides two complementary explanations on a single session:
1. Transformer [CLS] Self-Attention weights & attention lift (which events drove the supervised verdict).
2. DeepLog step-by-step next-event probabilities & expected top-3 candidates (which step violated normal behavior).
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import torch

from .loaders import LoadedModel
from .networks import CLS_ID, EOS_ID, PAD_ID, UNK_ID


@dataclass
class TransformerExplanation:
    """Per-event [CLS] attention explanation from the last Transformer encoder block."""

    probability: float
    threshold: float
    is_anomaly: bool
    events: List[str]
    weights: np.ndarray       # shape (L,), normalized to sum to 1.0
    lifts: np.ndarray         # shape (L,), weights * L (1.0 = uniform average)
    head_weights: np.ndarray  # shape (num_heads, L), normalized per head


@dataclass
class DeepLogStepDetail:
    """Next-event prediction detail for one position in a session."""

    position: int                           # 1-based step index
    event: str                              # actual event ID (or '<EOS>')
    actual_prob: float                      # P(actual event | window)
    neg_log_prob: float                     # -log(P + 1e-12)
    is_flagged: bool                        # True when actual_prob < tau
    top_expected: List[Tuple[str, float]]   # top-k (event_id, probability) expected by DeepLog


@dataclass
class DeepLogExplanation:
    """Step-by-step next-event anomaly explanation from DeepLog."""

    score: float
    threshold: float
    tau: float
    is_anomaly: bool
    min_prob: float
    worst_step_index: int     # 0-based index into steps
    steps: List[DeepLogStepDetail]


@torch.no_grad()
def explain_transformer_session(loaded: LoadedModel, sequence: str) -> TransformerExplanation:
    """Extract anomaly probability and last-layer [CLS] attention over events for one session."""
    if loaded.kind != "transformer":
        raise ValueError(f"Expected a transformer model, got {loaded.kind}")

    max_len = int(loaded.extra["max_len"])
    events = str(sequence).split()[:max_len] or ["<UNK>"]
    ids = [CLS_ID] + [loaded.event_to_id.get(ev, UNK_ID) for ev in events]

    inputs = torch.tensor([ids], dtype=torch.long)
    padding_mask = inputs.eq(PAD_ID)
    logits, attention_maps = loaded.model(inputs, padding_mask, return_attention=True)

    probability = float(torch.sigmoid(logits)[0])
    # Last layer shape: (batch=1, heads, seq_len=L+1, seq_len=L+1) -> [CLS] query row 0 over event keys 1..L
    raw_heads = attention_maps[-1][0, :, 0, 1:].cpu().numpy()
    head_sums = np.maximum(raw_heads.sum(axis=1, keepdims=True), 1e-12)
    head_weights = raw_heads / head_sums

    avg_raw = raw_heads.mean(axis=0)
    weights = avg_raw / max(float(avg_raw.sum()), 1e-12)
    lifts = weights * len(events)

    return TransformerExplanation(
        probability=probability,
        threshold=loaded.threshold,
        is_anomaly=probability >= loaded.threshold,
        events=events,
        weights=weights,
        lifts=lifts,
        head_weights=head_weights,
    )


@torch.no_grad()
def explain_deeplog_session(loaded: LoadedModel, sequence: str, top_k_expected: int = 3) -> DeepLogExplanation:
    """Compute per-step next-event probabilities and top expected candidates for one session."""
    if loaded.kind != "deeplog":
        raise ValueError(f"Expected a deeplog model, got {loaded.kind}")

    window_size = int(loaded.extra["window_size"])
    use_eos = bool(loaded.extra.get("use_eos", False))
    tau = float(np.exp(-loaded.threshold))
    id_to_event: Dict[int, str] = {idx: ev for ev, idx in loaded.event_to_id.items()}

    raw_events = str(sequence).split() or ["<UNK>"]
    step_labels = raw_events + (["<EOS>"] if use_eos else [])
    ids = [loaded.event_to_id.get(ev, UNK_ID) for ev in raw_events]
    if use_eos:
        ids = ids + [EOS_ID]

    padded = [PAD_ID] * window_size + ids
    windows = torch.tensor([padded[i:i + window_size] for i in range(len(ids))], dtype=torch.long)
    probs_matrix = torch.softmax(loaded.model(windows), dim=-1).cpu().numpy()

    steps: List[DeepLogStepDetail] = []
    for idx, (ev_label, target_id) in enumerate(zip(step_labels, ids)):
        row_probs = probs_matrix[idx]
        actual_p = float(row_probs[target_id])
        top_indices = np.argsort(row_probs)[::-1][:top_k_expected]
        expected = [(id_to_event.get(int(ti), f"ID_{ti}"), float(row_probs[ti])) for ti in top_indices]
        steps.append(DeepLogStepDetail(
            position=idx + 1,
            event=ev_label,
            actual_prob=actual_p,
            neg_log_prob=float(-np.log(actual_p + 1e-12)),
            is_flagged=actual_p < tau,
            top_expected=expected,
        ))

    actual_probs = np.array([s.actual_prob for s in steps], dtype=np.float64)
    worst_idx = int(np.argmin(actual_probs))
    min_prob = float(actual_probs[worst_idx])
    session_score = float(-np.log(min_prob + 1e-12))

    return DeepLogExplanation(
        score=session_score,
        threshold=loaded.threshold,
        tau=tau,
        is_anomaly=session_score > loaded.threshold,
        min_prob=min_prob,
        worst_step_index=worst_idx,
        steps=steps,
    )
