"""Load saved LogSentinel checkpoints and score sessions with a common interface.

Every scorer returns an *anomaly score* where higher means more suspicious, plus the decision threshold on
that same scale, so models with different outputs (probabilities vs. next-event likelihoods) can be compared.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

import numpy as np
import torch
from torch.nn.utils.rnn import pad_sequence

from .networks import (CLS_ID, EOS_ID, PAD_ID, UNK_ID, DeepLogLSTM, SessionLSTM,
                       TransformerClassifier)


@dataclass
class LoadedModel:
    """A checkpoint ready for scoring: the network, its vocabulary and its decision threshold."""

    name: str
    kind: str                     # "lstm" | "transformer" | "deeplog"
    model: torch.nn.Module
    event_to_id: Dict[str, int]
    threshold: float              # on the anomaly-score scale returned by score_sessions()
    extra: Dict = field(default_factory=dict)


def _load(path: Path) -> Dict:
    """Load a checkpoint dictionary onto the CPU."""
    return torch.load(path, map_location="cpu", weights_only=False)


def load_lstm(path: Path) -> LoadedModel:
    """Load the supervised session LSTM (notebook 04)."""
    ck = _load(path)
    model = SessionLSTM(len(ck["event_to_id"]), ck["embedding_dim"], ck["hidden_dim"], ck["num_layers"], ck["dropout"])
    model.load_state_dict(ck["model_state_dict"])
    return LoadedModel("Supervised LSTM", "lstm", model.eval(), ck["event_to_id"], float(ck["threshold"]))


def load_transformer(path: Path) -> LoadedModel:
    """Load the Transformer encoder classifier (notebook 05)."""
    ck = _load(path)
    hp = ck["hyperparameters"]
    model = TransformerClassifier(len(ck["event_to_id"]), hp["d_model"], hp["num_heads"], hp["num_layers"],
                                  hp["ff_dim"], hp["dropout"], hp["max_len"])
    model.load_state_dict(ck["model_state_dict"])
    return LoadedModel("Transformer", "transformer", model.eval(), ck["event_to_id"], float(ck["threshold"]),
                       {"max_len": hp["max_len"]})


def load_deeplog(path: Path, tau: float) -> LoadedModel:
    """Load DeepLog (notebook 04b). Its score is -log(min P(actual event)); threshold = -log(tau)."""
    ck = _load(path)
    model = DeepLogLSTM(ck["vocab_size"])
    model.load_state_dict(ck["model_state_dict"])
    return LoadedModel("DeepLog", "deeplog", model.eval(), ck["event_to_id"], float(-np.log(tau)),
                       {"window_size": ck["window_size"], "use_eos": ck.get("use_eos", False)})


def _encode(sequence: str, event_to_id: Dict[str, int]) -> List[int]:
    """Map event names to ids, unseen events -> UNK."""
    return [event_to_id.get(event, UNK_ID) for event in str(sequence).split()]


@torch.no_grad()
def score_sessions(loaded: LoadedModel, sequences: List[str], batch_size: int = 1024) -> np.ndarray:
    """Return one anomaly score per session (higher = more anomalous)."""
    encoded = [_encode(s, loaded.event_to_id) for s in sequences]
    if loaded.kind == "deeplog":
        return _deeplog_scores(loaded, encoded)
    scores = []
    for start in range(0, len(encoded), batch_size):
        chunk = encoded[start:start + batch_size]
        if loaded.kind == "lstm":
            tensors = [torch.tensor(ids or [UNK_ID]) for ids in chunk]
            lengths = torch.tensor([len(t) for t in tensors])
            logits = loaded.model(pad_sequence(tensors, batch_first=True, padding_value=PAD_ID), lengths)
        else:
            tensors = [torch.tensor([CLS_ID] + ids[: loaded.extra["max_len"]]) for ids in chunk]
            inputs = pad_sequence(tensors, batch_first=True, padding_value=PAD_ID)
            logits = loaded.model(inputs, inputs.eq(PAD_ID))
        scores.append(torch.sigmoid(logits).numpy())
    return np.concatenate(scores).astype(np.float64)


def _deeplog_scores(loaded: LoadedModel, encoded: List[List[int]], batch_size: int = 8192) -> np.ndarray:
    """-log of the lowest probability DeepLog assigns to an event that actually happened in each session."""
    window = loaded.extra["window_size"]
    windows, targets, owners = [], [], []
    for index, ids in enumerate(encoded):
        ids = ids or [UNK_ID]
        ids = ids + [EOS_ID] if loaded.extra["use_eos"] else ids
        padded = [PAD_ID] * window + ids
        for position in range(len(ids)):
            windows.append(padded[position:position + window])
            targets.append(ids[position])
            owners.append(index)
    windows_t, targets_t = torch.tensor(windows), torch.tensor(targets)
    step_probs = []
    for start in range(0, len(windows_t), batch_size):
        probs = torch.softmax(loaded.model(windows_t[start:start + batch_size]), dim=-1)
        step_probs.append(probs.gather(1, targets_t[start:start + batch_size, None]).squeeze(1).numpy())
    min_probs = np.ones(len(encoded))
    np.minimum.at(min_probs, np.asarray(owners), np.concatenate(step_probs))
    return -np.log(min_probs + 1e-12)


def load_profile_models(root_dir: Path, system: str = "HDFS") -> Dict[str, LoadedModel]:
    """Load all trained deep learning checkpoints (Transformer, DeepLog, Supervised LSTM) for HDFS or BGL."""
    ckpt_dir = root_dir / "checkpoints"
    metric_dir = root_dir / "results" / "metrics"
    if system.upper() == "HDFS":
        tau = float(json.loads((metric_dir / "deeplog_next_event_eos_prob_hdfs.json").read_text())["best_tau"])
        return {
            "Transformer": load_transformer(ckpt_dir / "transformer_hdfs.pt"),
            "DeepLog": load_deeplog(ckpt_dir / "deeplog_next_event_eos_prob_hdfs.pt", tau),
            "Supervised LSTM": load_lstm(ckpt_dir / "lstm_deeplog_hdfs.pt"),
        }
    if system.upper() == "BGL":
        dl_ck = _load(ckpt_dir / "deeplog_bgl.pt")
        tau = float(dl_ck["best_tau"])
        return {
            "Transformer": load_transformer(ckpt_dir / "transformer_bgl.pt"),
            "DeepLog": load_deeplog(ckpt_dir / "deeplog_bgl.pt", tau),
            "Supervised LSTM": load_lstm(ckpt_dir / "lstm_bgl.pt"),
        }
    raise ValueError(f"Unsupported system profile: {system}")
