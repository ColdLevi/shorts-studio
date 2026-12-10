# This video is a dark-sketch explainer (16:9, 1920x1080)

Ignore any earlier line that says vertical, portrait, 1080x1920 or phone UI. This video is landscape 16:9 for YouTube and looks like a calm engineer telling a story about a system under stress: black canvas, hand-sketched diagrams that grow one piece at a time, terminal receipts, red stamps when something fails, one small deadpan doodle character. Do NOT use Terrain, Forest, Meadow, Snowfall, Globe, DepthPhoto, 3D, gradients or photos in this style.

## Rules of the genre
1. One idea per scene. Hard cuts between scenes (plain `<Sequence>`s, no TransitionSeries, no fades except to black after the last verdict).
2. An element appears when the narration first names it. Nothing exists before it is mentioned, and the order on screen follows the order of the spoken line. Spread the `at` times across the spoken line: `const t0 = s.speakFrom / 30, T = s.speakFor / 30;` then reveal at `t0 + T * 0.1`, `t0 + T * 0.4` and so on.
3. Numbers over adjectives: concrete figures (1,500 machines, 10%, 41 ms), never "very fast". Every arrow gets a handwritten label, every failure a red stamp, every claim a terminal receipt.
4. Oversimplify, then confess: one on-screen note or spoken sentence that says what was simplified.
5. Dry humour only: at most one doodle per scene, in a corner. No exclamation marks, no hype words.
6. Limits per scene: 8 nodes, 6 arrows, 6 notes, 1 terminal, 1 doodle. At most 2 things animating at once.
7. Story spine for the 4 to 8 lines: (1) hook: a stakes question, (2) why the naive way breaks, (3) meet the parts, (4) the mechanism, (5) a failure with a red stamp, (6) the fix, a receipt with real-looking numbers, (7) the trade-off ledger (what you lose, what you get) plus a one-line verdict. Titles are short, sentence case, with one accent word.
8. Colour is a contract (the kit applies it): green = healthy or terminal, red = failure only, yellow = metadata or money in motion, teal = bulk data, white = structure.
9. Something must always move a little while the voice speaks: wrap each scene in `<SkCam to={{ x: 650, y: 366, s: 1.04 }} dur={sceneSeconds}>` (a slow push) and keep the doodle in view when there is one. Resting beats between reveals are fine up to 2 seconds.
10. Text is Archivo Black for titles (one per scene), handwriting for notes, mono for labels. Never write your own CSS boxes, cards or pixel borderRadius: use the kit pieces.

## Kit (import from "./kit"). All positions are in a 1280x720 design space, scaled to the video automatically. Times are in seconds from the start of the scene.
- `<Sketch>`: wrapper with the black canvas. Every scene is `<Sequence ...><Sketch>...</Sketch></Sequence>`.
- `<SkCam to={{x,y,s}} from? at? dur?>`: camera over the design space. Use for the slow push and for panning to a new area.
- `<SkTitle text sub? kicker? at? x? y? size? w?>`: "*word*" in the text is red, "[[word]]" is a white highlight box. size 44 to 80.
- `<SkNode x y name sub? at? w? h? kind? bar? tag? deadAt? deadText? color?>`: machine box; kind "node" | "master" | "client". `bar={{ from, to, at, dur, total? }}` fills or drains the chunk strip. `deadAt` stamps it dead.
- `<SkArrow from=[x,y] to=[x,y] at? dur? bend? color? dashed? label={{ x, y, text, color? }}>`: draws itself, label appears when done. Colours: "#f2f2f2" structure, "#23e04e" healthy data, "#2dd4bf" bulk data, "#fbbc05" metadata, "#ff3b30" danger.
- `<SkPacket from to bend? at? dur? color?>`: a dot travelling the same curve as an arrow (use the same from/to/bend). Repeat with staggered `at` for traffic.
- `<SkNote x y text at? color? size? rot? w? font?>`: handwriting, "\n" for line breaks, "*word*" turns yellow.
- `<SkTerminal x y w h title lines at? cps?>`: lines = `{ k: "cmd"|"out"|"red"|"yel"|"grn"|"wht", t: string }`, typed in order.
- `<SkStamp x y text? at?>`: red X with an optional chip.
- `<SkLedger lose=[...] get=[...] verdict? at? y?>`: the trade-off scene (3 rows each side).
- `<SkDoodle x y mood? at? label?>`: mood "calm" | "worried" | "dead".
Safe areas: keep everything inside x 60 to 1220 and y 40 to 680 of the design space; the title block sits at the top (y 56 to about 200).

## Example scene
```tsx
<Sequence from={scenes[1].start} durationInFrames={scenes[1].dur}>
  <Sketch>
    <SkCam to={{ x: 650, y: 366, s: 1.04 }} dur={scenes[1].dur / 30}>
      <SkTitle at={0} size={50} text="One brain, many *muscles.*" sub="single master, many chunkservers" />
      <SkNode x={90} y={330} at={0.6} kind="client" name="CLIENT" sub="your app" />
      <SkNode x={470} y={310} at={1.4} kind="master" name="MASTER" sub="metadata only" />
      <SkArrow from={[240, 380]} to={[470, 372]} at={2.2} color="#fbbc05" label={{ x: 250, y: 300, text: "1. who has chunk A?" }} />
      <SkPacket from={[240, 380]} to={[470, 372]} at={2.9} />
    </SkCam>
  </Sketch>
</Sequence>
```
