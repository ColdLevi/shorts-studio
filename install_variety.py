#!/usr/bin/env python3
"""install_variety.py - stop every video using the same music and stock clips.

Run from the repo root:  python3 install_variety.py
Three small, independent patches. Each makes a backup (name.pre-variety), checks the
file still compiles, and restores the backup if it does not. A patch whose anchor is not
found prints SKIPPED and changes nothing. Nothing is committed or pushed.

 1. tools/stock.py       shuffle the first 12 orientation-matching stock clips, so the
                         Gemini judge sees different candidates in each video.
 2. tools/learn_style.py the MUSIC menu now includes every track in the music catalog,
                         and an unknown or missing choice picks a track at random.
 3. tools/build_short.py a video whose spec names no music gets a track chosen from the
                         clips folder (stable for the same title), not always docu-pluck.
"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
results = []


def patch(rel, edits, label):
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        results.append((label, "SKIPPED (file not found)"))
        return
    src = open(path, encoding="utf-8").read()
    if "# variety:" in src:
        results.append((label, "already installed"))
        return
    new = src
    for pat, repl in edits:
        new, n = re.subn(pat, repl, new, count=1, flags=re.S)
        if n != 1:
            results.append((label, "SKIPPED (anchor not found, file untouched)"))
            return
    if new == src:
        results.append((label, "no change"))
        return
    bak = path + ".pre-variety"
    if not os.path.exists(bak):
        shutil.copy(path, bak)
    open(path, "w", encoding="utf-8").write(new)
    r = subprocess.run([sys.executable, "-m", "py_compile", path], capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copy(bak, path)
        results.append((label, "FAILED to compile, backup restored: " + r.stderr[-200:]))
        return
    results.append((label, "OK (backup %s)" % os.path.basename(bak)))


# 1. stock clips
patch("tools/stock.py", [(
    r"(    ranked\.sort\(key=lambda t: t\[:2\]\)\n)(    return \[h for _, _, h in ranked\])",
    r"\1"
    r"    # variety: shuffle the first 12 clips that match the orientation, so each video judges different candidates\n"
    r"    import random\n"
    r"    _good = [t for t in ranked if not t[0]]\n"
    r"    _rest = [t for t in ranked if t[0]]\n"
    r"    _head = _good[:12]\n"
    r"    random.shuffle(_head)\n"
    r"    ranked = _head + _good[12:] + _rest\n"
    r"\2")], "stock.py clip shuffle")

# 2. music menu and fallback in learn_style.py
patch("tools/learn_style.py", [(
    r'(MUSIC = \["docu-pluck", "cinematic-min", "ambient-pad", "lofi-warm", "tech-pulse", "lullaby-tender"\]\n)',
    r"\1"
    r"# variety: every track in the music catalog becomes a choice\n"
    r"try:\n"
    r"    import json as _vj, os as _vo\n"
    r"    _vroot = _vo.path.dirname(_vo.path.dirname(_vo.path.abspath(__file__)))\n"
    r"    _vcat = _vj.load(open(_vo.path.join(_vroot, 'media', 'library', 'music', 'catalog.json'), encoding='utf-8'))\n"
    r"    for _vc in (_vcat.get('clips') or []):\n"
    r"        _vid = _vc.get('id')\n"
    r"        if _vid and _vid not in MUSIC and _vo.path.exists(_vo.path.join(_vroot, 'media', 'library', 'music', 'clips', _vid + '.mp3')):\n"
    r"            MUSIC.append(_vid)\n"
    r"except Exception:\n"
    r"    pass\n"),
    (r'(r\.get\("music"\) in MUSIC else )"docu-pluck"',
     r'\1__import__("random").choice(MUSIC)')], "learn_style.py music menu")

# 3. music fallback in build_short.py
patch("tools/build_short.py", [(
    r'    music = spec\.get\("music"\) or "docu-pluck"\n',
    '    # variety: no music named by the director -> pick a track from the clips folder, stable for the same title\n'
    '    _mdir = os.path.join(ROOT, "media", "library", "music", "clips")\n'
    '    _mall = sorted(f[:-4] for f in os.listdir(_mdir) if f.endswith(".mp3")) if os.path.isdir(_mdir) else []\n'
    '    music = spec.get("music") or (__import__("random").Random(str(spec.get("title", ""))).choice(_mall) if _mall else "docu-pluck")\n')],
    "build_short.py music fallback")

for label, status in results:
    print("%-30s %s" % (label, status))
