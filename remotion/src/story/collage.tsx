// Collage: a multi-panel "moodboard" beat. One graphic beat shows several code-drawn mini
// scenes (stat, bars, sparkline, terminal, list, quote, icon) as overlapping/tiled cards that
// spring in with a stagger and keep gently floating. Drawn on the same 1080x1920 design canvas
// as the other story graphics inside the zone y 300..1090.
import React, { useId } from 'react';
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { loadFont as loadMontserrat } from '@remotion/google-fonts/Montserrat';
import { loadFont as loadMono } from '@remotion/google-fonts/JetBrainsMono';
import { iconFor } from './graphics2';

const { fontFamily: DISPLAY } = loadMontserrat('normal', { weights: ['600', '800', '900'], subsets: ['latin'] });
const { fontFamily: MONO } = loadMono('normal', { weights: ['400', '500', '600', '700', '800'], subsets: ['latin'] });

const CLAMP = { extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const };
const EASE = Easing.bezier(0.33, 1, 0.68, 1);
const EASE_INOUT = Easing.bezier(0.37, 0, 0.63, 1);

// ---------- spec ----------
export type CollageTermLine = { text: string; kind?: 'cmd' | 'out' | 'dim' | 'warn' | 'err' | 'ok' | 'path' };

export type CollagePanel =
  | { kind: 'stat'; value: number; label: string; prefix?: string; suffix?: string; decimals?: number; accent?: boolean }
  | { kind: 'bars'; label?: string; items: { label: string; value: number }[] }
  | { kind: 'spark'; label?: string; values: number[]; suffix?: string; prefix?: string }
  | { kind: 'terminal'; title?: string; lines: CollageTermLine[] }
  | { kind: 'list'; label?: string; items: string[] }
  | { kind: 'quote'; text: string; label?: string }
  | { kind: 'icon'; icon: string; label: string };

export type CollageLayoutName = 'hero' | 'mosaic' | 'strip' | 'scatter';

export type CollageGraphic = {
  type: 'collage';
  layout?: CollageLayoutName;
  panels: CollagePanel[];
};

// Design-space area: the graphic zone of the 1080x1920 canvas (clear of title and captions).
const AREA = { x: 60, y: 300, w: 960, h: 790 };

type Rect = { x: number; y: number; w: number; h: number; rot?: number; z?: number };

const GAP = 22;
const col = (n: number, w = AREA.w) => (w - GAP * (n - 1)) / n;

export function rectsFor(layout: CollageLayoutName, count: number): Rect[] {
  const n = Math.max(1, Math.min(6, count));
  if (layout === 'scatter') {
    // playful tilted cards that never cover each other's text (gaps allow for the rotation)
    if (n > 4) return rectsFor('mosaic', n);
    if (n <= 2) return [{ x: 0, y: 10, w: 530, h: 380, rot: -2, z: 1 }, { x: 560, y: 410, w: 400, h: 360, rot: 2.5, z: 2 }];
    if (n === 3) return [
      { x: 0, y: 0, w: 530, h: 350, rot: -2, z: 1 },
      { x: 560, y: 50, w: 400, h: 310, rot: 2.5, z: 2 },
      { x: 100, y: 410, w: 760, h: 360, rot: -1.2, z: 3 },
    ];
    return [
      { x: 0, y: 0, w: 500, h: 330, rot: -2.5, z: 1 },
      { x: 545, y: 40, w: 415, h: 300, rot: 2.5, z: 2 },
      { x: 15, y: 400, w: 445, h: 360, rot: 1.8, z: 3 },
      { x: 505, y: 425, w: 455, h: 340, rot: -1.8, z: 4 },
    ];
  }
  if (layout === 'strip') {
    const w = col(n);
    return Array.from({ length: n }, (_, i) => ({ x: i * (w + GAP), y: 0, w, h: AREA.h }));
  }
  if (layout === 'mosaic') {
    if (n === 1) return [{ x: 0, y: 0, w: AREA.w, h: AREA.h }];
    if (n === 2) return [{ x: 0, y: 0, w: col(2), h: AREA.h }, { x: col(2) + GAP, y: 0, w: col(2), h: AREA.h }];
    if (n === 3) {
      const h = (AREA.h - GAP) / 2;
      return [
        { x: 0, y: 0, w: AREA.w, h }, { x: 0, y: h + GAP, w: col(2), h }, { x: col(2) + GAP, y: h + GAP, w: col(2), h },
      ];
    }
    if (n === 4) {
      const w = col(2), h = (AREA.h - GAP) / 2;
      return [0, 1, 2, 3].map((i) => ({ x: (i % 2) * (w + GAP), y: Math.floor(i / 2) * (h + GAP), w, h }));
    }
    const h = (AREA.h - GAP) / 2;
    if (n === 5) {
      const w3 = col(3);
      return [
        { x: 0, y: 0, w: col(2), h }, { x: col(2) + GAP, y: 0, w: col(2), h },
        { x: 0, y: h + GAP, w: w3, h }, { x: w3 + GAP, y: h + GAP, w: w3, h }, { x: 2 * (w3 + GAP), y: h + GAP, w: w3, h },
      ];
    }
    const w = col(3);
    return Array.from({ length: 6 }, (_, i) => ({ x: (i % 3) * (w + GAP), y: Math.floor(i / 3) * (h + GAP), w, h }));
  }
  // hero: one big panel on the left, the rest stacked on the right (2 panels: half/half)
  if (n === 1) return [{ x: 0, y: 0, w: AREA.w, h: AREA.h }];
  if (n === 2) return [{ x: 0, y: 0, w: 560, h: AREA.h }, { x: 560 + GAP, y: 0, w: AREA.w - 560 - GAP, h: AREA.h }];
  const bigW = 590, sideX = bigW + GAP, sideW = AREA.w - sideX;
  const k = Math.min(4, n) - 1;
  const sh = (AREA.h - GAP * (k - 1)) / k;
  return [
    { x: 0, y: 0, w: bigW, h: AREA.h },
    ...Array.from({ length: k }, (_, i) => ({ x: sideX, y: i * (sh + GAP), w: sideW, h: sh })),
  ].slice(0, n);
}

// ---------- formatting ----------
export function fmtNum(v: number, prefix = '', suffix = '', decimals?: number): string {
  const a = Math.abs(v);
  const d = decimals ?? (a < 10 && a % 1 !== 0 ? 1 : 0);
  let body: string;
  if (!decimals && a >= 1e12) body = `${(a / 1e12).toFixed(a >= 1e13 ? 0 : 1).replace(/\.0$/, '')}T`;
  else if (!decimals && a >= 1e9) body = `${(a / 1e9).toFixed(a >= 1e10 ? 0 : 1).replace(/\.0$/, '')}B`;
  else if (!decimals && a >= 1e6) body = `${(a / 1e6).toFixed(a >= 1e8 ? 0 : 1).replace(/\.0$/, '')}M`;
  else body = a.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  return `${v < 0 ? '-' : ''}${prefix}${body}${suffix}`;
}

const PALETTE = ['#58a6ff', '#3fb950', '#d29922', '#f778ba', '#a371f7', '#39c5cf'];

const chip = (size: number, color = 'rgba(230,237,243,0.72)'): React.CSSProperties => ({
  fontFamily: MONO, fontWeight: 600, fontSize: size, color, letterSpacing: 1.2, lineHeight: 1.15, textTransform: 'uppercase',
});
const display = (size: number, color = '#f0f6fc', weight = 900): React.CSSProperties => ({
  fontFamily: DISPLAY, fontWeight: weight, fontSize: size, color, letterSpacing: -1, lineHeight: 1.02,
});

// ---------- panel contents ----------
type InnerProps = { w: number; h: number; accent: string; f: number; fps: number; len: number; idx: number };

const StatInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'stat' }> }> = ({ p, w, h, accent, f, fps }) => {
  const hero = w >= 480 && h >= 420;
  const dur = Math.min(1.1, Math.max(0.6, h / 700)) * fps;
  const prog = interpolate(f, [0.05 * Math.max(0, fps), 0.05 * fps + dur], [0, 1], { ...CLAMP, easing: EASE });
  const val = p.value * prog;
  const text = fmtNum(val, p.prefix, p.suffix, p.decimals);
  const longest = Math.max(4, fmtNum(p.value, p.prefix, p.suffix, p.decimals).length);
  const size = Math.max(44, Math.min(hero ? 156 : 104, Math.min(w * 0.42, (w - 64) / (longest * 0.6))));
  const labelSize = hero ? 32 : Math.max(20, Math.min(26, w / 13));
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'flex-start', gap: hero ? 18 : 10 }}>
      <div style={{ ...display(size, p.accent === false ? '#f0f6fc' : accent, 900), fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap',
        filter: `drop-shadow(0 0 ${hero ? 28 : 16}px ${accent}55)`, transform: `scale(${0.94 + 0.06 * prog})`, transformOrigin: 'left center' }}>{text}</div>
      <div style={{ height: 7, width: `${(hero ? 150 : 90) * prog}%`, maxWidth: 150, borderRadius: 4, background: accent, opacity: 0.9 }} />
      <div style={{ ...chip(labelSize, 'rgba(230,237,243,0.85)'), fontWeight: 700, letterSpacing: 0.8, textTransform: 'none',
        overflow: 'hidden', textOverflow: 'ellipsis', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{p.label}</div>
    </div>
  );
};

const BarsInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'bars' }> }> = ({ p, w, h, accent, f, fps }) => {
  const items = (p.items || []).slice(0, 4);
  if (!items.length) return null;
  const max = Math.max(...items.map((i) => Math.abs(i.value)), 1);
  const hero = w >= 480 && h >= 420;
  const labelSize = Math.max(18, Math.min(hero ? 28 : 24, w / 20));
  const rowGap = Math.max(10, Math.min(22, (h * 0.5) / items.length / 4));
  const barH = Math.max(12, Math.min(28, h / 16));
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: rowGap }}>
      {p.label ? <div style={{ ...chip(Math.max(18, labelSize - 2), accent), marginBottom: 4, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.label}</div> : null}
      {items.map((it, i) => {
        const s = spring({ frame: f - (0.12 + i * 0.09) * fps, fps, config: { damping: 16, stiffness: 140, mass: 0.7 } });
        const wPct = Math.min(1, Math.abs(it.value) / max) * s;
        const color = i === 0 ? accent : PALETTE[(i + 1) % PALETTE.length];
        return (
          <div key={i} style={{ display: 'flex', flexDirection: 'column', gap: 6, opacity: Math.min(1, s * 1.6) }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: 10 }}>
              <span style={{ ...chip(labelSize, 'rgba(230,237,243,0.86)'), textTransform: 'none', letterSpacing: 0.2, fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{it.label}</span>
              <span style={{ ...chip(labelSize, color), fontVariantNumeric: 'tabular-nums', fontWeight: 700, whiteSpace: 'nowrap' }}>{fmtNum(it.value * s)}</span>
            </div>
            <div style={{ height: barH, borderRadius: barH / 2, background: 'rgba(255,255,255,0.07)', overflow: 'hidden' }}>
              <div style={{ height: '100%', width: `${wPct * 100}%`, borderRadius: barH / 2, background: `linear-gradient(90deg, ${color}aa, ${color})`, boxShadow: i === 0 ? `0 0 18px ${color}77` : 'none' }} />
            </div>
          </div>
        );
      })}
    </div>
  );
};

const SparkInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'spark' }> }> = ({ p, w, h, accent, f, fps }) => {
  const uid = useId().replace(/[^a-zA-Z0-9]/g, '');
  const vals = (p.values || []).filter((v) => Number.isFinite(v)).slice(0, 40);
  if (vals.length < 2) return null;
  const hero = w >= 480 && h >= 420;
  const padX = hero ? 34 : 26;
  const topPad = hero ? 84 : 62;
  const botPad = hero ? 28 : 18;
  const cw = Math.max(20, w - padX * 2), ch = Math.max(20, h - topPad - botPad);
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const span = hi - lo || 1;
  const px = (i: number) => padX + (i / (vals.length - 1)) * cw;
  const py = (v: number) => topPad + ch - ((v - lo) / span) * ch;
  const prog = interpolate(f, [0.15 * fps, 0.15 * fps + Math.max(0.8, Math.min(2.2, h / 320)) * fps], [0, 1], { ...CLAMP, easing: EASE_INOUT });
  const pts: string[] = [];
  const steps = 48;
  for (let k = 0; k <= Math.round(steps * prog); k++) {
    const q = (k / steps) * prog;
    const x = q * (vals.length - 1), i = Math.floor(x), t = x - i;
    const v = vals[i] + ((vals[Math.min(vals.length - 1, i + 1)] ?? vals[i]) - vals[i]) * t;
    pts.push(`${k === 0 ? 'M' : 'L'}${px(x).toFixed(1)} ${py(v).toFixed(1)}`);
  }
  const line = pts.join(' ');
  const lastIdx = Math.min(vals.length - 1, prog * (vals.length - 1));
  const li = Math.floor(lastIdx), lt = lastIdx - li;
  const cur = vals[li] + ((vals[Math.min(vals.length - 1, li + 1)] ?? vals[li]) - vals[li]) * lt;
  const cx = px(lastIdx), cy = py(cur);
  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }}>
      {p.label ? <div style={{ ...chip(hero ? 26 : 20, 'rgba(230,237,243,0.78)'), position: 'absolute', left: padX, top: hero ? 26 : 18, right: padX, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.label}</div> : null}
      <div style={{ ...display(hero ? 56 : 40, accent, 900), position: 'absolute', right: padX, top: hero ? 16 : 10, fontVariantNumeric: 'tabular-nums' }}>{fmtNum(cur, p.prefix, p.suffix)}</div>
      <svg width={w} height={h} style={{ position: 'absolute', inset: 0, overflow: 'visible' }}>
        <defs>
          <linearGradient id={`sp-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={accent} stopOpacity={0.34} />
            <stop offset="100%" stopColor={accent} stopOpacity={0} />
          </linearGradient>
        </defs>
        {[0.25, 0.5, 0.75].map((t) => (
          <line key={t} x1={padX} x2={padX + cw} y1={topPad + ch * t} y2={topPad + ch * t} stroke="rgba(255,255,255,0.07)" strokeWidth={1.5} />
        ))}
        <line x1={padX} x2={padX + cw} y1={topPad + ch} y2={topPad + ch} stroke="rgba(255,255,255,0.14)" strokeWidth={2} />
        {pts.length > 1 ? (
          <>
            <path d={`${line} L${cx.toFixed(1)} ${(topPad + ch).toFixed(1)} L${padX} ${(topPad + ch).toFixed(1)} Z`} fill={`url(#sp-${uid})`} />
            <path d={line} fill="none" stroke={accent} strokeWidth={hero ? 7 : 5} strokeLinecap="round" strokeLinejoin="round" style={{ filter: `drop-shadow(0 0 10px ${accent}88)` }} />
            <circle cx={cx} cy={cy} r={hero ? 11 : 8} fill={accent} stroke="#0d1117" strokeWidth={4} />
          </>
        ) : null}
      </svg>
    </div>
  );
};

const TERM_COLORS: Record<string, string> = {
  cmd: '#e6edf3', out: '#c9d1d9', dim: '#8b949e', warn: '#d29922', err: '#f85149', ok: '#3fb950', path: '#79c0ff',
};

const TerminalInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'terminal' }> }> = ({ p, w, h, accent, f, fps, len }) => {
  const hero = w >= 480 && h >= 420;
  const size = hero ? 23 : 18;
  const lineH = Math.round(size * 1.55);
  const barH = Math.round(size * 2.5);
  const maxLines = Math.max(2, Math.floor((h - barH - 24) / lineH));
  const lines = (p.lines || []).slice(0, maxLines);
  const usable = Math.max(0.6, len * 0.72);
  const step = Math.max(0.16, usable / Math.max(1, lines.length));
  const revealEnd = lines.length * step;
  const fontShrink = w < 330 ? 0.86 : 1;
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <div style={{ height: barH, flex: 'none', display: 'flex', alignItems: 'center', gap: 8, padding: `0 ${hero ? 22 : 16}px`, borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.03)' }}>
        {['#ff5f56', '#ffbd2e', '#27c93f'].map((c) => <span key={c} style={{ width: hero ? 13 : 10, height: hero ? 13 : 10, borderRadius: 999, background: c, display: 'inline-block' }} />)}
        <span style={{ ...chip(hero ? 19 : 15, 'rgba(230,237,243,0.55)'), marginLeft: 10, textTransform: 'none', letterSpacing: 0.3, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.title || 'terminal'}</span>
      </div>
      <div style={{ padding: `${hero ? 16 : 12}px ${hero ? 22 : 16}px`, flex: 1, overflow: 'hidden' }}>
        {lines.map((ln, i) => {
          const kind = ln.kind || 'out';
          const start = i * step;
          const appear = interpolate(f, [start * fps, (start + Math.min(0.12, step * 0.5)) * fps], [0, 1], CLAMP);
          const typed = kind === 'cmd'
            ? Math.floor(interpolate(f, [start * fps, (start + step * 0.85) * fps], [0, 1], CLAMP) * ln.text.length)
            : ln.text.length;
          const shown = ln.text.slice(0, Math.max(0, typed));
          return (
            <div key={i} style={{ fontFamily: MONO, fontWeight: kind === 'cmd' ? 700 : 500, fontSize: size * fontShrink, lineHeight: `${lineH}px`, height: lineH, whiteSpace: 'pre', overflow: 'hidden', color: TERM_COLORS[kind] || TERM_COLORS.out, opacity: appear }}>
              {shown}
              {kind === 'cmd' && appear > 0 && typed < ln.text.length ? <span style={{ color: accent }}>▍</span> : null}
            </div>
          );
        })}
      </div>
      <span style={{ display: 'none' }}>{revealEnd}</span>
    </div>
  );
};

const ListInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'list' }> }> = ({ p, w, h, accent, f, fps }) => {
  const items = (p.items || []).slice(0, 4);
  if (!items.length) return null;
  const hero = w >= 480 && h >= 420;
  const size = Math.max(19, Math.min(hero ? 30 : 25, w / 16));
  const badge = Math.round(size * 1.75);
  const gap = Math.max(10, Math.min(18, h / 14));
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap }}>
      {p.label ? <div style={{ ...chip(hero ? 24 : 19, accent), marginBottom: 4, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.label}</div> : null}
      {items.map((it, i) => {
        const s = spring({ frame: f - (0.12 + i * 0.12) * fps, fps, config: { damping: 15, stiffness: 140, mass: 0.7 } });
        const color = i === 0 ? accent : PALETTE[i % PALETTE.length];
        return (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: hero ? 18 : 12, opacity: Math.min(1, s * 1.6), transform: `translateX(${(1 - s) * -24}px)` }}>
            <div style={{ flex: 'none', width: badge, height: badge, borderRadius: Math.round(badge * 0.3), background: `${color}26`, border: `2px solid ${color}88`,
              display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: MONO, fontWeight: 800, fontSize: Math.round(size * 0.72), color }}>{i + 1}</div>
            <div style={{ ...display(Math.round(size * 0.94), '#f0f6fc', 800), letterSpacing: -0.4, lineHeight: 1.15, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{it}</div>
          </div>
        );
      })}
    </div>
  );
};

const QuoteInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'quote' }> }> = ({ p, w, h, accent, f, fps }) => {
  const hero = w >= 480 && h >= 420;
  const size = Math.max(19, Math.min(hero ? 40 : 30, w / 13, h / 4.8));
  const s = spring({ frame: f - 0.08 * fps, fps, config: { damping: 16, stiffness: 120, mass: 0.8 } });
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: hero ? 18 : 12, opacity: Math.min(1, s * 1.5), transform: `translateY(${(1 - s) * 18}px)` }}>
      <div style={{ ...display(hero ? 120 : 74, `${accent}cc`, 900), height: hero ? 70 : 44, lineHeight: 0.9 }}>“</div>
      <div style={{ ...display(size, '#f0f6fc', 800), letterSpacing: -0.5, lineHeight: 1.22, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: hero ? 5 : 4, WebkitBoxOrient: 'vertical' }}>{p.text}</div>
      {p.label ? <div style={{ ...chip(Math.max(17, Math.min(22, size * 0.58)), accent), marginTop: 4, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.label}</div> : null}
    </div>
  );
};

const IconInner: React.FC<InnerProps & { p: Extract<CollagePanel, { kind: 'icon' }> }> = ({ p, w, h, accent, f, fps, idx }) => {
  const hero = w >= 480 && h >= 420;
  const box = Math.max(72, Math.min(hero ? 200 : 140, Math.min(w, h) * 0.48));
  const s = spring({ frame: f - 0.1 * fps, fps, config: { damping: 11, stiffness: 150, mass: 0.8 } });
  const bob = Math.sin((f / fps) * 1.8 + idx * 1.3) * (hero ? 7 : 4) * s;
  const color = idx % 2 ? PALETTE[(idx + 1) % PALETTE.length] : accent;
  const Ico = iconFor(p.icon);
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: hero ? 24 : 14 }}>
      <div style={{ width: box, height: box, borderRadius: Math.round(box * 0.28), background: `${color}1c`, border: `3px solid ${color}77`,
        display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${s}) translateY(${bob}px)`, boxShadow: `0 0 44px ${color}33` }}>
        <Ico size={Math.round(box * 0.56)} color={color} strokeWidth={1.8} />
      </div>
      <div style={{ ...display(Math.max(20, Math.min(hero ? 38 : 28, w / 11)), '#f0f6fc', 800), textAlign: 'center', letterSpacing: -0.4, lineHeight: 1.15, opacity: Math.min(1, s * 1.4), overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{p.label}</div>
    </div>
  );
};

const PanelBody: React.FC<InnerProps & { panel: CollagePanel }> = (props) => {
  switch (props.panel.kind) {
    case 'stat': return <StatInner {...props} p={props.panel} />;
    case 'bars': return <BarsInner {...props} p={props.panel} />;
    case 'spark': return <SparkInner {...props} p={props.panel} />;
    case 'terminal': return <TerminalInner {...props} p={props.panel} />;
    case 'list': return <ListInner {...props} p={props.panel} />;
    case 'quote': return <QuoteInner {...props} p={props.panel} />;
    case 'icon': return <IconInner {...props} p={props.panel} />;
    default: return null;
  }
};

// ---------- card wrapper ----------
const CollageCard: React.FC<{ panel: CollagePanel; rect: Rect; idx: number; accent: string; len: number; focus?: number }> = ({ panel, rect, idx, accent, len, focus = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const delay = 0.08 + idx * 0.12;
  const s = spring({ frame: frame - delay * fps, fps, config: { damping: 15, stiffness: 130, mass: 0.75 } });
  const inFrames = Math.max(0, frame - (delay + 0.55) * fps);
  const t = inFrames / fps;
  const floatY = Math.sin(t * 1.15 + idx * 1.7) * 3.2 * Math.min(1, inFrames / (0.4 * fps));
  const rot = rect.rot || 0;
  const hero = rect.w >= 520 && rect.h >= 420;
  const pad = hero ? 38 : Math.max(20, Math.min(28, rect.w * 0.075));
  const isTerminal = panel.kind === 'terminal';
  const isSpark = panel.kind === 'spark';
  const compact = rect.w < 260;
  const cardPad = isSpark ? (hero ? 0 : 0) : isTerminal ? 0 : compact ? Math.min(18, pad) : pad;
  const featured = hero || panel.kind === 'icon' || (panel.kind === 'stat' && panel.accent === true);
  const lit = Math.max(0, Math.min(1, focus));
  const borderColor = lit > 0.35 ? `${accent}cc` : featured ? `${accent}66` : 'rgba(255,255,255,0.11)';
  return (
    <div style={{ position: 'absolute', left: rect.x, top: rect.y, width: rect.w, height: rect.h, zIndex: (rect.z || idx + 1) + (lit > 0.35 ? 10 : 0),
      transform: `translateY(${(1 - s) * 46 + floatY}px) scale(${0.9 + 0.1 * s + 0.028 * lit}) rotate(${rot * (0.5 + 0.5 * s)}deg)`,
      opacity: Math.min(1, s * 1.5), filter: `brightness(${0.9 + 0.1 * lit})` }}>
      <div style={{ width: '100%', height: '100%', borderRadius: 26, overflow: 'hidden', position: 'relative',
        background: 'linear-gradient(155deg, rgba(31,38,48,0.96) 0%, rgba(13,17,23,0.98) 62%, rgba(10,13,18,0.99) 100%)',
        border: `2.5px solid ${borderColor}`,
        boxShadow: `0 28px 60px rgba(0,0,0,0.55), 0 4px 14px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.08), ${featured ? `0 0 60px ${accent}22` : 'none'}, 0 0 ${Math.round(46 * lit)}px ${accent}44` }}>
        <div style={{ position: 'absolute', inset: 0, background: `radial-gradient(120% 90% at 0% 0%, ${accent}1f 0%, transparent 55%)`, pointerEvents: 'none' }} />
        <div style={{ width: '100%', height: '100%', padding: cardPad, boxSizing: 'border-box', position: 'relative' }}>
          <PanelBody panel={panel} w={rect.w} h={rect.h} accent={accent} f={Math.max(0, frame - delay * fps)} fps={fps} len={Math.max(0.5, len - delay)} idx={idx} />
        </div>
      </div>
    </div>
  );
};

// ---------- dispatcher ----------
export const CollageBeat: React.FC<{ g: CollageGraphic; accent: string; len: number }> = ({ g, accent, len }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const panels = (g.panels || []).slice(0, 6);
  if (!panels.length) return null;
  const layout: CollageLayoutName = g.layout && ['hero', 'mosaic', 'strip', 'scatter'].includes(g.layout) ? g.layout : 'hero';
  const rects = rectsFor(layout, panels.length);
  // After the cards land, a soft spotlight walks from panel to panel so a long beat keeps moving.
  const intro = 0.08 + panels.length * 0.12 + 0.7;
  const t = frame / fps;
  const n = panels.length;
  const every = Math.max(1.3, Math.min(2.4, Math.max(1.2, len - intro) / Math.max(1, n)));
  const pos = t > intro ? ((t - intro) / every) % n : -n;
  const focusFor = (i: number) => {
    if (t <= intro) return 0;
    let d = Math.abs(pos - i);
    d = Math.min(d, n - d);
    return Math.max(0, 1 - d);
  };
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: AREA.x, top: AREA.y, width: AREA.w, height: AREA.h }}>
        {panels.map((p, i) => (
          <CollageCard key={i} panel={p} rect={rects[i]} idx={i} accent={accent} len={len} focus={focusFor(i)} />
        ))}
      </div>
    </AbsoluteFill>
  );
};
