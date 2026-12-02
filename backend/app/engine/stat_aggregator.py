from copy import deepcopy
from typing import Any, Dict, List, Optional
import numpy as np

from app.engine.season_rules import (
    SeasonRulesEngine,
    apply_movement_speed_soft_caps,
    stack_tenacity_multiplicatively,
)
from app.schemas.patch_contracts import ChampionPatchDiff


class StatAggregator:
    """
    Uses NumPy vectorization to compute all champion stats across levels 1-18
    (or 1-20 for Top), item build contributions, season-adaptive caps, and patch deltas.
    """

    # Level vector from 1 to 18: [1, 2, ..., 18]
    LEVELS = np.arange(1, 19, dtype=np.float64)

    # Official Riot Games per-level growth multiplier formula: (L - 1) * (0.7025 + 0.0175 * (L - 1))
    GROWTH_MULTIPLIER = (LEVELS - 1.0) * (0.7025 + 0.0175 * (LEVELS - 1.0))

    BASE_CRIT_DAMAGE_MULTIPLIER = 1.75
    MAX_ATTACK_SPEED = 2.5

    @classmethod
    def apply_patch_to_base_stats(
        cls, base_stats: Dict[str, float], patch_diff: ChampionPatchDiff | None
    ) -> Dict[str, float]:
        """Applies StatDelta modifications from a patch diff to champion base stats."""
        modified = deepcopy(base_stats)
        if not patch_diff:
            return modified

        for delta in patch_diff.stat_deltas:
            stat_key = delta.stat_name.value
            if stat_key in modified:
                modified[stat_key] = float(delta.new_value)

        return modified

    @classmethod
    def compute_level_vectors(
        cls,
        base_stats: Dict[str, float],
        items: List[Dict[str, Any]] | None = None,
        max_level: int = 18,
        patch_version: Optional[str] = None,
        season_physics: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, np.ndarray]:
        """
        Computes vectorized stat curves across levels 1..max_level (18, or 20 for Top Role Quest)
        given base champion stats, an item list, and active season physics.
        """
        items = items or []
        phys = season_physics or SeasonRulesEngine.resolve_season_physics(
            patch_version=patch_version,
            items=items,
            base_stats=base_stats,
        )
        base_crit_mult = float(phys.get("base_crit_damage_multiplier", cls.BASE_CRIT_DAMAGE_MULTIPLIER))
        as_cap = float(phys.get("attack_speed_cap", cls.MAX_ATTACK_SPEED))
        ms_cap1 = float(phys.get("ms_soft_cap_1", 415.0))
        ms_cap2 = float(phys.get("ms_soft_cap_2", 490.0))

        n_levels = max(18, int(max_level))
        if n_levels == 18:
            levels = cls.LEVELS
            growth_mult = cls.GROWTH_MULTIPLIER
        else:
            levels = np.arange(1, n_levels + 1, dtype=np.float64)
            growth_mult = (levels - 1.0) * (0.7025 + 0.0175 * (levels - 1.0))

        # 1. Aggregate flat & percentage item stats
        bonus_hp = sum(float((item.get("stats") or {}).get("hp", 0.0)) for item in items)
        bonus_ad = sum(float((item.get("stats") or {}).get("ad", 0.0)) for item in items)
        raw_ap = sum(float((item.get("stats") or {}).get("ap", 0.0)) for item in items)
        ap_mult = sum(float((item.get("stats") or {}).get("ap_multiplier", 0.0)) for item in items)
        bonus_armor = sum(float((item.get("stats") or {}).get("armor", 0.0)) for item in items)
        bonus_mr = sum(float((item.get("stats") or {}).get("mr", 0.0)) for item in items)
        ability_haste = max(
            0.0, sum(float((item.get("stats") or {}).get("ability_haste", 0.0)) for item in items)
        )

        # Attack speed bonus from items (decimal format: 0.35 for +35%)
        item_as_bonus = sum(
            float(
                (item.get("stats") or {}).get(
                    "attack_speed",
                    (item.get("stats") or {}).get("attack_speed_percent", 0.0),
                )
            )
            for item in items
        )

        # Critical strike chance (capped at 100% = 1.0) and crit damage modifier (e.g., Infinity Edge)
        crit_chance = min(
            1.0,
            max(0.0, sum(float((item.get("stats") or {}).get("crit_chance", 0.0)) for item in items)),
        )
        crit_damage_bonus = max(
            0.0,
            sum(float((item.get("stats") or {}).get("crit_damage_bonus", 0.0)) for item in items),
        )
        crit_damage_mult = base_crit_mult + crit_damage_bonus
        expected_aa_crit_mult = 1.0 + crit_chance * (crit_damage_mult - 1.0)

        # Apply percentage AP multipliers (e.g., Rabadon's Deathcap)
        total_ap_scalar = raw_ap * (1.0 + ap_mult)

        # Flat & percentage armor/magic penetration and shred values
        lethality_ratio = float(phys.get("lethality_flat_ratio", 1.0))
        lethality = sum(float((item.get("stats") or {}).get("lethality", 0.0)) for item in items) * lethality_ratio
        magic_pen_flat = sum(float((item.get("stats") or {}).get("magic_pen_flat", 0.0)) for item in items)

        # Percentage penetration stacks multiplicatively: 1 - prod(1 - p_i)
        armor_pen_pct = 1.0 - np.prod(
            [1.0 - float((item.get("stats") or {}).get("armor_pen_percent", 0.0)) for item in items]
        )
        magic_pen_pct = 1.0 - np.prod(
            [1.0 - float((item.get("stats") or {}).get("magic_pen_percent", 0.0)) for item in items]
        )

        # Armor & Magic shred (e.g., Black Cleaver 3071 / Bloodletter's Curse 8010)
        seen_shred_ids = set()
        armor_shred_sources: List[float] = []
        magic_shred_sources: List[float] = []
        tenacity_sources: List[float] = []
        heal_shield_power = 0.0
        lifesteal = 0.0
        omnivamp = 0.0
        flat_ms_bonus = 0.0
        pct_ms_bonus = 0.0

        for item in items:
            iid = str(item.get("item_id", ""))
            st = item.get("stats") or {}
            flat_ms_bonus += float(st.get("move_speed", 0.0)) + float(st.get("move_speed_flat", 0.0))
            pct_ms_bonus += float(st.get("move_speed_percent", 0.0))
            heal_shield_power += float(st.get("heal_shield_power", 0.0))
            lifesteal += float(st.get("lifesteal", 0.0))
            omnivamp += float(st.get("omnivamp", 0.0))

            ten = float(st.get("tenacity", 0.0))
            if ten == 0.0 and iid == "3111":
                ten = 0.30
            if ten > 0.0:
                tenacity_sources.append(ten)

            a_shred = float(st.get("armor_shred_percent", 0.0))
            if a_shred == 0.0 and iid == "3071" and iid not in seen_shred_ids:
                a_shred = 0.30
            if a_shred > 0.0:
                armor_shred_sources.append(a_shred)

            m_shred = float(st.get("magic_shred_percent", 0.0))
            if m_shred == 0.0 and iid == "8010" and iid not in seen_shred_ids:
                m_shred = 0.30
            if m_shred > 0.0:
                magic_shred_sources.append(m_shred)

            if iid:
                seen_shred_ids.add(iid)

        armor_shred_pct = 1.0 - float(np.prod([1.0 - s for s in armor_shred_sources])) if armor_shred_sources else 0.0
        magic_shred_pct = 1.0 - float(np.prod([1.0 - s for s in magic_shred_sources])) if magic_shred_sources else 0.0
        total_tenacity = stack_tenacity_multiplicatively(tenacity_sources)

        base_ms = float(base_stats.get("move_speed", 335.0))
        raw_ms = (base_ms + flat_ms_bonus) * (1.0 + pct_ms_bonus)
        net_ms = float(apply_movement_speed_soft_caps(raw_ms, cap1=ms_cap1, cap2=ms_cap2))

        # 2. Vectorized calculations across levels 1..max_level
        base_hp_vec = base_stats["base_hp"] + base_stats["hp_growth"] * growth_mult
        base_ad_vec = base_stats["base_ad"] + base_stats["ad_growth"] * growth_mult
        base_armor_vec = base_stats["base_armor"] + base_stats["armor_growth"] * growth_mult
        base_mr_vec = base_stats["base_mr"] + base_stats["mr_growth"] * growth_mult

        # Attack Speed: Base_AS + AS_Ratio * ((AS_Growth * Growth_Mult) / 100 + Item_AS_Bonus), capped at as_cap
        base_as = float(base_stats["base_attack_speed"])
        as_ratio = float(base_stats.get("attack_speed_ratio") or base_as)
        as_bonus_pct = (base_stats["attack_speed_growth"] * growth_mult) / 100.0 + item_as_bonus
        attack_speed_vec = np.minimum(as_cap, base_as + as_ratio * as_bonus_pct)

        return {
            "levels": levels,
            "base_hp": np.round(base_hp_vec, 2),
            "bonus_hp": np.full(n_levels, bonus_hp, dtype=np.float64),
            "total_hp": np.round(base_hp_vec + bonus_hp, 2),
            "base_ad": np.round(base_ad_vec, 2),
            "bonus_ad": np.full(n_levels, bonus_ad, dtype=np.float64),
            "total_ad": np.round(base_ad_vec + bonus_ad, 2),
            "ap": np.full(n_levels, round(total_ap_scalar, 2), dtype=np.float64),
            "armor": np.round(base_armor_vec + bonus_armor, 2),
            "mr": np.round(base_mr_vec + bonus_mr, 2),
            "attack_speed": np.round(attack_speed_vec, 3),
            "ability_haste": np.full(n_levels, round(ability_haste, 2), dtype=np.float64),
            "crit_chance": np.full(n_levels, round(crit_chance, 4), dtype=np.float64),
            "crit_damage_multiplier": np.full(n_levels, round(crit_damage_mult, 4), dtype=np.float64),
            "expected_aa_crit_multiplier": np.full(n_levels, round(expected_aa_crit_mult, 4), dtype=np.float64),
            "lethality": np.full(n_levels, round(lethality, 2), dtype=np.float64),
            "armor_pen_percent": np.full(n_levels, round(float(armor_pen_pct), 4), dtype=np.float64),
            "magic_pen_flat": np.full(n_levels, magic_pen_flat, dtype=np.float64),
            "magic_pen_percent": np.full(n_levels, round(float(magic_pen_pct), 4), dtype=np.float64),
            "armor_shred_percent": np.full(n_levels, round(float(armor_shred_pct), 4), dtype=np.float64),
            "magic_shred_percent": np.full(n_levels, round(float(magic_shred_pct), 4), dtype=np.float64),
            "move_speed": np.full(n_levels, net_ms, dtype=np.float64),
            "raw_move_speed": np.full(n_levels, round(raw_ms, 2), dtype=np.float64),
            "tenacity": np.full(n_levels, total_tenacity, dtype=np.float64),
            "heal_shield_power": np.full(n_levels, round(heal_shield_power, 4), dtype=np.float64),
            "lifesteal": np.full(n_levels, round(lifesteal, 4), dtype=np.float64),
            "omnivamp": np.full(n_levels, round(omnivamp, 4), dtype=np.float64),
        }
