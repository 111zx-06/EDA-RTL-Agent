"""Independent parent diversity sampler and offline 2D Pareto helper.

Algorithmic ideas adapted independently (without importing upstream packages) from
`huawei-csl/rtlscout` (commit 668ce585301c2dc14975438b4ec1eb0b7c1a0287):
  - `ElitePool.sample` (temperature softmax over z-scored negative costs)
  - `pareto_front` (2D non-dominated filtering)

Upstream License Notice (BSD-3-Clause-Clear):
Copyright (c) Huawei Computing Systems Lab / RTLScout contributors.
All rights reserved. Redistribution and use in source and binary forms, with or
without modification, are permitted (subject to the disclaimers below) provided
that the BSD-3-Clause-Clear conditions are met. NO EXPRESS OR IMPLIED LICENSES
TO ANY PARTY'S PATENT RIGHTS ARE GRANTED BY THIS LICENSE. THIS SOFTWARE IS
PROVIDED "AS IS" WITHOUT WARRANTY OF ANY KIND.
"""

from __future__ import annotations

import math
import random
from typing import Any, Sequence

from src.utils.schemas import EliteCandidate


def _is_finite_real(val: Any) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(float(val))
    )


def _get_field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def sample_parent_softmax(
    candidates: Sequence[EliteCandidate | dict[str, Any]],
    temperature: float = 1.0,
    rng: random.Random | None = None,
) -> tuple[str | None, dict[str, Any]]:
    """Sample one non-Gold, non-quarantined parent strictly within the best available trust tier.

    Uses negative z-scored `score_j` / `temperature` softmax (uniform on ties).
    Never mutates global `random` state; fails closed returning `(None, trace)`.
    """
    if not _is_finite_real(temperature) or float(temperature) <= 0.0:
        return None, {"used": False, "reason": "invalid_temperature", "temperature": temperature}
    temp = float(temperature)

    eligible: list[tuple[int, float, float, float, str]] = []
    for c in candidates:
        if bool(_get_field(c, "is_gold", False)) or bool(_get_field(c, "quarantined", False)):
            continue
        cid = _get_field(c, "cand_id")
        tier = _get_field(c, "trust_tier")
        sj = _get_field(c, "score_j")
        area = _get_field(c, "area_um2")
        delay = _get_field(c, "delay_ps")
        if (
            not isinstance(cid, str)
            or not cid
            or not isinstance(tier, int)
            or isinstance(tier, bool)
            or not _is_finite_real(sj)
            or not _is_finite_real(area)
            or not _is_finite_real(delay)
        ):
            continue
        eligible.append((tier, float(sj), float(area), float(delay), cid))

    if not eligible:
        return None, {"used": False, "reason": "empty_eligible_pool"}

    best_tier = min(item[0] for item in eligible)
    same_tier = [item for item in eligible if item[0] == best_tier]
    if len(same_tier) < 2:
        return None, {
            "used": False,
            "reason": "insufficient_same_tier_candidates",
            "trust_tier": best_tier,
            "count": len(same_tier),
        }

    # Canonical deterministic order independent of dict insertion order.
    same_tier.sort(key=lambda x: (x[1], x[2], x[3], x[4]))
    scores = [item[1] for item in same_tier]
    n = len(same_tier)
    mean_s = sum(scores) / n
    pvar = sum((s - mean_s) ** 2 for s in scores) / n
    std_s = math.sqrt(pvar)

    if std_s < 1e-12:
        probs = [1.0 / n] * n
    else:
        logits = [(-(s - mean_s) / std_s) / temp for s in scores]
        max_l = max(logits)
        exps = [math.exp(l - max_l) for l in logits]
        z = sum(exps)
        if not math.isfinite(z) or z <= 0.0:
            return None, {"used": False, "reason": "nonfinite_softmax_normalizer"}
        probs = [e / z for e in exps]

    local_rng = rng if rng is not None else random.Random(0)
    u = local_rng.random()
    acc = 0.0
    chosen_idx = n - 1
    for idx, p in enumerate(probs):
        acc += p
        if u < acc:
            chosen_idx = idx
            break

    chosen_id = same_tier[chosen_idx][4]
    prob_map = {same_tier[i][4]: round(probs[i], 6) for i in range(n)}
    return chosen_id, {
        "used": True,
        "trust_tier": best_tier,
        "temperature": temp,
        "chosen_id": chosen_id,
        "probabilities": prob_map,
    }


def pareto_front(
    rows: Sequence[dict[str, Any]],
    x_key: str = "area_um2",
    y_key: str = "delay_ps",
    trust_key: str = "trust_tier",
) -> list[dict[str, Any]]:
    """Offline 2D Pareto frontier for same-design, same-PDK, same-metric rows.

    Deduplicates identical `(x, y)` coordinates keeping the lowest `trust_key` first.
    Never replaces the online trust-isolated ElitePool or weighted `score_j`.
    """
    by_coord: dict[tuple[float, float], tuple[tuple[float, int], dict[str, Any]]] = {}
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        xv = row.get(x_key)
        yv = row.get(y_key)
        if not _is_finite_real(xv) or not _is_finite_real(yv):
            continue
        coord = (float(xv), float(yv))
        tv = row.get(trust_key)
        rank = (float(tv) if _is_finite_real(tv) else math.inf, idx)
        prev = by_coord.get(coord)
        if prev is None or rank < prev[0]:
            by_coord[coord] = (rank, row)

    sorted_items = sorted(by_coord.items(), key=lambda kv: (kv[0][0], kv[0][1]))
    frontier: list[dict[str, Any]] = []
    min_y = math.inf
    for (_, y), (_, row) in sorted_items:
        if y < min_y:
            frontier.append(row)
            min_y = y
    return frontier
