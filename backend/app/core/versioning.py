import re
from typing import Optional

_VER_RE = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?$")


def to_display_version(internal_version: Optional[str]) -> Optional[str]:
    """
    Converts internal Riot API patch version into official player-facing display version.
    Starting with 2025 (Season 15 -> 25.x) and 2026+ (Season 16 -> 26.x), Riot displays
    year-based patch numbers (major + 10) while preserving the season major in DDragon APIs.
    Example: '16.23.1' -> '26.23', '15.4.1' -> '25.4', '14.23.1' -> '14.23'
    """
    if not internal_version:
        return None
    m = _VER_RE.match(internal_version.strip())
    if not m:
        return internal_version
    major = int(m.group(1))
    minor = int(m.group(2))
    if major >= 15:
        return f"{major + 10}.{minor}"
    return f"{major}.{minor}"


DDRAGON_CDN_BASE = "https://ddragon.leagueoflegends.com/cdn"
DDRAGON_IMG_BASE = "https://ddragon.leagueoflegends.com/cdn/img"
DEFAULT_ASSET_DDRAGON_VERSION = "16.23.1"

RUNE_TREE_ICON_PATHS: dict[str, str] = {
    "Domination": "perk-images/Styles/7200_Domination.png",
    "Inspiration": "perk-images/Styles/7203_Whimsy.png",
    "Precision": "perk-images/Styles/7201_Precision.png",
    "Resolve": "perk-images/Styles/7204_Resolve.png",
    "Sorcery": "perk-images/Styles/7202_Sorcery.png",
}

RUNE_ICON_PATHS_BY_KEY: dict[str, str] = {
    "Electrocute": "perk-images/Styles/Domination/Electrocute/Electrocute.png",
    "DarkHarvest": "perk-images/Styles/Domination/DarkHarvest/DarkHarvest.png",
    "HailOfBlades": "perk-images/Styles/Domination/HailOfBlades/HailOfBlades.png",
    "CheapShot": "perk-images/Styles/Domination/CheapShot/CheapShot.png",
    "TasteOfBlood": "perk-images/Styles/Domination/TasteOfBlood/GreenTerror_TasteOfBlood.png",
    "SuddenImpact": "perk-images/Styles/Domination/SuddenImpact/SuddenImpact.png",
    "SixthSense": "perk-images/Styles/Domination/SixthSense/SixthSense.png",
    "GrislyMementos": "perk-images/Styles/Domination/GrislyMementos/GrislyMementos.png",
    "DeepWard": "perk-images/Styles/Domination/DeepWard/DeepWard.png",
    "TreasureHunter": "perk-images/Styles/Domination/TreasureHunter/TreasureHunter.png",
    "RelentlessHunter": "perk-images/Styles/Domination/RelentlessHunter/RelentlessHunter.png",
    "UltimateHunter": "perk-images/Styles/Domination/UltimateHunter/UltimateHunter.png",
    "GlacialAugment": "perk-images/Styles/Inspiration/GlacialAugment/GlacialAugment.png",
    "UnsealedSpellbook": "perk-images/Styles/Inspiration/UnsealedSpellbook/UnsealedSpellbook.png",
    "FirstStrike": "perk-images/Styles/Inspiration/FirstStrike/FirstStrike.png",
    "HextechFlashtraption": "perk-images/Styles/Inspiration/HextechFlashtraption/HextechFlashtraption.png",
    "MagicalFootwear": "perk-images/Styles/Inspiration/MagicalFootwear/MagicalFootwear.png",
    "CashBack": "perk-images/Styles/Inspiration/CashBack/CashBack2.png",
    "PerfectTiming": "perk-images/Styles/Inspiration/PerfectTiming/AlchemistCabinet.png",
    "TimeWarpTonic": "perk-images/Styles/Inspiration/TimeWarpTonic/TimeWarpTonic.png",
    "BiscuitDelivery": "perk-images/Styles/Inspiration/BiscuitDelivery/BiscuitDelivery.png",
    "CosmicInsight": "perk-images/Styles/Inspiration/CosmicInsight/CosmicInsight.png",
    "ApproachVelocity": "perk-images/Styles/Resolve/ApproachVelocity/ApproachVelocity.png",
    "JackOfAllTrades": "perk-images/Styles/Inspiration/JackOfAllTrades/JackofAllTrades2.png",
    "PressTheAttack": "perk-images/Styles/Precision/PressTheAttack/PressTheAttack.png",
    "LethalTempo": "perk-images/Styles/Precision/LethalTempo/LethalTempoTemp.png",
    "FleetFootwork": "perk-images/Styles/Precision/FleetFootwork/FleetFootwork.png",
    "Conqueror": "perk-images/Styles/Precision/Conqueror/Conqueror.png",
    "AbsorbLife": "perk-images/Styles/Precision/AbsorbLife/AbsorbLife.png",
    "Triumph": "perk-images/Styles/Precision/Triumph.png",
    "PresenceOfMind": "perk-images/Styles/Precision/PresenceOfMind/PresenceOfMind.png",
    "LegendAlacrity": "perk-images/Styles/Precision/LegendAlacrity/LegendAlacrity.png",
    "LegendHaste": "perk-images/Styles/Precision/LegendHaste/LegendHaste.png",
    "LegendBloodline": "perk-images/Styles/Precision/LegendBloodline/LegendBloodline.png",
    "CoupDeGrace": "perk-images/Styles/Precision/CoupDeGrace/CoupDeGrace.png",
    "CutDown": "perk-images/Styles/Precision/CutDown/CutDown.png",
    "LastStand": "perk-images/Styles/Sorcery/LastStand/LastStand.png",
    "GraspOfTheUndying": "perk-images/Styles/Resolve/GraspOfTheUndying/GraspOfTheUndying.png",
    "Aftershock": "perk-images/Styles/Resolve/VeteranAftershock/VeteranAftershock.png",
    "Guardian": "perk-images/Styles/Resolve/Guardian/Guardian.png",
    "Demolish": "perk-images/Styles/Resolve/Demolish/Demolish.png",
    "FontOfLife": "perk-images/Styles/Resolve/FontOfLife/FontOfLife.png",
    "ShieldBash": "perk-images/Styles/Resolve/MirrorShell/MirrorShell.png",
    "Conditioning": "perk-images/Styles/Resolve/Conditioning/Conditioning.png",
    "SecondWind": "perk-images/Styles/Resolve/SecondWind/SecondWind.png",
    "BonePlating": "perk-images/Styles/Resolve/BonePlating/BonePlating.png",
    "Overgrowth": "perk-images/Styles/Resolve/Overgrowth/Overgrowth.png",
    "Revitalize": "perk-images/Styles/Resolve/Revitalize/Revitalize.png",
    "Unflinching": "perk-images/Styles/Sorcery/Unflinching/Unflinching.png",
    "SummonAery": "perk-images/Styles/Sorcery/SummonAery/SummonAery.png",
    "ArcaneComet": "perk-images/Styles/Sorcery/ArcaneComet/ArcaneComet.png",
    "PhaseRush": "perk-images/Styles/Sorcery/PhaseRush/StormraidersSurgeRuneIcon2.png",
    "DeathfireTouch": "perk-images/Styles/Sorcery/DeathfireTouch/DEATHFIRE_TOUCH_KEYSTONE.png",
    "NullifyingOrb": "perk-images/Styles/Sorcery/NullifyingOrb/Axiom_Arcanist.png",
    "ManaflowBand": "perk-images/Styles/Sorcery/ManaflowBand/ManaflowBand.png",
    "NimbusCloak": "perk-images/Styles/Sorcery/NimbusCloak/6361.png",
    "Transcendence": "perk-images/Styles/Sorcery/Transcendence/Transcendence.png",
    "Celerity": "perk-images/Styles/Sorcery/Celerity/CelerityTemp.png",
    "AbsoluteFocus": "perk-images/Styles/Sorcery/AbsoluteFocus/AbsoluteFocus.png",
    "Scorch": "perk-images/Styles/Sorcery/Scorch/Scorch.png",
    "Waterwalking": "perk-images/Styles/Sorcery/Waterwalking/Waterwalking.png",
    "GatheringStorm": "perk-images/Styles/Sorcery/GatheringStorm/GatheringStorm.png",
}

STAT_SHARD_ICON_PATHS: dict[str, str] = {
    "adaptive_force": "perk-images/StatMods/StatModsAdaptiveForceIcon.png",
    "attack_speed": "perk-images/StatMods/StatModsAttackSpeedIcon.png",
    "ability_haste": "perk-images/StatMods/StatModsCDRScalingIcon.png",
    "move_speed": "perk-images/StatMods/StatModsMovementSpeedIcon.png",
    "scaling_hp": "perk-images/StatMods/StatModsHealthScalingIcon.png",
    "flat_hp": "perk-images/StatMods/StatModsHealthPlusIcon.png",
    "tenacity": "perk-images/StatMods/StatModsTenacityIcon.png",
}


def build_item_icon_url(
    version: Optional[str],
    item_id: str,
    image_filename: Optional[str] = None,
) -> Optional[str]:
    """
    Builds a verified official Riot Data Dragon CDN icon URL for an item.
    Example: ('16.23.1', '3089', '3089.png') -> 'https://ddragon.leagueoflegends.com/cdn/16.23.1/img/item/3089.png'
    """
    clean_id = str(item_id or "").strip()
    if not clean_id or not version:
        return None
    filename = (image_filename or f"{clean_id}.png").strip()
    return f"{DDRAGON_CDN_BASE}/{version.strip()}/img/item/{filename}"


def build_champion_icon_url(
    version: Optional[str],
    champion_key: str,
) -> Optional[str]:
    """Builds a verified official Riot Data Dragon CDN square portrait URL for a champion."""
    clean_key = str(champion_key or "").strip()
    if not clean_key:
        return None
    resolved_ver = (version or DEFAULT_ASSET_DDRAGON_VERSION).strip()
    if not _VER_RE.match(resolved_ver):
        resolved_ver = DEFAULT_ASSET_DDRAGON_VERSION
    return f"{DDRAGON_CDN_BASE}/{resolved_ver}/img/champion/{clean_key}.png"


CENTERED_SPLASH_KEY_OVERRIDES: dict[str, str] = {
    "Fiddlesticks": "FiddleSticks",
}


def build_champion_splash_url(
    champion_key: str,
    skin_num: int = 0,
) -> Optional[str]:
    """Builds a verified official Riot Data Dragon centered splash art URL for a champion."""
    clean_key = str(champion_key or "").strip()
    if not clean_key:
        return None
    resolved_key = CENTERED_SPLASH_KEY_OVERRIDES.get(clean_key, clean_key)
    return f"{DDRAGON_IMG_BASE}/champion/centered/{resolved_key}_{skin_num}.jpg"


def build_rune_tree_icon_url(tree_key: Optional[str]) -> Optional[str]:
    """Builds a verified official Riot Data Dragon rune tree style icon URL."""
    rel = RUNE_TREE_ICON_PATHS.get(str(tree_key or "").strip())
    return f"{DDRAGON_IMG_BASE}/{rel}" if rel else None


def build_rune_icon_url(rune_key: Optional[str]) -> Optional[str]:
    """Builds a verified official Riot Data Dragon rune/keystone icon URL."""
    rel = RUNE_ICON_PATHS_BY_KEY.get(str(rune_key or "").strip())
    return f"{DDRAGON_IMG_BASE}/{rel}" if rel else None


def build_stat_shard_icon_url(shard_key: Optional[str]) -> Optional[str]:
    """Builds a verified official Riot Data Dragon stat shard icon URL."""
    rel = STAT_SHARD_ICON_PATHS.get(str(shard_key or "").strip())
    return f"{DDRAGON_IMG_BASE}/{rel}" if rel else None
