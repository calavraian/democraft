/** DemoCraft v1.4 Deterministic FX Studio Primitives (zero deps; window.DemoCraftFX & module.exports). */
(function (root) {
  "use strict";
  const M = Math, { max: mx, min: mn, abs: ab, floor: fl, pow: pw, hypot: hy, sin: sn, PI } = M;
  const n = (v, d = 0) => (Number.isFinite(v) ? v : d), g = (v, d, lo = -1e9, hi = 1e9) => mx(lo, mn(hi, n(v, d)));
  const u01 = (v, d) => g(v, d, 0, 1), g0 = (v, d) => g(v, d, 0), f = (v, d = 2) => "" + +n(v).toFixed(d), f3 = (v) => f(v, 3);
  const sId = (id, d = "dc-fx") => String(id || d).replace(/[^A-Za-z0-9_-]/g, "") || d;
  const sCol = (c, d = "#000") => String(c || d).replace(/[<>"';]/g, "").trim() || d;
  const POS = { position: "absolute", pointerEvents: "none" }, abs = (o) => ({ ...POS, inset: "0", ...o }), bm = (m, o) => abs({ mixBlendMode: m, ...o });
  const rg = (c, a) => `rgba(${c},${f3(a)})`, stops = (c, a, pts) => pts.map(([p, w]) => `${rg(c, a*w)} ${f(p)}%`).join(", ");
  const ell = (rx, ry, x, y, s) => `radial-gradient(ellipse ${f(rx)}px ${f(ry)}px at ${f(x)}% ${f(y)}%, ${s})`;
  const wh = (w, h) => `width="${w}" height="${h}"`, NS = 'xmlns="http://www.w3.org/2000/svg"', PAR = 'preserveAspectRatio="none"';
  const blurF = (id, p, sd) => `<filter id="${id}" x="-${p}%" y="-${p}%" ${wh(100+2*p+"%",100+2*p+"%")}><feGaussianBlur stdDeviation="${sd}"/></filter>`;
  const svgUri = (s) => "data:image/svg+xml;utf8," + encodeURIComponent(s);
  const svgEl = (w, h, b, a = `${wh("100%","100%")} ${PAR} style="position:absolute;inset:0;pointer-events:none;"`) => `<svg ${NS} viewBox="0 0 ${f(w,0)} ${f(h,0)}" ${a}>${b}</svg>`;
  const pathEl = (d, c, sw, op, ex = "") => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${f(sw)}" stroke-linecap="round" opacity="${op}"${ex}/>`;
  const spot = (o, dx, dy) => [n(o.xPct, 50), n(o.yPct, 50), g(o.rxPx, dx, 20), g(o.ryPx, dy, 20)];
  const toRgb = (c, fb = "24,24,27") => {
    const r = sCol(c, fb);
    if (/^\d+\s*,\s*\d+\s*,\s*\d+$/.test(r)) return r.replace(/\s+/g, "");
    const m = r.match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (!m) return fb;
    const h = m[1].length === 3 ? m[1].replace(/./g, "$&$&") : m[1];
    return [0,2,4].map((i) => parseInt(h.slice(i, i+2), 16)).join(",");
  };
  const normBox = (o, pad) => {
    const W = g(o.width, 1920, 1), H = g(o.height, 1080, 1), b = o.boundsNorm;
    const a = Array.isArray(b) && b.length >= 4 ? b : b && typeof b === "object" ? [b.x,b.y,b.w,b.h] : [.2,.2,.6,.6];
    const x = u01(a[0], .2), y = u01(a[1], .2), w = g(a[2], .6, 0, 1-x), h = g(a[3], .6, 0, 1-y);
    const rx = clamp(x*W-pad, 0, W), ry = clamp(y*H-pad, 0, H);
    return [W, H, rx, ry, clamp(w*W+pad*2, 1, W-rx), clamp(h*H+pad*2, 1, H-ry)];
  };

  // 1. Motion Math & Physics
  const clamp = (v, lo = 0, hi = 1) => mx(lo, mn(hi, n(v, lo)));
  const mix = (a, b, t) => a + (b-a)*t;
  const ramp = (t, t0, t1, ease) => {
    const p = t1 === t0 ? (t >= t1 ? 1 : 0) : clamp((t-t0)/(t1-t0));
    return typeof ease === "function" ? ease(p) : p;
  };
  const bezier = (x1, y1, x2, y2) => {
    const cx = 3*x1, bx = 3*(x2-x1)-cx, ax = 1-cx-bx, cy = 3*y1, by = 3*(y2-y1)-cy, ay = 1-cy-by;
    const ev = (a, b, c, u) => ((a*u+b)*u+c)*u;
    return (t) => {
      const x = clamp(t);
      if (x <= 0 || x >= 1 || (x1 === y1 && x2 === y2)) return x;
      let u = x, lo = 0, hi = 1;
      for (let i = 0; i < 12; i++) {
        const e = ev(ax,bx,cx,u)-x, d = (3*ax*u+2*bx)*u+cx;
        if (ab(e) < 1e-6) break;
        if (e < 0) lo = u; else hi = u;
        const nx = ab(d) > 1e-6 ? u-e/d : -1;
        u = nx > lo && nx < hi ? nx : .5*(lo+hi);
      }
      return ev(ay,by,cy,u);
    };
  };
  const EASE = {
    linear: (t) => clamp(t), snappy: bezier(.2,.9,.2,1), out: bezier(.16,1,.3,1), smooth: bezier(.42,0,.2,1),
    swift: bezier(.55,0,.1,1), exit: bezier(.4,0,1,.85), anticip: bezier(.55,-.38,.35,1), overshoot: bezier(.22,1.28,.36,1),
  };
  const SEEDS = [11,29,47,67,89,113], GCACHE = [];

  const fx = {
    clamp, mix, ramp, bezier, EASE,
    stagger(t, i, s, st, d, e) { const t0 = n(s)+n(i)*n(st,.08); return ramp(t,t0,t0+g(d,.4,1e-4),e); },
    velocityAt(fn, t, dt) { const h = g(dt,1/60,1e-5), t0 = mx(0,t-h); return (fn(t+h)-fn(t0))/(t+h-t0); },
    lagged(fn, t, d) { return fn(mx(0,n(t)-g0(d,.06))); },
    dampedSettle(p, o={}) {
      const u = clamp(p);
      if (u <= 0 || u >= 1) return u;
      const w = PI*2*g(o.freq,1.5,.25), d = g(o.decay,4.5,.5), a = g(o.amp,1,0,1.5), raw = (x) => 1-M.exp(-d*x)*(M.cos(w*x)*a+1-a);
      return raw(u)-(raw(1)-1)*u*u;
    },
    // 2. Lamp Spotlight, Feathered Cutout & Auto-Sized LampFocus
    lampLightPoolStyle(o={}) {
      const [x,y,rx,ry] = spot(o,280,190), dim = g(o.dimOpacity,.36,0,.85), warm = g(o.warmOpacity,.16,0,.6), gl = clamp(warm+g(o.bounce,.12,0,.5)*.35,0,.65);
      return bm("normal", { background: `${ell(rx*.75,ry*.75,x,y,stops("255,244,214",1,[[0,gl],[52,warm*.45],[100,0]]))}, ${ell(rx,ry,x,y,stops("70,56,38",dim,[[0,0],[42,.08],[66,.32],[86,.72],[100,1]]))}` });
    },
    lampTheaterOverlay(o={}) {
      const [x,y,rx,ry] = spot(o,300,210), fp = u01(o.flickerP,1), ang = n(o.beamAngleDeg,-16);
      const gain = fp >= 1 ? 1 : clamp(.76+.24*fp+sn(fp*41)*.14*(1-fp),.55,1.05), dim = clamp(g(o.dimOpacity,.88,0,.98)*gain,0,.98);
      const tx = x+M.tan(ang*PI/180)*y, bh = clamp(rx/1920*115,10,38), by = clamp(y+14,y,102);
      const gs = [[0,.92],[55,.34],[92,0]].map(([p,op]) => `<stop offset="${p}%" stop-color="#ffe8bc" stop-opacity="${op}"/>`).join("");
      const bSvg = `<svg ${NS} viewBox="0 0 100 100" ${PAR}><defs>${blurF("b",30,3.4)}<linearGradient id="g" x1="0" y1="0" x2="0" y2="1">${gs}</linearGradient></defs><polygon points="${f(tx-4.5)},-4 ${f(tx+4.5)},-4 ${f(x+bh)},${f(by)} ${f(x-bh)},${f(by)}" fill="url(#g)" filter="url(#b)"/></svg>`;
      return {
        dimStyle: bm("multiply", { background: ell(rx,ry,x,y,stops("14,12,10",dim,[[0,0],[32,.04],[52,.18],[70,.48],[86,.82],[100,1]])) }),
        glowStyle: bm("soft-light", { opacity: f3(clamp((1-fp)*.55*gain,0,.65)), background: ell(rx*.9,ry*.9,x,y,stops("255,214,148",.95,[[0,1],[52,.44],[100,0]])) }),
        beamStyle: bm("screen", { opacity: f3(clamp(g(o.beamOpacity,.24,0,.75)*gain,0,.85)), backgroundImage: `url("${svgUri(bSvg)}")`, backgroundSize: "100% 100%", backgroundRepeat: "no-repeat" }),
        flickerGain: +f(gain,4),
      };
    },
    featheredCardMaskSvg(o={}) {
      const id = sId(o.id,"dc-card-mask"), pad = g0(o.padPx,8), [W,H,rx,ry,rw,rh] = normBox(o,pad);
      const box = `x="${f(rx)}" y="${f(ry)}" ${wh(f(rw),f(rh))} rx="${f(g0(o.radiusPx,18))}"`;
      const rc = (a) => `<rect ${box} ${a}/>`, fr = `x="0" y="0" ${wh(f(W,0),f(H,0))}`, flt = (k) => `filter="url(#${id}-${k})"`;
      const halo = o.spillHex ? rc(`fill="none" stroke="${sCol(o.spillHex,"")}" stroke-width="${f(mx(4,pad*1.4))}" stroke-opacity="0.22" ${flt("spill")}`) : "";
      return svgEl(W, H, `<defs>${blurF(`${id}-spill`,30,f(g(o.spillSigma,44,2)))}${blurF(`${id}-tight`,15,f(g(o.tightSigma,5,.5)))}<mask id="${id}-mask" maskUnits="userSpaceOnUse" ${fr}><rect ${fr} fill="#fff"/>${rc(`fill="#000" fill-opacity="0.48" ${flt("spill")}`)}${rc(`fill="#000" ${flt("tight")}`)}</mask></defs><rect ${fr} fill="${sCol(o.dimColor,"#0e0c0a")}" fill-opacity="${f3(u01(o.dimOpacity,.84))}" mask="url(#${id}-mask)"/>${halo}`);
    },
    lampFocus(o={}) {
      const [W,H,bx,by,bw,bh] = normBox(o,0), s = o.shape, R = "rounded-rect", T = "theater";
      const shape = s === "circle" || s === R ? s : "ellipse", isR = shape === R, isT = o.mode === T, mode = isT ? T : "light";
      const pf = mix(1.45,.22,u01(o.tightness,.65)), ir = mix(2.25,1,EASE.out(u01(o.focusP,1))), sm = mn(bw,bh);
      const pad = isR ? (4+mn(28,sm*.14)*pf)*ir+(ir-1)*mx(24,sm*.35) : 0, cr = mx(24,hy(bw,bh)*.5*(1+pf*.65)*ir);
      const [rx,ry] = shape === "circle" ? [cr,cr] : isR ? [bw/2+pad,bh/2+pad] : [mx(28,bw*.5*(1+pf*.85)*ir),mx(22,bh*.5*(1+pf*1.15)*ir)];
      const xPct = +f((bx+bw/2)/W*100), yPct = +f((by+bh/2)/H*100), rxPx = +f(rx), ryPx = +f(ry);
      const sp = { ...o, xPct, yPct, rxPx, ryPx }, th = isT ? fx.lampTheaterOverlay(sp) : null;
      const svg = isR ? fx.featheredCardMaskSvg({ ...o, id: sId(o.id,"dc-lamp-focus"), padPx: pad, radiusPx: g0(o.radiusPx,clamp(sm*.22+pad*.3,10,28)), tightSigma: g(o.tightSigma,mn(22,3+pad*.22),.5), spillSigma: g(o.spillSigma,mn(90,18+pad*1.45),2), dimColor: sCol(o.dimColor,isT?"#0e0c0a":"#463826"), dimOpacity: clamp(u01(o.dimOpacity,isT?.86:.42)*(th?th.flickerGain:1),0,1) }) : "";
      const style = isR ? null : isT ? th.dimStyle : fx.lampLightPoolStyle(sp);
      return { shape, mode, kind: isR ? "svg" : "css", xPct, yPct, rxPx, ryPx, style, dimStyle: style, glowStyle: th && th.glowStyle, beamStyle: th && th.beamStyle, svg };
    },
    // 3. Sharp 2.5D PageCam & Optical DoF
    pageCamStyles(o={}) {
      const W = g(o.vw,1920,1), H = g(o.vh,1080,1), cx = n(o.cx,W/2), cy = n(o.cy,H/2), z = g(o.zoom,1,.1), ep = g(o.persp,1400,100)*z;
      return { zoom: f(z,4), perspective: `${f(ep)}px`, transformOrigin: `${f(cx)}px ${f(cy)}px`, transform: `translate(${f(W/(2*z)-cx)}px, ${f(H/(2*z)-cy)}px) perspective(${f(ep)}px) rotateX(${f(o.rotX)}deg) rotateY(${f(o.rotY)}deg)` };
    },
    applyPageCam(el, o={}) { const s = fx.pageCamStyles(o); if (el && el.style) Object.assign(el.style,s); return s; },
    dofBandStyle(o={}) {
      const e = o.edge || "bottom", sz = f(g(o.heightPct,24,2,60))+"%", isH = e === "left" || e === "right";
      const mask = `linear-gradient(to ${{ b:"top",t:"bottom",l:"right",r:"left" }[e[0]]||"top"}, ${stops("0,0,0",1,[[0,1],[48,.52],[100,0]])})`;
      const pos = isH ? { top:"0",bottom:"0",[e]:"0",width:sz } : { left:"0",right:"0",[e==="top"?"top":"bottom"]:"0",height:sz };
      const b = n(o.blurPx,10) < .1 ? "none" : `blur(${f(g0(o.blurPx,10))}px)`;
      return { ...POS, ...pos, opacity: f3(u01(o.opacity,1)), backdropFilter: b, WebkitBackdropFilter: b, maskImage: mask, WebkitMaskImage: mask };
    },
    // 4. Studio Surface Polish Kit
    grainDataUri(idx) {
      const i = ((fl(n(idx))%6)+6)%6;
      return GCACHE[i] || (GCACHE[i] = svgUri(`<svg ${NS} ${wh(160,160)}><filter id="g"><feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" seed="${SEEDS[i]}" stitchTiles="stitch"/></filter><rect ${wh("100%","100%")} filter="url(#g)"/></svg>`));
    },
    grainStyle(t, o={}) {
      const i = fl(fl(mx(0,n(t))*g(o.fps,30,1))/mx(1,fl(n(o.stepFrames,2))))%6;
      return bm("overlay", { backgroundImage: `url("${fx.grainDataUri(i)}")`, backgroundRepeat: "repeat", backgroundSize: "160px 160px", opacity: f3(g(o.opacity,.045,0,.35)) });
    },
    vignetteStyle(o={}) {
      const rgb = toRgb(o.color,"18,16,14"), i = g(o.innerAlpha,0,0,.5), oa = g(o.outerAlpha,.32,0,.9);
      return abs({ background: `radial-gradient(ellipse 88% 82% at 50% 48%, ${stops(rgb,1,[[46,i],[82,mix(i,oa,.34)],[100,oa]])}), radial-gradient(circle at 50% 50%, ${stops(rgb,oa,[[62,0],[100,.65]])})` });
    },
    softShadow(elev, o={}) {
      const e = g0(elev,2);
      if (e <= 0) return "none";
      const rgb = toRgb(o.color,"24,24,27"), op = g(o.opacity,1,0,2);
      return `0 ${f(1+e*1.5)}px ${f(3+e*3.2)}px ${rg(rgb,clamp((.055+e*.014)*op,0,.45))}, 0 ${f(6+e*9)}px ${f(18+e*22)}px ${f(-2-e*1.5)}px ${rg(rgb,clamp((.075+e*.024)*op,0,.55))}`;
    },
    sheenStyle(p, o={}) {
      const u = clamp(p), w = g(o.widthPct,28,6,80), pos = mix(-w,100+w,u), h = w*.5;
      return abs({ background: `linear-gradient(${f(n(o.angleDeg,115))}deg, ${stops("255,255,255",g(o.opacity,.28,0,.9)*sn(u*PI),[[pos-h,0],[pos,1],[pos+h,0]])})` });
    },
    // 5. Directional SpeedBlur
    speedBlurFilterSvg(o={}) {
      const id = sId(o.id,"dc-speed-blur"), vx = n(o.vx), vy = n(o.vy), sd = mn(g0(o.maxBlur,24),hy(vx,vy)*g0(o.strength,.018));
      if (sd < .35) return { svg: "", filterUrl: "none", stdDeviation: 0, angleDeg: 0, rotateStyle: "none", counterRotateStyle: "none" };
      const ang = M.atan2(vy,vx)*180/PI;
      return { svg: `<svg ${NS} ${wh(0,0)} style="position:absolute;"><defs>${blurF(id,25,`${f(sd)} 0`)}</defs></svg>`, filterUrl: `url(#${id})`, stdDeviation: +f(sd), angleDeg: +f(ang), rotateStyle: `rotate(${f(-ang)}deg)`, counterRotateStyle: `rotate(${f(ang)}deg)` };
    },
    // 6. Typography, Focus & Transitions
    blurSlideStyle(p, o={}) {
      const u = clamp(p), b = (1-u)*g0(o.blurPx,10);
      return { opacity: f3(clamp(u*1.25)), transform: `translate3d(0, ${f((1-u)*n(o.yPx,28))}px, 0)`, filter: b < .15 ? "none" : `blur(${f(b)}px)` };
    },
    maskedRiseStyle(p, o={}) {
      const u = clamp(p);
      return { display: "inline-block", opacity: u <= .001 ? "0" : "1", transform: `translate3d(0, ${f((1-u)*n(o.yPct,110))}%, 0)` };
    },
    markerUnderlineSvg(o={}) {
      const W = g(o.width,260,20), H = g(o.height,22,8), u = u01(o.p,1), ym = H*.62;
      const d = `M ${f(W*.03)} ${f(ym+H*.1)} Q ${f(W*.48)} ${f(ym-H*.24)} ${f(W*.97)} ${f(ym-H*.04)}`, len = hy(W*.94,H*.22)*1.05;
      return svgEl(W, H, pathEl(d,sCol(o.color,"#f59e0b"),mx(3,H*.42),u<=.001?"0":"0.86",` stroke-dasharray="${f(len)}" stroke-dashoffset="${f(len*(1-u))}" transform="rotate(${f(n(o.tiltDeg,-1.4))} ${f(W/2)} ${f(H/2)})"`), `id="${sId(o.id,"dc-marker")}" ${wh(f(W,0),f(H,0))} style="overflow:visible;display:block;"`);
    },
    digitRollOffset(val, lh) { return `translateY(${f3(-(((n(val)%10)+10)%10)*n(lh,1))}em)`; },
    digitRollColumns(from, to, p) {
      const a = n(from), b = n(to), u = clamp(p), dl = (v) => ((""+v).split(".")[1]||"").length, dec = mx(dl(a),dl(b));
      const cur = u<=0 ? a : u>=1 ? b : mix(a,b,u), sc = ab(cur)*pw(10,dec), str = (cur<0?"-":"")+ab(cur).toFixed(dec), tot = (str.match(/\d/g)||[]).length;
      let seen = 0;
      return Array.from(str, (ch) => {
        if (ch < "0" || ch > "9") return { char: ch, isDigit: false, digit: null, wheel: 0, offsetEm: 0 };
        const pow = tot-1-seen++, pv = sc/pw(10,pow), k = fl(pv+1e-9), base = k%10, rem = pv-k;
        const frac = u<=0 || u>=1 ? 0 : pow === 0 ? mx(0,rem) : rem > .9 ? (rem-.9)*10 : 0, w = (base+frac)%10;
        return { char: ch, isDigit: true, digit: base, wheel: +f(w,4), offsetEm: +f(-w,4) };
      });
    },
    flashCutStyle(p, o={}) {
      const u = clamp(p), a = u01(o.peak,.85)*(u<.25 ? u/.25 : pw(1-(u-.25)/.75,2));
      return abs({ background: sCol(o.color,"#ffffff"), opacity: f3(a), display: a < .004 ? "none" : "block" });
    },
    whipBrakeOffset(p, o={}) {
      const u = clamp(p), d = n(o.distancePx,960), s = n(o.dir,1) < 0 ? -1 : 1;
      return u >= 1 ? 0 : u <= 0 ? s*d : +f(s*d*(1-EASE.swift(u)));
    },
    beforeAfterClip(p, o={}) {
      const u = clamp(p), ov = g(o.overshoot,0,0,.18), k = u<=0 || u>=1 ? u : clamp(u+(ov>0?sn(u*PI*1.5)*ov*(1-u):0));
      return { clipPath: `inset(0 ${f(100-k*100)}% 0 0)`, dividerLeftPct: +f(k*100) };
    },
    reticleBracketsSvg(o={}) {
      const u = u01(o.p,1), st = g(o.strokePx,3.5,1), pad = g0(o.padPx,10)+(1-EASE.snappy(u))*22;
      const [W,H,rx,ry,rw,rh] = normBox(o,pad), x0 = clamp(rx,st,W-st), y0 = clamp(ry,st,H-st);
      const x1 = clamp(rx+rw,x0+12,W-st), y1 = clamp(ry+rh,y0+12,H-st), a = mn(g(o.armPx,22,6),(x1-x0)*.4,(y1-y0)*.4);
      const d = [[x0,y0,1,1],[x1,y0,-1,1],[x1,y1,-1,-1],[x0,y1,1,-1]].map(([x,y,sx,sy]) => `M ${f(x)} ${f(y+sy*a)} V ${f(y)} H ${f(x+sx*a)}`).join(" ");
      return svgEl(W, H, pathEl(d,sCol(o.color,"#059669"),st,f3(clamp(u*1.8)),' stroke-linejoin="round"'));
    },
  };
  if (typeof module === "object" && module && module.exports) module.exports = fx;
  if (root) root.DemoCraftFX = fx;
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this);
