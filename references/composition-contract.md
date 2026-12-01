# Deterministic HTML Composition Contract

Every DemoCraft HTML composition MUST be a **pure deterministic function of time `t` (in seconds)** so `render_frames.py` can seek to any exact timestamp without clock drift, CSS animation jitter, or dropped frames.

## 1. Required Global Hooks
```js
/**
 * Renders the exact visual state for timestamp `t` (float seconds, >= 0).
 * Must update all scenes, CSS 3D transforms, Canvas/WebGL meshes, and Caption Bar synchronously.
 * May return `true` or a Promise resolving once painting is ready.
 */
window.__DEMOCRAFT_SEEK__ = function (t) { /* ... */ return true; };

/**
 * Optional: accepts an array of `{start: number, end: number, text: string}` cues
 * injected by `render_frames.py --captions <file> --lang <code>`.
 */
window.__DEMOCRAFT_SET_CAPTIONS__ = function (cues) { /* ... */ };

/**
 * Optional: toggles visual safe-zone guide overlays (for pre-render QA stills).
 */
window.__DEMOCRAFT_TOGGLE_SAFE_ZONES__ = function (enabled) { /* ... */ };
```

## 2. Rules for Zero-Drift Deterministic Rendering
1. **No CSS `@keyframes` or `transition` for timeline motion:** Browser wall-clock CSS animations drift out of sync during headless frame capture. Compute normalized scene progress `p = clamp((t - start) / dur, 0, 1)`, apply an easing function (`easeOutCubic`, `easeOutBack`, `easeInOutQuart`), and set inline `style.transform`, `style.opacity`, and `style.display` inside `__DEMOCRAFT_SEEK__(t)`.
2. **Explicit Scene Visibility:** Inactive scenes MUST use `display: none` (never `visibility: hidden`).
3. **Relative Assets Only:** Serve all logos, fonts, and screenshots from the composition folder (`assets/...`). `render_frames.py` mounts the HTML's parent directory on a local `127.0.0.1` loopback HTTP server. Never reference external hotlinks or `/Users/...` absolute paths.
4. **Exact Viewport Dimensions:** Set `html, body { margin: 0; padding: 0; width: 100vw; height: 100vh; overflow: hidden; }` and design responsively for `1080x1920` (`vertical`), `1920x1080` (`landscape`), or `1080x1080` (`square`).
5. **Pseudo-3D & Selectable Canvas Backgrounds (`assets/templates/backgrounds.js`, Zero Blender Required):**
   - Use CSS 3D containers (`perspective: 1400px; transform-style: preserve-3d;`) with gentle `rotateX`, `rotateY`, `translateZ`, and layered elevation shadows for UI cards and device frames.
   - DemoCraft ships 5 built-in deterministic `<canvas>` background styles in `assets/templates/backgrounds.js` (`DemoCraftBg.draw(ctx, w, h, t, style, { accent, secondary })`)—or author custom Canvas/CSS scenes freely:
     - `wireframe-wave`: 3D perspective undulating wireframe terrain/grid.
     - `floating-polyhedra`: rotating 3D wireframe cubes & octahedra floating in perspective depth.
     - `orbital-rings`: tilted 3D concentric rings with glowing orbital nodes.
     - `depth-grid-particles`: 3D parallax constellation particles with soft proximity links.
     - `soft-aurora-mesh`: organic slow-drifting radial aurora halos (zero lines—ideal for calm tutorials).
     - `none`: clean solid/gradient brand canvas.

## 3. Deterministic FX Studio (`assets/templates/fx.js`)
Include `<script src="./fx.js"></script>` alongside `./backgrounds.js` (exposes `window.DemoCraftFX`, zero external dependencies, 100% pure functions of `t` / `p`):

| Pillar | Primitives | Purpose |
| :--- | :--- | :--- |
| **Motion Math & Physics** | `clamp`, `mix`, `ramp(t, t0, t1, ease)`, `stagger(t, i, start, step, dur, ease)`, `bezier(x1,y1,x2,y2)`, `EASE` (`linear`, `snappy`, `out`, `smooth`, `swift`, `exit`, `anticip`, `overshoot`), `velocityAt`, `lagged`, `dampedSettle` | Deterministic frame-exact easing, staggered reveals, velocity sampling, follow-through lag, and spring settle without wall-clock jitter. |
| **Lamp Spotlight & Feathered Cutout** | `lampLightPoolStyle({xPct, yPct, rxPx, ryPx, dimOpacity, warmOpacity, bounce})`, `lampTheaterOverlay({xPct, yPct, rxPx, ryPx, dimOpacity, flickerP, beamAngleDeg, beamOpacity})`, `featheredCardMaskSvg({id, width, height, boundsNorm, padPx, radiusPx, tightSigma, spillSigma, dimColor, dimOpacity, spillHex})` | Borderless warm lamp pool (`rgba(70,56,38)` dim for light UIs), 6-stop `multiply` theater spotlight + `soft-light` tungsten glow (fades out on lock) + blurred `polygon()` beam cone, and dual-`feGaussianBlur` SVG cutout keyed directly from `captures.json` `bounds_norm` (`[x,y,w,h]` or `{x,y,w,h}`). |
| **Sharp 2.5D `PageCam` & DoF** | `pageCamStyles({cx, cy, zoom, rotX, rotY, persp, vw, vh})`, `applyPageCam(el, opts)`, `dofBandStyle({edge, blurPx, heightPct, opacity})` | Uses CSS `zoom` + `translate(${vw/(2*zoom)-cx}px, ${vh/(2*zoom)-cy}px)` + `perspective(${persp*zoom}px)` + `rotateX/Y` so Chromium rasterizes zoomed Retina screenshots razor-sharp (never `transform: scale()` blur), paired with `backdrop-filter` edge DoF bands. |
| **Surface Polish Kit** | `grainDataUri(seedIndex)`, `grainStyle(t, {fps, stepFrames, opacity})`, `vignetteStyle({innerAlpha, outerAlpha, color})`, `softShadow(elevation, {color, opacity})`, `sheenStyle(p, {angleDeg, widthPct, opacity})` | 6-seed cached inline SVG `feTurbulence` stepped film grain, dual-radial studio vignette, physical 2-layer contact + ambient shadows, and single-pass card specular sheen. |
| **Directional `SpeedBlur`** | `speedBlurFilterSvg({id, vx, vy, strength, maxBlur})` | Rotated 1D `<feGaussianBlur stdDeviation="${sd} 0">` driven by `velocityAt()`; returns `filterUrl: "none"` automatically when `sd < 0.35` so settled frames pay zero filter overhead. |
| **Typography, Focus & Transitions** | `blurSlideStyle`, `maskedRiseStyle`, `markerUnderlineSvg`, `digitRollColumns`, `digitRollOffset`, `flashCutStyle`, `whipBrakeOffset`, `beforeAfterClip`, `reticleBracketsSvg` | Kinetic headline reveals, animated marker underlines, deterministic odometer counters, 3–5 frame flash cuts, whip-pan brake offsets, before/after clip wipes, and 4-corner targeting reticles. |
