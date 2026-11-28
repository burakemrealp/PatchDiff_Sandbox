const DDRAGON_CDN_BASE = 'https://ddragon.leagueoflegends.com/cdn';
const DDRAGON_IMG_BASE = 'https://ddragon.leagueoflegends.com/cdn/img';
export const DEFAULT_DDRAGON_VERSION = '16.23.1';

export const RUNE_TREE_ICON_PATHS: Record<string, string> = {
  Domination: 'perk-images/Styles/7200_Domination.png',
  Inspiration: 'perk-images/Styles/7203_Whimsy.png',
  Precision: 'perk-images/Styles/7201_Precision.png',
  Resolve: 'perk-images/Styles/7204_Resolve.png',
  Sorcery: 'perk-images/Styles/7202_Sorcery.png',
};

export const RUNE_ICON_PATHS_BY_KEY: Record<string, string> = {
  Electrocute: 'perk-images/Styles/Domination/Electrocute/Electrocute.png',
  DarkHarvest: 'perk-images/Styles/Domination/DarkHarvest/DarkHarvest.png',
  HailOfBlades: 'perk-images/Styles/Domination/HailOfBlades/HailOfBlades.png',
  CheapShot: 'perk-images/Styles/Domination/CheapShot/CheapShot.png',
  TasteOfBlood: 'perk-images/Styles/Domination/TasteOfBlood/GreenTerror_TasteOfBlood.png',
  SuddenImpact: 'perk-images/Styles/Domination/SuddenImpact/SuddenImpact.png',
  SixthSense: 'perk-images/Styles/Domination/SixthSense/SixthSense.png',
  GrislyMementos: 'perk-images/Styles/Domination/GrislyMementos/GrislyMementos.png',
  DeepWard: 'perk-images/Styles/Domination/DeepWard/DeepWard.png',
  TreasureHunter: 'perk-images/Styles/Domination/TreasureHunter/TreasureHunter.png',
  RelentlessHunter: 'perk-images/Styles/Domination/RelentlessHunter/RelentlessHunter.png',
  UltimateHunter: 'perk-images/Styles/Domination/UltimateHunter/UltimateHunter.png',
  GlacialAugment: 'perk-images/Styles/Inspiration/GlacialAugment/GlacialAugment.png',
  UnsealedSpellbook: 'perk-images/Styles/Inspiration/UnsealedSpellbook/UnsealedSpellbook.png',
  FirstStrike: 'perk-images/Styles/Inspiration/FirstStrike/FirstStrike.png',
  HextechFlashtraption:
    'perk-images/Styles/Inspiration/HextechFlashtraption/HextechFlashtraption.png',
  MagicalFootwear: 'perk-images/Styles/Inspiration/MagicalFootwear/MagicalFootwear.png',
  CashBack: 'perk-images/Styles/Inspiration/CashBack/CashBack2.png',
  PerfectTiming: 'perk-images/Styles/Inspiration/PerfectTiming/AlchemistCabinet.png',
  TimeWarpTonic: 'perk-images/Styles/Inspiration/TimeWarpTonic/TimeWarpTonic.png',
  BiscuitDelivery: 'perk-images/Styles/Inspiration/BiscuitDelivery/BiscuitDelivery.png',
  CosmicInsight: 'perk-images/Styles/Inspiration/CosmicInsight/CosmicInsight.png',
  ApproachVelocity: 'perk-images/Styles/Resolve/ApproachVelocity/ApproachVelocity.png',
  JackOfAllTrades: 'perk-images/Styles/Inspiration/JackOfAllTrades/JackofAllTrades2.png',
  PressTheAttack: 'perk-images/Styles/Precision/PressTheAttack/PressTheAttack.png',
  LethalTempo: 'perk-images/Styles/Precision/LethalTempo/LethalTempoTemp.png',
  FleetFootwork: 'perk-images/Styles/Precision/FleetFootwork/FleetFootwork.png',
  Conqueror: 'perk-images/Styles/Precision/Conqueror/Conqueror.png',
  AbsorbLife: 'perk-images/Styles/Precision/AbsorbLife/AbsorbLife.png',
  Triumph: 'perk-images/Styles/Precision/Triumph.png',
  PresenceOfMind: 'perk-images/Styles/Precision/PresenceOfMind/PresenceOfMind.png',
  LegendAlacrity: 'perk-images/Styles/Precision/LegendAlacrity/LegendAlacrity.png',
  LegendHaste: 'perk-images/Styles/Precision/LegendHaste/LegendHaste.png',
  LegendBloodline: 'perk-images/Styles/Precision/LegendBloodline/LegendBloodline.png',
  CoupDeGrace: 'perk-images/Styles/Precision/CoupDeGrace/CoupDeGrace.png',
  CutDown: 'perk-images/Styles/Precision/CutDown/CutDown.png',
  LastStand: 'perk-images/Styles/Sorcery/LastStand/LastStand.png',
  GraspOfTheUndying: 'perk-images/Styles/Resolve/GraspOfTheUndying/GraspOfTheUndying.png',
  Aftershock: 'perk-images/Styles/Resolve/VeteranAftershock/VeteranAftershock.png',
  Guardian: 'perk-images/Styles/Resolve/Guardian/Guardian.png',
  Demolish: 'perk-images/Styles/Resolve/Demolish/Demolish.png',
  FontOfLife: 'perk-images/Styles/Resolve/FontOfLife/FontOfLife.png',
  ShieldBash: 'perk-images/Styles/Resolve/MirrorShell/MirrorShell.png',
  Conditioning: 'perk-images/Styles/Resolve/Conditioning/Conditioning.png',
  SecondWind: 'perk-images/Styles/Resolve/SecondWind/SecondWind.png',
  BonePlating: 'perk-images/Styles/Resolve/BonePlating/BonePlating.png',
  Overgrowth: 'perk-images/Styles/Resolve/Overgrowth/Overgrowth.png',
  Revitalize: 'perk-images/Styles/Resolve/Revitalize/Revitalize.png',
  Unflinching: 'perk-images/Styles/Sorcery/Unflinching/Unflinching.png',
  SummonAery: 'perk-images/Styles/Sorcery/SummonAery/SummonAery.png',
  ArcaneComet: 'perk-images/Styles/Sorcery/ArcaneComet/ArcaneComet.png',
  PhaseRush: 'perk-images/Styles/Sorcery/PhaseRush/StormraidersSurgeRuneIcon2.png',
  DeathfireTouch: 'perk-images/Styles/Sorcery/DeathfireTouch/DEATHFIRE_TOUCH_KEYSTONE.png',
  NullifyingOrb: 'perk-images/Styles/Sorcery/NullifyingOrb/Axiom_Arcanist.png',
  ManaflowBand: 'perk-images/Styles/Sorcery/ManaflowBand/ManaflowBand.png',
  NimbusCloak: 'perk-images/Styles/Sorcery/NimbusCloak/6361.png',
  Transcendence: 'perk-images/Styles/Sorcery/Transcendence/Transcendence.png',
  Celerity: 'perk-images/Styles/Sorcery/Celerity/CelerityTemp.png',
  AbsoluteFocus: 'perk-images/Styles/Sorcery/AbsoluteFocus/AbsoluteFocus.png',
  Scorch: 'perk-images/Styles/Sorcery/Scorch/Scorch.png',
  Waterwalking: 'perk-images/Styles/Sorcery/Waterwalking/Waterwalking.png',
  GatheringStorm: 'perk-images/Styles/Sorcery/GatheringStorm/GatheringStorm.png',
};

export const STAT_SHARD_ICON_PATHS: Record<string, string> = {
  adaptive_force: 'perk-images/StatMods/StatModsAdaptiveForceIcon.png',
  attack_speed: 'perk-images/StatMods/StatModsAttackSpeedIcon.png',
  ability_haste: 'perk-images/StatMods/StatModsCDRScalingIcon.png',
  move_speed: 'perk-images/StatMods/StatModsMovementSpeedIcon.png',
  scaling_hp: 'perk-images/StatMods/StatModsHealthScalingIcon.png',
  flat_hp: 'perk-images/StatMods/StatModsHealthPlusIcon.png',
  tenacity: 'perk-images/StatMods/StatModsTenacityIcon.png',
};

const VERSION_PATTERN = /^\d+\.\d+\.\d+$/;

function resolveDDragonVersion(version?: string | null): string {
  const cleaned = (version || '').trim();
  return VERSION_PATTERN.test(cleaned) ? cleaned : DEFAULT_DDRAGON_VERSION;
}

function formatRiotDescription(raw: string): string {
  return raw
    .replace(/<br\s*\/?>\s*<br\s*\/?>/gi, '\n\n')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<[^>]+>/g, '')
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&quot;/gi, '"')
    .replace(/[ \t]+/g, ' ')
    .replace(/\n[ \t]+/g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

export function resolveChampionIconUrl(
  championKey: string,
  ddragonVersion?: string | null,
  serverUrl?: string | null
): string {
  if (serverUrl) return serverUrl;
  const ver = resolveDDragonVersion(ddragonVersion);
  return `${DDRAGON_CDN_BASE}/${ver}/img/champion/${championKey.trim()}.png`;
}

const CENTERED_SPLASH_KEY_OVERRIDES: Record<string, string> = {
  Fiddlesticks: 'FiddleSticks',
};

export function resolveChampionCenteredSplashUrl(championKey: string): string {
  const clean = championKey.trim();
  if (!clean) return '';
  const resolvedKey = CENTERED_SPLASH_KEY_OVERRIDES[clean] || clean;
  return `${DDRAGON_IMG_BASE}/champion/centered/${resolvedKey}_0.jpg`;
}

export function resolveChampionSplashUrl(
  championKey: string,
  serverUrl?: string | null
): string {
  if (serverUrl) return serverUrl;
  return `${DDRAGON_IMG_BASE}/champion/splash/${championKey.trim()}_0.jpg`;
}

export function resolveRuneTreeIconUrl(
  treeKey?: string | null,
  serverUrl?: string | null
): string | null {
  if (serverUrl) return serverUrl;
  const rel = treeKey ? RUNE_TREE_ICON_PATHS[treeKey.trim()] : undefined;
  return rel ? `${DDRAGON_IMG_BASE}/${rel}` : null;
}

export function resolveRuneIconUrl(
  runeKey?: string | null,
  serverUrl?: string | null
): string | null {
  if (serverUrl) return serverUrl;
  const rel = runeKey ? RUNE_ICON_PATHS_BY_KEY[runeKey.trim()] : undefined;
  return rel ? `${DDRAGON_IMG_BASE}/${rel}` : null;
}

export function resolveStatShardIconUrl(
  shardKey?: string | null,
  serverUrl?: string | null
): string | null {
  if (serverUrl) return serverUrl;
  const rel = shardKey ? STAT_SHARD_ICON_PATHS[shardKey.trim()] : undefined;
  return rel ? `${DDRAGON_IMG_BASE}/${rel}` : null;
}

export interface ChampionSpellAsset {
  slot: 'P' | 'Q' | 'W' | 'E' | 'R';
  id: string;
  name: string;
  iconUrl: string;
  cooldownBurn?: string;
  costBurn?: string;
  costLabel?: string;
  rangeBurn?: string;
  description: string;
}

export interface ChampionKitAssets {
  championKey: string;
  portraitUrl: string;
  splashUrl: string;
  passive: ChampionSpellAsset;
  spells: ChampionSpellAsset[];
}

export interface ItemRecipeCatalogEntry {
  itemId: string;
  name: string;
  gold: number;
  iconUrl: string;
  fromIds: string[];
}

export interface ItemComponentDetail {
  itemId: string;
  name: string;
  gold: number;
  iconUrl: string;
}

const kitCache = new Map<string, Promise<ChampionKitAssets | null>>();
const itemCatalogCache = new Map<string, Promise<Record<string, ItemRecipeCatalogEntry>>>();

export function fetchChampionKitAssets(
  ddragonVersion: string | null | undefined,
  locale: string,
  championKey: string
): Promise<ChampionKitAssets | null> {
  const cleanKey = championKey.trim();
  if (!cleanKey) return Promise.resolve(null);
  const ver = resolveDDragonVersion(ddragonVersion);
  const loc = (locale || 'en_US').trim();
  const cacheKey = `${ver}:${loc}:${cleanKey}`;
  const existing = kitCache.get(cacheKey);
  if (existing) return existing;

  const loadForLocale = async (targetLoc: string): Promise<ChampionKitAssets | null> => {
    const res = await fetch(`${DDRAGON_CDN_BASE}/${ver}/data/${targetLoc}/champion/${cleanKey}.json`);
    if (!res.ok) return null;
    const json = await res.json();
    const champ = json?.data?.[cleanKey];
    if (!champ) return null;

    const resourceName = typeof champ.partype === 'string' ? champ.partype.trim() : '';
    const passiveImg = champ.passive?.image?.full || '';
    const passive: ChampionSpellAsset = {
      slot: 'P',
      id: 'passive',
      name: champ.passive?.name || 'Passive',
      iconUrl: passiveImg ? `${DDRAGON_CDN_BASE}/${ver}/img/passive/${passiveImg}` : '',
      description: formatRiotDescription(champ.passive?.description || ''),
    };

    const slots: ('Q' | 'W' | 'E' | 'R')[] = ['Q', 'W', 'E', 'R'];
    const rawSpells = Array.isArray(champ.spells) ? champ.spells.slice(0, 4) : [];
    const spells: ChampionSpellAsset[] = rawSpells.map(
      (
        sp: {
          id?: string;
          name?: string;
          cooldownBurn?: string;
          costBurn?: string;
          rangeBurn?: string;
          description?: string;
          image?: { full?: string };
        },
        idx: number
      ) => {
        const cleanCost = sp.costBurn && sp.costBurn !== '0' ? sp.costBurn : undefined;
        const cleanRange =
          sp.rangeBurn && sp.rangeBurn !== '0' && sp.rangeBurn.toLowerCase() !== 'self'
            ? sp.rangeBurn
            : undefined;
        return {
          slot: slots[idx] || 'Q',
          id: sp.id || `${cleanKey}_${slots[idx]}`,
          name: sp.name || slots[idx],
          iconUrl: sp.image?.full ? `${DDRAGON_CDN_BASE}/${ver}/img/spell/${sp.image.full}` : '',
          cooldownBurn: sp.cooldownBurn,
          costBurn: sp.costBurn,
          costLabel: cleanCost ? (resourceName ? `${cleanCost} ${resourceName}` : cleanCost) : undefined,
          rangeBurn: cleanRange,
          description: formatRiotDescription(sp.description || ''),
        };
      }
    );

    const portraitImg = champ.image?.full || `${cleanKey}.png`;
    return {
      championKey: cleanKey,
      portraitUrl: `${DDRAGON_CDN_BASE}/${ver}/img/champion/${portraitImg}`,
      splashUrl: resolveChampionCenteredSplashUrl(cleanKey),
      passive,
      spells,
    };
  };

  const promise = loadForLocale(loc)
    .then(async (data) => {
      if (data) return data;
      return loc !== 'en_US' ? await loadForLocale('en_US') : null;
    })
    .catch(() => null);

  kitCache.set(cacheKey, promise);
  return promise;
}

export function fetchItemRecipeCatalog(
  ddragonVersion: string | null | undefined,
  locale: string
): Promise<Record<string, ItemRecipeCatalogEntry>> {
  const ver = resolveDDragonVersion(ddragonVersion);
  const loc = (locale || 'en_US').trim();
  const cacheKey = `${ver}:${loc}`;
  const existing = itemCatalogCache.get(cacheKey);
  if (existing) return existing;

  const loadForLocale = async (targetLoc: string): Promise<Record<string, ItemRecipeCatalogEntry>> => {
    const res = await fetch(`${DDRAGON_CDN_BASE}/${ver}/data/${targetLoc}/item.json`);
    if (!res.ok) return {};
    const json = await res.json();
    const rawData = json?.data || {};
    const out: Record<string, ItemRecipeCatalogEntry> = {};
    for (const [id, raw] of Object.entries(rawData)) {
      const entry = raw as {
        name?: string;
        gold?: { total?: number };
        from?: string[];
        image?: { full?: string };
      };
      const iconFile = entry.image?.full || `${id}.png`;
      out[id] = {
        itemId: id,
        name: entry.name || id,
        gold: Number(entry.gold?.total ?? 0),
        iconUrl: `${DDRAGON_CDN_BASE}/${ver}/img/item/${iconFile}`,
        fromIds: Array.isArray(entry.from) ? entry.from.map(String) : [],
      };
    }
    return out;
  };

  const promise = loadForLocale(loc)
    .then(async (catalog) => {
      if (Object.keys(catalog).length > 0) return catalog;
      return loc !== 'en_US' ? await loadForLocale('en_US') : {};
    })
    .catch(() => ({}));

  itemCatalogCache.set(cacheKey, promise);
  return promise;
}

export function resolveItemComponents(
  catalog: Record<string, ItemRecipeCatalogEntry> | null | undefined,
  itemId: string
): ItemComponentDetail[] {
  if (!catalog || !itemId) return [];
  const parent = catalog[itemId];
  if (!parent || !parent.fromIds.length) return [];
  return parent.fromIds
    .map((cid) => catalog[cid])
    .filter((entry): entry is ItemRecipeCatalogEntry => Boolean(entry))
    .map((entry) => ({
      itemId: entry.itemId,
      name: entry.name,
      gold: entry.gold,
      iconUrl: entry.iconUrl,
    }));
}
