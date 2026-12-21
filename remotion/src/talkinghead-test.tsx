import React, {useMemo} from 'react';
import {AbsoluteFill, Composition, Easing, Img, OffthreadVideo, interpolate, registerRoot, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {CalculateMetadataFunction} from 'remotion';

type Word = {w: string; start: number; end: number; emph?: boolean};
type Cut = {out_start: number; out_end: number};
type CapLook = {maxWords: number; fontSize: number; uppercase: boolean; color: string; active: string; stroke: string; y: number; breakGap: number};
type ZoomLook = {enabled: boolean; scale: number; minHold: number; holdMin: number; ease: number};
type Look = {captions: CapLook; zoom: ZoomLook};
type ZEv = {t: number; level: number; snap: boolean};
type Fx = {t: number; type: 'whip' | 'flash'; dir: number};
type Depth = {start: number; end: number; startFrame: number; frames: number; text: string};
type Item = {t: number; kind: 'cut' | 'emph' | 'end'};
type Props = {src: string; words: Word[]; cuts: Cut[]; duration: number; fps: number; width: number; height: number; focusX: number; zoomEvents?: ZEv[]; fx?: Fx[]; depth?: Depth[]; look?: {captions?: Partial<CapLook>; zoom?: Partial<ZoomLook>}};

const FONT = '"Liberation Sans", "DejaVu Sans", Arial, sans-serif';

const DEFAULT_LOOK: Look = {
  captions: {maxWords: 3, fontSize: 92, uppercase: true, color: '#FFFFFF', active: '#FFE14D', stroke: '#000000', y: 0.66, breakGap: 0.35},
  zoom: {enabled: true, scale: 1.1, minHold: 3.0, holdMin: 1.4, ease: 8},
};

const DEFAULTS: Props = {src: 'th/tight.mp4', words: [], cuts: [], duration: 5, fps: 30, width: 1080, height: 1920, focusX: 0.5};

const mergeLook = (l?: Props['look']): Look => ({
  captions: {...DEFAULT_LOOK.captions, ...((l && l.captions) || {})},
  zoom: {...DEFAULT_LOOK.zoom, ...((l && l.zoom) || {})},
});

const mergeTokens = (words: Word[]): Word[] => {
  const out: Word[] = [];
  words.forEach((w) => {
    const prev = out[out.length - 1];
    if (prev && /^[-'\u2019]/.test(w.w)) {
      prev.w = prev.w + w.w;
      prev.end = w.end;
      prev.emph = prev.emph || w.emph;
    } else {
      out.push({...w});
    }
  });
  return out;
};

const buildChunks = (words: Word[], c: CapLook): Word[][] => {
  const chunks: Word[][] = [];
  let cur: Word[] = [];
  words.forEach((w) => {
    const prev = cur[cur.length - 1];
    if (prev && (cur.length >= c.maxWords || /[.!?,;:]$/.test(prev.w) || w.start - prev.end > c.breakGap)) {
      chunks.push(cur);
      cur = [];
    }
    cur.push(w);
  });
  if (cur.length) chunks.push(cur);
  return chunks;
};

const buildZoom = (words: Word[], cuts: Cut[], z: ZoomLook): ZEv[] => {
  const items: Item[] = [];
  cuts.forEach((c, i) => { if (i > 0) items.push({t: c.out_start, kind: 'cut'}); });
  words.forEach((w) => {
    if (w.emph) items.push({t: Math.max(0, w.start - 0.05), kind: 'emph'});
    if (/[.!?]$/.test(w.w)) items.push({t: w.end + 0.08, kind: 'end'});
  });
  items.sort((a, b) => a.t - b.t);
  const ev: ZEv[] = [];
  let level = 1;
  let lastT = -99;
  const push = (t: number, l: number, snap: boolean) => {
    ev.push({t, level: l, snap});
    level = l;
    lastT = t;
  };
  items.forEach((it) => {
    if (it.kind === 'cut') {
      if (it.t - lastT >= z.minHold) push(it.t, level === 1 ? z.scale : 1, true);
    } else if (it.kind === 'emph') {
      if (level === 1 && it.t - lastT >= z.minHold) push(it.t, z.scale, false);
    } else {
      if (level > 1 && it.t - lastT >= z.holdMin) push(it.t, 1, false);
    }
  });
  return ev;
};

const buildCallouts = (words: Word[]): Word[] => {
  const out: Word[] = [];
  let last = -99;
  words.forEach((w) => {
    if (/[0-9$%]/.test(w.w) && w.start - last >= 8 && out.length < 4) {
      out.push(w);
      last = w.start;
    }
  });
  return out;
};

const Captions: React.FC<{chunks: Word[][]; c: CapLook}> = ({chunks, c}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  let idx = -1;
  for (let i = 0; i < chunks.length; i++) {
    const ch = chunks[i];
    const nextStart = i + 1 < chunks.length ? chunks[i + 1][0].start : Infinity;
    const end = Math.min(nextStart, ch[ch.length - 1].end + 0.35);
    if (t >= ch[0].start && t < end) { idx = i; break; }
  }
  const chunk = idx >= 0 ? chunks[idx] : null;
  const pop = spring({frame: frame - Math.round((chunk ? chunk[0].start : 0) * fps), fps, config: {damping: 11, stiffness: 220, mass: 0.6}, durationInFrames: 10});
  if (!chunk) return null;
  let a = 0;
  chunk.forEach((w, i) => { if (t >= w.start) a = i; });
  const fs = c.fontSize * (width / 1080);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: height * c.y, display: 'flex', justifyContent: 'center', padding: '0 ' + 56 * (width / 1080) + 'px', transform: 'scale(' + (0.82 + 0.18 * pop) + ')', transformOrigin: '50% 50%'}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: fs * 0.12 + 'px ' + fs * 0.4 + 'px', fontFamily: FONT, fontWeight: 900, fontSize: fs, lineHeight: 1.05, textAlign: 'center'}}>
        {chunk.map((w, i) => {
          const txt = w.w.replace(/[.,;:!?]+$/, '');
          return (
            <span key={i} style={{color: i === a ? c.active : c.color, display: 'inline-block', transform: i === a ? 'scale(1.1)' : 'scale(1)', WebkitTextStroke: fs * 0.09 + 'px ' + c.stroke, paintOrder: 'stroke fill', textShadow: '0 ' + fs * 0.06 + 'px ' + fs * 0.12 + 'px rgba(0,0,0,0.6)'}}>
              {c.uppercase ? txt.toUpperCase() : txt}
            </span>
          );
        })}
      </div>
    </div>
  );
};

const Callout: React.FC<{words: Word[]}> = ({words}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const w = words.find((x) => t >= x.start - 0.05 && t < x.start + 1.5);
  const s = spring({frame: frame - Math.round(((w ? w.start : 0) - 0.05) * fps), fps, config: {damping: 9, stiffness: 200, mass: 0.7}, durationInFrames: 12});
  if (!w) return null;
  const fs = 120 * (width / 1080);
  const fade = interpolate(t, [w.start + 1.2, w.start + 1.5], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: height * 0.14, display: 'flex', justifyContent: 'center', opacity: fade}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: fs, color: '#111111', background: '#FFE14D', padding: fs * 0.12 + 'px ' + fs * 0.35 + 'px', borderRadius: fs * 0.25, transform: 'rotate(-3deg) scale(' + (0.5 + 0.5 * s) + ')', boxShadow: '0 ' + fs * 0.1 + 'px ' + fs * 0.3 + 'px rgba(0,0,0,0.45)'}}>
        {w.w.replace(/[.,;:!?]+$/, '')}
      </div>
    </div>
  );
};

const DepthText: React.FC<{text: string; local: number; total: number}> = ({text, local, total}) => {
  const {fps, width, height} = useVideoConfig();
  const s = spring({frame: local, fps, config: {damping: 13, stiffness: 140, mass: 0.8}, durationInFrames: 14});
  const opIn = interpolate(local, [0, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const opOut = interpolate(local, [total - 7, total - 1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const n = Math.max(3, text.length);
  const fs = Math.max(70 * (width / 1080), Math.min((width * 0.92) / (n * 0.62), height * 0.16));
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: height * 0.17, display: 'flex', justifyContent: 'center', opacity: Math.min(opIn, opOut) * 0.96}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: fs, lineHeight: 1, color: '#FFFFFF', whiteSpace: 'nowrap', letterSpacing: -fs * 0.03, transform: 'scale(' + (0.78 + 0.22 * s) + ')', textShadow: '0 ' + fs * 0.08 + 'px ' + fs * 0.25 + 'px rgba(0,0,0,0.5)'}}>
        {text}
      </div>
    </div>
  );
};

const TalkingHead: React.FC<Props> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const look = mergeLook(p.look);
  const chunks = useMemo(() => buildChunks(mergeTokens(p.words), look.captions), [p.words, p.look]);
  const callouts = useMemo(() => buildCallouts(p.words), [p.words]);
  const events = useMemo(() => p.zoomEvents || buildZoom(p.words, p.cuts, look.zoom), [p.words, p.cuts, p.look, p.zoomEvents]);
  let zoom = 1;
  if (look.zoom.enabled) {
    let k = -1;
    for (let i = 0; i < events.length; i++) {
      if (events[i].t <= t) k = i;
      else break;
    }
    if (k >= 0) {
      const cur = events[k];
      const prevLevel = k > 0 ? events[k - 1].level : 1;
      if (cur.snap) {
        zoom = cur.level;
      } else {
        const since = (t - cur.t) * fps;
        const e = interpolate(since, [0, look.zoom.ease], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
        zoom = prevLevel + (cur.level - prevLevel) * e;
      }
    }
  }
  const vcfg = useVideoConfig();
  let blur = 0;
  let shiftX = 0;
  let bump = 0;
  let flash = 0;
  (p.fx || []).forEach((e) => {
    if (e.type === 'whip') {
      const pr = (t - (e.t - 0.14)) / 0.28;
      if (pr >= 0 && pr <= 1) {
        const sn = Math.sin(Math.PI * pr);
        blur = Math.max(blur, 18 * sn);
        bump = Math.max(bump, 0.07 * sn);
        shiftX = e.dir * 130 * (vcfg.width / 1080) * (pr < 0.5 ? pr * 2 : -(1 - pr) * 2);
      }
    } else if (e.type === 'flash') {
      const dd = t - e.t;
      if (dd >= -0.04 && dd < 0) flash = Math.max(flash, 0.85 * (1 + dd / 0.04));
      if (dd >= 0 && dd <= 0.22) flash = Math.max(flash, 0.85 * (1 - dd / 0.22));
    }
  });
  const fx0 = p.focusX * 100;
  const dw = (p.depth || []).find((d) => frame >= d.startFrame && frame < d.startFrame + d.frames) || null;
  const cutSrc = dw ? 'th/cut/f_' + ('00000' + frame).slice(-5) + '.png' : '';
  const vstyle = {width: '100%', height: '100%', objectFit: 'cover' as const, objectPosition: fx0 + '% 50%', transform: 'scale(' + zoom + ')', transformOrigin: fx0 + '% 42%'};
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: 'translateX(' + shiftX + 'px) scale(' + (1 + bump) + ')', filter: blur > 0.3 ? 'blur(' + blur + 'px)' : undefined}}>
        <AbsoluteFill style={{overflow: 'hidden'}}>
          <OffthreadVideo src={staticFile(p.src)} style={vstyle} />
        </AbsoluteFill>
        {dw ? <DepthText text={dw.text} local={frame - dw.startFrame} total={dw.frames} /> : null}
        {dw ? (
          <AbsoluteFill style={{overflow: 'hidden'}}>
            <Img src={staticFile(cutSrc)} style={vstyle} />
          </AbsoluteFill>
        ) : null}
      </AbsoluteFill>
      {flash > 0.01 ? <AbsoluteFill style={{background: '#FFFFFF', opacity: flash}} /> : null}
      <Captions chunks={chunks} c={look.captions} />
      <Callout words={callouts} />
    </AbsoluteFill>
  );
};

const calc: CalculateMetadataFunction<Props> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(props.duration * props.fps)),
  fps: props.fps,
  width: props.width,
  height: props.height,
});

registerRoot(() => (
  <Composition id="TalkingHead" component={TalkingHead} durationInFrames={150} fps={30} width={1080} height={1920} defaultProps={DEFAULTS} calculateMetadata={calc} />
));
