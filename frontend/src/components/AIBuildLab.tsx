import {
  Suspense,
  lazy,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type MouseEvent,
} from 'react';
import { createPortal } from 'react-dom';
import {
  ArrowRight,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Search,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  Swords,
  X,
} from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../i18n/LanguageContext';
import type {
  AutoChampionDiffEntry,
  ChampionSummary,
  FeedbackSummaryResponse,
  GameStateKey,
  MacroStrategyKey,
  MapKey,
  PvELabReport,
  RecommendBuildsResponse,
  RecommendedVariation,
  RoleKey,
  SimulateResponse,
  TeamDamageProfileKey,
  TeamFrontlineKey,
} from '../types/api';
import {
  fetchChampionKitAssets,
  fetchItemRecipeCatalog,
  resolveChampionCenteredSplashUrl,
  resolveChampionSplashUrl,
  resolveItemComponents,
  resolveRuneIconUrl,
  resolveRuneTreeIconUrl,
  resolveStatShardIconUrl,
  type ChampionKitAssets,
  type ChampionSpellAsset,
  type ItemRecipeCatalogEntry,
} from '../utils/riotAssets';
import { AramModifiersBar } from './AramModifiersBar';
import {
  ChampionAvatar,
  RoleIcon,
  RuneEmblem,
  SpellTile,
  type SpellHoverRect,
} from './GameAssets';
import { ItemIcon } from './ItemIcon';
import { PivotAndTrapsPanel } from './PivotAndTrapsPanel';
import { PvELabDrawer } from './PvELabDrawer';
import { VariationFeedbackBar } from './VariationFeedbackBar';

const PowerCurveTab = lazy(() =>
  import('./PowerCurveTab').then((m) => ({ default: m.PowerCurveTab }))
);

interface AIBuildLabProps {
  champions: ChampionSummary[];
  changedChampions: AutoChampionDiffEntry[];
  pinnedChampionKeys?: string[];
  ddragonVersion?: string | null;
  selectedChampionKey: string;
  onSelectChampion: (key: string) => void;
  onOpenChampionModal: () => void;
  selectedRole: RoleKey | '';
  onChangeRole: (role: RoleKey | '') => void;
  selectedMap: MapKey;
  onChangeMap: (map: MapKey) => void;
  targetProfile: 'squishy' | 'bruiser' | 'tank';
  onChangeTarget: (profile: 'squishy' | 'bruiser' | 'tank') => void;
  gameState: GameStateKey;
  onChangeGameState: (state: GameStateKey) => void;
  onSelectAndGenerateState: (state: GameStateKey) => void;
  offMeta?: boolean;
  onToggleOffMeta?: () => void;
  opponentChampKey?: string | null;
  onChangeOpponent?: (key: string | null) => void;
  teamDamageProfile?: TeamDamageProfileKey;
  onChangeTeamDamage?: (tdp: TeamDamageProfileKey) => void;
  teamFrontline?: TeamFrontlineKey;
  onChangeTeamFrontline?: (tfl: TeamFrontlineKey) => void;
  macroStrategy?: MacroStrategyKey;
  onChangeMacroStrategy?: (macro: MacroStrategyKey) => void;
  enemyThreats?: string[];
  onToggleEnemyThreat?: (threat: string) => void;
  isGenerating: boolean;
  response: RecommendBuildsResponse | null;
  simResponse: SimulateResponse | null;
  isSimulating: boolean;
  onSelectVariationForSim: (
    variation: RecommendedVariation,
    champKey: string,
    role: RoleKey,
    gameMap: MapKey
  ) => void;
}

type DetailTab = 'timeline' | 'curve' | 'pve' | 'trap';

function formatCompactItemStats(
  stats: Record<string, number>,
  labels: Record<string, string>
): string {
  const parts: string[] = [];
  for (const [k, v] of Object.entries(stats || {})) {
    if (k.startsWith('_') || !v) continue;
    const lbl = labels[k];
    if (!lbl) continue;
    const isPct =
      k.includes('percent') ||
      k === 'attack_speed' ||
      k === 'crit_chance' ||
      k === 'lifesteal';
    parts.push(`+${isPct ? `${Math.round(v * 100)}%` : Math.round(v)} ${lbl}`);
    if (parts.length >= 4) break;
  }
  return parts.join(' · ');
}

export function AIBuildLab({
  champions,
  changedChampions,
  pinnedChampionKeys = [],
  ddragonVersion,
  selectedChampionKey,
  onSelectChampion,
  onOpenChampionModal,
  selectedRole,
  onChangeRole,
  selectedMap,
  onChangeMap,
  targetProfile,
  onChangeTarget,
  gameState,
  onChangeGameState,
  onSelectAndGenerateState,
  offMeta = false,
  onToggleOffMeta,
  opponentChampKey = null,
  onChangeOpponent,
  teamDamageProfile = 'balanced',
  onChangeTeamDamage,
  teamFrontline = 'standard',
  onChangeTeamFrontline,
  macroStrategy = 'standard',
  onChangeMacroStrategy,
  enemyThreats = [],
  onToggleEnemyThreat,
  isGenerating,
  response,
  simResponse,
  isSimulating,
  onSelectVariationForSim,
}: AIBuildLabProps) {
  const { locale, t } = useLanguage();

  const [selectedVariationIdx, setSelectedVariationIdx] = useState(0);
  const [selectedItemIdx, setSelectedItemIdx] = useState(0);
  const [detailTab, setDetailTab] = useState<DetailTab>('timeline');
  const [lobbyDrawerOpen, setLobbyDrawerOpen] = useState(false);
  const [hoveredSpell, setHoveredSpell] = useState<{
    championKey: string;
    slot: 'P' | 'Q' | 'W' | 'E' | 'R';
    rect: SpellHoverRect;
  } | null>(null);
  const [failedCenteredSplash, setFailedCenteredSplash] = useState<string | null>(null);

  const [kitCache, setKitCache] = useState<{ key: string; kit: ChampionKitAssets | null } | null>(
    null
  );
  const [recipeCache, setRecipeCache] = useState<{
    key: string;
    catalog: Record<string, ItemRecipeCatalogEntry>;
  } | null>(null);
  const [feedbackData, setFeedbackData] = useState<{
    key: string;
    summary: FeedbackSummaryResponse;
  } | null>(null);

  const [pveReports, setPveReports] = useState<Record<string, PvELabReport>>({});
  const [pveErrors, setPveErrors] = useState<Record<string, string>>({});

  const kitCacheKey = `${ddragonVersion || 'latest'}:${locale}:${selectedChampionKey}`;
  const recipeCacheKey = `${ddragonVersion || 'latest'}:${locale}`;
  const kitAssets = kitCache?.key === kitCacheKey ? kitCache.kit : null;
  const recipeCatalog = recipeCache?.key === recipeCacheKey ? recipeCache.catalog : null;

  useEffect(() => {
    if (!selectedChampionKey) return;
    let cancelled = false;
    fetchChampionKitAssets(ddragonVersion, locale, selectedChampionKey).then((kit) => {
      if (!cancelled) {
        setKitCache({ key: kitCacheKey, kit });
      }
    });
    return () => {
      cancelled = true;
    };
  }, [ddragonVersion, locale, selectedChampionKey, kitCacheKey]);

  useEffect(() => {
    let cancelled = false;
    fetchItemRecipeCatalog(ddragonVersion, locale).then((catalog) => {
      if (!cancelled) {
        setRecipeCache({ key: recipeCacheKey, catalog });
      }
    });
    return () => {
      cancelled = true;
    };
  }, [ddragonVersion, locale, recipeCacheKey]);

  const report = response?.report ?? null;
  const variations = useMemo(() => report?.variations ?? [], [report]);
  const safeVarIdx =
    selectedVariationIdx < variations.length ? selectedVariationIdx : 0;
  const activeVariation = variations[safeVarIdx] ?? null;

  const activeItems = activeVariation?.items ?? [];
  const safeItemIdx = selectedItemIdx < activeItems.length ? selectedItemIdx : 0;
  const selectedItem = activeItems[safeItemIdx] ?? null;

  const activeChampionSummary = useMemo(
    () => champions.find((c) => c.key === selectedChampionKey) || null,
    [champions, selectedChampionKey]
  );

  const changedMatch = useMemo(
    () => changedChampions.find((c) => c.entity_key === selectedChampionKey) || null,
    [changedChampions, selectedChampionKey]
  );

  const stripChampions = useMemo(() => {
    const out: {
      key: string;
      name: string;
      iconUrl?: string | null;
      dir?: 'BUFF' | 'NERF' | 'ADJUSTMENT';
    }[] = [];
    const seen = new Set<string>();
    const changedDirByKey = new Map(
      changedChampions.map((c) => [c.entity_key, c.direction] as const)
    );

    // Keep all patched champions in fixed order (never move selected champion to index 0)
    for (const c of changedChampions) {
      if (seen.has(c.entity_key)) continue;
      out.push({
        key: c.entity_key,
        name: c.entity_name,
        iconUrl: c.icon_url,
        dir: c.direction,
      });
      seen.add(c.entity_key);
    }

    // Fill remaining initial slots up to 14 only when fewer than 14 champions changed
    for (const c of champions) {
      if (out.length >= 14) break;
      if (seen.has(c.key)) continue;
      out.push({
        key: c.key,
        name: c.name,
        iconUrl: c.icon_url,
        dir: changedDirByKey.get(c.key),
      });
      seen.add(c.key);
    }

    // Append modal or radar selections at the end so existing strip positions stay static
    for (const pinnedKey of pinnedChampionKeys) {
      if (seen.has(pinnedKey)) continue;
      const found = champions.find((c) => c.key === pinnedKey);
      if (found) {
        out.push({
          key: found.key,
          name: found.name,
          iconUrl: found.icon_url,
          dir: changedDirByKey.get(found.key),
        });
        seen.add(found.key);
      }
    }

    if (activeChampionSummary && !seen.has(activeChampionSummary.key)) {
      out.push({
        key: activeChampionSummary.key,
        name: activeChampionSummary.name,
        iconUrl: activeChampionSummary.icon_url,
        dir: changedMatch?.direction,
      });
      seen.add(activeChampionSummary.key);
    }

    return out;
  }, [changedChampions, champions, pinnedChampionKeys, activeChampionSummary, changedMatch]);

  const stripRef = useRef<HTMLDivElement | null>(null);
  const stripBtnRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const clickedInStripRef = useRef(false);
  const scrollVelocityRef = useRef(0);
  const scrollCarryRef = useRef(0);
  const rafIdRef = useRef<number | null>(null);
  const lastFrameTimeRef = useRef<number | null>(null);
  const [stripEdges, setStripEdges] = useState<{ left: boolean; right: boolean }>({
    left: false,
    right: false,
  });

  const updateStripEdges = useCallback(() => {
    const el = stripRef.current;
    if (!el || el.children.length === 0) {
      setStripEdges((prev) => (prev.left || prev.right ? { left: false, right: false } : prev));
      return;
    }
    const stripRect = el.getBoundingClientRect();
    const firstRect = el.firstElementChild?.getBoundingClientRect();
    const lastRect = el.lastElementChild?.getBoundingClientRect();
    if (!firstRect || !lastRect) return;
    const minLeft = Math.min(firstRect.left, lastRect.left);
    const maxRight = Math.max(firstRect.right, lastRect.right);
    const hasLeft = minLeft < stripRect.left - 2;
    const hasRight = maxRight > stripRect.right + 2;
    setStripEdges((prev) =>
      prev.left === hasLeft && prev.right === hasRight
        ? prev
        : { left: hasLeft, right: hasRight }
    );
  }, []);

  const stopStripAutoScroll = useCallback(() => {
    scrollVelocityRef.current = 0;
    scrollCarryRef.current = 0;
    lastFrameTimeRef.current = null;
    if (rafIdRef.current !== null) {
      cancelAnimationFrame(rafIdRef.current);
      rafIdRef.current = null;
    }
  }, []);

  const ensureStripAutoScroll = useCallback(() => {
    if (rafIdRef.current !== null) return;
    const step = (now: number) => {
      const el = stripRef.current;
      const velocity = scrollVelocityRef.current;
      if (!el || velocity === 0) {
        rafIdRef.current = null;
        lastFrameTimeRef.current = null;
        return;
      }
      const prevTime = lastFrameTimeRef.current ?? now;
      const dtSec = Math.min(0.05, Math.max(0, (now - prevTime) / 1000));
      lastFrameTimeRef.current = now;

      scrollCarryRef.current += velocity * (dtSec || 1 / 60);
      const wholePx = Math.trunc(scrollCarryRef.current);
      if (wholePx !== 0) {
        const before = el.scrollLeft;
        el.scrollLeft += wholePx;
        scrollCarryRef.current -= wholePx;
        updateStripEdges();
        if (el.scrollLeft === before) {
          scrollCarryRef.current = 0;
          rafIdRef.current = null;
          lastFrameTimeRef.current = null;
          return;
        }
      }
      rafIdRef.current = requestAnimationFrame(step);
    };
    rafIdRef.current = requestAnimationFrame(step);
  }, [updateStripEdges]);

  const handleStripMouseMove = useCallback(
    (e: MouseEvent<HTMLDivElement>) => {
      const el = stripRef.current;
      if (!el || el.scrollWidth <= el.clientWidth + 2) {
        stopStripAutoScroll();
        return;
      }
      const rect = el.getBoundingClientRect();
      const edgeZone = Math.min(96, rect.width * 0.22);
      const distLeft = e.clientX - rect.left;
      const distRight = rect.right - e.clientX;

      if (distRight >= 0 && distRight < edgeZone) {
        const ratio = (edgeZone - distRight) / edgeZone;
        scrollVelocityRef.current = 110 + 410 * Math.pow(ratio, 1.35);
        ensureStripAutoScroll();
      } else if (distLeft >= 0 && distLeft < edgeZone) {
        const ratio = (edgeZone - distLeft) / edgeZone;
        scrollVelocityRef.current = -(110 + 410 * Math.pow(ratio, 1.35));
        ensureStripAutoScroll();
      } else {
        stopStripAutoScroll();
      }
    },
    [ensureStripAutoScroll, stopStripAutoScroll]
  );

  useEffect(() => {
    const el = stripRef.current;
    if (!el) return;
    const rafCheck = requestAnimationFrame(() => updateStripEdges());
    const observer =
      typeof ResizeObserver !== 'undefined'
        ? new ResizeObserver(() => updateStripEdges())
        : null;
    observer?.observe(el);
    return () => {
      cancelAnimationFrame(rafCheck);
      observer?.disconnect();
    };
  }, [stripChampions.length, updateStripEdges]);

  useEffect(() => {
    return () => stopStripAutoScroll();
  }, [stopStripAutoScroll]);

  // Only scroll a newly picked champion into view when selected outside the strip (e.g. Ctrl+K modal)
  useEffect(() => {
    if (clickedInStripRef.current) {
      clickedInStripRef.current = false;
      return;
    }
    if (!selectedChampionKey) return;
    const btn = stripBtnRefs.current[selectedChampionKey];
    btn?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' });
  }, [selectedChampionKey]);

  const resolvedRole: RoleKey = report?.game_context?.role ?? 'mid';
  const resolvedMap: MapKey = report?.game_context?.game_map ?? selectedMap;
  const resolvedState: GameStateKey = report?.game_state ?? gameState;

  // Trigger curve simulation whenever active variation changes cleanly
  const activeVarSignature = activeVariation
    ? `${locale}:${report?.champion_key}:${report?.to_version}:${resolvedRole}:${resolvedMap}:${resolvedState}:${activeVariation.playstyle}:${activeVariation.rank}`
    : '';

  useEffect(() => {
    if (!activeVariation || !report) return;
    onSelectVariationForSim(activeVariation, report.champion_key, resolvedRole, resolvedMap);
    // Intentionally keyed to variation signature so selecting #1/#2/#3 triggers fresh curve math
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeVarSignature]);

  // Auto-load PvE Lab data when user switches to PvE tab
  const pveKey = activeVarSignature;
  const isPveLoading =
    detailTab === 'pve' &&
    Boolean(pveKey) &&
    !pveReports[pveKey] &&
    !pveErrors[pveKey];

  useEffect(() => {
    if (detailTab !== 'pve' || !activeVariation || !report || !pveKey) return;
    if (pveReports[pveKey] || pveErrors[pveKey]) return;

    let cancelled = false;
    api
      .runPveLab({
        champion_key: report.champion_key,
        item_ids: activeVariation.items.map((it) => it.item_id),
        keystone_key: activeVariation.rune_page ? activeVariation.keystone.key : null,
        role: resolvedRole,
        game_map: resolvedMap,
        game_state: resolvedState,
        to_version: report.to_version ?? null,
        lang: locale,
      })
      .then((res) => {
        if (!cancelled) {
          setPveReports((prev) => ({ ...prev, [pveKey]: res.report }));
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setPveErrors((prev) => ({
            ...prev,
            [pveKey]: err instanceof Error ? err.message : String(err),
          }));
        }
      });

    return () => {
      cancelled = true;
    };
  }, [detailTab, activeVariation, report, pveKey, pveReports, pveErrors, resolvedRole, resolvedMap, resolvedState, locale]);

  const reportChampKey = report?.champion_key;
  const reportToVersion = report?.to_version;
  const feedbackKey = reportChampKey ? `${reportChampKey}:${reportToVersion ?? ''}` : '';
  const feedbackSummary =
    feedbackKey && feedbackData?.key === feedbackKey ? feedbackData.summary : null;

  const refreshFeedbackSummary = useCallback(() => {
    if (!reportChampKey) return;
    const key = `${reportChampKey}:${reportToVersion ?? ''}`;
    api
      .getFeedbackSummary(reportChampKey, reportToVersion)
      .then((summary) => setFeedbackData({ key, summary }))
      .catch(() => setFeedbackData(null));
  }, [reportChampKey, reportToVersion]);

  useEffect(() => {
    if (!reportChampKey) return;
    let cancelled = false;
    const key = `${reportChampKey}:${reportToVersion ?? ''}`;
    api
      .getFeedbackSummary(reportChampKey, reportToVersion)
      .then((summary) => {
        if (!cancelled) setFeedbackData({ key, summary });
      })
      .catch(() => {
        if (!cancelled) setFeedbackData(null);
      });
    return () => {
      cancelled = true;
    };
  }, [reportChampKey, reportToVersion]);

  const allSpells: ChampionSpellAsset[] = useMemo(() => {
    if (kitAssets) {
      return [kitAssets.passive, ...kitAssets.spells];
    }
    return (['P', 'Q', 'W', 'E', 'R'] as const).map((slot) => ({
      slot,
      id: slot,
      name: slot,
      iconUrl: '',
      description: '',
    }));
  }, [kitAssets]);

  const abilityDirBySlot = useMemo(() => {
    const map: Record<string, 'BUFF' | 'NERF' | 'ADJUSTMENT'> = {};
    for (const ab of changedMatch?.diff.ability_deltas ?? []) {
      map[ab.slot] = ab.direction;
    }
    return map;
  }, [changedMatch]);

  const activeHoveredSpell =
    hoveredSpell?.championKey === selectedChampionKey ? hoveredSpell : null;

  const hoveredSpellAsset = useMemo(
    () =>
      activeHoveredSpell
        ? allSpells.find((s) => s.slot === activeHoveredSpell.slot) ?? null
        : null,
    [activeHoveredSpell, allSpells]
  );

  const hoveredAbilityDelta = useMemo(
    () =>
      activeHoveredSpell
        ? changedMatch?.diff.ability_deltas.find((d) => d.slot === activeHoveredSpell.slot) ?? null
        : null,
    [activeHoveredSpell, changedMatch]
  );

  useEffect(() => {
    if (!activeHoveredSpell) return;
    const clear = () => setHoveredSpell(null);
    const onDocPointerDown = (e: PointerEvent) => {
      if (!(e.target instanceof Element && e.target.closest('[data-spell-tile="true"]'))) {
        setHoveredSpell(null);
      }
    };
    window.addEventListener('scroll', clear, true);
    window.addEventListener('resize', clear);
    window.addEventListener('blur', clear);
    document.addEventListener('pointerdown', onDocPointerDown);
    return () => {
      window.removeEventListener('scroll', clear, true);
      window.removeEventListener('resize', clear);
      window.removeEventListener('blur', clear);
      document.removeEventListener('pointerdown', onDocPointerDown);
    };
  }, [activeHoveredSpell]);

  const damageSplit = useMemo(() => {
    const abilities = simResponse?.result?.abilities;
    if (abilities && Object.keys(abilities).length > 0) {
      let total = 0;
      let phys = 0;
      let magic = 0;
      for (const [slot, val] of Object.entries(abilities)) {
        const dmgList = val?.new_net_damage ?? [];
        const avg = dmgList.length ? dmgList[dmgList.length - 1] : 0;
        const deltaInfo = changedMatch?.diff.ability_deltas.find((d) => d.slot === slot);
        total += avg;
        if (deltaInfo?.damage_type === 'physical') phys += avg;
        else if (deltaInfo?.damage_type === 'magic') magic += avg;
        else {
          const isAd = activeVariation?.items.some((i) => (i.stats?.ad ?? 0) > 25);
          if (isAd) phys += avg;
          else magic += avg;
        }
      }
      if (total > 0) {
        const magicPct = Math.round((magic / total) * 100);
        const physPct = Math.round((phys / total) * 100);
        if (magicPct >= physPct) {
          return [
            { key: 'magic', label: `${t.dmgMagic} ${magicPct}%`, pct: magicPct, cls: 'bg-cyan-500' },
            { key: 'phys', label: `${t.dmgPhysical} ${physPct}%`, pct: physPct, cls: 'bg-amber-500' },
          ];
        }
        return [
          { key: 'phys', label: `${t.dmgPhysical} ${physPct}%`, pct: physPct, cls: 'bg-amber-500' },
          { key: 'magic', label: `${t.dmgMagic} ${magicPct}%`, pct: magicPct, cls: 'bg-cyan-500' },
        ];
      }
    }
    return null;
  }, [simResponse, changedMatch, activeVariation, t.dmgMagic, t.dmgPhysical]);

  const statLabelsMap: Record<string, string> = {
    ap: t.statAp,
    ad: t.statAd,
    hp: t.statHp,
    mana: t.statMana,
    armor: t.statArmor,
    mr: t.statMr,
    ability_haste: t.statAh,
    attack_speed: t.statAs,
    crit_chance: t.statCrit,
    lethality: t.statLethality,
    magic_pen_flat: t.statMpenFlat,
    magic_pen_percent: t.statMpenPct,
    armor_pen_percent: t.statApenPct,
    lifesteal: t.statLifesteal,
    move_speed: t.statMs,
  };

  const rolesList: { key: RoleKey | ''; label: string }[] = [
    { key: '', label: t.roleAuto },
    { key: 'top', label: t.roleTop },
    { key: 'jungle', label: t.roleJungle },
    { key: 'mid', label: t.roleMid },
    { key: 'adc', label: t.roleAdc },
    { key: 'support', label: t.roleSupport },
  ];

  const mapsList: { key: MapKey; label: string }[] = [
    { key: 'sr', label: t.mapSr },
    { key: 'aram', label: t.mapAram },
    { key: 'aram_mayhem', label: t.mapAramMayhem },
    { key: 'swiftplay', label: t.mapSwiftplay },
  ];

  const gameStatesList: { key: GameStateKey; label: string }[] = [
    { key: 'behind', label: t.stateBehind },
    { key: 'even', label: t.stateEven },
    { key: 'ahead', label: t.stateAhead },
  ];

  const targetsList: { key: 'squishy' | 'bruiser' | 'tank'; label: string }[] = [
    { key: 'squishy', label: t.targetSquishy },
    { key: 'bruiser', label: t.targetBruiser },
    { key: 'tank', label: t.targetTank },
  ];

  const centeredSplashUrl = resolveChampionCenteredSplashUrl(selectedChampionKey);
  const fallbackSplashUrl = resolveChampionSplashUrl(
    selectedChampionKey,
    report?.champion_splash_url
  );
  const splashUrl =
    failedCenteredSplash === centeredSplashUrl ? fallbackSplashUrl : centeredSplashUrl;
  const deltaBurstPct = activeVariation?.patch_shift?.lvl18_burst_delta_pct ?? null;
  const fromDisp = report?.from_display_version || report?.from_version;
  const toDisp = report?.to_display_version || report?.to_version;
  const playstyleLabel = (style: 'burst' | 'dps' | 'balanced') =>
    style === 'burst' ? t.playstyleBurst : style === 'dps' ? t.playstyleDps : t.playstyleBalanced;

  const selectedComponents = selectedItem
    ? resolveItemComponents(recipeCatalog, selectedItem.item_id)
    : [];

  return (
    <div className="space-y-6">
      {/* CALM CIRCULAR CHAMPION AVATAR STRIP */}
      <div className="flex items-center justify-between gap-3">
        <div className="relative min-w-0 flex-1">
          <div
            ref={stripRef}
            onMouseMove={handleStripMouseMove}
            onMouseLeave={stopStripAutoScroll}
            onScroll={updateStripEdges}
            onWheel={(e) => {
              const el = stripRef.current;
              if (!el || el.scrollWidth <= el.clientWidth + 2) return;
              if (Math.abs(e.deltaY) > Math.abs(e.deltaX) && e.deltaY !== 0) {
                el.scrollLeft += e.deltaY;
              }
            }}
            className="flex items-center gap-2.5 overflow-x-auto no-scrollbar py-1 pe-6"
          >
            {stripChampions.map((c) => {
              const active = c.key === selectedChampionKey;
              return (
                <button
                  key={c.key}
                  ref={(node) => {
                    stripBtnRefs.current[c.key] = node;
                  }}
                  type="button"
                  onClick={() => {
                    clickedInStripRef.current = true;
                    setSelectedVariationIdx(0);
                    setSelectedItemIdx(0);
                    onSelectChampion(c.key);
                  }}
                  className={`relative shrink-0 inline-flex items-center gap-2 ps-1 pe-3 py-1 rounded-full border transition cursor-pointer ${
                    active
                      ? 'clean-card border-amber-500/80 text-slate-100'
                      : 'border-transparent opacity-70 hover:opacity-100 text-slate-300'
                  }`}
                >
                  <div className="relative">
                    <ChampionAvatar
                      championKey={c.key}
                      name={c.name}
                      ddragonVersion={ddragonVersion}
                      iconUrl={c.iconUrl}
                      size="md"
                      shape="circle"
                      active={active}
                    />
                    {c.dir && (
                      <span
                        className={`absolute -bottom-0.5 -end-0.5 w-2.5 h-2.5 rounded-full ring-2 ring-slate-950 ${
                          c.dir === 'BUFF'
                            ? 'bg-emerald-400'
                            : c.dir === 'NERF'
                              ? 'bg-rose-400'
                              : 'bg-amber-400'
                        }`}
                      />
                    )}
                  </div>
                  <span className="text-xs font-semibold whitespace-nowrap">{c.name}</span>
                </button>
              );
            })}
          </div>

          {stripEdges.left && (
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-y-0 left-0 w-10 bg-gradient-to-r from-[var(--color-slate-950)] via-[var(--color-slate-950)]/75 to-transparent flex items-center justify-start ps-0.5"
            >
              <ChevronLeft className="w-3.5 h-3.5 text-slate-400/90" />
            </div>
          )}
          {stripEdges.right && (
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-y-0 right-0 w-12 bg-gradient-to-l from-[var(--color-slate-950)] via-[var(--color-slate-950)]/75 to-transparent flex items-center justify-end pe-1"
            >
              <ChevronRight className="w-3.5 h-3.5 text-slate-400/90" />
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={onOpenChampionModal}
          className="shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold clean-soft text-slate-200 hover:border-amber-500/60 transition cursor-pointer"
        >
          <Search className="w-3.5 h-3.5 text-amber-400" />
          <span className="hidden sm:inline">{t.allChampionsBtn}</span>
          <span className="font-mono text-[11px] text-slate-400">({champions.length})</span>
        </button>
      </div>

      {/* AIRY 2-SIDE CHAMPION HERO WITH CENTERED OFFICIAL RIOT SPLASH ART & P/Q/W/E/R */}
      <section className="clean-card rounded-2xl relative overflow-hidden">
        {selectedChampionKey && splashUrl && (
          <div
            aria-hidden="true"
            className="absolute inset-0 pointer-events-none select-none flex items-center justify-center overflow-hidden"
          >
            <div className="relative w-full sm:w-[560px] lg:w-[620px] h-full hero-splash-mask">
              <img
                src={splashUrl}
                alt=""
                onError={() => {
                  if (splashUrl === centeredSplashUrl) {
                    setFailedCenteredSplash(centeredSplashUrl);
                  }
                }}
                className="w-full h-full object-cover object-[50%_30%] hero-splash-img transition-opacity duration-300"
              />
            </div>
          </div>
        )}

        <div className="relative z-10 p-4 sm:p-6 lg:min-h-[156px] flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="flex flex-col sm:flex-row sm:items-center gap-4 min-w-0">
            <ChampionAvatar
              championKey={selectedChampionKey}
              name={report?.champion_name || activeChampionSummary?.name || selectedChampionKey}
              ddragonVersion={ddragonVersion}
              iconUrl={kitAssets?.portraitUrl || report?.champion_icon_url || activeChampionSummary?.icon_url}
              size="hero"
              shape="rounded"
            />

            <div className="space-y-2.5 min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-2xl font-bold tracking-tight text-white">
                  {report?.champion_name || activeChampionSummary?.name || selectedChampionKey}
                </h2>
                {activeChampionSummary?.title && (
                  <span className="text-xs sm:text-sm text-slate-400 truncate">
                    · {activeChampionSummary.title}
                  </span>
                )}
                {deltaBurstPct !== null && (
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold ${
                      deltaBurstPct >= 0
                        ? 'bg-emerald-500/15 text-emerald-400'
                        : 'bg-rose-500/15 text-rose-400'
                    }`}
                  >
                    {deltaBurstPct > 0 ? '+' : ''}
                    {deltaBurstPct}% · {toDisp || fromDisp}
                  </span>
                )}
                {feedbackSummary && feedbackSummary.total_count > 0 && (
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-mono bg-amber-500/15 text-amber-400">
                    ★ {feedbackSummary.avg_rating}/5
                  </span>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center gap-1.5">
                  {allSpells.map((sp) => (
                    <SpellTile
                      key={sp.slot}
                      slot={sp.slot}
                      name={sp.name}
                      iconUrl={sp.iconUrl}
                      direction={abilityDirBySlot[sp.slot] ?? null}
                      isHovered={activeHoveredSpell?.slot === sp.slot}
                      onHoverStart={(rect) =>
                        setHoveredSpell({ championKey: selectedChampionKey, slot: sp.slot, rect })
                      }
                      onHoverEnd={() =>
                        setHoveredSpell((prev) => (prev?.slot === sp.slot ? null : prev))
                      }
                      onTouchInspect={(rect) =>
                        setHoveredSpell((prev) =>
                          prev?.championKey === selectedChampionKey && prev?.slot === sp.slot
                            ? null
                            : { championKey: selectedChampionKey, slot: sp.slot, rect }
                        )
                      }
                    />
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* RIGHT FOREGROUND: Clean Map + Role + Game State + Off-Meta Controls */}
          <div className="flex flex-col sm:items-end gap-2 shrink-0 text-xs font-medium">
            <div className="inline-flex flex-wrap rounded-xl clean-soft p-1 gap-1 self-start sm:self-end">
              {mapsList.map((m) => (
                <button
                  key={m.key}
                  type="button"
                  onClick={() => onChangeMap(m.key)}
                  className={`px-2.5 py-1 rounded-lg transition cursor-pointer whitespace-nowrap ${
                    selectedMap === m.key
                      ? 'clean-card text-white font-semibold'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {m.key === 'aram_mayhem' ? m.label : m.label.split(' ')[0]}
                </button>
              ))}
            </div>

            {selectedMap !== 'aram' && selectedMap !== 'aram_mayhem' && (
              <div className="inline-flex flex-wrap rounded-xl clean-soft p-1 gap-0.5 self-start sm:self-end">
                {rolesList.map((r) => (
                  <button
                    key={r.key || 'auto'}
                    type="button"
                    title={r.label}
                    onClick={() => onChangeRole(r.key)}
                    className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg transition cursor-pointer ${
                      selectedRole === r.key
                        ? 'clean-card text-cyan-400 font-semibold'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    <RoleIcon role={r.key} className="w-3.5 h-3.5" />
                    <span className="hidden xl:inline text-[11px]">
                      {r.label.split(' ')[0]}
                    </span>
                  </button>
                ))}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-1.5 self-start sm:self-end">
              <div className="inline-flex rounded-xl clean-soft p-1 gap-1">
                {gameStatesList.map((gs) => (
                  <button
                    key={gs.key}
                    type="button"
                    onClick={() => onChangeGameState(gs.key)}
                    className={`px-3 py-1 rounded-lg transition cursor-pointer whitespace-nowrap ${
                      gameState === gs.key
                        ? 'bg-amber-500 text-slate-950 font-semibold'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {gs.label}
                  </button>
                ))}
              </div>

              {onToggleOffMeta && (
                <button
                  type="button"
                  onClick={onToggleOffMeta}
                  aria-pressed={offMeta}
                  className={`px-2.5 py-1.5 rounded-xl text-xs font-semibold border transition cursor-pointer whitespace-nowrap ${
                    offMeta
                      ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                      : 'clean-soft border-transparent text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {t.offMetaLabel}
                </button>
              )}
            </div>
          </div>
        </div>
      </section>

      <AramModifiersBar
        modifiers={report?.aram_modifiers ?? report?.game_context?.aram_modifiers}
        gameMap={resolvedMap}
      />

      {/* COMPACT MATCHUP & MULTI-PARAMETER LOBBY STRIP */}
      <section className="clean-card rounded-2xl p-3.5 sm:px-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5 min-w-0">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-300">
              <Swords className="w-3.5 h-3.5 text-amber-400 shrink-0" />
              <span>{t.vsOpponentLabel}:</span>
            </div>

            {onChangeOpponent && (
              <div className="inline-flex items-center gap-1.5">
                {opponentChampKey && (
                  <ChampionAvatar
                    championKey={opponentChampKey}
                    name={
                      champions.find((c) => c.key === opponentChampKey)?.name || opponentChampKey
                    }
                    ddragonVersion={ddragonVersion}
                    size="sm"
                    shape="circle"
                  />
                )}
                <select
                  aria-label={t.vsOpponentLabel}
                  value={opponentChampKey || ''}
                  onChange={(e) => onChangeOpponent(e.target.value || null)}
                  className="clean-soft rounded-lg px-2.5 py-1.5 text-xs text-slate-100 bg-slate-900/90 border border-slate-700/70 focus:outline-none focus:border-amber-500/70 cursor-pointer"
                >
                  <option value="">{t.selectOpponentPlaceholder}</option>
                  {champions
                    .filter((c) => c.key !== selectedChampionKey)
                    .map((c) => (
                      <option key={c.key} value={c.key}>
                        {c.name}
                      </option>
                    ))}
                </select>
                {opponentChampKey && (
                  <button
                    type="button"
                    title={t.clearOpponentLabel}
                    onClick={() => onChangeOpponent(null)}
                    className="p-1 rounded-md clean-soft text-slate-400 hover:text-white cursor-pointer"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            )}

            {report?.coach_blueprint?.matchup_analysis && (
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                  report.coach_blueprint.matchup_analysis.survival_verdict === 'LETHAL_RISK'
                    ? 'bg-rose-500/15 text-rose-300 border-rose-500/35'
                    : report.coach_blueprint.matchup_analysis.survival_verdict === 'CAUTION'
                      ? 'bg-amber-500/15 text-amber-300 border-amber-500/35'
                      : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35'
                }`}
              >
                <ShieldAlert className="w-3 h-3 shrink-0" />
                <span>
                  {report.coach_blueprint.matchup_analysis.survival_verdict_label ||
                    report.coach_blueprint.matchup_analysis.survival_verdict}
                </span>
                <span className="font-mono opacity-80">
                  ({t.levelShort}6: {Math.round(report.coach_blueprint.matchup_analysis.enemy_lvl6_combo)} /{' '}
                  {Math.round(report.coach_blueprint.matchup_analysis.my_lvl6_hp)} HP)
                </span>
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            {report?.game_context?.season_physics && (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full clean-soft text-[11px] font-mono text-cyan-300">
                <Sparkles className="w-3 h-3 text-cyan-400 shrink-0" />
                <span>
                  S{report.game_context.season_physics.display_season} ·{' '}
                  {Math.round(
                    report.game_context.season_physics.base_crit_damage_multiplier * 100
                  )}
                  % Crit · AS {report.game_context.season_physics.attack_speed_cap}
                </span>
              </span>
            )}

            <button
              type="button"
              onClick={() => setLobbyDrawerOpen((prev) => !prev)}
              aria-expanded={lobbyDrawerOpen}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition cursor-pointer ${
                lobbyDrawerOpen ||
                enemyThreats.length > 0 ||
                teamDamageProfile !== 'balanced' ||
                teamFrontline !== 'standard' ||
                macroStrategy !== 'standard'
                  ? 'border-amber-500/50 bg-amber-500/15 text-amber-300'
                  : 'clean-soft border-transparent text-slate-300 hover:text-white'
              }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span>{t.lobbyParamsBtn}</span>
              {report?.coach_blueprint?.active_parameters_count && (
                <span className="px-1.5 py-0.2 rounded-full bg-slate-900/80 font-mono text-[10px] text-amber-300">
                  {report.coach_blueprint.active_parameters_count} {t.paramsActiveSuffix}
                </span>
              )}
              <ChevronDown
                className={`w-3.5 h-3.5 transition-transform ${
                  lobbyDrawerOpen ? 'rotate-180' : ''
                }`}
              />
            </button>
          </div>
        </div>

        {lobbyDrawerOpen && (
          <div className="pt-3 border-t clean-divider space-y-2.5">
            {onToggleEnemyThreat && (
              <div className="flex flex-wrap items-center gap-1.5">
                {(
                  [
                    ['heavy_heal', t.threatHeavyHeal],
                    ['heavy_shield', t.threatHeavyShield],
                    ['crit_heavy', t.threatCritHeavy],
                    ['true_damage', t.threatTrueDamage],
                    ['knockup_cc', t.threatKnockupCc],
                    ['hard_stun_cc', t.threatHardStunCc],
                    ['burst_assassin', t.threatBurstAssassin],
                    ['poke_siege', t.threatPokeSiege],
                  ] as const
                ).map(([threatKey, label]) => {
                  const active = enemyThreats.includes(threatKey);
                  return (
                    <button
                      key={threatKey}
                      type="button"
                      onClick={() => onToggleEnemyThreat(threatKey)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition cursor-pointer ${
                        active
                          ? 'border-rose-400/60 bg-rose-500/15 text-rose-200'
                          : 'clean-soft border-transparent text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {label}
                    </button>
                  );
                })}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-1.5">
              {onChangeTeamDamage &&
                (
                  [
                    ['full_ad', t.teamFullAd],
                    ['full_ap', t.teamFullAp],
                  ] as const
                ).map(([val, label]) => {
                  const active = teamDamageProfile === val;
                  return (
                    <button
                      key={val}
                      type="button"
                      onClick={() => onChangeTeamDamage(active ? 'balanced' : val)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition cursor-pointer ${
                        active
                          ? 'border-cyan-400/60 bg-cyan-500/15 text-cyan-200'
                          : 'clean-soft border-transparent text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {label}
                    </button>
                  );
                })}

              {onChangeTeamFrontline &&
                (
                  [
                    ['none', t.teamNoFrontline],
                    ['strong_enchanter', t.teamEnchanter],
                  ] as const
                ).map(([val, label]) => {
                  const active = teamFrontline === val;
                  return (
                    <button
                      key={val}
                      type="button"
                      onClick={() => onChangeTeamFrontline(active ? 'standard' : val)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition cursor-pointer ${
                        active
                          ? 'border-cyan-400/60 bg-cyan-500/15 text-cyan-200'
                          : 'clean-soft border-transparent text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {label}
                    </button>
                  );
                })}

              {onChangeMacroStrategy &&
                (
                  [
                    ['splitpush', t.macroSplitpush],
                    ['teamfight', t.macroTeamfight],
                  ] as const
                ).map(([val, label]) => {
                  const active = macroStrategy === val;
                  return (
                    <button
                      key={val}
                      type="button"
                      onClick={() => onChangeMacroStrategy(active ? 'standard' : val)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition cursor-pointer ${
                        active
                          ? 'border-emerald-400/60 bg-emerald-500/15 text-emerald-200'
                          : 'clean-soft border-transparent text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {label}
                    </button>
                  );
                })}
            </div>
          </div>
        )}
      </section>

      {/* LOADING STATE WHEN SWITCHING CHAMPION / MAP / STATE */}
      {isGenerating && (
        <div className="clean-card rounded-2xl p-8 flex items-center justify-center gap-2.5 text-sm text-slate-300">
          <Loader2 className="w-4 h-4 animate-spin text-amber-400" />
          <span>{t.generatingBtn}</span>
        </div>
      )}

      {/* ONLY TWO HARMONIOUS PRIMARY CARDS ABOVE THE FOLD (7 + 5 COLS) */}
      {!isGenerating && report && activeVariation && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
            {/* LEFT CARD (7 Cols): RECOMMENDED ITEM BUILD */}
            <section className="lg:col-span-7 clean-card rounded-2xl p-5 sm:p-6 flex flex-col justify-between gap-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="space-y-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-bold text-white truncate">
                      {activeVariation.ai_review?.title || playstyleLabel(activeVariation.playstyle)}
                    </h3>
                    {report.game_context && (
                      <span className="text-xs text-slate-400">
                        · {report.game_context.role_label}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-1.5">
                    {variations.map((v, idx) => (
                      <button
                        key={`${v.playstyle}-${v.rank}`}
                        type="button"
                        onClick={() => {
                          setSelectedVariationIdx(idx);
                          setSelectedItemIdx(0);
                        }}
                        className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold transition cursor-pointer ${
                          idx === safeVarIdx
                            ? 'bg-amber-500 text-slate-950 font-bold'
                            : 'clean-soft text-slate-400 hover:text-slate-200'
                        }`}
                      >
                        #{v.rank} {playstyleLabel(v.playstyle).split(' ')[0]}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="text-end font-mono">
                  <div className="text-sm font-bold text-amber-400">
                    {activeVariation.total_gold.toLocaleString()}g
                  </div>
                  {activeVariation.ai_review && (
                    <div className="text-[11px] text-emerald-400 font-semibold">
                      {activeVariation.ai_review.practicality_score}/100
                    </div>
                  )}
                </div>
              </div>

              {/* 6-7 Official Item Progression Row (Mobile 3-col Grid -> Desktop Progression) */}
              <div className="py-1">
                <div className="grid grid-cols-3 sm:flex sm:items-start sm:justify-between gap-3 sm:gap-1.5">
                  {activeItems.map((it, idx) => {
                    const isSelected = idx === safeItemIdx;
                    return (
                      <div key={`${it.item_id}-${idx}`} className="flex items-center gap-1 sm:flex-1 min-w-0">
                        <button
                          type="button"
                          onClick={() => setSelectedItemIdx(idx)}
                          className="w-full flex flex-col items-center gap-1.5 text-center cursor-pointer group min-w-0"
                        >
                          <div
                            className={`transition-transform ${
                              isSelected ? '-translate-y-0.5' : 'group-hover:-translate-y-0.5'
                            }`}
                          >
                            <ItemIcon
                              iconUrl={it.icon_url}
                              name={it.name}
                              gold={it.gold_total}
                              stats={it.stats}
                              size="xl"
                              highlight={
                                isSelected ? 'selected' : it.is_boot ? 'boot' : 'default'
                              }
                            />
                          </div>
                          <span className="text-[11px] font-medium text-slate-200 leading-tight line-clamp-1 max-w-[82px]">
                            {it.name}
                          </span>
                          <span className="text-[10px] font-mono text-slate-400">
                            {it.gold_total}g
                          </span>
                        </button>
                        {idx < activeItems.length - 1 && (
                          <ChevronRight className="hidden sm:block w-3.5 h-3.5 text-slate-500 -mt-8 shrink-0" />
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              {report.lane_plan && (
                <div className="pt-2.5 border-t clean-divider flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="inline-flex items-center gap-2 min-w-0">
                    <span className="text-[11px] text-slate-400 shrink-0">{t.starterLabel}:</span>
                    <ItemIcon
                      iconUrl={report.lane_plan.starter_icon_url}
                      name={report.lane_plan.starter_name}
                      size="sm"
                    />
                    <span className="font-medium text-slate-200 truncate">
                      {report.lane_plan.starter_name}
                    </span>
                  </div>
                  <div className="inline-flex items-center gap-1.5 shrink-0">
                    <span className="text-[11px] text-slate-400">{t.skillOrderLabel}:</span>
                    <span className="font-mono font-bold text-amber-400 clean-soft px-2 py-0.5 rounded-md">
                      {report.lane_plan.skill_order}
                    </span>
                  </div>
                </div>
              )}

              {/* Calm 1-Line Item & Official Shop Recipe Caption */}
              {selectedItem && (
                <div className="pt-3 border-t clean-divider space-y-2.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <strong className="text-white">{selectedItem.name}</strong>
                      <span className="text-slate-400 ms-1.5">
                        · {formatCompactItemStats(selectedItem.stats, statLabelsMap) || `${selectedItem.gold_total}g`}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                      <span>{t.recipeLabel}:</span>
                      {selectedComponents.length > 0 ? (
                        selectedComponents.map((comp, cIdx) => (
                          <span
                            key={`${comp.itemId}-${cIdx}`}
                            className="inline-flex items-center gap-1 clean-soft rounded-md px-1.5 py-0.5 text-slate-200"
                          >
                            <ItemIcon
                              iconUrl={comp.iconUrl}
                              name={comp.name}
                              gold={comp.gold}
                              size="sm"
                            />
                            <span className="truncate max-w-24">{comp.name}</span>
                          </span>
                        ))
                      ) : (
                        <span className="font-mono">{t.baseItemLabel}</span>
                      )}
                    </div>
                  </div>

                  {selectedItem.coach_tip && (
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <div className="clean-soft rounded-xl p-2.5 space-y-1">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-amber-400">
                          {t.coachWhenToBuy}
                        </div>
                        <p className="text-[11px] text-slate-200 leading-snug">
                          {selectedItem.coach_tip.when_to_buy}
                        </p>
                      </div>
                      <div className="clean-soft rounded-xl p-2.5 space-y-1">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-cyan-400">
                          {t.coachHowToUse}
                        </div>
                        <p className="text-[11px] text-slate-200 leading-snug">
                          {selectedItem.coach_tip.how_to_use}
                        </p>
                      </div>
                      <div className="clean-soft rounded-xl p-2.5 space-y-1">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-rose-400">
                          {t.coachMistakeAvoid}
                        </div>
                        <p className="text-[11px] text-slate-200 leading-snug">
                          {selectedItem.coach_tip.mistake_to_avoid}
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* 3 Calm Headline Metrics */}
              <div className="grid grid-cols-3 gap-4 pt-4 border-t clean-divider">
                <div>
                  <div className="text-xs text-slate-400">
                    {t.metricBurstPrefix} ({t.levelShort}
                    {activeVariation.metrics.max_level ?? 18})
                  </div>
                  <div className="text-lg sm:text-xl font-bold font-mono tabular-nums text-white mt-0.5">
                    {(
                      activeVariation.metrics.lvl_max_burst ?? activeVariation.metrics.lvl18_burst
                    ).toLocaleString()}
                    <span
                      className={`text-xs font-semibold ms-1.5 ${
                        activeVariation.patch_shift.lvl18_burst_delta_pct >= 0
                          ? 'text-emerald-400'
                          : 'text-rose-400'
                      }`}
                    >
                      {activeVariation.patch_shift.lvl18_burst_delta_pct > 0 ? '+' : ''}
                      {activeVariation.patch_shift.lvl18_burst_delta_pct}%
                    </span>
                  </div>
                </div>

                <div>
                  <div className="text-xs text-slate-400">{t.metricDps}</div>
                  <div className="text-lg sm:text-xl font-bold font-mono tabular-nums text-white mt-0.5">
                    {(
                      activeVariation.metrics.lvl_max_dps ?? activeVariation.metrics.lvl18_dps
                    ).toLocaleString()}
                    <span className="text-xs text-slate-400 font-normal ms-1">
                      / {t.metricSecUnit}
                    </span>
                  </div>
                </div>

                <div>
                  <div className="text-xs text-slate-400">EHP ({t.levelShort}11)</div>
                  <div className="text-lg sm:text-xl font-bold font-mono tabular-nums text-white mt-0.5">
                    {activeVariation.metrics.phys_ehp_lvl11.toLocaleString()}
                  </div>
                </div>
              </div>
            </section>

            {/* RIGHT CARD (5 Cols): ACTIVE RUNE PAGE WITH OFFICIAL RIOT ICONS */}
            <section className="lg:col-span-5 clean-card rounded-2xl p-5 sm:p-6 flex flex-col justify-between gap-5">
              {activeVariation.rune_page ? (
                <>
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <h3 className="text-base font-bold text-white">{t.fullRunePageHeading}</h3>
                      <div className="flex items-center gap-2 text-xs text-slate-400 mt-1">
                        <span className="inline-flex items-center gap-1">
                          <RuneEmblem
                            name={activeVariation.rune_page.primary_tree.name}
                            iconUrl={resolveRuneTreeIconUrl(
                              activeVariation.rune_page.primary_tree.key,
                              activeVariation.rune_page.primary_tree.icon_url
                            )}
                            size="sm"
                          />
                          {activeVariation.rune_page.primary_tree.name}
                        </span>
                        <span>·</span>
                        <span className="inline-flex items-center gap-1">
                          <RuneEmblem
                            name={activeVariation.rune_page.secondary_tree.name}
                            iconUrl={resolveRuneTreeIconUrl(
                              activeVariation.rune_page.secondary_tree.key,
                              activeVariation.rune_page.secondary_tree.icon_url
                            )}
                            size="sm"
                          />
                          {activeVariation.rune_page.secondary_tree.name}
                        </span>
                      </div>
                    </div>
                    <span className="text-xs font-mono text-slate-400">9 {t.slotUnit}</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 items-start">
                    {/* Primary Tree Column */}
                    <div className="relative space-y-3.5 ps-1">
                      <div
                        aria-hidden="true"
                        className="absolute start-[24px] top-8 bottom-4 w-px bg-amber-500/30"
                      />
                      <div className="relative z-10 flex items-center gap-3">
                        <RuneEmblem
                          name={activeVariation.rune_page.primary_tree.keystone.name}
                          iconUrl={resolveRuneIconUrl(
                            activeVariation.rune_page.primary_tree.keystone.key,
                            activeVariation.rune_page.primary_tree.keystone.icon_url
                          )}
                          size="keystone"
                          accentClass="border-amber-500 bg-amber-500/15"
                        />
                        <div className="min-w-0">
                          <div className="text-xs font-bold text-amber-400 truncate">
                            {activeVariation.rune_page.primary_tree.keystone.name}
                          </div>
                          <div className="text-[11px] text-slate-400">
                            {activeVariation.rune_page.primary_tree.name}
                          </div>
                        </div>
                      </div>

                      {activeVariation.rune_page.primary_tree.runes.map((r) => (
                        <div key={r.key} className="relative z-10 flex items-center gap-3 ps-1.5">
                          <RuneEmblem
                            name={r.name}
                            iconUrl={resolveRuneIconUrl(r.key, r.icon_url)}
                            size="md"
                            accentClass="border-amber-500/45 bg-slate-900"
                          />
                          <span className="text-xs font-semibold text-slate-200 truncate">
                            {r.name}
                          </span>
                        </div>
                      ))}
                    </div>

                    {/* Secondary Tree + Stat Shards */}
                    <div className="space-y-4 sm:border-s clean-divider sm:ps-5">
                      <div className="space-y-2.5">
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                          {activeVariation.rune_page.secondary_tree.name}
                        </div>
                        {activeVariation.rune_page.secondary_tree.runes.map((r) => (
                          <div key={r.key} className="flex items-center gap-2.5">
                            <RuneEmblem
                              name={r.name}
                              iconUrl={resolveRuneIconUrl(r.key, r.icon_url)}
                              size="md"
                              accentClass="border-cyan-500/45 bg-cyan-500/10"
                            />
                            <span className="text-xs font-semibold text-slate-200 truncate">
                              {r.name}
                            </span>
                          </div>
                        ))}
                      </div>

                      <div className="pt-3 border-t clean-divider space-y-2">
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                          {t.statShardsHeading}
                        </div>
                        <div className="space-y-1.5">
                          {activeVariation.rune_page.stat_shards.map((sh) => (
                            <div
                              key={sh.slot}
                              className="flex items-center gap-2 clean-soft rounded-lg px-2 py-1 text-[11px]"
                            >
                              <RuneEmblem
                                name={sh.label}
                                iconUrl={resolveStatShardIconUrl(sh.key, sh.icon_url)}
                                size="shard"
                                accentClass="border-amber-500/40 bg-slate-950"
                              />
                              <span className="font-medium text-slate-200 truncate">
                                {sh.label}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                </>
              ) : activeVariation.mayhem_augments ? (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1 min-w-0">
                      <h3 className="text-base font-bold text-white">
                        {t.mayhemAugmentsHeading}
                      </h3>
                      <p className="text-xs text-slate-400 leading-relaxed">
                        {activeVariation.mayhem_augments.rules_note || t.mayhemNoRunesNotice}
                      </p>
                    </div>
                    <span className="shrink-0 text-[11px] font-mono text-amber-400 clean-soft px-2 py-0.5 rounded-md">
                      {t.levelShort} 1 · 3 · 7 · 11 · 15
                    </span>
                  </div>

                  <div className="space-y-2.5">
                    {activeVariation.mayhem_augments.slots.map((slot) => {
                      const rarityBadgeClass =
                        slot.rarity === 'Prismatic'
                          ? 'border-fuchsia-400/50 bg-fuchsia-500/15 text-fuchsia-300'
                          : slot.rarity === 'Gold'
                            ? 'border-amber-400/50 bg-amber-500/15 text-amber-300'
                            : 'border-slate-400/50 bg-slate-500/15 text-slate-200';
                      return (
                        <div
                          key={`${slot.augment_id}-${slot.unlock_level}`}
                          className="clean-soft rounded-xl p-2.5 flex items-start gap-3"
                        >
                          <div className="w-9 h-9 rounded-lg border border-slate-700/80 bg-slate-950 shrink-0 overflow-hidden flex items-center justify-center">
                            {slot.icon_url ? (
                              <img
                                src={slot.icon_url}
                                alt={slot.name}
                                loading="lazy"
                                className="w-full h-full object-contain"
                              />
                            ) : (
                              <span className="text-[10px] font-mono font-bold text-amber-400">
                                {t.levelShort}{slot.unlock_level}
                              </span>
                            )}
                          </div>
                          <div className="min-w-0 flex-1 space-y-0.5">
                            <div className="flex flex-wrap items-center justify-between gap-1.5">
                              <span className="text-xs font-bold text-white truncate">
                                {slot.name}
                              </span>
                              <div className="inline-flex items-center gap-1.5 shrink-0">
                                <span className="text-[10px] font-mono text-slate-400">
                                  {t.levelShort} {slot.unlock_level}
                                </span>
                                <span
                                  className={`px-1.5 py-0.5 rounded text-[10px] font-semibold border ${rarityBadgeClass}`}
                                >
                                  {slot.rarity}
                                </span>
                              </div>
                            </div>
                            <p className="text-[11px] text-slate-400 leading-snug">
                              {slot.reason}
                            </p>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <div className="text-xs text-slate-400">{activeVariation.keystone.label}</div>
              )}
            </section>
          </div>

          {/* BELOW THE FOLD: ONE CLEAN PROGRESSIVE-DISCLOSURE TABBED CARD */}
          <section className="clean-card rounded-2xl overflow-hidden">
            <div className="px-4 sm:px-6 py-3.5 border-b clean-divider flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-1 sm:gap-2 overflow-x-auto no-scrollbar text-xs sm:text-sm font-semibold">
                {(
                  [
                    ['timeline', t.tabTimeline],
                    ['curve', t.tabPowerCurve],
                    ['pve', t.pveWaveclearHeading],
                    ['trap', t.trapSectionTitle],
                  ] as const
                ).map(([tabKey, label]) => (
                  <button
                    key={tabKey}
                    type="button"
                    onClick={() => setDetailTab(tabKey)}
                    className={`px-3 py-1.5 rounded-lg transition cursor-pointer whitespace-nowrap ${
                      detailTab === tabKey
                        ? 'clean-soft text-white font-semibold'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="inline-flex rounded-lg clean-soft p-0.5 text-xs font-medium">
                {targetsList.map((tg) => (
                  <button
                    key={tg.key}
                    type="button"
                    onClick={() => onChangeTarget(tg.key)}
                    className={`px-2.5 py-1 rounded-md transition cursor-pointer ${
                      targetProfile === tg.key
                        ? 'clean-card text-white font-semibold'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {tg.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="p-4 sm:p-6">
              {detailTab === 'timeline' && report.coach_blueprint && (
                <div className="space-y-4">
                  {report.coach_blueprint.matchup_analysis && (
                    <div className="clean-soft rounded-xl p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                      <div className="space-y-0.5">
                        <div className="font-bold text-white">
                          {report.champion_name} vs {report.coach_blueprint.matchup_analysis.opponent_name}
                        </div>
                        <p className="text-slate-300 leading-relaxed">
                          {report.coach_blueprint.matchup_analysis.lane_rule}
                        </p>
                      </div>
                      <span className="font-mono text-[11px] text-amber-300 clean-card px-2.5 py-1 rounded-lg">
                        Lv6: {Math.round(report.coach_blueprint.matchup_analysis.enemy_lvl6_combo)} vs{' '}
                        {Math.round(report.coach_blueprint.matchup_analysis.my_lvl6_hp)} HP
                      </span>
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                    {report.coach_blueprint.phases.map((ph, pIdx) => (
                      <div key={ph.phase_key} className="clean-soft rounded-xl p-4 space-y-3">
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2 min-w-0">
                            <span className="w-5 h-5 rounded-full bg-amber-500 text-slate-950 font-mono text-[11px] font-bold inline-flex items-center justify-center shrink-0">
                              {pIdx + 1}
                            </span>
                            <h4 className="text-sm font-bold text-white truncate">{ph.title}</h4>
                          </div>
                          <span className="text-[11px] font-mono text-cyan-300 shrink-0">
                            {ph.time_window}
                          </span>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {ph.items.map((it, idx) => {
                            const isSitOn = ph.sit_on_component?.item_id === it.item_id;
                            return (
                              <div
                                key={`${ph.phase_key}-${it.item_id}-${idx}`}
                                className={`inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs border ${
                                  isSitOn
                                    ? 'border-amber-500/50 bg-amber-500/10 text-amber-200'
                                    : 'clean-card border-transparent text-slate-200'
                                }`}
                              >
                                <ItemIcon
                                  iconUrl={it.icon_url}
                                  name={it.name}
                                  gold={it.gold_total}
                                  size="sm"
                                />
                                <span className="font-medium truncate max-w-28">{it.name}</span>
                                <span className="font-mono text-[10px] text-slate-400">
                                  {it.gold_total}g
                                </span>
                                {isSitOn && (
                                  <span className="px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-bold">
                                    {t.sitOnBadge}
                                  </span>
                                )}
                              </div>
                            );
                          })}
                          {ph.highlight_rune && (
                            <div className="inline-flex items-center gap-1.5 clean-card rounded-lg px-2 py-1 text-xs text-emerald-300">
                              <RuneEmblem
                                name={ph.highlight_rune.name}
                                iconUrl={resolveRuneIconUrl(
                                  ph.highlight_rune.key,
                                  ph.highlight_rune.icon_url
                                )}
                                size="sm"
                              />
                              <span className="font-medium">{ph.highlight_rune.name}</span>
                            </div>
                          )}
                        </div>

                        <p className="text-xs text-slate-300 leading-relaxed">{ph.tactical_rule}</p>
                      </div>
                    ))}
                  </div>

                  {report.coach_blueprint.penetration_breakpoint && (
                    <div className="clean-soft rounded-xl px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
                      <span>{report.coach_blueprint.penetration_breakpoint.note}</span>
                      <span className="font-mono font-bold text-amber-400 shrink-0">
                        {report.coach_blueprint.penetration_breakpoint.stat} ≥{' '}
                        {Math.round(report.coach_blueprint.penetration_breakpoint.threshold)}
                      </span>
                    </div>
                  )}
                </div>
              )}

              {detailTab === 'curve' && (
                <div className="space-y-4">
                  <Suspense
                    fallback={
                      <div className="py-10 flex items-center justify-center gap-2 text-xs text-slate-400">
                        <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                        {t.loadingCharts}
                      </div>
                    }
                  >
                    <PowerCurveTab
                      simResponse={simResponse}
                      isLoading={isSimulating}
                      championKey={report.champion_key}
                    />
                  </Suspense>

                  {damageSplit && (
                    <div className="pt-3 border-t clean-divider flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                      <span className="font-medium text-slate-400 shrink-0">
                        {t.colBurst}
                      </span>
                      <div className="flex-1 h-2 rounded-full overflow-hidden flex clean-soft">
                        {damageSplit.map((seg) => (
                          <div
                            key={seg.key}
                            className={seg.cls}
                            style={{ width: `${seg.pct}%` }}
                          />
                        ))}
                      </div>
                      <div className="flex items-center gap-3 font-mono text-slate-300 shrink-0">
                        {damageSplit.map((seg) => (
                          <span key={seg.key}>{seg.label}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  <VariationFeedbackBar
                    key={`${report.champion_key}-${report.to_version}-${resolvedRole}-${resolvedMap}-${activeVariation.playstyle}`}
                    patchVersion={report.to_version}
                    championKey={report.champion_key}
                    role={resolvedRole}
                    gameMap={resolvedMap}
                    targetProfile={report.target_profile}
                    playstyle={activeVariation.playstyle}
                    items={activeVariation.items}
                    runePage={activeVariation.rune_page ?? null}
                    onSubmitted={refreshFeedbackSummary}
                  />
                </div>
              )}

              {detailTab === 'pve' && (
                <PvELabDrawer
                  report={pveReports[pveKey] ?? null}
                  isLoading={isPveLoading}
                  error={pveErrors[pveKey] ?? null}
                />
              )}

              {detailTab === 'trap' && (
                <PivotAndTrapsPanel
                  warnings={
                    report.winrate_trap_warnings ?? report.pivot_tree?.winrate_trap_warnings ?? []
                  }
                  pivotTree={report.pivot_tree}
                  activeGameState={resolvedState}
                  isGenerating={isGenerating}
                  onSelectAndGenerateState={onSelectAndGenerateState}
                />
              )}
            </div>
          </section>
        </>
      )}
      {activeHoveredSpell &&
        hoveredSpellAsset &&
        typeof document !== 'undefined' &&
        createPortal(
          (() => {
            const vw = typeof window !== 'undefined' ? window.innerWidth : 1280;
            const vh = typeof window !== 'undefined' ? window.innerHeight : 800;
            const tooltipWidth = Math.min(352, vw - 24);
            const tileCenter =
              activeHoveredSpell.rect.left + activeHoveredSpell.rect.width / 2;
            const left = Math.max(
              12,
              Math.min(vw - tooltipWidth - 12, tileCenter - tooltipWidth / 2)
            );
            const placeAbove =
              activeHoveredSpell.rect.bottom + 250 > vh && activeHoveredSpell.rect.top > 220;
            const arrowLeft = Math.max(
              16,
              Math.min(tooltipWidth - 24, tileCenter - left - 5)
            );
            const deltaDir = hoveredAbilityDelta?.direction;

            return (
              <div
                role="tooltip"
                className="pointer-events-none select-none fixed z-50 clean-card rounded-xl p-3.5 shadow-2xl border border-slate-700/90"
                style={{
                  width: tooltipWidth,
                  left,
                  ...(placeAbove
                    ? { bottom: vh - activeHoveredSpell.rect.top + 10 }
                    : { top: activeHoveredSpell.rect.bottom + 10 }),
                }}
              >
                <span
                  aria-hidden="true"
                  className={`absolute w-2.5 h-2.5 rotate-45 bg-[var(--color-slate-900)] border-slate-700/90 ${
                    placeAbove
                      ? '-bottom-[6px] border-r border-b'
                      : '-top-[6px] border-l border-t'
                  }`}
                  style={{ left: arrowLeft }}
                />

                <div className="relative z-10 space-y-2.5">
                  <div className="flex items-start justify-between gap-2.5">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="w-9 h-9 rounded-lg overflow-hidden border border-slate-700/80 bg-slate-950 shrink-0 flex items-center justify-center">
                        {hoveredSpellAsset.iconUrl ? (
                          <img
                            src={hoveredSpellAsset.iconUrl}
                            alt={hoveredSpellAsset.name}
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <span className="text-xs font-bold text-slate-300">
                            {hoveredSpellAsset.slot}
                          </span>
                        )}
                      </div>

                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5">
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold ${
                              hoveredSpellAsset.slot === 'P' || hoveredSpellAsset.slot === 'R'
                                ? 'bg-amber-500/20 text-amber-400'
                                : 'bg-cyan-500/20 text-cyan-400'
                            }`}
                          >
                            {hoveredSpellAsset.slot}
                          </span>
                          <span className="text-sm font-bold text-white truncate">
                            {hoveredSpellAsset.name}
                          </span>
                        </div>

                        {((hoveredSpellAsset.cooldownBurn &&
                          hoveredSpellAsset.cooldownBurn !== '0') ||
                          hoveredSpellAsset.costLabel) && (
                          <div className="flex flex-wrap items-center gap-2 mt-1 text-[11px] font-mono text-slate-400">
                            {hoveredSpellAsset.cooldownBurn &&
                              hoveredSpellAsset.cooldownBurn !== '0' && (
                                <span>
                                  {t.cooldownLabel} {hoveredSpellAsset.cooldownBurn}
                                  {t.metricSecUnit}
                                </span>
                              )}
                            {hoveredSpellAsset.costLabel && (
                              <span className="text-cyan-400">{hoveredSpellAsset.costLabel}</span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>

                    {deltaDir && (
                      <span
                        className={`shrink-0 px-2 py-0.5 rounded-md text-[10px] font-bold border ${
                          deltaDir === 'BUFF'
                            ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                            : deltaDir === 'NERF'
                              ? 'bg-rose-500/15 text-rose-400 border-rose-500/30'
                              : 'bg-amber-500/15 text-amber-400 border-amber-500/30'
                        }`}
                      >
                        {deltaDir === 'BUFF'
                          ? t.dirBuffDetail
                          : deltaDir === 'NERF'
                            ? t.dirNerfDetail
                            : t.dirAdjustmentDetail}
                      </span>
                    )}
                  </div>

                  {hoveredSpellAsset.description ? (
                    <p className="text-xs leading-relaxed text-slate-200 whitespace-pre-line max-h-60 overflow-hidden">
                      {hoveredSpellAsset.description}
                    </p>
                  ) : (
                    <div className="flex items-center gap-2 py-1 text-xs text-slate-400">
                      <Loader2 className="w-3.5 h-3.5 animate-spin text-amber-400" />
                      <span>{t.loadingCharts}</span>
                    </div>
                  )}

                  {hoveredAbilityDelta && (
                    <div className="border-t clean-divider pt-2.5 space-y-1 font-mono text-[11px]">
                      {hoveredAbilityDelta.old_base_damage &&
                        hoveredAbilityDelta.new_base_damage && (
                          <div className="flex flex-wrap items-center gap-1.5 text-slate-300">
                            <span className="font-sans text-slate-400">{t.baseDamageLabel}</span>
                            <span className="text-rose-400">
                              {hoveredAbilityDelta.old_base_damage.join('/')}
                            </span>
                            <ArrowRight className="w-3 h-3 text-slate-500" />
                            <span className="text-emerald-400 font-semibold">
                              {hoveredAbilityDelta.new_base_damage.join('/')}
                            </span>
                          </div>
                        )}

                      {hoveredAbilityDelta.old_cooldown && hoveredAbilityDelta.new_cooldown && (
                        <div className="flex flex-wrap items-center gap-1.5 text-slate-300">
                          <span className="font-sans text-slate-400">{t.cooldownLabel}</span>
                          <span className="text-rose-400">
                            {hoveredAbilityDelta.old_cooldown.join('/')}
                            {t.metricSecUnit}
                          </span>
                          <ArrowRight className="w-3 h-3 text-slate-500" />
                          <span className="text-emerald-400 font-semibold">
                            {hoveredAbilityDelta.new_cooldown.join('/')}
                            {t.metricSecUnit}
                          </span>
                        </div>
                      )}

                      {hoveredAbilityDelta.old_mana_cost && hoveredAbilityDelta.new_mana_cost && (
                        <div className="flex flex-wrap items-center gap-1.5 text-slate-300">
                          <span className="font-sans text-slate-400">{t.manaCostLabel}</span>
                          <span className="text-rose-400">
                            {hoveredAbilityDelta.old_mana_cost.join('/')}
                          </span>
                          <ArrowRight className="w-3 h-3 text-slate-500" />
                          <span className="text-emerald-400 font-semibold">
                            {hoveredAbilityDelta.new_mana_cost.join('/')}
                          </span>
                        </div>
                      )}

                      {hoveredAbilityDelta.scaling_changes.map((sc, idx) => (
                        <div
                          key={`${sc.scaling_stat}-${idx}`}
                          className="flex flex-wrap items-center gap-1.5 text-slate-300"
                        >
                          <span className="font-sans text-slate-400">
                            {t.scalingRatioLabel} ({sc.scaling_stat}):
                          </span>
                          <span className="text-rose-400">{sc.old_ratio}</span>
                          <ArrowRight className="w-3 h-3 text-slate-500" />
                          <span className="text-emerald-400 font-semibold">{sc.new_ratio}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })(),
          document.body
        )}
    </div>
  );
}
