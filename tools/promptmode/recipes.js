/* Scene recipes for prompt mode (HyperFrames). Deterministic: every position is a function of
   timeline time. Only GSAP calls used: gsap.set, gsap.timeline({paused:true}), tl.fromTo with
   explicit from/to values and immediateRender:false. No timers, no random (seeded), no network. */
(function () {
  "use strict";
  var W = 1080, H = 1920, CX = 540, CY = 1010, D = 700;   // hero is 700px = 65% of the width

  // ------------------------------------------------------------------ helpers
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function h2r(h) {
    h = h.replace("#", "");
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  function r2h(r) {
    return "#" + r.map(function (v) {
      v = Math.max(0, Math.min(255, Math.round(v)));
      return (v < 16 ? "0" : "") + v.toString(16);
    }).join("");
  }
  function mix(a, b, t) {
    var x = h2r(a), y = h2r(b);
    return r2h([x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t, x[2] + (y[2] - x[2]) * t]);
  }
  function lum(h) {
    var c = h2r(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function contrast(a, b) {
    var l1 = lum(a), l2 = lum(b);
    if (l1 < l2) { var t = l1; l1 = l2; l2 = t; }
    return (l1 + 0.05) / (l2 + 0.05);
  }
  function rgba(h, a) { var c = h2r(h); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function cyc(d, seg) { return Math.max(0, Math.ceil(d / seg) - 1); }   // finite repeat count covering d

  function el(css, parent) {
    var e = document.createElement("div");
    e.style.cssText = css;
    parent.appendChild(e);
    return e;
  }
  function abs(parent, x, y, w, h, css) {
    return el("position:absolute;left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px;" + (css || ""), parent);
  }
  function ring(parent, cx, cy, d, thick, color) {
    return abs(parent, cx - d / 2, cy - d / 2, d, d, "border-radius:50%;box-shadow:inset 0 0 0 " + thick + "px " + color + ";");
  }

  // ------------------------------------------------------------------- shapes
  function polyR(n, th) {
    var seg = 2 * Math.PI / n;
    var m = ((th % seg) + seg) % seg;
    return Math.cos(Math.PI / n) / Math.cos(m - Math.PI / n);
  }
  var SHAPE_FN = {
    circle: function () { return 1; },
    squircle: function (t) { return Math.pow(Math.pow(Math.abs(Math.cos(t)), 4) + Math.pow(Math.abs(Math.sin(t)), 4), -0.25); },
    square: function (t) { return polyR(4, t + Math.PI / 4); },
    diamond: function (t) { return polyR(4, t); },
    hexagon: function (t) { return polyR(6, t); },
    triangle: function (t) { return polyR(3, t); },
    star: function (t) { return 0.46 + 0.54 * Math.pow(Math.abs(Math.cos(2.5 * t)), 2.2); },
    blob: function (t) { return 1 + 0.11 * Math.sin(3 * t + 0.8) + 0.07 * Math.sin(5 * t + 2.1) + 0.04 * Math.sin(2 * t); }
  };
  var POLY_CACHE = {};
  function poly(name) {
    if (POLY_CACHE[name]) return POLY_CACHE[name];
    var fn = SHAPE_FN[name] || SHAPE_FN.circle, N = 48, i, th, mx = 0;
    for (i = 0; i < N * 4; i++) mx = Math.max(mx, fn(i * 2 * Math.PI / (N * 4)));
    var pts = [];
    for (i = 0; i < N; i++) {
      th = i * 2 * Math.PI / N;
      var r = fn(th) / mx;
      pts.push((50 + 50 * r * Math.sin(th)).toFixed(2) + "% " + (50 - 50 * r * Math.cos(th)).toFixed(2) + "%");
    }
    return (POLY_CACHE[name] = "polygon(" + pts.join(",") + ")");
  }

  // ------------------------------------------------------------------- recipes
  // c: {T, tl, i, t0, dur, sp, spf, t1, gb, gf, cfg, fg, ac, bg, tone, heroTo, halo, rng}
  var RECIPES = {
    // satellites circling the hero: "many parts around one thing", orbits, systems
    orbit: function (c) {
      var n = c.cfg.count || 5, R = 470, k, a, sz, s;
      var dirS = (c.cfg.dir === "left" || c.cfg.dir === "up") ? -1 : 1;
      ring(c.gb, CX, CY, 2 * R, 4, rgba(c.fg, 0.16));
      var wrap = abs(c.gb, CX, CY, 0, 0, "");
      for (k = 0; k < n; k++) {
        a = k * 2 * Math.PI / n; sz = 64 + (k % 3) * 26;
        s = abs(wrap, Math.cos(a) * R - sz / 2, Math.sin(a) * R - sz / 2, sz, sz,
          "border-radius:50%;background-color:" + (k % 2 ? c.ac : c.fg) + ";");
        c.T(s, { scale: 0 }, { scale: 1, duration: 0.7, ease: "back.out(1.8)" }, c.sp + k * 0.09);
      }
      c.T(wrap, { rotation: 0 }, { rotation: dirS * c.dur * 24, duration: c.dur, ease: "none" }, c.t0);
      var wrap2 = abs(c.gb, CX, CY, 0, 0, "");
      for (k = 0; k < 16; k++) {
        a = k * 2 * Math.PI / 16;
        abs(wrap2, Math.cos(a) * 372 - 7, Math.sin(a) * 372 - 7, 14, 14, "border-radius:50%;background-color:" + rgba(c.fg, 0.5) + ";");
      }
      c.T(wrap2, { rotation: 0 }, { rotation: -dirS * c.dur * 14, duration: c.dur, ease: "none" }, c.t0);
      c.heroTo(c.t0, 0.95, { x: 0, y: 0, scale: 0.9 }, "power3.inOut");
    },

    // hero moves aside, a twin enters, a bridge links them: comparison, before/after, two sides
    split: function (c) {
      var sz = D * 0.72, k;
      var twin = abs(c.gb, CX + 250 - sz / 2, CY - sz / 2, sz, sz,
        "background-color:" + c.ac + ";clip-path:" + poly(c.cfg.shape2 || "squircle") + ";");
      c.T(twin, { x: 330, scale: 0.3, rotation: -40 }, { x: 0, scale: 1, rotation: 0, duration: 1.0, ease: "back.out(1.3)" }, c.t0 + 0.2);
      var dirS = (c.cfg.dir === "left" || c.cfg.dir === "up") ? -1 : 1;
      c.T(twin, { rotation: 0 }, { rotation: dirS * (c.dur - 1.4) * 12, duration: Math.max(0.5, c.dur - 1.4), ease: "none" }, c.t0 + 1.3);
      var line = abs(c.gb, CX - 250, CY - 3, 500, 6, "background-color:" + rgba(c.fg, 0.35) + ";");
      c.T(line, { scaleX: 0 }, { scaleX: 1, duration: 0.8, ease: "power3.out" }, c.sp);
      for (k = 0; k < 3; k++) {
        var dot = abs(c.gb, CX - 250 - 10, CY - 10, 20, 20, "border-radius:50%;background-color:" + c.fg + ";");
        c.T(dot, { x: 0, opacity: 0 }, { x: 500, opacity: 1, duration: 2.2, ease: "none", repeat: cyc(c.dur - 0.5, 2.2) }, c.sp + k * 0.73);
      }
      c.heroTo(c.t0, 0.95, { x: -250, y: 0, scale: 0.72 }, "power3.inOut");
    },

    // camera dives into the hero while rings rush outward: focus, zoom, going deeper
    push: function (c) {
      var k;
      c.heroTo(c.t0, 0.9, { x: 0, y: 0, scale: 1.3 }, "power3.inOut");
      c.heroTo(c.t0 + 0.95, Math.max(0.6, c.dur - 1.05), { scale: 2.0 }, "power1.inOut");
      for (k = 0; k < 4; k++) {
        var r = ring(c.gf, CX, CY, D * 0.7, 5, rgba(c.fg, 0.55));
        c.T(r, { scale: 0.5, opacity: 0.9 }, { scale: 3.4, opacity: 0, duration: 2.0, ease: "power1.out", repeat: cyc(c.dur - 0.3, 2.0) }, c.t0 + 0.3 + k * 0.5);
      }
    },

    // a bright band sweeps over the hero between crosshair lines: look, detect, measure, analyse
    scan: function (c) {
      var k;
      var vl = abs(c.gb, CX - 1.5, 330, 3, 1360, "background-color:" + rgba(c.fg, 0.25) + ";");
      var hl = abs(c.gb, 100, CY - 1.5, 880, 3, "background-color:" + rgba(c.fg, 0.25) + ";");
      c.T(vl, { scaleY: 0 }, { scaleY: 1, duration: 0.9, ease: "power3.out" }, c.t0 + 0.2);
      c.T(hl, { scaleX: 0 }, { scaleX: 1, duration: 0.9, ease: "power3.out" }, c.t0 + 0.3);
      for (k = 0; k < 9; k++) {
        var d = abs(c.gb, CX - 8, 400 + k * 150 - 8, 16, 16, "border-radius:50%;background-color:" + c.fg + ";");
        c.T(d, { scale: 0 }, { scale: 1, duration: 0.5, ease: "back.out(2)" }, c.sp + k * 0.07);
      }
      var band = abs(c.gf, 0, 0, W, 260, "background:linear-gradient(180deg," + rgba(c.ac, 0) + "," + rgba(c.ac, 0.6) + " 50%," + rgba(c.ac, 0) + ");");
      c.T(band, { y: 300 }, { y: 1250, duration: 2.3, ease: "sine.inOut", yoyo: true, repeat: cyc(c.dur - 0.2, 2.3) }, c.t0 + 0.2);
      c.heroTo(c.t0, 0.95, { x: 0, y: 0, scale: 1.0 }, "power3.inOut");
    },

    // ghost copies and speed streaks: blur, chaos, speed, overload
    smear: function (c) {
      var k, rng = c.rng;
      for (k = 0; k < 5; k++) {
        var g = abs(c.gb, CX - D / 2, CY - D / 2, D, D,
          "background-color:" + rgba(c.tone, 0.30 - k * 0.04) + ";clip-path:" + poly(c.cfg.shape) + ";");
        var dd = 1.0 + k * 0.12;
        c.T(g, { x: -(k + 1) * 34 }, { x: (k + 1) * 34, duration: dd, ease: "sine.inOut", yoyo: true, repeat: cyc(c.dur, dd) }, c.t0 + 0.1);
      }
      for (k = 0; k < 9; k++) {
        var w = 460 + rng() * 480, h = 8 + rng() * 10, y = 360 + rng() * 1150, d = 1.1 + rng() * 1.1;
        var s = abs(c.gf, 0, y, w, h, "background-color:" + (k % 3 === 0 ? c.ac : rgba(c.fg, 0.45)) + ";");
        c.T(s, { x: -w - 50 }, { x: W + 50, duration: d, ease: "none", repeat: cyc(c.dur, d) }, c.t0 + rng() * 0.8);
      }
      c.heroTo(c.t0, 0.95, { x: 0, y: 0, scale: 1.0 }, "power3.inOut");
    },

    // rings expanding from the hero: signal, spread, impact, consequence
    ripple: function (c) {
      var k;
      for (k = 0; k < 5; k++) {
        var r = ring(c.gb, CX, CY, D * 0.9, 6, rgba(c.ac, 0.9));
        c.T(r, { scale: 0.55, opacity: 0.9 }, { scale: 2.4, opacity: 0, duration: 2.4, ease: "power1.out", repeat: cyc(c.dur - 0.2, 2.4) }, c.t0 + 0.2 + k * 0.48);
      }
      var pulses = Math.max(2, 2 * Math.floor((c.dur - 0.15) / 1.2));
      c.T(c.halo, { scale: 1 }, { scale: 1.25, duration: 0.6, ease: "sine.inOut", yoyo: true, repeat: pulses - 1 }, c.t0 + 0.1);
      c.heroTo(c.t0, 0.95, { x: 0, y: 0, scale: 0.9 }, "power3.inOut");
    },

    // stacked rotating copies of the shape: depth, layers, many parts, filling in
    layers: function (c) {
      var n = c.cfg.count || 5, k;
      for (k = 0; k < n; k++) {
        var sz = D * (1.1 + k * 0.22);
        var e = abs(c.gb, CX - sz / 2, CY - sz / 2, sz, sz,
          "background-color:" + rgba(k % 2 ? c.ac : c.fg, Math.max(0.05, 0.20 - k * 0.022)) + ";clip-path:" + poly(c.cfg.shape) + ";");
        c.T(e, { scale: 0.3, rotation: 0 }, { scale: 1, duration: 1.1, ease: "power3.out" }, c.t0 + 0.15 + k * 0.12);
        c.T(e, { rotation: 0 }, { rotation: (k % 2 ? -1 : 1) * (8 + k * 3) * c.dur, duration: c.dur, ease: "none" }, c.t0);
      }
      c.heroTo(c.t0, 0.95, { x: 0, y: 0, scale: 0.8 }, "power3.inOut");
    },

    // particles streaming across the whole canvas: time, data, travel, flow
    flow: function (c) {
      var dir = c.cfg.dir || "right", horiz = (dir === "left" || dir === "right");
      var sgn = (dir === "right" || dir === "down") ? 1 : -1;
      var rng = c.rng, k, len = (horiz ? W : H) + 120;
      for (k = 0; k < 34; k++) {
        var size = 10 + rng() * 26, speed = 260 + rng() * 520, u0 = rng();
        var lane = horiz ? 260 + rng() * 1300 : 60 + rng() * 960;
        var start = sgn > 0 ? -60 : (horiz ? W : H) + 60;
        var col = (k % 4 === 0) ? c.ac : rgba(c.fg, 0.35 + rng() * 0.3);
        var p = abs(c.gb, horiz ? start : lane, horiz ? lane : start, size, size, "border-radius:50%;background-color:" + col + ";");
        var prop = horiz ? "x" : "y", from0 = sgn * len * u0, full = sgn * len;
        var f = {}, t = {};
        f[prop] = from0; t[prop] = full;
        t.duration = Math.max(0.05, len * (1 - u0) / speed); t.ease = "none";
        c.T(p, f, t, c.t0);
        var f2 = {}, t2 = {};
        f2[prop] = 0; t2[prop] = full;
        t2.duration = len / speed; t2.ease = "none"; t2.repeat = cyc(Math.max(0.1, c.dur - t.duration), len / speed);
        c.T(p, f2, t2, c.t0 + t.duration);
      }
      c.heroTo(c.t0, 0.95, { x: 0, y: 0, scale: 0.9 }, "power3.inOut");
    }
  };

  // ------------------------------------------------------------------- words
  function addWord(c) {
    var words = String(c.cfg.word || "").split(/\s+/).filter(Boolean).slice(0, 3);
    if (!words.length) return;
    var maxLen = Math.max.apply(null, words.map(function (w) { return w.length; }));
    var cap = words.length > 1 ? 150 : 200;                       // stacked words stay clear of the hero ring
    var fs = Math.max(110, Math.min(cap, Math.floor(900 / (maxLen * 0.72))));
    var top = words.length > 1 ? 210 : 250;
    var box = abs(c.gf, 80, top, 920, Math.round(fs * words.length * 0.98) + 24,
      "text-align:center;color:" + c.fg + ";font-weight:900;font-size:" + fs + "px;line-height:0.96;" +
      "letter-spacing:-0.02em;text-transform:uppercase;text-shadow:0 8px 40px rgba(0,0,0,0.35);");
    words.forEach(function (w, wi) {
      var line = el("display:block;white-space:nowrap;", box);
      w.split("").forEach(function (ch, li) {
        var s = el("display:inline-block;", line);
        s.textContent = ch;
        c.T(s, { y: 120, opacity: 0, rotation: 8 }, { y: 0, opacity: 1, rotation: 0, duration: 0.75, ease: "power4.out" }, c.sp + wi * 0.35 + li * 0.04);
      });
    });
    c.T(box, { y: 0 }, { y: -18, duration: Math.max(0.5, c.dur - 0.7), ease: "none" }, c.t0 + 0.6);
  }

  // ------------------------------------------------------------ finance recipes (installed by install_finance_recipes.py)
  // compound: gold bars (compound interest) grow past plain-interest bars at four year milestones.  cfg.fin = {amount, rate, years}
  // spread:   YOU -> BANK -> BORROWER stack; money goes down as deposit and loan, comes back up as 1% and 7%.  cfg.fin = {amount, loan, save}
  var FIN_FONT = "Inter,'DejaVu Sans',Arial,sans-serif";
  function fin_money(x) {
    if (x >= 1e6) return "$" + (x / 1e6).toFixed(1) + "M";
    if (x >= 1e5) return "$" + Math.round(x / 1e3) + "K";
    return "$" + String(Math.round(x)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }
  function fin_pct(x) { return String(Math.round(x * 100) / 100) + "%"; }
  function fin_label(parent, cx, y, w, txt, size, color, weight) {
    var e = abs(parent, cx - w / 2, y, w, size * 1.3,
      "text-align:center;white-space:nowrap;line-height:" + Math.round(size * 1.3) + "px;font:" + (weight || 800) + " " + size + "px/" + Math.round(size * 1.3) + "px " + FIN_FONT + ";color:" + color + ";");
    e.textContent = txt;
    return e;
  }

  RECIPES.compound = function (c) {
    var f = c.cfg.fin || {}, amount = f.amount || 1000, rate = f.rate || 7, years = f.years || 30, r = rate / 100, k;
    var ms = [], comp = [], plain = [], top;
    for (k = 1; k <= 4; k++) { var m = Math.max(1, Math.round(years * k / 4)); if (ms.indexOf(m) < 0) ms.push(m); }
    for (k = 0; k < ms.length; k++) { comp.push(amount * Math.pow(1 + r, ms[k])); plain.push(amount * (1 + r * ms[k])); }
    top = comp[comp.length - 1];
    var base = 1500, maxH = 700, slot = 800 / ms.length, step = Math.max(0.3, (c.dur - 2.0) / ms.length), grow = Math.min(1.0, step * 1.2);
    var line = abs(c.gb, 100, base, 880, 4, "background-color:" + rgba(c.fg, 0.5) + ";transform-origin:0 50%;");
    c.T(line, { scaleX: 0 }, { scaleX: 1, duration: 0.7, ease: "power3.out" }, c.t0 + 0.3);
    for (k = 0; k < ms.length; k++) {
      var cx = 140 + slot * (k + 0.5), t = c.sp + 0.2 + k * step, hc = Math.max(8, maxH * comp[k] / top), hp = Math.max(8, maxH * plain[k] / top);
      var bp = abs(c.gb, cx - 84, base - hp, 76, hp, "background-color:" + rgba(c.fg, 0.38) + ";border-radius:10px 10px 0 0;transform-origin:50% 100%;");
      var bc = abs(c.gb, cx + 8, base - hc, 76, hc, "background-color:" + c.ac + ";border-radius:10px 10px 0 0;transform-origin:50% 100%;");
      c.T(bp, { scaleY: 0 }, { scaleY: 1, duration: grow, ease: "power3.out" }, t);
      c.T(bc, { scaleY: 0 }, { scaleY: 1, duration: grow, ease: "back.out(1.2)" }, t + 0.1);
      var v = fin_label(c.gf, cx + 46, base - hc - 62, 200, fin_money(comp[k]), 44, c.ac, 800);
      c.T(v, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.45, ease: "power2.out" }, t + grow);
      var yr = fin_label(c.gf, cx, base + 26, 200, "YR " + ms[k], 36, rgba(c.fg, 0.75), 700);
      c.T(yr, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, t);
    }
    var lg = abs(c.gf, 150, 1640, 780, 60, "");
    abs(lg, 0, 14, 32, 32, "border-radius:8px;background-color:" + c.ac + ";");
    var l1 = fin_label(lg, 250, 6, 340, "Compound", 40, c.fg, 700); l1.style.left = "50px"; l1.style.textAlign = "left";
    abs(lg, 400, 14, 32, 32, "border-radius:8px;background-color:" + rgba(c.fg, 0.38) + ";");
    var l2 = fin_label(lg, 640, 6, 340, "Plain interest", 40, c.fg, 700); l2.style.left = "450px"; l2.style.textAlign = "left";
    c.T(lg, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: "power2.out" }, c.sp);
    var fin = fin_label(c.gf, CX, 1730, 960, years + " years: " + fin_money(comp[comp.length - 1]) + " vs " + fin_money(plain[plain.length - 1]), 52, c.ac, 800);
    c.T(fin, { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 0.6, ease: "back.out(1.6)" }, Math.min(c.t0 + c.dur - 0.9, c.sp + 0.2 + ms.length * step + grow));
    c.heroTo(c.t0, 0.95, { x: 0, y: -640, scale: 0.34 }, "power3.inOut");
  };

  RECIPES.spread = function (c) {
    var f = c.cfg.fin || {}, amount = f.amount || 1000, loan = f.loan || 7, save = Math.min(f.save == null ? 1 : f.save, loan);
    var ys = [560, 960, 1360], NW = 560, NH = 190, names = [["YOU", "saver"], ["THE BANK", "middleman"], ["BORROWER", "needs a loan"]], k;
    for (k = 0; k < 3; k++) {
      var card = abs(c.gb, CX - NW / 2, ys[k], NW, NH,
        "border-radius:28px;background-color:" + rgba(c.fg, 0.1) + ";box-shadow:inset 0 0 0 5px " + (k === 1 ? c.ac : rgba(c.fg, 0.8)) + ";");
      c.T(card, { scale: 0, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.5)" }, c.sp + k * 0.35 * Math.min(1, c.dur / 5));
      var tt = fin_label(c.gf, CX, ys[k] + 38, NW, names[k][0], 64, c.fg, 800);
      var ss = fin_label(c.gf, CX, ys[k] + 120, NW, names[k][1], 36, rgba(c.fg, 0.7), 600);
      c.T(tt, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, c.sp + k * 0.35 + 0.3);
      c.T(ss, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, c.sp + k * 0.35 + 0.3);
    }
    function pipe(i, x, down, col, txt, at) {
      var y0 = ys[i] + NH + 6, len = ys[i + 1] - y0 - 6;
      var ln = abs(c.gb, x - 3, y0, 6, len, "background-color:" + col + ";transform-origin:50% " + (down ? "0%" : "100%") + ";");
      c.T(ln, { scaleY: 0 }, { scaleY: 1, duration: 0.6, ease: "power3.out" }, at);
      for (var j = 0; j < 2; j++) {
        var dot = abs(c.gf, x - 14, down ? y0 - 14 : y0 + len - 14, 28, 28, "border-radius:50%;background-color:" + col + ";");
        c.T(dot, { y: 0, opacity: 0 }, { y: down ? len : -len, opacity: 1, duration: 1.3, ease: "none", repeat: cyc(c.dur - (at - c.t0) - 0.6, 1.3) }, at + 0.5 + j * 0.65);
      }
      var tx = fin_label(c.gf, x + (down ? -200 : 200), y0 + len / 2 - 22, 360, txt, 38, col, 700);
      c.T(tx, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, at + 0.5);
    }
    var inkSoft = rgba(c.fg, 0.9), q = Math.min(1, Math.max(0.3, (c.dur - 1.2) / 5.4));   // squeeze the build-up into short scenes
    pipe(0, CX - 130, true, inkSoft, "deposit " + fin_money(amount), c.sp + 1.2 * q);
    pipe(1, CX - 130, true, inkSoft, "loan " + fin_money(amount), c.sp + 1.8 * q);
    pipe(0, CX + 130, false, c.ac, fin_pct(save) + " = " + fin_money(amount * save / 100), c.sp + 2.6 * q);
    pipe(1, CX + 130, false, c.ac, fin_pct(loan) + " = " + fin_money(amount * loan / 100), c.sp + 3.2 * q);
    var keep = abs(c.gb, 140, 1610, 800, 120, "border-radius:22px;background-color:" + c.ac + ";");
    var kt = fin_label(c.gf, CX, 1632, 780, "BANK KEEPS " + fin_money(amount * (loan - save) / 100), 66, c.bg, 800);
    var at = Math.min(c.t0 + c.dur - 1.0, c.sp + 4.2 * q);
    c.T(keep, { scale: 0.7, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.5, ease: "back.out(1.6)" }, at);
    c.T(kt, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, at + 0.15);
    c.heroTo(c.t0, 0.95, { x: 0, y: -640, scale: 0.34 }, "power3.inOut");
  };

  // -------------------------------------------------------------------- build
  window.PMR = {
    recipes: Object.keys(RECIPES),
    shapes: Object.keys(SHAPE_FN),
    build: function (story, S, total) {
      var pal = story.palette, scenes = story.scenes, n = scenes.length, i;
      var stage = document.getElementById("stage");
      var tl = gsap.timeline({ paused: true });
      var seen = new Set();
      function T(target, from, to, pos) {
        if (!seen.has(target)) { seen.add(target); gsap.set(target, from); }
        var o = {}, key;
        for (key in to) o[key] = to[key];
        o.immediateRender = false;
        tl.fromTo(target, from, o, pos);
      }
      function resolve(cfg) {
        var bg = pal[cfg.bg] || pal.ink;
        var fg = contrast(bg, pal.paper) >= contrast(bg, pal.ink) ? pal.paper : pal.ink;
        var ac = contrast(bg, pal.accent) >= 2.2 ? pal.accent : fg;
        var tone = pal[cfg.tone] || pal.accent;
        if (contrast(bg, tone) < 2.2) tone = fg;
        return { bg: bg, fg: fg, ac: ac, tone: tone };
      }

      // backgrounds: one persistent layer per scene, revealed by a circular bloom from the hero
      var bgs = [];
      for (i = 0; i < n; i++) {
        var col = resolve(scenes[i]).bg;
        var b = abs(stage, 0, 0, W, H, "background-color:" + col + ";z-index:" + (10 + 2 * i) + ";");
        bgs.push(b);
        if (i > 0) {
          T(b, { clipPath: "circle(0% at 50% 56%)" }, { clipPath: "circle(90% at 50% 56%)", duration: 0.9, ease: "power3.inOut" }, S[i].start);
        }
      }
      stage.style.backgroundColor = resolve(scenes[0]).bg;

      // drifting dot texture (constant motion everywhere), light dots on dark scenes, dark on light
      var texCss = "position:absolute;left:-200px;top:-200px;width:1480px;height:2320px;z-index:300;background-size:90px 90px;";
      var texD = el(texCss + "background-image:radial-gradient(circle,rgba(255,255,255,0.11) 3px,transparent 3.6px);", stage);
      var texL = el(texCss + "background-image:radial-gradient(circle,rgba(0,0,0,0.10) 3px,transparent 3.6px);", stage);
      var steps = Math.max(1, Math.round(total / 2.0));
      T(texD, { x: 0 }, { x: -90 * steps, duration: total, ease: "none" }, 0);
      T(texL, { x: 0 }, { x: -90 * steps, duration: total, ease: "none" }, 0);
      var dOp = lum(resolve(scenes[0]).bg) < 0.25 ? 1 : 0;
      T(texD, { opacity: dOp }, { opacity: dOp, duration: 0.01 }, 0);
      T(texL, { opacity: 1 - dOp }, { opacity: 1 - dOp, duration: 0.01 }, 0);
      for (i = 1; i < n; i++) {
        var nd = lum(resolve(scenes[i]).bg) < 0.25 ? 1 : 0;
        var pd = lum(resolve(scenes[i - 1]).bg) < 0.25 ? 1 : 0;
        if (nd !== pd) {
          T(texD, { opacity: pd }, { opacity: nd, duration: 0.5, ease: "power1.inOut" }, S[i].start + 0.2);
          T(texL, { opacity: 1 - pd }, { opacity: 1 - nd, duration: 0.5, ease: "power1.inOut" }, S[i].start + 0.2);
        }
      }

      var back = abs(stage, 0, 0, W, H, "z-index:500;");
      abs(stage, 0, 0, W, H, "z-index:900;background:radial-gradient(ellipse at 50% 52%,rgba(0,0,0,0) 55%,rgba(0,0,0,0.28) 100%);");
      var fx = abs(stage, 0, 0, W, H, "z-index:1100;");

      // hero: outer (position/scale) > spin (continuous rotation) > body (morph, breathing)
      var r0 = resolve(scenes[0]);
      var heroOuter = abs(stage, CX - D / 2, CY - D / 2, D, D, "z-index:1000;");
      var halo = abs(heroOuter, -D * 0.18, -D * 0.18, D * 1.36, D * 1.36,
        "border-radius:50%;background-color:" + r0.tone + ";filter:blur(70px);opacity:0.35;");
      var spin = abs(heroOuter, 0, 0, D, D, "");
      var body = abs(spin, 0, 0, D, D, "background-color:" + r0.tone + ";clip-path:" + poly(scenes[0].shape) + ";");
      abs(body, 0, 0, D, D, "background:linear-gradient(145deg,rgba(255,255,255,0.35),rgba(255,255,255,0) 45%,rgba(0,0,0,0.35));");
      abs(body, D * 0.12, D * 0.08, D * 0.46, D * 0.30, "border-radius:50%;background:radial-gradient(ellipse,rgba(255,255,255,0.55),rgba(255,255,255,0) 70%);");
      function sat(h) { var c = h2r(h), mx = Math.max(c[0], c[1], c[2]), mn = Math.min(c[0], c[1], c[2]); return (mx - mn) / 255; }
      function coreCol(t) {
        if (sat(t) < 0.16) return pal.accent;                     // neutral hero: tint the core with the accent
        return lum(t) > 0.35 ? mix(t, "#000000", 0.32) : mix(t, "#ffffff", 0.36);
      }
      var core = abs(body, D * 0.27, D * 0.27, D * 0.46, D * 0.46, "background-color:" + coreCol(r0.tone) + ";clip-path:" + poly(scenes[0].shape) + ";");
      var notch = abs(spin, D * 0.46, -D * 0.045, D * 0.08, D * 0.08, "border-radius:50%;background-color:" + r0.fg + ";");

      var hs = { x: 0, y: 0, scale: 0.15 };
      gsap.set(heroOuter, hs);
      function heroTo(time, d, state, ease) {
        var from = { x: hs.x, y: hs.y, scale: hs.scale }, to = { duration: d, ease: ease || "power3.inOut" }, k;
        for (k in state) to[k] = state[k];
        T(heroOuter, from, to, time);
        for (k in state) hs[k] = state[k];
      }
      T(spin, { rotation: 0 }, { rotation: 14 * total, duration: total, ease: "none" }, 0);
      T(core, { rotation: 0 }, { rotation: -22 * total, duration: total, ease: "none" }, 0);
      T(body, { scale: 1 }, { scale: 1.035, duration: 1.7, ease: "sine.inOut", yoyo: true, repeat: cyc(total, 1.7) }, 0);

      var coreOn = true;
      function addArt(c, rc) {
        var S0 = D * 0.6;
        var artCol = contrast(rc.tone, pal.paper) >= contrast(rc.tone, pal.ink) ? pal.paper : pal.ink;
        var wrap = abs(heroOuter, D * 0.5 - S0 / 2, D * 0.5 - S0 / 2, S0, S0, "color:" + artCol + ";");
        var inner = abs(wrap, 0, 0, S0, S0, "");
        inner.innerHTML = c.cfg.artSvg.replace(/@(fg|tone|accent|paper|ink|soft)/g, function (m, k) {
          return k === "fg" ? artCol : k === "tone" ? rc.tone : pal[k];
        });
        var svg = inner.firstElementChild;
        svg.setAttribute("width", S0); svg.setAttribute("height", S0);
        svg.style.cssText = "display:block;overflow:visible;";
        T(wrap, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1, duration: 0.7, ease: "back.out(1.5)" }, c.sp - 0.1);
        var shapes = svg.querySelectorAll("path,circle,ellipse,line,polyline,polygon,rect"), k;
        for (k = 0; k < shapes.length; k++) {
          var sh = shapes[k], cs = getComputedStyle(sh);
          var hasFill = cs.fill !== "none" && cs.fillOpacity !== "0";
          var hasStroke = cs.stroke !== "none" && parseFloat(cs.strokeWidth) > 0;
          if (hasStroke && !hasFill) {
            sh.setAttribute("pathLength", "1");
            sh.style.strokeDasharray = "1";
            T(sh, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.0, ease: "power2.inOut" }, c.sp + k * 0.12);
          } else {
            T(sh, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: "power2.out" }, c.sp + 0.1 + k * 0.1);
          }
        }
        T(inner, { y: -10, rotation: -2 }, { y: 10, rotation: 2, duration: 1.9, ease: "sine.inOut", yoyo: true, repeat: cyc(c.dur, 1.9) }, c.t0);
        if (c.i < n - 1) T(wrap, { opacity: 1 }, { opacity: 0, duration: 0.35, ease: "power2.in" }, c.t1 - 0.2);
      }

      var prev = r0, prevShape = scenes[0].shape;
      for (i = 0; i < n; i++) {
        var cfg = scenes[i], t0 = S[i].start, dur = S[i].dur;
        var rc = resolve(cfg);
        var c = {
          T: T, tl: tl, i: i, t0: t0, dur: dur, sp: t0 + S[i].speakFrom, spf: S[i].speakFor, t1: t0 + dur,
          cfg: cfg, fg: rc.fg, ac: rc.ac, bg: rc.bg, tone: rc.tone, heroTo: heroTo, halo: halo,
          rng: mulberry32(i * 977 + 13)
        };
        if (i === 0) {
          // entrance of the hero
          var lastEnd = 0;
          c.heroTo = function (time, d, state, ease) {
            var st = Math.max(time, t0 + 0.15, lastEnd), dd = lastEnd === 0 ? 1.0 : d;
            heroTo(st, dd, state, lastEnd === 0 ? "back.out(1.4)" : ease);
            lastEnd = st + dd;
          };
        } else {
          var shape = cfg.shape;
          T(body, { clipPath: poly(prevShape) }, { clipPath: poly(shape), duration: 0.95, ease: "power3.inOut" }, t0);
          T(core, { clipPath: poly(prevShape) }, { clipPath: poly(shape), duration: 0.95, ease: "power3.inOut" }, t0);
          T(body, { backgroundColor: prev.tone }, { backgroundColor: rc.tone, duration: 0.95, ease: "power2.inOut" }, t0);
          T(halo, { backgroundColor: prev.tone }, { backgroundColor: rc.tone, duration: 0.95, ease: "power2.inOut" }, t0);
          T(core, { backgroundColor: coreCol(prev.tone) }, { backgroundColor: coreCol(rc.tone), duration: 0.95, ease: "power2.inOut" }, t0);
          T(notch, { backgroundColor: prev.fg }, { backgroundColor: rc.fg, duration: 0.95, ease: "power2.inOut" }, t0);
          prevShape = shape;
        }
        prev = rc;

        c.gb = abs(back, 0, 0, W, H, "");
        c.gf = abs(fx, 0, 0, W, H, "");
        T(c.gb, { opacity: 0 }, { opacity: 1, duration: 0.45, ease: "power2.out" }, t0 + 0.25);
        T(c.gf, { opacity: 0 }, { opacity: 1, duration: 0.45, ease: "power2.out" }, t0 + 0.25);
        if (i < n - 1) {
          T(c.gb, { opacity: 1 }, { opacity: 0, duration: 0.4, ease: "power2.in" }, t0 + dur - 0.15);
          T(c.gf, { opacity: 1 }, { opacity: 0, duration: 0.4, ease: "power2.in" }, t0 + dur - 0.15);
        }
        (RECIPES[cfg.recipe] || RECIPES.orbit)(c);
        if (cfg.artSvg) {
          addArt(c, rc);
          if (coreOn) { T(core, { opacity: 1 }, { opacity: 0, duration: 0.4, ease: "power2.out" }, c.t0 + 0.2); coreOn = false; }
        } else if (!coreOn) {
          T(core, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.in" }, c.t0 + 0.1); coreOn = true;
        }
        addWord(c);
      }
      return tl;
    }
  };
})();
