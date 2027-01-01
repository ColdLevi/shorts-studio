"""Offline checks for the style cards and the director link. No network, no keys.  python3 tools/test_cards.py"""
import contextlib, io, json, os, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
for k, v in (("STUDIO_CARDS", "on"), ("STUDIO_TREATMENT_CAM", "on"), ("STUDIO_TREATMENT_SIL", "on"),
             ("STUDIO_MUSIC_DIP", "on"), ("STUDIO_VARIETY", "on")):
    os.environ[k] = v
os.environ.pop("STUDIO_STYLE", None)
os.environ.pop("TELEGRAM_TOKEN", None)

with contextlib.redirect_stdout(io.StringIO()):
    import lemo_style as LS, timeline as TL, sound_pass as SP, treatment as TR, qa as QA, build_short as BS

passed = failed = 0


def check(name, ok, extra=""):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print("PASS" if ok else "FAIL", name, "" if ok else extra)


IDS = ["lemo-code-first", "lemo-dark-documentary", "lemo-dev-educator", "lemo-incident-postmortem",
       "lemo-neon-tubes", "lemo-risograph", "lemo-shadow-puppet", "lemo-watercolor"]
cards = {c["id"]: c for c in LS.cards()}
check("all cards load", sorted(cards) == IDS, sorted(cards))
missing = [f for c in cards.values() for v in c["sounds"]["roles"].values() for f, _ in v
           if not os.path.exists(os.path.join(ROOT, "media/library/sfx/clips", f))]
check("every card sound exists", not missing, missing)
check("every card music exists", all(os.path.exists(os.path.join(ROOT, "media/library/music/clips", c["music"] + ".mp3")) for c in cards.values()))
check("prompts fit the image services", all(len(c["image_style"]) + len(c["image_finish"]) < 620 for c in cards.values()))


def spec(**kw):
    lines = ["Why do airplane windows have a tiny hole in them?", "The cabin is pushing outwards all the time.",
             "But the outer pane takes the load.", "A small hole lets the air through.", "It also keeps the view clear.",
             "Until one day the outer pane cracks.", "Then the middle pane is ready."]
    s = {"title": "The Tiny Hole", "topic": "airplane windows", "style": "clean technical diagram", "style_preset": "motion-explainer",
         "accent": "#5AA9FF", "music": "tech-pulse", "caption_style": "bold-pop", "canvas": "16:9",
         "beats": [{"narration": x, "image_prompt": "an airplane window"} for x in lines]}
    s["beats"][0].update(graphic={"type": "title", "text": "The Bleed Hole"}, image_prompt="")
    s["beats"][3]["tool"] = "stock"
    s.update(kw)
    return s


check("no card unless asked", LS.find(spec()) is None)
check("a name in the request picks a card", (LS.find(spec(topic="airplane windows, lemo watercolor please")) or {}).get("id") == "lemo-watercolor")
os.environ["STUDIO_STYLE"] = "shadow-puppet"
check("the STUDIO_STYLE variable picks a card", (LS.find(spec()) or {}).get("id") == "lemo-shadow-puppet")
check("a named card beats the variable", LS.find(spec(style_preset="lemo-risograph"))["id"] == "lemo-risograph")
os.environ["STUDIO_STYLE"] = "nothing-like-this"
with contextlib.redirect_stdout(io.StringIO()):
    check("an unknown name picks nothing", LS.find(spec()) is None)
os.environ["STUDIO_CARDS"] = "off"
check("switched off, nothing happens", LS.find(spec(style_preset="lemo-watercolor")) is None
      and LS.image_prompt("a", cards["lemo-watercolor"]["image_style"], "x") is None)
os.environ["STUDIO_CARDS"] = "on"
os.environ.pop("STUDIO_STYLE")

for cid in IDS:
    c = cards[cid]
    s = spec(style_preset=cid)
    with contextlib.redirect_stdout(io.StringIO()):
        LS.prepare(s)
    if cid == "lemo-code-first":
        check(cid + " graphics stay code-drawn (no pictures)", "graphic" in s["beats"][0] or "scene" in s["beats"][0])
        check(cid + " stock is forced to graphics", s["beats"][3].get("tool") == "graphic" and "graphic" in s["beats"][3])
    else:
        check(cid + " graphics and stock become pictures", "graphic" not in s["beats"][0] and s["beats"][0]["image_prompt"] and s["beats"][3]["tool"] == "flux")
    p = BS.image_prompt("an airplane window", s["style"], TL.canvas("16:9", 30))
    check(cid + " picture prompt leads with the look", p.startswith(c["image_style"]) and "airplane window" in p and "cinematic lighting" not in p, p[:200])
    brief = TR._prompt(s, [{"i": 1, "narration": "x"}])
    check(cid + " director reads the rules", "STYLE RULES" in brief and c["director"]["essence"] in brief and "Return JSON only" in brief)
    s["treatment"] = {"chosen": "x", "shots": [{"i": i + 1, "camera": m, "why": "w"} for i, m in
                      enumerate(["push", "pan", "track", "pull", "hold", "pan", "pull"])], "silences": [{"before_beat": 6}]}
    n = len(s["beats"])
    props = {"title": s["title"], "duration": n * 3 + 0.8, "accent": s["accent"], "audio": None,
             "music": "library/music/clips/%s.mp3" % s["music"], "musicVolume": s["music_volume"],
             "beats": [{"image": None, "text": b["narration"], "start": i * 3.0, "end": i * 3.0 + 3} for i, b in enumerate(s["beats"])],
             "words": []}
    with contextlib.redirect_stdout(io.StringIO()):
        t = TL.from_props(props, s, "card-test-" + cid, TL.canvas("16:9", 30))
    for v in t["tracks"]["visuals"]:
        v["src"] = v.get("src") or "assets/x.jpg"
    with contextlib.redirect_stdout(io.StringIO()):
        TL.camera_pass(t, s)
    st = t["style"]
    check(cid + " look tokens applied", st.get("learned") == cid and st["accent"] == c["style_tokens"]["accent"]
          and st["caption"]["preset"] == c["style_tokens"]["caption"]["preset"] and st["vignette"] is False, st)
    vis = t["tracks"]["visuals"]
    moves = [v["cam"]["move"] for v in vis]
    check(cid + " camera follows the treatment, no orbit", "orbit" not in moves and moves[2] == "truck", moves)
    allowed = {x[0] for x in c["transitions"]["sentence"]} | {c["transitions"]["mid"][0], "whip-left", "whip-right"}
    used = [v["transition"]["type"] for v in vis[1:]]
    check(cid + " uses its own transitions", used and set(used) <= allowed, used)
    off = set(c["layers_off"])
    check(cid + " drops layers that break the look", not [l for l in t["tracks"].get("layers") or [] if l["kind"] in off])
    with contextlib.redirect_stdout(io.StringIO()):
        SP.sound_pass(t)
    files = [x["src"].split("/")[-1] for x in t["tracks"]["sfx"]]
    own = {f for v in c["sounds"]["roles"].values() for f, _ in v}
    check(cid + " plays its own sounds", files and set(files) <= own, files)
    check(cid + " music dips before the silence", t["tracks"]["music"][0].get("dips") == [[13.8, 15.05]], t["tracks"]["music"][0].get("dips"))
    errs = TL.validate(t)
    check(cid + " timeline is valid", not errs, errs[:3])

plain = {"style": {}, "tracks": {"layers": []}}
check("other videos keep the old camera and sounds", LS.camera_style(plain, {"a": 1}) == {"a": 1} and LS.transition(plain, "settle", .2, True, 0) == ("settle", .2)
      and LS.sound_cap(plain, 60, 10) == 10 and LS.filter_layers(plain, [1]) == [1])
check("other picture prompts are unchanged", "cinematic lighting" in BS.image_prompt("a cat", "photo", TL.canvas("9:16", 30)))


def one(kind="layers", text="Hi", dur=3.0, **kw):
    item = dict({"start": 1.0, "end": 1.0 + dur}, **kw)
    if kind == "layers":
        item["text"] = text
        return {"tracks": {"layers": [item]}}
    item["graphic"] = {"type": "title", "text": text}
    return {"tracks": {"visuals": [item]}}


check("reading: long enough passes", QA.reading_lines(one()) == [])
check("reading: short text flagged", len(QA.reading_lines(one(text="A fairly long line of words here", dur=1.0))) == 1)
check("reading: Chinese uses the slow rate", len(QA.reading_lines(one(text="一二三四五六七八九十一二三四五六七八", dur=4.0))) == 1)
check("reading: short graphic flagged", len(QA.reading_lines(one("g", "A fairly long headline for a card", 1.5))) == 1)
many = {"tracks": {"layers": [{"start": i, "end": i + 0.5, "text": "Some words"} for i in range(7)]}}
check("reading: many are summarised", QA.reading_lines(many)[-1].startswith("and 3 more"))

print("\nSUMMARY: %d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
