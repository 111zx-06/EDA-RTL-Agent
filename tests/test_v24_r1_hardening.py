"""Unit tests for v2.4-R1 evaluator JSON fallback and micro-gain patience guard."""

from __future__ import annotations

from pathlib import Path

from src.synthesis.evaluator import _parse_stat_metrics, run_synthesis
from src.utils.config import AppConfig, REPO_ROOT
from src.workflow.budget import MIN_MEANINGFUL_GAIN, settle_round

CFG = AppConfig(use_cache=False, agent_variant="D")
TECHLIB = REPO_ROOT / "pdk" / "NangateOpenCellLibrary_typical.lib"


def test_parse_stat_metrics_json_fallback() -> None:
    # Simulate Yosys 0.33 text output missing the 3-column per-cell area table
    log_text = (
        "Number of cells: 14\n"
        "Chip area for module '\\foo': 100.0\n"
        "Delay = 250.5 ps\n"
        "Longest topological path in foo (length=7):\n"
    )
    stat_data = {
        "modules": {
            "\\foo": {
                "area": 100.0,
                "num_cells_by_type": {"DFF_X1": 4, "NAND2_X1": 10},
            }
        }
    }
    parsed = _parse_stat_metrics(
        log_text=log_text,
        top="foo",
        stat_data=stat_data,
        mapped_data=None,
        techlib=TECHLIB,
    )
    assert parsed["area_um2"] == 100.0
    assert parsed["cell_count"] == 14
    assert parsed["seq_area_um2"] > 0.0
    assert parsed["comb_area_um2"] < 100.0
    assert parsed["delay_ps"] == 250.5
    assert parsed["depth_ltp"] == 7
    assert len(parsed["cell_area_rows"]) == 2
    assert parsed["unmapped_cells"] == []


def test_parse_stat_metrics_mapped_json_fallback() -> None:
    log_text = "Chip area for module 'bar': 80.0\n"
    mapped_data = {
        "modules": {
            "bar": {
                "cells": {
                    "c0": {"type": "DFFR_X1"},
                    "c1": {"type": "DFFR_X1"},
                    "c2": {"type": "INV_X1"},
                }
            }
        }
    }
    parsed = _parse_stat_metrics(
        log_text=log_text,
        top="bar",
        stat_data={},
        mapped_data=mapped_data,
        techlib=TECHLIB,
    )
    assert parsed["area_um2"] == 80.0
    assert parsed["cell_count"] == 3
    assert parsed["seq_area_um2"] > 0.0
    assert parsed["comb_area_um2"] < 80.0
    assert parsed["unmapped_cells"] == []


def test_run_synthesis_live_sanity(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
    metrics, _ = run_synthesis(gold, "verified_accu", tmp_path / "c5", "gold", config=CFG)
    assert metrics.status == "PASS"
    assert metrics.cell_count > 0
    assert metrics.seq_area_um2 > 0.0
    assert metrics.area_um2 and metrics.delay_ps


def test_micro_gain_does_not_reset_patience() -> None:
    assert MIN_MEANINGFUL_GAIN == 0.001
    # Noise micro-gain (e.g. protocol_arbiter Round 4: dJ=0.00007) must NOT reset no_improve_streak
    s1 = settle_round(
        {
            "round_idx": 4,
            "tier_name": "L",
            "round_kind": "search",
            "no_improve_streak": 1,
            "low_gain_streak": 0,
        },
        improved=True,
        gain=0.00007,
    )
    assert s1["no_improve_streak"] == 2
    assert s1["low_gain_streak"] == 1

    # Meaningful but small gain (0.001 <= dJ < 0.005) resets streak and increments low_gain_streak
    s2 = settle_round(
        {
            "round_idx": 4,
            "tier_name": "L",
            "round_kind": "search",
            "no_improve_streak": 1,
            "low_gain_streak": 0,
        },
        improved=True,
        gain=0.002,
    )
    assert s2["no_improve_streak"] == 0
    assert s2["low_gain_streak"] == 1

    # Backwards-compatible sentinel gain==0.0 used by test_history_replay
    s3 = settle_round(
        {
            "round_idx": 3,
            "tier_name": "M",
            "round_kind": "search",
            "no_improve_streak": 1,
            "low_gain_streak": 0,
        },
        improved=True,
        gain=0.0,
    )
    assert s3["no_improve_streak"] == 0
    assert s3["low_gain_streak"] == 0

    # Structure round with noise gain preserves prev_streak rather than incrementing it
    s4 = settle_round(
        {
            "round_idx": 1,
            "tier_name": "M",
            "round_kind": "structure",
            "no_improve_streak": 0,
            "low_gain_streak": 0,
        },
        improved=True,
        gain=0.0002,
    )
    assert s4["no_improve_streak"] == 0
    assert s4["low_gain_streak"] == 1
