import math
import re
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union

import numpy as np

_SEASON_VER_RE = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?$")

DEFAULT_ARAM_DISABLED_ITEM_IDS: Set[str] = {
    "3026",  # Guardian Angel
    "6697",  # Hubris
    "2520",  # Bastionbreaker
    "3168",  # Immortal Path
    "3170",  # Swiftmarch
    "3171",  # Crimson Lucidity
    "3172",  # Greaves Tier-3
    "3173",  # Chainlaced Crushers
    "3174",  # Armored Advance
    "3175",  # Spellslinger's Shoes
}


def parse_season_version(patch_version: Optional[str]) -> Tuple[int, int]:
    """
    Parses a Riot internal or display patch version into (season_number, minor_patch).
    Examples:
    - '16.23.1' -> (16, 23)
    - '26.23'   -> (16, 23) (player-facing year >= 25 maps to internal major - 10)
    - '14.22.1' -> (14, 22)
    - None / invalid -> (0, 0)
    """
    if not patch_version:
        return (0, 0)
    m = _SEASON_VER_RE.match(str(patch_version).strip())
    if not m:
        return (0, 0)
    major = int(m.group(1))
    minor = int(m.group(2))
    if major >= 25:
        major -= 10
    return (major, minor)


def apply_movement_speed_soft_caps(
    raw_ms: Union[np.ndarray, float],
    cap1: float = 415.0,
    cap2: float = 490.0,
) -> Union[np.ndarray, float]:
    """
    Applies League of Legends official movement speed soft caps:
    - <= 415: 100% kept
    - 415..490: 80% of excess kept
    - > 490: 50% of excess above 490 kept
    """
    if isinstance(raw_ms, np.ndarray):
        arr = raw_ms.astype(np.float64)
        mid = np.where(arr > cap1, cap1 + (np.minimum(arr, cap2) - cap1) * 0.8, arr)
        final = np.where(arr > cap2, cap1 + (cap2 - cap1) * 0.8 + (arr - cap2) * 0.5, mid)
        return np.round(final, 2)

    val = float(raw_ms)
    if val <= cap1:
        return round(val, 2)
    if val <= cap2:
        return round(cap1 + (val - cap1) * 0.8, 2)
    return round(cap1 + (cap2 - cap1) * 0.8 + (val - cap2) * 0.5, 2)


def stack_tenacity_multiplicatively(sources: Iterable[float]) -> float:
    """Computes total Tenacity via multiplicative stacking: 1 - prod(1 - s_i)."""
    remaining = 1.0
    for src in sources:
        clamped = max(0.0, min(1.0, float(src)))
        remaining *= 1.0 - clamped
    return round(1.0 - remaining, 4)


def _is_boot_item_dict(item: Dict[str, Any]) -> bool:
    tags = set(item.get("tags") or [])
    ug = set(item.get("unique_groups") or [])
    return "Boots" in tags or "Boots" in ug


class SeasonRulesEngine:
    """
    Dynamically derives systemic League of Legends rules and combat physics constants
    from the active patch version and live synchronized Data Dragon / CommunityDragon data.
    Automatically adapts across past, current, and future seasons (14.x, 15.x, 16.x, 17.x+).
    """

    @classmethod
    def resolve_season_physics(
        cls,
        patch_version: Optional[str] = None,
        items: Optional[List[Dict[str, Any]]] = None,
        base_stats: Optional[Dict[str, Any]] = None,
        db_runes: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        season, minor = parse_season_version(patch_version)

        # Era baselines
        if season == 0:
            # Unversioned unit-test baseline (preserves historical 1.75 / 2.5 defaults)
            base_crit_mult = 1.75
            as_cap = 2.5
            role_quests_avail = True
            tier3_boots_avail = True
        elif season <= 14:
            base_crit_mult = 1.75
            as_cap = 2.5
            role_quests_avail = False
            tier3_boots_avail = False
        elif season == 15:
            base_crit_mult = 1.75
            as_cap = 3.0
            role_quests_avail = False
            tier3_boots_avail = True
        else:
            # Season 16+ (26.x+)
            base_crit_mult = 2.00
            as_cap = 3.0
            role_quests_avail = True
            tier3_boots_avail = True

        # Live CDragon CharacterRecord overrides (future season auto-adaptation)
        if base_stats:
            raw_crit = base_stats.get("crit_damage_multiplier")
            if raw_crit is not None and float(raw_crit) > 1.0 and not math.isnan(float(raw_crit)):
                base_crit_mult = round(float(raw_crit), 4)
            raw_as_cap = base_stats.get("attack_speed_cap")
            if raw_as_cap is not None and float(raw_as_cap) > 1.0 and not math.isnan(float(raw_as_cap)):
                as_cap = round(float(raw_as_cap), 3)

        # Live DDragon item catalog introspection
        tier3_boot_ids: Set[str] = set()
        aram_disabled_ids: Set[str] = set(DEFAULT_ARAM_DISABLED_ITEM_IDS)

        if items:
            for it in items:
                iid = str(it.get("item_id", ""))
                if not iid:
                    continue
                gold = int(it.get("gold_total", 0))
                if _is_boot_item_dict(it) and gold >= 1500:
                    tier3_boot_ids.add(iid)
                stats = it.get("stats") or {}
                map12_flag = stats.get("_map_12")
                if map12_flag is False or map12_flag == 0 or map12_flag == 0.0:
                    aram_disabled_ids.add(iid)

            # In future seasons (17+), if a full synced catalog contains zero Tier-3 boots, auto-disable
            if season >= 17 and len(items) >= 25 and not tier3_boot_ids:
                tier3_boots_avail = False
        else:
            tier3_boot_ids = {"3168", "3170", "3171", "3172", "3173", "3174", "3175"}

        live_keystones: List[str] = []
        if db_runes:
            live_keystones = [
                str(r["key"])
                for r in db_runes
                if int(r.get("slot_index", -1)) == 0 and r.get("key")
            ]

        display_season = (season + 10) if season >= 15 else (season if season > 0 else 16)

        return {
            "season_number": season,
            "minor_patch": minor,
            "display_season": display_season,
            "patch_version": patch_version,
            "base_crit_damage_multiplier": base_crit_mult,
            "attack_speed_cap": as_cap,
            "lethality_flat_ratio": 1.0,
            "ms_soft_cap_1": 415.0,
            "ms_soft_cap_2": 490.0,
            "tenacity_floor_sec": 0.30,
            "role_quests_available": role_quests_avail,
            "tier3_boots_available": tier3_boots_avail,
            "tier3_boot_ids": sorted(tier3_boot_ids),
            "aram_disabled_ids": sorted(aram_disabled_ids),
            "live_keystones_count": len(live_keystones),
            "auto_adapted": True,
        }
