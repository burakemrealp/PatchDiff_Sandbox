import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.engine.build_optimizer import (
    BuildOptimizerEngine,
    filter_candidate_items,
    infer_champion_profile,
    select_optimal_boot,
)
from app.engine.champion_archetypes import build_lane_starter_plan
from app.engine.damage_calculator import DamageCalculator
from app.engine.full_rune_page_engine import FullRunePageEngine
from app.engine.game_rules import resolve_effective_rules
from app.engine.matchup_and_coach_engine import (
    compute_contextual_item_score_delta,
    normalize_match_context,
)
from app.engine.passive_and_rune_engine import PassiveAndRuneEngine
from app.engine.season_rules import (
    SeasonRulesEngine,
    apply_movement_speed_soft_caps,
    stack_tenacity_multiplicatively,
)
from app.engine.stat_aggregator import StatAggregator
from app.main import app
from app.models.entities import ChampionSnapshot, ItemSnapshot, PatchVersion
from app.seed_data import CHAMPION_SEED_DATA
from app.services.meta_shift_analyzer import MetaShiftAnalyzer
import numpy as np


def _make_item_pool():
    def _it(iid, name, gold, stats, tags=None, ug=None):
        return {
            "item_id": iid,
            "name": name,
            "gold_total": gold,
            "stats": stats,
            "tags": tags or [],
            "unique_groups": ug or [],
        }

    return [
        _it("6655", "Luden's Companion", 2850, {"ap": 100.0, "mana": 600.0, "ability_haste": 10.0}),
        _it("3089", "Rabadon's Deathcap", 3500, {"ap": 130.0, "ap_multiplier": 0.30}),
        _it("4645", "Shadowflame", 3200, {"ap": 110.0, "magic_pen_flat": 15.0}),
        _it("3135", "Void Staff", 3000, {"ap": 95.0, "magic_pen_percent": 0.40}, ug=["MagicPenPercent"]),
        _it("3157", "Zhonya's Hourglass", 3250, {"ap": 105.0, "armor": 50.0}),
        _it("3165", "Morellonomicon", 2850, {"ap": 75.0, "hp": 350.0, "ability_haste": 15.0}),
        _it("3078", "Trinity Force", 3333, {"ad": 36.0, "hp": 333.0, "attack_speed": 0.30, "ability_haste": 15.0}, ug=["Spellblade"]),
        _it("3071", "Black Cleaver", 3000, {"ad": 40.0, "hp": 400.0, "ability_haste": 20.0}, ug=["ArmorPen"]),
        _it("3181", "Hullbreaker", 3000, {"ad": 40.0, "hp": 500.0, "move_speed_percent": 0.04}),
        _it("3153", "Blade of the Ruined King", 3200, {"ad": 40.0, "attack_speed": 0.25, "lifesteal": 0.10}),
        _it("6692", "Eclipse", 2900, {"ad": 60.0, "ability_haste": 15.0}),
        _it("3053", "Sterak's Gage", 3200, {"hp": 400.0}, ug=["Lifeline"]),
        _it("3142", "Youmuu's Ghostblade", 2800, {"ad": 55.0, "lethality": 18.0, "move_speed": 20.0}),
        _it("6694", "Serylda's Grudge", 3000, {"ad": 45.0, "armor_pen_percent": 0.35, "ability_haste": 15.0}, ug=["ArmorPen"]),
        _it("3814", "Edge of Night", 3000, {"ad": 50.0, "lethality": 15.0, "hp": 250.0}),
        _it("3031", "Infinity Edge", 3500, {"ad": 70.0, "crit_chance": 0.25, "crit_damage_bonus": 0.30}),
        _it("3036", "Lord Dominik's Regards", 3100, {"ad": 35.0, "armor_pen_percent": 0.35, "crit_chance": 0.25}, ug=["ArmorPen"]),
        _it("3047", "Plated Steelcaps", 1200, {"armor": 25.0, "move_speed": 45.0}, tags=["Boots"], ug=["Boots"]),
        _it("3111", "Mercury's Treads", 1300, {"mr": 20.0, "tenacity": 0.30, "move_speed": 45.0}, tags=["Boots"], ug=["Boots"]),
        _it("3020", "Sorcerer's Shoes", 1100, {"magic_pen_flat": 12.0, "move_speed": 45.0}, tags=["Boots"], ug=["Boots"]),
        _it("3158", "Ionian Boots of Lucidity", 900, {"ability_haste": 10.0, "move_speed": 45.0}, tags=["Boots"], ug=["Boots"]),
        _it("3174", "Armored Advance", 1700, {"armor": 40.0, "move_speed": 50.0}, tags=["Boots"], ug=["Boots"]),
        _it("3175", "Spellslinger's Shoes", 1700, {"magic_pen_flat": 18.0, "move_speed": 50.0}, tags=["Boots"], ug=["Boots"]),
    ]


def test_season_rules_auto_adapt_across_14_15_16_and_future_17():
    s14 = SeasonRulesEngine.resolve_season_physics(patch_version="14.22.1")
    assert s14["season_number"] == 14
    assert s14["base_crit_damage_multiplier"] == 1.75
    assert s14["attack_speed_cap"] == 2.5
    assert s14["role_quests_available"] is False
    assert s14["tier3_boots_available"] is False

    s15 = SeasonRulesEngine.resolve_season_physics(patch_version="15.4.1")
    assert s15["season_number"] == 15
    assert s15["base_crit_damage_multiplier"] == 1.75
    assert s15["attack_speed_cap"] == 3.0
    assert s15["tier3_boots_available"] is True
    assert s15["role_quests_available"] is False

    s16 = SeasonRulesEngine.resolve_season_physics(patch_version="16.23.1")
    assert s16["season_number"] == 16
    assert s16["display_season"] == 26
    assert s16["base_crit_damage_multiplier"] == 2.00
    assert s16["attack_speed_cap"] == 3.0
    assert s16["role_quests_available"] is True

    # Simulate future Season 17 snapshot: CDragon crit multiplier override + no Tier-3 boots + _map_12=False item
    future_catalog = [
        {"item_id": str(9000 + i), "name": f"Item{i}", "gold_total": 3000, "stats": {"ad": 40.0, "_map_12": (i != 0)}, "tags": [], "unique_groups": []}
        for i in range(26)
    ]
    future_catalog.append(
        {"item_id": "3047", "name": "Plated Steelcaps", "gold_total": 1200, "stats": {"armor": 25.0}, "tags": ["Boots"], "unique_groups": ["Boots"]}
    )
    s17 = SeasonRulesEngine.resolve_season_physics(
        patch_version="17.1.1",
        items=future_catalog,
        base_stats={"crit_damage_multiplier": 1.85, "attack_speed_cap": 3.25},
    )
    assert s17["season_number"] == 17
    assert s17["base_crit_damage_multiplier"] == 1.85
    assert s17["attack_speed_cap"] == 3.25
    assert s17["tier3_boots_available"] is False
    assert "9000" in s17["aram_disabled_ids"]

    rules_s17_mid = resolve_effective_rules("mid", "sr", patch_version="17.1.1", items=future_catalog)
    assert rules_s17_mid["tier3_boots"] is False


def test_combat_physics_crit200_as_ratio_ms_soft_caps_tenacity_shred_and_melee_ranged():
    jinx = CHAMPION_SEED_DATA["Jinx"]
    vecs_s16 = StatAggregator.compute_level_vectors(
        {**jinx["base_stats"], "attack_speed_ratio": 0.625},
        [{"stats": {"crit_chance": 0.50, "attack_speed": 1.0, "move_speed": 45.0, "move_speed_percent": 0.35}}],
        patch_version="16.23.1",
    )
    assert vecs_s16["crit_damage_multiplier"][0] == pytest.approx(2.00)
    assert vecs_s16["expected_aa_crit_multiplier"][0] == pytest.approx(1.50)

    # Movement speed soft caps: 415 -> 100%, 415..490 -> 80%, >490 -> 50%
    assert apply_movement_speed_soft_caps(400.0) == 400.0
    assert apply_movement_speed_soft_caps(465.0) == 455.0
    assert apply_movement_speed_soft_caps(600.0) == 530.0
    assert float(vecs_s16["move_speed"][0]) < float(vecs_s16["raw_move_speed"][0])

    # Multiplicative Tenacity: 30% + 30% = 51% (not 60%)
    assert stack_tenacity_multiplicatively([0.30, 0.30]) == pytest.approx(0.51)

    # 4-Step Armor Shred -> % Armor Pen -> Flat Lethality
    eff = DamageCalculator.calculate_effective_resistance(
        target_resist=np.array([200.0]),
        percent_pen=np.array([0.35]),
        flat_pen=np.array([18.0]),
        percent_shred=np.array([0.30]),
    )
    # 200 * 0.70 = 140 -> 140 * 0.65 = 91 -> 91 - 18 = 73
    assert eff[0] == pytest.approx(73.0)

    # Melee vs Ranged item passive split on BotRK + Eclipse
    n = len(vecs_s16["levels"])
    aa = np.full(n, 100.0)
    burst = np.full(n, 500.0)
    dps = np.full(n, 200.0)
    passive_items = [{"item_id": "3153", "name": "BotRK"}, {"item_id": "6692", "name": "Eclipse"}]
    b_melee, d_melee, ehp_melee, _ = PassiveAndRuneEngine.evaluate_effects(
        vecs_s16, aa, burst, dps, passive_items, target_profile_key="tank", is_melee=True
    )
    b_ranged, d_ranged, ehp_ranged, _ = PassiveAndRuneEngine.evaluate_effects(
        vecs_s16, aa, burst, dps, passive_items, target_profile_key="tank", is_melee=False
    )
    assert float(b_melee[10]) > float(b_ranged[10])
    assert float(d_melee[10]) > float(d_ranged[10])
    assert ehp_melee > ehp_ranged


def test_knockup_vs_stun_energy_wall_full_ad_and_splitpush_adaptation():
    pool = _make_item_pool()
    zed = CHAMPION_SEED_DATA["Zed"]
    zed_profile = infer_champion_profile(zed["abilities"], tags=["Assassin"], partype="Energy", base_stats={**zed["base_stats"], "attack_range": 125.0}, champion_key="Zed")

    rules_top = resolve_effective_rules("top", "sr", patch_version="16.23.1")
    boot_knockup = select_optimal_boot(
        pool,
        zed_profile,
        "balanced",
        "bruiser",
        rules_top,
        match_context={"enemy_threats": ["knockup_cc"]},
    )
    boot_stun = select_optimal_boot(
        pool,
        zed_profile,
        "balanced",
        "bruiser",
        rules_top,
        match_context={"enemy_threats": ["hard_stun_cc"]},
    )
    assert boot_knockup["item_id"] != "3111"
    assert boot_stun["item_id"] == "3111"

    # Energy wall penalizes 70 AH vs 20 AH
    vecs_high_ah = StatAggregator.compute_level_vectors(zed["base_stats"], [{"stats": {"ability_haste": 70.0}}], patch_version="16.23.1")
    vecs_low_ah = StatAggregator.compute_level_vectors(zed["base_stats"], [{"stats": {"ability_haste": 20.0}}], patch_version="16.23.1")
    ctx_std = normalize_match_context({})
    assert compute_contextual_item_score_delta([], zed_profile, vecs_high_ah, 2000.0, rules_top, ctx_std) < compute_contextual_item_score_delta([], zed_profile, vecs_low_ah, 2000.0, rules_top, ctx_std)

    # Full AD team + Splitpush boosts Black Cleaver (3071) & Hullbreaker (3181)
    bruiser_items = [next(i for i in pool if i["item_id"] == "3071"), next(i for i in pool if i["item_id"] == "3181")]
    darius_profile = infer_champion_profile(zed["abilities"], tags=["Fighter"], partype="Mana", base_stats={**zed["base_stats"], "attack_range": 175.0}, champion_key="Darius")
    vecs_b = StatAggregator.compute_level_vectors(zed["base_stats"], bruiser_items, patch_version="16.23.1")
    ctx_macro = normalize_match_context({"team_damage_profile": "full_ad", "macro_strategy": "splitpush"})
    assert compute_contextual_item_score_delta(bruiser_items, darius_profile, vecs_b, 2400.0, rules_top, ctx_macro) > 800.0


def test_bilateral_matchup_poke_doran_shield_second_wind_and_sit_on_component():
    pool = _make_item_pool()
    ahri = CHAMPION_SEED_DATA["Ahri"]
    zed = CHAMPION_SEED_DATA["Zed"]

    # Melee fighter facing ranged poke -> Doran's Shield + Second Wind
    darius_profile = infer_champion_profile(
        zed["abilities"], tags=["Fighter"], partype="Mana", base_stats={**zed["base_stats"], "attack_range": 175.0}, champion_key="Darius"
    )
    ctx_poke = normalize_match_context({"enemy_threats": ["poke_siege", "heavy_heal"]})
    starter = build_lane_starter_plan("Darius", darius_profile, "top", "sr", "16.23.1", match_context=ctx_poke)
    assert starter["starter_item_id"] == "1054"

    rp = FullRunePageEngine.build_full_rune_page(
        "Conqueror",
        items=[],
        profile=darius_profile,
        playstyle="balanced",
        role="top",
        match_context=ctx_poke,
    )
    sec_keys = {r["key"] for r in rp["secondary_tree"]["runes"]}
    assert "SecondWind" in sec_keys

    # Bilateral report (Ahri vs Zed with heavy_heal) produces Lv6 survival analysis, sit_on_component, and coach_tip
    opp_zed = {
        "champion_key": "Zed",
        "name": "Zed",
        "tags": ["Assassin"],
        "partype": "Energy",
        "base_stats": {**zed["base_stats"], "attack_range": 125.0},
        "abilities": zed["abilities"],
    }
    report = MetaShiftAnalyzer.analyze_snapshots(
        champion_key="Ahri",
        champion_name="Ahri",
        from_version="16.22.1",
        to_version="16.23.1",
        old_base_stats={**ahri["base_stats"], "attack_range": 550.0},
        old_abilities=ahri["abilities"],
        new_base_stats={**ahri["base_stats"], "attack_range": 550.0},
        new_abilities=ahri["abilities"],
        old_items=pool,
        new_items=pool,
        tags=["Mage", "Assassin"],
        partype="Mana",
        target_profile_key="squishy",
        role="mid",
        game_map="sr",
        match_context={"opponent_champion_key": "Zed", "enemy_threats": ["heavy_heal"]},
        opponent_snapshot=opp_zed,
    )
    bp = report["coach_blueprint"]
    assert bp["matchup_analysis"]["opponent_key"] == "Zed"
    assert bp["matchup_analysis"]["survival_verdict"] in ("SAFE", "CAUTION", "LETHAL_RISK")
    recall_phase = next(p for p in bp["phases"] if p["phase_key"] == "first_recall")
    assert recall_phase["sit_on_component"]["item_id"] == "3916"  # Oblivion Orb 800g
    assert all("coach_tip" in it for it in report["variations"][0]["items"])


def test_recommend_builds_api_localizes_coach_blueprint_and_matchup(monkeypatch):
    monkeypatch.setattr(settings, "AUTO_SYNC_ENABLED", False)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "offline")

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    ahri = CHAMPION_SEED_DATA["Ahri"]
    zed = CHAMPION_SEED_DATA["Zed"]
    for ver, is_latest, prev in [("16.22.1", False, None), ("16.23.1", True, "16.22.1")]:
        db.add(PatchVersion(version=ver, previous_version=prev, is_latest=is_latest, sync_status="synced"))
        db.add(
            ChampionSnapshot(
                patch_version=ver,
                champion_key="Ahri",
                name="Ahri",
                tags=["Mage", "Assassin"],
                partype="Mana",
                base_stats={**ahri["base_stats"], "attack_range": 550.0},
                abilities=ahri["abilities"],
            )
        )
        db.add(
            ChampionSnapshot(
                patch_version=ver,
                champion_key="Zed",
                name="Zed",
                tags=["Assassin"],
                partype="Energy",
                base_stats={**zed["base_stats"], "attack_range": 125.0},
                abilities=zed["abilities"],
            )
        )
        for it in _make_item_pool():
            db.add(
                ItemSnapshot(
                    patch_version=ver,
                    item_id=it["item_id"],
                    name=it["name"],
                    gold_total=it["gold_total"],
                    is_completed=True,
                    stats=it["stats"],
                    tags=it["tags"],
                    unique_groups=it["unique_groups"],
                )
            )
    db.commit()
    db.close()

    def _override_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_db
    fake_cache = {}
    monkeypatch.setattr("app.api.routes.redis_client.get", lambda k: fake_cache.get(k))
    monkeypatch.setattr("app.api.routes.redis_client.setex", lambda k, ttl, v: fake_cache.__setitem__(k, v))
    monkeypatch.setattr(
        "app.services.locale_service.get_ddragon_localization",
        lambda ver, lang: {
            "champions": {"Ahri": {"name": f"Ahri-{lang}"}, "Zed": {"name": f"Zed-{lang}"}},
            "items": {"3916": f"OblivionOrb-{lang}", "3802": f"LostChapter-{lang}"},
            "trees": {},
            "runes": {},
            "rune_ids": {},
        },
    )

    try:
        with TestClient(app) as client:
            for loc, expected_phase in [
                ("tr_TR", "Koridor Başlangıcı"),
                ("en_US", "Lane Start"),
                ("ko_KR", "라인 시작"),
                ("ar_AE", "بداية المسار"),
            ]:
                resp = client.post(
                    "/api/v1/recommend-builds",
                    json={
                        "champion_key": "Ahri",
                        "target_profile": "squishy",
                        "role": "mid",
                        "game_map": "sr",
                        "opponent_champion_key": "Zed",
                        "enemy_threats": ["heavy_heal"],
                        "team_damage_profile": "full_ap",
                        "macro_strategy": "teamfight",
                        "use_ai": False,
                        "lang": loc,
                    },
                )
                assert resp.status_code == 200
                rep = resp.json()["report"]
                assert rep["game_context"]["season_physics"]["base_crit_damage_multiplier"] == 2.00
                bp = rep["coach_blueprint"]
                assert bp["phases"][0]["title"].startswith(expected_phase)
                assert bp["matchup_analysis"]["opponent_key"] == "Zed"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
