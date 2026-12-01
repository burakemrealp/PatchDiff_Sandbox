import { useState } from 'react';
import type { RoleKey } from '../types/api';
import { resolveChampionIconUrl } from '../utils/riotAssets';

export const USE_SECTION_ACCENT_BAR = true;

export function SectionAccentBar() {
  if (!USE_SECTION_ACCENT_BAR) return null;
  return (
    <span
      aria-hidden="true"
      className="shrink-0 w-[3px] h-4 bg-amber-500 inline-block"
      style={{ clipPath: 'polygon(0 2px, 100% 0, 100% calc(100% - 2px), 0 100%)' }}
    />
  );
}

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
  onTouchInspect?: (rect: SpellHoverRect) => void;
}

export function SpellTile({
  slot,
  name,
  iconUrl,
  direction = null,
  isHovered = false,
  onHoverStart,
  onHoverEnd,
  onTouchInspect,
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
      data-spell-tile="true"
      aria-label={`${slot} — ${name}`}
      onPointerEnter={(e) => {
        if (e.pointerType !== 'touch') {
          onHoverStart?.(e.currentTarget.getBoundingClientRect());
        }
      }}
      onPointerLeave={(e) => {
        if (e.pointerType !== 'touch') {
          onHoverEnd?.();
        }
      }}
      onPointerUp={(e) => {
        // Only touch taps toggle preview on mobile; mouse clicks stay strictly non-sticky
        if (e.pointerType === 'touch') {
          onTouchInspect?.(e.currentTarget.getBoundingClientRect());
        }
      }}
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

const LOL_POSITION_ASSET_BASE =
  'https://raw.communitydragon.org/latest/plugins/rcp-fe-lol-clash/global/default/assets/images/position-selector/positions';

const ROLE_ICON_URL_BY_KEY: Record<RoleKey | '', string> = {
  '': `${LOL_POSITION_ASSET_BASE}/icon-position-fill.png`,
  top: `${LOL_POSITION_ASSET_BASE}/icon-position-top.png`,
  jungle: `${LOL_POSITION_ASSET_BASE}/icon-position-jungle.png`,
  mid: `${LOL_POSITION_ASSET_BASE}/icon-position-middle.png`,
  adc: `${LOL_POSITION_ASSET_BASE}/icon-position-bottom.png`,
  support: `${LOL_POSITION_ASSET_BASE}/icon-position-utility.png`,
};

export function RoleIcon({ role, className = 'w-4 h-4' }: RoleIconProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const src = ROLE_ICON_URL_BY_KEY[role];

  if (src && failedSrc !== src) {
    return (
      <img
        src={src}
        alt=""
        aria-hidden="true"
        loading="lazy"
        onError={() => setFailedSrc(src)}
        className={`${className} object-contain shrink-0 lol-role-img`}
      />
    );
  }

  if (role === 'top') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M2.5 11.5V2.5H11.5L9.5 4.5H4.5V9.5L2.5 11.5Z" fill="currentColor" />
        <path d="M5.5 13.5H13.5V5.5L11.5 7.5V11.5H7.5L5.5 13.5Z" fill="currentColor" fillOpacity="0.32" />
      </svg>
    );
  }
  if (role === 'jungle') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M8 1.8C6.6 4.4 5.8 6.4 5.8 8.4L8 10.6L10.2 8.4C10.2 6.4 9.4 4.4 8 1.8Z" fill="currentColor" />
        <path d="M2.2 5.2C3.6 7.4 4.4 9.4 5.2 12.2L8 14.2C6.8 10.8 5.2 7.8 2.2 5.2Z" fill="currentColor" />
        <path d="M13.8 5.2C10.8 7.8 9.2 10.8 8 14.2L10.8 12.2C11.6 9.4 12.4 7.4 13.8 5.2Z" fill="currentColor" />
      </svg>
    );
  }
  if (role === 'mid') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M2.5 11.5V13.5H4.5L13.5 4.5V2.5H11.5L2.5 11.5Z" fill="currentColor" />
        <path d="M2.5 7.5V2.5H7.5L5.8 4.2H4.2V5.8L2.5 7.5Z" fill="currentColor" fillOpacity="0.32" />
        <path d="M8.5 13.5H13.5V8.5L11.8 10.2V11.8H10.2L8.5 13.5Z" fill="currentColor" fillOpacity="0.32" />
      </svg>
    );
  }
  if (role === 'adc') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M4.5 13.5H13.5V4.5L11.5 6.5V11.5H6.5L4.5 13.5Z" fill="currentColor" />
        <path d="M2.5 10.5V2.5H10.5L8.5 4.5H4.5V8.5L2.5 10.5Z" fill="currentColor" fillOpacity="0.32" />
      </svg>
    );
  }
  if (role === 'support') {
    return (
      <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
        <path d="M8 2.2L13.2 4.2V7.8C13.2 10.8 10.9 12.8 8 14C5.1 12.8 2.8 10.8 2.8 7.8V4.2L8 2.2Z" fill="currentColor" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden="true">
      <path d="M8 2L14 8L8 14L2 8L8 2ZM8 4.6L4.6 8L8 11.4L11.4 8L8 4.6Z" fill="currentColor" />
      <path d="M8 6.3L9.7 8L8 9.7L6.3 8L8 6.3Z" fill="currentColor" />
    </svg>
  );
}
