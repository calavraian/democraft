/**
 * DemoCraft v1.4 Deterministic FX Studio Primitives (Zero dependencies)
 * Pure functions of time `t` / progress `p` for Chromium CDP rendering.
 * Exposes `window.DemoCraftFX` (browser) and `module.exports` (CommonJS).
 */
(function (root) {
  "use strict";

  const M = Math, mx = M.max, mn = M.min, ab = M.abs, fl = M.floor, pw = M.pow, PI = M.PI;
  const n = (v, d = 0) => (typeof v === "number" && Number.isFinite(v) ? v : d);
  const g = (v, d, lo = -1e9, hi = 1e9) => mx(lo, mn(hi, n(v, d)));
  const f = (v, d = 2) => "" + Number(n(v).toFixed(d));
  const f3 = (v) => f(v, 3);
  const sId = (id, d = "dc-fx") => String(id || d).replace(/[^A-Za-z0-9_-]/g, "") || d;
  const sCol = (c, d = "#000") => String(c || d).replace(/[<>"';]/g, "").trim() || d;
  const POS = { position: "absolute", pointerEvents: "none" };
  const abs = (o) => ({ ...POS, inset: "0", ...o });
  const bm = (m, o) => abs({ mixBlendMode: m, ...o });
  const rg = (c, a) => `rgba(${c},${f3(a)})`;
  const stops = (c, a, pts) => pts.map(([p, w]) => `${rg(c, a * w)} ${f(p)}%`).join(", ");
  const ell = (rx, ry, x, y, s) => `radial-gradient(ellipse ${f(rx)}px ${f(ry)}px at ${f(x)}% ${f(y)}%, ${s})`;
  const blurF = (id, p, sd) => `<filter id="${id}" x="-${p}%" y="-${p}%" width="${100+2*p}%" height="${100+2*p}%"><feGaussianBlur stdDeviation="${sd}"/></filter>`;
  const NS = 'xmlns="http://www.w3.org/2000/svg"';
  const svgUri = (s) => "data:image/svg+xml;utf8," + encodeURIComponent(s);
  const svgEl = (w, h, body, attr = 'width="100%" height="100%" preserveAspectRatio="none" style="position:absolute;inset:0;pointer-events:none;"') =>
    `<svg ${NS} viewBox="0 0 ${f(w,0)} ${f(h,0)}" ${attr}>${body}</svg>`;
  const pathEl = (d, c, sw, op, ex = "") => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${f(sw)}" stroke-linecap="round" opacity="${op}"${ex}/>`;
  const spot = (o, dx, dy) => [n(o.xPct, 50), n(o.yPct, 50), g(o.rxPx, dx, 20), g(o.ryPx, dy, 20)];
  const toRgb = (c, fb = "24,24,27") => {
    const r = sCol(c, fb);
    if (/^\d+\s*,\s*\d+\s*,\s*\d+$/.test(r)) return r.replace(/\s+/g, "");
    const m = r.match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (!m) return fb;
    const h = m[1].length === 3 ? m[1].replace(/./g, "$&$&") : m[1];
    return [0,2,4].map((i) => parseInt(h.slice(i, i + 2), 16)).join(",");
  };
  const normBox = (o, pad) => {
    const W = g(o.width, 1920, 1), H = g(o.height, 1080, 1), b = o.boundsNorm;
    const a = Array.isArray(b) && b.length >= 4 ? b : b && typeof b === "object" ? [b.x, b.y, b.w, b.h] : [.2,.2,.6,.6];
    const x = g(a[0], .2, 0, 1), y = g(a[1], .2, 0, 1), w = g(a[2], .6, 0, 1-x), h = g(a[3], .6, 0, 1-y);
    const rx = clamp(x*W - pad, 0, W), ry = clamp(y*H - pad, 0, H);
    return [W, H, rx, ry, clamp(w*W + pad*2, 1, W-rx), clamp(h*H + pad*2, 1, H-ry)];
  };

  /** 1. Motion Math & Physics */
  const fx = {};
  const clamp = (fx.clamp = (v, lo = 0, hi = 1) => mx(lo, mn(hi, n(v, lo))));
  const mix = (fx.mix = (a, b, t) => a + (b - a) * t);
  const ramp = (fx.ramp = (t, t0, t1, ease) => {
    const p = t1 === t0 ? (t >= t1 ? 1 : 0) : clamp((t - t0) / (t1 - t0));
    return typeof ease === "function" ? ease(p) : p;
  });
  fx.stagger = (t, i, s, step, dur, ease) => {
    const t0 = n(s) + n(i) * n(step, .08);
    return ramp(t, t0, t0 + g(dur, .4, 1e-4), ease);
  };
  const bezier = (fx.bezier = (x1, y1, x2, y2) => {
    const cx = 3*x1, bx = 3*(x2-x1) - cx, ax = 1 - cx - bx;
    const cy = 3*y1, by = 3*(y2-y1) - cy, ay = 1 - cy - by;
    const ev = (a, b, c, u) => ((a*u + b)*u + c)*u;
    return (t) => {
      const x = clamp(t);
      if (x <= 0 || x >= 1 || (x1 === y1 && x2 === y2)) return x;
      let u = x, lo = 0, hi = 1;
      for (let i = 0; i < 12; i++) {
        const e = ev(ax, bx, cx, u) - x, d = (3*ax*u + 2*bx)*u + cx;
        if (ab(e) < 1e-6) break;
        if (e < 0) lo = u; else hi = u;
        const nx = ab(d) > 1e-6 ? u - e/d : -1;
        u = nx > lo && nx < hi ? nx : .5*(lo + hi);
      }
      return ev(ay, by, cy, u);
    };
  });
  const EASE = (fx.EASE = {
    linear: (t) => clamp(t), snappy: bezier(.2,.9,.2,1), out: bezier(.16,1,.3,1),
    smooth: bezier(.42,0,.2,1), swift: bezier(.55,0,.1,1), exit: bezier(.4,0,1,.85),
    anticip: bezier(.55,-.38,.35,1), overshoot: bezier(.22,1.28,.36,1),
  });
  fx.velocityAt = (fn, t, dt) => {
    const h = g(dt, 1/60, 1e-5), t0 = mx(0, t - h);
    return (fn(t + h) - fn(t0)) / (t + h - t0);
  };
  fx.lagged = (fn, t, d) => fn(mx(0, n(t) - g(d, .06, 0)));
  fx.dampedSettle = (p, o = {}) => {
    const u = clamp(p);
    if (u <= 0 || u >= 1) return u;
    const w = PI*2*g(o.freq, 1.5, .25), d = g(o.decay, 4.5, .5), a = g(o.amp, 1, 0, 1.5);
    const raw = (x) => 1 - M.exp(-d*x)*(M.cos(w*x)*a + 1 - a);
    return raw(u) - (raw(1) - 1)*u*u;
  };

  /** 2. Lamp Spotlight & Feathered SVG Card Cutout */
  fx.lampLightPoolStyle = (o = {}) => {
    const [x, y, rx, ry] = spot(o, 280, 190);
    const dim = g(o.dimOpacity, .36, 0, .85), warm = g(o.warmOpacity, .16, 0, .6);
    const gl = clamp(warm + g(o.bounce, .12, 0, .5)*.35, 0, .65);
    return bm("normal", {
      background: `${ell(rx*.75, ry*.75, x, y, stops("255,244,214", 1, [[0,gl],[52,warm*.45],[100,0]]))}, ${ell(rx, ry, x, y, stops("70,56,38", dim, [[0,0],[42,.08],[66,.32],[86,.72],[100,1]]))}`,
    });
  };
  fx.lampTheaterOverlay = (o = {}) => {
    const [x, y, rx, ry] = spot(o, 300, 210), fp = g(o.flickerP, 1, 0, 1), ang = n(o.beamAngleDeg, -16);
    const gain = fp >= 1 ? 1 : clamp(.76 + .24*fp + M.sin(fp*41)*.14*(1-fp), .55, 1.05);
    const dim = clamp(g(o.dimOpacity, .88, 0, .98)*gain, 0, .98);
    const tx = x + M.tan((ang*PI)/180)*y, bh = clamp((rx/1920)*115, 10, 38), by = clamp(y + 14, y, 102);
    const bSvg = `<svg ${NS} viewBox="0 0 100 100" preserveAspectRatio="none"><defs>${blurF("b",30,3.4)}<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#ffe8bc" stop-opacity="0.92"/><stop offset="55%" stop-color="#ffe8bc" stop-opacity="0.34"/><stop offset="92%" stop-color="#ffe8bc" stop-opacity="0"/></linearGradient></defs><polygon points="${f(tx-4.5)},-4 ${f(tx+4.5)},-4 ${f(x+bh)},${f(by)} ${f(x-bh)},${f(by)}" fill="url(#g)" filter="url(#b)"/></svg>`;
    return {
      dimStyle: bm("multiply", { background: ell(rx, ry, x, y, stops("14,12,10", dim, [[0,0],[32,.04],[52,.18],[70,.48],[86,.82],[100,1]])) }),
      glowStyle: bm("soft-light", { opacity: f3(clamp((1-fp)*.55*gain, 0, .65)), background: ell(rx*.9, ry*.9, x, y, stops("255,214,148", .95, [[0,1],[52,.44],[100,0]])) }),
      beamStyle: bm("screen", {
        opacity: f3(clamp(g(o.beamOpacity, .24, 0, .75)*gain, 0, .85)),
        backgroundImage: `url("${svgUri(bSvg)}")`, backgroundSize: "100% 100%", backgroundRepeat: "no-repeat",
      }),
      flickerGain: +f(gain, 4),
    };
  };
  fx.featheredCardMaskSvg = (o = {}) => {
    const id = sId(o.id, "dc-card-mask"), pad = g(o.padPx, 8, 0), [W, H, rx, ry, rw, rh] = normBox(o, pad);
    const box = `x="${f(rx)}" y="${f(ry)}" width="${f(rw)}" height="${f(rh)}" rx="${f(g(o.radiusPx,18,0))}"`;
    const rc = (a) => `<rect ${box} ${a}/>`, wh = `x="0" y="0" width="${f(W,0)}" height="${f(H,0)}"`;
    const halo = o.spillHex ? rc(`fill="none" stroke="${sCol(o.spillHex,"")}" stroke-width="${f(mx(4,pad*1.4))}" stroke-opacity="0.22" filter="url(#${id}-spill)"`) : "";
    return svgEl(W, H, `<defs>${blurF(`${id}-spill`,30,f(g(o.spillSigma,44,2)))}${blurF(`${id}-tight`,15,f(g(o.tightSigma,5,.5)))}<mask id="${id}-mask" maskUnits="userSpaceOnUse" ${wh}><rect ${wh} fill="#fff"/>${rc(`fill="#000" fill-opacity="0.48" filter="url(#${id}-spill)"`)}${rc(`fill="#000" filter="url(#${id}-tight)"`)}</mask></defs><rect ${wh} fill="${sCol(o.dimColor,"#0e0c0a")}" fill-opacity="${f3(g(o.dimOpacity,.84,0,1))}" mask="url(#${id}-mask)"/>${halo}`);
  };

  /** 3. Sharp 2.5D PageCam (CSS zoom anti-blur) & Optical DoF */
  const pageCamStyles = (fx.pageCamStyles = (o = {}) => {
    const W = g(o.vw, 1920, 1), H = g(o.vh, 1080, 1), cx = n(o.cx, W/2), cy = n(o.cy, H/2), z = g(o.zoom, 1, .1), ep = g(o.persp, 1400, 100)*z;
    return {
      zoom: f(z, 4), perspective: `${f(ep)}px`, transformOrigin: `${f(cx)}px ${f(cy)}px`,
      transform: `translate(${f(W/(2*z)-cx)}px, ${f(H/(2*z)-cy)}px) perspective(${f(ep)}px) rotateX(${f(o.rotX)}deg) rotateY(${f(o.rotY)}deg)`,
    };
  });
  fx.applyPageCam = (el, o = {}) => { const s = pageCamStyles(o); if (el && el.style) Object.assign(el.style, s); return s; };
  fx.dofBandStyle = (o = {}) => {
    const e = o.edge || "bottom", sz = f(g(o.heightPct, 24, 2, 60)) + "%", isH = e === "left" || e === "right";
    const to = { b: "top", t: "bottom", l: "right", r: "left" }[e[0]] || "top";
    const mask = `linear-gradient(to ${to}, ${stops("0,0,0", 1, [[0,1],[48,.52],[100,0]])})`;
    const pos = isH ? { top: "0", bottom: "0", [e]: "0", width: sz } : { left: "0", right: "0", [e === "top" ? "top" : "bottom"]: "0", height: sz };
    const b = n(o.blurPx, 10) < .1 ? "none" : `blur(${f(g(o.blurPx, 10, 0))}px)`;
    return { ...POS, ...pos, opacity: f3(g(o.opacity, 1, 0, 1)), backdropFilter: b, WebkitBackdropFilter: b, maskImage: mask, WebkitMaskImage: mask };
  };

  /** 4. Studio Surface Polish Kit */
  const SEEDS = [11, 29, 47, 67, 89, 113], GCACHE = [];
  const grainDataUri = (fx.grainDataUri = (idx) => {
    const i = ((fl(n(idx)) % 6) + 6) % 6;
    if (!GCACHE[i]) GCACHE[i] = svgUri(`<svg ${NS} width="160" height="160"><filter id="g"><feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" seed="${SEEDS[i]}" stitchTiles="stitch"/></filter><rect width="100%" height="100%" filter="url(#g)"/></svg>`);
    return GCACHE[i];
  });
  fx.grainStyle = (t, o = {}) => {
    const i = fl(fl(mx(0, n(t))*g(o.fps, 30, 1)) / mx(1, fl(n(o.stepFrames, 2)))) % 6;
    return bm("overlay", { backgroundImage: `url("${grainDataUri(i)}")`, backgroundRepeat: "repeat", backgroundSize: "160px 160px", opacity: f3(g(o.opacity, .045, 0, .35)) });
  };
  fx.vignetteStyle = (o = {}) => {
    const rgb = toRgb(o.color, "18,16,14"), i = g(o.innerAlpha, 0, 0, .5), oa = g(o.outerAlpha, .32, 0, .9);
    return abs({ background: `radial-gradient(ellipse 88% 82% at 50% 48%, ${stops(rgb, 1, [[46,i],[82,mix(i,oa,.34)],[100,oa]])}), radial-gradient(circle at 50% 50%, ${stops(rgb, oa, [[62,0],[100,.65]])})` });
  };
  fx.softShadow = (elev, o = {}) => {
    const e = g(elev, 2, 0);
    if (e <= 0) return "none";
    const rgb = toRgb(o.color, "24,24,27"), op = g(o.opacity, 1, 0, 2);
    return `0 ${f(1+e*1.5)}px ${f(3+e*3.2)}px ${rg(rgb,clamp((.055+e*.014)*op,0,.45))}, 0 ${f(6+e*9)}px ${f(18+e*22)}px ${f(-2-e*1.5)}px ${rg(rgb,clamp((.075+e*.024)*op,0,.55))}`;
  };
  fx.sheenStyle = (p, o = {}) => {
    const u = clamp(p), w = g(o.widthPct, 28, 6, 80), pos = mix(-w, 100+w, u), h = w*.5;
    return abs({ background: `linear-gradient(${f(n(o.angleDeg,115))}deg, ${stops("255,255,255", g(o.opacity,.28,0,.9)*M.sin(u*PI), [[pos-h,0],[pos,1],[pos+h,0]])})` });
  };

  /** 5. Directional SpeedBlur (1D rotated feGaussianBlur; disabled below 0.35) */
  fx.speedBlurFilterSvg = (o = {}) => {
    const id = sId(o.id, "dc-speed-blur"), vx = n(o.vx), vy = n(o.vy);
    const sd = mn(g(o.maxBlur, 24, 0), M.hypot(vx, vy)*g(o.strength, .018, 0));
    if (sd < .35) return { svg: "", filterUrl: "none", stdDeviation: 0, angleDeg: 0, rotateStyle: "none", counterRotateStyle: "none" };
    const ang = (M.atan2(vy, vx)*180)/PI;
    return { svg: `<svg ${NS} width="0" height="0" style="position:absolute;"><defs>${blurF(id,25,`${f(sd)} 0`)}</defs></svg>`, filterUrl: `url(#${id})`, stdDeviation: +f(sd), angleDeg: +f(ang), rotateStyle: `rotate(${f(-ang)}deg)`, counterRotateStyle: `rotate(${f(ang)}deg)` };
  };

  /** 6. Typography, Focus & Transitions */
  fx.blurSlideStyle = (p, o = {}) => {
    const u = clamp(p), b = (1-u)*g(o.blurPx, 10, 0);
    return { opacity: f3(clamp(u*1.25)), transform: `translate3d(0, ${f((1-u)*n(o.yPx,28))}px, 0)`, filter: b < .15 ? "none" : `blur(${f(b)}px)` };
  };
  fx.maskedRiseStyle = (p, o = {}) => {
    const u = clamp(p);
    return { display: "inline-block", opacity: u <= .001 ? "0" : "1", transform: `translate3d(0, ${f((1-u)*n(o.yPct,110))}%, 0)` };
  };
  fx.markerUnderlineSvg = (o = {}) => {
    const W = g(o.width, 260, 20), H = g(o.height, 22, 8), u = g(o.p, 1, 0, 1), ym = H*.62;
    const d = `M ${f(W*.03)} ${f(ym+H*.1)} Q ${f(W*.48)} ${f(ym-H*.24)} ${f(W*.97)} ${f(ym-H*.04)}`, len = M.hypot(W*.94, H*.22)*1.05;
    return svgEl(W, H, pathEl(d, sCol(o.color,"#f59e0b"), mx(3,H*.42), u<=.001?"0":"0.86", ` stroke-dasharray="${f(len)}" stroke-dashoffset="${f(len*(1-u))}" transform="rotate(${f(n(o.tiltDeg,-1.4))} ${f(W/2)} ${f(H/2)})"`), `id="${sId(o.id,"dc-marker")}" width="${f(W,0)}" height="${f(H,0)}" style="overflow:visible;display:block;"`);
  };
  fx.digitRollOffset = (val, lh) => `translateY(${f3(-(((n(val)%10)+10)%10)*n(lh,1))}em)`;
  fx.digitRollColumns = (from, to, p) => {
    const a = n(from), b = n(to), u = clamp(p), dl = (v) => ((""+v).split(".")[1]||"").length, dec = mx(dl(a), dl(b));
    const cur = u<=0 ? a : u>=1 ? b : mix(a, b, u), sc = ab(cur)*pw(10, dec);
    const str = (cur<0 ? "-" : "") + ab(cur).toFixed(dec), tot = (str.match(/\d/g)||[]).length;
    let seen = 0;
    return Array.from(str, (ch) => {
      if (ch < "0" || ch > "9") return { char: ch, isDigit: false, digit: null, wheel: 0, offsetEm: 0 };
      const pow = tot - 1 - seen++, pv = sc/pw(10, pow), k = fl(pv+1e-9), base = k%10, rem = pv - k;
      const frac = u<=0 || u>=1 ? 0 : pow === 0 ? mx(0, rem) : rem > .9 ? (rem-.9)*10 : 0, w = (base + frac)%10;
      return { char: ch, isDigit: true, digit: base, wheel: +f(w,4), offsetEm: +f(-w,4) };
    });
  };
  fx.flashCutStyle = (p, o = {}) => {
    const u = clamp(p), a = g(o.peak, .85, 0, 1)*(u<.25 ? u/.25 : pw(1-(u-.25)/.75, 2));
    return abs({ background: sCol(o.color,"#ffffff"), opacity: f3(a), display: a < .004 ? "none" : "block" });
  };
  fx.whipBrakeOffset = (p, o = {}) => {
    const u = clamp(p), d = n(o.distancePx, 960), s = n(o.dir, 1) < 0 ? -1 : 1;
    return u >= 1 ? 0 : u <= 0 ? s*d : +f(s*d*(1 - EASE.swift(u)));
  };
  fx.beforeAfterClip = (p, o = {}) => {
    const u = clamp(p), ov = g(o.overshoot, 0, 0, .18);
    const k = u<=0 || u>=1 ? u : clamp(u + (ov>0 ? M.sin(u*PI*1.5)*ov*(1-u) : 0));
    return { clipPath: `inset(0 ${f(100-k*100)}% 0 0)`, dividerLeftPct: +f(k*100) };
  };
  fx.reticleBracketsSvg = (o = {}) => {
    const u = g(o.p, 1, 0, 1), st = g(o.strokePx, 3.5, 1), pad = g(o.padPx, 10, 0) + (1-EASE.snappy(u))*22;
    const [W, H, rx, ry, rw, rh] = normBox(o, pad), x0 = clamp(rx, st, W-st), y0 = clamp(ry, st, H-st);
    const x1 = clamp(rx+rw, x0+12, W-st), y1 = clamp(ry+rh, y0+12, H-st), a = mn(g(o.armPx,22,6), (x1-x0)*.4, (y1-y0)*.4);
    const d = [[x0,y0,1,1],[x1,y0,-1,1],[x1,y1,-1,-1],[x0,y1,1,-1]].map(([x,y,sx,sy]) => `M ${f(x)} ${f(y+sy*a)} V ${f(y)} H ${f(x+sx*a)}`).join(" ");
    return svgEl(W, H, pathEl(d, sCol(o.color,"#059669"), st, f3(clamp(u*1.8)), ' stroke-linejoin="round"'));
  };

  if (typeof module === "object" && module && module.exports) module.exports = fx;
  if (root) root.DemoCraftFX = fx;
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this);
