import { useState } from 'react';
import type { RoleKey } from '../types/api';
import { resolveChampionIconUrl } from '../utils/riotAssets';

interface ChampionAvatarProps {
  championKey: string;
  name: string;
  ddragonVersion?: string | null;
  iconUrl?: string | null;
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'hero';
  shape?: 'circle' | 'rounded';
  active?: boolean;
  className?: string;
}

export function ChampionAvatar({
  championKey,
  name,
  ddragonVersion,
  iconUrl,
  size = 'md',
  shape = 'circle',
  active = false,
  className = '',
}: ChampionAvatarProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const resolvedUrl = resolveChampionIconUrl(championKey, ddragonVersion, iconUrl);
  const hasFailed = !championKey || failedSrc === resolvedUrl;

  const sizeClass =
    size === 'xs'
      ? 'w-5 h-5 text-[9px]'
      : size === 'sm'
        ? 'w-7 h-7 text-[10px]'
        : size === 'lg'
          ? 'w-11 h-11 text-xs'
          : size === 'hero'
            ? 'w-[68px] h-[68px] text-base'
            : 'w-8 h-8 text-[11px]';

  const shapeClass =
    shape === 'circle'
      ? 'rounded-full'
      : size === 'hero'
        ? 'rounded-2xl'
        : 'rounded-lg';

  const ringClass = active
    ? 'border-2 border-amber-500 shadow-sm'
    : size === 'hero'
      ? 'border-2 border-amber-500/80 shadow-md'
      : 'border border-slate-700/80';

  if (hasFailed) {
    return (
      <span
        className={`${sizeClass} ${shapeClass} ${ringClass} bg-slate-800 text-slate-200 font-bold inline-flex items-center justify-center shrink-0 select-none ${className}`}
      >
        {(name || championKey || '?').slice(0, 2).toUpperCase()}
      </span>
    );
  }

  return (
    <img
      src={resolvedUrl}
      alt={name || championKey}
      loading="lazy"
      onError={() => setFailedSrc(resolvedUrl)}
      className={`${sizeClass} ${shapeClass} ${ringClass} object-cover bg-slate-950 shrink-0 ${className}`}
    />
  );
}

export interface SpellHoverRect {
  left: number;
  right: number;
  top: number;
  bottom: number;
  width: number;
}

interface SpellTileProps {
  slot: 'P' | 'Q' | 'W' | 'E' | 'R';
  name: string;
  iconUrl?: string | null;
  direction?: 'BUFF' | 'NERF' | 'ADJUSTMENT' | null;
  isHovered?: boolean;
  onHoverStart?: (rect: SpellHoverRect) => void;
  onHoverEnd?: () => void;
}

export function SpellTile({
  slot,
  name,
  iconUrl,
  direction = null,
  isHovered = false,
  onHoverStart,
  onHoverEnd,
}: SpellTileProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const showFallback = !iconUrl || failedSrc === iconUrl;

  const borderClass = isHovered
    ? 'border-amber-400 ring-2 ring-amber-400/30 -translate-y-0.5'
    : direction === 'BUFF'
      ? 'border-emerald-500'
      : direction === 'NERF'
        ? 'border-rose-500'
        : direction === 'ADJUSTMENT'
          ? 'border-amber-500'
          : 'border-slate-700/90 hover:border-amber-500/70';

  return (
    <div
      role="img"
      aria-label={`${slot} — ${name}`}
      onMouseEnter={(e) => onHoverStart?.(e.currentTarget.getBoundingClientRect())}
      onMouseLeave={() => onHoverEnd?.()}
      onMouseDown={(e) => e.preventDefault()}
      className={`relative w-10 h-10 rounded-xl overflow-hidden border-[1.5px] bg-slate-950 transition-transform cursor-default select-none shrink-0 ${borderClass}`}
    >
      {showFallback ? (
        <span className="w-full h-full flex items-center justify-center text-xs font-bold text-slate-300 bg-slate-900">
          {slot}
        </span>
      ) : (
        <img
          src={iconUrl}
          alt={`${slot} — ${name}`}
          loading="lazy"
          draggable={false}
          onError={() => setFailedSrc(iconUrl)}
          className="w-full h-full object-cover pointer-events-none"
        />
      )}
      <span className="pointer-events-none absolute bottom-0 end-0 px-1 text-[9px] font-mono font-bold bg-slate-950/85 text-white rounded-ss">
        {slot}
      </span>
      {direction && (
        <span
          className={`pointer-events-none absolute top-0 start-0 px-1 text-[8px] font-extrabold rounded-ee text-slate-950 ${
            direction === 'BUFF'
              ? 'bg-emerald-400'
              : direction === 'NERF'
                ? 'bg-rose-400'
                : 'bg-amber-400'
          }`}
        >
          {direction === 'BUFF' ? '▲' : direction === 'NERF' ? '▼' : '•'}
        </span>
      )}
    </div>
  );
}

interface RuneEmblemProps {
  name: string;
  iconUrl?: string | null;
  size?: 'sm' | 'md' | 'keystone' | 'shard';
  accentClass?: string;
}

export function RuneEmblem({
  name,
  iconUrl,
  size = 'md',
  accentClass = 'border-slate-700 bg-slate-950',
}: RuneEmblemProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const showFallback = !iconUrl || failedSrc === iconUrl;

  const dims =
    size === 'keystone'
      ? 'w-11 h-11 p-0.5'
      : size === 'shard'
        ? 'w-5 h-5 p-0.5'
        : size === 'sm'
          ? 'w-5 h-5 p-0.5'
          : 'w-8 h-8 p-0.5';

  return (
    <span
      title={name}
      className={`${dims} rounded-full border inline-flex items-center justify-center shrink-0 overflow-hidden ${accentClass}`}
    >
      {showFallback ? (
        <span className="text-[9px] font-bold text-slate-300">
          {name.slice(0, 2).toUpperCase()}
        </span>
      ) : (
        <img
          src={iconUrl}
          alt={name}
          loading="lazy"
          onError={() => setFailedSrc(iconUrl)}
          className="w-full h-full object-contain rounded-full"
        />
      )}
    </span>
  );
}

interface RoleIconProps {
  role: RoleKey | '';
  className?: string;
}

export function RoleIcon({ role, className = 'w-3.5 h-3.5' }: RoleIconProps) {
  if (role === 'top') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M2.5 11V2.5H11" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        <path d="M5 13.5H13.5V5" stroke="currentColor" strokeOpacity="0.32" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    );
  }
  if (role === 'jungle') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M8 2.5C9.8 5 11.5 7 11.5 9.5a3.5 3.5 0 1 1-7 0C4.5 7 6.2 5 8 2.5Z" stroke="currentColor" strokeWidth="1.7" />
      </svg>
    );
  }
  if (role === 'mid') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M3 13L13 3" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" />
        <path d="M3 7V3H7M9 13H13V9" stroke="currentColor" strokeOpacity="0.32" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    );
  }
  if (role === 'adc') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M5 13.5H13.5V5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        <path d="M2.5 11V2.5H11" stroke="currentColor" strokeOpacity="0.32" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    );
  }
  if (role === 'support') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M8 2.5L13 4.5V8c0 3-2 4.8-5 5.8-3-1-5-2.8-5-5.8V4.5L8 2.5Z" stroke="currentColor" strokeWidth="1.7" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
      <circle cx="8" cy="8" r="5.2" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="8" cy="8" r="1.8" fill="currentColor" />
    </svg>
  );
}
