"""Neural network architectures used in LogSentinel.

These classes mirror the ones defined in the notebooks (04, 04b, 05) so that saved checkpoints can be
reloaded outside the notebooks (Week 6 comparison, Week 7 Streamlit app). Layer names must stay identical
to the notebook versions, otherwise ``load_state_dict`` will fail.
"""
import math
from typing import List, Optional, Tuple

import torch
from torch import nn
from torch.nn.utils.rnn import pack_padded_sequence

PAD_ID = 0
UNK_ID = 1
CLS_ID = 2  # Transformer vocabulary (05)
EOS_ID = 2  # DeepLog vocabulary when use_eos=True (04b)


class SessionLSTM(nn.Module):
    """Supervised session-level LSTM classifier (notebook 04): one anomaly logit per session."""

    def __init__(self, vocabulary_size: int, embedding_dim: int, hidden_dim: int,
                 num_layers: int, dropout: float) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocabulary_size, embedding_dim, padding_idx=PAD_ID)
        self.lstm = nn.LSTM(embedding_dim, hidden_dim, num_layers=num_layers,
                            batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.classifier = nn.Linear(hidden_dim, 1)

    def forward(self, inputs: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        """Return one raw anomaly logit per padded input session."""
        packed = pack_padded_sequence(self.embedding(inputs), lengths.cpu(), batch_first=True, enforce_sorted=False)
        _, (hidden, _) = self.lstm(packed)
        return self.classifier(hidden[-1]).squeeze(1)


class PositionalEncoding(nn.Module):
    """Fixed sinusoidal position signatures added to event embeddings (notebook 05)."""

    def __init__(self, d_model: int, max_len: int, dropout: float) -> None:
        super().__init__()
        position = torch.arange(max_len).unsqueeze(1)
        frequency = torch.exp(torch.arange(0, d_model, 2) * (-math.log(10000.0) / d_model))
        table = torch.zeros(max_len, d_model)
        table[:, 0::2] = torch.sin(position * frequency)
        table[:, 1::2] = torch.cos(position * frequency)
        self.register_buffer("table", table.unsqueeze(0))
        self.dropout = nn.Dropout(dropout)

    def forward(self, embeddings: torch.Tensor) -> torch.Tensor:
        """Add position signatures to a (batch, length, d_model) tensor."""
        return self.dropout(embeddings + self.table[:, : embeddings.size(1)])


class EncoderBlock(nn.Module):
    """One Transformer encoder layer that can also return its attention weights (notebook 05)."""

    def __init__(self, d_model: int, num_heads: int, ff_dim: int, dropout: float) -> None:
        super().__init__()
        self.attention = nn.MultiheadAttention(d_model, num_heads, dropout=dropout, batch_first=True)
        self.feed_forward = nn.Sequential(
            nn.Linear(d_model, ff_dim), nn.GELU(), nn.Dropout(dropout), nn.Linear(ff_dim, d_model))
        self.norm_attention = nn.LayerNorm(d_model)
        self.norm_feed_forward = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor, padding_mask: torch.Tensor, need_weights: bool = False
                ) -> Tuple[torch.Tensor, Optional[torch.Tensor]]:
        """Return updated event vectors and, if requested, per-head attention (batch, heads, L, L)."""
        attended, weights = self.attention(x, x, x, key_padding_mask=padding_mask,
                                           need_weights=need_weights, average_attn_weights=False)
        x = self.norm_attention(x + self.dropout(attended))
        x = self.norm_feed_forward(x + self.dropout(self.feed_forward(x)))
        return x, weights


class TransformerClassifier(nn.Module):
    """Session-level anomaly classifier that reads the [CLS] token output (notebook 05)."""

    def __init__(self, vocab_size: int, d_model: int, num_heads: int, num_layers: int,
                 ff_dim: int, dropout: float, max_len: int) -> None:
        super().__init__()
        self.d_model = d_model
        self.embedding = nn.Embedding(vocab_size, d_model, padding_idx=PAD_ID)
        self.positional = PositionalEncoding(d_model, max_len + 1, dropout)
        self.blocks = nn.ModuleList(EncoderBlock(d_model, num_heads, ff_dim, dropout) for _ in range(num_layers))
        self.classifier = nn.Linear(d_model, 1)

    def forward(self, inputs: torch.Tensor, padding_mask: torch.Tensor, return_attention: bool = False):
        """Return anomaly logits, plus per-layer attention maps if requested."""
        x = self.positional(self.embedding(inputs) * math.sqrt(self.d_model))
        attention_maps: List[torch.Tensor] = []
        for block in self.blocks:
            x, weights = block(x, padding_mask, need_weights=return_attention)
            if return_attention:
                attention_maps.append(weights)
        logits = self.classifier(x[:, 0]).squeeze(-1)
        return (logits, attention_maps) if return_attention else logits


class DeepLogLSTM(nn.Module):
    """DeepLog next-event predictor (notebook 04b): window of past events -> logits over the vocabulary."""

    def __init__(self, vocabulary_size: int, embedding_dim: int = 32, hidden_dim: int = 64,
                 num_layers: int = 2, dropout: float = 0.2) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocabulary_size, embedding_dim, padding_idx=PAD_ID)
        self.lstm = nn.LSTM(embedding_dim, hidden_dim, num_layers=num_layers, batch_first=True,
                            dropout=dropout if num_layers > 1 else 0.0)
        self.fc = nn.Linear(hidden_dim, vocabulary_size)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Return next-event logits of shape (batch, vocabulary_size)."""
        lstm_out, _ = self.lstm(self.embedding(x))
        return self.fc(lstm_out[:, -1, :])
