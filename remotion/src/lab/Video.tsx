// Prompt-lab video 1: "Why you never see your own eyes move". Written from lab/PROMPT.md.
import React from 'react';
import { AbsoluteFill, Easing, interpolate, random, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { loadFont as loadHead } from '@remotion/google-fonts/ArchivoBlack';
import { loadFont as loadBody } from '@remotion/google-fonts/SpaceGrotesk';

const HEAD = loadHead('normal', { weights: ['400'], subsets: ['latin'] }).fontFamily;
const BODY = loadBody('normal', { weights: ['500', '700'], subsets: ['latin'] }).fontFamily;
const INK = '#07080C', PAPER = '#F3EBDD', RED = '#FF4D2E', DIM = 'rgba(243,235,221,0.16)';
const clamp = { extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const };
const smooth = Easing.bezier(0.76, 0, 0.18, 1);
const ramp = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], { ...clamp, easing: smooth });
// value that travels between keyframes [frame, value] with easing on every leg
const path = (f: number, k: number[][]) => interpolate(f, k.map((p) => p[0]), k.map((p) => p[1]), { ...clamp, easing: smooth });

const TARGETS = [[220, 520], [860, 640], [300, 1330], [820, 1250], [560, 600], [180, 980], [900, 1000]];
const JUMPS = TARGETS.map((_, i) => 168 + i * 17);

const gazeAt = (f: number): [number, number] => {
  if (f >= 150 && f < 300) {
    let i = -1;
    JUMPS.forEach((t, n) => { if (f >= t) i = n; });
    if (i < 0) return [0, 0];
    const prev = i ? TARGETS[i - 1] : [540, 960];
    const p = ramp(f, JUMPS[i], JUMPS[i] + 4);
    const x = prev[0] + (TARGETS[i][0] - prev[0]) * p, y = prev[1] + (TARGETS[i][1] - prev[1]) * p;
    return [(x - 540) / 380, (y - 960) / 520];
  }
  if (f >= 300 && f < 450) return [Math.floor((f - 300) / 30) % 2 ? 0.8 : -0.8, 0];
  if (f >= 450 && f < 600) return [Math.floor((f - 462) / 28) % 2 ? 0.75 : -0.75, 0];
  return [path(f, [[0, -0.7], [38, -0.7], [58, 0], [600, 0.5], [632, 0]]), 0];
};

const Eye: React.FC<{ id: string; w: number; open: number; gaze: [number, number]; pupil: number; frame: number }> = ({ id, w, open, gaze, pupil, frame }) => {
  const h = 330 * open;
  const lid = `M -500 0 C -300 ${-h} 300 ${-h} 500 0 C 300 ${h} -300 ${h} -500 0 Z`;
  const ix = gaze[0] * 190, iy = gaze[1] * 70;
  return (
    <svg width={w} height={w * 0.8} viewBox="-540 -432 1080 864" style={{ overflow: 'visible' }}>
      <defs>
        <clipPath id={id + 'c'}><path d={lid} /></clipPath>
        <radialGradient id={id + 's'}><stop offset="0.45" stopColor={PAPER} /><stop offset="1" stopColor="#6F6a66" /></radialGradient>
        <radialGradient id={id + 'i'}><stop offset="0.25" stopColor="#2a0904" /><stop offset="0.6" stopColor={RED} /><stop offset="0.92" stopColor="#8E1F10" /><stop offset="1" stopColor="#230806" /></radialGradient>
      </defs>
      <g clipPath={`url(#${id}c)`}>
        <rect x={-540} y={-432} width={1080} height={864} fill={`url(#${id}s)`} />
        <g transform={`translate(${ix} ${iy})`}>
          <circle r={218} fill={`url(#${id}i)`} />
          {Array.from({ length: 110 }, (_, i) => {
            const a = (i / 110) * Math.PI * 2, r0 = 90 + random('a' + i) * 40, r1 = 150 + random('b' + i) * 60;
            return <line key={i} x1={Math.cos(a) * r0} y1={Math.sin(a) * r0} x2={Math.cos(a + 0.04) * r1} y2={Math.sin(a + 0.04) * r1} stroke={i % 3 ? '#FFB08F' : '#3a0b05'} strokeWidth={3} opacity={0.55} />;
          })}
          <circle r={88 * pupil + Math.sin(frame / 11) * 4} fill={INK} />
          <circle cx={-58} cy={-66} r={34} fill="#fff" opacity={0.92} />
          <circle cx={52} cy={50} r={12} fill="#fff" opacity={0.5} />
        </g>
      </g>
      <path d={lid} fill="none" stroke={PAPER} strokeWidth={10} />
      {Array.from({ length: 13 }, (_, i) => {
        const t = 0.1 + (i / 12) * 0.8, u = 1 - t;
        const x = -500 * u * u * u - 900 * u * u * t + 900 * u * t * t + 500 * t * t * t, y = -h * 3 * u * t;
        const dx = (t - 0.5) * 120;
        return <path key={i} d={`M ${x} ${y} q ${dx * 0.3} -48 ${dx} -78`} fill="none" stroke={PAPER} strokeWidth={7} strokeLinecap="round" opacity={0.85} />;
      })}
    </svg>
  );
};

const Line: React.FC<{ from: number; to: number; text: string; hot: string; top: number; size?: number }> = ({ from, to, text, hot, top, size = 88 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (f < from || f > to) return null;
  const out = ramp(f, to - 12, to);
  return (
    <div style={{ position: 'absolute', top, left: 80, right: 80, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: size * 0.26, opacity: 1 - out, transform: `translateY(${-40 * out}px)` }}>
      {text.split(' ').map((w, i) => {
        const s = spring({ frame: f - from - i * 4, fps, config: { damping: 16, stiffness: 120 } });
        return (
          <span key={i} style={{ display: 'inline-block', overflow: 'hidden', padding: '0 4px 10px' }}>
            <span style={{ display: 'inline-block', fontFamily: HEAD, fontSize: size, lineHeight: 1.08, color: hot.split(' ').includes(w) ? RED : PAPER, transform: `translateY(${(1 - s) * 115}%) rotate(${(1 - s) * 6}deg)`, textShadow: `0 8px 30px ${INK}` }}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};

const Backdrop: React.FC<{ f: number }> = ({ f }) => (
  <AbsoluteFill style={{ background: `radial-gradient(70% 45% at 50% ${48 + Math.sin(f / 90) * 4}%, #1b1620 0%, ${INK} 75%)` }}>
    <svg width={1080} height={1920}>
      {[0, 1, 2, 3, 4, 5].map((i) => <circle key={i} cx={540} cy={960} r={((f * 1.6 + i * 190) % 1140) + 120} fill="none" stroke={PAPER} strokeWidth={1.5} opacity={0.07 * (1 - ((f * 1.6 + i * 190) % 1140) / 1140)} />)}
      {Array.from({ length: 90 }, (_, i) => {
        const z = 0.3 + random('z' + i);
        return <circle key={i} cx={random('x' + i) * 1080} cy={(random('y' + i) * 1920 + f * z * 0.7) % 1920} r={z * 2.4} fill={PAPER} opacity={0.1 + z * 0.18} />;
      })}
    </svg>
  </AbsoluteFill>
);

const Jumps: React.FC<{ f: number }> = ({ f }) => {
  const op = ramp(f, 150, 168) * (1 - ramp(f, 286, 300));
  const pts = [[540, 960], ...TARGETS];
  const count = Math.min(3, 1 + Math.floor(Math.max(0, f - 168) / 17));
  return (
    <AbsoluteFill style={{ opacity: op }}>
      <svg width={1080} height={1920}>
        {TARGETS.map(([x, y], i) => {
          const hit = ramp(f, JUMPS[i], JUMPS[i] + 5);
          return (
            <g key={i}>
              <line x1={pts[i][0]} y1={pts[i][1]} x2={pts[i][0] + (x - pts[i][0]) * hit} y2={pts[i][1] + (y - pts[i][1]) * hit} stroke={RED} strokeWidth={5} strokeDasharray="2 16" strokeLinecap="round" opacity={hit ? 0.9 : 0} />
              <circle cx={x} cy={y} r={18 + 70 * ramp(f, JUMPS[i], JUMPS[i] + 16)} fill="none" stroke={RED} strokeWidth={4} opacity={hit * (1 - ramp(f, JUMPS[i] + 8, JUMPS[i] + 24))} />
              <circle cx={x} cy={y} r={11} fill={hit ? RED : PAPER} opacity={hit ? 1 : 0.35} />
            </g>
          );
        })}
      </svg>
      <div style={{ position: 'absolute', top: 1450, width: '100%', textAlign: 'center', fontFamily: HEAD, fontSize: 190, color: RED, opacity: ramp(f, 168, 176) }}>
        {count}<span style={{ fontFamily: BODY, fontWeight: 700, fontSize: 52, color: PAPER, marginLeft: 24 }}>per second</span>
      </div>
    </AbsoluteFill>
  );
};

const Strip: React.FC<{ f: number }> = ({ f }) => {
  const op = ramp(f, 300, 318) * (1 - ramp(f, 436, 450));
  const slide = interpolate(f, [300, 450], [160, -520], clamp);
  return (
    <AbsoluteFill style={{ opacity: op }}>
      <div style={{ position: 'absolute', top: 1170, left: slide, display: 'flex', gap: 26, padding: 26, borderTop: `3px solid ${DIM}`, borderBottom: `3px solid ${DIM}` }}>
        {Array.from({ length: 7 }, (_, i) => {
          const blurred = i % 2 === 1;
          const drop = blurred ? ramp(f, 345 + i * 9, 372 + i * 9) : 0;
          return (
            <div key={i} style={{ width: 210, height: 290, borderRadius: 18, overflow: 'hidden', position: 'relative', background: '#15131a', border: `4px solid ${blurred ? RED : PAPER}`, transform: `translateY(${drop * 300}px) rotate(${drop * (i % 4 === 1 ? -17 : 14)}deg)`, opacity: 1 - drop * 0.92 }}>
              <div style={{ position: 'absolute', inset: 0, filter: blurred ? 'blur(16px)' : 'none' }}>
                <div style={{ position: 'absolute', left: 40 + i * 9, top: 50, width: 90, height: 90, borderRadius: 99, background: RED, transform: `scaleX(${blurred ? 2.4 : 1})` }} />
                <div style={{ position: 'absolute', left: -20, bottom: -30, width: 260, height: 120, borderRadius: '50%', background: PAPER, transform: `scaleX(${blurred ? 1.8 : 1})` }} />
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Video: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const born = spring({ frame: f - 6, fps, config: { damping: 18, stiffness: 70 } });
  // the single hero eye: size, height and openness travel through all five scenes
  const w = path(f, [[0, 1000], [145, 940], [175, 560], [295, 560], [320, 620], [440, 620], [470, 440], [590, 440], [625, 960], [719, 1120]]);
  const y = path(f, [[0, 1000], [145, 1000], [175, 960], [295, 960], [320, 760], [440, 760], [470, 900], [590, 900], [625, 960]]);
  const twin = ramp(f, 450, 480) * (1 - ramp(f, 588, 620));
  const blink = (t: number) => 1 - 0.96 * Math.max(0, 1 - Math.abs(f - t) / 5);
  const open = born * blink(112) * blink(300) * blink(600) * (1 - 0.97 * ramp(f, 668, 704));
  const gaze = gazeAt(f);
  const pupil = path(f, [[0, 1.4], [60, 0.9], [130, 1.1], [620, 0.9], [690, 1.35]]);
  const roll = Math.sin(f / 75) * 1.2;
  const smear = f >= 300 && f < 450 && (f - 300) % 30 < 5 && f > 305;
  return (
    <AbsoluteFill style={{ backgroundColor: INK }}>
      <Backdrop f={f} />
      <AbsoluteFill style={{ transform: `scale(${1 + 0.05 * Math.sin(f / 130)}) rotate(${roll}deg)` }}>
        <Jumps f={f} />
        {[-1, 1].map((side) => (side === 1 && twin < 0.01 ? null : (
          <div key={side} style={{ position: 'absolute', left: 540 - w / 2 + (side === -1 ? -255 : 255) * twin, top: y - w * 0.4, filter: `drop-shadow(0 40px 70px rgba(0,0,0,0.7)) blur(${smear ? 14 : 0}px)`, opacity: side === 1 ? twin : 1 }}>
            <Eye id={'e' + side} w={w} open={open} gaze={gaze} pupil={pupil} frame={f} />
          </div>
        )))}
        <Strip f={f} />
        <div style={{ position: 'absolute', top: 560, left: 70, right: 70, height: 720, borderRadius: 400, border: `6px solid ${PAPER}`, opacity: 0.5 * twin, transform: `scale(${0.85 + 0.15 * twin})`, overflow: 'hidden' }}>
          <div style={{ position: 'absolute', top: -200, left: interpolate(f, [480, 590], [-300, 1100], clamp), width: 120, height: 1100, background: DIM, transform: 'rotate(18deg)' }} />
        </div>
      </AbsoluteFill>
      <Line from={22} to={148} top={330} text="Your brain is hiding things from you." hot="hiding" />
      <Line from={154} to={298} top={260} text="Your eyes jump three times a second" hot="jump three" size={80} />
      <Line from={308} to={448} top={290} text="Your brain turns the blur way down" hot="blur down" />
      <Line from={458} to={598} top={290} text="Look from one eye to the other" hot="eye other" />
      <Line from={512} to={598} top={1400} text="in a mirror" hot="mirror" size={72} />
      <Line from={612} to={720} top={300} text="You will never catch them moving." hot="never" />
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.65) 100%)' }} />
      <AbsoluteFill style={{ background: INK, opacity: ramp(f, 704, 719) }} />
    </AbsoluteFill>
  );
};
