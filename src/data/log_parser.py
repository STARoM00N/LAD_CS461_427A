"""Read-only Drain3 log parsing and session/window builder for the LogSentinel app.

Supports both raw ``.log`` text (HDFS grouped by ``block_id``; BGL grouped into 20-line windows)
and pre-parsed ``.csv`` files (``BlockId``/``WindowId``, ``Sequence``[, ``Label``]).
The saved Drain3 checkpoint is copied to a temporary directory before loading so the original binary
in ``checkpoints/`` is never mutated.
"""
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import tempfile
from typing import Dict, List, Optional, Tuple

import pandas as pd
from drain3 import TemplateMiner
from drain3.file_persistence import FilePersistence
from drain3.masking import MaskingInstruction
from drain3.template_miner_config import TemplateMinerConfig

BGL_WINDOW_LINES = 20

HDFS_LINE_RE = re.compile(r"^\d{6}\s+\d{6}\s+\d+\s+\w+\s+\S+:\s+(?P<content>.+)$")
HDFS_BLOCK_RE = re.compile(r"blk_-?\d+")
BGL_LINE_RE = re.compile(
    r"^(\S+)\s+.*?\s+(?:RAS|NULL)\s+\S+\s+(?:INFO|FATAL|ERROR|WARNING|SEVERE|FAILURE)\s*(.*)$"
)


@dataclass
class ParsedSession:
    """One parsed log session (HDFS block) or fixed window (BGL) ready for model inference."""

    session_id: str
    events: List[str]
    raw_lines: List[str]
    label: Optional[int] = None

    @property
    def sequence(self) -> str:
        """Space-separated Event IDs (e.g. 'E5 E22 E11')."""
        return " ".join(self.events)


def _build_drain_config(system: str) -> TemplateMinerConfig:
    """Return Drain3 masking configuration matching the notebook training pipeline."""
    config = TemplateMinerConfig()
    if system.upper() == "HDFS":
        config.masking_instructions = [
            MaskingInstruction(r"blk_-?\d+", "BLK"),
            MaskingInstruction(r"(\d{1,3}\.){3}\d{1,3}(:\d+)?", "IP"),
            MaskingInstruction(r"\b\d+\b", "NUM"),
        ]
    elif system.upper() == "BGL":
        config.masking_instructions = [
            MaskingInstruction(r"R\d{2}-M\d-[0-9A-Za-z:_-]+", "NODE"),
            MaskingInstruction(r"0x[0-9a-fA-F]+", "HEX"),
            MaskingInstruction(r"\b(?=[0-9a-fA-F]*[a-fA-F])(?=[0-9a-fA-F]*\d)[0-9a-fA-F]{8,}\b", "HEX"),
            MaskingInstruction(r"(\d{1,3}\.){3}\d{1,3}(:\d+)?", "IP"),
            MaskingInstruction(r"\b\d+\b", "NUM"),
        ]
    else:
        raise ValueError(f"Unsupported system profile: {system}")
    config.profiling_enabled = False
    return config


class LogParserEngine:
    """Read-only Drain3 wrapper that converts raw logs or CSV tables into ParsedSession objects."""

    def __init__(self, checkpoint_dir: Path, system: str = "HDFS") -> None:
        self.system = system.upper()
        state_name = "drain3_hdfs.bin" if self.system == "HDFS" else "drain3_bgl.bin"
        state_path = checkpoint_dir / state_name
        if not state_path.exists():
            raise FileNotFoundError(f"Missing Drain3 checkpoint: {state_path}")

        with tempfile.TemporaryDirectory() as tmp_dir:
            copy_path = Path(tmp_dir) / state_name
            shutil.copy(state_path, copy_path)
            self.miner = TemplateMiner(FilePersistence(str(copy_path)), _build_drain_config(self.system))
        self.templates: Dict[str, str] = {
            f"E{cluster.cluster_id}": cluster.get_template()
            for cluster in self.miner.drain.clusters
        }

    def format_template(self, event_id: str, max_width: int = 85) -> str:
        """Return 'E5: <template>' shortened cleanly for tables and alerts."""
        if event_id == "<EOS>":
            return "<EOS>: End of session (terminated early if unexpected)"
        text = self.templates.get(event_id, "<Unseen event template>")
        clipped = f"{text[:max_width]}…" if len(text) > max_width else text
        return f"{event_id}: {clipped}"

    def match_content(self, content: str) -> str:
        """Match a single log content string against frozen Drain3 clusters without mutating state."""
        cluster = self.miner.match(content, full_search_strategy="never")
        return f"E{cluster.cluster_id}" if cluster is not None else "<UNK>"

    def parse_raw_text(self, raw_text: str) -> Tuple[List[ParsedSession], Dict[str, int]]:
        """Parse raw .log lines into sessions (HDFS by block_id; BGL by 20-line windows)."""
        lines = [ln.strip("\r") for ln in raw_text.splitlines() if ln.strip()]
        if self.system == "HDFS":
            return self._parse_hdfs_lines(lines)
        return self._parse_bgl_lines(lines)

    def _parse_hdfs_lines(self, lines: List[str]) -> Tuple[List[ParsedSession], Dict[str, int]]:
        grouped_events: Dict[str, List[str]] = defaultdict(list)
        grouped_raw: Dict[str, List[str]] = defaultdict(list)
        parsed_count, skipped_count, unk_count = 0, 0, 0

        for line in lines:
            header_match = HDFS_LINE_RE.match(line.strip())
            content = header_match.group("content") if header_match else line.strip()
            blocks = list(dict.fromkeys(HDFS_BLOCK_RE.findall(content)))
            if not blocks:
                skipped_count += 1
                continue
            event_id = self.match_content(content)
            if event_id == "<UNK>":
                unk_count += 1
            parsed_count += 1
            for blk in blocks:
                grouped_events[blk].append(event_id)
                grouped_raw[blk].append(line)

        sessions = [
            ParsedSession(session_id=blk, events=evs, raw_lines=grouped_raw[blk], label=None)
            for blk, evs in grouped_events.items()
        ]
        stats = {
            "total_lines": len(lines),
            "parsed_lines": parsed_count,
            "skipped_lines": skipped_count,
            "unseen_events": unk_count,
            "sessions": len(sessions),
        }
        return sessions, stats

    def _parse_bgl_lines(self, lines: List[str]) -> Tuple[List[ParsedSession], Dict[str, int]]:
        events: List[str] = []
        kept_raw: List[str] = []
        line_labels: List[Optional[int]] = []
        unk_count = 0

        for line in lines:
            match = BGL_LINE_RE.match(line)
            if match is not None:
                tag, body = match.group(1), match.group(2).strip() or "<EMPTY>"
                label_val: Optional[int] = 0 if tag == "-" else 1
            else:
                body = line.strip() or "<EMPTY>"
                label_val = None
            event_id = self.match_content(body)
            if event_id == "<UNK>":
                unk_count += 1
            events.append(event_id)
            kept_raw.append(line)
            line_labels.append(label_val)

        sessions: List[ParsedSession] = []
        if 0 < len(events) < BGL_WINDOW_LINES:
            has_all_labels = all(lbl is not None for lbl in line_labels)
            win_label = int(any(line_labels)) if has_all_labels else None
            sessions.append(ParsedSession("W000000", events, kept_raw, win_label))
        else:
            n_windows = len(events) // BGL_WINDOW_LINES
            for idx in range(n_windows):
                s, e = idx * BGL_WINDOW_LINES, (idx + 1) * BGL_WINDOW_LINES
                chunk_labels = line_labels[s:e]
                has_all_labels = all(lbl is not None for lbl in chunk_labels)
                win_label = int(any(chunk_labels)) if has_all_labels else None
                sessions.append(ParsedSession(f"W{idx:06d}", events[s:e], kept_raw[s:e], win_label))

        stats = {
            "total_lines": len(lines),
            "parsed_lines": len(sessions) * BGL_WINDOW_LINES if len(events) >= BGL_WINDOW_LINES else len(events),
            "skipped_lines": len(events) % BGL_WINDOW_LINES if len(events) >= BGL_WINDOW_LINES else 0,
            "unseen_events": unk_count,
            "sessions": len(sessions),
        }
        return sessions, stats

    def parse_csv_dataframe(self, frame: pd.DataFrame) -> Tuple[List[ParsedSession], Dict[str, int]]:
        """Convert a processed CSV DataFrame (with Sequence column) into ParsedSession objects."""
        if "Sequence" not in frame.columns:
            raise ValueError("CSV file must contain a 'Sequence' column (space-separated Event IDs).")

        id_col = next((c for c in ("BlockId", "WindowId", "SessionId", "id") if c in frame.columns), None)
        has_label = "Label" in frame.columns
        sessions: List[ParsedSession] = []
        total_events, unk_count = 0, 0

        for row_idx, row in frame.iterrows():
            sid = str(row[id_col]) if id_col is not None else f"S{int(row_idx):05d}"
            evs = [ev for ev in str(row["Sequence"]).split() if ev]
            raw_preview = [f"[{ev}] {self.templates.get(ev, '<Unseen event template>')}" for ev in evs]
            unk_count += sum(ev not in self.templates for ev in evs)
            total_events += len(evs)
            lbl: Optional[int] = None
            if has_label and pd.notna(row["Label"]):
                raw_lbl = str(row["Label"]).strip().lower()
                lbl = 1 if raw_lbl in ("1", "anomaly", "true") else 0
            sessions.append(ParsedSession(session_id=sid, events=evs, raw_lines=raw_preview, label=lbl))

        stats = {
            "total_lines": total_events,
            "parsed_lines": total_events,
            "skipped_lines": 0,
            "unseen_events": unk_count,
            "sessions": len(sessions),
        }
        return sessions, stats
