#!/usr/bin/env python3
"""install_finance_recipes.py - adds two finance scene recipes (compound, spread) to Shorts Studio prompt mode.

Run from the repo root:   python3 install_finance_recipes.py --dry-run     (shows what it would do)
                          python3 install_finance_recipes.py               (applies it)
Idempotent. Prints  done / already done / NOT FOUND  for each patch. Backs the files up to
~/.finance-recipes-bak/<time>/ first, and restores them automatically if a syntax check fails.
Touches only: tools/promptmode/recipes.js, recipes_build.py, system_prompt_recipes.md
"""
import argparse, datetime, os, pathlib, re, shutil, subprocess, sys

PM = pathlib.Path("tools/promptmode")
JS, PY, MD = PM / "recipes.js", PM / "recipes_build.py", PM / "system_prompt_recipes.md"

JS_SNIPPET = '  // ------------------------------------------------------------ finance recipes (installed by install_finance_recipes.py)\n  // compound: gold bars (compound interest) grow past plain-interest bars at four year milestones.  cfg.fin = {amount, rate, years}\n  // spread:   YOU -> BANK -> BORROWER stack; money goes down as deposit and loan, comes back up as 1% and 7%.  cfg.fin = {amount, loan, save}\n  var FIN_FONT = "Inter,\'DejaVu Sans\',Arial,sans-serif";\n  function fin_money(x) {\n    if (x >= 1e6) return "$" + (x / 1e6).toFixed(1) + "M";\n    if (x >= 1e5) return "$" + Math.round(x / 1e3) + "K";\n    return "$" + String(Math.round(x)).replace(/\\B(?=(\\d{3})+(?!\\d))/g, ",");\n  }\n  function fin_pct(x) { return String(Math.round(x * 100) / 100) + "%"; }\n  function fin_label(parent, cx, y, w, txt, size, color, weight) {\n    var e = abs(parent, cx - w / 2, y, w, size * 1.3,\n      "text-align:center;white-space:nowrap;line-height:" + Math.round(size * 1.3) + "px;font:" + (weight || 800) + " " + size + "px/" + Math.round(size * 1.3) + "px " + FIN_FONT + ";color:" + color + ";");\n    e.textContent = txt;\n    return e;\n  }\n\n  RECIPES.compound = function (c) {\n    var f = c.cfg.fin || {}, amount = f.amount || 1000, rate = f.rate || 7, years = f.years || 30, r = rate / 100, k;\n    var ms = [], comp = [], plain = [], top;\n    for (k = 1; k <= 4; k++) { var m = Math.max(1, Math.round(years * k / 4)); if (ms.indexOf(m) < 0) ms.push(m); }\n    for (k = 0; k < ms.length; k++) { comp.push(amount * Math.pow(1 + r, ms[k])); plain.push(amount * (1 + r * ms[k])); }\n    top = comp[comp.length - 1];\n    var base = 1500, maxH = 700, slot = 800 / ms.length, step = Math.max(0.3, (c.dur - 2.0) / ms.length), grow = Math.min(1.0, step * 1.2);\n    var line = abs(c.gb, 100, base, 880, 4, "background-color:" + rgba(c.fg, 0.5) + ";transform-origin:0 50%;");\n    c.T(line, { scaleX: 0 }, { scaleX: 1, duration: 0.7, ease: "power3.out" }, c.t0 + 0.3);\n    for (k = 0; k < ms.length; k++) {\n      var cx = 140 + slot * (k + 0.5), t = c.sp + 0.2 + k * step, hc = Math.max(8, maxH * comp[k] / top), hp = Math.max(8, maxH * plain[k] / top);\n      var bp = abs(c.gb, cx - 84, base - hp, 76, hp, "background-color:" + rgba(c.fg, 0.38) + ";border-radius:10px 10px 0 0;transform-origin:50% 100%;");\n      var bc = abs(c.gb, cx + 8, base - hc, 76, hc, "background-color:" + c.ac + ";border-radius:10px 10px 0 0;transform-origin:50% 100%;");\n      c.T(bp, { scaleY: 0 }, { scaleY: 1, duration: grow, ease: "power3.out" }, t);\n      c.T(bc, { scaleY: 0 }, { scaleY: 1, duration: grow, ease: "back.out(1.2)" }, t + 0.1);\n      var v = fin_label(c.gf, cx + 46, base - hc - 62, 200, fin_money(comp[k]), 44, c.ac, 800);\n      c.T(v, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.45, ease: "power2.out" }, t + grow);\n      var yr = fin_label(c.gf, cx, base + 26, 200, "YR " + ms[k], 36, rgba(c.fg, 0.75), 700);\n      c.T(yr, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, t);\n    }\n    var lg = abs(c.gf, 150, 1640, 780, 60, "");\n    abs(lg, 0, 14, 32, 32, "border-radius:8px;background-color:" + c.ac + ";");\n    var l1 = fin_label(lg, 250, 6, 340, "Compound", 40, c.fg, 700); l1.style.left = "50px"; l1.style.textAlign = "left";\n    abs(lg, 400, 14, 32, 32, "border-radius:8px;background-color:" + rgba(c.fg, 0.38) + ";");\n    var l2 = fin_label(lg, 640, 6, 340, "Plain interest", 40, c.fg, 700); l2.style.left = "450px"; l2.style.textAlign = "left";\n    c.T(lg, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: "power2.out" }, c.sp);\n    var fin = fin_label(c.gf, CX, 1730, 960, years + " years: " + fin_money(comp[comp.length - 1]) + " vs " + fin_money(plain[plain.length - 1]), 52, c.ac, 800);\n    c.T(fin, { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 0.6, ease: "back.out(1.6)" }, Math.min(c.t0 + c.dur - 0.9, c.sp + 0.2 + ms.length * step + grow));\n    c.heroTo(c.t0, 0.95, { x: 0, y: -640, scale: 0.34 }, "power3.inOut");\n  };\n\n  RECIPES.spread = function (c) {\n    var f = c.cfg.fin || {}, amount = f.amount || 1000, loan = f.loan || 7, save = Math.min(f.save == null ? 1 : f.save, loan);\n    var ys = [560, 960, 1360], NW = 560, NH = 190, names = [["YOU", "saver"], ["THE BANK", "middleman"], ["BORROWER", "needs a loan"]], k;\n    for (k = 0; k < 3; k++) {\n      var card = abs(c.gb, CX - NW / 2, ys[k], NW, NH,\n        "border-radius:28px;background-color:" + rgba(c.fg, 0.1) + ";box-shadow:inset 0 0 0 5px " + (k === 1 ? c.ac : rgba(c.fg, 0.8)) + ";");\n      c.T(card, { scale: 0, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.5)" }, c.sp + k * 0.35 * Math.min(1, c.dur / 5));\n      var tt = fin_label(c.gf, CX, ys[k] + 38, NW, names[k][0], 64, c.fg, 800);\n      var ss = fin_label(c.gf, CX, ys[k] + 120, NW, names[k][1], 36, rgba(c.fg, 0.7), 600);\n      c.T(tt, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, c.sp + k * 0.35 + 0.3);\n      c.T(ss, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, c.sp + k * 0.35 + 0.3);\n    }\n    function pipe(i, x, down, col, txt, at) {\n      var y0 = ys[i] + NH + 6, len = ys[i + 1] - y0 - 6;\n      var ln = abs(c.gb, x - 3, y0, 6, len, "background-color:" + col + ";transform-origin:50% " + (down ? "0%" : "100%") + ";");\n      c.T(ln, { scaleY: 0 }, { scaleY: 1, duration: 0.6, ease: "power3.out" }, at);\n      for (var j = 0; j < 2; j++) {\n        var dot = abs(c.gf, x - 14, down ? y0 - 14 : y0 + len - 14, 28, 28, "border-radius:50%;background-color:" + col + ";");\n        c.T(dot, { y: 0, opacity: 0 }, { y: down ? len : -len, opacity: 1, duration: 1.3, ease: "none", repeat: cyc(c.dur - (at - c.t0) - 0.6, 1.3) }, at + 0.5 + j * 0.65);\n      }\n      var tx = fin_label(c.gf, x + (down ? -200 : 200), y0 + len / 2 - 22, 360, txt, 38, col, 700);\n      c.T(tx, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, at + 0.5);\n    }\n    var inkSoft = rgba(c.fg, 0.9), q = Math.min(1, Math.max(0.3, (c.dur - 1.2) / 5.4));   // squeeze the build-up into short scenes\n    pipe(0, CX - 130, true, inkSoft, "deposit " + fin_money(amount), c.sp + 1.2 * q);\n    pipe(1, CX - 130, true, inkSoft, "loan " + fin_money(amount), c.sp + 1.8 * q);\n    pipe(0, CX + 130, false, c.ac, fin_pct(save) + " = " + fin_money(amount * save / 100), c.sp + 2.6 * q);\n    pipe(1, CX + 130, false, c.ac, fin_pct(loan) + " = " + fin_money(amount * loan / 100), c.sp + 3.2 * q);\n    var keep = abs(c.gb, 140, 1610, 800, 120, "border-radius:22px;background-color:" + c.ac + ";");\n    var kt = fin_label(c.gf, CX, 1632, 780, "BANK KEEPS " + fin_money(amount * (loan - save) / 100), 66, c.bg, 800);\n    var at = Math.min(c.t0 + c.dur - 1.0, c.sp + 4.2 * q);\n    c.T(keep, { scale: 0.7, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.5, ease: "back.out(1.6)" }, at);\n    c.T(kt, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, at + 0.15);\n    c.heroTo(c.t0, 0.95, { x: 0, y: -640, scale: 0.34 }, "power3.inOut");\n  };\n'

PY_HELPERS = '''FIN_RECIPES = ("compound", "spread")   # finance scenes (see install_finance_recipes.py)


def _fnum(v, lo, hi, d):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return d
    if x != x:   # NaN
        return d
    return max(lo, min(hi, x))


'''

PY_VALIDATE = '''if out["recipe"] in FIN_RECIPES:
    fin = s.get("fin") if isinstance(s.get("fin"), dict) else {}
    amount = _fnum(fin.get("amount"), 1, 1e7, 1000)
    if out["recipe"] == "compound":
        out["fin"] = {"amount": amount, "rate": _fnum(fin.get("rate"), 0.1, 50, 7), "years": int(_fnum(fin.get("years"), 2, 60, 30))}
    else:
        loan = _fnum(fin.get("loan"), 0.1, 99, 7)
        out["fin"] = {"amount": amount, "loan": loan, "save": min(_fnum(fin.get("save"), 0, 99, 1), loan)}
'''

MD_BLOCK = '''# Finance recipes (only for money topics)

Two extra recipes exist for stories about money, interest, banks and investing. Use them ONLY when the line is about that. Never use them for other topics. Each at most once per video. They count as showing the subject, so they do not need an "art".
- compound: gold bars (compound interest) grow past gray bars (plain interest) at four year milestones. Use for compound interest, starting early, why time matters. Add "fin": { "amount": 1000, "rate": 7, "years": 30 } (amount in dollars, rate in percent a year 0.1-50, years 2-60). The numbers must be consistent with what the line says.
- spread: YOU -> THE BANK -> BORROWER stack. Money goes down as deposit and loan and comes back up as the savings rate and the loan rate; ends on what the bank keeps. Use for how banks make money, why savings rates are low. Add "fin": { "amount": 1000, "loan": 7, "save": 1 } (loan = rate the bank charges, save = rate it pays you, save below loan). Rates are illustrative; say so in the line.
Both still need shape, bg and tone like any scene. Give them a scene length of at least 5 seconds of speech (a line of 14 words or more).

'''


def say(tag, what):
    print(f"  [{tag}] {what}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    dry = ap.parse_args().dry_run
    missing = [str(p) for p in (JS, PY, MD) if not p.exists()]
    if missing:
        sys.exit("NOT FOUND: " + ", ".join(missing) + "\nRun this from the shorts-studio repo root (git pull --rebase origin main first).")
    print("Dry run - nothing will be written." if dry else "Installing finance recipes...")
    new, notes = {}, []

    # ---- recipes.js: add the two recipes just before the build section
    js = JS.read_text()
    if "RECIPES.compound = function" in js:
        say("already done", "recipes.js has the finance recipes")
    else:
        m = re.search(r"(?m)^[ \t]*// -{10,} build[ \t]*$", js)
        if not m:
            say("NOT FOUND", "recipes.js: the '// ---- build' marker")
            notes.append("recipes.js")
        else:
            new[JS] = js[:m.start()] + JS_SNIPPET.rstrip("\n") + "\n\n" + js[m.start():]
            say("done", "recipes.js: added compound + spread")

    # ---- recipes_build.py: recipe names, helpers, validation, art rule
    py = PY.read_text()
    orig = py
    m = re.search(r"\bRECIPES\s*=\s*\[([^\]]*)\]", py)
    if not m:
        say("NOT FOUND", "recipes_build.py: RECIPES = [...]")
        notes.append("RECIPES list")
    elif '"compound"' in m.group(1):
        say("already done", "RECIPES list has the finance names")
    else:
        py = py[:m.end(1)] + ', "compound", "spread"' + py[m.end(1):]
        say("done", 'RECIPES list: added "compound", "spread"')

    if "FIN_RECIPES = (" in py:
        say("already done", "helpers")
    else:
        m = re.search(r"(?m)^def validate_storyboard\b", py)
        if not m:
            say("NOT FOUND", "recipes_build.py: def validate_storyboard")
            notes.append("helpers")
        else:
            py = py[:m.start()] + PY_HELPERS + py[m.start():]
            say("done", "helpers: FIN_RECIPES, _fnum")

    if 'out["fin"] =' in py:
        say("already done", "fin validation")
    else:
        m = re.search(r"(?m)^([ \t]*)scenes\.append\(out\)[ \t]*$", py)
        if not m:
            say("NOT FOUND", "recipes_build.py: scenes.append(out)")
            notes.append("fin validation")
        else:
            ind = m.group(1)
            block = "".join(ind + ln + "\n" if ln.strip() else "\n" for ln in PY_VALIDATE.splitlines())
            py = py[:m.start()] + block + py[m.start():]
            say("done", "validation keeps and clamps scene.fin")

    old = 'sum(1 for s in scenes if s.get("art")) < need'
    if "FIN_RECIPES" in py and old in py:
        py = py.replace(old, 'sum(1 for s in scenes if s.get("art") or s.get("recipe") in FIN_RECIPES) < need')
        say("done", "art rule: finance scenes count as showing the subject")
    elif 'in FIN_RECIPES) < need' in py:
        say("already done", "art rule")
    else:
        say("NOT FOUND", "art-count rule (optional; finance scenes will then need an art like others)")
    if py != orig:
        new[PY] = py

    # ---- system_prompt_recipes.md: tell the model about them
    md = MD.read_text()
    if "# Finance recipes" in md:
        say("already done", "prompt has the finance section")
    else:
        m = re.search(r"(?m)^# Rules", md)
        if m:
            new[MD] = md[:m.start()] + MD_BLOCK + md[m.start():]
        else:
            new[MD] = md.rstrip("\n") + "\n\n" + MD_BLOCK
        say("done", "prompt: finance section added")

    if notes:
        print("\nNOT FOUND: " + ", ".join(notes) + ". Nothing was written (all-or-nothing, so nothing is half-installed).")
        print("Paste this output to Claude and it will adjust the installer to your file.")
        sys.exit(1)
    if dry or not new:
        print("\nDry run finished." if dry else "\nNothing to change.")
        return

    # ---- write with backup, then verify; roll back on any failure
    bak = pathlib.Path.home() / ".finance-recipes-bak" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    bak.mkdir(parents=True, exist_ok=True)
    for p in new:
        shutil.copy2(p, bak / p.name)
        p.write_text(new[p])
    problems = []
    if JS in new:
        if shutil.which("node"):
            r = subprocess.run(["node", "--check", str(JS)], capture_output=True, text=True)
            if r.returncode:
                problems.append("recipes.js syntax: " + (r.stderr or r.stdout).strip()[-300:])
        else:
            print("  (node not found, skipped the JavaScript syntax check)")
    if PY in new:
        try:
            compile(PY.read_text(), str(PY), "exec")
            py_ok = True
        except SyntaxError as e:
            problems.append(f"recipes_build.py syntax: {e}")
            py_ok = False
        if py_ok:
            sys.dont_write_bytecode = True
            sys.path.insert(0, str(PM))
            try:
                import recipes_build as rb
                sc = [{"recipe": "compound", "shape": "circle", "bg": "ink", "tone": "accent", "fin": {"amount": "2000", "rate": 999, "years": 5000}},
                      {"recipe": "spread", "shape": "star", "bg": "paper", "tone": "ink", "fin": {"amount": 500, "loan": 8, "save": 12}}]
                import json
                story, errs = rb.validate_storyboard(json.dumps({"palette": {"ink": "#0b0f1a", "soft": "#1c2540", "paper": "#f5f5f0", "accent": "#ffcc00"}, "scenes": sc}), 2)
                if len(rb.RECIPES) != len(set(rb.RECIPES)) or not {"orbit", "flow", "compound", "spread"} <= set(rb.RECIPES) or any(len(r) > 9 for r in rb.RECIPES):
                    problems.append(f"RECIPES list looks wrong: {rb.RECIPES}")
                got = [s.get("fin") for s in (story or {}).get("scenes", [])]
                bad_art = [e for e in errs if "art" in e or "recipe" in e or "fin" in e]
                if got != [{"amount": 2000.0, "rate": 50.0, "years": 60}, {"amount": 500.0, "loan": 8.0, "save": 8.0}] or any("must be one of" in e for e in errs):
                    problems.append(f"validation self-test: fin={got} errs={errs}")
                else:
                    print("  validation self-test passed (numbers clamped as expected)")
            except Exception as e:   # noqa: BLE001
                problems.append(f"validation self-test crashed: {e!r}")
    if problems:
        for p in new:
            shutil.copy2(bak / p.name, p)
        print("\nFAILED, restored the originals:")
        for x in problems:
            print("  -", x)
        sys.exit(1)
    print(f"\nInstalled. Backups: {bak}")
    print("Next: git add tools/promptmode && git commit -m 'prompt mode: finance recipes' && git pull --rebase origin main && git push")


if __name__ == "__main__":
    main()
