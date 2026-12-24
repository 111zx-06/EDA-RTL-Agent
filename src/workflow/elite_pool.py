"""Multi-anchor trust-isolated Pareto ElitePool with 3-level dedup and atomic persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.utils.schemas import EliteCandidate, TRUST_TIER_RANK, VerificationStatus


class ElitePool:
    """Lightweight Multi-Anchor Pareto Pool with Tier 1/2/3 trust isolation.

    Roles maintained:
      - Gold: immutable baseline anchor (always preserved for rollback)
      - Best-Score: lowest J in highest available trust tier
      - Best-Area: lowest Area in highest available trust tier
      - Best-Delay: lowest Delay in highest available trust tier
      - Pareto Front (K <= 4): non-dominated (Area, Delay) set in active tier
      - Pending: lower-trust (Tier 2 / Tier 3) isolated candidates awaiting FinalVerifier upgrade
    """

    def __init__(
        self,
        pool_path: Path,
        base_area: float,
        base_delay: float,
        pareto_limit: int = 4,
    ) -> None:
        self.pool_path = pool_path
        self.base_area = base_area
        self.base_delay = base_delay
        self.pareto_limit = pareto_limit
        self.candidates: dict[str, EliteCandidate] = {}
        self.rejected_hashes: set[str] = set()
        self.gold_id: str = "gold"

    def init_gold(
        self,
        gold_hash: str,
        gold_path: str,
        area_um2: float,
        delay_ps: float,
        depth_ltp: int | None,
        bottleneck: dict[str, Any],
    ) -> EliteCandidate:
        gold = EliteCandidate(
            cand_id="gold",
            cand_hash=gold_hash,
            rtl_path=gold_path,
            parent_id="",
            strategy="baseline",
            round_idx=0,
            verify_status=VerificationStatus.PROVEN.value,
            proof_scope="gold_baseline",
            trust_tier=1,
            area_um2=area_um2,
            delay_ps=delay_ps,
            depth_ltp=depth_ltp,
            score_j=0.8000,
            bottleneck=bottleneck,
            is_gold=True,
        )
        self.candidates["gold"] = gold
        self.gold_id = "gold"
        self.save()
        return gold

    def is_duplicate_hash(self, cand_hash: str) -> bool:
        if cand_hash in self.rejected_hashes:
            return True
        return any(c.cand_hash == cand_hash for c in self.candidates.values())

    def mark_rejected(self, cand_hash: str) -> None:
        if cand_hash:
            self.rejected_hashes.add(cand_hash)
            self.save()

    def _active_candidates(self, include_gold: bool = True) -> list[EliteCandidate]:
        out = [c for c in self.candidates.values() if not c.quarantined]
        if not include_gold:
            out = [c for c in out if not c.is_gold]
        return out

    def _highest_tier_pool(self) -> list[EliteCandidate]:
        """Return candidates in Tier 1 if any non-gold Tier 1 exists (plus Gold); else best available tier."""
        active = self._active_candidates(include_gold=True)
        tier1 = [c for c in active if c.trust_tier == 1]
        if len(tier1) > 1:
            return tier1
        # Only Gold is in Tier 1; include lower tiers for exploration anchors ONLY if no Tier 1 opt exists
        non_gold = [c for c in active if not c.is_gold]
        if not non_gold:
            return tier1
        min_tier = min(c.trust_tier for c in non_gold)
        return [c for c in active if c.is_gold or c.trust_tier == min_tier]

    def _is_dominated(self, cand: EliteCandidate, others: list[EliteCandidate]) -> bool:
        for o in others:
            if o.cand_id == cand.cand_id or o.quarantined:
                continue
            if o.trust_tier <= cand.trust_tier:
                if o.area_um2 <= cand.area_um2 and o.delay_ps <= cand.delay_ps:
                    if o.area_um2 < cand.area_um2 or o.delay_ps < cand.delay_ps:
                        return True
        return False

    def add_candidate(self, cand: EliteCandidate) -> tuple[bool, bool, str]:
        """Try inserting a verified candidate into the pool.

        Returns (accepted, refreshed_best_score, reason).
        """
        # 1. Anomaly & validity filter
        if cand.area_um2 <= 0 or cand.delay_ps <= 0:
            self.rejected_hashes.add(cand.cand_hash)
            return False, False, "Anomalous synthesis metric (area<=0 or delay<=0)"
        if cand.trust_tier not in {1, 2, 3}:
            self.rejected_hashes.add(cand.cand_hash)
            return False, False, f"Unacceptable trust tier ({cand.verify_status})"

        # 2. Hash dedup
        if self.is_duplicate_hash(cand.cand_hash):
            return False, False, "Duplicate normalized RTL hash"

        # 3. PPA fingerprint dedup (same Area & Delay -> keep higher trust tier or existing)
        fp = (round(cand.area_um2, 3), round(cand.delay_ps, 2))
        for existing in list(self.candidates.values()):
            if existing.quarantined:
                continue
            efp = (round(existing.area_um2, 3), round(existing.delay_ps, 2))
            if fp == efp:
                if cand.trust_tier < existing.trust_tier and not existing.is_gold:
                    # Upgrade trust tier
                    del self.candidates[existing.cand_id]
                    break
                return False, False, f"Duplicate PPA fingerprint with {existing.cand_id}"

        # 4. Reject severe regressions unless Pareto non-dominated
        active = self._active_candidates(include_gold=True)
        if cand.score_j > 1.20 and self._is_dominated(cand, active):
            self.rejected_hashes.add(cand.cand_hash)
            return False, False, f"Severe PPA regression (J={cand.score_j:.4f} > 1.20)"

        # Check whether this candidate beats current Best-Score in its trust tier (never let Tier 2/3 overwrite Tier 1!)
        prev_best = self.best_score_candidate()
        self.candidates[cand.cand_id] = cand
        self._prune_pareto()
        self.save()

        new_best = self.best_score_candidate()
        refreshed = (
            new_best.cand_id == cand.cand_id
            and (prev_best is None or cand.score_j < prev_best.score_j - 1e-6 or cand.trust_tier < prev_best.trust_tier)
        )
        return True, refreshed, "Accepted into ElitePool"

    def _prune_pareto(self) -> None:
        """Keep Gold, anchors, Pending, and up to K non-dominated Pareto candidates."""
        non_gold = [c for c in self.candidates.values() if not c.is_gold and not c.quarantined]
        if len(non_gold) <= self.pareto_limit + 4:
            return
        keep_ids = set(self.get_anchors().values())
        for tier in (1, 2, 3):
            tc = [c for c in non_gold if c.trust_tier == tier]
            front = [c for c in tc if not self._is_dominated(c, tc)]
            front.sort(key=lambda c: c.score_j)
            for c in front[: self.pareto_limit]:
                keep_ids.add(c.cand_id)
        for cid in list(self.candidates.keys()):
            if cid != self.gold_id and cid not in keep_ids and not self.candidates[cid].quarantined:
                del self.candidates[cid]

    def best_active_score_j(self) -> float:
        """Lowest score_j across all non-quarantined active candidates (including Gold and Tier 2/3)."""
        active = self._active_candidates(include_gold=True)
        if not active:
            return 0.8000
        return min(c.score_j for c in active)

    def best_score_candidate(self) -> EliteCandidate:
        """Best-Score anchor respecting Tier 1 > Tier 2 > Tier 3 isolation (Gold is Tier 1)."""
        active = self._active_candidates(include_gold=True)
        tier1 = [c for c in active if c.trust_tier == 1]
        # Tier 1 non-gold beats Gold if score_j < Gold.score_j
        tier1_sorted = sorted(tier1, key=lambda c: (c.score_j, c.area_um2, c.delay_ps))
        if tier1_sorted and not tier1_sorted[0].is_gold:
            return tier1_sorted[0]
        # If no Tier 1 improvement exists yet, return Gold for Tier-1-strict queries
        # (FinalVerifier still checks ranked_delivery_queue which considers Pending Tier 2/3 if better!)
        return self.candidates[self.gold_id]

    def get_anchors(self) -> dict[str, str]:
        """Return named anchor IDs: gold, best_score, best_area, best_delay."""
        pool = self._highest_tier_pool()
        if not pool:
            return {"gold": self.gold_id, "best_score": self.gold_id, "best_area": self.gold_id, "best_delay": self.gold_id}
        best_score = min(pool, key=lambda c: (c.score_j, c.area_um2, c.delay_ps))
        best_area = min(pool, key=lambda c: (c.area_um2, c.delay_ps))
        best_delay = min(pool, key=lambda c: (c.delay_ps, c.area_um2))
        return {
            "gold": self.gold_id,
            "best_score": best_score.cand_id,
            "best_area": best_area.cand_id,
            "best_delay": best_delay.cand_id,
        }

    def get_pareto_repair_targets(self) -> dict[str, Any]:
        """Identify strong single-dimension winners whose regressed dimension drags J.

        Scores every candidate strictly against the current best active J (`best_j`):
        an anchor is eligible only if restoring its regressed dimension to Gold
        beats `best_j` by at least 0.010.
        """
        best_j = self.best_active_score_j()
        active = [c for c in self._active_candidates(include_gold=False) if c.trust_tier <= 2]

        delay_candidates: list[tuple[tuple[float, float, float], EliteCandidate, float]] = []
        area_candidates: list[tuple[tuple[float, float, float], EliteCandidate, float]] = []

        if self.base_area > 0 and self.base_delay > 0:
            for c in active:
                if c.area_um2 < 0.94 * self.base_area and c.delay_ps > 1.03 * self.base_delay:
                    hyp_j = 0.5 * (c.area_um2 / self.base_area) + 0.3
                    pot = best_j - hyp_j
                    if pot >= 0.010:
                        delay_candidates.append(((pot, -c.area_um2, -c.score_j), c, pot))
                if c.delay_ps < 0.88 * self.base_delay and c.area_um2 > 1.03 * self.base_area:
                    hyp_j = 0.5 + 0.3 * (c.delay_ps / self.base_delay)
                    pot = best_j - hyp_j
                    if pot >= 0.010:
                        area_candidates.append(((pot, -c.delay_ps, -c.score_j), c, pot))

        delay_best = max(delay_candidates, key=lambda x: x[0]) if delay_candidates else None
        area_best = max(area_candidates, key=lambda x: x[0]) if area_candidates else None

        return {
            "repair_delay_anchor": delay_best[1].cand_id if delay_best else None,
            "repair_delay_potential": round(delay_best[2], 5) if delay_best else 0.0,
            "repair_area_anchor": area_best[1].cand_id if area_best else None,
            "repair_area_potential": round(area_best[2], 5) if area_best else 0.0,
        }

    def get_pareto_front(self) -> list[EliteCandidate]:
        active = self._active_candidates(include_gold=True)
        front = [c for c in active if not self._is_dominated(c, active)]
        front.sort(key=lambda c: (c.trust_tier, c.score_j))
        return front[: self.pareto_limit]

    def get_pending(self) -> list[EliteCandidate]:
        return sorted(
            [c for c in self._active_candidates(include_gold=False) if c.trust_tier > 1],
            key=lambda c: (c.trust_tier, c.score_j),
        )

    def ranked_delivery_queue(self) -> list[EliteCandidate]:
        """Candidates eligible for FinalVerifier, ordered by (trust_tier, score_j, area, delay).

        STRICT: Only includes candidates whose overall weighted score_j strictly beats Gold
        (c.score_j < gold.score_j - 1e-6). Single-dimension Pareto anchors (Best-Area / Best-Delay)
        with worse J stay strictly for intermediate search and are never delivered.
        """
        gold = self.candidates[self.gold_id]
        non_gold = [
            c
            for c in self._active_candidates(include_gold=False)
            if c.score_j < gold.score_j - 1e-6
        ]
        # Primary order: trust_tier ascending, then score_j ascending
        non_gold.sort(key=lambda c: (c.trust_tier, c.score_j, c.area_um2, c.delay_ps))
        return non_gold

    def quarantine(self, cand_id: str, reason: str) -> None:
        if cand_id in self.candidates and cand_id != self.gold_id:
            self.candidates[cand_id].quarantined = True
            self.candidates[cand_id].quarantine_reason = reason
            self.rejected_hashes.add(self.candidates[cand_id].cand_hash)
            self.save()

    def to_dict(self) -> dict[str, Any]:
        return {
            "base_area": self.base_area,
            "base_delay": self.base_delay,
            "pareto_limit": self.pareto_limit,
            "gold_id": self.gold_id,
            "anchors": self.get_anchors(),
            "rejected_hashes": sorted(self.rejected_hashes),
            "candidates": {k: v.to_dict() for k, v in self.candidates.items()},
        }

    def save(self) -> None:
        self.pool_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.pool_path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        tmp.replace(self.pool_path)

    @classmethod
    def load(cls, pool_path: Path) -> "ElitePool":
        data = json.loads(pool_path.read_text(encoding="utf-8"))
        pool = cls(
            pool_path=pool_path,
            base_area=float(data["base_area"]),
            base_delay=float(data["base_delay"]),
            pareto_limit=int(data.get("pareto_limit", 4)),
        )
        pool.gold_id = data.get("gold_id", "gold")
        pool.rejected_hashes = set(data.get("rejected_hashes", []))
        for cid, cdict in data.get("candidates", {}).items():
            pool.candidates[cid] = EliteCandidate(**cdict)
        return pool
