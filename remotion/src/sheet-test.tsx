// Contact sheets for the prompt-mode kit. SheetGraphics shows the graphics; SheetCuts shows every cut with its sound.
import React from "react";
import { AbsoluteFill, Composition, Sequence, interpolate, registerRoot, useCurrentFrame } from "remotion";
import { Audio } from "@remotion/media";
import { Burst, FlashCut, GlitchCut, GreenStage, IconBadge, IrisWipe, NatureOccluder, OccluderWipe,
  SHAPE_KINDS, Shape, StatPop, TextBubble, WhipPan, ZoomThrough } from "./promptmode/kit";

import { FitText, MaskReveal, Typewriter, WordPop } from "./promptmode/text";
import { Captions } from "./promptmode/captions";

const COLORS = ["#ffd400", "#ff4d6d", "#ffffff", "#7c4dff", "#ff9100"];
const ICON_NAMES = ["arrow-right", "bell", "brain", "camera", "check", "clock", "coins", "crown",
  "dollar-sign", "eye", "flame", "globe", "heart", "lightbulb", "lock", "mic", "music", "play",
  "rocket", "shield", "skull", "star", "target", "thumbs-up", "trending-up", "trophy", "x", "zap"];

const Label: React.FC<{ text: string; x: number; y: number; size?: number }> = ({ text, x, y, size = 40 }) => (
  <div style={{ position: "absolute", left: x - 200, width: 400, top: y, textAlign: "center", color: "#ffffff",
    fontSize: size, fontWeight: 700, fontFamily: "sans-serif" }}>{text}</div>
);

const ShapesScreen: React.FC = () => (
  <GreenStage>
    {SHAPE_KINDS.map((k, i) => {
      const x = 190 + 350 * (i % 3), y = 300 + 340 * Math.floor(i / 3);
      return (
        <React.Fragment key={k}>
          <Shape kind={k} x={x} y={y} size={240} color={COLORS[i % COLORS.length]} outline="#111111" from={i * 3} />
          <Label text={k} x={x} y={y + 170} />
        </React.Fragment>
      );
    })}
  </GreenStage>
);

const IconsScreen: React.FC = () => (
  <GreenStage>
    {ICON_NAMES.map((n, i) => {
      const x = 135 + 270 * (i % 4), y = 160 + 270 * Math.floor(i / 4);
      return (
        <React.Fragment key={n}>
          <IconBadge name={n} x={x} y={y} size={170} fill={COLORS[i % COLORS.length]} from={i * 2} />
          <Label text={n} x={x} y={y + 100} size={28} />
        </React.Fragment>
      );
    })}
  </GreenStage>
);

const RecipesScreen: React.FC = () => (
  <GreenStage>
    <TextBubble text="No way!" x={540} y={380} tail="left" from={0} />
    <StatPop value={1000000} prefix="$" label="made in one year" icon="trending-up" x={540} y={1050} from={10} />
    <Burst x={540} y={1050} from={40} />
    <IconBadge name="trophy" x={540} y={1700} size={240} from={20} />
  </GreenStage>
);

const SheetGraphics: React.FC = () => (
  <AbsoluteFill>
    <Sequence from={0} durationInFrames={60}><ShapesScreen /></Sequence>
    <Sequence from={60} durationInFrames={80}><IconsScreen /></Sequence>
    <Sequence from={140} durationInFrames={100}><RecipesScreen /></Sequence>
  </AbsoluteFill>
);

type Kind = "iris" | "whip" | "flash" | "zoom" | "glitch" | "rock";

const SOUND: Record<Kind, string> = {
  iris: "page-turn", whip: "whip", flash: "shutter-modern", zoom: "whoosh", glitch: "switch", rock: "whoosh",
};

const Box: React.FC<{ label: string; bg: string; fg: string }> = ({ label, bg, fg }) => (
  <AbsoluteFill style={{ backgroundColor: bg, alignItems: "center", justifyContent: "center" }}>
    <div style={{ width: 420, height: 420, borderRadius: 210, backgroundColor: fg, marginBottom: 120 }} />
    <div style={{ color: fg, fontSize: 160, fontWeight: 900, fontFamily: "sans-serif" }}>{label}</div>
  </AbsoluteFill>
);

const CutDemo: React.FC<{ kind: Kind }> = ({ kind }) => {
  const f = useCurrentFrame();
  const progress = interpolate(f, [15, 27], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const from = <Box label={`${kind} A`} bg="#111111" fg="#ffd400" />;
  const to = <Box label={`${kind} B`} bg="#0b6e4f" fg="#ffffff" />;
  let body: React.ReactNode;
  if (kind === "iris") body = <IrisWipe from={from} to={to} progress={progress} />;
  else if (kind === "whip") body = <WhipPan from={from} to={to} progress={progress} />;
  else if (kind === "flash") body = <FlashCut from={from} to={to} progress={progress} />;
  else if (kind === "zoom") body = <ZoomThrough from={from} to={to} progress={progress} />;
  else if (kind === "glitch") body = <GlitchCut from={from} to={to} progress={progress} />;
  else body = <OccluderWipe from={from} to={to} progress={progress} occluder={<NatureOccluder kind="rock" />} />;
  return (
    <AbsoluteFill>
      {body}
      <Sequence from={13}><Audio src={`https://remotion.media/${SOUND[kind]}.wav`} volume={0.5} /></Sequence>
    </AbsoluteFill>
  );
};

const KINDS: Kind[] = ["iris", "whip", "flash", "zoom", "glitch", "rock"];

const SheetCuts: React.FC = () => (
  <AbsoluteFill>
    {KINDS.map((k, i) => (
      <Sequence key={k} from={i * 45} durationInFrames={45}><CutDemo kind={k} /></Sequence>
    ))}
  </AbsoluteFill>
);

const SheetText: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#111111" }}>
    <Sequence from={0} durationInFrames={70}>
      <FitText text="The Great Depression Wiped Out Almost Everything Americans Owned in Just Four Years" />
    </Sequence>
    <Sequence from={70} durationInFrames={70}>
      <WordPop text="Nobody saw the crash coming" mark={["crash"]} />
    </Sequence>
    <Sequence from={140} durationInFrames={70}>
      <Typewriter text="why did the market fall in 1929?" />
    </Sequence>
    <Sequence from={210} durationInFrames={70}>
      <MaskReveal lines={["BLACK", "TUESDAY"]} />
    </Sequence>
  </AbsoluteFill>
);

const SheetCaptions: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#111111" }}>
    <Captions text="Nobody saw the crash coming, and by Tuesday it was too late." from={10} dur={120} />
  </AbsoluteFill>
);

registerRoot(() => (
  <>
    <Composition id="SheetCaptions" component={SheetCaptions} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="SheetText" component={SheetText} durationInFrames={280} fps={30} width={1080} height={1920} />
    <Composition id="SheetGraphics" component={SheetGraphics} durationInFrames={240} fps={30} width={1080} height={1920} />
    <Composition id="SheetCuts" component={SheetCuts} durationInFrames={270} fps={30} width={1080} height={1920} />
  </>
));
