import React, {useMemo} from 'react';
import {AbsoluteFill, Composition, Easing, OffthreadVideo, interpolate, registerRoot, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {CalculateMetadataFunction} from 'remotion';

type Word = {w: string; start: number; end: number; emph?: boolean};
type Cut = {out_start: number; out_end: number};
type CapLook = {maxWords: number; fontSize: number; uppercase: boolean; color: string; active: string; stroke: string; y: number; breakGap: number};
type ZoomLook = {enabled: boolean; scale: number; minHold: number; holdMin: number; ease: number};
type Look = {captions: CapLook; zoom: ZoomLook};
type Props = {src: string; words: Word[]; cuts: Cut[]; duration: number; fps: number; width: number; height: number; focusX: number; look?: {captions?: Partial<CapLook>; zoom?: Partial<ZoomLook>}};
type ZEv = {t: number; level: number; snap: boolean};
type Item = {t: number; kind: 'cut' | 'emph' | 'end'};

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

const TalkingHead: React.FC<Props> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const look = mergeLook(p.look);
  const chunks = useMemo(() => buildChunks(mergeTokens(p.words), look.captions), [p.words, p.look]);
  const events = useMemo(() => buildZoom(p.words, p.cuts, look.zoom), [p.words, p.cuts, p.look]);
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
  const fx = p.focusX * 100;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{overflow: 'hidden'}}>
        <OffthreadVideo src={staticFile(p.src)} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: fx + '% 50%', transform: 'scale(' + zoom + ')', transformOrigin: fx + '% 42%'}} />
      </AbsoluteFill>
      <Captions chunks={chunks} c={look.captions} />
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
