from typing import Any, Dict, List, Optional, Set

from app.core.versioning import build_item_icon_url
from app.engine.combat_simulator import CombatSimulator
from app.engine.stat_aggregator import StatAggregator

VALID_ENEMY_THREATS: Set[str] = {
    "heavy_heal",
    "heavy_shield",
    "crit_heavy",
    "true_damage",
    "knockup_cc",
    "hard_stun_cc",
    "burst_assassin",
    "poke_siege",
}

BOUNTY_PROTECTOR_ANCHOR_IDS: Set[str] = {
    "3157",  # Zhonya's Hourglass
    "6333",  # Death's Dance
    "3156",  # Maw of Malmortius
    "3026",  # Guardian Angel
    "3053",  # Sterak's Gage
    "3102",  # Banshee's Veil
    "6673",  # Immortal Shieldbow
    "2504",  # Kaenic Rookern
}

GRIEVOUS_WOUNDS_COMPLETED_IDS: Set[str] = {"3033", "3165", "3075", "6609"}

# Official Riot item IDs for 800g-1600g tactical components
COMPONENT_CATALOG: Dict[str, Dict[str, Any]] = {
    "3802": {"item_id": "3802", "name": "Lost Chapter", "gold_total": 1200},
    "2508": {"item_id": "2508", "name": "Fated Ashes", "gold_total": 900},
    "3077": {"item_id": "3077", "name": "Tiamat", "gold_total": 1200},
    "3134": {"item_id": "3134", "name": "Serrated Dirk", "gold_total": 1000},
    "3057": {"item_id": "3057", "name": "Sheen", "gold_total": 900},
    "1038": {"item_id": "1038", "name": "B.F. Sword", "gold_total": 1300},
    "6670": {"item_id": "6670", "name": "Noonquiver", "gold_total": 1300},
    "3067": {"item_id": "3067", "name": "Kindlegem", "gold_total": 800},
    "3108": {"item_id": "3108", "name": "Fiendish Codex", "gold_total": 850},
    "3916": {"item_id": "3916", "name": "Oblivion Orb", "gold_total": 800},
    "3123": {"item_id": "3123", "name": "Executioner's Calling", "gold_total": 800},
    "3076": {"item_id": "3076", "name": "Bramble Vest", "gold_total": 800},
    "3082": {"item_id": "3082", "name": "Warden's Mail", "gold_total": 1000},
    "2420": {"item_id": "2420", "name": "Seeker's Armguard", "gold_total": 1600},
    "1029": {"item_id": "1029", "name": "Cloth Armor", "gold_total": 300},
    "1033": {"item_id": "1033", "name": "Null-Magic Mantle", "gold_total": 400},
}


def infer_opponent_traits(opponent_snapshot: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Dynamically infers combat traits and implied lobby threats from an opponent champion's
    live attributes (tags, attack_range, partype, ability scalings, and _raw_spells).
    """
    if not opponent_snapshot:
        return {}

    tags = set(opponent_snapshot.get("tags") or [])
    base_stats = opponent_snapshot.get("base_stats") or {}
    abilities = opponent_snapshot.get("abilities") or {}
    attack_range = float(base_stats.get("attack_range", 550.0 if tags & {"Mage", "Marksman", "Support"} else 175.0))
    is_ranged = attack_range > 300.0

    sum_ap = 0.0
    sum_ad = 0.0
    has_true_dmg = False
    for slot in ("Q", "W", "E", "R"):
        ab = abilities.get(slot) or {}
        if str(ab.get("damage_type", "")).lower() == "true":
            has_true_dmg = True
        sc = ab.get("scaling") or {}
        sum_ap += float(sc.get("ap", 0.0))
        sum_ad += float(sc.get("bonus_ad", 0.0)) + float(sc.get("total_ad", 0.0))

    raw_spells = abilities.get("_raw_spells") or {}
    raw_tokens: List[str] = []
    for sp_data in raw_spells.values():
        if not isinstance(sp_data, dict):
            continue
        raw_tokens.extend(str(k).lower() for k in (sp_data.get("data_values") or {}).keys())
        raw_tokens.extend(str(k).lower() for k in (sp_data.get("calculations") or {}).keys())

    has_heal = any(any(w in t for w in ("heal", "lifesteal", "omnivamp", "regen", "drain")) for t in raw_tokens)
    has_shield = any("shield" in t for t in raw_tokens)
    has_knockup = any(any(w in t for w in ("knockup", "airborne", "knockback", "launch")) for t in raw_tokens)
    has_stun = any(any(w in t for w in ("stun", "root", "snare", "fear", "charm", "taunt")) for t in raw_tokens)

    is_ap_dmg = (sum_ap > sum_ad * 1.15) or ("Mage" in tags and "Marksman" not in tags and "Fighter" not in tags)
    dmg_type = "magic" if is_ap_dmg else "physical"
    is_allin_burst = ("Assassin" in tags) or ("Fighter" in tags and not is_ranged)
    is_ranged_poke = is_ranged and bool(tags & {"Mage", "Marksman", "Support"})

    implied: List[str] = []
    if is_ranged_poke:
        implied.append("poke_siege")
    if "Assassin" in tags:
        implied.append("burst_assassin")
    if "Marksman" in tags:
        implied.append("crit_heavy")
    if has_true_dmg:
        implied.append("true_damage")
    if has_heal and ("Fighter" in tags or "Tank" in tags or "Support" in tags):
        implied.append("heavy_heal")
    if has_shield and ("Support" in tags or "Tank" in tags):
        implied.append("heavy_shield")
    if has_knockup:
        implied.append("knockup_cc")
    elif has_stun:
        implied.append("hard_stun_cc")

    return {
        "opponent_key": opponent_snapshot.get("champion_key"),
        "opponent_name": opponent_snapshot.get("name") or opponent_snapshot.get("champion_key"),
        "attack_range": attack_range,
        "is_ranged": is_ranged,
        "is_ranged_poke": is_ranged_poke,
        "is_allin_burst": is_allin_burst,
        "damage_type": dmg_type,
        "has_true_damage": has_true_dmg,
        "has_heal": has_heal,
        "has_knockup": has_knockup,
        "implied_threats": sorted(set(implied)),
    }


def normalize_match_context(
    match_context: Optional[Dict[str, Any]] = None,
    opponent_snapshot: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Normalizes user-provided matchup & 5v5 lobby context merged with opponent attributes."""
    raw = dict(match_context or {})
    opp_traits = infer_opponent_traits(opponent_snapshot)

    raw_threats = [str(t).strip().lower() for t in (raw.get("enemy_threats") or []) if str(t).strip().lower() in VALID_ENEMY_THREATS]
    merged_threats = sorted(set(raw_threats) | set(opp_traits.get("implied_threats") or []))

    tdp = str(raw.get("team_damage_profile") or "balanced").lower()
    if tdp not in ("balanced", "full_ad", "full_ap"):
        tdp = "balanced"

    tfl = str(raw.get("team_frontline") or "standard").lower()
    if tfl not in ("standard", "none", "strong_enchanter"):
        tfl = "standard"

    macro = str(raw.get("macro_strategy") or "standard").lower()
    if macro not in ("standard", "splitpush", "teamfight"):
        macro = "standard"

    summ = str(raw.get("summoner_spell") or "auto").lower()
    if summ not in (
        "auto",
        "flash_ignite",
        "flash_tp",
        "flash_ghost",
        "flash_cleanse",
        "flash_barrier",
        "flash_exhaust",
    ):
        summ = "auto"

    return {
        "opponent_champion_key": raw.get("opponent_champion_key") or opp_traits.get("opponent_key"),
        "opponent_name": opp_traits.get("opponent_name"),
        "opponent_traits": opp_traits,
        "team_damage_profile": tdp,
        "team_frontline": tfl,
        "macro_strategy": macro,
        "enemy_threats": merged_threats,
        "explicit_threats": raw_threats,
        "summoner_spell": summ,
    }


def compute_contextual_item_score_delta(
    items: List[Dict[str, Any]],
    profile: Dict[str, Any],
    stat_vecs: Dict[str, Any],
    avg_ehp_11: float,
    rules: Dict[str, Any],
    match_ctx: Dict[str, Any],
    game_state: str = "even",
) -> float:
    """
    Computes multi-parameter contextual score adjustments covering:
    - Uptime & stickiness vs ranged/poke (with MS soft-cap waste penalty)
    - Energy champion Ability Haste diminishing wall
    - Knockup (0% tenacity) vs Hard Stun CC filtering
    - True Damage & Crit-Heavy defense shifts
    - Heavy Shield / Heavy Heal counter-itemization (without forcing Slot-1 Morello/Thornmail)
    - Team Damage Split (full_ad / full_ap) & Frontline / Enchanter synergy
    - Macro win-condition (splitpush vs teamfight) & Summoner spell interactions
    """
    real_items = [i for i in items if i.get("item_id") != "rune_page_bonuses" and not i.get("is_boot")]
    all_real_ids = {str(i.get("item_id", "")) for i in items if i.get("item_id") != "rune_page_bonuses"}
    leg_ids = {str(i.get("item_id", "")) for i in real_items}
    threats = set(match_ctx.get("enemy_threats") or [])
    opp_traits = match_ctx.get("opponent_traits") or {}

    tdp = match_ctx.get("team_damage_profile", "balanced")
    tfl = match_ctx.get("team_frontline", "standard")
    macro = match_ctx.get("macro_strategy", "standard")
    summ = match_ctx.get("summoner_spell", "auto")

    def _vec0(key: str, default: float) -> float:
        arr = stat_vecs.get(key)
        return float(arr[0]) if arr is not None and len(arr) > 0 else default

    ah = _vec0("ability_haste", 0.0)
    net_ms = _vec0("move_speed", 335.0)
    raw_ms = _vec0("raw_move_speed", 335.0)
    tenacity = _vec0("tenacity", 0.0)
    total_as = sum(float((i.get("stats") or {}).get("attack_speed", 0.0)) for i in real_items)
    bonus_hp = sum(float((i.get("stats") or {}).get("hp", 0.0)) for i in real_items)
    bonus_armor = sum(float((i.get("stats") or {}).get("armor", 0.0)) for i in real_items)
    bonus_mr = sum(float((i.get("stats") or {}).get("mr", 0.0)) for i in real_items)

    delta = 0.0

    # 1. Energy Champion Ability Haste Wall (fixed 200 energy pool + fixed regen)
    partype = str(profile.get("partype") or "").strip().lower()
    if partype == "energy" and ah > 35.0:
        delta -= (ah - 35.0) * 11.5

    # 2. Uptime & Stickiness vs. Ranged/Poke + MS Soft Cap Waste Check
    has_ghost = summ == "flash_ghost"
    facing_poke = ("poke_siege" in threats) or bool(opp_traits.get("is_ranged_poke"))
    if profile.get("is_melee") and facing_poke and not has_ghost:
        uptime_ids = {"6631", "3078", "3742", "4401", "4629", "3116", "3142", "3181", "2065"}
        delta += len(leg_ids & uptime_ids) * 185.0
        delta += max(0.0, min(90.0, net_ms - 375.0)) * 2.2
    if raw_ms > 495.0:
        delta -= (raw_ms - 495.0) * 1.8

    # 3. Knockup (0% tenacity effect) vs. Hard Stun CC Filter
    if "knockup_cc" in threats and "hard_stun_cc" not in threats:
        if "3111" in all_real_ids:
            delta -= 320.0
        if tenacity > 0.0:
            delta -= tenacity * 280.0
        delta += len(leg_ids & {"3814", "3102"}) * 240.0
    elif "hard_stun_cc" in threats:
        if "3111" in all_real_ids:
            delta += 290.0
        delta += tenacity * 480.0
        if summ != "flash_cleanse":
            delta += len(leg_ids & {"3814", "3102", "3222"}) * 210.0

    # 4. True Damage & Crit-Heavy Defense
    if "true_damage" in threats:
        delta += min(1600.0, bonus_hp) * 0.28
        delta += len(leg_ids & BOUNTY_PROTECTOR_ANCHOR_IDS) * 160.0
        if "3110" in leg_ids:
            delta += 280.0
        if (bonus_armor + bonus_mr) > 120.0 and bonus_hp < 450.0:
            delta -= 240.0

    if "crit_heavy" in threats:
        if "3143" in leg_ids:
            delta += 520.0
        if "3047" in all_real_ids:
            delta += 240.0

    # 5. Heavy Shield & Heavy Heal
    if "heavy_shield" in threats and profile.get("is_ad_user"):
        if "6695" in leg_ids:
            delta += 480.0

    if "heavy_heal" in threats:
        gw_count = len(leg_ids & GRIEVOUS_WOUNDS_COMPLETED_IDS)
        if len(real_items) >= 3 and gw_count == 1:
            delta += 340.0
        elif len(real_items) == 1 and bool(leg_ids & {"3165", "3075"}):
            # Sit on 800g component early instead of rushing full Morellonomicon / Thornmail Slot 1
            delta -= 280.0

    # 6. Burst Assassin Threat
    if "burst_assassin" in threats or opp_traits.get("is_allin_burst"):
        if opp_traits.get("damage_type") == "physical" and "3047" in all_real_ids:
            delta += 210.0
        if not profile.get("is_tank") and len(real_items) >= 2:
            delta += len(leg_ids & BOUNTY_PROTECTOR_ANCHOR_IDS) * 190.0

    # 7. Allied Team Damage Split ("full_ad" / "full_ap")
    if tdp == "full_ad":
        if "3071" in leg_ids:
            delta += 460.0
        if leg_ids & {"3036", "3033", "6694", "3302"}:
            delta += 340.0
        pure_leth = sum(
            1
            for i in real_items
            if float((i.get("stats") or {}).get("lethality", 0.0)) > 0
            and float((i.get("stats") or {}).get("crit_chance", 0.0)) == 0
            and str(i.get("item_id")) != "6694"
        )
        if pure_leth >= 2:
            delta -= (pure_leth - 1) * 260.0
    elif tdp == "full_ap":
        if "8010" in leg_ids:
            delta += 420.0
        if leg_ids & {"3135", "3137"}:
            delta += 310.0

    # 8. Team Frontline & Enchanter Availability
    if tfl == "none" and not profile.get("is_tank"):
        self_peel_ids = {"3094", "3157", "3102", "6673", "4629", "3116", "3053", "6333", "6665"}
        delta += len(leg_ids & self_peel_ids) * 210.0
        if rules.get("role") == "jungle" and profile.get("is_ad_user"):
            delta += min(900.0, bonus_hp) * 0.25
    elif tfl == "strong_enchanter":
        if profile.get("is_marksman"):
            delta += min(1.5, total_as) * 160.0
        if "3065" in leg_ids:
            delta += 380.0

    # 9. Macro Win-Condition ("splitpush" vs "teamfight")
    if macro == "splitpush":
        split_ids = {"3181", "3078", "3074", "3748", "2520", "3115"}
        delta += len(leg_ids & split_ids) * 310.0
        if "3181" in leg_ids:
            delta += 220.0
    elif macro == "teamfight":
        tf_ids = {"3053", "6333", "6665", "3190", "3107", "3085", "3157", "3137", "6617", "3143"}
        delta += len(leg_ids & tf_ids) * 220.0

    return round(delta, 2)


def _pick_first_recall_component(profile: Dict[str, Any], rules: Dict[str, Any], leg_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    subclass = str(profile.get("subclass") or "")
    role = str(rules.get("role") or "mid")
    first_leg = leg_items[0] if leg_items else {}
    first_id = str(first_leg.get("item_id", ""))
    first_stats = first_leg.get("stats") or {}

    if role == "jungle":
        if profile.get("is_ap_user") and not profile.get("is_ad_user"):
            cid = "2508" if first_id in ("2503", "6653") else "3108"
        elif float(first_stats.get("lethality", 0.0)) > 0:
            cid = "3134"
        else:
            cid = "3077" if first_id in ("6631", "3074", "3748", "6698") else "3067"
    elif profile.get("is_ap_user") and not profile.get("is_ad_user"):
        if subclass == "enchanter_support":
            cid = "3067"
        elif profile.get("uses_mana") and float(first_stats.get("mana", 0.0)) >= 400.0:
            cid = "3802"
        elif first_id in ("2503", "6653"):
            cid = "2508"
        else:
            cid = "3108"
    elif profile.get("is_tank") or subclass == "engage_tank_support":
        cid = "3067"
    elif float(first_stats.get("lethality", 0.0)) > 0 or subclass == "ad_assassin":
        cid = "3134"
    elif first_id in ("3078", "3057") or profile.get("is_spell_caster_adc"):
        cid = "3057"
    elif first_id in ("6631", "3074", "3748"):
        cid = "3077"
    elif profile.get("is_marksman"):
        cid = "1038" if first_id in ("3031", "3032", "3072") else "6670"
    else:
        cid = "3057" if first_id == "3078" else "3067"

    comp = dict(COMPONENT_CATALOG[cid])
    return comp


def _pick_sit_on_component(
    profile: Dict[str, Any],
    match_ctx: Dict[str, Any],
    rules: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    threats = set(match_ctx.get("enemy_threats") or [])
    opp_traits = match_ctx.get("opponent_traits") or {}

    if "heavy_heal" in threats:
        if profile.get("is_tank") or rules.get("role") == "top":
            if profile.get("is_ad_user") and not profile.get("is_tank"):
                return {**COMPONENT_CATALOG["3123"], "reason_key": "anti_heal_ad"}
            if profile.get("is_tank"):
                return {**COMPONENT_CATALOG["3076"], "reason_key": "anti_heal_tank"}
        if profile.get("is_ap_user") and not profile.get("is_ad_user"):
            return {**COMPONENT_CATALOG["3916"], "reason_key": "anti_heal_ap"}
        return {**COMPONENT_CATALOG["3123"], "reason_key": "anti_heal_ad"}

    if "crit_heavy" in threats and (profile.get("is_tank") or rules.get("role") == "top"):
        return {**COMPONENT_CATALOG["3082"], "reason_key": "anti_crit_aa"}

    if opp_traits.get("is_allin_burst") and opp_traits.get("damage_type") == "physical":
        if profile.get("is_ap_user") and not profile.get("is_ad_user"):
            return {**COMPONENT_CATALOG["2420"], "reason_key": "anti_ad_assassin_ap"}
        return {**COMPONENT_CATALOG["1029"], "reason_key": "anti_ad_cloth"}

    if opp_traits.get("is_allin_burst") and opp_traits.get("damage_type") == "magic":
        return {**COMPONENT_CATALOG["1033"], "reason_key": "anti_ap_mantle"}

    return None


def _build_item_coach_tip(
    item: Dict[str, Any],
    profile: Dict[str, Any],
    match_ctx: Dict[str, Any],
    game_state: str,
) -> Dict[str, str]:
    iid = str(item.get("item_id", ""))
    stats = item.get("stats") or {}
    buy_order = int(item.get("buy_order") or 1)
    is_boot = bool(item.get("is_boot"))

    # Default structured English tips (localized cleanly in locale_service.py)
    if is_boot:
        if iid == "3111":
            return {
                "when_to_buy": "After 1st core component or early vs. stun/root heavy lanes.",
                "how_to_use": "Shortens stuns, roots, and slows (has 0% effect on knockups/suppression).",
                "mistake_to_avoid": "Do not buy Mercury's Treads solely for Knockup champs (Malphite/Yasuo/Vi).",
            }
        if iid == "3047":
            return {
                "when_to_buy": "Early in lane against AD assassins or auto-attack carries.",
                "how_to_use": "Cuts basic attack damage directly; pair with Cloth Armor to survive Lv6 all-ins.",
                "mistake_to_avoid": "Do not delay boots past your 1st item against heavy roaming lanes.",
            }
        return {
            "when_to_buy": "Usually right after your 1st completed legendary item (or earlier for lane spacing).",
            "how_to_use": "Leverage extra move speed to sync wave crashes with river rotations.",
            "mistake_to_avoid": "Do not upgrade Tier-2 boots before securing your 1st waveclear/mana component.",
        }

    if iid == "3157":
        return {
            "when_to_buy": "2nd slot vs. burst assassins, or 3rd slot when ahead to protect your Shutdown Bounty.",
            "how_to_use": "Use Stasis proactively before lethal damage or key ultimates land, not at 5% HP.",
            "mistake_to_avoid": "Never rush full Zhonya's 1st item on mana mages; sit on Armguard after Lost Chapter.",
        }
    if iid == "3190":
        return {
            "when_to_buy": "1st or 2nd support item against heavy AoE burst compositions.",
            "how_to_use": "Activate Devotion shield 0.5s before enemy AoE ultimates hit your team.",
            "mistake_to_avoid": "Do not wait until carries drop below 15% HP to press Locket.",
        }
    if iid == "3222":
        return {
            "when_to_buy": "1st/2nd support slot when one pick CC spell (Ashe/Leona/Morgana R) threatens your carry.",
            "how_to_use": "Hold Purify exclusively for the lethal stun/root on your primary win-condition carry.",
            "mistake_to_avoid": "Do not waste Mikael's on minor slows or non-cleanseable knockups.",
        }
    if iid in ("3135", "3137", "3036", "3033", "6694"):
        return {
            "when_to_buy": "3rd slot once enemies pass ~85 Armor or ~55 MR (where %Pen beats flat pen).",
            "how_to_use": "Focus front-to-back targets cleanly; %Pen applies before your flat Lethality/Magic Pen.",
            "mistake_to_avoid": "Do not keep stacking flat lethality/magic pen when enemies buy defensive components.",
        }
    if iid in ("3165", "3075"):
        return {
            "when_to_buy": "Sit on the 800g component early and upgrade to the full item only at Slot 4–5.",
            "how_to_use": "Apply Grievous Wounds right as enemy drain/heal ultimates activate.",
            "mistake_to_avoid": "Never complete full Morellonomicon or Thornmail 1st/2nd; the 1900g upgrade delays your core.",
        }
    if iid in ("3078", "3100", "2510"):
        return {
            "when_to_buy": "1st core spike (start with Sheen 900g for short-trade lane dominance).",
            "how_to_use": "Space spells ~1.5s apart and weave an auto-attack between casts for multiple Spellblade procs.",
            "mistake_to_avoid": "Do not mash Q+W+E simultaneously and lose 2 extra Spellblade procs.",
        }
    if iid == "3143":
        return {
            "when_to_buy": "2nd or 3rd armor slot whenever the enemy drafts 2+ critical-strike threats.",
            "how_to_use": "Pop Humility slow right after engaging or peeling crit carries.",
            "mistake_to_avoid": "Do not skip Randuin's for generic armor against double-crit comps.",
        }
    if iid in BOUNTY_PROTECTOR_ANCHOR_IDS:
        return {
            "when_to_buy": "3rd slot when ahead (protects Shutdown Bounty) or 2nd/3rd against dive burst.",
            "how_to_use": "Play aggressively inside Lifeline/Stasis windows without risking a 1000g throw.",
            "mistake_to_avoid": "Do not greed full glass-cannon at 6/0; one death hands over your entire lead.",
        }
    if float(stats.get("mana", 0.0)) >= 400.0:
        return {
            "when_to_buy": f"Slot {buy_order} rush (build Lost Chapter/Mana component on 1st recall for wave prio).",
            "how_to_use": "Push waves fast on spawn to unlock clean recalls and river roams.",
            "mistake_to_avoid": "Do not skip mana components and get shoved under turret by roaming opponents.",
        }
    if float(stats.get("ap_multiplier", 0.0)) > 0 or iid == "3031":
        return {
            "when_to_buy": f"Slot {max(2, buy_order)} capstone once you already have base AP/Crit items to multiply.",
            "how_to_use": "Forces lethal thresholds against both carries and bruised frontliners.",
            "mistake_to_avoid": "Avoid forcing 1200g+ components while far behind and starved of inventory slots.",
        }

    return {
        "when_to_buy": f"Recommended at Buy Order #{buy_order} ({item.get('gold_total', 3000)}g power spike).",
        "how_to_use": "Play around this completed item spike on dragon/voidgrub timers.",
        "mistake_to_avoid": "Do not recall with unspent gold while missing a full wave under turret.",
    }


class MatchupAndCoachEngine:
    """
    Computes bilateral lane-matchup survival thresholds, 4-phase tactical timelines
    (Starter -> First Recall + Sit-On Component -> 2-Item Core -> Penetration Breakpoints),
    and per-item coach cards backed by verified Challenger/Pro heuristics.
    """

    @classmethod
    def build_coach_blueprint(
        cls,
        champion_key: str,
        base_stats: Dict[str, float],
        base_abilities: Dict[str, Any],
        profile: Dict[str, Any],
        rules: Dict[str, Any],
        primary_variation: Optional[Dict[str, Any]],
        match_ctx: Dict[str, Any],
        opponent_snapshot: Optional[Dict[str, Any]] = None,
        patch_version: Optional[str] = None,
        game_state: str = "even",
    ) -> Dict[str, Any]:
        season_physics = rules.get("season_physics") or {}
        items = list((primary_variation or {}).get("items") or [])
        leg_items = [i for i in items if not i.get("is_boot")]
        boot_item = next((i for i in items if i.get("is_boot")), None)
        rp = (primary_variation or {}).get("rune_page") or {}

        # Inject per-item coach tips onto the variation's items directly (and collect map)
        item_coach_cards: Dict[str, Dict[str, str]] = {}
        for it in items:
            tip = _build_item_coach_tip(it, profile, match_ctx, game_state)
            it["coach_tip"] = tip
            item_coach_cards[str(it["item_id"])] = tip

        # 1. Bilateral Matchup Lethal Threshold Check (Lv6 & Lv11)
        matchup_analysis: Optional[Dict[str, Any]] = None
        opp_traits = match_ctx.get("opponent_traits") or {}
        if opponent_snapshot and opponent_snapshot.get("base_stats") and opponent_snapshot.get("abilities"):
            opp_key = str(opponent_snapshot.get("champion_key") or match_ctx.get("opponent_champion_key") or "Opponent")
            opp_name = str(opponent_snapshot.get("name") or opp_key)
            first_core = leg_items[:1] + ([boot_item] if boot_item else [])
            my_vecs = StatAggregator.compute_level_vectors(
                base_stats,
                first_core,
                max_level=int(rules.get("max_level", 18)),
                patch_version=patch_version,
                season_physics=season_physics,
            )
            opp_sim = CombatSimulator.run_simulation(
                champion_key=opp_key,
                base_stats=opponent_snapshot["base_stats"],
                base_abilities=opponent_snapshot["abilities"],
                patch_diff=None,
                items=[],
                role=str(rules.get("role", "mid")),
                game_map=str(rules.get("game_map", "sr")),
                patch_version=patch_version,
                opponent_snapshot={"champion_key": champion_key, "name": champion_key, "base_stats": base_stats},
            )
            opp_lv6_burst = float(opp_sim["level_curves"][5]["new_burst"])
            opp_lv11_burst = float(opp_sim["level_curves"][10]["new_burst"])
            my_lv6_hp = float(my_vecs["total_hp"][5])
            my_lv11_hp = float(my_vecs["total_hp"][10])
            margin_lv6 = round(my_lv6_hp - opp_lv6_burst, 1)
            if margin_lv6 < 120.0:
                verdict = "LETHAL_RISK"
                lane_rule = f"{opp_name} threatens a Lv6 lethal all-in ({round(opp_lv6_burst)} combo vs {round(my_lv6_hp)} HP); buy defensive boots/component early."
            elif margin_lv6 < 380.0:
                verdict = "CAUTION"
                lane_rule = f"Manage wave spacing around {opp_name}'s Lv6 spike ({round(opp_lv6_burst)} combo); keep Bone Plating / Potion timing clean."
            else:
                verdict = "SAFE"
                lane_rule = f"You hold a +{round(margin_lv6)} HP safety margin at Lv6 against {opp_name}; prioritize proactive core spike."

            matchup_analysis = {
                "opponent_key": opp_key,
                "opponent_name": opp_name,
                "opponent_damage_type": opp_traits.get("damage_type", "physical"),
                "opponent_is_ranged_poke": bool(opp_traits.get("is_ranged_poke")),
                "opponent_is_allin_burst": bool(opp_traits.get("is_allin_burst")),
                "enemy_lvl6_combo": round(opp_lv6_burst, 1),
                "my_lvl6_hp": round(my_lv6_hp, 1),
                "enemy_lvl11_combo": round(opp_lv11_burst, 1),
                "my_lvl11_hp": round(my_lv11_hp, 1),
                "survival_margin_lvl6": margin_lv6,
                "survival_verdict": verdict,
                "lane_rule": lane_rule,
            }

        # 2. First Recall & Sit-On Component
        recall_comp = _pick_first_recall_component(profile, rules, leg_items)
        recall_comp["icon_url"] = build_item_icon_url(patch_version, recall_comp["item_id"])
        sit_comp = _pick_sit_on_component(profile, match_ctx, rules)
        if sit_comp:
            sit_comp["icon_url"] = build_item_icon_url(patch_version, sit_comp["item_id"])

        # 3. Penetration Breakpoint Calculation
        is_ap_only = bool(profile.get("is_ap_user") and not profile.get("is_ad_user"))
        if is_ap_only:
            flat_ref = 15.0
            pct_ref = 0.40
            bp_resist = round(flat_ref / pct_ref, 1)  # 37.5 bonus MR (i.e. > 1 Mantle/Mercs)
            bp_stat = "MR"
            bp_note = f"Void Staff (40%) mathematically outperforms 15 Flat Magic Pen once enemies gain +{round(bp_resist)} bonus MR (Merc Treads or Null-Magic Mantle)."
        else:
            flat_ref = 18.0
            pct_ref = 0.35
            bp_resist = round(flat_ref / pct_ref, 1)  # 51.4 total armor
            bp_stat = "Armor"
            bp_note = f"35% Armor Pen (LDR / Serylda) overtakes 18 Lethality once targets exceed {round(bp_resist)} total Armor (virtually all champions by Lv9+ or Plated Steelcaps)."

        # 4. Survival Minor Rune Selection Highlight
        all_minor_keys = {
            r["key"]: r
            for r in (
                ((rp.get("primary_tree") or {}).get("runes") or [])
                + ((rp.get("secondary_tree") or {}).get("runes") or [])
            )
        }
        survival_rune = (
            all_minor_keys.get("SecondWind")
            or all_minor_keys.get("BonePlating")
            or all_minor_keys.get("Conditioning")
            or all_minor_keys.get("Overgrowth")
            or all_minor_keys.get("TasteOfBlood")
            or all_minor_keys.get("Triumph")
        )

        # Starter preview from lane plan
        from app.engine.champion_archetypes import build_lane_starter_plan
        lane_plan = build_lane_starter_plan(
            champion_key=champion_key,
            profile=profile,
            role=str(rules.get("role", "mid")),
            game_map=str(rules.get("game_map", "sr")),
            patch_version=patch_version,
            match_context=match_ctx,
        )

        core_two = leg_items[:2]
        late_items = leg_items[2:]

        state_rule_key = "ahead_bounty_protect" if game_state == "ahead" else ("behind_comeback" if game_state == "behind" else "even_standard")
        if game_state == "ahead":
            late_rule = "Ahead (Bounty Protection): Pair 3rd-slot defensive anchor (Zhonya/Death's Dance/Maw/GA) with your 2-item core so you never hand over a 1000g Shutdown Bounty."
        elif game_state == "behind":
            late_rule = "Behind (Comeback): Skip 3500g+ luxury walls; buy affordable %Penetration and damage spikes to claim enemy Shutdown Bounties."
        else:
            late_rule = bp_note

        phases: List[Dict[str, Any]] = [
            {
                "phase_key": "lane_start",
                "time_window": "0:00 – 4:00",
                "title": "Lane Start & Survival Setup",
                "items": [
                    {
                        "item_id": lane_plan["starter_item_id"],
                        "name": lane_plan["starter_name"],
                        "gold_total": 450 if lane_plan["starter_item_id"] in ("1054", "1055", "1056") else 400,
                        "icon_url": lane_plan["starter_icon_url"],
                    }
                ],
                "highlight_rune": survival_rune,
                "tactical_rule": (
                    matchup_analysis["lane_rule"]
                    if matchup_analysis
                    else f"Start {lane_plan['starter_name']} and max {lane_plan['skill_order']} to control wave tempo."
                ),
            },
            {
                "phase_key": "first_recall",
                "time_window": "4:30 – 8:30 (800g–1300g)",
                "title": "First Recall Component & Sit-On Counter",
                "items": [recall_comp] + ([sit_comp] if sit_comp else []),
                "sit_on_component": sit_comp,
                "tactical_rule": (
                    f"Crash the cannon wave before recalling for {recall_comp['name']} ({recall_comp['gold_total']}g). "
                    + (
                        f"Buy {sit_comp['name']} ({sit_comp['gold_total']}g) and SIT ON IT without upgrading to save ~1900g toward your 2-item core!"
                        if sit_comp
                        else "Avoid forcing awkward recalls; convert every gold threshold into waveclear stats."
                    )
                ),
            },
            {
                "phase_key": "two_item_core",
                "time_window": "11:00 – 19:00",
                "title": "2-Item Proactive Core & Boot Timing",
                "items": core_two + ([boot_item] if boot_item else []),
                "tactical_rule": (
                    "Complete your proactive 2-item core + Tier-2/3 Boots before deviating to reactive luxury items. "
                    f"Total core cost: {sum(int(i.get('gold_total', 0)) for i in core_two)}g."
                ),
            },
            {
                "phase_key": "late_breakpoints",
                "time_window": "20:00+",
                "title": "Slot 3+ Breakpoints & Bounty Rules",
                "items": late_items,
                "breakpoint_stat": bp_stat,
                "breakpoint_value": bp_resist,
                "state_rule_key": state_rule_key,
                "tactical_rule": late_rule,
            },
        ]

        auto_params = [
            f"Season {season_physics.get('display_season', 16)} Physics (Crit {int(round(float(season_physics.get('base_crit_damage_multiplier', 2.0)) * 100))}%, AS Cap {season_physics.get('attack_speed_cap', 3.0)})",
            "Melee/Ranged Passive Modifiers",
            "415/490 MS Soft Caps & Multiplicative Tenacity",
            "4-Step Shred -> %Pen -> Flat Pen Order",
            "Champion AS Ratio & Energy/Mana Resource Curve",
            "55+ Item Passives & Game-State Bounty Math",
        ]
        active_count = len(auto_params) + (1 if match_ctx.get("opponent_champion_key") else 0) + len(match_ctx.get("enemy_threats") or []) + (1 if match_ctx.get("team_damage_profile") != "balanced" else 0) + (1 if match_ctx.get("team_frontline") != "standard" else 0) + (1 if match_ctx.get("macro_strategy") != "standard" else 0)

        return {
            "active_parameters_count": active_count,
            "auto_parameters": auto_params,
            "match_context": match_ctx,
            "matchup_analysis": matchup_analysis,
            "penetration_breakpoint": {
                "stat": bp_stat,
                "threshold": bp_resist,
                "note": bp_note,
            },
            "phases": phases,
            "item_coach_cards": item_coach_cards,
        }
