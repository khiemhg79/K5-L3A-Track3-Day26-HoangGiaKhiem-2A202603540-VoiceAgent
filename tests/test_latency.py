from __future__ import annotations

import json
import math
from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.config import load_config
from voice_agent.latency import (
    BREAKDOWN_ROLE,
    LATENCY_ROLE,
    breakdown_record,
    expand_paths,
    percentile,
    read_rows,
    report_from_rows,
)
from voice_agent.transcript import TranscriptLogger


def test_percentile_nearest_rank():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 50) == 5.0
    assert percentile(values, 90) == 9.0
    assert percentile(values, 100) == 10.0
    assert percentile([0.7], 90) == 0.7
    assert math.isnan(percentile([], 50))
    with pytest.raises(ValueError):
        percentile(values, 101)


def test_report_aggregates_latency_ttfb_and_interruptions():
    rows = [
        {"role": "session", "config": {"vad_stop_secs": 0.6}},
        {"role": "user", "text": "a"},
        {"role": LATENCY_ROLE, "secs": 1.0},
        {"role": BREAKDOWN_ROLE, "ttfb": {"OpenAILLMService#0": 0.4, "OpenAISTTService#0": 0.2}},
        {"role": "assistant", "text": "b", "interrupted": True},
        {"role": "user", "text": "c"},
        {"role": LATENCY_ROLE, "secs": 2.0},
        {"role": BREAKDOWN_ROLE, "ttfb": {"OpenAILLMService#1": 0.6}},
        {"role": "assistant", "text": "d", "interrupted": False},
    ]
    report = report_from_rows(rows, "x")
    assert report.count == 2 and report.mean == 1.5
    assert report.user_turns == 2 and report.bot_interrupted == 1
    assert report.config == {"vad_stop_secs": 0.6}
    assert report.ttfb_means() == {"OpenAILLMService": 0.5, "OpenAISTTService": 0.2}


def test_breakdown_record_from_pipecat_like_object():
    breakdown = SimpleNamespace(
        measured_from="user_silence",
        total_secs=1.23456,
        ttfb=[SimpleNamespace(processor="OpenAILLMService#0", duration_secs=0.41234)],
        contributions=[SimpleNamespace(label="LLM inference", owner="llm", duration_secs=0.5)],
        function_calls=[SimpleNamespace(function_name="search_knowledge", duration_secs=0.001)],
    )
    rec = breakdown_record(breakdown)
    assert rec["total_secs"] == 1.235
    assert rec["ttfb"] == {"OpenAILLMService#0": 0.412}
    assert rec["parts"][0]["label"] == "LLM inference"
    assert rec["tools"] == [{"name": "search_knowledge", "secs": 0.001}]


def test_transcript_record_and_partial_lines(tmp_path):
    log = TranscriptLogger("s1", log_dir=tmp_path)
    log.record(LATENCY_ROLE, secs=0.9)
    with log.path.open("a", encoding="utf-8") as fh:
        fh.write('{"role": "latency", "se')  # dòng ghi dở khi tắt bot
    rows = read_rows(log.path)
    assert rows == [{"ts": rows[0]["ts"], "session": "s1", "role": LATENCY_ROLE, "secs": 0.9}]


def test_expand_paths_handles_globs(tmp_path):
    for name in ("transcript-a.jsonl", "transcript-b.jsonl", "other.txt"):
        (tmp_path / name).write_text("", encoding="utf-8")
    found = expand_paths([str(tmp_path / "transcript-*.jsonl")])
    assert [p.name for p in found] == ["transcript-a.jsonl", "transcript-b.jsonl"]


def test_cli_latency_prints_mean_and_p90(tmp_path, capsys):
    for name, values in (("transcript-a.jsonl", [1.0, 3.0]), ("transcript-b.jsonl", [2.0])):
        lines = [json.dumps({"role": LATENCY_ROLE, "secs": v}) for v in values]
        (tmp_path / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert main(["latency", str(tmp_path / "transcript-*.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "TB 2.00s" in out and "p90 3.00s" in out and "TỔNG (2 phiên)" in out


def test_cli_latency_without_files(tmp_path, capsys):
    assert main(["latency", str(tmp_path / "nothing-*.jsonl")]) == 1


def test_tuning_snapshot_has_no_secret(base_env):
    snap = load_config(base_env).tuning_snapshot()
    assert snap["vad_stop_secs"] == 0.2 and "llm" in snap
    assert "sk-" not in json.dumps(snap)


def test_bot_wires_latency_observer():
    import inspect

    import voice_agent.bot as bot

    src = inspect.getsource(bot.run_bot)
    assert "UserBotLatencyObserver" in src and "observers=[latency_observer]" in src


async def test_pipecat_observer_feeds_transcript(tmp_path):
    """Mô phỏng một lượt: người dùng ngừng nói -> 0.3s sau bot nói. Không cần mạng/mic."""
    import asyncio
    import time

    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import FramePushed
    from pipecat.observers.user_bot_latency_observer import MeasuredFrom, UserBotLatencyObserver
    from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

    log = TranscriptLogger("sim", log_dir=tmp_path)
    observer = UserBotLatencyObserver()

    @observer.event_handler("on_latency_measured")
    async def on_latency(_, secs):
        log.record(LATENCY_ROLE, secs=round(secs, 3))

    @observer.event_handler("on_latency_breakdown")
    async def on_breakdown(_, breakdown):
        assert breakdown.measured_from == MeasuredFrom.USER_SILENCE
        log.record(BREAKDOWN_ROLE, **breakdown_record(breakdown))

    proc = FrameProcessor()

    async def push(frame):
        await observer.on_push_frame(
            FramePushed(proc, proc, frame, FrameDirection.DOWNSTREAM, timestamp=0)
        )

    await push(VADUserStartedSpeakingFrame())
    await push(VADUserStoppedSpeakingFrame(stop_secs=0.2, timestamp=time.time()))
    await asyncio.sleep(0.3)
    await push(BotStartedSpeakingFrame())
    for _ in range(50):  # event handler có thể chạy như task nền
        if log.path.exists() and len(read_rows(log.path)) >= 2:
            break
        await asyncio.sleep(0.02)

    report = report_from_rows(read_rows(log.path), "sim")
    # 0.2s VAD stop_secs (đã trừ ngược) + 0.3s chờ
    assert report.count == 1 and 0.45 <= report.latencies[0] <= 0.8
    rows = read_rows(log.path)
    assert any(r["role"] == BREAKDOWN_ROLE and r["parts"] for r in rows)
