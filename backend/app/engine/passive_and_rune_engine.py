from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from app.engine.damage_calculator import DamageCalculator, get_target_profile_vectors


def _level_scale(n_levels: int) -> np.ndarray:
    """Linear scaling vector: 0.0 at Level 1, 1.0 at Level 18 (extrapolated linearly for Levels 19-20)."""
    levels = np.arange(1, n_levels + 1, dtype=np.float64)
    return (levels - 1.0) / 17.0


# Supported Keystone runes metadata (also consumed by BuildOptimizerEngine)
SUPPORTED_KEYSTONES: Dict[str, Dict[str, Any]] = {
    "Electrocute": {"label": "Electrocute", "tree": "Domination", "archetypes": ["Mage", "Assassin"]},
    "DarkHarvest": {"label": "Dark Harvest", "tree": "Domination", "archetypes": ["Mage", "Assassin", "Marksman"]},
    "HailOfBlades": {"label": "Hail of Blades", "tree": "Domination", "archetypes": ["Assassin", "Marksman", "Fighter"]},
    "ArcaneComet": {"label": "Arcane Comet", "tree": "Sorcery", "archetypes": ["Mage", "Support"]},
    "SummonAery": {"label": "Summon Aery", "tree": "Sorcery", "archetypes": ["Mage", "Support"]},
    "PhaseRush": {"label": "Phase Rush", "tree": "Sorcery", "archetypes": ["Mage", "Fighter"]},
    "Conqueror": {"label": "Conqueror", "tree": "Precision", "archetypes": ["Fighter", "Assassin", "Mage"]},
    "LethalTempo": {"label": "Lethal Tempo", "tree": "Precision", "archetypes": ["Marksman", "Fighter"]},
    "PressTheAttack": {"label": "Press the Attack", "tree": "Precision", "archetypes": ["Marksman", "Fighter"]},
    "FleetFootwork": {"label": "Fleet Footwork", "tree": "Precision", "archetypes": ["Marksman", "Fighter", "Assassin"]},
    "FirstStrike": {"label": "First Strike", "tree": "Inspiration", "archetypes": ["Mage", "Assassin", "Marksman"]},
    "GraspOfTheUndying": {"label": "Grasp of the Undying", "tree": "Resolve", "archetypes": ["Tank", "Fighter"]},
    "Aftershock": {"label": "Aftershock", "tree": "Resolve", "archetypes": ["Tank", "Support"]},
}

# Modeled item passives (Riot Item ID -> display label) covering 60+ completed items
MODELED_ITEM_PASSIVES: Dict[str, str] = {
    "3100": "Lich Bane (Spellblade)",
    "3078": "Trinity Force (Spellblade)",
    "2510": "Dusk and Dawn (AP Fighter Spellblade)",
    "6653": "Liandry's Torment (%HP Burn)",
    "2503": "Blackfire Torch (Burn)",
    "6655": "Luden's Companion (Fire)",
    "4646": "Stormsurge (Squall)",
    "3115": "Nashor's Tooth (On-Hit)",
    "3153": "Blade of the Ruined King (%HP On-Hit)",
    "6672": "Kraken Slayer (3rd Hit)",
    "3091": "Wit's End (Magic On-Hit)",
    "3124": "Guinsoo's Rageblade (Phantom Hit)",
    "3146": "Hextech Gunblade (Lightning Bolt)",
    "3095": "Stormrazor (Energized Bolt)",
    "2512": "Fiendhunter Bolts (Ultimate Crit)",
    "2517": "Endless Hunger (Omnivamp Skirmish)",
    "2520": "Bastionbreaker (Siege Lethality)",
    "2522": "Actualizer (Mana Spell Amp)",
    "6610": "Sundered Sky (Lightshield Strike)",
    "6692": "Eclipse (Ever Rising Moon)",
    "6631": "Stridebreaker (Breaking Shockwave)",
    "3161": "Spear of Shojin (Focused Will)",
    "6333": "Death's Dance (Ignore Pain)",
    "4645": "Shadowflame (Low-HP Crit)",
    "3071": "Black Cleaver (Armor Shred)",
    "3157": "Zhonya's Hourglass (Stasis)",
    "3026": "Guardian Angel (Rebirth)",
    "3053": "Sterak's Gage (Lifeline Shield)",
    "3156": "Maw of Malmortius (Magic Shield)",
    # Expanded coverage across Mage, Marksman, Bruiser, Tank, and Support pools
    "4633": "Riftmaker (Void Corruption & Omnivamp)",
    "4628": "Horizon Focus (Hypershot Amp)",
    "4629": "Cosmic Drive (Spelldance Tempo)",
    "3116": "Rylai's Crystal Scepter (Rimefrost Slow)",
    "3003": "Archangel's / Seraph's (Mana-to-AP & Lifeline)",
    "6657": "Rod of Ages (Timeless HP/Mana Scaling)",
    "3137": "Cryptbloom (Life From Death Nova)",
    "8010": "Bloodletter's Curse (MR Shred)",
    "3102": "Banshee's Veil (Spellshield)",
    "3072": "Bloodthirster (Ichorshield & Lifesteal)",
    "6673": "Immortal Shieldbow (Lifeline Shield)",
    "3046": "Phantom Dancer (Spectral Waltz)",
    "3085": "Runaan's Hurricane (Wind's Fury Bolts)",
    "3094": "Rapid Firecannon (Sharpshooter Range)",
    "6675": "Navori Flickerblade (Cooldown Refund)",
    "6676": "The Collector (Death and Taxes Execute)",
    "3004": "Manamune / Muramana (Shock On-Hit/Spell)",
    "3302": "Terminus (Shadow & Light Dual Pen)",
    "3087": "Statikk Shiv (Electrospark)",
    "3068": "Sunfire Aegis (Immolate Burn)",
    "6664": "Hollow Radiance (Desolate Burn)",
    "3084": "Heartsteel (Colossal Consumption)",
    "3748": "Titanic Hydra (Cleave On-Hit)",
    "3074": "Ravenous Hydra (Cleave Lifesteal)",
    "3181": "Hullbreaker (Skipper Siege)",
    "6665": "Jak'Sho, The Protean (Voidborn Resilience)",
    "2504": "Kaenic Rookern (Magebane Shield)",
    "3065": "Spirit Visage (+25% Heal/Shield Amp)",
    "3143": "Randuin's Omen (Critical Resilience)",
    "3110": "Frozen Heart (Winter's Caress AS Slow)",
    "3075": "Thornmail (Thorns & Grievous Wounds)",
    "2502": "Unending Despair (Anguish Drain)",
    "6617": "Moonstone Renewer (Starlit Grace)",
    "6620": "Echoes of Helia (Soul Siphon)",
    "6621": "Dawncore (First Light Heal/Shield)",
    "3190": "Locket of the Iron Solari (Devotion Team Shield)",
    "3107": "Redemption (Intervention AoE Heal)",
    "3222": "Mikael's Blessing (Purify Cleanse)",
}


def _adaptive_damage_type(stat_vecs: Dict[str, np.ndarray]) -> str:
    """Adaptive Force / damage type: magic if AP > Bonus AD, otherwise physical."""
    if float(stat_vecs["ap"][0]) > float(stat_vecs["bonus_ad"][0]):
        return "magic"
    return "physical"


def _pv(item: Dict[str, Any], *keys: str, default: float) -> float:
    """Reads CDragon _passive_values from item['stats'] when present, otherwise returns default."""
    pvals = (item.get("stats") or {}).get("_passive_values")
    if isinstance(pvals, dict):
        lower_map = {str(k).lower(): v for k, v in pvals.items()}
        for k in keys:
            val = lower_map.get(k.lower())
            if isinstance(val, (int, float)) and not isinstance(val, bool) and float(val) > 0:
                return float(val)
    return default


class PassiveAndRuneEngine:
    """
    Deterministically computes combat contributions of Keystone runes and key item passives
    to Burst, DPS, Auto Attacks, and Effective HP (EHP) across levels 1-18 (or 1-20),
    accounting for Melee vs. Ranged modifiers and season-adaptive caps.
    """

    @staticmethod
    def apply_precombat_rune_stats(
        stat_vecs: Dict[str, np.ndarray],
        keystone_key: Optional[str],
        is_melee: Optional[bool] = None,
        as_cap: float = 2.5,
    ) -> Dict[str, np.ndarray]:
        """Applies in-combat stat-granting keystones such as Conqueror and Lethal Tempo to stat vectors."""
        if not keystone_key:
            return stat_vecs

        effective_melee = True if is_melee is None else bool(is_melee)
        updated = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in stat_vecs.items()}
        scale_01 = _level_scale(len(updated["levels"]))

        if keystone_key == "Conqueror":
            # Melee gains 2 stacks/hit -> faster average stacks (8) vs Ranged (6)
            avg_stacks = 8.0 if effective_melee else 6.0
            is_ap = _adaptive_damage_type(updated) == "magic"
            if is_ap:
                bonus_ap = (1.8 + 2.2 * scale_01) * avg_stacks
                updated["ap"] = np.round(updated["ap"] + bonus_ap, 2)
            else:
                bonus_ad = (1.08 + 1.32 * scale_01) * avg_stacks
                updated["bonus_ad"] = np.round(updated["bonus_ad"] + bonus_ad, 2)
                updated["total_ad"] = np.round(updated["total_ad"] + bonus_ad, 2)

        elif keystone_key == "LethalTempo":
            # Melee gains more AS per stack than Ranged; cap respects active season AS cap
            bonus_as_ratio = (0.30 + 0.15 * np.minimum(1.0, scale_01)) if effective_melee else (0.20 + 0.10 * np.minimum(1.0, scale_01))
            updated["attack_speed"] = np.round(
                np.minimum(as_cap, updated["attack_speed"] * (1.0 + bonus_as_ratio)), 3
            )

        return updated

    @classmethod
    def evaluate_effects(
        cls,
        stat_vecs: Dict[str, np.ndarray],
        aa_net: np.ndarray,
        base_burst: np.ndarray,
        base_dps: np.ndarray,
        items: List[Dict[str, Any]],
        target_profile_key: str = "squishy",
        keystone_key: Optional[str] = None,
        is_melee: Optional[bool] = None,
        target_override: Optional[Dict[str, np.ndarray]] = None,
    ) -> Tuple[np.ndarray, np.ndarray, float, Dict[str, Any]]:
        """
        Evaluates all modeled item passives and the selected Keystone rune.
        Returns: (bonus_burst_vec, bonus_dps_vec, ehp_bonus_ratio, active_effects_meta)
        """
        effective_melee = True if is_melee is None else bool(is_melee)
        n_levels = len(stat_vecs["levels"])
        scale_01 = _level_scale(n_levels)
        target = target_override or get_target_profile_vectors(target_profile_key, n_levels)
        target_hp = target["hp"]
        as_vec = stat_vecs["attack_speed"]
        ap_vec = stat_vecs["ap"]
        base_ad_vec = stat_vecs["base_ad"]
        bonus_ad_vec = stat_vecs["bonus_ad"]
        total_hp_vec = stat_vecs["total_hp"]
        bonus_hp_vec = stat_vecs["bonus_hp"]
        mana_sum = sum(float((i.get("stats") or {}).get("mana", 0.0)) for i in items)
        hsp_arr = stat_vecs.get("heal_shield_power")
        hsp_val = float(hsp_arr[0]) if hsp_arr is not None and len(hsp_arr) > 0 else 0.0
        hsp_mult = 1.0 + hsp_val

        bonus_burst = np.zeros(n_levels, dtype=np.float64)
        bonus_dps = np.zeros(n_levels, dtype=np.float64)
        ehp_bonus_ratio = 0.0
        active_item_passives: List[str] = []

        # --- 1. ITEM PASSIVES ---
        seen_ids = set()
        for item in items:
            iid = str(item.get("item_id", ""))
            if not iid or iid in seen_ids:
                continue
            seen_ids.add(iid)

            if iid not in MODELED_ITEM_PASSIVES:
                continue

            if iid == "3100":  # Lich Bane
                raw = 0.75 * base_ad_vec + 0.40 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 2.5

            elif iid == "3078":  # Trinity Force
                raw = 2.0 * base_ad_vec
                net = DamageCalculator.mitigate_damage(raw, "physical", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 2.5

            elif iid == "2510":  # Dusk and Dawn (AP Fighter Spellblade + dual on-hit)
                raw = 0.85 * base_ad_vec + 0.35 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 2.2

            elif iid == "3146":  # Hextech Gunblade (Lightning Bolt active)
                raw = 175.0 + 78.0 * scale_01 + 0.30 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 25.0
                ehp_bonus_ratio += 0.05

            elif iid == "3095":  # Stormrazor (Energized Bolt)
                raw = np.full(n_levels, _pv(item, "Damage", "EnergizeDamage", default=100.0), dtype=np.float64)
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += (net / 4.5) * np.minimum(1.6, np.maximum(0.8, as_vec))

            elif iid == "6692":  # Eclipse (Melee 6% max HP vs Ranged 4% max HP)
                pct = 0.06 if effective_melee else 0.04
                raw = pct * target_hp
                net = DamageCalculator.mitigate_damage(raw, "physical", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 6.0
                ehp_bonus_ratio += (0.06 if effective_melee else 0.03) * hsp_mult

            elif iid == "6610":  # Sundered Sky (Lightshield Strike heal + crit burst)
                burst_mult = 0.65 if effective_melee else 0.50
                bonus_burst += aa_net * burst_mult
                ehp_bonus_ratio += (0.12 if effective_melee else 0.08) * hsp_mult

            elif iid == "6333":  # Death's Dance (Ignore Pain: 30% melee vs 10% ranged stagger)
                ehp_bonus_ratio += 0.12 if effective_melee else 0.06

            elif iid == "2517":  # Endless Hunger (Omnivamp skirmish sustain)
                ehp_bonus_ratio += 0.10 if effective_melee else 0.07

            elif iid == "2522":  # Actualizer (Mana Spell Amp)
                bonus_burst += base_burst * 0.07
                bonus_dps += base_dps * 0.07

            elif iid == "6653":  # Liandry's Torment (2% max HP/sec over 3s + Suffering amp)
                raw_per_sec = 0.02 * target_hp
                net_per_sec = DamageCalculator.mitigate_damage(
                    raw_per_sec, "magic", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_per_sec * 3.0 + base_burst * 0.03
                bonus_dps += net_per_sec + base_dps * 0.04

            elif iid == "2503":  # Blackfire Torch (20 + 2% AP/sec over 3s)
                raw_per_sec = 20.0 + 0.02 * ap_vec
                net_per_sec = DamageCalculator.mitigate_damage(
                    raw_per_sec, "magic", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_per_sec * 3.0
                bonus_dps += net_per_sec

            elif iid == "6655":  # Luden's Companion (single-target full fire proc)
                raw = 120.0 + 0.08 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 10.0

            elif iid == "4646":  # Stormsurge
                raw = 125.0 + 0.10 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 30.0

            elif iid == "3115":  # Nashor's Tooth (15 + 15% AP on-hit)
                raw_hit = 15.0 + 0.15 * ap_vec
                net_hit = DamageCalculator.mitigate_damage(
                    raw_hit, "magic", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_hit * 2.0
                bonus_dps += net_hit * as_vec

            elif iid == "3153":  # Blade of the Ruined King (Melee higher %HP vs Ranged reduced %HP)
                bork_pct = 0.045 if effective_melee else 0.028
                raw_hit = bork_pct * target_hp
                net_hit = DamageCalculator.mitigate_damage(
                    raw_hit, "physical", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_hit * 2.0
                bonus_dps += net_hit * as_vec
                ehp_bonus_ratio += 0.04

            elif iid == "6672":  # Kraken Slayer (150..200 physical every 3rd attack)
                raw_3rd = 150.0 + 50.0 * scale_01
                net_3rd = DamageCalculator.mitigate_damage(
                    raw_3rd, "physical", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_3rd * (2.0 / 3.0)
                bonus_dps += (net_3rd / 3.0) * as_vec

            elif iid == "3091":  # Wit's End (45 magic on-hit)
                raw_hit = np.full(n_levels, 45.0, dtype=np.float64)
                net_hit = DamageCalculator.mitigate_damage(
                    raw_hit, "magic", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_hit * 2.0
                bonus_dps += net_hit * as_vec

            elif iid == "3124":  # Guinsoo's Rageblade (30 magic on-hit + Seething Strike phantom hit)
                raw_hit = np.full(n_levels, 30.0, dtype=np.float64)
                net_hit = DamageCalculator.mitigate_damage(
                    raw_hit, "magic", stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_hit * 2.5
                bonus_dps += net_hit * as_vec * 1.25

            elif iid == "4645":  # Shadowflame (+6% average effective magic crit multiplier below 40% HP)
                bonus_burst += base_burst * 0.06
                bonus_dps += base_dps * 0.06

            elif iid == "3071":  # Black Cleaver (Armor shred handled by 4-step DamageCalculator when vector is present)
                has_shred_vec = (
                    "armor_shred_percent" in stat_vecs
                    and float(stat_vecs["armor_shred_percent"][0]) > 0.0
                )
                if not has_shred_vec:
                    armor_factor = target["armor"] / (100.0 + target["armor"])
                    amp = 0.18 * armor_factor
                    bonus_burst += base_burst * (amp * 0.5)
                    bonus_dps += base_dps * amp

            elif iid in ("3157", "3026"):  # Zhonya's Hourglass / Guardian Angel
                ehp_bonus_ratio += 0.12

            elif iid in ("3053", "3156"):  # Sterak's Gage / Maw of Malmortius Lifeline shield
                ehp_bonus_ratio += 0.15 * hsp_mult

            elif iid == "4633":  # Riftmaker (Void Corruption +6% ramp + HP->AP + Omnivamp)
                bonus_burst += base_burst * 0.03
                bonus_dps += base_dps * 0.06
                ehp_bonus_ratio += 0.06

            elif iid == "4628":  # Horizon Focus (Hypershot +10% amp)
                bonus_burst += base_burst * 0.08
                bonus_dps += base_dps * 0.06

            elif iid == "4629":  # Cosmic Drive (Spelldance tempo DPS)
                bonus_dps += base_dps * 0.04

            elif iid == "3116":  # Rylai's Crystal Scepter (Slow -> combat kite/uptime EHP)
                ehp_bonus_ratio += 0.06

            elif iid == "3003":  # Archangel's / Seraph's (Mana-to-AP + Lifeline shield)
                bonus_ap_est = max(0.0, (mana_sum + 400.0) * 0.02)
                bonus_burst += bonus_ap_est * 1.4
                ehp_bonus_ratio += 0.11 * hsp_mult

            elif iid == "6657":  # Rod of Ages (Timeless HP/Mana/Sustain)
                ehp_bonus_ratio += 0.08

            elif iid == "3137":  # Cryptbloom (Teamfight heal nova)
                ehp_bonus_ratio += 0.05 * hsp_mult

            elif iid == "3102":  # Banshee's Veil (Spellshield)
                ehp_bonus_ratio += 0.09

            elif iid == "3072":  # Bloodthirster (Ichorshield + Lifesteal)
                ehp_bonus_ratio += 0.11

            elif iid == "6673":  # Immortal Shieldbow (Lifeline shield)
                ehp_bonus_ratio += 0.13 * hsp_mult

            elif iid == "3046":  # Phantom Dancer (Ghosting + uptime DPS)
                bonus_dps += aa_net * as_vec * 0.08

            elif iid == "3085":  # Runaan's Hurricane (Bolts AoE teamfight value)
                bonus_dps += aa_net * as_vec * 0.12

            elif iid == "3094":  # Rapid Firecannon (Energized poke + safe range uptime)
                raw_rf = np.full(n_levels, 40.0, dtype=np.float64)
                net_rf = DamageCalculator.mitigate_damage(raw_rf, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_rf
                ehp_bonus_ratio += 0.04

            elif iid == "6675":  # Navori Flickerblade (Basic CD refund on AA)
                bonus_dps += base_dps * 0.09

            elif iid == "6676":  # The Collector (5% HP Execute threshold)
                bonus_burst += target_hp * 0.025
                bonus_dps += base_dps * 0.03

            elif iid == "3004":  # Manamune / Muramana (Shock bonus physical damage)
                raw_shock = 45.0 + 0.025 * (mana_sum + 500.0)
                net_shock = DamageCalculator.mitigate_damage(
                    np.full(n_levels, raw_shock, dtype=np.float64),
                    "physical",
                    stat_vecs,
                    target_profile_key,
                    target_override=target_override,
                )
                bonus_burst += net_shock * 2.0
                bonus_dps += net_shock * 0.85

            elif iid == "3302":  # Terminus (Light/Dark resists + dual pen ramp)
                raw_hit = np.full(n_levels, 30.0, dtype=np.float64)
                net_hit = DamageCalculator.mitigate_damage(raw_hit, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_hit * 2.0
                bonus_dps += net_hit * as_vec + base_dps * 0.05
                ehp_bonus_ratio += 0.06

            elif iid == "3087":  # Statikk Shiv (Electrospark chain)
                raw_shiv = np.full(n_levels, 60.0, dtype=np.float64)
                net_shiv = DamageCalculator.mitigate_damage(raw_shiv, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_shiv
                bonus_dps += net_shiv / 8.0

            elif iid in ("3068", "6664"):  # Sunfire Aegis / Hollow Radiance (Immolate burn)
                raw_burn = 20.0 + 25.0 * scale_01 + 0.0175 * bonus_hp_vec
                net_burn = DamageCalculator.mitigate_damage(raw_burn, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_burn * 2.5
                bonus_dps += net_burn

            elif iid == "3084":  # Heartsteel (Colossal Consumption proc)
                raw_hs = 70.0 + 0.06 * total_hp_vec
                net_hs = DamageCalculator.mitigate_damage(raw_hs, "physical", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_hs
                ehp_bonus_ratio += 0.08

            elif iid == "3748":  # Titanic Hydra (HP cleave on-hit)
                raw_tit = 20.0 + 0.02 * total_hp_vec
                net_tit = DamageCalculator.mitigate_damage(raw_tit, "physical", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_tit * 2.0
                bonus_dps += net_tit * as_vec

            elif iid == "3074":  # Ravenous Hydra (Crescent active + lifesteal)
                bonus_burst += aa_net * 0.85
                ehp_bonus_ratio += 0.07

            elif iid == "3181":  # Hullbreaker (5th-hit Skipper proc)
                raw_hb = (1.20 if effective_melee else 0.84) * base_ad_vec + 0.03 * total_hp_vec
                net_hb = DamageCalculator.mitigate_damage(raw_hb, "physical", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net_hb * 0.5
                bonus_dps += (net_hb / 5.0) * as_vec

            elif iid == "6665":  # Jak'Sho (Voidborn Resilience +30% bonus resists)
                ehp_bonus_ratio += 0.14

            elif iid == "2504":  # Kaenic Rookern (15% max HP magic shield)
                ehp_bonus_ratio += 0.15

            elif iid == "3065":  # Spirit Visage (+25% healing & shielding)
                ehp_bonus_ratio += 0.12 * hsp_mult

            elif iid == "3143":  # Randuin's Omen (Critical Resilience)
                ehp_bonus_ratio += 0.10

            elif iid == "3110":  # Frozen Heart (Winter's Caress -20% enemy AS)
                ehp_bonus_ratio += 0.10

            elif iid == "3075":  # Thornmail (Thorns reflect + Grievous Wounds)
                raw_th = 20.0 + 0.12 * stat_vecs["armor"]
                net_th = DamageCalculator.mitigate_damage(raw_th, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_dps += net_th * 0.9
                ehp_bonus_ratio += 0.05

            elif iid == "2502":  # Unending Despair (Anguish AoE drain)
                raw_ud = 30.0 + 0.03 * bonus_hp_vec
                net_ud = DamageCalculator.mitigate_damage(raw_ud, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_dps += net_ud / 4.0
                ehp_bonus_ratio += 0.10

            elif iid == "3161":  # Spear of Shojin (Focused Will spell amp)
                bonus_burst += base_burst * 0.06
                bonus_dps += base_dps * 0.07

            elif iid == "2512":  # Fiendhunter Bolts (Ultimate Crit)
                bonus_burst += base_burst * 0.05
                bonus_dps += base_dps * 0.04

            elif iid == "2520":  # Bastionbreaker (Siege Lethality)
                bonus_burst += base_burst * 0.04

            elif iid == "6631":  # Stridebreaker (Breaking Shockwave)
                bonus_burst += aa_net * 0.75
                ehp_bonus_ratio += 0.04

            elif iid in ("6617", "6620", "6621", "3190", "3107", "3222"):  # Support utility passives
                ehp_bonus_ratio += 0.09 * hsp_mult

            active_item_passives.append(MODELED_ITEM_PASSIVES[iid])

        # --- 2. KEYSTONE RUNE EFFECT ---
        keystone_label: Optional[str] = None
        if keystone_key and keystone_key in SUPPORTED_KEYSTONES:
            keystone_label = SUPPORTED_KEYSTONES[keystone_key]["label"]
            adapt_type = _adaptive_damage_type(stat_vecs)

            if keystone_key == "Electrocute":
                raw = 70.0 + 170.0 * scale_01 + 0.10 * bonus_ad_vec + 0.05 * ap_vec
                cd = np.full(n_levels, 20.0, dtype=np.float64)
                net = DamageCalculator.mitigate_damage(raw, adapt_type, stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / cd

            elif keystone_key == "DarkHarvest":
                est_stacks = 2.0 + 10.0 * scale_01
                raw = 20.0 + 40.0 * scale_01 + est_stacks * 9.0 + 0.10 * bonus_ad_vec + 0.05 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, adapt_type, stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 35.0

            elif keystone_key == "ArcaneComet":
                raw = 30.0 + 100.0 * scale_01 + 0.10 * bonus_ad_vec + 0.05 * ap_vec
                cd = np.maximum(8.0, 20.0 - 12.0 * scale_01)
                net = DamageCalculator.mitigate_damage(raw, adapt_type, stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / cd

            elif keystone_key == "SummonAery":
                raw = 10.0 + 40.0 * scale_01 + 0.10 * bonus_ad_vec + 0.05 * ap_vec
                net = DamageCalculator.mitigate_damage(raw, adapt_type, stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 3.5

            elif keystone_key == "HailOfBlades":
                # +1.5 extra auto-attacks in short burst window
                bonus_burst += aa_net * 1.5
                bonus_dps += (aa_net * 1.5) / 10.0

            elif keystone_key == "PressTheAttack":
                raw = 40.0 + 120.0 * scale_01
                net = DamageCalculator.mitigate_damage(raw, adapt_type, stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net + base_burst * 0.04
                bonus_dps += net / 6.0 + base_dps * 0.08

            elif keystone_key == "FirstStrike":
                # +7% melee vs +5% ranged true damage amplification on burst combo
                fs_amp = 0.07 if effective_melee else 0.05
                bonus_burst += base_burst * fs_amp
                bonus_dps += (base_burst * fs_amp) / 20.0

            elif keystone_key == "LethalTempo":
                raw_hit = 9.0 + 21.0 * scale_01
                net_hit = DamageCalculator.mitigate_damage(
                    raw_hit, adapt_type, stat_vecs, target_profile_key, target_override=target_override
                )
                bonus_burst += net_hit * 2.0
                bonus_dps += net_hit * as_vec

            elif keystone_key == "Conqueror":
                ehp_bonus_ratio += 0.05 if effective_melee else 0.03

            elif keystone_key == "FleetFootwork":
                ehp_bonus_ratio += 0.06 if effective_melee else 0.04

            elif keystone_key == "PhaseRush":
                ehp_bonus_ratio += 0.04

            elif keystone_key == "GraspOfTheUndying":
                grasp_pct = 0.035 if effective_melee else 0.021
                raw = grasp_pct * total_hp_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 4.0
                ehp_bonus_ratio += 0.07 if effective_melee else 0.04

            elif keystone_key == "Aftershock":
                raw = 25.0 + 95.0 * scale_01 + 0.08 * bonus_hp_vec
                net = DamageCalculator.mitigate_damage(raw, "magic", stat_vecs, target_profile_key, target_override=target_override)
                bonus_burst += net
                bonus_dps += net / 20.0
                ehp_bonus_ratio += 0.12

        meta = {
            "keystone": keystone_key,
            "keystone_label": keystone_label,
            "item_passives": active_item_passives,
            "ehp_bonus_pct": round(ehp_bonus_ratio * 100.0, 2),
        }
        return bonus_burst, bonus_dps, ehp_bonus_ratio, meta
