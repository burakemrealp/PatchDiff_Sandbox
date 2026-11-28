import { Suspense, lazy, useCallback, useEffect, useRef, useState } from 'react';
import { Loader2, Search } from 'lucide-react';
import { api } from './services/api';
import { useLanguage } from './i18n/LanguageContext';
import type {
  AutoChampionDiffEntry,
  AutoItemDiffEntry,
  AutoRuneDiffEntry,
  ChampionPatchDiff,
  ChampionSummary,
  GameStateKey,
  ItemSummary,
  LatestPatchInfo,
  LatestPatchResponse,
  MapKey,
  PatchDiffsResponse,
  RecommendBuildsResponse,
  RecommendedVariation,
  RoleKey,
  SimulateResponse,
} from './types/api';
import { AIBuildLab } from './components/AIBuildLab';
import { BrandCrest } from './components/BrandCrest';
import { ChampionPickerModal } from './components/ChampionPickerModal';
import { DiffCardList } from './components/DiffCardList';
import { HeaderActions } from './components/HeaderActions';
import { LanguageSelector } from './components/LanguageSelector';
import { SimulationControls } from './components/SimulationControls';

const ZeroDayRadarPanel = lazy(() =>
  import('./components/ZeroDayRadarPanel').then((m) => ({ default: m.ZeroDayRadarPanel }))
);
const AutoPatchPanel = lazy(() =>
  import('./components/AutoPatchPanel').then((m) => ({ default: m.AutoPatchPanel }))
);
const PatchInputPanel = lazy(() =>
  import('./components/PatchInputPanel').then((m) => ({ default: m.PatchInputPanel }))
);
const SimulationCharts = lazy(() =>
  import('./components/SimulationCharts').then((m) => ({ default: m.SimulationCharts }))
);

type SourceMode = 'ai-lab' | 'zero-day' | 'auto' | 'manual';

interface AutoPatchBundle {
  latestRes: LatestPatchResponse;
  diffsRes: PatchDiffsResponse | null;
}

async function fetchLatestAutoPatchBundle(activeLocale: string): Promise<AutoPatchBundle> {
  const latestRes = await api.getLatestPatch();
  if (latestRes.synced && latestRes.patch) {
    const diffsRes = await api.getPatchDiffs(latestRes.patch.version, activeLocale);
    return { latestRes, diffsRes };
  }
  return { latestRes, diffsRes: null };
}

export default function App() {
  const { locale, t } = useLanguage();

  const [champions, setChampions] = useState<ChampionSummary[]>([]);
  const [items, setItems] = useState<ItemSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [sourceMode, setSourceMode] = useState<SourceMode>('ai-lab');
  const [champModalOpen, setChampModalOpen] = useState(false);

  const [latestPatch, setLatestPatch] = useState<LatestPatchInfo | null>(null);
  const [autoChampions, setAutoChampions] = useState<AutoChampionDiffEntry[]>([]);
  const [autoItems, setAutoItems] = useState<AutoItemDiffEntry[]>([]);
  const [autoRunes, setAutoRunes] = useState<AutoRuneDiffEntry[]>([]);
  const [isSyncing, setIsSyncing] = useState(false);

  const [labChampKey, setLabChampKey] = useState<string>('');
  const [pinnedChampKeys, setPinnedChampKeys] = useState<string[]>([]);
  const pinChampionToStrip = useCallback((key: string) => {
    if (!key) return;
    setPinnedChampKeys((prev) => (prev.includes(key) ? prev : [...prev, key]));
  }, []);
  const [selectedRole, setSelectedRole] = useState<RoleKey | ''>('');
  const [selectedMap, setSelectedMap] = useState<MapKey>('sr');
  const [gameState, setGameState] = useState<GameStateKey>('even');
  const [isGeneratingBuilds, setIsGeneratingBuilds] = useState(false);

  const [syncNoticeState, setSyncNoticeState] = useState<{ locale: string; text: string } | null>(
    null
  );
  const [recommendState, setRecommendState] = useState<{
    locale: string;
    data: RecommendBuildsResponse;
  } | null>(null);
  const [simState, setSimState] = useState<{ locale: string; data: SimulateResponse } | null>(null);

  const syncNotice = syncNoticeState?.locale === locale ? syncNoticeState.text : null;
  const recommendResponse = recommendState?.locale === locale ? recommendState.data : null;
  const simResponse = simState?.locale === locale ? simState.data : null;

  const [rawText, setRawText] = useState('');
  const [patchVersion, setPatchVersion] = useState('26.23');
  const [isParsing, setIsParsing] = useState(false);
  const [parsedChampions, setParsedChampions] = useState<ChampionPatchDiff[]>([]);
  const [sanityWarnings, setSanityWarnings] = useState<string[]>([]);
  const [parseMeta, setParseMeta] = useState<{ engine: string; latencyMs: number } | null>(null);
  const [activeFromVersion, setActiveFromVersion] = useState<string | null>(null);
  const [selectedChampKey, setSelectedChampKey] = useState<string>('');

  const [selectedItemIds, setSelectedItemIds] = useState<string[]>([]);
  const [selectedKeystoneKey, setSelectedKeystoneKey] = useState<string | null>(null);
  const [targetProfile, setTargetProfile] = useState<'squishy' | 'bruiser' | 'tank'>('squishy');
  const [isSimulating, setIsSimulating] = useState(false);

  const lastRecRequestKeyRef = useRef<string>('');
  const lastSimRequestKeyRef = useRef<string>('');

  const applyLatestAutoPatchBundle = useCallback((bundle: AutoPatchBundle) => {
    const { latestRes, diffsRes } = bundle;
    setLatestPatch(latestRes.patch);
    if (latestRes.synced && latestRes.patch && diffsRes) {
      const dispVer = latestRes.patch.display_version || latestRes.patch.version;
      setPatchVersion(dispVer);
      setAutoChampions(diffsRes.champions);
      setAutoItems(diffsRes.items);
      setAutoRunes(diffsRes.runes ?? []);
      setParsedChampions(diffsRes.champions.map((c) => c.diff));
      setActiveFromVersion(diffsRes.from_version);
      setSanityWarnings([]);
      const fromDisp = diffsRes.from_display_version || diffsRes.from_version || '?';
      const toDisp = diffsRes.to_display_version || diffsRes.to_version;
      setParseMeta({
        engine: `auto-diff (${fromDisp} -> ${toDisp})`,
        latencyMs: 0,
      });
      if (diffsRes.champions.length > 0) {
        setSelectedChampKey((prev) => prev || diffsRes.champions[0].entity_key);
        setLabChampKey((prev) => prev || diffsRes.champions[0].entity_key);
      }
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api.getChampions(locale),
      api.getItems(locale),
      fetchLatestAutoPatchBundle(locale),
    ])
      .then(([c, i, patchBundle]) => {
        if (cancelled) return;
        setChampions(c);
        setItems(i);
        applyLatestAutoPatchBundle(patchBundle);
        if (c.length > 0) {
          setLabChampKey((prev) => prev || c[0].key);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : String(err));
        }
      });

    return () => {
      cancelled = true;
    };
  }, [locale, applyLatestAutoPatchBundle]);

  // Global Ctrl+K / Cmd+K shortcut for champion search modal
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setChampModalOpen((prev) => !prev);
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, []);

  // Automatically generate studio recommendations when active selection changes
  useEffect(() => {
    if (sourceMode !== 'ai-lab' || !labChampKey) return;
    const toVer = latestPatch?.version ?? '';
    const recKey = `${locale}:${toVer}:${labChampKey}:${selectedRole || 'auto'}:${selectedMap}:${targetProfile}:${gameState}`;
    if (lastRecRequestKeyRef.current === recKey) return;

    lastRecRequestKeyRef.current = recKey;
    let cancelled = false;
    setError(null);
    setIsGeneratingBuilds(true);

    api
      .recommendBuilds({
        champion_key: labChampKey,
        target_profile: targetProfile,
        role: selectedRole || null,
        game_map: selectedMap,
        game_state: gameState,
        to_version: latestPatch?.version ?? null,
        use_ai: true,
        lang: locale,
      })
      .then((res) => {
        if (cancelled) return;
        setRecommendState({ locale, data: res });
      })
      .catch((err) => {
        if (cancelled) return;
        lastRecRequestKeyRef.current = '';
        setError(err instanceof Error ? err.message : t.aiBuildError);
      })
      .finally(() => {
        if (!cancelled) {
          setIsGeneratingBuilds(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [
    sourceMode,
    labChampKey,
    selectedRole,
    selectedMap,
    targetProfile,
    gameState,
    locale,
    latestPatch?.version,
    t.aiBuildError,
  ]);

  const handleSyncPatches = async (force = false) => {
    setError(null);
    setSyncNoticeState(null);
    setIsSyncing(true);
    try {
      const res = await api.syncPatches(force);
      const disp = latestPatch?.display_version || res.latest_version;
      if (res.status === 'up_to_date') {
        setSyncNoticeState({ locale, text: `${t.syncUpToDate} (${disp}).` });
      } else if (res.status === 'synced') {
        setSyncNoticeState({
          locale,
          text: `${t.syncSuccess} (${res.champions_changed ?? 0} ${t.championsUnit}, ${res.items_changed ?? 0} ${t.itemsUnit}).`,
        });
      } else if (res.message) {
        setSyncNoticeState({ locale, text: res.message });
      }
      const [updatedChamps, updatedItems, patchBundle] = await Promise.all([
        api.getChampions(locale),
        api.getItems(locale),
        fetchLatestAutoPatchBundle(locale),
      ]);
      setChampions(updatedChamps);
      setItems(updatedItems);
      applyLatestAutoPatchBundle(patchBundle);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.syncError);
    } finally {
      setIsSyncing(false);
    }
  };

  const handleSelectVariationForSim = useCallback(
    async (
      variation: RecommendedVariation,
      champKey: string,
      role: RoleKey,
      gameMap: MapKey
    ) => {
      const itemIds = variation.items.map((i) => i.item_id);
      const simSig = `${locale}:${champKey}:${role}:${gameMap}:${targetProfile}:${variation.playstyle}:${variation.keystone.key}:${itemIds.join(',')}`;
      if (lastSimRequestKeyRef.current === simSig) return;

      lastSimRequestKeyRef.current = simSig;
      setSelectedItemIds(itemIds);
      setSelectedKeystoneKey(variation.keystone.key);
      setIsSimulating(true);

      const matchingAuto = autoChampions.find((c) => c.entity_key === champKey);
      const prevPatchVersion = latestPatch?.previous_version ?? null;
      try {
        const res = await api.simulate({
          champion_key: champKey,
          item_ids: itemIds,
          target_profile: targetProfile,
          patch_diff: matchingAuto ? matchingAuto.diff : null,
          from_version: matchingAuto ? prevPatchVersion : null,
          keystone_key: variation.keystone.key,
          role,
          game_map: gameMap,
          lang: locale,
          raw_patch_text: `Studio Simulation (${variation.playstyle} / ${variation.keystone.key} / ${role} / ${gameMap})`,
        });
        setSimState({ locale, data: res });
      } catch (err) {
        lastSimRequestKeyRef.current = '';
        setError(err instanceof Error ? err.message : t.simError);
      } finally {
        setIsSimulating(false);
      }
    },
    [autoChampions, latestPatch, locale, targetProfile, t.simError]
  );

  const handleSwitchMode = (mode: SourceMode) => {
    setSourceMode(mode);
    setSimState(null);
    lastSimRequestKeyRef.current = '';
    setSelectedKeystoneKey(null);
    setError(null);
    if (mode === 'auto' && autoChampions.length > 0) {
      setParsedChampions(autoChampions.map((c) => c.diff));
      setActiveFromVersion(latestPatch?.previous_version ?? null);
      setSelectedChampKey(autoChampions[0].entity_key);
      setSanityWarnings([]);
      const fromDisp = latestPatch?.previous_display_version || latestPatch?.previous_version || '?';
      const toDisp = latestPatch?.display_version || latestPatch?.version || '?';
      setParseMeta({
        engine: `auto-diff (${fromDisp} -> ${toDisp})`,
        latencyMs: 0,
      });
    } else if (mode === 'manual') {
      setActiveFromVersion(null);
      setParsedChampions([]);
      setSelectedChampKey('');
      setParseMeta(null);
    }
  };

  const handleParse = async () => {
    setError(null);
    setIsParsing(true);
    setSimState(null);
    setParseMeta(null);
    setActiveFromVersion(null);
    try {
      const res = await api.parsePatch(rawText, patchVersion);
      setParsedChampions(res.payload.champions);
      setSanityWarnings(res.sanity_warnings);
      setParseMeta({ engine: res.engine_used, latencyMs: res.latency_ms });
      if (res.payload.champions.length > 0) {
        setSelectedChampKey(res.payload.champions[0].champion_key);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t.parseError);
    } finally {
      setIsParsing(false);
    }
  };

  const handleToggleItem = (itemId: string) => {
    setSelectedItemIds((prev) =>
      prev.includes(itemId) ? prev.filter((id) => id !== itemId) : [...prev, itemId]
    );
  };

  const handleSimulateManual = async () => {
    const activeDiff = parsedChampions.find((c) => c.champion_key === selectedChampKey) || null;
    if (!activeDiff) return;

    setError(null);
    setIsSimulating(true);
    try {
      const res = await api.simulate({
        champion_key: activeDiff.champion_key,
        item_ids: selectedItemIds,
        target_profile: targetProfile,
        patch_diff: activeDiff,
        from_version: activeFromVersion,
        keystone_key: selectedKeystoneKey,
        game_map: selectedMap,
        lang: locale,
        raw_patch_text:
          sourceMode === 'auto'
            ? `Auto Patch Diff ${activeFromVersion ?? ''} -> ${latestPatch?.version ?? ''}`
            : rawText,
      });
      setSimState({ locale, data: res });
    } catch (err) {
      setError(err instanceof Error ? err.message : t.simError);
    } finally {
      setIsSimulating(false);
    }
  };

  const headerPatchLabel = latestPatch?.display_version || latestPatch?.version;

  const navItems: { mode: SourceMode; label: string }[] = [
    { mode: 'ai-lab', label: t.navBuildTitle },
    { mode: 'zero-day', label: t.navRadarTitle },
    { mode: 'auto', label: t.navDiffTitle },
    { mode: 'manual', label: t.navSimTitle },
  ];

  return (
    <div className="min-h-screen hextech-canvas">
      {/* SINGLE CLEAN STICKY TOP NAVBAR */}
      <header className="sticky top-0 z-30 border-b clean-divider backdrop-blur-md bg-slate-950/90">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <div className="flex items-center gap-5 min-w-0">
            <div className="flex items-center gap-2.5 shrink-0">
              <BrandCrest className="w-7 h-7 shrink-0" />
              <h1 className="text-base font-bold tracking-tight text-white">PatchDiff</h1>
            </div>

            <nav aria-label="Primary Navigation" className="hidden md:flex items-center gap-1 text-sm font-medium">
              {navItems.map((item) => {
                const active = sourceMode === item.mode;
                return (
                  <button
                    key={item.mode}
                    type="button"
                    onClick={() => handleSwitchMode(item.mode)}
                    aria-current={active ? 'page' : undefined}
                    className={`px-3 py-1.5 rounded-lg transition cursor-pointer whitespace-nowrap ${
                      active
                        ? 'clean-soft text-white font-semibold'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {item.label}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setChampModalOpen(true)}
              className="hidden sm:inline-flex items-center justify-between gap-3 px-3 py-1.5 rounded-lg clean-soft text-xs text-slate-400 hover:border-amber-500/50 transition cursor-pointer w-44 lg:w-52"
            >
              <span className="inline-flex items-center gap-1.5 truncate">
                <Search className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">{t.searchChampionPlaceholder}</span>
              </span>
              <kbd className="font-mono text-[10px] opacity-75 shrink-0">Ctrl K</kbd>
            </button>

            {headerPatchLabel && (
              <span
                title={`Riot API: ${latestPatch?.version}`}
                className="px-2.5 py-1 rounded-lg clean-soft font-mono text-xs font-semibold text-amber-400 whitespace-nowrap"
              >
                LoL {headerPatchLabel}
              </span>
            )}

            <LanguageSelector />
            <HeaderActions />
          </div>
        </div>

        {/* Compact Mobile Navigation Strip */}
        <div className="md:hidden border-t clean-divider px-4 py-2 flex items-center gap-1.5 overflow-x-auto no-scrollbar text-xs font-medium">
          {navItems.map((item) => {
            const active = sourceMode === item.mode;
            return (
              <button
                key={`mob-${item.mode}`}
                type="button"
                onClick={() => handleSwitchMode(item.mode)}
                className={`shrink-0 px-3 py-1 rounded-lg transition cursor-pointer whitespace-nowrap ${
                  active ? 'clean-soft text-white font-semibold' : 'text-slate-400'
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-5 sm:py-6 space-y-6">
        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm">
            {error}
          </div>
        )}

        {sourceMode === 'ai-lab' && (
          <AIBuildLab
            champions={champions}
            changedChampions={autoChampions}
            pinnedChampionKeys={pinnedChampKeys}
            ddragonVersion={latestPatch?.version}
            selectedChampionKey={labChampKey}
            onSelectChampion={(key) => {
              setLabChampKey(key);
              setSimState(null);
            }}
            onOpenChampionModal={() => setChampModalOpen(true)}
            selectedRole={selectedRole}
            onChangeRole={(r) => setSelectedRole(r)}
            selectedMap={selectedMap}
            onChangeMap={(m) => {
              setSelectedMap(m);
              if (m === 'aram') {
                setSelectedRole('');
              }
            }}
            targetProfile={targetProfile}
            onChangeTarget={(p) => setTargetProfile(p)}
            gameState={gameState}
            onChangeGameState={(st) => setGameState(st)}
            onSelectAndGenerateState={(st) => setGameState(st)}
            isGenerating={isGeneratingBuilds}
            response={recommendResponse}
            simResponse={simResponse}
            isSimulating={isSimulating}
            onSelectVariationForSim={handleSelectVariationForSim}
          />
        )}

        {sourceMode === 'zero-day' && (
          <Suspense
            fallback={
              <div className="clean-card rounded-2xl p-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-amber-400" />
                {t.loadingCharts}
              </div>
            }
          >
            <ZeroDayRadarPanel
              latestVersion={latestPatch?.version ?? null}
              selectedMap={selectedMap}
              onChangeMap={(m) => {
                setSelectedMap(m);
                if (m === 'aram') {
                  setSelectedRole('');
                }
              }}
              targetProfile={targetProfile}
              onChangeTarget={setTargetProfile}
              onOpenChampionInAiLab={(champKey) => {
                pinChampionToStrip(champKey);
                setLabChampKey(champKey);
                setSimState(null);
                setSourceMode('ai-lab');
              }}
            />
          </Suspense>
        )}

        {sourceMode === 'auto' && (
          <Suspense
            fallback={
              <div className="clean-card rounded-2xl p-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                {t.loadingCharts}
              </div>
            }
          >
            <AutoPatchPanel
              latestPatch={latestPatch}
              changedChampions={autoChampions}
              changedItems={autoItems}
              changedRunes={autoRunes}
              selectedChampionKey={selectedChampKey}
              onSelectChampion={(key) => {
                setSelectedChampKey(key);
                setSimState(null);
              }}
              onSync={handleSyncPatches}
              isSyncing={isSyncing}
              syncNotice={syncNotice}
            />
          </Suspense>
        )}

        {sourceMode === 'manual' && (
          <Suspense
            fallback={
              <div className="clean-card rounded-2xl p-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                {t.loadingCharts}
              </div>
            }
          >
            <PatchInputPanel
              rawText={rawText}
              setRawText={setRawText}
              patchVersion={patchVersion}
              setPatchVersion={setPatchVersion}
              onParse={handleParse}
              isParsing={isParsing}
            />
          </Suspense>
        )}

        {(sourceMode === 'auto' || sourceMode === 'manual') && (
          <>
            <DiffCardList
              champions={parsedChampions}
              selectedChampionKey={selectedChampKey}
              onSelectChampion={(key) => {
                setSelectedChampKey(key);
                setSimState(null);
              }}
              warnings={sanityWarnings}
              engineUsed={parseMeta?.engine}
              latencyMs={parseMeta?.latencyMs}
            />

            {parsedChampions.length > 0 && (
              <SimulationControls
                items={items}
                selectedItemIds={selectedItemIds}
                onToggleItem={handleToggleItem}
                onClearItems={() => setSelectedItemIds([])}
                targetProfile={targetProfile}
                onChangeTarget={setTargetProfile}
                onSimulate={handleSimulateManual}
                isSimulating={isSimulating}
                disabled={!selectedChampKey}
              />
            )}

            {simResponse && (
              <Suspense
                fallback={
                  <div className="clean-card rounded-2xl p-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                    <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                    {t.loadingCharts}
                  </div>
                }
              >
                <SimulationCharts simResponse={simResponse} />
              </Suspense>
            )}
          </>
        )}

        <footer className="mt-8 pt-5 border-t clean-divider text-center space-y-1.5 text-[11px] leading-relaxed text-slate-500">
          <div className="font-mono text-slate-400">
            PatchDiff Sandbox <span className="text-amber-400 font-semibold">v2.0.1</span> · Open
            Source (MIT) ·{' '}
            <a
              href="https://github.com/burakemrealp/PatchDiff_Sandbox"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-cyan-400 underline-offset-4 hover:underline"
            >
              GitHub
            </a>
          </div>
          <p>
            PatchDiff Sandbox isn&apos;t endorsed by Riot Games and doesn&apos;t
            reflect the views or opinions of Riot Games or anyone officially
            involved in producing or managing Riot Games properties. Riot Games,
            and all associated properties are trademarks or registered trademarks
            of Riot Games, Inc.
          </p>
        </footer>
      </main>

      {champModalOpen && (
        <ChampionPickerModal
          open={champModalOpen}
          champions={champions}
          changedChampions={autoChampions}
          selectedChampionKey={sourceMode === 'auto' ? selectedChampKey : labChampKey}
          ddragonVersion={latestPatch?.version}
          onSelect={(key) => {
            if (sourceMode === 'auto') {
              setSelectedChampKey(key);
              setSimState(null);
            } else {
              pinChampionToStrip(key);
              setLabChampKey(key);
              setSimState(null);
              if (sourceMode !== 'ai-lab') {
                setSourceMode('ai-lab');
              }
            }
          }}
          onClose={() => setChampModalOpen(false)}
        />
      )}
    </div>
  );
}
