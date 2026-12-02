from typing import Any, Dict, List, Optional, Set, Tuple

from app.engine.champion_archetypes import (
    ENCHANTER_ITEM_IDS,
    SUPPORT_ONLY_ITEM_IDS,
    build_lane_starter_plan,
    resolve_champion_archetype,
)
from app.engine.combat_simulator import CombatSimulator
from app.engine.full_rune_page_engine import FullRunePageEngine
from app.engine.game_rules import infer_default_role, resolve_effective_rules
from app.engine.game_state_pivot_engine import (
    SNOWBALL_SPIKE_IDS,
    SNOWBALL_STACK_IDS,
    compute_game_state_score_adjustment,
    is_comeback_anchor_item,
    select_game_state_boot_override,
)
from app.engine.matchup_and_coach_engine import (
    compute_contextual_item_score_delta,
    normalize_match_context,
)
from app.engine.mayhem_augment_engine import MayhemAugmentEngine
from app.engine.passive_and_rune_engine import SUPPORTED_KEYSTONES
from app.engine.stat_aggregator import StatAggregator
from app.schemas.patch_contracts import ChampionPatchDiff

PLAYSTYLE_LABELS: Dict[str, str] = {
    "burst": "Burst / One-Shot",
    "dps": "Sustained DPS",
    "balanced": "Balanced & Survivability (Durability + Tempo)",
}

# Lane/tempo rush items prioritized for Slot 1
FIRST_ITEM_PRIORITY_IDS = {
    "6655",  # Luden's Companion
    "2503",  # Blackfire Torch
    "6657",  # Rod of Ages
    "3003",  # Archangel's Staff
    "3118",  # Malignance
    "6653",  # Liandry's Torment
    "3078",  # Trinity Force
    "3153",  # Blade of the Ruined King
    "6672",  # Kraken Slayer
    "3032",  # Yun Tal Wildarrows
    "3508",  # Essence Reaver
    "3142",  # Youmuu's Ghostblade
    "6697",  # Hubris
    "6698",  # Profane Hydra
    "6699",  # Voltaic Cyclosword
    "6692",  # Eclipse
    "6610",  # Sundered Sky
    "6631",  # Stridebreaker
    "3074",  # Ravenous Hydra
    "3068",  # Sunfire Aegis
    "3084",  # Heartsteel
    "6664",  # Hollow Radiance
    "3071",  # Black Cleaver
    "3146",  # Hextech Gunblade
    "2510",  # Dusk and Dawn
    "6617",  # Moonstone Renewer
    "6620",  # Echoes of Helia
    "3190",  # Locket of the Iron Solari
    "2065",  # Shurelya's Battlesong
}

# Late-game multiplier, percentage penetration, and defensive capstone items (Slots 3-6)
LATE_CAPSTONE_IDS = {
    "3089",  # Rabadon's Deathcap
    "3135",  # Void Staff
    "3137",  # Cryptbloom
    "3036",  # Lord Dominik's Regards
    "3033",  # Mortal Reminder
    "6694",  # Serylda's Grudge
    "3026",  # Guardian Angel
    "3157",  # Zhonya's Hourglass
    "3102",  # Banshee's Veil
    "6665",  # Jak'Sho, The Protean
    "6333",  # Death's Dance
    "3053",  # Sterak's Gage
    "6621",  # Dawncore
}

# Items unavailable on ARAM / ARAM: Mayhem (Map 12) + Season 16 SR Tier-3 Role Quest boots
ARAM_DISABLED_ITEM_IDS = {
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


def analyze_patch_diff_signals(
    champion_patch_diff: Optional[Any],
) -> Dict[str, Any]:
    """
    Inspects recent champion deltas (StatDelta, AbilityDelta, MechanicDelta) to derive
    patch-agnostic and champion-name-independent adaptation signals.
    """
    signals: Dict[str, Any] = {
        "ap_scaling_buffed": False,
        "ad_scaling_buffed": False,
        "onhit_buffed": False,
        "cd_or_mana_nerfed": False,
        "defensive_buffed": False,
        "range_buffed": False,
        "adaptation_notes": [],
    }
    if not champion_patch_diff:
        return signals

    diff_dict = (
        champion_patch_diff.model_dump()
        if hasattr(champion_patch_diff, "model_dump")
        else (champion_patch_diff if isinstance(champion_patch_diff, dict) else {})
    )

    for st in diff_dict.get("stat_deltas") or []:
        sname = str(st.get("stat_name", "")).lower()
        direction = str(st.get("direction", "")).upper()
        if sname == "attack_range" and direction == "BUFF":
            signals["range_buffed"] = True
        if sname in ("base_hp", "hp_growth", "base_armor", "armor_growth", "base_mr", "mr_growth") and direction == "BUFF":
            signals["defensive_buffed"] = True

    for ab in diff_dict.get("ability_deltas") or []:
        old_cd = ab.get("old_cooldown") or []
        new_cd = ab.get("new_cooldown") or []
        if old_cd and new_cd and (sum(new_cd) / len(new_cd)) > (sum(old_cd) / len(old_cd)) + 1e-3:
            signals["cd_or_mana_nerfed"] = True

        old_mana = ab.get("old_mana_cost") or []
        new_mana = ab.get("new_mana_cost") or []
        if old_mana and new_mana and (sum(new_mana) / len(new_mana)) > (sum(old_mana) / len(old_mana)) + 1e-3:
            signals["cd_or_mana_nerfed"] = True

        for sc in ab.get("scaling_changes") or []:
            sc_stat = str(sc.get("scaling_stat", "")).lower()
            old_r = float(sc.get("old_ratio", 0.0))
            new_r = float(sc.get("new_ratio", 0.0))
            if new_r > old_r + 1e-4:
                if sc_stat == "ap":
                    signals["ap_scaling_buffed"] = True
                elif sc_stat in ("ad", "total_ad", "bonus_ad"):
                    signals["ad_scaling_buffed"] = True

    for mc in diff_dict.get("mechanic_deltas") or []:
        fname = str(mc.get("field_name", "")).lower()
        direction = str(mc.get("direction", "")).upper()
        if direction == "BUFF":
            if "onhit" in fname:
                signals["onhit_buffed"] = True
            if any(tok in fname for tok in ("shield", "heal", "hp", "armor", "mr")):
                signals["defensive_buffed"] = True
            if "ap" in fname and "ratio" in fname:
                signals["ap_scaling_buffed"] = True
            if "ad" in fname and "ratio" in fname:
                signals["ad_scaling_buffed"] = True

    notes: List[str] = []
    if signals["cd_or_mana_nerfed"]:
        notes.append("Ability Haste and Mana items were prioritized to offset increased cooldown / mana costs.")
    if signals["onhit_buffed"]:
        notes.append("Attack speed and On-Hit items were prioritized following the On-Hit buff.")
    if signals["range_buffed"]:
        notes.append("Sustained DPS items were rewarded to leverage the increased attack range.")
    if signals["ap_scaling_buffed"]:
        notes.append("High-AP and Magic Penetration synergies were boosted following the AP ratio buff.")
    if signals["ad_scaling_buffed"]:
        notes.append("High-AD and Ability Haste synergies were boosted following the AD ratio buff.")
    if signals["defensive_buffed"]:
        notes.append("Survivability items received higher weight in balanced builds following the shield/durability buff.")
    signals["adaptation_notes"] = notes
    return signals


def infer_champion_profile(
    abilities: Dict[str, Any],
    tags: Optional[List[str]] = None,
    partype: Optional[str] = None,
    base_stats: Optional[Dict[str, Any]] = None,
    patch_signals: Optional[Dict[str, Any]] = None,
    champion_key: Optional[str] = None,
    role: Optional[str] = None,
    off_meta: bool = False,
) -> Dict[str, Any]:
    """
    Infers a complete gameplay kit profile from authoritative 16-subclass metadata
    (when champion_key is known) plus ability scalings, attack range, cooldown cadence,
    mana burn, raw mechanic keys, and recent patch signals.
    """
    tags_set = set(tags or [])
    base_stats = base_stats or {}
    patch_signals = patch_signals or {}

    sum_ap = 0.0
    sum_ad = 0.0
    sum_tank = 0.0
    basic_max_cds: List[float] = []
    basic_max_manas: List[float] = []

    for slot in ("Q", "W", "E", "R"):
        ab = (abilities or {}).get(slot) or {}
        scaling = ab.get("scaling") or {}
        sum_ap += float(scaling.get("ap", 0.0))
        sum_ad += float(scaling.get("total_ad", 0.0)) + float(scaling.get("bonus_ad", 0.0))
        sum_tank += (
            float(scaling.get("armor", 0.0))
            + float(scaling.get("mr", 0.0))
            + float(scaling.get("bonus_hp", 0.0))
        )
        if slot in ("Q", "W", "E"):
            cds = [float(x) for x in (ab.get("cooldown") or []) if float(x) > 0]
            if cds and cds[-1] >= 2.0:
                basic_max_cds.append(cds[-1])
            manas = [float(x) for x in (ab.get("mana_cost") or []) if float(x) > 0]
            if manas:
                basic_max_manas.append(manas[-1])

    raw_spells = (abilities or {}).get("_raw_spells") or {}
    has_onhit_kit = bool(patch_signals.get("onhit_buffed"))
    has_shield_or_heal = False
    for sp_data in raw_spells.values():
        if not isinstance(sp_data, dict):
            continue
        all_keys = list((sp_data.get("data_values") or {}).keys()) + list(
            (sp_data.get("calculations") or {}).keys()
        )
        for k in all_keys:
            kl = str(k).lower()
            if "onhit" in kl:
                has_onhit_kit = True
            if "shield" in kl or "heal" in kl:
                has_shield_or_heal = True

    arch = resolve_champion_archetype(
        champion_key=champion_key,
        role=role,
        tags=tags,
        partype=partype,
        off_meta=off_meta,
    )

    is_marksman = "Marksman" in tags_set
    is_tank = "Tank" in tags_set and sum_ap < 1.3 and sum_ad < 1.8

    if arch and not off_meta:
        dmg_type = arch["damage_type"]
        subclass = arch["subclass"]
        is_ap_user = dmg_type in ("magic", "mixed") or subclass in ("ap_bruiser", "ap_assassin", "enchanter_support")
        is_ad_user = dmg_type in ("physical", "mixed") or subclass in ("onhit_duelist", "bruiser_diver", "juggernaut", "ad_assassin", "crit_marksman", "onhit_marksman", "spell_caster_adc")
        if subclass in ("vanguard_tank", "engage_tank_support"):
            is_tank = True
        elif subclass in ("onhit_duelist", "bruiser_diver", "juggernaut", "ad_assassin", "ap_bruiser"):
            is_tank = False
        if subclass in ("crit_marksman", "onhit_marksman", "spell_caster_adc"):
            is_marksman = True
    else:
        is_ap_only_marksman = is_marksman and "Mage" in tags_set and sum_ap >= 0.8 and sum_ad < 0.3
        # Incidental AP ratios on physical Fighters/Assassins (e.g., Irelia, Jax, Briar) must NOT flip is_ap_user in standard mode
        fighter_or_assassin_ad_dominant = bool(tags_set & {"Fighter", "Assassin"}) and "Mage" not in tags_set and sum_ad >= 0.4
        if off_meta:
            is_ap_user = sum_ap >= 0.55 or ("Mage" in tags_set and sum_ap >= sum_ad)
            is_ad_user = sum_ad >= 0.55 or is_marksman or bool(tags_set & {"Fighter", "Assassin"})
        else:
            is_ap_user = (
                (sum_ap >= 0.65 and not (is_marksman and sum_ad >= sum_ap) and not fighter_or_assassin_ad_dominant)
                or ("Mage" in tags_set and sum_ap >= sum_ad)
            )
            is_ad_user = (
                sum_ad >= 0.65
                or (is_marksman and not is_ap_only_marksman)
                or (bool(tags_set & {"Fighter", "Assassin"}) and sum_ad >= sum_ap)
            )
        if not is_ap_user and not is_ad_user:
            if "Mage" in tags_set or "Support" in tags_set:
                is_ap_user = True
            else:
                is_ad_user = True

    uses_mana = (partype or "Mana").strip().lower() == "mana"

    default_range = 175.0 if (tags_set & {"Tank", "Fighter", "Assassin"} and not (tags_set & {"Marksman", "Mage"})) else 550.0
    attack_range = float(base_stats.get("attack_range", default_range))
    is_melee = attack_range <= 300.0
    is_ranged = not is_melee

    min_basic_cd = round(min(basic_max_cds), 2) if basic_max_cds else 7.0
    avg_basic_cd = round(sum(basic_max_cds) / len(basic_max_cds), 2) if basic_max_cds else 9.0
    mana_burn_per_sec = round(sum(basic_max_manas) / max(3.0, avg_basic_cd), 2) if (uses_mana and basic_max_manas) else 0.0

    # Derive gameplay flags cleanly while guarding physical Fighters/Marksmen against phantom AP classification
    subclass_val = arch["subclass"] if arch else None
    is_aa_onhit_mage = (
        (subclass_val == "ap_bruiser" and champion_key in ("Azir", "Kayle", "Teemo"))
        or (is_ap_user and not is_ad_user and ("Marksman" in tags_set or has_onhit_kit) and (off_meta or not arch or arch["damage_type"] == "magic"))
    )
    if champion_key in ("Irelia", "Jax", "MasterYi", "Belveth", "Viego", "Yasuo", "Yone") and not off_meta:
        is_aa_onhit_mage = False

    is_ranged_control_mage = (
        is_ap_user
        and not is_ad_user
        and is_ranged
        and not is_aa_onhit_mage
        and "Assassin" not in tags_set
        and "Fighter" not in tags_set
        and subclass_val not in ("enchanter_support", "engage_tank_support")
    )
    is_spell_caster_adc = (
        subclass_val == "spell_caster_adc"
        or (is_marksman and is_ad_user and uses_mana and ("Mage" in tags_set or "Assassin" in tags_set or sum_ad >= 2.8))
    )
    is_crit_marksman = (
        subclass_val == "crit_marksman"
        or (is_marksman and is_ad_user and not is_spell_caster_adc and subclass_val != "onhit_marksman")
    )
    is_ap_bruiser_or_tank = (
        subclass_val == "ap_bruiser"
        or (is_melee and is_ap_user and bool(tags_set & {"Tank", "Fighter"}))
    )

    if arch and not off_meta:
        kit_archetype_label = arch["subclass_label"]
    elif off_meta:
        kit_archetype_label = f"Off-Meta / Hybrid Explorer ({arch['subclass_label'] if arch else 'Flex'})"
    elif is_aa_onhit_mage:
        kit_archetype_label = "On-Hit Mage / Marksman"
    elif is_ranged_control_mage:
        kit_archetype_label = "Long-Range Control / Burst Mage"
    elif is_spell_caster_adc:
        kit_archetype_label = "Spell-Caster ADC"
    elif is_crit_marksman:
        kit_archetype_label = "Crit & Sustained DPS Marksman"
    elif is_ap_bruiser_or_tank:
        kit_archetype_label = "Melee AP Fighter / Tank"
    elif is_tank:
        kit_archetype_label = "Frontline Tank"
    elif is_ap_user and "Assassin" in tags_set:
        kit_archetype_label = "Mobile AP Assassin"
    elif is_ad_user and "Assassin" in tags_set:
        kit_archetype_label = "AD Assassin / Skirmisher"
    elif is_ad_user:
        kit_archetype_label = "AD Fighter"
    else:
        kit_archetype_label = "Hybrid / Versatile Champion"

    return {
        "champion_key": champion_key,
        "subclass": subclass_val,
        "damage_type": arch["damage_type"] if arch else ("mixed" if (is_ap_user and is_ad_user) else ("magic" if is_ap_user else "physical")),
        "core_items": arch["core_items"] if arch else [],
        "skill_order": arch["skill_order"] if arch else "Q > E > W",
        "cannot_buy_boots": bool(arch["cannot_buy_boots"]) if arch else False,
        "crit_cap_items": int(arch["crit_cap_items"]) if arch else 4,
        "no_attack_speed": bool(arch["no_attack_speed"]) if arch else False,
        "off_meta": bool(off_meta),
        "sum_ap": round(sum_ap, 3),
        "sum_ad": round(sum_ad, 3),
        "sum_tank": round(sum_tank, 3),
        "is_ap_user": is_ap_user,
        "is_ad_user": is_ad_user,
        "is_hybrid": is_ap_user and is_ad_user,
        "is_marksman": is_marksman,
        "is_tank": is_tank,
        "uses_mana": uses_mana,
        "partype": partype or "Mana",
        "attack_range": attack_range,
        "is_melee": is_melee,
        "is_ranged": is_ranged,
        "min_basic_cd": min_basic_cd,
        "avg_basic_cd": avg_basic_cd,
        "mana_burn_per_sec": mana_burn_per_sec,
        "has_onhit_kit": has_onhit_kit,
        "has_shield_or_heal": has_shield_or_heal,
        "is_aa_onhit_mage": is_aa_onhit_mage,
        "is_ranged_control_mage": is_ranged_control_mage,
        "is_spell_caster_adc": is_spell_caster_adc,
        "is_crit_marksman": is_crit_marksman,
        "is_ap_bruiser_or_tank": is_ap_bruiser_or_tank,
        "kit_archetype_label": kit_archetype_label,
        "patch_signals": patch_signals,
        "tags": sorted(tags_set),
    }


def _is_boot_item(item: Dict[str, Any]) -> bool:
    tags = set(item.get("tags") or [])
    ug = set(item.get("unique_groups") or [])
    return "Boots" in tags or "Boots" in ug


def filter_candidate_items(
    items: List[Dict[str, Any]],
    profile: Dict[str, Any],
    game_map: str = "sr",
    rules: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Filters out items incompatible with the active map, champion subclass, and Ranked discipline
    (e.g., blocking pure AP items on physical Irelia/Jax in standard Ranked mode, Guardian Angel/Hubris
    on ARAM, support aura items on solo laners, and crit/attack-speed items on Urgot).
    When off_meta=True, relaxes damage-type restrictions for hybrid experimentation.
    """
    valid: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    is_aram_family = game_map in ("aram", "aram_mayhem")
    aram_disabled = set((rules or {}).get("season_physics", {}).get("aram_disabled_ids") or ARAM_DISABLED_ITEM_IDS)
    off_meta = bool(profile.get("off_meta", False))
    subclass = str(profile.get("subclass") or "")
    dmg_type = str(profile.get("damage_type") or "")
    all_raw_ids = {str(i.get("item_id", "")) for i in items}

    # Only enforce narrow support-only pool restriction when the DB has full support item coverage
    enforce_enchanter_pool = subclass == "enchanter_support" and not off_meta and len(all_raw_ids & ENCHANTER_ITEM_IDS) >= 4
    enforce_tank_support_pool = subclass == "engage_tank_support" and not off_meta and sum(
        1 for it in items if int(it.get("gold_total", 0)) >= 2000 and not _is_boot_item(it)
        and (float((it.get("stats") or {}).get("armor", 0)) >= 25 or float((it.get("stats") or {}).get("mr", 0)) >= 25)
    ) >= 4

    for item in items:
        iid = str(item.get("item_id", ""))
        if not iid or iid in seen_ids:
            continue
        seen_ids.add(iid)

        if is_aram_family and iid in aram_disabled:
            continue

        gold = int(item.get("gold_total", 0))
        stats = {k: v for k, v in (item.get("stats") or {}).items() if not k.startswith("_")}
        ug = set(item.get("unique_groups") or [])

        if gold < 2000 or _is_boot_item(item):
            continue
        if not stats:
            continue

        ap = float(stats.get("ap", 0.0))
        ad = float(stats.get("ad", 0.0))
        hp = float(stats.get("hp", 0.0))
        armor = float(stats.get("armor", 0.0))
        mr = float(stats.get("mr", 0.0))
        mana = float(stats.get("mana", 0.0))
        attack_speed = float(stats.get("attack_speed", 0.0))
        crit = float(stats.get("crit_chance", 0.0))
        lethality = float(stats.get("lethality", 0.0))
        armor_pen = float(stats.get("armor_pen_percent", 0.0))
        magic_pen = float(stats.get("magic_pen_flat", 0.0)) + float(stats.get("magic_pen_percent", 0.0))

        # Avoid recommending heavy mana items on resourceless champions
        if not profile["uses_mana"] and mana >= 400.0:
            continue

        # Block low-gold support aura items on solo-carry champions (except Ivern & Support subclasses)
        if not off_meta and subclass not in ("enchanter_support", "engage_tank_support", "mage_poke_support") and iid in SUPPORT_ONLY_ITEM_IDS:
            continue

        # Strict Ranked Support subclasses
        if enforce_enchanter_pool:
            if profile.get("champion_key") == "Senna":
                if ap > 0 and ad == 0:
                    continue
            elif iid not in ENCHANTER_ITEM_IDS:
                continue
        elif enforce_tank_support_pool:
            has_def = hp >= 150.0 or armor >= 25.0 or mr >= 25.0
            if not has_def or lethality > 0.0 or crit > 0.0 or ap >= 50.0 or ad >= 35.0:
                continue

        # Strict Ranked Physical Discipline (blocks Rabadon/Nashor/Shadowflame/Stormsurge/Luden/Lich Bane on AD champs)
        is_pure_ap_item = (ap > 0.0 or magic_pen > 0.0) and ad == 0.0 and lethality == 0.0 and crit == 0.0
        is_pure_ad_item = (ad > 0.0 or lethality > 0.0 or armor_pen > 0.0 or crit > 0.0) and ap == 0.0

        if not off_meta and dmg_type == "physical":
            # Allow defensive MR+AS on-hit (Wit's End) and hybrid Terminus (3302), block all pure AP caster items
            if is_pure_ap_item and iid not in ("3091", "3302"):
                continue
            if iid in ("3115", "3100", "2510", "3146", "3089", "4645", "4646", "6655", "2503", "6653", "3135", "3137", "3157", "3102"):
                continue

        # Urgot & similar no-crit/no-AS constraints
        if not off_meta and profile.get("no_attack_speed"):
            if crit > 0.0 or (attack_speed >= 0.25 and hp == 0.0):
                continue

        # Standard Pure AP rules (applies both with and without curated metadata)
        if not off_meta and profile["is_ap_user"] and not profile["is_ad_user"] and not profile["is_tank"]:
            if is_pure_ad_item:
                continue
            if ap == 0.0 and magic_pen == 0.0 and iid not in ENCHANTER_ITEM_IDS:
                continue
            if profile.get("is_ranged_control_mage"):
                if "Spellblade" in ug or iid == "3100":
                    continue
                if attack_speed >= 0.25 or iid == "3115":
                    continue
            elif (
                attack_speed >= 0.35
                and not profile.get("is_aa_onhit_mage")
                and subclass != "ap_bruiser"
                and "Assassin" not in profile["tags"]
                and "Fighter" not in profile["tags"]
            ):
                continue

        # Standard Pure AD / Marksman rules
        if not off_meta and profile["is_ad_user"] and not profile["is_ap_user"] and not profile["is_tank"]:
            if is_pure_ap_item and iid not in ("3091", "3302"):
                continue
            if ad == 0.0 and attack_speed == 0.0 and crit == 0.0 and lethality == 0.0 and hp < 300.0:
                continue
            if profile.get("is_spell_caster_adc") and ad == 0.0 and attack_speed >= 0.35 and crit > 0.0:
                continue
            if profile.get("is_marksman") and "Assassin" not in profile["tags"]:
                if iid == "3179":  # Umbral Glaive
                    continue
                if profile.get("is_crit_marksman") and lethality > 0.0 and crit == 0.0 and attack_speed == 0.0:
                    continue

        # Frontline Tank discipline: block glass-cannon AP/Lethality/Crit items
        if not off_meta and profile["is_tank"] and not enforce_tank_support_pool:
            has_tank_stat = hp >= 200.0 or armor >= 25.0 or mr >= 25.0
            if not has_tank_stat:
                continue
            if lethality > 0.0 or crit > 0.0:
                continue
            if ap > 0.0 and dmg_type == "physical":
                continue

        # In Off-Meta Explorer mode on ranged/fighter champs, ensure items provide actual AP or AD or Tank scaling stats
        if off_meta and ap == 0.0 and ad == 0.0 and attack_speed == 0.0 and hp < 200.0:
            continue

        valid.append(item)

    return valid


def select_optimal_boot(
    all_items: List[Dict[str, Any]],
    profile: Dict[str, Any],
    playstyle: str,
    target_profile: str,
    rules: Dict[str, Any],
    match_context: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Selects the best boot item for the champion subclass, playstyle, map mode,
    matchup threats (knockup vs hard stun CC, physical burst), and active Season rules.
    Returns None when champion_key == 'Cassiopeia' (cannot purchase boots).
    """
    if profile.get("cannot_buy_boots"):
        return None

    is_aram_family = str(rules.get("game_map", "sr")) in ("aram", "aram_mayhem")
    season_phys = rules.get("season_physics") or {}
    aram_disabled = set(season_phys.get("aram_disabled_ids") or ARAM_DISABLED_ITEM_IDS)
    tier3_boot_ids = set(season_phys.get("tier3_boot_ids") or [])
    threats = set((match_context or {}).get("enemy_threats") or [])
    opp_traits = (match_context or {}).get("opponent_traits") or {}

    boots = {
        str(i["item_id"]): i
        for i in all_items
        if _is_boot_item(i)
        and int(i.get("gold_total", 0)) >= 900
        and not (is_aram_family and str(i["item_id"]) in aram_disabled)
    }
    if not boots:
        return None

    use_tier3 = bool(rules.get("tier3_boots")) and not is_aram_family
    subclass = str(profile.get("subclass") or "")
    knockup_only = "knockup_cc" in threats and "hard_stun_cc" not in threats
    need_tenacity = "hard_stun_cc" in threats
    need_steelcaps = (
        "crit_heavy" in threats
        or ("burst_assassin" in threats and opp_traits.get("damage_type") == "physical")
        or (opp_traits.get("is_allin_burst") and opp_traits.get("damage_type") == "physical")
    )

    if use_tier3:
        if profile["is_tank"] or subclass in ("juggernaut", "engage_tank_support"):
            preferred = ["3174", "3173", "3171", "3047", "3111"]
        elif subclass in ("onhit_duelist",):
            preferred = ["3173", "3174", "3172", "3047", "3111", "3006"]
        elif profile["is_ap_user"] and not profile["is_ad_user"]:
            if profile.get("is_aa_onhit_mage") and playstyle == "dps":
                preferred = ["3175", "3172", "3171", "3020", "3006"]
            else:
                preferred = ["3171", "3175", "3173", "3158", "3020"] if playstyle == "balanced" else ["3175", "3171", "3020"]
        elif profile.get("is_spell_caster_adc"):
            preferred = ["3171", "3158", "3172", "3006", "3174"]
        elif profile["is_marksman"] or (playstyle == "dps" and profile["is_ad_user"] and not profile["is_ap_user"]):
            preferred = ["3172", "3006", "3171", "3174"]
        else:
            preferred = ["3171", "3174", "3173", "3170", "3158", "3047"]
        if tier3_boot_ids:
            # Keep dynamically discovered Tier-3 boots prioritized when present
            preferred = [pid for pid in preferred if (pid in tier3_boot_ids or pid not in boots or int(boots[pid].get("gold_total", 0)) < 1500)] + sorted(tier3_boot_ids)
    else:
        if subclass in ("enchanter_support",):
            preferred = ["3158", "3009", "3111", "3047"]
        elif subclass in ("engage_tank_support",):
            preferred = ["3047", "3111", "3009", "3158"]
        elif profile["is_tank"] or (playstyle == "balanced" and not profile["is_marksman"] and not profile["is_ap_user"]):
            preferred = ["3047", "3111", "3158", "3009"] if target_profile != "squishy" else ["3111", "3047", "3158"]
        elif subclass in ("onhit_duelist", "bruiser_diver"):
            preferred = ["3047", "3111", "3006", "3158"] if target_profile != "squishy" else ["3111", "3047", "3006"]
        elif profile["is_ap_user"] and not profile["is_ad_user"]:
            if profile.get("is_aa_onhit_mage") and playstyle == "dps":
                preferred = ["3020", "3006", "3158"]
            else:
                preferred = ["3158", "3020", "3111"] if playstyle == "balanced" else ["3020", "3158", "3009"]
        elif profile.get("is_spell_caster_adc"):
            preferred = ["3158", "3006", "3047", "3111"]
        elif profile["is_marksman"] or (playstyle == "dps" and profile["is_ad_user"] and not profile["is_ap_user"]):
            preferred = ["3006", "3158", "3047", "3111", "3009"]
        elif rules.get("role") == "support":
            preferred = ["3158", "3009", "3111", "3047"]
        else:
            preferred = ["3158", "3047", "3111", "3006", "3009"]

    if knockup_only:
        # Tenacity has 0% effect on knockups: deprioritize Mercury's Treads (3111 / 3173)
        preferred = [pid for pid in preferred if pid not in ("3111", "3173")] + [pid for pid in preferred if pid in ("3111", "3173")]
    elif need_tenacity and not use_tier3:
        preferred = ["3111"] + [pid for pid in preferred if pid != "3111"]
    elif need_steelcaps and not use_tier3:
        preferred = ["3047"] + [pid for pid in preferred if pid != "3047"]

    chosen = next((boots[pid] for pid in preferred if pid in boots), next(iter(boots.values())))
    slot_type = (
        "role_quest_boot"
        if rules.get("separate_boot_slot")
        else ("tier3_boot" if use_tier3 else "standard_boot")
    )
    return {
        "item_id": str(chosen["item_id"]),
        "name": chosen["name"],
        "gold_total": int(chosen.get("gold_total", 0)),
        "stats": {k: v for k, v in (chosen.get("stats") or {}).items() if not k.startswith("_")},
        "unique_groups": chosen.get("unique_groups") or ["Boots"],
        "icon_url": chosen.get("icon_url"),
        "is_boot": True,
        "slot_type": slot_type,
    }


def order_build_items(
    legendaries: List[Dict[str, Any]],
    boot: Optional[Dict[str, Any]],
    profile: Dict[str, Any],
    rules: Dict[str, Any],
    game_state: str = "even",
) -> List[Dict[str, Any]]:
    """
    Orders selected legendary items and optional boots into a realistic match buy order:
    1st Core -> Boots -> 2nd -> 3rd -> 4th -> 5th (-> 6th).
    """
    core_list = list(profile.get("core_items") or [])

    def _buy_priority(item: Dict[str, Any]) -> Tuple[int, int]:
        iid = str(item.get("item_id", ""))
        stats = item.get("stats") or {}
        mana = float(stats.get("mana", 0.0))
        gold = int(item.get("gold_total", 3000))

        # 0: Signature first rush core item when recognized
        if core_list and iid == core_list[0] and game_state != "behind":
            return (0, gold)
        if profile.get("uses_mana") and profile.get("is_ap_user") and mana >= 400.0 and profile.get("subclass") != "enchanter_support":
            return (0, gold)
        if profile.get("is_spell_caster_adc") and iid in ("3078", "3004", "3508"):
            return (0, gold)
        if profile.get("is_aa_onhit_mage") and iid == "3115":
            return (0, gold)

        if game_state == "behind":
            if is_comeback_anchor_item(item) and gold <= 3100:
                return (1, gold)
            if gold >= 3400 or iid in SNOWBALL_STACK_IDS:
                return (4, gold)

        if game_state == "ahead" and iid in (SNOWBALL_STACK_IDS | SNOWBALL_SPIKE_IDS):
            return (1, gold)

        if iid in FIRST_ITEM_PRIORITY_IDS:
            return (1, gold)
        if iid in LATE_CAPSTONE_IDS or float(stats.get("ap_multiplier", 0.0)) > 0:
            return (3, gold)
        return (2, gold)

    sorted_legs = sorted(legendaries, key=_buy_priority)
    formatted_legs = [
        {
            "item_id": str(i["item_id"]),
            "name": i["name"],
            "gold_total": int(i.get("gold_total", 0)),
            "stats": {k: v for k, v in (i.get("stats") or {}).items() if not k.startswith("_")},
            "icon_url": i.get("icon_url"),
            "is_boot": False,
            "slot_type": "legendary",
        }
        for i in sorted_legs
    ]

    ordered: List[Dict[str, Any]] = []
    if formatted_legs:
        ordered.append(formatted_legs[0])
    if boot:
        ordered.append(boot)
    ordered.extend(formatted_legs[1:])

    for idx, entry in enumerate(ordered, start=1):
        entry["buy_order"] = idx
    return ordered


def select_candidate_keystones(profile: Dict[str, Any]) -> List[str]:
    """Selects 4-5 best-fitting keystone candidates for the champion's subclass."""
    tags = set(profile.get("tags") or [])
    subclass = str(profile.get("subclass") or "")
    candidates: List[str] = []

    if subclass == "enchanter_support":
        candidates = ["SummonAery", "ArcaneComet", "Conqueror", "FleetFootwork"]
    elif subclass == "engage_tank_support" or profile["is_tank"]:
        candidates = ["Aftershock", "GraspOfTheUndying", "PhaseRush", "Conqueror"]
    elif subclass in ("onhit_duelist", "bruiser_diver", "juggernaut"):
        candidates = ["Conqueror", "LethalTempo", "PressTheAttack", "GraspOfTheUndying", "HailOfBlades"]
    elif profile.get("is_aa_onhit_mage"):
        candidates = ["LethalTempo", "Conqueror", "PressTheAttack", "FirstStrike", "Electrocute"]
    elif profile.get("is_spell_caster_adc"):
        candidates = ["PressTheAttack", "Conqueror", "FirstStrike", "LethalTempo", "FleetFootwork"]
    elif subclass == "onhit_marksman":
        candidates = ["LethalTempo", "PressTheAttack", "FleetFootwork", "Conqueror"]
    elif profile.get("is_marksman"):
        candidates = ["LethalTempo", "PressTheAttack", "FleetFootwork", "Conqueror", "HailOfBlades"]
    elif subclass == "artillery_poke_mage" or subclass == "mage_poke_support":
        candidates = ["ArcaneComet", "FirstStrike", "DarkHarvest", "SummonAery", "Electrocute"]
    elif profile["is_ap_user"] and not profile["is_ad_user"]:
        candidates = ["Electrocute", "ArcaneComet", "Conqueror", "PhaseRush", "FirstStrike"]
    elif "Assassin" in tags:
        candidates = ["Electrocute", "FirstStrike", "Conqueror", "DarkHarvest", "HailOfBlades"]
    elif "Fighter" in tags:
        candidates = ["Conqueror", "PressTheAttack", "GraspOfTheUndying", "LethalTempo", "Electrocute"]
    else:
        candidates = ["Conqueror", "Electrocute", "PressTheAttack", "FirstStrike", "ArcaneComet"]

    return [k for k in candidates if k in SUPPORTED_KEYSTONES]


def _has_unique_conflict(
    existing_items: List[Dict[str, Any]],
    candidate: Dict[str, Any],
    profile: Optional[Dict[str, Any]] = None,
) -> bool:
    cand_id = str(candidate.get("item_id"))
    cand_groups = set(candidate.get("unique_groups") or [])
    for it in existing_items:
        if str(it.get("item_id")) == cand_id:
            return True
        if cand_groups and (cand_groups & set(it.get("unique_groups") or [])):
            return True

    # Yasuo / Yone passive doubles crit: block adding a 3rd crit item
    if profile and int(profile.get("crit_cap_items", 4)) <= 2:
        cand_crit = float((candidate.get("stats") or {}).get("crit_chance", 0.0))
        if cand_crit > 0.0:
            existing_crit_items = sum(
                1 for it in existing_items if float((it.get("stats") or {}).get("crit_chance", 0.0)) > 0.0
            )
            if existing_crit_items >= 2:
                return True
    return False


class BuildOptimizerEngine:
    """
    Constrained Beam Search optimizer aware of all 173 champion subclasses,
    Season 16 Role Quests (Level 20 Top, Tier-3 Boots Mid, 7-item ADC),
    and game mode rules (Summoner's Rift / ARAM / ARAM: Mayhem / Swiftplay).
    """

    @staticmethod
    def _score_simulation(
        sim: Dict[str, Any],
        base_stats: Dict[str, float],
        items: List[Dict[str, Any]],
        objective: str,
        profile: Dict[str, Any],
        rules: Dict[str, Any],
        game_state: str = "even",
        patch_version: Optional[str] = None,
        match_context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[float, Dict[str, Any]]:
        curves = sim["level_curves"]
        max_idx = len(curves) - 1
        lvl11 = curves[10]
        lvl_late = curves[max_idx]
        total_gold = max(1, sum(int(i.get("gold_total", 0)) for i in items))

        early_w = float(rules.get("early_spike_weight", 1.0))
        mid_share = min(0.65, 0.45 * early_w)
        late_share = 1.0 - mid_share

        burst_val = mid_share * lvl11["new_burst"] + late_share * lvl_late["new_burst"]
        dps_val = mid_share * lvl11["new_dps"] + late_share * lvl_late["new_dps"]
        ttk_val = mid_share * lvl11["new_ttk_sec"] + late_share * lvl_late["new_ttk_sec"]

        stat_vecs = StatAggregator.compute_level_vectors(
            base_stats,
            items,
            max_level=int(rules.get("max_level", 18)),
            patch_version=patch_version,
            season_physics=rules.get("season_physics"),
        )
        ehp_bonus = 1.0 + float(sim.get("active_effects", {}).get("ehp_bonus_pct", 0.0)) / 100.0
        phys_ehp_11 = float(stat_vecs["total_hp"][10] * (1.0 + stat_vecs["armor"][10] / 100.0) * ehp_bonus)
        magic_ehp_11 = float(stat_vecs["total_hp"][10] * (1.0 + stat_vecs["mr"][10] / 100.0) * ehp_bonus)
        avg_ehp_11 = 0.5 * (phys_ehp_11 + magic_ehp_11)
        ah = float(stat_vecs["ability_haste"][0])

        real_items = [i for i in items if i.get("item_id") != "rune_page_bonuses" and not i.get("is_boot")]
        item_ids = {str(i.get("item_id", "")) for i in real_items}
        total_mana = sum(float((i.get("stats") or {}).get("mana", 0.0)) for i in real_items)
        total_crit = sum(float((i.get("stats") or {}).get("crit_chance", 0.0)) for i in real_items)
        total_ap = sum(float((i.get("stats") or {}).get("ap", 0.0)) for i in real_items)
        total_ad = sum(float((i.get("stats") or {}).get("ad", 0.0)) for i in real_items)
        total_as = sum(float((i.get("stats") or {}).get("attack_speed", 0.0)) for i in real_items)
        bonus_hp = sum(float((i.get("stats") or {}).get("hp", 0.0)) for i in real_items)
        bonus_resists = sum(
            float((i.get("stats") or {}).get("armor", 0.0)) + float((i.get("stats") or {}).get("mr", 0.0))
            for i in real_items
        )
        mana_item_count = sum(1 for i in real_items if float((i.get("stats") or {}).get("mana", 0.0)) >= 400.0)
        has_spellblade = any(
            "Spellblade" in (i.get("unique_groups") or []) or str(i.get("item_id")) in ("3078", "3100", "6662", "2510")
            for i in real_items
        )

        is_aram_family = rules.get("game_map") in ("aram", "aram_mayhem")
        subclass = str(profile.get("subclass") or "")
        off_meta = bool(profile.get("off_meta", False))

        mana_bonus = 0.0
        if profile.get("uses_mana") and (
            profile.get("is_ap_user") or profile.get("is_spell_caster_adc") or is_aram_family
        ):
            mana_bonus = min(600.0, total_mana) * 0.24 * float(rules.get("mana_priority_weight", 1.0))
            if mana_item_count >= 3:
                mana_bonus -= (mana_item_count - 2) * 140.0

        kit_bonus = 0.0
        patch_signals = profile.get("patch_signals") or {}

        # High-Elo Ranked core synergy bonus (dynamic to current DB pool & patch deltas)
        if not off_meta:
            core_set = list(profile.get("core_items") or [])
            for idx, cid in enumerate(core_set):
                if cid in item_ids:
                    kit_bonus += 260.0 if idx < 2 else (190.0 if idx < 4 else 140.0)

        # 1. On-Hit Mage / Marksman
        if profile.get("is_aa_onhit_mage"):
            if total_as >= 0.35:
                kit_bonus += 260.0 if patch_signals.get("onhit_buffed") else 150.0
            if "3115" in item_ids:
                kit_bonus += 240.0 if patch_signals.get("onhit_buffed") else 120.0

        # 2. Spell-Caster ADC
        if profile.get("is_spell_caster_adc"):
            if has_spellblade:
                kit_bonus += 320.0
            if "3004" in item_ids or "3508" in item_ids:
                kit_bonus += 280.0
            kit_bonus += min(65.0, ah) * 6.0
            pure_leth_count = sum(
                1
                for i in real_items
                if float((i.get("stats") or {}).get("lethality", 0.0)) > 0
                and float((i.get("stats") or {}).get("crit_chance", 0.0)) == 0
                and str(i.get("item_id")) != "6694"
            )
            if pure_leth_count >= 2:
                kit_bonus -= (pure_leth_count - 1) * 260.0

        # 3. Crit Marksman & Wind Brothers crit cap
        if int(profile.get("crit_cap_items", 4)) <= 2 and total_crit > 0.55:
            kit_bonus -= (total_crit - 0.50) * 2400.0
        elif profile.get("is_crit_marksman"):
            if total_crit > 1.01:
                kit_bonus -= (total_crit - 1.0) * 650.0
            elif total_crit >= 0.75:
                kit_bonus += 180.0
            if "3031" in item_ids and total_crit >= 0.50:
                kit_bonus += 180.0

        # 4. Melee Fighter durability discipline (prevents full-squishy paper builds on divers/juggernauts)
        if subclass in ("onhit_duelist", "bruiser_diver", "juggernaut") and not off_meta and len(real_items) >= 3:
            kit_bonus += min(1200.0, bonus_hp) * 0.45 + min(140.0, bonus_resists) * 3.5
            if bonus_hp < 400.0 and bonus_resists < 40.0:
                kit_bonus -= 550.0

        # 5. Enchanter & Tank Support authentic win-condition weights
        if subclass == "enchanter_support" and not off_meta:
            enchanter_matches = len(item_ids & ENCHANTER_ITEM_IDS)
            kit_bonus += enchanter_matches * 420.0 + min(85.0, ah) * 14.0
        elif subclass == "engage_tank_support" and not off_meta:
            support_tank_matches = len(item_ids & SUPPORT_ONLY_ITEM_IDS)
            kit_bonus += support_tank_matches * 480.0 + avg_ehp_11 * 0.45 + min(1800.0, bonus_hp) * 0.30 + min(220.0, bonus_resists) * 3.5
        elif subclass == "vanguard_tank" and not off_meta:
            kit_bonus += avg_ehp_11 * 0.55 + min(1800.0, bonus_hp) * 0.35 + min(220.0, bonus_resists) * 4.0

        # 6. Dynamic adaptation to latest patch deltas
        if patch_signals.get("cd_or_mana_nerfed"):
            kit_bonus += min(65.0, ah) * 4.5
            if mana_item_count >= 1:
                kit_bonus += 120.0
        if patch_signals.get("ap_scaling_buffed"):
            kit_bonus += min(500.0, total_ap) * 0.25
        if patch_signals.get("ad_scaling_buffed"):
            kit_bonus += min(320.0, total_ad) * 0.40
        if patch_signals.get("range_buffed") and objective == "dps":
            kit_bonus += min(1.0, total_as) * 140.0
        if patch_signals.get("defensive_buffed") and objective == "balanced":
            kit_bonus += avg_ehp_11 * 0.05

        ref_gold = 16500.0 if int(rules.get("legendary_slots", 5)) == 5 else 19500.0
        gold_factor = ref_gold / max(9000.0, float(total_gold))
        gold_eff = round((burst_val + dps_val * 2.5) / (total_gold / 1000.0), 1)

        is_tank_or_support = (
            profile["is_tank"]
            or subclass in ("vanguard_tank", "engage_tank_support", "enchanter_support")
        ) and not off_meta
        ehp_floor_bonus = (
            avg_ehp_11 * (0.38 if profile["is_tank"] or subclass in ("vanguard_tank", "engage_tank_support") else 0.14)
            + ah * (8.0 if subclass == "enchanter_support" else 0.0)
        ) if is_tank_or_support else 0.0

        if objective == "burst":
            score = (
                burst_val * 1.15
                + dps_val * 0.85
                + (1000.0 / max(0.5, ttk_val))
                + ehp_floor_bonus
                + mana_bonus
                + kit_bonus
            ) * (0.85 + 0.15 * gold_factor)
        elif objective == "dps":
            score = (
                dps_val * 3.8
                + burst_val * 0.35
                + (800.0 / max(0.5, ttk_val))
                + ehp_floor_bonus
                + mana_bonus
                + kit_bonus
            ) * (0.85 + 0.15 * gold_factor)
        else:
            ehp_weight = 0.48 if profile["is_tank"] else (0.28 if subclass in ("bruiser_diver", "juggernaut", "onhit_duelist", "ap_bruiser") else 0.16 * float(rules.get("sustain_priority_weight", 1.0)))
            score = (
                burst_val * 0.65
                + dps_val * 2.00
                + avg_ehp_11 * ehp_weight
                + ah * 7.5
                + mana_bonus
                + kit_bonus
            ) * (0.85 + 0.15 * gold_factor)

        score += compute_game_state_score_adjustment(
            real_items=real_items,
            profile=profile,
            avg_ehp_11=avg_ehp_11,
            burst_val=burst_val,
            ah=ah,
            game_state=game_state,
            rules=rules,
        )
        if match_context:
            score += compute_contextual_item_score_delta(
                items=items,
                profile=profile,
                stat_vecs=stat_vecs,
                avg_ehp_11=avg_ehp_11,
                rules=rules,
                match_ctx=match_context,
                game_state=game_state,
            )

        metrics = {
            "lvl11_burst": lvl11["new_burst"],
            "lvl18_burst": curves[17]["new_burst"],
            "lvl_max_burst": lvl_late["new_burst"],
            "lvl11_dps": lvl11["new_dps"],
            "lvl18_dps": curves[17]["new_dps"],
            "lvl_max_dps": lvl_late["new_dps"],
            "lvl11_ttk_sec": lvl11["new_ttk_sec"],
            "lvl18_ttk_sec": curves[17]["new_ttk_sec"],
            "max_level": int(rules.get("max_level", 18)),
            "phys_ehp_lvl11": round(phys_ehp_11, 1),
            "magic_ehp_lvl11": round(magic_ehp_11, 1),
            "ability_haste": round(ah, 1),
            "gold_efficiency_index": gold_eff,
        }
        return round(float(score), 2), metrics

    @classmethod
    def optimize_builds(
        cls,
        champion_key: str,
        base_stats: Dict[str, float],
        base_abilities: Dict[str, Any],
        candidate_items: List[Dict[str, Any]],
        tags: Optional[List[str]] = None,
        partype: Optional[str] = None,
        patch_diff: Optional[ChampionPatchDiff] = None,
        champion_patch_diff: Optional[Dict[str, Any]] = None,
        target_profile_key: str = "squishy",
        role: Optional[str] = None,
        game_map: str = "sr",
        game_state: str = "even",
        db_runes: Optional[List[Dict[str, Any]]] = None,
        core_slots: Optional[int] = None,
        beam_width: int = 4,
        top_pool_size: int = 16,
        off_meta: bool = False,
        patch_version: Optional[str] = None,
        match_context: Optional[Dict[str, Any]] = None,
        opponent_snapshot: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Discovers 3 distinct full-build variations (6 items total, or 7 for SR ADC, or 6 legendaries for Cassiopeia)
        with realistic buy order, starting item + skill max plan, season-adaptive physics,
        multi-parameter lobby/matchup context, and either full 9-slot runes or 5 ARAM: Mayhem Augments.
        """
        resolved_role = role or infer_default_role(tags, champion_key=champion_key)
        patch_signals = analyze_patch_diff_signals(champion_patch_diff or patch_diff)
        profile = infer_champion_profile(
            base_abilities,
            tags=tags,
            partype=partype,
            base_stats=base_stats,
            patch_signals=patch_signals,
            champion_key=champion_key,
            role=resolved_role,
            off_meta=off_meta,
        )
        rules = dict(
            resolve_effective_rules(
                role=resolved_role,
                game_map=game_map,
                patch_version=patch_version,
                items=candidate_items,
                base_stats=base_stats,
                db_runes=db_runes,
            )
        )
        rules["game_state"] = game_state
        rules["off_meta"] = bool(off_meta)
        norm_match_ctx = normalize_match_context(match_context, opponent_snapshot)

        filtered_items = filter_candidate_items(candidate_items, profile, game_map=game_map, rules=rules)
        runes_enabled = bool(rules.get("runes_enabled", True))
        candidate_keystones = select_candidate_keystones(profile) if runes_enabled else [None]
        default_keystone = candidate_keystones[0] if (runes_enabled and candidate_keystones) else None

        target_leg_slots = int(core_slots if core_slots is not None else rules["legendary_slots"])
        if profile.get("cannot_buy_boots") and core_slots is None:
            target_leg_slots = int(rules.get("total_item_slots", 6))
        effective_slots = min(target_leg_slots, len(filtered_items))

        lane_plan = build_lane_starter_plan(
            champion_key=champion_key,
            profile=profile,
            role=resolved_role,
            game_map=rules["game_map"],
            patch_version=patch_version,
            match_context=norm_match_ctx,
        )

        if effective_slots < 1:
            return {
                "champion_key": champion_key,
                "target_profile": target_profile_key,
                "game_context": rules,
                "match_context": norm_match_ctx,
                "profile": profile,
                "lane_plan": lane_plan,
                "candidate_pool_size": len(filtered_items),
                "variations": [],
            }

        objectives = ["burst", "dps", "balanced"]
        selected_variations: List[Dict[str, Any]] = []
        used_signatures: Set[Tuple[Tuple[str, ...], Optional[str]]] = set()

        for obj in objectives:
            base_boot = select_optimal_boot(
                candidate_items,
                profile,
                obj,
                target_profile_key,
                rules,
                match_context=norm_match_ctx,
            )
            boot = select_game_state_boot_override(candidate_items, profile, base_boot, game_state, rules)
            boot_list = [boot] if boot else []

            # 1. Pre-rank filtered items so signature core items & strong patch movers enter Beam Search
            single_scored: List[Tuple[float, Dict[str, Any]]] = []
            for it in filtered_items:
                sim = CombatSimulator.run_simulation(
                    champion_key=champion_key,
                    base_stats=base_stats,
                    base_abilities=base_abilities,
                    patch_diff=patch_diff,
                    items=boot_list + [it],
                    target_profile_key=target_profile_key,
                    keystone_key=default_keystone,
                    role=resolved_role,
                    game_map=game_map,
                    patch_version=patch_version,
                    opponent_snapshot=opponent_snapshot,
                )
                sc, _ = cls._score_simulation(
                    sim,
                    base_stats,
                    boot_list + [it],
                    obj,
                    profile,
                    rules,
                    game_state=game_state,
                    patch_version=patch_version,
                    match_context=norm_match_ctx,
                )
                single_scored.append((sc, it))

            single_scored.sort(key=lambda x: x[0], reverse=True)
            pool = [it for _, it in single_scored[:top_pool_size]]
            pool_ids = {str(it["item_id"]) for it in pool}
            # Ensure recognized Ranked core items remain available for multi-item beam synergy
            if not off_meta:
                core_set = set(profile.get("core_items") or [])
                for it in filtered_items:
                    if str(it["item_id"]) in core_set and str(it["item_id"]) not in pool_ids:
                        pool.append(it)
                        pool_ids.add(str(it["item_id"]))

            beam: List[Tuple[float, List[Dict[str, Any]]]] = [
                (sc, [it]) for sc, it in single_scored[:beam_width]
            ]

            for _depth in range(2, effective_slots + 1):
                next_candidates: List[Tuple[float, List[Dict[str, Any]]]] = []
                seen_combos: Set[Tuple[str, ...]] = set()

                for _, current_build in beam:
                    for cand in pool:
                        if _has_unique_conflict(current_build, cand, profile=profile):
                            continue
                        combo = current_build + [cand]
                        sig = tuple(sorted(str(i["item_id"]) for i in combo))
                        if sig in seen_combos:
                            continue
                        seen_combos.add(sig)

                        full_items = boot_list + combo
                        sim = CombatSimulator.run_simulation(
                            champion_key=champion_key,
                            base_stats=base_stats,
                            base_abilities=base_abilities,
                            patch_diff=patch_diff,
                            items=full_items,
                            target_profile_key=target_profile_key,
                            keystone_key=default_keystone,
                            role=resolved_role,
                            game_map=game_map,
                            patch_version=patch_version,
                            opponent_snapshot=opponent_snapshot,
                        )
                        sc, _ = cls._score_simulation(
                            sim,
                            base_stats,
                            full_items,
                            obj,
                            profile,
                            rules,
                            game_state=game_state,
                            patch_version=patch_version,
                            match_context=norm_match_ctx,
                        )
                        next_candidates.append((sc, combo))

                if not next_candidates:
                    break
                next_candidates.sort(key=lambda x: x[0], reverse=True)
                beam = next_candidates[:beam_width]

            final_ranked: List[Dict[str, Any]] = []
            for _, leg_items in beam[:3]:
                ordered_items = order_build_items(leg_items, boot, profile, rules, game_state=game_state)
                item_sig = tuple(sorted(str(i["item_id"]) for i in ordered_items))

                if runes_enabled:
                    for ks in candidate_keystones:
                        if not ks:
                            continue
                        rune_page = FullRunePageEngine.build_full_rune_page(
                            keystone_key=ks,
                            items=ordered_items,
                            profile=profile,
                            playstyle=obj,
                            target_profile=target_profile_key,
                            role=resolved_role,
                            game_map=game_map,
                            db_runes=db_runes,
                            match_context=norm_match_ctx,
                        )
                        rune_stat_entry = {
                            "item_id": "rune_page_bonuses",
                            "name": "Rune Page Bonuses",
                            "gold_total": 0,
                            "stats": rune_page["stat_bonuses"],
                        }
                        sim_items = ordered_items + [rune_stat_entry]
                        sim = CombatSimulator.run_simulation(
                            champion_key=champion_key,
                            base_stats=base_stats,
                            base_abilities=base_abilities,
                            patch_diff=patch_diff,
                            items=sim_items,
                            target_profile_key=target_profile_key,
                            keystone_key=ks,
                            role=resolved_role,
                            game_map=game_map,
                            patch_version=patch_version,
                            opponent_snapshot=opponent_snapshot,
                        )
                        sc, metrics = cls._score_simulation(
                            sim,
                            base_stats,
                            sim_items,
                            obj,
                            profile,
                            rules,
                            game_state=game_state,
                            patch_version=patch_version,
                            match_context=norm_match_ctx,
                        )
                        final_ranked.append(
                            {
                                "signature": (item_sig, ks),
                                "playstyle": obj,
                                "playstyle_label": PLAYSTYLE_LABELS[obj],
                                "score": sc,
                                "total_gold": sum(int(i.get("gold_total", 0)) for i in ordered_items),
                                "item_count": len(ordered_items),
                                "items": ordered_items,
                                "boot": boot,
                                "keystone": {
                                    "key": ks,
                                    "label": rune_page["primary_tree"]["keystone"]["name"],
                                    "tree": rune_page["primary_tree"]["name"],
                                },
                                "rune_page": rune_page,
                                "mayhem_augments": None,
                                "active_effects": sim.get("active_effects") or {},
                                "metrics": metrics,
                            }
                        )
                else:
                    # ARAM: Mayhem disables standard runes and uses 5 drafted Augments instead
                    sim = CombatSimulator.run_simulation(
                        champion_key=champion_key,
                        base_stats=base_stats,
                        base_abilities=base_abilities,
                        patch_diff=patch_diff,
                        items=ordered_items,
                        target_profile_key=target_profile_key,
                        keystone_key=None,
                        role=resolved_role,
                        game_map=game_map,
                        patch_version=patch_version,
                        opponent_snapshot=opponent_snapshot,
                    )
                    sc, metrics = cls._score_simulation(
                        sim,
                        base_stats,
                        ordered_items,
                        obj,
                        profile,
                        rules,
                        game_state=game_state,
                        patch_version=patch_version,
                        match_context=norm_match_ctx,
                    )
                    mayhem_augments = MayhemAugmentEngine.recommend_augments(
                        champion_key=champion_key,
                        profile=profile,
                        items=ordered_items,
                        playstyle=obj,
                    )
                    final_ranked.append(
                        {
                            "signature": (item_sig, "MayhemAugments"),
                            "playstyle": obj,
                            "playstyle_label": PLAYSTYLE_LABELS[obj],
                            "score": sc,
                            "total_gold": sum(int(i.get("gold_total", 0)) for i in ordered_items),
                            "item_count": len(ordered_items),
                            "items": ordered_items,
                            "boot": boot,
                            "keystone": {
                                "key": "MayhemAugments",
                                "label": "ARAM: Mayhem Augments",
                                "tree": "Mayhem",
                            },
                            "rune_page": None,
                            "mayhem_augments": mayhem_augments,
                            "active_effects": sim.get("active_effects") or {},
                            "metrics": metrics,
                        }
                    )

            final_ranked.sort(key=lambda x: x["score"], reverse=True)
            chosen = next(
                (cand for cand in final_ranked if cand["signature"] not in used_signatures),
                final_ranked[0] if final_ranked else None,
            )
            if chosen:
                used_signatures.add(chosen["signature"])
                chosen_clean = {k: v for k, v in chosen.items() if k != "signature"}
                selected_variations.append(chosen_clean)

        return {
            "champion_key": champion_key,
            "target_profile": target_profile_key,
            "game_context": rules,
            "match_context": norm_match_ctx,
            "profile": profile,
            "lane_plan": lane_plan,
            "candidate_pool_size": len(filtered_items),
            "variations": selected_variations,
        }
