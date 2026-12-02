<p align="center">
  <img src="assets/brand/democraft-icon.svg" alt="DemoCraft Logo" width="76" height="76" />
</p>

<h1 align="center">DemoCraft</h1>

<p align="center">
  <strong>AI Agent Skill for Autonomous Web App Ads, Product Demos &amp; Video Tutorials</strong>
</p>

<p align="center">
  An open <code>SKILL.md</code> skill for <strong>Claude Code, Google Antigravity, OpenAI Codex, Cursor, and OpenCode</strong> — far beyond silent screen recording. Your AI agent opens your live web app, navigates autonomously (clicks, tabs, modals, smooth scroll, drag-and-drop), adds <strong>customizable AI voiceovers, auto-ducked background music &amp; CC0 SFX</strong>, gives you <strong>editable scene &amp; timing control</strong> in <code>storyboard.json</code> + HTML/CSS 3D, and exports ready-to-post MP4 ads, product demos, and tutorials (clean or subtitled) — with <strong>zero <code>npx</code>, zero <code>node_modules</code>, and zero global installs</strong>.
</p>

<p align="center">
  <a href="https://github.com/calavraian/democraft/releases"><img src="https://img.shields.io/github/v/release/calavraian/democraft?color=10B981&style=flat-square" alt="Latest Release" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2B%20CC0-0EA5E9?style=flat-square" alt="License: MIT + CC0" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib-3776AB?style=flat-square" alt="Python 3.10+ stdlib" />
  <img src="https://img.shields.io/badge/zero%20npx-no%20global%20installs-10B981?style=flat-square" alt="Zero npx" />
  <img src="https://img.shields.io/badge/SKILL.md-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor-6366F1?style=flat-square" alt="Compatible AI Agents" />
</p>

<p align="center">
  <img src="assets/brand/democraft-preview.gif" alt="DemoCraft — AI Agent Skill for autonomous web app ads, product demos, and tutorials" width="100%" />
</p>

---

## What’s Included (Not Just a Silent Screen Recorder)

| Capability | What DemoCraft Gives You |
| :--- | :--- |
| ✅ **Autonomous Web App Capture** | Chrome CDP clicks, tabs, modals, smooth scroll (`record_scroll`), live drag-and-drop (`record_drag`), and 2× Retina screenshots |
| ✅ **Customizable AI Voiceover** | Google Gemini, OpenAI, custom ElevenLabs voices *(with free-tier fallback)*, `$0` offline Kokoro, BYO audio *(or optional silent `--voice none`)* |
| ✅ **Background Music & Sound Effects** | 4 built-in royalty-free moods (or BYO track) with automatic FFmpeg sidechain auto-ducking + 100% CC0 SFX & inline procedural synths (`synth:<preset>`) |
| ✅ **Editable Scenes & Timing Control** | Adjust scene order, cut durations, `freeze_s` teaching pauses, spotlights, and 5 3D Canvas backgrounds in `storyboard.json` + deterministic HTML (`window.__DEMOCRAFT_SEEK__(t)`) without re-recording your app |
| ✅ **Studio Visual FX & Lighting** | `< 16 KB` zero-dependency pure CSS/SVG `fx.js` toolkit: auto-sized `lamp-focus` spotlights (`circle`/`ellipse`/`rounded-rect`), `pagecam-zoom` anti-blur + `dof`, `before-after-scrub`, `sheen`, `reticle-brackets`, `digit-roll`, `marker-underline`, `whip-blur`, `flash-cut`, and `film-grain` |
| ✅ **Clean or Subtitled Export** | Multi-language Caption Bar + `.srt` sidecars, or completely clean subtitle-free MP4 (omit `--captions`), plus baked Frame-0 `poster.jpg` |
| ✅ **Zero Bloat & Clean Disk** | Python 3.10+ stdlib, zero `npx`, zero Playwright, automatic cleanup (`--clean-work keep-editable`) |

---

## What Your AI Agent Does Autonomously

Install DemoCraft once, then simply ask your AI coding agent for an ad, demo, or walkthrough. DemoCraft handles the full production pipeline end-to-end:

1. **Inspects Your Real App:** Reads your README, routes, UI components, design tokens, and brand logos so every claim and color is grounded in real code — without modifying your project or ever reading `.env`/secrets.
2. **Navigates & Records Your Running Web App:** Connects to your existing Chrome/Brave/Edge via Chrome DevTools Protocol (zero Playwright, zero `npx`) to click buttons, switch tabs, open modals, sign in safely via `value_env`, capture **2× Retina screenshots** with normalized highlight coordinates, and selectively record smooth real scrolling (`record_scroll`) or live drag-and-drop (`record_drag`).
3. **Scripts, Voices & Mixes 3-Layer Audio:** Writes a paced storyboard timed to actual spoken duration, generates voiceover with **Google Gemini, OpenAI, ElevenLabs, `$0` offline Kokoro, or BYO audio** (or captions-only), and mixes auto-ducked music beds + **100% CC0 public-domain SFX**.
4. **Animates in 3D & Audits Every Scene Visually:** Composes deterministic HTML/CSS 3D motion over selectable 3D Canvas backgrounds, captures QA stills with safe-zone overlays to verify contrast and layout before rendering, and lets you export **with an on-screen Caption Bar or completely clean without subtitles** (simply omit `--captions`).
5. **Exports Ready-to-Post Deliverables:** Renders crisp `H.264 yuv420p` MP4s in **landscape (`16:9`)**, **vertical (`9:16` Reels/TikTok/Shorts)**, or **square (`1:1`)**, bakes the strongest settled frame onto Frame 0 (`poster.jpg`), writes `.srt` subtitles + grounded `share-copy.txt`, and cleans up heavy temporary frames automatically (`--clean-work keep-editable`).

---

## What You Can Build (Just Prompt Your Agent)

Once installed, prompt your AI agent in plain English (or invoke `/democraft`):

- **SaaS Commercial / Launch Ad (Clean Video, No Subtitles)**
  > *"Create a 30-second landscape 16:9 commercial ad for my web app running at `http://127.0.0.1:3000`. Open the dashboard, click into the analytics modal, voice it with Gemini over `modern-clean` music, and export a clean MP4 without on-screen subtitles (keep `.srt` separate)."*

- **Vertical `9:16` Social Reel / TikTok / YouTube Short**
  > *"Record a 25-second vertical 9:16 product demo for Reels/TikTok highlighting our live drag-and-drop workflow at `localhost:3000`. Use the `orbital-rings` 3D background, captions inside vertical safe zones, and free offline Kokoro voiceover."*

- **Step-by-Step Feature Tutorial (`tutorial` mode)**
  > *"Make a calm 90-second feature tutorial walking new users through creating a project and exporting a report on `localhost:3000`. Include smooth scroll capture, short `freeze_s` teaching pauses on key steps, and `ambient-calm` background music."*

- **Zero-Key Square `1:1` Product Teaser (LinkedIn / X)**
  > *"Generate a 20-second square 1:1 mute-friendly launch teaser from this repo with on-screen captions, `soft-aurora-mesh` 3D backdrop, and `harmonic-simple` music — no API keys needed."*

DemoCraft always probes your environment first, runs a short preflight interview for any unspecified preferences (format, voice provider, 3D backdrop, music mood, output folder), and keeps your API keys out of chat.

---

## Visual FX Studio (Promptable Effects — `< 16 KB`, Zero Bloat)

DemoCraft includes a deterministic **`< 16 KB` pure CSS/SVG FX toolkit** (`assets/templates/fx.js`, zero external libraries) built for crisp UI demos. Every effect is a pure function of frame time `t` (zero drift during headless rendering) and can be requested per screen directly in your prompt or `storyboard.json` using short canonical preset names.

<p align="center">
  <img src="assets/brand/fx-studio-showcase.png" alt="DemoCraft Visual FX Studio — lamp-focus, theater-lamp, feathered-card-mask, before-after-scrub, pagecam-zoom, sheen, reticle-brackets, marker-underline, and digit-roll" width="100%" />
</p>

| Category | Promptable Preset | Effect |
| :--- | :--- | :--- |
| **Spotlight & Focus** | `lamp-focus` | Auto-sized spotlight (`circle` \| `ellipse` \| `rounded-rect`, `light` \| `theater`) with iris tightening *(default)* |
| | `lamp-spotlight` | Manual-radius borderless warm-grey lamp pool for airy light UIs |
| | `theater-lamp` | Dark-room `multiply` spotlight + tungsten `soft-light` lock glow + soft beam cone |
| | `feathered-card-mask` | Dual-blur SVG feathered cutout for multi-control panels and cards |
| | `reticle-brackets` | Snappy 4-corner targeting brackets for compact toolbar icons and micro-controls |
| **Camera & Depth** | `pagecam-zoom` | Razor-sharp CSS `zoom` 2.5D pan/tilt on Retina captures *(zero `scale()` blur)* |
| | `dof` | Optical edge `backdrop-filter` depth-of-field blur band (`top`/`bottom`/`left`/`right`) |
| | `before-after-scrub` | Split-screen before/after clip wipe with synced divider offset |
| **Surface & Physics** | `sheen` | Single-pass diagonal specular gleam across hero cards or CTA buttons |
| | `soft-shadow` | Physical 2-layer contact + ambient drop shadow for elevated frames and cards |
| | `film-grain` | Subtle stepped 6-seed SVG `feTurbulence` studio film texture |
| | `damped-settle` | Analytic underdamped spring curve (`0 → overshoot → 1`) with exact lock |
| | `lagged-trail` | Deterministic follow-through motion delay for secondary badges, tooltips, and cursors |
| **Typography & Transitions** | `digit-roll` | Cascading deterministic odometer counters for metrics and KPIs |
| | `marker-underline` | Hand-drawn curved marker underline animating across key headline words |
| | `blur-slide` | Kinetic headline entrance combining de-blur, opacity ramp, and vertical glide |
| | `masked-rise` | Clean baseline text reveal rising from an `overflow: hidden` clip line |
| | `whip-blur` | High-velocity whip-pan slide paired with velocity-driven 1D directional blur |
| | `flash-cut` | Crisp 3–5 frame studio flash cut between major scene chapters |

**Direct specific FX per screen in plain English:**
> *"Create a 30-second landscape product demo for my app at `http://127.0.0.1:3000`. Use a tight `lamp-focus` (`ellipse`) on the 'Create Project' button, `feathered-card-mask` + `pagecam-zoom` on the analytics board, `before-after-scrub` to compare Admin vs Client views, `digit-roll` on the KPI summary, and `marker-underline` on the closing tagline."*

*(See [`references/composition-contract.md`](./references/composition-contract.md) for the complete `window.DemoCraftFX` API.)*

---

## Why DemoCraft?

- **Two Editorial Modes:**
  - **`promo`** (`15–35s` target, `45s` soft cap + `5s` grace): crisp commercial ads & feature spotlights.
  - **`tutorial`** (`45–120s` target, `150s` soft cap + `10s` grace): calm step-by-step walkthroughs with optional `freeze_s` teaching pauses.
- **Editable Choreography Without Re-Recording:** Scene order, cut durations, `freeze_s` pauses, spotlights, and overlays live in minimal `storyboard.json` + deterministic HTML (`window.__DEMOCRAFT_SEEK__(t)`). Re-time or restyle scenes directly without re-capturing your app.
- **Hybrid Live Web Capture (Chrome CDP):** Declarative `flow.json` runs inside a disposable ephemeral Chrome profile for 2× Retina screenshots with scene-matched highlight colors (zero rainbow clashes), smooth real scroll (`record_scroll`), and selective live drag-and-drop (`record_drag`) for Kanban boards, tactical boards, canvas editors, and sliders.
- **Built-In Audio & 3D Presets:**
  - **4 Music Moods** (`ambient-calm`, `harmonic-simple`, `modern-clean`, `tech-spectacular`) synthesized ephemerally on demand, or any BYO track (`--music`), auto-ducked via FFmpeg sidechain compression.
  - **100% CC0 SFX Library** (zero attribution required) + inline procedural effects (`synth:<preset>`).
  - **5 3D Canvas Backgrounds:** `wireframe-wave`, `floating-polyhedra`, `orbital-rings`, `depth-grid-particles`, `soft-aurora-mesh`, or `none`.
- **Social-Ready Formats & Clean Disk Footprint:** Exports `landscape` (`1920×1080`), `vertical` (`1080×1920` with Reels/TikTok/Shorts safe-zone QA), or `square` (`1080×1080`) MP4 + baked Frame-0 `poster.jpg` + `.srt` + `share-copy.txt`. Core scripts + CC0 SFX total ~720 KB on Python 3.10+ stdlib; `--clean-work keep-editable` trims intermediates to ~5–8 MB (`--clean-work all` removes `work/` completely).

---

## Prerequisites

- **Python 3.10+** (standard library only for the core workflow)
- **Chromium-based browser** already installed (`Google Chrome`, `Brave`, `Edge`, or `Chromium`)
- **One FFmpeg runner:** `ffmpeg` on `PATH`, [`uv`](https://docs.astral.sh/uv/) *(recommended — zero global installs)*, or `docker`

Verify your environment without installing anything:
```bash
python3 scripts/probe.py
```

---

## Installation (Pick Your Preferred Method)

Modern `SKILL.md` agents (**Google Antigravity, Claude Code, OpenAI Codex, Cursor, OpenCode**) automatically discover any folder containing `SKILL.md` inside their skills directory — no manual config registry required.

### Option A: Install with Your AI Agent (1 Prompt — Zero Manual Commands)

Simply paste this prompt into **Claude Code, Google Antigravity, OpenAI Codex, Cursor, or OpenCode**:

> *"Install the DemoCraft skill from `https://github.com/calavraian/democraft.git` following its README instructions, register it in my skills directory, and run `scripts/probe.py` to confirm my environment is ready."*

<details>
<summary><strong>Agent Installation Protocol (Machine-Readable Steps for AI Agents)</strong></summary>

1. Clone `https://github.com/calavraian/democraft.git` into a persistent local directory (or directly into your agent's skills directory).
2. Run the stdlib registrar (zero `npx`, zero pip installs):
   ```bash
   python3 scripts/install.py --agent auto
   ```
   *(Pass `--agent antigravity`, `--agent claude`, `--agent codex`, `--agent cursor`, `--agent all`, or `--project <repo>` as appropriate; add `--dry-run` first if you want to preview paths.)*
3. Verify local capabilities without installing global packages or reading secrets:
   ```bash
   python3 scripts/probe.py --json
   ```
4. Report registration path + readiness (`core_ready`, `browser_path`, `ffmpeg_strategy`, `available_voice_providers`). Never ask the user to paste API keys in chat — point them to `assets/templates/democraft.env.example` if they later want cloud TTS.

</details>

### Option B: One-Command CLI Installer (Auto-Detects All Your Agents)

Clone once and let `scripts/install.py` register DemoCraft across every installed agent (`--symlink` tracks `git pull`; use `--mode copy` for a standalone copy):

```bash
git clone https://github.com/calavraian/democraft.git ~/.local/share/democraft
python3 ~/.local/share/democraft/scripts/install.py --agent auto
```

Useful installer flags:
- `--dry-run` — preview target directories without touching disk
- `--agent antigravity|claude|codex|cursor|all` — target specific agent(s)
- `--project /path/to/repo` — install project-locally in `.agents/skills/democraft`
- `--uninstall` — cleanly unregister without deleting the cloned repo

### Option C: Direct `git clone` per Agent

```bash
# Google Antigravity
git clone https://github.com/calavraian/democraft.git ~/.gemini/config/skills/democraft

# Claude Code
git clone https://github.com/calavraian/democraft.git ~/.claude/skills/democraft

# OpenAI Codex
git clone https://github.com/calavraian/democraft.git ~/.codex/skills/democraft

# Cursor / OpenCode (user-level or project-local .agents/skills/democraft)
git clone https://github.com/calavraian/democraft.git ~/.agents/skills/democraft
```

---

## Optional Voiceover Providers & Safe API Key Setup

You **do not need any API key** to use DemoCraft — captions-only exports, BYO audio (`--voice-file`), and offline `Kokoro` TTS all work for **`$0`**.

If you want expressive cloud voiceover, DemoCraft supports:

| Provider | Env Variable | Notes |
| :--- | :--- | :--- |
| **Google Gemini** | `GEMINI_API_KEY` | Expressive commercial & tutorial styles in ES/EN (`gemini-3.8-flash-tts`) |
| **OpenAI** | `OPENAI_API_KEY` | Expressive tone directives (`gpt-4o-mini-tts`), pure stdlib REST |
| **ElevenLabs** | `ELEVENLABS_API_KEY` *(+ optional `ELEVENLABS_VOICE_ID`)* | Studio & custom voices (`eleven_multilingual_v2`); auto-falls back to a free-tier premade voice if a library voice requires a paid plan |
| **Kokoro (Offline)** | *(none — `$0`)* | Automatic local offline fallback (`kokoro-onnx`) |
| **BYO / Mute** | *(none — `$0`)* | Bring your own audio (`--voice-file`) or render silent/captions-only (`--voice none`) |

*(Note: Anthropic / Claude does not provide a native voice TTS API; Claude Code users can pair DemoCraft with Gemini, OpenAI, ElevenLabs, free offline Kokoro, or BYO audio.)*

### Safe Key Handling (Never Paste Keys in Chat)

Copy [`assets/templates/democraft.env.example`](./assets/templates/democraft.env.example) into a **gitignored** `.env.local` file (`chmod 600 .env.local`) and uncomment **only** the provider you want:

```dotenv
# Save in a gitignored .env.local (never commit, never paste in chat)
GEMINI_API_KEY=AIzaSy_YOUR_KEY_HERE
# OPENAI_API_KEY=sk-proj-YOUR_KEY_HERE
# ELEVENLABS_API_KEY=sk_YOUR_KEY_HERE
# ELEVENLABS_VOICE_ID=JBFqnCBsd6RMkjVDRZzb
```

Then pass `--env-file /path/to/.env.local` to `probe.py` and `voice_router.py` — keys are loaded strictly in process memory and never logged or read into chat context.

---

## Running Unit Tests

```bash
pytest tests -v
```

---

## License

- Code, scripts, templates, and documentation: **MIT License** ([LICENSE](./LICENSE))
- Bundled sound effects (`assets/audio/sfx/`): **CC0 1.0 Public Domain** ([assets/audio/LICENSE-CC0.md](./assets/audio/LICENSE-CC0.md))
