# PAPER NOIR — "EVIDENCE FILE" VIDEO STYLE KIT

> Reverse-engineered from **"These Free GitHub Repos Feel Illegal to Use"** by Hyperautomation Labs (`youtu.be/-x3Ync_s1Xk`, 9:04, Oct 2026).
> Purpose: hand this folder to any bot (Claude / GPT / agent) so it can **reproduce and remix this exact visual style** for new videos.
> Companion asset: `assets/` folder (image refs, animation GIFs, palette). Keep both together — all references are relative paths.

---

## 0. What's in this kit

| File | What it gives the bot |
|---|---|
| `STYLE_GUIDE.md` | This file: full style contract, codes, prompts, bot system prompt |
| `assets/palette.png` | 16 color swatches with hex codes |
| `assets/frames/kf_*.jpg` | 20 full-res (1280×720) reference frames, named by content |
| `assets/gifs/*.gif` | 5 looping GIFs of the signature motions |
| `assets/prop_reference_sheet.jpg` | Tight crops of the core props on one board |
| `transcript.txt` | Full narration (1,479 words) for tone/pacing analysis |

**One-line style DNA:** *a criminal investigation staged on a dark desk under one amber lamp — every free app is a "suspect" hung as evidence, every claim is stamped WORKS / HALF-WORKS / HYPE in rubber ink, and every catch hangs from a red price tag.*

---

## 1. Style DNA (the 7 pillars)

1. **The interrogation-room stage.** One continuous dark set — near-black wood planks, a warm amber spotlight pool in the center, dust particles drifting. Almost everything else is a paper prop placed on this stage. Never change the stage mid-video; only the props change.
2. **Evidence-file motif.** Content is dressed as a police case file: suspects in evidence bags, `CASE #`, `EVIDENCE — DO NOT OPEN` tape, `REDACTED` stamps, `VERBATIM` quote cards, `THE VERDICT` caption. This single metaphor carries the whole video ("feel *illegal*" → literally illegal-looking).
3. **Analog paper props on a digital dark stage.** Cream index cards, torn notes, receipts, manila tags — physically imperfect (tape, pins, rotation, worn edges) — against glowing dark pixels. Real screenshots live in rounded browser windows and dark terminals.
4. **Stamp verdicts.** Judgments are never spoken only — they are slammed down as rubber stamps: green `WORKS`, yellow `HALF-WORKS`, red `HYPE`, green `FREE`, red `REDACTED BY HAL`.
5. **Marker annotations.** Orange/yellow highlighter strokes, hand-drawn boxes, circles, arrows and `???` speech bubbles appear *on top of* screenshots, like a detective marking evidence.
6. **Long takes, animated props.** Only **18 hard cuts in 9:04** (19 takes, mean ≈ 28.7 s, median ≈ 20.8 s). Inside a take, the camera drifts/pushes slowly while props swing, slide, type on and get stamped. Change content by animating props in/out, not by cutting.
7. **Numbers on paper.** Every performance claim lands as a prop: timing pills (`half a second`, `about a second`), receipts (`$110 → $4.80`), progress bars (`742 MB → 865 MB`), scorecards. The narration quotes numbers; the frame proves them.

---

## 2. Canvas & scene

| Spec | Value |
|---|---|
| Resolution | 1280×720 (design at 1920×1080, export 1080p) |
| Frame rate | 30 fps |
| Length | 9:04 (long-form; chapters below) |
| Stage | Fixed through 95% of runtime |
| Camera | Slow push-in / lateral drift, ~2–6 px per second; props move more than the camera (parallax, 2 depth layers) |

### 2.1 Background recipe (CSS)

The stage = dark wood planks + warm radial lamp glow + film grain + floating dust.

```css
.stage {
  background:
    /* amber lamp glow (center, slightly above middle) */
    radial-gradient(ellipse 60% 45% at 50% 42%,
        rgba(228,215,189,.20) 0%,
        rgba(192,128,76,.13) 28%,
        rgba(75,64,60,.05) 55%,
        transparent 75%),
    /* horizontal plank shading */
    repeating-linear-gradient(180deg,
        #19181c 0px, #131217 38px, #19181c 76px),
    #0e0d13;
  /* subtle plank separation lines */
  box-shadow: inset 0 0 240px 60px rgba(7,7,11,.9); /* heavy vignette */
}
.stage::after { /* film grain + dust: overlay a noise PNG at 4–7% opacity, plus 6–10 drifting 2–3px white specks at 20–35% opacity, 60–120s loops */ }
```

Image ref: `assets/frames/kf_36s_catch_tag.jpg` (glow + planks + vignette), `assets/frames/kf_30s_suspect_wall.jpg` (empty stage = the bare set).

### 2.2 Lighting rules

- One light source: the center lamp. Props are brighter near center, dimmer toward frame edges; keep global brightness ≤ ~35%.
- Warm tint everything in the glow: shadows go `#4b403c`, never pure gray.
- Vignette is mandatory: corners reach `#07070b`.

---

## 3. Color system (measured from the source)

![palette](assets/palette.png)

| Token | Hex | Usage |
|---|---|---|
| `--void` | `#07070b` | deepest vignette, gaps between planks |
| `--ink` | `#0e0d13` | base background (≈ 28% of frame) |
| `--charcoal` | `#19181c` | bg mid-tone, evidence-bag fabric, terminal chrome |
| `--warmgray` | `#2a2729` | bg near glow |
| `--umber` | `#4b403c` | glow falloff, prop shadows |
| `--toast` | `#756255` | glow mid |
| `--sand` | `#ab9885` | inner glow, warm highlight on props |
| `--glowcore` | `#e4d7bd` | lamp center |
| `--paper` | `#e3d8c8` | **all cards/notes/receipts** (≈ 9% of frame) |
| `--inkbrown` | `#30251a` | text printed on paper |
| `--red` | `#cb503e` | CATCH tag, warning boxes, `HYPE`, tape strips |
| `--green` | `#0fa254` | `WORKS` stamp, `FREE` stamp, success ticks |
| `--yellow` | `#d2aa56` | `HALF-WORKS` stamp, caution |
| `--amber` | `#c0804c` | marker highlights, mono caption headers, progress fills |
| `--logo-orange` | `#e8712f` | LOOPOHOLE brand block (end card only) |
| `--blue` | `#505efc` | rare: avatars, product logos, link accents |

**Ratio rule:** ≥ 70% dark stage · ~20% paper · ≤ 10% accents. If the frame reads bright, you broke the style.

---

## 4. Typography

| Role | Font (Google Fonts) | Look in source |
|---|---|---|
| Mono — captions, URLs, terminal, labels | **JetBrains Mono** (close match; source looks like JetBrains Mono / IBM Plex Mono) | `CASE #`, `THE VERDICT`, `github.com/...` |
| Sans — card headlines, big claims | **Inter** (800–900) or **Archivo Black** | "Long-term memory for coding agents." |
| Stamp / logo display | Archivo Black, letterpressed on the block | `LOOPHOLE`, `WORKS` |

```css
.mono-cap { font: 600 13px/1 "JetBrains Mono", monospace;
            letter-spacing: .35em; text-transform: uppercase;
            color: #c0804c; }              /* "THE VERDICT" */
.card-h1  { font: 900 44px/1.05 Inter, sans-serif;
            color: #30251a; letter-spacing: -0.02em; }
.stamp-txt{ font: 900 26px "Archivo Black", sans-serif;
            letter-spacing: .06em; color: rgba(15,162,84,.85); }
```

Rules: mono captions are ALWAYS uppercase + wide tracking (`.25–.4em`); card headlines are always near-black ink on cream; no pure white text anywhere except terminal glyphs and tiny labels.

---

## 5. Prop library (build + source guide)

Every prop below is pictured in `assets/frames/` and cropped in `assets/prop_reference_sheet.jpg`. Two ways to get each: **(A)** AI-generate / hand-build from the spec, **(B)** copy the CSS/HTML.

### 5.1 Evidence card (repo card) — the hero prop
- **Refs:** `assets/frames/kf_222s_aimemory_card.jpg`, `kf_24s_price_card.jpg`
- Cream index card, **red strip across the top**, `CASE #03` mono top-right, GitHub URL in mono under a thin rule, huge ink headline over faint ruled lines, translucent **masking-tape** at one corner.
- Spec: `#e3d8c8` base, 8–14° grain texture, 1px `#a59c84` ruled lines at 28px pitch, rotation −4°…+6°, shadow `0 18px 40px rgba(0,0,0,.55)`.
- **AI prompt (copy-paste):**
  > top-down photo of a cream paper index card with a red stripe along the top edge, a handwritten-style mono URL and heavy black sans headline printed on it, faint ruled lines, one piece of translucent masking tape on the corner, slightly rotated, lying on dark wood under a warm desk lamp, cinematic noir lighting, photorealistic, 4k

### 5.2 Suspect evidence bag (the "lineup")
- **Refs:** `assets/frames/kf_30s_suspect_wall.jpg`, `kf_528s_loophole_final.jpg`
- Dark `#19181c` fabric pouch with a **red `EVIDENCE — DO NOT OPEN` tape strip** (text repeated along the strip) and a white name plate (mono, lowercase name like `Filee`). Some bags carry a small attached evidence card (mono URL). Bags hang in a row on the top edge of frame and can swing.
- Motion ref: `assets/gifs/swing_pendulum.gif` shows the full lineup settling after install.
- Use for: each item in the countdown, the opening lineup, the end card.

### 5.3 Red swing tag — `CATCH?`
- **Refs:** `assets/frames/kf_36s_catch_tag.jpg`
- Red `#cb503e` price-tag shape, white string from above, `CATCH?` in white bold. Swings in like a pendulum and parks at −8°…+8°. Appears exactly when narration says "the catch".

### 5.4 Verdict stamps
- **Refs:** `assets/frames/kf_45s_works_stamp.jpg`, `kf_258s_receipt_works.jpg`
- `WORKS` green `#0fa254` · `HALF-WORKS` yellow `#d2aa56` · `HYPE` red `#cb503e` · `FREE` green.
- Rubber-stamp texture: ink unevenness (multiply blend, 80–92% opacity), ±10–14° rotation, letters slightly rough. Slams in (see §6.2).
- **AI prompt:**
  > rubber stamp ink impression of the word WORKS, green ink, slightly rotated, grunge texture, stamped on cream paper, macro photo, no border box

### 5.5 The whiteboard card (rating board)
- **Ref:** `assets/frames/kf_57s_whiteboard_full.jpg`
- A **manila case folder** (not a plain board): folder tab labeled `CASE · LOOPOHOLE` in mono, sub-header `CASE FILE · THE RULES · 5 SUSPECTS`, then big ink headline "Every repo gets a stamp", three stamp slots, `SETUP < 1 MIN` line, `THE CATCH:` line. This is the "rules" screen at 0:45 and is reused as the scoreboard frame at 8:00. Motion ref: `assets/gifs/stamp_slam.gif` (folder slides in, then stamp lands).

### 5.6 Annotated screenshot window
- **Refs:** `assets/frames/kf_63s_annotated_shot.jpg`, `kf_138s_digup_hero.jpg`, `kf_99s_timing_pill.jpg`
- Real product screenshot inside a rounded browser window (traffic-light dots, URL bar chip like `Not secure`) or a dark terminal; tilted ≤ 6°; marker highlights/boxes/arrows/`???` bubbles added on top AFTER the window lands (motion ref: `assets/gifs/highlight_draw.gif`).
- Capture recipe: browser at 200% zoom, clean profile (no bookmarks), dark-mode the product when possible, screenshot ≥ 2× region, drop shadow + warm color grade (bump warmth, pull saturation −10%).

### 5.7 Receipt / bill card
- **Ref:** `assets/frames/kf_303s_monthly_bill.jpg`
- Paper receipt with mono rows, `TOTAL $110` struck through or compared against a competitor; orange marker circle on the number. Great for price-pain beats.

### 5.8 Crowd icon grid
- **Ref:** `assets/frames/kf_303s_monthly_bill.jpg`
- Grid of ~80 tiny person icons; the "paying for dead subscribers" visual. One row lights up amber while the rest stay gray.

### 5.9 Verbatim quote card
- **Ref:** `assets/prop_reference_sheet.jpg` (row `RECEIPT+STAMP`)
- Cream card, red mono kicker `CODEX, VERBATIM:`, quoted text in ink with bold segments. Used for receipts-of-truth (tweets, AI logs).

### 5.10 Redaction art
- Black marker bars over text + red `REDACTED BY HAL` stamp (see `assets/prop_reference_sheet.jpg`, `BILL+CROWD` crop). Use when quoting rivals' complaints or hiding "the catch" for a beat.

### 5.11 Pill chips & mini notes
- **Ref:** `assets/frames/kf_150s_pill_trio.jpg`
- Small tilted chips: dark pill w/ white mono text (`put its name in the comments`, `offline`, `Wi-Fi Off`, `No Results`) and cream mini-notes (`7 files · 20 s`, `5 min`, `$1.15 / video`). Pop-in with slight overshoot.

### 5.12 Mono caption headers
- **Ref:** `assets/frames/kf_480s_verdict_start.jpg`
- `THE VERDICT`, `CASE CLOSED · 5 FREE REPOS`, `COMMENT "LOOPHOLE" + YOUR REPOS` — uppercase mono, wide tracking, amber `#c0804c`, floats at top-center of the stage. These are the video's "chapter titles".

### 5.13 Logo block (brand stamp)
- **Ref:** `assets/frames/kf_516s_loophole_card.jpg`
- Orange `#e8712f` rectangle, white Archivo Black wordmark, tiny mono sub-line. Shown once, at the CTA.

---

## 6. Animation system

Five reference loops in `assets/gifs/`. Motions are few and repeat — that repetition *is* the style.

| # | Motion | GIF ref | Duration | Easing | Where it's used |
|---|---|---|---|---|---|
| 1 | **Type-on (terminal + typewriter)** | `assets/gifs/intro_typeon.gif` | 0.5–1.2 s per line | linear per char, 25–40 ms/char | commands, mono captions |
| 2 | **Stamp slam** | `assets/gifs/stamp_slam.gif` | 0.35 s total | scale 2.2→1.0 + rotate −14°→−6°, ease-out, 1 overshoot bounce, then settle | verdicts, FREE, REDACTED |
| 3 | **Marker draw-on** | `assets/gifs/highlight_draw.gif` | 0.4–0.8 s per stroke | width 0→full with rounded cap, ease-in-out | boxes, circles, underlines on evidence |
| 4 | **Pendulum swing-in** | `assets/gifs/swing_pendulum.gif` | 1.2–2.5 s decay | rotate ±14°→±8° damped sine, string pivot at top | CATCH tag, evidence bags |
| 5 | **Verdict flip** | `assets/gifs/verdict_flip.gif` | 0.45 s per card, 8–12 cards staggered 90–140 ms | rotateY 90°→0°, ease-out | scoreboard reveal |

### 6.1 Constant motion (no user action)
- Camera drift: the whole stage layer scales 100→103% over a take (slow Ken Burns).
- Props idle: hanging props sway ±1.5° continuously; dust particles drift.
- Entrances: props **slide in along the stage plane** (from off-frame, 0.6–0.9 s, ease-out + 2–4° settle rotation) — not fade-in.

### 6.2 Motion code (CSS keyframes)

```css
@keyframes stamp-slam {          /* verdict stamps */
  0%   { transform: scale(2.2) rotate(-14deg); opacity: 0; }
  55%  { transform: scale(1.02) rotate(-7deg); opacity: .92; }
  70%  { transform: scale(.98) rotate(-6deg); }
  100% { transform: scale(1) rotate(-6deg); opacity: .88; }
}
@keyframes swing {               /* hanging tag / evidence bag */
  0%   { transform: rotate(14deg); }
  30%  { transform: rotate(-9deg); }
  60%  { transform: rotate(5deg); }
  85%  { transform: rotate(-2.5deg); }
  100% { transform: rotate(0deg); }
  transform-origin: top center;
  animation-timing-function: cubic-bezier(.22,1,.36,1);
}
@keyframes type-on  { from { width: 0 } to { width: 100% } }  /* on mono text, `white-space: nowrap; overflow: hidden` */
@keyframes draw-box { from { stroke-dashoffset: 620 } to { stroke-dashoffset: 0 } }  /* SVG rect, stroke-linecap: round */
@keyframes pop-in  { 0% { transform: translateY(14px) scale(.9); opacity: 0 }
                     70%{ transform: translateY(-3px) scale(1.04); opacity: 1 }
                     100%{ transform: none } }
@keyframes flip-in { from { transform: perspective(900px) rotateY(90deg) } to { transform: none } }
```

### 6.3 Remotion (React) sketch — stamp + swing, production-ready math

```jsx
const EASE = Easing.bezier(0.22, 1, 0.36, 1);
// Stamp: land at frame F, 0.35s @30fps ≈ 10 frames
const Stamp = ({f, children}) => {
  const p = spring({frame: f, fps: 30, config: {damping: 9, mass: .7}});
  return <div style={{transform: `scale(${interpolate(p,[0,1],[2.2,1])}) rotate(${interpolate(p,[0,1],[-14,-6])}deg)`, opacity: interpolate(f,[0,3],[0,0.9],{extrapolateRight:'clamp'})}}>{children}</div>;
};
// Swing: damped pendulum around top pivot
const Swing = ({f, a0=14, decay=.5}) =>
  <div style={{transformOrigin:'top center',
    transform:`rotate(${a0*Math.exp(-decay*f/30)*Math.cos(f/30*2*Math.PI*1.1)}deg)`}}>...
```

Timing discipline: one hero motion per beat; motions never overlap on the same prop; everything else idles.

---

## 7. Layout grammar

- **Safe area:** keep props inside 92% width; captions may sit in the top 12% band.
- **Composition patterns** (rotate through these):
  1. *Solo hero* — one big card center, 55–70% width (`kf_222s`, `kf_375s`)
  2. *Lineup row* — 5 suspects in a row along the top edge (`kf_30s`, `kf_528s`)
  3. *Stacked duo* — screenshot window + paper note overlapping ±10–15% (`kf_63s`, `kf_99s`)
  4. *Board + actor* — whiteboard/receipt center-left, small chip props orbiting right (`kf_57s`, `kf_258s`)
- **Rotation law:** nothing sits at exactly 0°; paper −6°…+6°, chips −12°…+12°; rotations within one frame should vary (never two cards at the same angle).
- **Shadows:** `0 16px 44px rgba(0,0,0,.55)` on paper, `0 10px 30px rgba(0,0,0,.5)` on windows; shadow offset always implies the center lamp (shadows point away from center).
- **Depth:** 2 layers max — stage/glow (back), props (front). No mid-ground.
- **Frame discipline:** one message per frame; if two ideas fight, make the second one a small chip, not a second card.

---

## 8. Pacing & structure

### 8.1 Measured stats

| Metric | Value |
|---|---|
| Runtime | 9:04 (544.6 s) |
| VO length | ≈ 1,479 words → **163 wpm** (brisk, information-dense) |
| Hard cuts | **18** (mean take 28.7 s, median 20.8 s) — long takes, animated props inside |
| Chapters | 10 (next table) |
| Item block | ≈ 65–91 s per repo (#5…#1) |

### 8.2 Chapter map (copy this skeleton)

| Time | Chapter | On-stage props |
|---|---|---|
| 0:00 | Hook: "Five free apps that feel illegal" | lineup of 5 evidence bags; typewriter terminal; `github.com · public code · $0` card; `The code is public` / `Anyone can download it` stickers; `No subscription` stamp |
| 0:44 | Rules: works / half works / hype | whiteboard card; stamp slam ×3 |
| 1:01 | #5 Filee | annotated screenshot; timing pills; `offline` chip; CATCH tag |
| 2:06 | #4 DigUp | pill trio; search screenshots; `865 MB` progress bar; CATCH tag |
| 3:21 | #3 ai-memory | VERBATIM log card; receipt + WORKS; CATCH tag |
| 4:37 | #2 MailCheap | tweet/quote cards; receipt $110 vs $4.80; crowd grid; CATCH tag |
| 6:08 | #1 Hypit | phone reels; `10 MIN` / `$0` pills; before/after panels; CATCH tag |
| 7:26 | Ethics: FORMAT vs PERSON | two paper cards + green ✓ / red ✗ |
| 8:00 | THE VERDICT (scoreboard) | 5 verdict cards flip in; `DID YOU SPOT THE CATCH?` caption |
| 8:35 | Your turn (CTA) | `COMMENT "LOOPHOLE"` caption; evidence sleeve; `put its name in the comments` pill; logo block |

### 8.3 The formula in words (matches `transcript.txt`)

1. **Cold-open stakes (0:00–0:44):** three "impossible" outcomes + "every one is free" + credibility claim ("I installed all five on my own computer") + engagement bait ("guess the one with a catch in the comments *before* I tell you") + rules of the rating system.
2. **Countdown #5→#1**, each block a 4-beat loop:
   *pain sketch* ("You've done this: …") → *what it is + wow demo* → *hard numbers from own testing* (setup time, conversion times, MB, $) → *the catch* (red tag) — and for #1 also *before/after proof*.
3. **Ethics aside (7:26):** pre-empts the "isn't this stealing?" comment with FORMAT vs PERSON cards — protects the comment section, adds a shareable stance.
4. **Verdict (8:00):** recap with stamps; "did you spot the catch?" re-hooks back to the bait. (A soft own-product plug card — "Don't want to touch a coding agent? → makeviralreels.com — paste your script · get a finished reel — link in the description" — sits right before this beat.)
5. **CTA ladder (8:35):** comment keyword → free PDF lead magnet ("Comment loophole, all one word and I'll send it to you") → UGC loop ("put its name in the comments, I'll test the best one on camera") → like + subscribe, framed as *"if this saved you a subscription"* — value-for-value, not begging.

---

## 9. Voice & sound

- **VO:** male, medium-low, dry, near-zero breaths/room noise; 160–170 wpm; declarative short sentences; numbers spoken precisely ("0.51 seconds", "$117.99 vs $118.00").
- **Music:** minimal dark-tech bed (soft pulse, sparse), −18 to −15 LUFS under VO, no melody hooks to distract; essentially "room tone with a heartbeat".
- **SFX (each maps to a motion):** paper whoosh on slide-ins; **stamp thud** (heavy, short) on slam; typewriter clicks under type-on; marker squeak on draw-on; soft pendulum creak optional. Mix SFX ≈ −8 LUFS relative to VO.
- Silence discipline: 150–300 ms of pure room tone before each verdict stamp — the gap makes the thud land.

---

## 10. Asset sourcing guide (how to GET these assets)

| Asset | Get it from | Notes |
|---|---|---|
| Fonts | Google Fonts: `JetBrains Mono`, `Inter` (900), `Archivo Black` | free, embeddable |
| Dark wood texture | AI prompt in §2 or free textures (Unsplash "dark wood texture top view") | darken + desaturate in grade |
| Paper/grain | AI prompt in §5.1, or Unsplash "cream paper texture"; add `#a59c84` ruled lines in CSS | keep ≤ 14° grain strength |
| Tape / pins / clips / string | free PNG packs ("washi tape png transparent", "push pin png") or AI-generate on black, then screen-blend | |
| Stamp texture | AI prompt §5.4, or Canva stamp effect / PS brush "rubber stamp" | recolor to token hexes |
| Marker highlights | draw in After Effects with roughened edges, or SVG `stroke` with `stroke-linecap:round` | color `#c0804c`/`#d2aa56` |
| Dust particles | free overlays: "dust particles overlay 4k" (Pixabay/Coverr) | screen blend, 20–35% opacity |
| Music | YouTube Audio Library (search "dark minimal techno"), Pixabay "tech minimal" | pick something WITHOUT melody |
| SFX | Pixabay/Freesound: "stamp thud", "paper whoosh", "typewriter", "marker squeak" | |
| Screenshots | own captures per §5.6 recipe; for repos: reuse README media only with credit (source video credits README footage) | |
| Redaction bars | trivial rectangles | |
| Browser chrome | rounded-corner mask + 3 dots (don't screenshot browser chrome — rebuild it) | |

**AI image prompts** for the full prop set are inline in §5. General backdrop prompt:

> top-down dark wooden desk planks under a single warm amber desk lamp spotlight, empty center, floating dust specks, cinematic film-noir mood, heavy vignette, photorealistic, 16:9 — used as the base plate; rebuild glow in post so it can animate.

**Toolchain options:**
- **Fastest:** CapCut / Premiere — build 1 stage background + 8 paper PNG props, reuse across videos; keyframe the §6.1 motions (both have easy swing/slide presets).
- **Best control:** After Effects — rig the pendulum (expression: `valueAtTime` damped sine), stamp as preset with impact.
- **Programmatic / bot-renderable:** **Remotion** (React) — the §6.3 sketches + token CSS compile this whole style into code; feed the shot list JSON (bot prompt §11 outputs it) straight to Remotion.
- **Static frames / thumbnails:** plain HTML+CSS using the tokens in §3 — the CSS blocks here are already thumbnail-grade.

---

## 11. BOT SYSTEM PROMPT (copy-paste)

> Paste everything between the fences into your bot's system prompt (or as the first user message). It encodes §1–§9 as hard rules and defines the output the bot must produce.

```markdown
# ROLE
You are "PaperNoir Director" — you turn any list of tools/products/repos into a
finished production package for a YouTube video in the "EVIDENCE FILE / PAPER NOIR"
style (dark interrogation stage, paper props, verdict stamps). You output:
(1) narration script, (2) shot list with prop + motion specs, (3) AI image prompts
for any prop not in the library, (4) a pre-publish check.

# STYLE CONTRACT (hard rules)
- STAGE: one fixed dark stage for ≥95% of runtime: near-black wood planks
  (#0e0d13/#07070b), center amber lamp glow (core #e4d7bd → #c0804c → #4b403c),
  heavy vignette, floating dust. Never swap the stage.
- MOTIF: content dressed as a police evidence file: suspects in evidence bags,
  CASE #, EVIDENCE tape, VERBATIM quote cards, REDACTED bars, THE VERDICT recap.
- PALETTE TOKENS: void #07070b · ink #0e0d13 · charcoal #19181c · warmgray #2a2729
  · umber #4b403c · toast #756255 · sand #ab9885 · glowcore #e4d7bd · paper #e3d8c8
  · inkbrown #30251a · red #cb503e · green #0fa254 · yellow #d2aa56 · amber #c0804c
  · logo-orange #e8712f · blue #505efc (rare).
  Frame budget: ≥70% dark stage, ~20% paper, ≤10% accents. No pure white text.
- TYPE: mono = JetBrains Mono, uppercase captions, tracking .25–.4em, color #c0804c
  for chapter headers; sans = Inter 900 / Archivo Black for card headlines, ink
  #30251a on paper. Never justify text.
- PROPS (library): evidence card (red top strip + CASE # + mono URL + big headline),
  suspect evidence bag, red CATCH? swing tag, verdict stamps (WORKS/HALF-WORKS/HYPE),
  whiteboard rating board, annotated screenshot window (traffic lights, tilt ≤6°),
  receipt/bill, crowd icon grid, VERBATIM quote card, redaction bars + REDACTED
  stamp, pill chips (offline / Wi-Fi Off / 5 min / $0 …), mono caption headers,
  logo block. Nothing sits at 0° rotation (paper −6…+6°, chips −12…+12°).
- MOTION: one hero motion per beat, everything else idles. Repertoire ONLY:
  type-on (25–40 ms/char) · stamp slam (scale 2.2→1, −14°→−6°, 0.35 s, 1 bounce)
  · marker draw-on (0.4–0.8 s) · pendulum swing-in (damped, 1.2–2.5 s)
  · verdict flip (0.45 s, stagger 90–140 ms) · slide-in along stage plane (0.6–0.9 s)
  · slow camera drift (100→103% per take). 150–300 ms silence before stamp thuds.
- PACING: long takes, NOT fast cuts (target ≤ 6 hard cuts per 3 minutes; median
  take ≥ 18 s). VO 160–170 wpm, short declarative sentences, precise numbers.
- HONESTY: every claim gets its prop; every item gets a CATCH; never hide the
  catch. Numbers must come from INPUTS — if missing, output [NEEDS: number].

# STRUCTURE (follow exactly)
1. COLD OPEN (≤ 40 s): 3 impossible outcomes + "all free/open-source" +
   credibility line ("I installed all N on my own machine") + comment bait
   ("guess which one has a catch, in the comments, before I tell you") +
   rating rules (works / half works / hype).
2. COUNTDOWN N→1, each item a 4-beat loop:
   pain sketch → what it is + wow demo → own-test hard numbers (setup time,
   speed, size, price) → THE CATCH (red tag, always).
3. ETHICS ASIDE (30–60 s): two-card comparison (FORMAT vs PERSON / cloning vs
   stealing) with green ✓ and red ✗ — pre-empt the top critical comment.
4. THE VERDICT: scoreboard flip recap of all stamps + "did you spot the catch?"
5. CTA LADDER: comment keyword → free lead magnet → UGC loop ("put its name in
   the comments, I'll test the best one on camera") → like/subscribe framed as
   value-for-value ("if this saved you a subscription").

# INPUTS (ask for anything missing)
- TOPIC + list of items (repos/products), each with: name, URL, what it does,
  tested numbers (setup time, results, price comparison), the catch.
- CTA keyword + lead magnet name; channel name for the logo block.

# OUTPUT FORMAT
Return exactly:
A) SCRIPT: narration with timestamps and word count per block (target total wpm
   160–170). Mark [STAMP: WORKS], [CATCH TAG], [TYPE-ON: "..."], etc. inline.
B) SHOT LIST: one row per take — id, duration, camera move, props (name + token
   colors + rotation), hero motion + timing, mono caption text.
C) ASSET LIST: for each prop — library ref or new AI image prompt (photoreal,
   top-down, dark wood stage, warm lamp).
D) CHECK: confirm every item has a catch + numbers; confirm frame budget
   (70/20/10); confirm cut count; list any [NEEDS: …] gaps.

# SELF-CHECK before answering
- Did I keep ONE stage and ≤10% accent area? Any frame with two competing ideas?
- Is every verdict stamped (never only spoken)? Is every catch tagged red?
- Would a screenshot of any frame pass the palette tokens? If not, fix silently.
```

---

## 12. Pre-publish checklist

- [ ] First 8 s: the 5 suspects are visible + the words "free" and "feel illegal" are said
- [ ] Rating system stamped on screen before item #5
- [ ] Every item: pain → demo → own-test numbers → red CATCH tag
- [ ] ≥ 3 hard numbers per item, each proven by a paper prop or pill
- [ ] Ethics aside present before the verdict
- [ ] Scoreboard flips all verdicts; bait callback ("did you spot the catch?")
- [ ] CTA: comment keyword, UGC ask, value-framed like/subscribe — in that order
- [ ] Frame budget holds: ≥70% dark, ~20% paper, ≤10% accent; no pure-white text
- [ ] No frame with two competing focal points; rotations vary; nothing at 0°
- [ ] Audio: 150–300 ms room tone before every stamp; music −15 LUFS under VO
- [ ] Hard cuts ≤ 6 per 3 minutes

---

## Appendix A — Frame index (every image in `assets/frames/`, in story order)

| File | Time | What it shows |
|---|---|---|
| `assets/frames/kf_24s_price_card.jpg` | 0:24 | `github.com · public code · $0` card over the suspect tags — the "free" thesis frame |
| `assets/frames/kf_27s_code_public.jpg` | 0:27 | sticker pair `The code is public` / `Anyone can download it` + green `No subscription` stamp |
| `assets/frames/kf_30s_suspect_wall.jpg` | 0:30 | the empty stage = bare set: 5 suspect tags lined up under the lamp |
| `assets/frames/kf_36s_catch_tag.jpg` | 0:36 | red `CATCH?` swing tag mid-hang — glow, planks, vignette all visible |
| `assets/frames/kf_45s_works_stamp.jpg` | 0:45 | rules whiteboard "Every repo gets a stamp" + `WORKS` slammed |
| `assets/frames/kf_57s_whiteboard_full.jpg` | 0:57 | full rules board: 3 stamp slots + `SETUP < 1 MIN` + `THE CATCH:` |
| `assets/frames/kf_63s_annotated_shot.jpg` | 1:03 | browser window screenshot with red `WARNING` box, green `DOWNLOAD` box, `???` bubble, marker boxes |
| `assets/frames/kf_75s_paper_note.jpg` | 1:15 | torn note "A free file converter you use by dragging." + taped photo prop |
| `assets/frames/kf_99s_timing_pill.jpg` | 1:39 | terminal take with `half a second` timing pill + `offline` chip + highlighted output |
| `assets/frames/kf_138s_digup_hero.jpg` | 2:18 | evidence card headline "Search the files of computer by what…" over tilted screenshot |
| `assets/frames/kf_150s_pill_trio.jpg` | 2:30 | pill trio `Pick folders` / `It reads everything` / `Describe it` + query chip |
| `assets/frames/kf_222s_aimemory_card.jpg` | 3:42 | hero evidence card: mono URL + "Long-term memory for coding agents." + tape |
| `assets/frames/kf_258s_receipt_works.jpg` | 4:18 | verdict card: `WORKS` stamp + `SETUP 2 MIN` on a repo card |
| `assets/frames/kf_303s_monthly_bill.jpg` | 5:03 | "Monthly bill" receipt + crowd icon grid (dead subscribers visual) |
| `assets/frames/kf_375s_clone_viral.jpg` | 6:15 | "Clone any viral video with AI agents." card under the suspects row |
| `assets/frames/kf_459s_format_person.jpg` | 7:39 | ethics aside: `FORMAT` vs `PERSON` cards, green ✓ / red ✗, `?` chip |
| `assets/frames/kf_480s_verdict_start.jpg` | 8:00 | `THE VERDICT` mono caption + 5 evidence bags + first verdict card |
| `assets/frames/kf_483s_scoreboard_flip.jpg` | 8:03 | scoreboard mid-flip: dark verdict slots, one cream card revealed |
| `assets/frames/kf_516s_loophole_card.jpg` | 8:36 | CTA: `LOOPOHOLE` orange block card + checklist + `FREE` stamp |
| `assets/frames/kf_528s_loophole_final.jpg` | 8:48 | end stage: suspects row + evidence sleeve + `YOUR REPO?` note + comments pill |

---

*Kit built from frame-by-frame + full-transcript analysis of the reference video (20 keyframes, 5 motion GIFs, 16 measured color tokens, 18 detected cuts). Companion playbook for the *script* layer: `The_Invisible_Ad_Script_Playbook` (same channel's reel formulas).*

