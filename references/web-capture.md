# Declarative Live Web App Capture (`capture_flow.py`)

Use `scripts/capture_flow.py` to capture **authentic, live web app screens, smooth real scroll sequences, and selective drag-and-drop interactions** over Chrome DevTools Protocol — with **zero Playwright, zero `npx`, and zero global installs**.

## Hybrid Strategy (Choose the Right Capture Type — Don't Overuse Recordings!)
- **Standard Promo / Social Clips (Default):** Use crisp Retina step screenshots (`capture`) with normalized `highlight_selector` / `highlight_text` bounding boxes (`captures.json`), then animate 3D tilt, zooms, cursor glides, and clean transitions in HTML/CSS.
- **Feature Demos / Tutorials:** Combine Retina step captures **plus** `record_scroll` ONLY where scrolling reveals meaningful layout depth (feeds, long dashboards, tables), interleaved with `freeze_s` pauses.
- **Selective `record_drag` Policy (Use Intelligently, NOT Everywhere):** Use `record_drag` **ONLY** when physical drag-and-drop is the actual hero capability being showcased (e.g., a sports tactical board, Kanban board, node/canvas editor, calendar drag, or range slider). Never use `record_drag` for routine button clicks, tabs, or form flows where crisp stills + CSS motion are lighter, sharper, and easier to time.

## Supported `flow.json` Actions
| Action | Fields | Purpose |
| :--- | :--- | :--- |
| `goto` | `path` (joined to `base_url`) or `url`, optional `wait_s` | Navigate to route and wait for `load` + `document.fonts.ready`. |
| `wait_for` | `selector` or `text`, optional `timeout_s` (default `10`) | Wait until element exists with non-zero visible bounding box (SPA-safe). |
| `click` | `selector`, optional `record_cue: true`, `wait_s` | Real CDP mouse move + press + release on element center. |
| `click_text` | `text`, optional `record_cue: true`, `wait_s` | Click visible button/link/tab matching substring text. |
| `type` | `selector`, **`value_env`** *(preferred for credentials)* or `value` | Focus input and inject text via CDP `Input.insertText` (React-safe). |
| `scroll` | `y` or `to_bottom: true`, optional `selector` (container) | Scroll window or inner scroll container. |
| `pause` | `seconds` | Short settle pause (e.g. after toast/modal transitions). |
| `capture` | `name`, optional `highlight_selector` / `highlight_text` | Save Retina PNG + normalized `[x, y, w, h]` & center `[cx, cy]` to `captures.json`. |
| `record_scroll` | `name`, `from_y`, `to_y` or `to_bottom: true`, `duration_s`, `fps`, optional `selector` | Smooth `easeInOutCubic` real-scroll capture into `<name>/frame_%05d.png`. |
| `record_drag` | `name`, source (`selector`/`text`/`from_norm`), target (`to_selector`/`to_text`/`to_norm` or `dx`/`dy`), optional `arc_dy`, `duration_s`, `fps` | **Selective use only:** real CDP pointer drag (`mousePressed → eased bezier mouseMoved → mouseReleased`) recording `<name>/frame_%05d.png` + per-frame normalized `pointer_frames` in `captures.json`. |

## Security Rules
1. **Localhost-first:** Non-loopback URLs are blocked by default; pass `--allow-remote` explicitly only for trusted sites.
2. **Never hardcode passwords or tokens in `flow.json`:** Always use `"value_env": "MY_DEMO_PASS"` so credentials stay in environment variables and never touch disk or `captures.json`.
3. **Ephemeral profile:** Each run launches a fresh temporary Chrome profile that is deleted automatically on exit.

## Example Invocation
```bash
python3 <skill-dir>/scripts/capture_flow.py <output-dir>/work/flow.json \
  --out-dir <output-dir>/work/composition/assets/captures
```

## Using `captures.json`, `record_scroll` & `record_drag` Inside a Composition
- Display static captures as `<img src="assets/captures/01_dashboard.png">` (or blit preloaded images onto a `<canvas>`) inside CSS 3D device frames or sharp `DemoCraftFX.applyPageCam(...)` viewports, and key every highlight directly from `highlight.bounds_norm` (`[x, y, w, h]`) and `highlight.center_norm` (`[cx, cy]`).
- **Recommended Default — Auto-Sized `DemoCraftFX.lampFocus(...)` (`assets/templates/fx.js`, Zero Hard Boxes):**
  - Pass `boundsNorm: highlight.bounds_norm` directly to `DemoCraftFX.lampFocus({ boundsNorm, width, height, shape, mode, tightness, focusP })` so the spotlight auto-sizes from exact element pixel bounds and smoothly closes its iris (`focusP: 0 → 1` via `EASE.out` from `2.25×` wide to target size):
    - `shape: "ellipse"` *(default)* — ideal for buttons, pills, tabs, and inputs (`kind: "css"`, exact `rxPx`/`ryPx`).
    - `shape: "circle"` — ideal for square badges, avatars, and icon buttons (`kind: "css"`, `rxPx === ryPx`).
    - `shape: "rounded-rect"` — ideal for cards, modals, and multi-control panels (`kind: "svg"` via `featheredCardMaskSvg` anchored at `x="0" y="0"` with dynamically iris-scaled `padPx`/`tightSigma`/`spillSigma`, `#463826` @ `0.42` in `light` mode or `#0e0c0a` @ `0.86` + volumetric `beamStyle` in `theater` mode).
  - Control focus framing with `tightness` (`0..1`, default `0.65`; `1.0` laser-tight around a single button, `0.0` airy surrounding context) and lighting with `mode: "light"` *(airy warm-grey dim for light UIs)* or `mode: "theater"` *(dramatic dark `multiply` dim + lock-fade tungsten glow + blurred volumetric `beamStyle`)*.
  - Lower-level primitives (`featheredCardMaskSvg`, `lampLightPoolStyle`, `lampTheaterOverlay`) remain available when manual pixel radii or custom SVG layers are needed.
- **Optional — Tiny Toolbar Icons & Micro-Buttons (`reticleBracketsSvg` or Dual-Ring):**
  - For small icons or compact controls where a full card cutout feels oversized, use `DemoCraftFX.reticleBracketsSvg({ boundsNorm, color: highlight_theme.recommended_hex })` or a dual-ring spotlight keyed to `highlight_theme.recommended_hex` (harvested from `highlight_theme.scene_palette` for guaranteed worst-case contrast): `+8px` breathing room, crisp `#FFFFFF` inner separator (`inset 0 0 0 3px #FFFFFF`), single recycled `recommended_hex` outer ring, and subtle fade-out scrim once the click completes.
- Play `record_scroll` and `record_drag` sequences deterministically inside `window.__DEMOCRAFT_SEEK__(t)` by mapping local scene time `lt` to `frameIdx = Math.min(frames - 1, Math.floor(lt * fps))` and reading `pointer_frames[frameIdx]` (`cx`, `cy`) to sync a non-blocking cursor and dashed trajectory overlay.

## Canonical Short FX Preset Names
Use these short preset aliases in prompts or storyboard notes to invoke exact `DemoCraftFX` helpers unambiguously:

| Preset Name | `DemoCraftFX` Helper | Purpose |
| :--- | :--- | :--- |
| `lamp-focus` | `lampFocus({boundsNorm, shape, mode, tightness, focusP, ...})` | Auto-sized `circle` / `ellipse` / `rounded-rect` spotlight + animated iris keyed to `bounds_norm`. |
| `lamp-spotlight` | `lampLightPoolStyle({...})` | Borderless warm-grey lamp pool for light UIs. |
| `theater-lamp` | `lampTheaterOverlay({...})` | Dark `multiply` theater spotlight + lock-fade glow + blurred SVG beam cone. |
| `feathered-card-mask` | `featheredCardMaskSvg({...})` | Dual-blur SVG card cutout (`x="0" y="0"` origin) over `bounds_norm`. |
| `pagecam-zoom` | `applyPageCam(el, {...})` / `pageCamStyles({...})` | Crisp CSS `zoom` 2.5D camera pan/tilt over Retina captures. |
| `dof` | `dofBandStyle({edge, blurPx, heightPct, opacity})` | Edge `backdrop-filter` optical depth-of-field blur band. |
| `before-after-scrub` | `beforeAfterClip(p, {overshoot})` | Split-screen before/after `clipPath` wipe + divider position. |
| `sheen` | `sheenStyle(p, {angleDeg, widthPct, opacity})` | Single-pass diagonal specular card/button gleam. |
| `reticle-brackets` | `reticleBracketsSvg({boundsNorm, p, color, ...})` | 4-corner snappy targeting brackets for compact icons/controls. |
| `digit-roll` | `digitRollColumns(from, to, p)` / `digitRollOffset(val, lh)` | Deterministic cascading odometer counter wheels. |
| `marker-underline` | `markerUnderlineSvg({width, height, p, color, tiltDeg})` | Animated curved hand-drawn marker underline. |
| `whip-blur` | `whipBrakeOffset(p, {...})` + `speedBlurFilterSvg({...})` | Whip-pan slide with `velocityAt()`-driven 1D directional blur. |
| `flash-cut` | `flashCutStyle(p, {peak, color})` | Crisp 3–5 frame studio flash transition. |
| `film-grain` | `grainStyle(t, {fps, stepFrames, opacity})` | 6-seed cached inline SVG stepped film grain. |
| `soft-shadow` | `softShadow(elevation, {color, opacity})` | 2-layer physical contact + ambient elevation shadow. |
| `damped-settle` | `dampedSettle(p, {freq, decay, amp})` | Analytic underdamped spring settle curve. |
| `blur-slide` | `blurSlideStyle(p, {blurPx, yPx})` | Kinetic de-blur + slide-up headline entrance. |
| `masked-rise` | `maskedRiseStyle(p, {yPct})` | Clean baseline text reveal from an `overflow: hidden` mask. |
| `lagged-trail` | `lagged(fn, t, delayS)` | Follow-through motion lag for secondary badges and cursors. |
