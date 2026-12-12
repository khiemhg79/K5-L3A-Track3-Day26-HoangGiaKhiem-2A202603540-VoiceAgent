"""Đo latency tự động (bài nâng cao C).

Trong lúc chạy, ``bot.py`` gắn ``UserBotLatencyObserver`` của Pipecat vào pipeline. Observer đo
từ lúc người dùng thật sự ngừng nói (``VADUserStoppedSpeakingFrame`` trừ ``stop_secs``) đến lúc
bot bắt đầu nói (``BotStartedSpeakingFrame``). Mỗi lượt được ghi vào transcript JSONL::

    {"role": "latency", "secs": 1.234, ...}
    {"role": "latency_breakdown", "ttfb": {"OpenAILLMService#0": 0.41, ...},
     "parts": [{"label": "transcription", "secs": 0.3}, ...], ...}

Phần dưới đây thuần Python (không import Pipecat) để test offline và để lệnh
``voice-agent latency logs/transcript-*.jsonl`` in trung bình, p50, p90.
"""

from __future__ import annotations

import glob
import json
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LATENCY_ROLE = "latency"
BREAKDOWN_ROLE = "latency_breakdown"
SESSION_ROLE = "session"

# "OpenAILLMService#0" -> "OpenAILLMService": gom TTFB theo loại service, bỏ số thứ tự.
_INSTANCE_SUFFIX = re.compile(r"#\d+$")


def percentile(values: list[float], p: float) -> float:
    """Percentile kiểu nearest-rank (p trong [0, 100]). Danh sách rỗng -> NaN."""
    if not values:
        return math.nan
    if not 0 <= p <= 100:
        raise ValueError("p phải nằm trong [0, 100]")
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


@dataclass
class LatencyReport:
    """Tổng hợp latency của một hoặc nhiều file transcript."""

    label: str
    latencies: list[float] = field(default_factory=list)
    ttfb: dict[str, list[float]] = field(default_factory=dict)
    user_turns: int = 0
    bot_interrupted: int = 0
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.latencies)

    @property
    def mean(self) -> float:
        return sum(self.latencies) / len(self.latencies) if self.latencies else math.nan

    @property
    def p50(self) -> float:
        return percentile(self.latencies, 50)

    @property
    def p90(self) -> float:
        return percentile(self.latencies, 90)

    def ttfb_means(self) -> dict[str, float]:
        return {name: sum(v) / len(v) for name, v in sorted(self.ttfb.items()) if v}

    def merge(self, other: LatencyReport) -> None:
        self.latencies.extend(other.latencies)
        for name, values in other.ttfb.items():
            self.ttfb.setdefault(name, []).extend(values)
        self.user_turns += other.user_turns
        self.bot_interrupted += other.bot_interrupted


def breakdown_record(breakdown: Any) -> dict[str, Any]:
    """Chuyển ``LatencyBreakdown`` của Pipecat thành dict gọn để ghi JSONL."""
    return {
        "measured_from": str(getattr(breakdown, "measured_from", "") or ""),
        "total_secs": round(float(getattr(breakdown, "total_secs", 0.0)), 3),
        "ttfb": {m.processor: round(m.duration_secs, 3) for m in breakdown.ttfb},
        "parts": [
            {"label": c.label, "owner": c.owner, "secs": round(c.duration_secs, 3)}
            for c in breakdown.contributions
        ],
        "tools": [
            {"name": f.function_name, "secs": round(f.duration_secs, 3)}
            for f in breakdown.function_calls
        ],
    }


def report_from_rows(rows: Iterable[Mapping[str, Any]], label: str) -> LatencyReport:
    report = LatencyReport(label=label)
    for row in rows:
        role = row.get("role")
        if role == LATENCY_ROLE and isinstance(row.get("secs"), (int, float)):
            report.latencies.append(float(row["secs"]))
        elif role == BREAKDOWN_ROLE:
            for processor, secs in (row.get("ttfb") or {}).items():
                name = _INSTANCE_SUFFIX.sub("", processor)
                report.ttfb.setdefault(name, []).append(float(secs))
        elif role == "user":
            report.user_turns += 1
        elif role == "assistant" and row.get("interrupted"):
            report.bot_interrupted += 1
        elif role == SESSION_ROLE:
            report.config = dict(row.get("config") or {})
    return report


def read_rows(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue  # dòng ghi dở (bot bị tắt giữa chừng) thì bỏ qua
    return rows


def expand_paths(patterns: Iterable[str]) -> list[Path]:
    """Tự mở rộng glob vì PowerShell không làm việc này như bash."""
    paths: list[Path] = []
    for pattern in patterns:
        matches = sorted(glob.glob(pattern)) if glob.has_magic(pattern) else [pattern]
        paths.extend(Path(m) for m in matches)
    return paths


def format_report(report: LatencyReport) -> str:
    def s(x: float) -> str:
        return "-" if math.isnan(x) else f"{x:.2f}s"

    lines = [
        f"{report.label}: {report.count} lượt đo | TB {s(report.mean)} | p50 {s(report.p50)}"
        f" | p90 {s(report.p90)} | lượt người dùng {report.user_turns}"
        f" | bot bị ngắt {report.bot_interrupted}"
    ]
    if report.config:
        lines.append("    cấu hình: " + ", ".join(f"{k}={v}" for k, v in report.config.items()))
    ttfb = report.ttfb_means()
    if ttfb:
        lines.append("    TTFB TB: " + ", ".join(f"{k} {v:.2f}s" for k, v in ttfb.items()))
    return "\n".join(lines)
