import numpy as np

from app.engine.build_optimizer import (
    ARAM_DISABLED_ITEM_IDS,
    BuildOptimizerEngine,
    filter_candidate_items,
    infer_champion_profile,
)
from app.engine.champion_archetypes import (
    CHAMPION_SUBCLASS_MAP,
    SUPPORT_ONLY_ITEM_IDS,
    build_lane_starter_plan,
    resolve_champion_archetype,
)
from app.engine.passive_and_rune_engine import PassiveAndRuneEngine
from app.engine.stat_aggregator import StatAggregator


def _build_synthetic_item_pool():
    def _it(item_id, name, gold, stats, tags=None, unique_groups=None):
        return {
            "item_id": item_id,
            "name": name,
            "gold_total": gold,
            "stats": stats,
            "tags": tags or [],
            "unique_groups": unique_groups or [],
        }

    return [
        # AD Fighter / Diver / Juggernaut
        _it("3078", "Trinity Force", 3333, {"ad": 36.0, "hp": 333.0, "attack_speed": 0.30, "ability_haste": 15.0}),
        _it("3153", "Blade of the Ruined King", 3200, {"ad": 40.0, "attack_speed": 0.25, "lifesteal": 0.10}),
        _it("6610", "Sundered Sky", 3100, {"ad": 40.0, "hp": 400.0, "ability_haste": 10.0}),
        _it("6692", "Eclipse", 2900, {"ad": 60.0, "ability_haste": 15.0}),
        _it("6631", "Stridebreaker", 3300, {"ad": 40.0, "hp": 450.0, "attack_speed": 0.25}, unique_groups=["Hydra"]),
        _it("3071", "Black Cleaver", 3000, {"ad": 40.0, "hp": 400.0, "ability_haste": 20.0}, unique_groups=["Fatality"]),
        _it("3053", "Sterak's Gage", 3200, {"hp": 400.0}, unique_groups=["Lifeline"]),
        _it("6333", "Death's Dance", 3300, {"ad": 60.0, "armor": 50.0, "ability_haste": 15.0}),
        _it("3161", "Spear of Shojin", 3100, {"ad": 45.0, "hp": 450.0}),
        _it("3091", "Wit's End", 2800, {"attack_speed": 0.50, "mr": 45.0}),
        _it("3748", "Titanic Hydra", 3300, {"ad": 40.0, "hp": 600.0}, unique_groups=["Hydra"]),
        _it("3074", "Ravenous Hydra", 3300, {"ad": 65.0, "lifesteal": 0.12, "ability_haste": 15.0}, unique_groups=["Hydra"]),
        _it("2517", "Endless Hunger", 3100, {"ad": 55.0, "ability_haste": 15.0}),
        _it("3026", "Guardian Angel", 3200, {"ad": 55.0, "armor": 45.0}),
        # AD Assassin / Lethality
        _it("3142", "Youmuu's Ghostblade", 2800, {"ad": 55.0, "lethality": 18.0, "move_speed": 20.0}),
        _it("6697", "Hubris", 3000, {"ad": 60.0, "lethality": 18.0, "ability_haste": 10.0}),
        _it("6698", "Profane Hydra", 2850, {"ad": 55.0, "lethality": 18.0, "ability_haste": 10.0}, unique_groups=["Hydra"]),
        _it("6699", "Voltaic Cyclosword", 3000, {"ad": 55.0, "lethality": 18.0, "ability_haste": 10.0}),
        _it("6694", "Serylda's Grudge", 3000, {"ad": 45.0, "armor_pen_percent": 0.35, "ability_haste": 15.0}, unique_groups=["Fatality"]),
        _it("3814", "Edge of Night", 3000, {"ad": 50.0, "lethality": 15.0, "hp": 250.0}),
        _it("2520", "Bastionbreaker", 3200, {"ad": 55.0, "lethality": 22.0, "ability_haste": 15.0}),
        # Crit & On-Hit & Spell-Caster Marksman
        _it("3032", "Yun Tal Wildarrows", 3000, {"ad": 55.0, "attack_speed": 0.35, "crit_chance": 0.25}),
        _it("6672", "Kraken Slayer", 3100, {"ad": 45.0, "attack_speed": 0.40}),
        _it("3031", "Infinity Edge", 3500, {"ad": 70.0, "crit_chance": 0.25}),
        _it("3036", "Lord Dominik's Regards", 3100, {"ad": 35.0, "armor_pen_percent": 0.35, "crit_chance": 0.25}, unique_groups=["Fatality"]),
        _it("3033", "Mortal Reminder", 3200, {"ad": 35.0, "armor_pen_percent": 0.30, "crit_chance": 0.25}, unique_groups=["Fatality"]),
        _it("3094", "Rapid Firecannon", 2650, {"attack_speed": 0.35, "crit_chance": 0.25}),
        _it("3046", "Phantom Dancer", 2650, {"attack_speed": 0.65, "crit_chance": 0.25}),
        _it("3085", "Runaan's Hurricane", 2650, {"attack_speed": 0.40, "crit_chance": 0.25}),
        _it("3095", "Stormrazor", 3200, {"ad": 50.0, "attack_speed": 0.20, "crit_chance": 0.25}),
        _it("2512", "Fiendhunter Bolts", 2650, {"attack_speed": 0.40, "crit_chance": 0.25}),
        _it("3508", "Essence Reaver", 3050, {"ad": 55.0, "crit_chance": 0.25, "ability_haste": 20.0}),
        _it("3004", "Manamune", 2900, {"ad": 35.0, "mana": 500.0, "ability_haste": 15.0}, unique_groups=["Manaflow"]),
        _it("3072", "Bloodthirster", 3400, {"ad": 80.0, "lifesteal": 0.15}),
        _it("6676", "The Collector", 3000, {"ad": 50.0, "lethality": 10.0, "crit_chance": 0.25}),
        # AP Mage / Assassin / AP Bruiser
        _it("6655", "Luden's Companion", 2850, {"ap": 100.0, "mana": 600.0, "ability_haste": 10.0}),
        _it("2503", "Blackfire Torch", 2800, {"ap": 80.0, "mana": 600.0, "ability_haste": 20.0}),
        _it("3118", "Malignance", 2700, {"ap": 85.0, "mana": 600.0, "ability_haste": 15.0}),
        _it("6653", "Liandry's Torment", 3000, {"ap": 70.0, "hp": 300.0}),
        _it("3089", "Rabadon's Deathcap", 3500, {"ap": 130.0}),
        _it("3135", "Void Staff", 3000, {"ap": 95.0, "magic_pen_percent": 0.40}, unique_groups=["Blight"]),
        _it("3157", "Zhonya's Hourglass", 3250, {"ap": 105.0, "armor": 50.0}),
        _it("4645", "Shadowflame", 3200, {"ap": 110.0, "magic_pen_flat": 15.0}),
        _it("4646", "Stormsurge", 2800, {"ap": 90.0, "magic_pen_flat": 15.0}),
        _it("3115", "Nashor's Tooth", 2900, {"ap": 80.0, "attack_speed": 0.50, "ability_haste": 15.0}),
        _it("3116", "Rylai's Crystal Scepter", 2600, {"ap": 65.0, "hp": 400.0}),
        _it("3003", "Archangel's Staff", 2900, {"ap": 70.0, "mana": 600.0, "ability_haste": 25.0}, unique_groups=["Manaflow"]),
        _it("4633", "Riftmaker", 3100, {"ap": 70.0, "hp": 350.0, "ability_haste": 15.0}),
        _it("3100", "Lich Bane", 2900, {"ap": 100.0, "ability_haste": 10.0}),
        _it("3146", "Hextech Gunblade", 3000, {"ap": 80.0, "ad": 40.0, "lifesteal": 0.10}),
        _it("2510", "Dusk and Dawn", 3100, {"ap": 70.0, "hp": 300.0, "attack_speed": 0.25, "ability_haste": 20.0}),
        _it("2522", "Actualizer", 3100, {"ap": 90.0, "mana": 400.0, "ability_haste": 10.0}),
        # Tanks
        _it("3068", "Sunfire Aegis", 2700, {"hp": 350.0, "armor": 50.0, "ability_haste": 10.0}, unique_groups=["Immolate"]),
        _it("6664", "Hollow Radiance", 2800, {"hp": 400.0, "mr": 40.0, "ability_haste": 10.0}, unique_groups=["Immolate"]),
        _it("3084", "Heartsteel", 3000, {"hp": 900.0}),
        _it("3075", "Thornmail", 2450, {"hp": 150.0, "armor": 75.0}),
        _it("3110", "Frozen Heart", 2500, {"armor": 75.0, "mana": 400.0, "ability_haste": 20.0}),
        _it("6665", "Jak'Sho, The Protean", 3200, {"hp": 350.0, "armor": 45.0, "mr": 45.0}),
        _it("3065", "Spirit Visage", 2700, {"hp": 400.0, "mr": 50.0, "ability_haste": 10.0}),
        _it("4401", "Force of Nature", 2800, {"hp": 400.0, "mr": 55.0}),
        _it("3742", "Dead Man's Plate", 2900, {"hp": 350.0, "armor": 55.0}),
        _it("8020", "Abyssal Mask", 2650, {"hp": 350.0, "mr": 45.0, "ability_haste": 15.0}),
        # Support (Enchanter + Tank)
        _it("6617", "Moonstone Renewer", 2200, {"ap": 25.0, "hp": 200.0, "ability_haste": 20.0}),
        _it("6616", "Staff of Flowing Water", 2250, {"ap": 35.0, "ability_haste": 15.0}),
        _it("3504", "Ardent Censer", 2200, {"ap": 45.0}),
        _it("6620", "Echoes of Helia", 2200, {"ap": 35.0, "hp": 200.0, "ability_haste": 20.0}),
        _it("6621", "Dawncore", 2500, {"ap": 45.0}),
        _it("3107", "Redemption", 2300, {"hp": 200.0, "ability_haste": 15.0}),
        _it("2065", "Shurelya's Battlesong", 2200, {"ap": 50.0, "ability_haste": 15.0}),
        _it("3190", "Locket of the Iron Solari", 2200, {"hp": 200.0, "armor": 25.0, "mr": 25.0, "ability_haste": 10.0}),
        _it("3109", "Knight's Vow", 2300, {"hp": 200.0, "armor": 40.0, "ability_haste": 10.0}),
        _it("3050", "Zeke's Convergence", 2200, {"hp": 300.0, "armor": 25.0, "mr": 25.0, "ability_haste": 10.0}),
        _it("2524", "Bandlepipes", 2300, {"hp": 250.0, "armor": 25.0, "mr": 25.0}),
        # Boots
        _it("3006", "Berserker's Greaves", 1100, {"attack_speed": 0.25, "move_speed": 45.0}, tags=["Boots"], unique_groups=["Boots"]),
        _it("3020", "Sorcerer's Shoes", 1100, {"magic_pen_flat": 12.0, "move_speed": 45.0}, tags=["Boots"], unique_groups=["Boots"]),
        _it("3047", "Plated Steelcaps", 1200, {"armor": 25.0, "move_speed": 45.0}, tags=["Boots"], unique_groups=["Boots"]),
        _it("3111", "Mercury's Treads", 1300, {"mr": 20.0, "move_speed": 45.0}, tags=["Boots"], unique_groups=["Boots"]),
        _it("3158", "Ionian Boots of Lucidity", 900, {"ability_haste": 10.0, "move_speed": 45.0}, tags=["Boots"], unique_groups=["Boots"]),
        _it("3009", "Boots of Swiftness", 1000, {"move_speed": 55.0}, tags=["Boots"], unique_groups=["Boots"]),
        _it("3174", "Armored Advance", 1700, {"armor": 40.0, "move_speed": 50.0}, tags=["Boots"], unique_groups=["Boots"]),
    ]


def _synthetic_kit(dmg_type: str, subclass: str):
    is_magic = dmg_type == "magic"
    is_physical = dmg_type == "physical"
    q_ap, e_ap, q_ad, w_ad = (0.75, 0.65, 0.0, 0.0) if is_magic else ((0.0, 0.0, 0.90, 0.50) if is_physical else (0.50, 0.40, 0.60, 0.45))
    ab_dmg_type = "magic" if is_magic else ("physical" if is_physical else "physical")

    tags = ["Fighter"]
    if subclass in ("crit_marksman", "onhit_marksman", "spell_caster_adc"):
        tags = ["Marksman"]
    elif subclass in ("burst_control_mage", "artillery_poke_mage", "battlemage_roamage"):
        tags = ["Mage"]
    elif subclass == "ad_assassin":
        tags = ["Assassin"]
    elif subclass == "ap_assassin":
        tags = ["Assassin", "Mage"]
    elif subclass in ("vanguard_tank", "engage_tank_support"):
        tags = ["Tank"]
    elif subclass in ("enchanter_support", "mage_poke_support"):
        tags = ["Support"]

    return {
        "base_stats": {
            "base_hp": 620.0,
            "hp_growth": 105.0,
            "base_ad": 64.0,
            "ad_growth": 3.5,
            "base_armor": 34.0,
            "armor_growth": 4.4,
            "base_mr": 32.0,
            "mr_growth": 2.0,
            "base_attack_speed": 0.658,
            "attack_speed_growth": 2.8,
            "attack_range": 550.0 if subclass in ("crit_marksman", "onhit_marksman", "spell_caster_adc", "burst_control_mage", "artillery_poke_mage", "battlemage_roamage", "enchanter_support", "mage_poke_support") else 175.0,
            "base_mana": 350.0,
            "mana_growth": 45.0,
            "move_speed": 335.0,
        },
        "base_abilities": {
            "Q": {"name": "Q", "damage_type": ab_dmg_type, "base_damage": [80.0, 120.0, 160.0, 200.0, 240.0], "scaling": {"bonus_ad": q_ad, "ap": q_ap}, "cooldown": [9.0, 8.0, 7.0, 6.0, 5.0], "mana_cost": [50.0, 50.0, 50.0, 50.0, 50.0]},
            "W": {"name": "W", "damage_type": ab_dmg_type, "base_damage": [60.0, 90.0, 120.0, 150.0, 180.0], "scaling": {"bonus_ad": w_ad, "ap": 0.25 if not is_physical else 0.0}, "cooldown": [14.0, 13.0, 12.0, 11.0, 10.0], "mana_cost": [60.0, 60.0, 60.0, 60.0, 60.0]},
            "E": {"name": "E", "damage_type": ab_dmg_type, "base_damage": [70.0, 105.0, 140.0, 175.0, 210.0], "scaling": {"bonus_ad": 0.35 if not is_magic else 0.0, "ap": e_ap}, "cooldown": [12.0, 11.0, 10.0, 9.0, 8.0], "mana_cost": [50.0, 50.0, 50.0, 50.0, 50.0]},
            "R": {"name": "R", "damage_type": ab_dmg_type, "base_damage": [180.0, 280.0, 380.0], "scaling": {"bonus_ad": 0.8 if not is_magic else 0.0, "ap": 0.8 if not is_physical else 0.0}, "cooldown": [100.0, 85.0, 70.0], "mana_cost": [100.0, 100.0, 100.0]},
        },
        "tags": tags,
    }


def test_all_173_champions_ranked_pool_and_lane_plan():
    assert len(CHAMPION_SUBCLASS_MAP) == 173
    for newest in ("Ambessa", "Aurora", "Locke", "Mel", "Yunara", "Zaahen"):
        assert newest in CHAMPION_SUBCLASS_MAP

    items = _build_synthetic_item_pool()
    pure_ap_ids = {"3089", "6655", "3157", "3115"}

    for champ_key, entry in CHAMPION_SUBCLASS_MAP.items():
        arch = resolve_champion_archetype(champ_key, role=entry["default_role"], off_meta=False)
        assert arch is not None, f"Missing archetype for {champ_key}"

        kit = _synthetic_kit(entry["damage_type"], entry["subclass"])
        profile = infer_champion_profile(
            kit["base_abilities"],
            tags=kit["tags"],
            partype="Mana",
            base_stats=kit["base_stats"],
            champion_key=champ_key,
            role=entry["default_role"],
            off_meta=False,
        )
        pool = filter_candidate_items(items, profile, game_map="sr")
        assert len(pool) >= 5, f"{champ_key} ({entry['subclass']}) pool too small: {len(pool)}"

        pool_ids = {it["item_id"] for it in pool}
        if entry["damage_type"] == "physical":
            assert not (pool_ids & pure_ap_ids), f"Physical champion {champ_key} leaked pure AP items: {pool_ids & pure_ap_ids}"

        if entry["default_role"] != "support" and entry["subclass"] != "enchanter_support":
            assert not (pool_ids & SUPPORT_ONLY_ITEM_IDS), f"Solo/Carry {champ_key} ({entry['default_role']}) leaked support items: {pool_ids & SUPPORT_ONLY_ITEM_IDS}"

        lane_sr = build_lane_starter_plan(champ_key, profile, entry["default_role"], "sr", "16.23.1")
        lane_mayhem = build_lane_starter_plan(champ_key, profile, entry["default_role"], "aram_mayhem", "16.23.1")
        assert lane_sr["starter_item_id"] and lane_sr["skill_order"]
        assert lane_mayhem["starter_item_id"] in ("2051", "3112", "3184")


def test_irelia_off_meta_toggle_and_no_ap_trap():
    items = _build_synthetic_item_pool()
    # Mirror Riot's live Irelia: physical Fighter with incidental AP scaling across W/E/R
    irelia_abilities = {
        "Q": {"name": "Bladesurge", "damage_type": "physical", "base_damage": [5.0, 25.0, 45.0, 65.0, 85.0], "scaling": {"total_ad": 0.70}, "cooldown": [11.0, 10.0, 9.0, 8.0, 7.0], "mana_cost": [20.0, 20.0, 20.0, 20.0, 20.0]},
        "W": {"name": "Defiant Dance", "damage_type": "physical", "base_damage": [10.0, 25.0, 40.0, 55.0, 70.0], "scaling": {"total_ad": 0.40, "ap": 0.40}, "cooldown": [20.0, 18.0, 16.0, 14.0, 12.0], "mana_cost": [70.0, 75.0, 80.0, 85.0, 90.0]},
        "E": {"name": "Flawless Duet", "damage_type": "magic", "base_damage": [80.0, 125.0, 170.0, 215.0, 260.0], "scaling": {"ap": 0.80}, "cooldown": [16.0, 14.5, 13.0, 11.5, 10.0], "mana_cost": [50.0, 50.0, 50.0, 50.0, 50.0]},
        "R": {"name": "Vanguard's Edge", "damage_type": "magic", "base_damage": [125.0, 250.0, 375.0], "scaling": {"ap": 0.70}, "cooldown": [125.0, 105.0, 85.0], "mana_cost": [100.0, 100.0, 100.0]},
    }
    base_stats = {
        "base_hp": 630.0, "hp_growth": 115.0, "base_ad": 65.0, "ad_growth": 4.0,
        "base_armor": 36.0, "armor_growth": 4.7, "base_mr": 30.0, "mr_growth": 2.05,
        "base_attack_speed": 0.656, "attack_speed_growth": 2.5, "attack_range": 200.0,
        "move_speed": 335.0,
    }

    ranked_res = BuildOptimizerEngine.optimize_builds(
        champion_key="Irelia",
        base_stats=base_stats,
        base_abilities=irelia_abilities,
        candidate_items=items,
        tags=["Fighter", "Assassin"],
        role="top",
        game_map="sr",
        off_meta=False,
    )
    assert ranked_res["lane_plan"]["starter_item_id"] in ("1054", "1055")
    assert ranked_res["lane_plan"]["skill_order"] == "Q > E > W"
    pure_ap_ids = {"3089", "6655", "3157", "3115", "4645", "4646", "3135"}
    for var in ranked_res["variations"]:
        built_ids = {it["item_id"] for it in var["items"]}
        assert not (built_ids & pure_ap_ids), f"Ranked Irelia built AP items: {built_ids & pure_ap_ids}"

    off_meta_profile = infer_champion_profile(
        irelia_abilities, tags=["Fighter", "Assassin"], base_stats=base_stats, champion_key="Irelia", role="top", off_meta=True
    )
    off_meta_pool = {it["item_id"] for it in filter_candidate_items(items, off_meta_profile, game_map="sr")}
    assert "3115" in off_meta_pool or "3146" in off_meta_pool


def test_cassiopeia_yasuo_yone_urgot_support_and_aram_mayhem_rules():
    items = _build_synthetic_item_pool()

    # 1. Cassiopeia: 0 boots, 6 legendaries
    cass_kit = _synthetic_kit("magic", "battlemage_roamage")
    cass_res = BuildOptimizerEngine.optimize_builds(
        champion_key="Cassiopeia",
        base_stats=cass_kit["base_stats"],
        base_abilities=cass_kit["base_abilities"],
        candidate_items=items,
        tags=["Mage"],
        role="mid",
        game_map="sr",
        off_meta=False,
    )
    for var in cass_res["variations"]:
        assert len(var["items"]) == 6
        assert all(not it["is_boot"] for it in var["items"])

    # 2. Yasuo & Yone: max 2 crit items (100% crit cap via Double Crit passive)
    for wind_champ in ("Yasuo", "Yone"):
        w_kit = _synthetic_kit("physical", "crit_marksman")
        w_res = BuildOptimizerEngine.optimize_builds(
            champion_key=wind_champ,
            base_stats=w_kit["base_stats"],
            base_abilities=w_kit["base_abilities"],
            candidate_items=items,
            tags=["Fighter", "Assassin"],
            role="mid",
            game_map="sr",
            off_meta=False,
        )
        for var in w_res["variations"]:
            crit_items = [it for it in var["items"] if (it.get("stats") or {}).get("crit_chance", 0) > 0]
            assert len(crit_items) <= 2, f"{wind_champ} exceeded 2 crit items: {[c['name'] for c in crit_items]}"

    # 3. Urgot: zero pure AS/crit marksman zeal items
    urgot_kit = _synthetic_kit("physical", "juggernaut")
    urgot_res = BuildOptimizerEngine.optimize_builds(
        champion_key="Urgot",
        base_stats=urgot_kit["base_stats"],
        base_abilities=urgot_kit["base_abilities"],
        candidate_items=items,
        tags=["Fighter", "Tank"],
        role="top",
        game_map="sr",
        off_meta=False,
    )
    for var in urgot_res["variations"]:
        ids = {it["item_id"] for it in var["items"]}
        assert not (ids & {"3085", "3094", "3046", "2512"})

    # 4. Supports stay in Enchanter / Tank Support lanes
    lulu_kit = _synthetic_kit("magic", "enchanter_support")
    lulu_res = BuildOptimizerEngine.optimize_builds(
        champion_key="Lulu",
        base_stats=lulu_kit["base_stats"],
        base_abilities=lulu_kit["base_abilities"],
        candidate_items=items,
        tags=["Support", "Mage"],
        role="support",
        game_map="sr",
    )
    assert any(it["item_id"] in {"6617", "3107", "6616", "3504", "6621", "2065"} for it in lulu_res["variations"][0]["items"])

    leona_kit = _synthetic_kit("magic", "engage_tank_support")
    leona_res = BuildOptimizerEngine.optimize_builds(
        champion_key="Leona",
        base_stats=leona_kit["base_stats"],
        base_abilities=leona_kit["base_abilities"],
        candidate_items=items,
        tags=["Tank", "Support"],
        role="support",
        game_map="sr",
    )
    assert any(it["item_id"] in {"3190", "3109", "3050", "2524"} for it in leona_res["variations"][0]["items"])

    # 5. ARAM & ARAM: Mayhem map locks + 5 Augments & runes_enabled=False
    zed_kit = _synthetic_kit("physical", "ad_assassin")
    for map_mode in ("aram", "aram_mayhem"):
        zed_res = BuildOptimizerEngine.optimize_builds(
            champion_key="Zed",
            base_stats=zed_kit["base_stats"],
            base_abilities=zed_kit["base_abilities"],
            candidate_items=items,
            tags=["Assassin"],
            role="mid",
            game_map=map_mode,
        )
        for var in zed_res["variations"]:
            ids = {it["item_id"] for it in var["items"]}
            assert not (ids & ARAM_DISABLED_ITEM_IDS), f"{map_mode} leaked disabled items: {ids & ARAM_DISABLED_ITEM_IDS}"
            if map_mode == "aram_mayhem":
                assert var["rune_page"] is None
                aug = var["mayhem_augments"]
                assert aug is not None
                assert aug["runes_disabled"] is True
                assert aug["exhaust_disabled"] is True
                assert [s["unlock_level"] for s in aug["slots"]] == [1, 3, 7, 11, 15]
                assert all(s["icon_url"] for s in aug["slots"])
            else:
                assert var["rune_page"] is not None
                assert var["mayhem_augments"] is None


def test_season_2026_item_passives_evaluate_cleanly():
    stat_vecs = StatAggregator.compute_level_vectors(
        base_stats={
            "base_hp": 620.0,
            "hp_growth": 100.0,
            "base_ad": 65.0,
            "ad_growth": 3.5,
            "base_armor": 34.0,
            "armor_growth": 4.2,
            "base_mr": 32.0,
            "mr_growth": 2.0,
            "base_attack_speed": 0.65,
            "attack_speed_growth": 2.5,
            "move_speed": 335.0,
        },
        items=[
            {"stats": {"ap": 80.0, "ad": 40.0}},
            {"stats": {"attack_speed": 0.30, "crit_chance": 0.25}},
        ],
    )
    n = len(stat_vecs["levels"])
    aa_net = np.full(n, 120.0, dtype=np.float64)
    base_burst = np.full(n, 600.0, dtype=np.float64)
    base_dps = np.full(n, 240.0, dtype=np.float64)

    items = [
        {"item_id": "3146", "name": "Hextech Gunblade"},
        {"item_id": "3095", "name": "Stormrazor"},
        {"item_id": "2510", "name": "Dusk and Dawn"},
        {"item_id": "2512", "name": "Fiendhunter Bolts"},
        {"item_id": "2520", "name": "Bastionbreaker"},
        {"item_id": "6610", "name": "Sundered Sky"},
        {"item_id": "6692", "name": "Eclipse"},
    ]
    bonus_burst, bonus_dps, ehp_ratio, meta = PassiveAndRuneEngine.evaluate_effects(
        stat_vecs=stat_vecs,
        aa_net=aa_net,
        base_burst=base_burst,
        base_dps=base_dps,
        items=items,
        target_profile_key="bruiser",
        keystone_key=None,
    )
    assert float(bonus_burst[-1]) > 0.0
    assert float(bonus_dps[-1]) > 0.0
    assert ehp_ratio > 0.0
    assert len(meta["item_passives"]) == 7
