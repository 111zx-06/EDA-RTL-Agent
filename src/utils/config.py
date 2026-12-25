"""Configuration loader and cross-platform path/budget definitions."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_TECHLIB = REPO_ROOT / "pdk" / "NangateOpenCellLibrary_typical.lib"
DEFAULT_MANIFEST = REPO_ROOT / "benchmarks" / "unified" / "manifest.json"
DEFAULT_ABC_CONSTR = "set_driving_cell BUF_X1\nset_load 10\n"
DEFAULT_CACHE_DIR = REPO_ROOT / "output" / ".cache"


@dataclass(frozen=True)
class BudgetTier:
    name: str
    max_rounds: int
    token_budget_in: int
    token_budget_out: int
    max_llm_calls_per_round: int
    runtime_budget_s: float
    patience: int = 3
    min_score_gain: float = 0.005


TIER_BUDGETS: dict[str, BudgetTier] = {
    "S": BudgetTier(
        name="S",
        max_rounds=4,
        patience=2,
        token_budget_in=35_000,
        token_budget_out=32_000,
        max_llm_calls_per_round=3,
        runtime_budget_s=240.0,
    ),
    "M": BudgetTier(
        name="M",
        max_rounds=5,
        patience=2,
        token_budget_in=50_000,
        token_budget_out=48_000,
        max_llm_calls_per_round=3,
        runtime_budget_s=360.0,
    ),
    "L": BudgetTier(
        name="L",
        max_rounds=6,
        token_budget_in=70_000,
        token_budget_out=64_000,
        max_llm_calls_per_round=3,
        runtime_budget_s=480.0,
    ),
}


@dataclass
class AppConfig:
    repo_root: Path = REPO_ROOT
    techlib: Path = DEFAULT_TECHLIB
    manifest_path: Path = DEFAULT_MANIFEST
    cache_dir: Path = DEFAULT_CACHE_DIR

    # EDA binaries
    yosys_bin: str = "yosys"
    iverilog_bin: str = "iverilog"
    vvp_bin: str = "vvp"
    verilator_bin: str = "verilator"
    sby_bin: str = "sby"
    eqy_bin: str = "eqy"

    # DeepSeek / OpenAI-compatible API settings
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    deepseek_explore_model: str = "deepseek-flash"
    deepseek_reviewer_model: str = "deepseek-flash"
    deepseek_timeout_s: float = 120.0
    deepseek_max_retries: int = 2
    deepseek_max_tokens: int = 8192
    deepseek_patch_max_tokens: int = 2048
    deepseek_reasoning_effort: str = "none"
    deepseek_explore_reasoning_effort: str = "none"
    deepseek_patch_reasoning_effort: str = "none"

    # Search & sweep controls (v2.1)
    init_beam_k: int = 2
    enable_param_sweep: bool = True
    enable_parent_sampling: bool = False
    parent_sampling_temperature: float = 1.0
    parent_sampling_seed: int = 42
    # B: correctness fixes, C: deterministic structures, D: proof/search scheduling.
    agent_variant: str = "D"
    structures_only: bool = False
    model_plans: bool = False

    # Global and default run limits
    global_token_budget_in: int = 400_000
    global_token_budget_out: int = 200_000
    max_cost_cny: float = 10.0
    max_repairs_per_round: int = 2
    l1_bmc_timeout_s: int = 10
    l1_formal_timeout_s: int = 25
    l2_sim_timeout_s: int = 45
    synth_timeout_s: int = 90
    final_verify_timeout_s: int = 90
    use_cache: bool = True

    # Pricing estimate (DeepSeek-V3/Chat RMB per 1M tokens; conservative upper bound)
    price_cny_per_1m_in: float = 2.0
    price_cny_per_1m_out: float = 8.0

    extra: dict[str, Any] = field(default_factory=dict)

    def estimate_cost_cny(self, prompt_tokens: int, completion_tokens: int) -> float:
        return (
            prompt_tokens / 1_000_000.0 * self.price_cny_per_1m_in
            + completion_tokens / 1_000_000.0 * self.price_cny_per_1m_out
        )


def select_budget_tier(line_count: int, port_count: int, is_sequential: bool) -> BudgetTier:
    if is_sequential and (line_count > 160 or port_count >= 12):
        return TIER_BUDGETS["L"]
    if is_sequential or line_count >= 80:
        return TIER_BUDGETS["M"]
    return TIER_BUDGETS["S"]


def load_config(env_file: Path | None = None) -> AppConfig:
    target_env = env_file if env_file is not None else (REPO_ROOT / ".env")
    if load_dotenv is not None and target_env.is_file():
        load_dotenv(dotenv_path=target_env, override=False)

    techlib_raw = os.getenv("TECHLIB", str(DEFAULT_TECHLIB))
    env_max_tok = int(os.getenv("DEEPSEEK_MAX_TOKENS", "8192"))
    # Keep per-call cap reasonable for reasoning models while tightly capping patch repairs to 2048
    gen_max_tok = min(env_max_tok, 16384) if env_max_tok > 0 else 8192
    patch_max_tok = min(gen_max_tok, 2048)

    base_model = os.getenv("DEEPSEEK_MODEL", "deepseek-flash").strip() or "deepseek-flash"
    explore_model = os.getenv("DEEPSEEK_EXPLORE_MODEL", "").strip() or base_model
    base_effort = os.getenv("DEEPSEEK_REASONING_EFFORT", "none").strip().lower()
    explore_effort = os.getenv("DEEPSEEK_EXPLORE_REASONING_EFFORT", "none").strip().lower()
    init_beam_k = max(1, int(os.getenv("INIT_BEAM_K", "2")))
    enable_parent_sampling = os.getenv("ENABLE_PARENT_SAMPLING", "0").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    try:
        parent_sampling_temperature = float(os.getenv("PARENT_SAMPLING_TEMPERATURE", "1.0"))
    except ValueError:
        parent_sampling_temperature = 1.0
    try:
        parent_sampling_seed = int(os.getenv("PARENT_SAMPLING_SEED", "42"))
    except ValueError:
        parent_sampling_seed = 42

    cfg = AppConfig(
        techlib=Path(techlib_raw),
        yosys_bin=os.getenv("YOSYS_BIN", "yosys"),
        iverilog_bin=os.getenv("IVERILOG_BIN", "iverilog"),
        vvp_bin=os.getenv("VVP_BIN", "vvp"),
        verilator_bin=os.getenv("VERILATOR_BIN", "verilator"),
        sby_bin=os.getenv("SBY_BIN", "sby"),
        eqy_bin=os.getenv("EQY_BIN", "eqy"),
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=base_model,
        deepseek_explore_model=explore_model,
        deepseek_reviewer_model=os.getenv("DEEPSEEK_REVIEWER_MODEL", "").strip() or base_model,
        deepseek_timeout_s=float(os.getenv("DEEPSEEK_TIMEOUT_SECONDS", "120")),
        deepseek_max_tokens=gen_max_tok,
        deepseek_patch_max_tokens=patch_max_tok,
        deepseek_reasoning_effort=base_effort or "none",
        deepseek_explore_reasoning_effort=explore_effort or "none",
        deepseek_patch_reasoning_effort="none",
        init_beam_k=init_beam_k,
        enable_parent_sampling=enable_parent_sampling,
        parent_sampling_temperature=parent_sampling_temperature,
        parent_sampling_seed=parent_sampling_seed,
    )
    return cfg
