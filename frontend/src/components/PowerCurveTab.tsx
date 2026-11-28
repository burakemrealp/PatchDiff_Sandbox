import { useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Loader2 } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { useTheme } from '../theme/ThemeContext';
import type { LevelCurvePoint, SimulateResponse } from '../types/api';

interface PowerCurveTabProps {
  simResponse: SimulateResponse | null;
  isLoading: boolean;
  championKey: string;
}

type CurveMetric = 'burst' | 'dps' | 'ttk';

export function PowerCurveTab({ simResponse, isLoading, championKey }: PowerCurveTabProps) {
  const { t } = useLanguage();
  const { theme } = useTheme();
  const isLight = theme === 'light';
  const [metric, setMetric] = useState<CurveMetric>('burst');

  if (isLoading && !simResponse) {
    return (
      <div className="py-12 flex items-center justify-center gap-2 text-xs text-slate-400">
        <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
        <span>{t.loadingCharts}</span>
      </div>
    );
  }

  const curves: LevelCurvePoint[] = simResponse?.result?.level_curves ?? [];
  if (curves.length === 0) {
    return (
      <div className="py-10 text-center text-xs text-slate-400">
        {t.loadingCharts} ({championKey})
      </div>
    );
  }

  const oldKey =
    metric === 'burst' ? 'old_burst' : metric === 'dps' ? 'old_dps' : 'old_ttk_sec';
  const newKey =
    metric === 'burst' ? 'new_burst' : metric === 'dps' ? 'new_dps' : 'new_ttk_sec';

  const summary = simResponse?.result?.summary;
  const phaseRows = summary
    ? [
        { label: t.phaseEarly6, data: summary.early_game_lvl6 },
        { label: t.phaseMid11, data: summary.mid_game_lvl11 },
        { label: t.phaseLate18, data: summary.late_game_lvl18 },
        ...(summary.late_game_lvl20
          ? [{ label: t.phaseTop20, data: summary.late_game_lvl20 }]
          : []),
      ]
    : [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="inline-flex rounded-lg clean-soft p-0.5 font-medium">
          {(
            [
              ['burst', t.chartTabBurst],
              ['dps', t.chartTabDps],
              ['ttk', t.chartTabTtk],
            ] as const
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setMetric(k)}
              className={`px-2.5 py-1 rounded-md transition cursor-pointer ${
                metric === k
                  ? 'clean-card text-slate-100 font-semibold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-4 font-medium text-[11px]">
          <span className="inline-flex items-center gap-1.5 text-slate-200">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-500" />
            {metric === 'burst'
              ? t.legendNewBurst
              : metric === 'dps'
                ? t.legendNewDps
                : t.legendNewTtk}
          </span>
          <span className="inline-flex items-center gap-1.5 text-slate-400">
            <span className="w-3 h-0.5 bg-slate-400/70" />
            {metric === 'burst'
              ? t.legendOldBurst
              : metric === 'dps'
                ? t.legendOldDps
                : t.legendOldTtk}
          </span>
        </div>
      </div>

      <div className="h-56 w-full" dir="ltr">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={curves} margin={{ top: 8, right: 12, left: -12, bottom: 2 }}>
            <defs>
              <linearGradient id="curveAreaCyan" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={isLight ? '#0284c7' : '#38bdf8'} stopOpacity={0.28} />
                <stop offset="100%" stopColor={isLight ? '#0284c7' : '#38bdf8'} stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke={isLight ? '#e2e8f0' : 'rgba(255,255,255,0.06)'}
            />
            <XAxis
              dataKey="level"
              stroke={isLight ? '#64748b' : '#728199'}
              tick={{ fontSize: 11 }}
              tickFormatter={(lvl) => `${t.levelShort}${lvl}`}
            />
            <YAxis stroke={isLight ? '#64748b' : '#728199'} tick={{ fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: isLight ? '#ffffff' : '#121722',
                borderColor: isLight ? '#cdd7e6' : 'rgba(255,255,255,0.12)',
                color: isLight ? '#0f172a' : '#eef2f7',
                borderRadius: '0.75rem',
                fontSize: '12px',
              }}
              labelFormatter={(lvl) => `${t.levelWord} ${lvl}`}
            />
            <Area
              type="monotone"
              dataKey={oldKey}
              name={
                metric === 'burst'
                  ? t.legendOldBurst
                  : metric === 'dps'
                    ? t.legendOldDps
                    : t.legendOldTtk
              }
              stroke="#64748b"
              strokeWidth={1.6}
              strokeDasharray="4 4"
              fill="transparent"
              dot={false}
            />
            <Area
              type="monotone"
              dataKey={newKey}
              name={
                metric === 'burst'
                  ? t.legendNewBurst
                  : metric === 'dps'
                    ? t.legendNewDps
                    : t.legendNewTtk
              }
              stroke={isLight ? '#0284c7' : '#38bdf8'}
              strokeWidth={2.4}
              fill="url(#curveAreaCyan)"
              dot={{ r: 2 }}
              activeDot={{ r: 4.5 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {phaseRows.length > 0 && (
        <div className="pt-3 border-t clean-divider grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          {phaseRows.slice(0, 3).map(({ label, data }) => (
            <div key={label} className="clean-soft rounded-xl px-3.5 py-2.5 flex items-center justify-between gap-2">
              <span className="text-slate-400 font-medium">{label}</span>
              <span className="font-mono font-bold text-slate-100">
                {metric === 'burst'
                  ? data.new_burst
                  : metric === 'dps'
                    ? `${data.new_dps}/s`
                    : `${data.new_ttk_sec}${t.metricSecUnit}`}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
