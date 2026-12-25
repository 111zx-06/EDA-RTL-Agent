"""Offline 0-Token regression tests for Step 2: explicit-boundary local RHS validator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.optimizer.patcher import valid_local_change, validate_bounded_rhs_edit
from src.utils.config import REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import FailureClass, VerificationStatus
from src.utils.verilog_utils import raw_bytes_sha256, rtl_sha256
from src.verifier.pipeline import verify_candidate


def _case2_span(data: bytes) -> tuple[int, int]:
    target = b"abs_value_i + round_up"
    lo = data.index(target)
    return lo, lo + len(target)


def test_old_valid_local_change_controls_intact() -> None:
    src = "wire [7:0] a, b, y;\nassign y = a + b;\n"
    assert valid_local_change(src, src.replace("a + b", "(a + b)")) is True
    assert valid_local_change(src, src.replace("a + b", "a + 1")) is False


@pytest.mark.parametrize("new_rhs", ["(abs_value_i + round_up)", "round_up + abs_value_i"])
def test_bounded_rhs_case2_positive_and_full_verify(tmp_path: Path, new_rhs: str) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    data = gold.read_bytes()
    lo, hi = _case2_span(data)
    res = validate_bounded_rhs_edit(
        parent_bytes=data,
        parent_raw_sha256=raw_bytes_sha256(data),
        top="fp_rounding",
        begin=lo,
        end=hi,
        lhs_width=24,
        lhs_signed=False,
        new_rhs=new_rhs,
        work_dir=tmp_path / "val",
    )
    assert res.ok, res.reason
    assert res.lhs_name == "abs_rounded_o"
    assert res.elaborated_lhs_width == 24
    assert res.elaborated_rhs_width == 24
    assert res.patched_bytes is not None
    # Verify exact byte invariance outside [lo, hi)
    assert res.patched_bytes[:lo] == data[:lo]
    assert res.patched_bytes[lo + len(new_rhs.encode("utf-8")):] == data[hi:]

    # Must still pass full Gold verification including 3-state xprop
    cand = tmp_path / "cand.v"
    cand.write_bytes(res.patched_bytes)
    vr = verify_candidate(gold, cand, analyze_rtl(gold)[0], tmp_path / "ver")
    assert vr.status == VerificationStatus.PROVEN.value, vr.detail
    assert vr.subchecks["l1_comb_xprop"]["status"] == VerificationStatus.PROVEN.value


def test_bounded_rhs_non_default_param_width(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    data = gold.read_bytes()
    lo, hi = _case2_span(data)

    ok_res = validate_bounded_rhs_edit(
        parent_bytes=data,
        parent_raw_sha256=raw_bytes_sha256(data),
        top="fp_rounding",
        begin=lo,
        end=hi,
        lhs_width=12,
        lhs_signed=False,
        new_rhs="round_up + abs_value_i",
        params={"DAT_WIDTH": 12},
        work_dir=tmp_path / "p12_ok",
    )
    assert ok_res.ok, ok_res.reason
    assert ok_res.elaborated_lhs_width == 12

    bad_res = validate_bounded_rhs_edit(
        parent_bytes=data,
        parent_raw_sha256=raw_bytes_sha256(data),
        top="fp_rounding",
        begin=lo,
        end=hi,
        lhs_width=24,
        lhs_signed=False,
        new_rhs="round_up + abs_value_i",
        params={"DAT_WIDTH": 12},
        work_dir=tmp_path / "p12_bad",
    )
    assert not bad_res.ok


@pytest.mark.parametrize(
    "bad_rhs",
    [
        "abs_value_i",
        "abs_value_i + 1'b0",
        "abs_value_i + 1'b1",
        "round_up ? (abs_value_i + 1'b1) : abs_value_i",
        "abs_value_i + abs_value_i",
        "abs_value_i + round_up; assign sign_o = 1'b0",
    ],
)
def test_bounded_rhs_rejects_bad_edits_and_xprop_catches_ternary(tmp_path: Path, bad_rhs: str) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    data = gold.read_bytes()
    lo, hi = _case2_span(data)
    res = validate_bounded_rhs_edit(
        parent_bytes=data,
        parent_raw_sha256=raw_bytes_sha256(data),
        top="fp_rounding",
        begin=lo,
        end=hi,
        lhs_width=24,
        lhs_signed=False,
        new_rhs=bad_rhs,
    )
    assert not res.ok

    # Also verify that if ternary X-breaking bypass were forced past the filter, xprop rejects it
    if "?" in bad_rhs:
        cand = tmp_path / "bypass.v"
        cand.write_bytes(data[:lo] + bad_rhs.encode("utf-8") + data[hi:])
        vr = verify_candidate(gold, cand, analyze_rtl(gold)[0], tmp_path / "bypass_ver")
        assert vr.status == VerificationStatus.FAIL.value
        assert vr.failure_class == FailureClass.X_STATE_MISMATCH.value


def test_bounded_rhs_rejects_hash_confusion_sign_width_and_lhs_tamper() -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    data = gold.read_bytes()
    lo, hi = _case2_span(data)
    raw_sha = raw_bytes_sha256(data)
    norm_sha = rtl_sha256(data.decode("utf-8"))
    assert raw_sha != norm_sha

    # Normalized rtl_sha256 must NOT be accepted as raw_bytes_sha256
    assert not validate_bounded_rhs_edit(data, norm_sha, "fp_rounding", lo, hi, 24, False, "(abs_value_i + round_up)").ok
    # Cross-parent wrong hash
    assert not validate_bounded_rhs_edit(data, "0" * 64, "fp_rounding", lo, hi, 24, False, "(abs_value_i + round_up)").ok
    # Signed LHS & unknown width
    assert not validate_bounded_rhs_edit(data, raw_sha, "fp_rounding", lo, hi, 24, True, "(abs_value_i + round_up)").ok
    assert not validate_bounded_rhs_edit(data, raw_sha, "fp_rounding", lo, hi, None, False, "(abs_value_i + round_up)").ok
    # Span covering LHS / '='
    lhs_lo = data.index(b"abs_rounded_o = abs_value_i + round_up")
    assert not validate_bounded_rhs_edit(data, raw_sha, "fp_rounding", lhs_lo, hi, 24, False, "sign_o = abs_value_i + round_up").ok


def test_bounded_rhs_rejects_nonblocking_concat_cmp_and_ternary() -> None:
    cases = [
        ("benchmarks/public/case5/rtl.v", "verified_accu", b"data_out + data_in", 10, "(data_out + data_in)"),
        ("benchmarks/public/case7/rtl.v", "verified_adder_64bit", b"a3_ff2 + b3_ff2 + c2", 17, "(a3_ff2 + b3_ff2 + c2)"),
        ("benchmarks/public/case8/rtl.v", "verified_radix2_div", b"{1'b0,REMAINER} + NEG_DIVISOR", 9, "({1'b0,REMAINER} + NEG_DIVISOR)"),
        ("benchmarks/public/case8/rtl.v", "verified_radix2_div", b"CO ? sub_result : {1'b0,REMAINER}", 9, "(CO ? sub_result : {1'b0,REMAINER})"),
        ("tests/fixtures/hidden_blind_v23/bypass_queue.v", "bypass_queue", b"(count_o == 3'd4)", 1, "((count_o == 3'd4))"),
    ]
    for rel, top, target, w, new_rhs in cases:
        p = REPO_ROOT / rel
        if not p.is_file():
            continue
        data = p.read_bytes()
        lo = data.index(target)
        hi = lo + len(target)
        res = validate_bounded_rhs_edit(data, raw_bytes_sha256(data), top, lo, hi, w, False, new_rhs)
        assert not res.ok, f"{rel} ({target!r}) should be rejected in first edition: {res}"
