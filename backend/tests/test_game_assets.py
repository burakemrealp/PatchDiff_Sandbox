from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.versioning import (
    RUNE_TREE_ICON_PATHS,
    STAT_SHARD_ICON_PATHS,
    build_champion_icon_url,
    build_champion_splash_url,
    build_rune_icon_url,
    build_rune_tree_icon_url,
    build_stat_shard_icon_url,
)
from app.engine.full_rune_page_engine import DEFAULT_SEASON16_RUNES, FullRunePageEngine
from app.main import app
from app.models.entities import Champion, PatchVersion


def test_all_default_runes_trees_and_shards_resolve_verified_urls():
    """Every catalog rune, tree style, and stat shard resolves to an official DDragon image URL."""
    for rune in DEFAULT_SEASON16_RUNES:
        url = build_rune_icon_url(rune["key"])
        assert url is not None, f"Missing icon URL for rune {rune['key']}"
        assert url.startswith("https://ddragon.leagueoflegends.com/cdn/img/perk-images/")
        assert url.endswith(".png")

    for tree_key in RUNE_TREE_ICON_PATHS:
        url = build_rune_tree_icon_url(tree_key)
        assert url is not None
        assert url.startswith("https://ddragon.leagueoflegends.com/cdn/img/perk-images/Styles/")

    for shard_key in STAT_SHARD_ICON_PATHS:
        url = build_stat_shard_icon_url(shard_key)
        assert url is not None
        assert url.startswith("https://ddragon.leagueoflegends.com/cdn/img/perk-images/StatMods/")


def test_champion_icon_and_splash_url_builders():
    """Champion portrait and splash URLs format correctly across versions and fallback defaults."""
    assert (
        build_champion_icon_url("16.23.1", "Ahri")
        == "https://ddragon.leagueoflegends.com/cdn/16.23.1/img/champion/Ahri.png"
    )
    assert (
        build_champion_icon_url(None, "Velkoz")
        == "https://ddragon.leagueoflegends.com/cdn/16.23.1/img/champion/Velkoz.png"
    )
    assert (
        build_champion_splash_url("MonkeyKing")
        == "https://ddragon.leagueoflegends.com/cdn/img/champion/centered/MonkeyKing_0.jpg"
    )
    assert (
        build_champion_splash_url("Fiddlesticks")
        == "https://ddragon.leagueoflegends.com/cdn/img/champion/centered/FiddleSticks_0.jpg"
    )


def test_full_rune_page_includes_official_icon_urls():
    """FullRunePageEngine attaches official Riot CDN icon URLs to trees, runes, and shards."""
    page = FullRunePageEngine.build_full_rune_page(
        keystone_key="Electrocute",
        items=[{"item_id": "3089", "name": "Rabadon", "gold_total": 3600, "stats": {"ap": 130}}],
        profile={"is_ap_user": True, "is_ad_user": False, "uses_mana": True, "tags": ["Mage"]},
        playstyle="burst",
        target_profile="squishy",
        role="mid",
        game_map="sr",
    )
    assert page["primary_tree"]["icon_url"].endswith("7200_Domination.png")
    assert page["primary_tree"]["keystone"]["icon_url"].endswith("Electrocute.png")
    assert all(r["icon_url"].endswith(".png") for r in page["primary_tree"]["runes"])
    assert page["secondary_tree"]["icon_url"].endswith(".png")
    assert all(r["icon_url"].endswith(".png") for r in page["secondary_tree"]["runes"])
    assert all(sh["icon_url"].endswith(".png") for sh in page["stat_shards"])


def test_champions_endpoint_includes_icon_and_splash_urls(monkeypatch):
    """GET /api/v1/champions attaches icon_url and centered splash_url without external DB."""
    monkeypatch.setattr(settings, "AUTO_SYNC_ENABLED", False)
    monkeypatch.setattr("app.main.get_ddragon_localization", lambda *_args, **_kwargs: {})

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)

    db = TestingSession()
    db.add_all(
        [
            PatchVersion(version="16.23.1", is_latest=True, sync_status="synced"),
            Champion(
                key="Ahri",
                name="Ahri",
                title="the Nine-Tailed Fox",
                patch_version="16.23.1",
                base_stats={"hp": 590},
                abilities={},
            ),
            Champion(
                key="Fiddlesticks",
                name="Fiddlesticks",
                title="the Ancient Fear",
                patch_version="16.23.1",
                base_stats={"hp": 650},
                abilities={},
            ),
        ]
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
    try:
        with TestClient(app) as client:
            resp = client.get("/api/v1/champions?lang=en_US")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        by_key = {row["key"]: row for row in data}
        assert (
            by_key["Ahri"]["icon_url"]
            == "https://ddragon.leagueoflegends.com/cdn/16.23.1/img/champion/Ahri.png"
        )
        assert (
            by_key["Ahri"]["splash_url"]
            == "https://ddragon.leagueoflegends.com/cdn/img/champion/centered/Ahri_0.jpg"
        )
        assert (
            by_key["Fiddlesticks"]["splash_url"]
            == "https://ddragon.leagueoflegends.com/cdn/img/champion/centered/FiddleSticks_0.jpg"
        )
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
