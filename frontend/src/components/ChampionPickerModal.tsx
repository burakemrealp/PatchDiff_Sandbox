import { useEffect, useMemo, useRef, useState } from 'react';
import { Search, X } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import type { AutoChampionDiffEntry, ChampionSummary } from '../types/api';
import { ChampionAvatar } from './GameAssets';

interface ChampionPickerModalProps {
  open: boolean;
  champions: ChampionSummary[];
  changedChampions: AutoChampionDiffEntry[];
  selectedChampionKey: string;
  ddragonVersion?: string | null;
  onSelect: (championKey: string) => void;
  onClose: () => void;
}

export function ChampionPickerModal({
  open,
  champions,
  changedChampions,
  selectedChampionKey,
  ddragonVersion,
  onSelect,
  onClose,
}: ChampionPickerModalProps) {
  const { t } = useLanguage();
  const [query, setQuery] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open) return;
    const timer = window.setTimeout(() => inputRef.current?.focus(), 20);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open, onClose]);

  const changedDirMap = useMemo(() => {
    const map: Record<string, 'BUFF' | 'NERF' | 'ADJUSTMENT'> = {};
    for (const c of changedChampions) {
      map[c.entity_key] = c.direction;
    }
    return map;
  }, [changedChampions]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = q
      ? champions.filter(
          (c) =>
            c.name.toLowerCase().includes(q) ||
            c.key.toLowerCase().includes(q) ||
            (c.title || '').toLowerCase().includes(q)
        )
      : champions;

    return [...list].sort((a, b) => {
      const aChanged = changedDirMap[a.key] ? 0 : 1;
      const bChanged = changedDirMap[b.key] ? 0 : 1;
      if (aChanged !== bChanged) return aChanged - bChanged;
      return a.name.localeCompare(b.name);
    });
  }, [champions, query, changedDirMap]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/65 backdrop-blur-sm p-3 sm:p-6 pt-12 sm:pt-16"
      role="dialog"
      aria-modal="true"
      aria-label={t.allChampionsBtn}
      onClick={onClose}
    >
      <div
        className="w-full max-w-3xl clean-card rounded-2xl overflow-hidden flex flex-col max-h-[80vh]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-4 py-3 border-b clean-divider flex items-center gap-3">
          <Search className="w-4 h-4 text-slate-400 shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.searchChampionPlaceholder}
            className="flex-1 bg-transparent text-sm text-slate-100 placeholder-slate-400 focus:outline-none"
          />
          <span className="hidden sm:inline text-[11px] font-mono text-slate-400">
            {filtered.length} / {champions.length}
          </span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="w-7 h-7 rounded-lg clean-soft inline-flex items-center justify-center text-slate-400 hover:text-slate-100 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-4 overflow-y-auto grid grid-cols-3 sm:grid-cols-5 md:grid-cols-6 gap-2.5">
          {filtered.map((c) => {
            const active = c.key === selectedChampionKey;
            const dir = changedDirMap[c.key];
            return (
              <button
                key={c.key}
                type="button"
                onClick={() => {
                  onSelect(c.key);
                  onClose();
                }}
                className={`group relative flex flex-col items-center gap-1.5 p-2 rounded-xl border text-center transition cursor-pointer ${
                  active
                    ? 'border-amber-500 bg-amber-500/10'
                    : 'clean-soft hover:border-amber-500/50'
                }`}
              >
                <div className="relative">
                  <ChampionAvatar
                    championKey={c.key}
                    name={c.name}
                    ddragonVersion={ddragonVersion}
                    iconUrl={c.icon_url}
                    size="lg"
                    shape="rounded"
                    active={active}
                  />
                  {dir && (
                    <span
                      className={`absolute -top-1 -end-1 w-2.5 h-2.5 rounded-full ring-2 ring-slate-900 ${
                        dir === 'BUFF'
                          ? 'bg-emerald-400'
                          : dir === 'NERF'
                            ? 'bg-rose-400'
                            : 'bg-amber-400'
                      }`}
                    />
                  )}
                </div>
                <span className="text-[11px] font-medium text-slate-200 truncate w-full">
                  {c.name}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
