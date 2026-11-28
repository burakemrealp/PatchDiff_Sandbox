import { CheckCircle2, Clock, Crosshair, Loader2, Skull, Swords, XCircle } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import type { PvELabReport } from '../types/api';

interface PvELabDrawerProps {
  report: PvELabReport | null;
  isLoading: boolean;
  error: string | null;
}

export function PvELabDrawer({ report, isLoading, error }: PvELabDrawerProps) {
  const { t } = useLanguage();

  if (isLoading) {
    return (
      <div className="py-8 flex items-center justify-center gap-2 text-xs text-cyan-400">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>{t.pveLabLoadingMsg}</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 p-3 text-xs text-rose-300">
        {error}
      </div>
    );
  }

  if (!report) {
    return null;
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div className="lg:col-span-7 space-y-3.5">
        <div>
          <div className="flex items-center gap-1.5 text-sm font-bold text-slate-100">
            <Crosshair className="w-4 h-4 text-cyan-400" />
            <span>{t.pveWaveclearHeading}</span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">{t.pveWaveclearSub}</p>
        </div>

        <div className="space-y-3">
          {report.waveclear_breakpoints.map((row) => {
            const pct = Math.min(
              100,
              Math.max(8, Math.round((row.total_hit_damage / Math.max(1, row.caster_hp)) * 100))
            );
            return (
              <div key={row.minute} className="clean-soft rounded-xl p-3.5 space-y-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-bold text-slate-100">
                      {row.minute} {t.pveMinuteLabel} · {t.levelShort}
                      {row.champion_level}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-900 text-cyan-400 font-mono text-[10px]">
                      {row.primary_slot} · {row.primary_spell_name}
                    </span>
                  </div>

                  <span
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      row.can_oneshot_caster
                        ? 'bg-emerald-500/15 text-emerald-400'
                        : 'bg-rose-500/15 text-rose-400'
                    }`}
                  >
                    {row.can_oneshot_caster ? (
                      <CheckCircle2 className="w-3 h-3" />
                    ) : (
                      <XCircle className="w-3 h-3" />
                    )}
                    {row.can_oneshot_caster ? t.pveOneshotPassBadge : t.pveOneshotFailBadge}
                  </span>
                </div>

                <div className="h-1.5 rounded-full bg-slate-800/80 overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all ${
                      row.can_oneshot_caster ? 'bg-emerald-500' : 'bg-amber-500'
                    }`}
                    style={{ width: `${pct}%` }}
                  />
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                  <span className="font-mono text-slate-300">
                    <strong>{row.total_hit_damage}</strong> / {row.caster_hp} {t.pveCasterHpLabel}
                    {!row.can_oneshot_caster && row.missing_stat_value > 0 && (
                      <span className="ms-2 font-sans text-amber-400 font-medium">
                        ({t.pveNeedsMorePrefix}
                        {row.missing_stat_value} {row.scaling_stat_label || row.scaling_stat || ''})
                      </span>
                    )}
                  </span>
                  <span className="inline-flex items-center gap-1 text-slate-400 font-mono">
                    <Clock className="w-3 h-3 text-cyan-400" />
                    {t.pveWaveClearSecLabel}: {row.full_wave_clear_sec}
                    {t.metricSecUnit}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="lg:col-span-5 space-y-3.5">
        <div>
          <div className="flex items-center gap-1.5 text-sm font-bold text-slate-100">
            <Skull className="w-4 h-4 text-amber-400" />
            <span>{t.pveObjectivesHeading}</span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">{t.pveObjectivesSub}</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-1 gap-2.5">
          {report.objective_benchmarks.map((mon) => {
            const tierColor =
              mon.speed_tier === 'FAST'
                ? 'text-emerald-400'
                : mon.speed_tier === 'MODERATE'
                  ? 'text-amber-400'
                  : 'text-rose-400';
            return (
              <div
                key={mon.monster_key}
                className="clean-soft rounded-xl p-3.5 flex items-center justify-between gap-3 text-xs"
              >
                <div className="space-y-0.5 min-w-0">
                  <div className="font-bold text-slate-100 inline-flex items-center gap-1.5">
                    <Swords className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                    <span className="truncate">{mon.monster_name}</span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400">
                    {t.levelShort}
                    {mon.reference_level} · {mon.monster_hp} HP · {mon.sustained_dps} DPS
                  </div>
                </div>
                <div className="text-end shrink-0">
                  <div className={`text-sm font-bold font-mono ${tierColor}`}>
                    {mon.solo_kill_time_sec} {t.metricSecUnit}
                  </div>
                  <div className={`text-[10px] font-semibold ${tierColor}`}>{mon.speed_label}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
