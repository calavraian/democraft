"""Unit and runtime verification tests for DemoCraft v1.4 FX Studio templates."""

from __future__ import annotations

import json
import re
import shutil
import struct
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
TEMPLATES_DIR = SKILL_DIR / "assets" / "templates"
FX_JS_PATH = TEMPLATES_DIR / "fx.js"
BACKGROUNDS_JS_PATH = TEMPLATES_DIR / "backgrounds.js"
STARTER_HTML_PATH = TEMPLATES_DIR / "starter.html"
SKILL_MD_PATH = SKILL_DIR / "SKILL.md"
RENDER_FRAMES_SCRIPT = SCRIPTS_DIR / "render_frames.py"

FX_MAX_BYTES = 16_384  # Strict < 16 KB budget
SKILL_MD_MAX_LINES = 120
SVG_XMLNS = "http://www.w3.org/2000/svg"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

sys.path.insert(0, str(SCRIPTS_DIR))

from cdp_client import ChromeSession  # noqa: E402
from probe import find_chromium_browser  # noqa: E402
import render_frames  # noqa: E402


def _run_node_fx(js_body: str) -> Any:
    """Executes a JS snippet against `assets/templates/fx.js` via Node.js."""
    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js runtime not available in PATH")

    runner = (
        "const fx = require(process.argv[1]);\n"
        f"const result = (() => {{\n{js_body}\n}})();\n"
        "process.stdout.write(JSON.stringify(result));\n"
    )
    proc = subprocess.run(
        [node_bin, "-e", runner, str(FX_JS_PATH)],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, f"Node execution failed:\nSTDERR: {proc.stderr}\nSTDOUT: {proc.stdout}"
    return json.loads(proc.stdout)


def _svg_local_tag(elem: ET.Element) -> str:
    return elem.tag.rsplit("}", 1)[-1]


def _parse_png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    assert png_bytes.startswith(PNG_MAGIC), "File does not begin with valid PNG signature"
    assert png_bytes[12:16] == b"IHDR", "PNG missing IHDR chunk"
    width, height = struct.unpack("!II", png_bytes[16:24])
    return int(width), int(height)


# ---------------------------------------------------------------------------
# Static Budgets, Determinism, Hygiene & Skill Contract
# ---------------------------------------------------------------------------


def test_fx_js_within_size_budget() -> None:
    # Arrange
    assert FX_JS_PATH.is_file(), f"Missing {FX_JS_PATH}"

    # Act
    size_bytes = FX_JS_PATH.stat().st_size

    # Assert
    assert 0 < size_bytes < FX_MAX_BYTES, (
        f"fx.js exceeded 16 KB budget: {size_bytes} bytes (limit < {FX_MAX_BYTES})"
    )


def test_fx_js_determinism_and_hygiene_invariants() -> None:
    # Arrange
    source = FX_JS_PATH.read_text(encoding="utf-8")
    forbidden_tokens = (
        "Math.random",
        "Date.now",
        "requestAnimationFrame",
        "performance.now",
        "setTimeout",
        "setInterval",
        "/Users/",
    )

    # Act
    found_forbidden = [tok for tok in forbidden_tokens if tok in source]
    urls = re.findall(r"https?://[^\s\"'`<>)]+", source)
    external_urls = [u for u in urls if u != SVG_XMLNS]

    # Assert
    assert found_forbidden == [], f"Forbidden tokens found in fx.js: {found_forbidden}"
    assert external_urls == [], f"Unexpected external URLs found in fx.js: {external_urls}"


def test_skill_md_line_budget_and_valid_yaml_frontmatter() -> None:
    # Arrange
    raw = SKILL_MD_PATH.read_text(encoding="utf-8")
    lines = raw.splitlines()

    # Act
    match = re.match(r"^---\n(.*?)\n---\n", raw, flags=re.DOTALL)

    # Assert
    assert len(lines) < SKILL_MD_MAX_LINES, (
        f"SKILL.md has {len(lines)} lines (must be < {SKILL_MD_MAX_LINES})"
    )
    assert match is not None, "SKILL.md must begin with valid YAML frontmatter delimited by ---"
    frontmatter = match.group(1)
    assert "\t" not in frontmatter, "YAML frontmatter must not contain tabs"
    assert re.search(r"^name:\s*democraft\s*$", frontmatter, flags=re.MULTILINE)
    assert re.search(r"^description:\s*\S+", frontmatter, flags=re.MULTILINE)
    assert "/Users/" not in raw

    try:
        import yaml  # type: ignore[import-untyped]
    except ImportError:
        yaml = None
    if yaml is not None:
        parsed = yaml.safe_load(frontmatter)
        assert isinstance(parsed, dict)
        assert parsed.get("name") == "democraft"
        assert isinstance(parsed.get("description"), str) and len(parsed["description"]) > 20


def test_starter_html_loads_fx_and_backgrounds_cleanly() -> None:
    # Arrange
    html = STARTER_HTML_PATH.read_text(encoding="utf-8")

    # Act
    bg_pos = html.find('<script src="./backgrounds.js"></script>')
    fx_pos = html.find('<script src="./fx.js"></script>')
    use_pos = html.find("window.DemoCraftFX")
    external_urls = re.findall(r"https?://[^\s\"'`<>)]+", html)

    # Assert
    assert bg_pos != -1, "starter.html must load ./backgrounds.js"
    assert fx_pos != -1, "starter.html must load ./fx.js"
    assert use_pos > fx_pos, "starter.html must load ./fx.js before referencing window.DemoCraftFX"
    assert "window.__DEMOCRAFT_SEEK__" in html
    assert external_urls == [], f"Unexpected external URLs in starter.html: {external_urls}"
    assert "/Users/" not in html


# ---------------------------------------------------------------------------
# Pillar 1: Motion Math & Physics
# ---------------------------------------------------------------------------


def test_motion_math_ease_and_bezier() -> None:
    # Arrange
    script = """
    const names = ["linear", "snappy", "out", "smooth", "swift", "exit", "anticip", "overshoot"];
    const endpoints = {};
    for (const k of names) {
      const fn = fx.EASE[k];
      endpoints[k] = {
        isFn: typeof fn === "function",
        atNeg: fn(-0.5),
        at0: fn(0),
        atMid: fn(0.5),
        at1: fn(1),
        atOver: fn(1.5),
      };
    }
    const customOut = fx.bezier(0.16, 1, 0.3, 1);
    const customLin = fx.bezier(0, 0, 1, 1);
    return {
      endpoints,
      anticipEarly: fx.EASE.anticip(0.15),
      overshootMid: fx.EASE.overshoot(0.6),
      linear42: fx.EASE.linear(0.42),
      customLin37: customLin(0.37),
      customOutSamples: [customOut(0), customOut(0.25), customOut(0.5), customOut(0.75), customOut(1)],
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert
    for name, data in res["endpoints"].items():
        assert data["isFn"] is True, f"Missing EASE.{name}"
        assert data["atNeg"] == 0
        assert data["at0"] == 0
        assert data["at1"] == 1
        assert data["atOver"] == 1

    assert res["linear42"] == pytest.approx(0.42)
    assert res["endpoints"]["snappy"]["atMid"] > 0.5
    assert res["anticipEarly"] < 0.0
    assert res["overshootMid"] > 1.0
    assert res["customLin37"] == pytest.approx(0.37)

    s0, s25, s50, s75, s100 = res["customOutSamples"]
    assert s0 == 0 and s100 == 1
    assert s25 < s50 < s75
    assert s50 > 0.5


def test_motion_math_ramp_stagger_velocity_lagged_and_damped_settle() -> None:
    # Arrange
    script = """
    const linFn = (t) => 120 * t;
    const quadFn = (t) => 50 * t * t;
    return {
      clampLo: fx.clamp(-3, 0, 1),
      clampHi: fx.clamp(5, 0, 1),
      clampNaN: fx.clamp(NaN, 0.25, 1),
      mixMid: fx.mix(10, 30, 0.25),
      rampBefore: fx.ramp(0.5, 1.0, 2.0),
      rampMid: fx.ramp(1.5, 1.0, 2.0),
      rampAfter: fx.ramp(2.5, 1.0, 2.0),
      rampEased: fx.ramp(1.5, 1.0, 2.0, fx.EASE.snappy),
      snappyHalf: fx.EASE.snappy(0.5),
      rampDegenerateBefore: fx.ramp(0.9, 1.0, 1.0),
      rampDegenerateAt: fx.ramp(1.0, 1.0, 1.0),
      stagger0Mid: fx.stagger(0.2, 0, 0.0, 0.1, 0.4),
      stagger2Early: fx.stagger(0.15, 2, 0.0, 0.1, 0.4),
      stagger2Mid: fx.stagger(0.4, 2, 0.0, 0.1, 0.4),
      stagger2Eased: fx.stagger(0.4, 2, 0.0, 0.1, 0.4, fx.EASE.out),
      outHalf: fx.EASE.out(0.5),
      velLin: fx.velocityAt(linFn, 1.0, 1 / 60),
      velQuad: fx.velocityAt(quadFn, 2.0, 1 / 60),
      velAtZero: fx.velocityAt(linFn, 0.0, 1 / 60),
      lagNormal: fx.lagged((x) => x * 10, 0.5, 0.1),
      lagClamped: fx.lagged((x) => x * 10, 0.02, 0.1),
      settle0: fx.dampedSettle(0),
      settle1: fx.dampedSettle(1),
      settleNeg: fx.dampedSettle(-0.2),
      settleOver: fx.dampedSettle(1.4),
      settleCurve: [0.1, 0.25, 0.4, 0.6, 0.8].map((p) => fx.dampedSettle(p)),
      settleRepeat: fx.dampedSettle(0.35),
      settleRepeat2: fx.dampedSettle(0.35),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert
    assert res["clampLo"] == 0
    assert res["clampHi"] == 1
    assert res["clampNaN"] == pytest.approx(0.25)
    assert res["mixMid"] == pytest.approx(15.0)

    assert res["rampBefore"] == 0
    assert res["rampMid"] == pytest.approx(0.5)
    assert res["rampAfter"] == 1
    assert res["rampEased"] == pytest.approx(res["snappyHalf"])
    assert res["rampDegenerateBefore"] == 0
    assert res["rampDegenerateAt"] == 1

    assert res["stagger0Mid"] == pytest.approx(0.5)
    assert res["stagger2Early"] == 0
    assert res["stagger2Mid"] == pytest.approx(0.5)
    assert res["stagger2Eased"] == pytest.approx(res["outHalf"])

    assert res["velLin"] == pytest.approx(120.0, abs=1e-3)
    assert res["velQuad"] == pytest.approx(200.0, abs=1e-2)
    assert res["velAtZero"] == pytest.approx(120.0, abs=1e-3)

    assert res["lagNormal"] == pytest.approx(4.0)
    assert res["lagClamped"] == pytest.approx(0.0)

    assert res["settle0"] == 0
    assert res["settle1"] == 1
    assert res["settleNeg"] == 0
    assert res["settleOver"] == 1
    assert max(res["settleCurve"]) > 1.0, "dampedSettle should exhibit spring overshoot before settling"
    assert res["settleRepeat"] == res["settleRepeat2"]


# ---------------------------------------------------------------------------
# Pillar 2: Lamp Spotlight & Feathered SVG Card Cutout
# ---------------------------------------------------------------------------


def test_lamp_light_pool_and_theater_overlay() -> None:
    # Arrange
    script = """
    const pool = fx.lampLightPoolStyle({
      xPct: 35, yPct: 40, rxPx: 320, ryPx: 200, dimOpacity: 0.4, warmOpacity: 0.2, bounce: 0.15,
    });
    const settled = fx.lampTheaterOverlay({
      xPct: 60, yPct: 55, rxPx: 300, ryPx: 210, flickerP: 1, beamAngleDeg: -12,
    });
    const flickering = fx.lampTheaterOverlay({
      xPct: 60, yPct: 55, rxPx: 300, ryPx: 210, flickerP: 0.25, beamAngleDeg: -12,
    });
    const flickeringRepeat = fx.lampTheaterOverlay({
      xPct: 60, yPct: 55, rxPx: 300, ryPx: 210, flickerP: 0.25, beamAngleDeg: -12,
    });
    return { pool, settled, flickering, flickeringRepeat };
    """

    # Act
    res = _run_node_fx(script)

    # Assert
    pool = res["pool"]
    assert pool["position"] == "absolute"
    assert pool["inset"] == "0"
    assert pool["pointerEvents"] == "none"
    assert pool["mixBlendMode"] == "normal"
    assert pool["background"].count("radial-gradient(ellipse") == 2
    assert "at 35% 40%" in pool["background"]

    settled = res["settled"]
    assert settled["dimStyle"]["mixBlendMode"] == "multiply"
    assert "radial-gradient(" in settled["dimStyle"]["background"]
    assert settled["glowStyle"]["mixBlendMode"] == "soft-light"
    assert float(settled["glowStyle"]["opacity"]) == 0.0

    beam = settled["beamStyle"]
    assert beam["mixBlendMode"] == "screen"
    assert beam["backgroundSize"] == "100% 100%"
    assert beam["backgroundRepeat"] == "no-repeat"
    assert beam["backgroundImage"].startswith('url("data:image/svg+xml;utf8,')
    assert "filter" not in beam
    assert "clipPath" not in beam
    assert "background" not in beam
    assert settled["flickerGain"] == pytest.approx(1.0)

    flickering = res["flickering"]
    assert 0.55 <= flickering["flickerGain"] <= 1.05
    assert float(flickering["glowStyle"]["opacity"]) > 0.0
    assert flickering == res["flickeringRepeat"]


def test_lamp_theater_beam_uses_soft_svg_blur_without_css_filter_clip_clash() -> None:
    # Arrange: regression test for Chromium CSS filter-before-clip-path hard-edge bug
    script = """
    return fx.lampTheaterOverlay({
      xPct: 58, yPct: 52, rxPx: 320, ryPx: 220, flickerP: 1, beamAngleDeg: -16, beamOpacity: 0.3,
    }).beamStyle;
    """

    # Act
    beam = _run_node_fx(script)
    match = re.fullmatch(r'url\("data:image/svg\+xml;utf8,(.+)"\)', beam["backgroundImage"])

    # Assert: single-div beamStyle uses blurred inline SVG backgroundImage without CSS filter/clipPath
    assert "filter" not in beam, "CSS filter must not be set alongside clipPath on beamStyle"
    assert "clipPath" not in beam, "CSS clipPath must not clip a blurred beam into hard edges"
    assert "background" not in beam
    assert beam["mixBlendMode"] == "screen"
    assert beam["backgroundSize"] == "100% 100%"
    assert beam["backgroundRepeat"] == "no-repeat"
    assert float(beam["opacity"]) == pytest.approx(0.3)
    assert match is not None

    decoded_svg = urllib.parse.unquote(match.group(1))
    svg_root = ET.fromstring(decoded_svg)
    assert _svg_local_tag(svg_root) == "svg"
    assert svg_root.attrib["viewBox"] == "0 0 100 100"
    assert svg_root.attrib["preserveAspectRatio"] == "none"

    tags = {_svg_local_tag(el) for el in svg_root.iter()}
    assert {"defs", "filter", "feGaussianBlur", "linearGradient", "stop", "polygon"}.issubset(tags)
    blur_el = next(el for el in svg_root.iter() if _svg_local_tag(el) == "feGaussianBlur")
    assert float(blur_el.attrib["stdDeviation"]) > 0
    poly_el = next(el for el in svg_root.iter() if _svg_local_tag(el) == "polygon")
    assert poly_el.attrib.get("filter") == "url(#b)"
    assert poly_el.attrib.get("fill") == "url(#g)"
    assert len(poly_el.attrib["points"].split()) == 4
    stops = [el for el in svg_root.iter() if _svg_local_tag(el) == "stop"]
    assert float(stops[-1].attrib["stop-opacity"]) == 0.0


def test_feathered_card_mask_explicitly_anchors_mask_and_rects_at_origin() -> None:
    # Arrange: regression test for SVG <mask> default x="-10%" y="-10%" right/bottom 10% clip bug
    script = """
    return fx.featheredCardMaskSvg({
      id: "full-frame",
      width: 1920,
      height: 1080,
      boundsNorm: { x: 0.2, y: 0.25, w: 0.5, h: 0.4 },
    });
    """

    # Act
    svg = _run_node_fx(script)
    root = ET.fromstring(svg)
    mask_el = next(el for el in root.iter() if _svg_local_tag(el) == "mask")
    mask_bg_rect = next(el for el in mask_el if _svg_local_tag(el) == "rect")
    dim_rect = next(
        el for el in root if _svg_local_tag(el) == "rect" and el.attrib.get("mask") == "url(#full-frame-mask)"
    )

    # Assert: mask and both full-viewport rects explicitly anchor at x="0" y="0" covering 1920x1080
    assert mask_el.attrib["maskUnits"] == "userSpaceOnUse"
    assert (mask_el.attrib.get("x"), mask_el.attrib.get("y")) == ("0", "0")
    assert (mask_el.attrib.get("width"), mask_el.attrib.get("height")) == ("1920", "1080")
    assert (mask_bg_rect.attrib.get("x"), mask_bg_rect.attrib.get("y")) == ("0", "0")
    assert (mask_bg_rect.attrib.get("width"), mask_bg_rect.attrib.get("height")) == ("1920", "1080")
    assert (dim_rect.attrib.get("x"), dim_rect.attrib.get("y")) == ("0", "0")
    assert (dim_rect.attrib.get("width"), dim_rect.attrib.get("height")) == ("1920", "1080")


def test_feathered_card_mask_svg_bounds_forms_and_xss_sanitization() -> None:
    # Arrange
    script = """
    const objSvg = fx.featheredCardMaskSvg({
      id: "hero-card",
      width: 1920,
      height: 1080,
      boundsNorm: { x: 0.1, y: 0.2, w: 0.5, h: 0.4 },
      padPx: 10,
      radiusPx: 20,
      spillHex: "#f59e0b",
    });
    const arrSvg = fx.featheredCardMaskSvg({
      id: "hero-card",
      width: 1920,
      height: 1080,
      boundsNorm: [0.1, 0.2, 0.5, 0.4],
      padPx: 10,
      radiusPx: 20,
      spillHex: "#f59e0b",
    });
    const noSpillSvg = fx.featheredCardMaskSvg({
      id: "no-spill",
      boundsNorm: [0.2, 0.2, 0.6, 0.6],
    });
    const xssSvg = fx.featheredCardMaskSvg({
      id: 'evil"><script>alert(1)</script>',
      dimColor: '#000" onload="alert(1)"><img src=x onerror=alert(1)>',
      spillHex: '#fff";<svg onload=alert(1)>',
      boundsNorm: { x: 0.15, y: 0.15, w: 0.4, h: 0.4 },
    });
    const emptyIdSvg = fx.featheredCardMaskSvg({ id: '<>"!@#$%' });
    return { objSvg, arrSvg, noSpillSvg, xssSvg, emptyIdSvg };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: object & array boundsNorm produce identical valid SVG
    assert res["objSvg"] == res["arrSvg"]
    obj_root = ET.fromstring(res["objSvg"])
    assert _svg_local_tag(obj_root) == "svg"
    assert obj_root.attrib["viewBox"] == "0 0 1920 1080"
    assert 'id="hero-card-spill"' in res["objSvg"]
    assert 'id="hero-card-tight"' in res["objSvg"]
    assert 'mask="url(#hero-card-mask)"' in res["objSvg"]
    assert 'stroke="#f59e0b"' in res["objSvg"]
    assert "stroke=" not in res["noSpillSvg"]

    # Assert: XSS payloads cannot inject tags, break XML attributes, or attach event handlers
    xss_svg = res["xssSvg"]
    assert "<script" not in xss_svg
    assert "<img" not in xss_svg
    xss_root = ET.fromstring(xss_svg)
    allowed_tags = {"svg", "defs", "filter", "feGaussianBlur", "mask", "rect"}
    for elem in xss_root.iter():
        assert _svg_local_tag(elem) in allowed_tags
        for attr_name in elem.attrib:
            assert not attr_name.lower().startswith("on"), f"Injected event handler attribute: {attr_name}"
        if "id" in elem.attrib:
            assert re.fullmatch(r"[A-Za-z0-9_-]+", elem.attrib["id"])

    # Assert: pure-punctuation hostile ID falls back cleanly to default
    assert 'id="dc-card-mask-mask"' in res["emptyIdSvg"]


def test_lamp_focus_all_shapes_and_unified_return_contract() -> None:
    # Arrange
    script = """
    const bounds = [0.35, 0.25, 0.12, 0.06];
    return {
      defCall: fx.lampFocus({ boundsNorm: bounds }),
      ellipse: fx.lampFocus({ boundsNorm: bounds, shape: "ellipse", mode: "light" }),
      circle: fx.lampFocus({ boundsNorm: bounds, shape: "circle", mode: "light" }),
      rrect: fx.lampFocus({ boundsNorm: bounds, shape: "rounded-rect", mode: "light" }),
      fallback: fx.lampFocus({ boundsNorm: bounds, shape: "hexagon", mode: "neon" }),
      tinyCircle: fx.lampFocus({ boundsNorm: [0.5, 0.5, 0.002, 0.002], shape: "circle", tightness: 1 }),
      tinyEllipse: fx.lampFocus({ boundsNorm: [0.5, 0.5, 0.002, 0.002], shape: "ellipse", tightness: 1 }),
    };
    """
    expected_keys = {
        "shape", "mode", "kind", "xPct", "yPct", "rxPx", "ryPx",
        "style", "dimStyle", "glowStyle", "beamStyle", "svg",
    }
    bw, bh = 0.12 * 1920, 0.06 * 1080
    pf_default = 1.45 + (0.22 - 1.45) * 0.65
    expected_circle_r = round(((bw**2 + bh**2) ** 0.5) * 0.5 * (1 + pf_default * 0.65), 2)
    expected_ell_rx = round(bw * 0.5 * (1 + pf_default * 0.85), 2)
    expected_ell_ry = round(bh * 0.5 * (1 + pf_default * 1.15), 2)

    # Act
    res = _run_node_fx(script)

    # Assert: unified schema across all shapes & fallback normalization
    for key in ("defCall", "ellipse", "circle", "rrect", "fallback"):
        assert set(res[key].keys()) == expected_keys
        assert res[key]["xPct"] == pytest.approx(41.0)
        assert res[key]["yPct"] == pytest.approx(28.0)

    assert res["defCall"] == res["ellipse"]
    assert res["fallback"] == res["ellipse"]

    ell = res["ellipse"]
    assert (ell["shape"], ell["mode"], ell["kind"]) == ("ellipse", "light", "css")
    assert ell["rxPx"] == pytest.approx(expected_ell_rx, abs=0.05)
    assert ell["ryPx"] == pytest.approx(expected_ell_ry, abs=0.05)
    assert ell["rxPx"] > ell["ryPx"]
    assert ell["style"] == ell["dimStyle"]
    assert ell["glowStyle"] is None and ell["beamStyle"] is None
    assert ell["svg"] == ""
    assert "at 41% 28%" in ell["style"]["background"]

    cir = res["circle"]
    assert (cir["shape"], cir["mode"], cir["kind"]) == ("circle", "light", "css")
    assert cir["rxPx"] == cir["ryPx"] == pytest.approx(expected_circle_r, abs=0.05)
    assert cir["style"] == cir["dimStyle"]
    assert cir["glowStyle"] is None and cir["beamStyle"] is None
    assert cir["svg"] == ""

    rr = res["rrect"]
    assert (rr["shape"], rr["mode"], rr["kind"]) == ("rounded-rect", "light", "svg")
    assert rr["style"] is None and rr["dimStyle"] is None
    assert rr["glowStyle"] is None and rr["beamStyle"] is None
    rr_root = ET.fromstring(rr["svg"])
    assert _svg_local_tag(rr_root) == "svg"
    assert rr_root.attrib["viewBox"] == "0 0 1920 1080"
    mask_el = next(el for el in rr_root.iter() if _svg_local_tag(el) == "mask")
    assert (mask_el.attrib.get("x"), mask_el.attrib.get("y")) == ("0", "0")
    assert (mask_el.attrib.get("width"), mask_el.attrib.get("height")) == ("1920", "1080")
    dim_rect = next(el for el in rr_root if _svg_local_tag(el) == "rect" and "mask" in el.attrib)
    assert dim_rect.attrib["fill"] == "#463826"
    assert float(dim_rect.attrib["fill-opacity"]) == pytest.approx(0.42)

    # Assert: minimum radius floor clamping on tiny icons
    assert res["tinyCircle"]["rxPx"] == 24 and res["tinyCircle"]["ryPx"] == 24
    assert res["tinyEllipse"]["rxPx"] == 28 and res["tinyEllipse"]["ryPx"] == 22


def test_lamp_focus_tightness_monotonic_shrinking_and_iris_closing() -> None:
    # Arrange
    script = """
    const bounds = [0.25, 0.25, 0.16, 0.10];
    const shapes = ["circle", "ellipse", "rounded-rect"];
    const out = {};
    for (const shape of shapes) {
      out[shape] = {
        tight: [0, 0.5, 1].map((tightness) => fx.lampFocus({ boundsNorm: bounds, shape, tightness, focusP: 1 })),
        iris: [0, 0.5, 1].map((focusP) => fx.lampFocus({ boundsNorm: bounds, shape, tightness: 0.65, focusP })),
      };
    }
    return out;
    """

    def _rrect_metrics(svg_str: str) -> tuple[float, float, float, float]:
        root = ET.fromstring(svg_str)
        mask_el = next(el for el in root.iter() if _svg_local_tag(el) == "mask")
        cutout_rects = [el for el in mask_el if _svg_local_tag(el) == "rect" and el.attrib.get("fill") == "#000"]
        blurs = [float(el.attrib["stdDeviation"]) for el in root.iter() if _svg_local_tag(el) == "feGaussianBlur"]
        rect = cutout_rects[-1]
        return float(rect.attrib["width"]), float(rect.attrib["height"]), min(blurs), max(blurs)

    # Act
    res = _run_node_fx(script)

    # Assert: monotonic tightening across all 3 shapes for both tightness and focusP
    for shape in ("circle", "ellipse", "rounded-rect"):
        t0, t5, t1 = res[shape]["tight"]
        assert t0["rxPx"] > t5["rxPx"] > t1["rxPx"], f"{shape} rxPx must shrink monotonically with tightness"
        assert t0["ryPx"] > t5["ryPx"] > t1["ryPx"], f"{shape} ryPx must shrink monotonically with tightness"

        f0, f5, f1 = res[shape]["iris"]
        assert f0["rxPx"] > f5["rxPx"] > f1["rxPx"], f"{shape} rxPx must close monotonically with focusP"
        assert f0["ryPx"] > f5["ryPx"] > f1["ryPx"], f"{shape} ryPx must close monotonically with focusP"

    # Assert: exact ~2.25x iris opening ratio at focusP=0 vs focusP=1 for circle & ellipse
    for shape in ("circle", "ellipse"):
        f0, _, f1 = res[shape]["iris"]
        assert f0["rxPx"] / f1["rxPx"] == pytest.approx(2.25, abs=0.02)
        assert f0["ryPx"] / f1["ryPx"] == pytest.approx(2.25, abs=0.02)

    # Assert: rounded-rect SVG cutout box & blur sigmas shrink dynamically with tightness & focusP
    tw0, th0, _, _ = _rrect_metrics(res["rounded-rect"]["tight"][0]["svg"])
    tw1, th1, _, _ = _rrect_metrics(res["rounded-rect"]["tight"][2]["svg"])
    assert tw0 > tw1 and th0 > th1

    fw0, fh0, tsig0, ssig0 = _rrect_metrics(res["rounded-rect"]["iris"][0]["svg"])
    fw1, fh1, tsig1, ssig1 = _rrect_metrics(res["rounded-rect"]["iris"][2]["svg"])
    assert fw0 > fw1 and fh0 > fh1
    assert tsig0 > tsig1 and ssig0 > ssig1


def test_lamp_focus_light_vs_theater_modes_and_passthroughs() -> None:
    # Arrange
    script = """
    const bounds = [0.3, 0.3, 0.2, 0.12];
    return {
      cssLight: fx.lampFocus({
        boundsNorm: bounds, shape: "ellipse", mode: "light",
        dimOpacity: 0.44, warmOpacity: 0.24, bounce: 0.2,
      }),
      cssTheaterSettled: fx.lampFocus({
        boundsNorm: bounds, shape: "ellipse", mode: "theater",
        flickerP: 1, beamAngleDeg: -10, beamOpacity: 0.32, dimOpacity: 0.9,
      }),
      cssTheaterFlicker: fx.lampFocus({
        boundsNorm: bounds, shape: "circle", mode: "theater",
        flickerP: 0.25, beamAngleDeg: -10, beamOpacity: 0.32,
      }),
      rrLightCustom: fx.lampFocus({
        boundsNorm: bounds, shape: "rounded-rect", mode: "light",
        id: "cta-light", radiusPx: 14, dimColor: "#332a1e", dimOpacity: 0.38, spillHex: "#f59e0b",
      }),
      rrTheaterSettled: fx.lampFocus({
        boundsNorm: bounds, shape: "rounded-rect", mode: "theater",
        id: "cta-theater", flickerP: 1, beamAngleDeg: -14, beamOpacity: 0.28,
      }),
      rrTheaterFlicker: fx.lampFocus({
        boundsNorm: bounds, shape: "rounded-rect", mode: "theater",
        id: "cta-flicker", flickerP: 0.25, beamOpacity: 0.28,
      }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: CSS light mode
    cl = res["cssLight"]
    assert cl["style"]["mixBlendMode"] == "normal"
    assert "rgba(70,56,38,0.44)" in cl["style"]["background"]
    assert cl["glowStyle"] is None and cl["beamStyle"] is None

    # Assert: CSS theater mode (settled & flickering)
    ct = res["cssTheaterSettled"]
    assert ct["dimStyle"]["mixBlendMode"] == "multiply"
    assert ct["style"] == ct["dimStyle"]
    assert ct["glowStyle"]["mixBlendMode"] == "soft-light"
    assert float(ct["glowStyle"]["opacity"]) == 0.0
    assert ct["beamStyle"]["mixBlendMode"] == "screen"
    assert float(ct["beamStyle"]["opacity"]) == pytest.approx(0.32)
    assert "filter" not in ct["beamStyle"] and "clipPath" not in ct["beamStyle"]

    ctf = res["cssTheaterFlicker"]
    assert float(ctf["glowStyle"]["opacity"]) > 0.0

    # Assert: rounded-rect light custom overrides
    rrl = res["rrLightCustom"]
    assert rrl["kind"] == "svg" and rrl["style"] is None and rrl["beamStyle"] is None
    assert 'id="cta-light-mask"' in rrl["svg"]
    assert 'rx="14"' in rrl["svg"]
    assert 'fill="#332a1e"' in rrl["svg"]
    assert 'fill-opacity="0.38"' in rrl["svg"]
    assert 'stroke="#f59e0b"' in rrl["svg"]

    # Assert: rounded-rect theater mode combines SVG cutout (#0e0c0a @ 0.86) + soft volumetric beamStyle
    rrt = res["rrTheaterSettled"]
    assert rrt["kind"] == "svg" and rrt["style"] is None and rrt["dimStyle"] is None
    assert 'fill="#0e0c0a"' in rrt["svg"]
    assert 'fill-opacity="0.86"' in rrt["svg"]
    assert rrt["beamStyle"] is not None
    assert rrt["beamStyle"]["mixBlendMode"] == "screen"
    assert float(rrt["beamStyle"]["opacity"]) == pytest.approx(0.28)
    assert rrt["beamStyle"]["backgroundImage"].startswith('url("data:image/svg+xml;utf8,')
    assert "filter" not in rrt["beamStyle"] and "clipPath" not in rrt["beamStyle"]
    assert float(rrt["glowStyle"]["opacity"]) == 0.0
    assert float(res["rrTheaterFlicker"]["glowStyle"]["opacity"]) > 0.0


def test_lamp_focus_bounds_forms_determinism_and_xss_sanitization() -> None:
    # Arrange
    script = """
    const arr = [0.2, 0.3, 0.4, 0.2];
    const obj = { x: 0.2, y: 0.3, w: 0.4, h: 0.2 };
    return {
      ellArr: fx.lampFocus({ boundsNorm: arr, shape: "ellipse", mode: "theater", flickerP: 0.4, focusP: 0.6 }),
      ellObj: fx.lampFocus({ boundsNorm: obj, shape: "ellipse", mode: "theater", flickerP: 0.4, focusP: 0.6 }),
      cirArr: fx.lampFocus({ boundsNorm: arr, shape: "circle", mode: "light", focusP: 0.6 }),
      cirObj: fx.lampFocus({ boundsNorm: obj, shape: "circle", mode: "light", focusP: 0.6 }),
      rrArr: fx.lampFocus({ boundsNorm: arr, shape: "rounded-rect", mode: "theater", focusP: 0.6 }),
      rrObj: fx.lampFocus({ boundsNorm: obj, shape: "rounded-rect", mode: "theater", focusP: 0.6 }),
      vertical: fx.lampFocus({ boundsNorm: [0.1, 0.4, 0.8, 0.2], width: 1080, height: 1920, shape: "rounded-rect" }),
      xssLight: fx.lampFocus({
        boundsNorm: obj,
        shape: "rounded-rect",
        mode: "light",
        id: 'evil"><script>alert(1)</script>',
        dimColor: '#463826" onload="alert(1)"><img src=x onerror=alert(1)>',
        spillHex: '#fff";<svg onload=alert(1)>',
      }),
      punctLight: fx.lampFocus({
        boundsNorm: obj,
        shape: "rounded-rect",
        mode: "light",
        id: '<>"!@#$%',
        dimColor: '<>"\\';',
      }),
      punctTheater: fx.lampFocus({
        boundsNorm: obj,
        shape: "rounded-rect",
        mode: "theater",
        id: '<>"!@#$%',
        dimColor: '<>"\\';',
      }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: array & object boundsNorm are identical across all 3 shapes
    assert res["ellArr"] == res["ellObj"]
    assert res["cirArr"] == res["cirObj"]
    assert res["rrArr"] == res["rrObj"]
    assert res["ellArr"]["xPct"] == pytest.approx(40.0)
    assert res["ellArr"]["yPct"] == pytest.approx(40.0)

    # Assert: vertical 9:16 viewport scales cleanly
    vert = res["vertical"]
    assert vert["xPct"] == pytest.approx(50.0) and vert["yPct"] == pytest.approx(50.0)
    vert_root = ET.fromstring(vert["svg"])
    assert vert_root.attrib["viewBox"] == "0 0 1080 1920"

    # Assert: XSS payloads cannot inject tags, break XML, or add event attributes
    xss_svg = res["xssLight"]["svg"]
    assert "<script" not in xss_svg and "<img" not in xss_svg
    xss_root = ET.fromstring(xss_svg)
    allowed_tags = {"svg", "defs", "filter", "feGaussianBlur", "mask", "rect"}
    for elem in xss_root.iter():
        assert _svg_local_tag(elem) in allowed_tags
        for attr_name in elem.attrib:
            assert not attr_name.lower().startswith("on"), f"Injected event handler: {attr_name}"
        if "id" in elem.attrib:
            assert re.fullmatch(r"[A-Za-z0-9_-]+", elem.attrib["id"])

    # Assert: pure-punctuation hostile ID & dimColor fall back cleanly per mode
    assert 'id="dc-lamp-focus-mask"' in res["punctLight"]["svg"]
    assert 'fill="#463826"' in res["punctLight"]["svg"]
    assert 'id="dc-lamp-focus-mask"' in res["punctTheater"]["svg"]
    assert 'fill="#0e0c0a"' in res["punctTheater"]["svg"]


# ---------------------------------------------------------------------------
# Pillar 3: Sharp 2.5D PageCam & Optical DoF
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "vw", "vh", "zoom", "cx", "cy"),
    [
        ("16:9", 1920, 1080, 1.8, 480, 320),
        ("9:16", 1080, 1920, 1.6, 540, 640),
        ("1:1", 1080, 1080, 2.0, 270, 810),
    ],
)
def test_page_cam_styles_across_aspect_ratios(
    label: str,
    vw: int,
    vh: int,
    zoom: float,
    cx: float,
    cy: float,
) -> None:
    # Arrange
    script = f"""
    const neutral = fx.pageCamStyles({{ vw: {vw}, vh: {vh}, zoom: 1, persp: 1400 }});
    const focused = fx.pageCamStyles({{
      vw: {vw}, vh: {vh}, zoom: {zoom}, cx: {cx}, cy: {cy}, rotX: 4.5, rotY: -6.25, persp: 1400,
    }});
    const fakeEl = {{ style: {{}} }};
    const applied = fx.applyPageCam(fakeEl, {{ vw: {vw}, vh: {vh}, zoom: {zoom}, cx: {cx}, cy: {cy} }});
    const nullApplied = fx.applyPageCam(null, {{ vw: {vw}, vh: {vh}, zoom: 1.2 }});
    return {{ neutral, focused, fakeStyle: fakeEl.style, applied, nullApplied }};
    """
    expected_tx = round(vw / (2 * zoom) - cx, 2)
    expected_ty = round(vh / (2 * zoom) - cy, 2)
    expected_ep = round(1400 * zoom, 2)

    # Act
    res = _run_node_fx(script)

    # Assert
    neutral = res["neutral"]
    assert float(neutral["zoom"]) == pytest.approx(1.0)
    assert "translate(0px, 0px)" in neutral["transform"]
    assert "scale(" not in neutral["transform"], f"PageCam ({label}) must use CSS zoom, never transform scale()"

    focused = res["focused"]
    assert float(focused["zoom"]) == pytest.approx(zoom)
    assert focused["perspective"] == f"{expected_ep:g}px"
    assert focused["transformOrigin"] == f"{cx:g}px {cy:g}px"
    assert "scale(" not in focused["transform"]
    assert f"translate({expected_tx:g}px, {expected_ty:g}px)" in focused["transform"]
    assert f"perspective({expected_ep:g}px)" in focused["transform"]
    assert "rotateX(4.5deg)" in focused["transform"]
    assert "rotateY(-6.25deg)" in focused["transform"]

    assert res["fakeStyle"] == res["applied"]
    assert float(res["nullApplied"]["zoom"]) == pytest.approx(1.2)


def test_dof_band_style_all_edges_and_zero_blur() -> None:
    # Arrange
    script = """
    return {
      bottom: fx.dofBandStyle({ edge: "bottom", heightPct: 24, blurPx: 10, opacity: 0.9 }),
      top: fx.dofBandStyle({ edge: "top", heightPct: 20, blurPx: 8 }),
      left: fx.dofBandStyle({ edge: "left", heightPct: 18, blurPx: 12 }),
      right: fx.dofBandStyle({ edge: "right", heightPct: 15, blurPx: 6 }),
      zeroBlur: fx.dofBandStyle({ edge: "bottom", blurPx: 0 }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert
    assert res["bottom"]["bottom"] == "0" and res["bottom"]["height"] == "24%"
    assert "to top" in res["bottom"]["maskImage"]
    assert res["bottom"]["backdropFilter"] == "blur(10px)"
    assert res["bottom"]["WebkitBackdropFilter"] == "blur(10px)"
    assert res["bottom"]["WebkitMaskImage"] == res["bottom"]["maskImage"]

    assert res["top"]["top"] == "0" and res["top"]["height"] == "20%"
    assert "to bottom" in res["top"]["maskImage"]

    assert res["left"]["left"] == "0" and res["left"]["width"] == "18%"
    assert "to right" in res["left"]["maskImage"]

    assert res["right"]["right"] == "0" and res["right"]["width"] == "15%"
    assert "to left" in res["right"]["maskImage"]

    assert res["zeroBlur"]["backdropFilter"] == "none"
    assert res["zeroBlur"]["WebkitBackdropFilter"] == "none"


# ---------------------------------------------------------------------------
# Pillar 4: Studio Surface Polish Kit
# ---------------------------------------------------------------------------


def test_surface_polish_grain_vignette_shadow_and_sheen() -> None:
    # Arrange
    script = """
    return {
      uri0: fx.grainDataUri(0),
      uri6: fx.grainDataUri(6),
      uriNeg1: fx.grainDataUri(-1),
      uri5: fx.grainDataUri(5),
      grainF0: fx.grainStyle(0, { fps: 30, stepFrames: 2, opacity: 0.05 }),
      grainF1: fx.grainStyle(1 / 30, { fps: 30, stepFrames: 2, opacity: 0.05 }),
      grainF2: fx.grainStyle(2 / 30, { fps: 30, stepFrames: 2, opacity: 0.05 }),
      vigHex: fx.vignetteStyle({ color: "#18181b", innerAlpha: 0, outerAlpha: 0.35 }),
      vigRgb: fx.vignetteStyle({ color: "24, 24, 27", innerAlpha: 0, outerAlpha: 0.35 }),
      vigBad: fx.vignetteStyle({ color: "not-a-color" }),
      shadowNone: fx.softShadow(0),
      shadowLow: fx.softShadow(1, { color: "#18181b" }),
      shadowHigh: fx.softShadow(4, { color: "#18181b" }),
      sheen0: fx.sheenStyle(0, { opacity: 0.3, angleDeg: 120 }),
      sheenHalf: fx.sheenStyle(0.5, { opacity: 0.3, angleDeg: 120 }),
      sheen1: fx.sheenStyle(1, { opacity: 0.3, angleDeg: 120 }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: grain determinism & 2s stepping
    assert res["uri0"].startswith("data:image/svg+xml;utf8,")
    assert "feTurbulence" in urllib.parse.unquote(res["uri0"])
    assert res["uri0"] == res["uri6"]
    assert res["uriNeg1"] == res["uri5"]
    assert res["grainF0"]["mixBlendMode"] == "overlay"
    assert res["grainF0"]["opacity"] == "0.05"
    assert res["grainF0"]["backgroundImage"] == res["grainF1"]["backgroundImage"]
    assert res["grainF0"]["backgroundImage"] != res["grainF2"]["backgroundImage"]

    # Assert: vignette color normalization & fallback
    assert res["vigHex"] == res["vigRgb"]
    assert res["vigHex"]["background"].count("radial-gradient(") == 2
    assert "rgba(24,24,27," in res["vigHex"]["background"]
    assert "rgba(18,16,14," in res["vigBad"]["background"]

    # Assert: physical 2-layer shadows
    assert res["shadowNone"] == "none"
    assert res["shadowLow"].count("rgba(24,24,27,") == 2
    assert res["shadowHigh"].count("rgba(24,24,27,") == 2
    assert res["shadowLow"] != res["shadowHigh"]

    # Assert: sheen envelope peaks at midpoint and fades to 0 at boundaries
    assert "linear-gradient(120deg," in res["sheenHalf"]["background"]
    assert "rgba(255,255,255,0.3)" in res["sheenHalf"]["background"]
    assert "rgba(255,255,255,0.3)" not in res["sheen0"]["background"]
    assert "rgba(255,255,255,0.3)" not in res["sheen1"]["background"]


# ---------------------------------------------------------------------------
# Pillar 5: Directional SpeedBlur
# ---------------------------------------------------------------------------


def test_speed_blur_filter_svg_below_and_above_threshold() -> None:
    # Arrange
    script = """
    return {
      still: fx.speedBlurFilterSvg({ id: "sb-still", vx: 0, vy: 0 }),
      below: fx.speedBlurFilterSvg({ id: "sb-low", vx: 5, vy: 5, strength: 0.018 }),
      above: fx.speedBlurFilterSvg({ id: "sb-fast", vx: 600, vy: 800, strength: 0.018 }),
      clamped: fx.speedBlurFilterSvg({ id: "sb-max", vx: 50000, vy: 0, maxBlur: 20 }),
      xss: fx.speedBlurFilterSvg({ id: 'bad"><script>x</script>', vx: 800, vy: 0 }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: below threshold disables filter cleanly
    for key in ("still", "below"):
        item = res[key]
        assert item["svg"] == ""
        assert item["filterUrl"] == "none"
        assert item["stdDeviation"] == 0
        assert item["angleDeg"] == 0
        assert item["rotateStyle"] == "none"
        assert item["counterRotateStyle"] == "none"

    # Assert: above threshold builds 1D directional feGaussianBlur with counter-rotation
    above = res["above"]
    assert above["filterUrl"] == "url(#sb-fast)"
    assert above["stdDeviation"] == pytest.approx(18.0)
    assert above["angleDeg"] == pytest.approx(53.13, abs=0.05)
    assert above["rotateStyle"] == "rotate(-53.13deg)"
    assert above["counterRotateStyle"] == "rotate(53.13deg)"
    svg_root = ET.fromstring(above["svg"])
    assert _svg_local_tag(svg_root) == "svg"
    assert 'stdDeviation="18 0"' in above["svg"]

    # Assert: maxBlur clamp & XSS id sanitization
    assert res["clamped"]["stdDeviation"] == pytest.approx(20.0)
    assert "<script" not in res["xss"]["svg"]
    ET.fromstring(res["xss"]["svg"])


# ---------------------------------------------------------------------------
# Pillar 6: Typography, Focus & Transitions
# ---------------------------------------------------------------------------


def test_typography_blur_slide_masked_rise_and_marker_underline() -> None:
    # Arrange
    script = """
    return {
      bs0: fx.blurSlideStyle(0, { blurPx: 10, yPx: 28 }),
      bsHalf: fx.blurSlideStyle(0.5, { blurPx: 10, yPx: 28 }),
      bs1: fx.blurSlideStyle(1, { blurPx: 10, yPx: 28 }),
      mr0: fx.maskedRiseStyle(0, { yPct: 110 }),
      mrHalf: fx.maskedRiseStyle(0.5, { yPct: 110 }),
      mr1: fx.maskedRiseStyle(1, { yPct: 110 }),
      mk0: fx.markerUnderlineSvg({ id: "u-0", width: 260, height: 22, p: 0 }),
      mk1: fx.markerUnderlineSvg({ id: "u-1", width: 260, height: 22, p: 1, color: "#059669" }),
      mkXss: fx.markerUnderlineSvg({ id: 'm"><script>', color: '#f00" onclick="alert(1)' }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: blurSlideStyle
    assert res["bs0"]["opacity"] == "0"
    assert res["bs0"]["transform"] == "translate3d(0, 28px, 0)"
    assert res["bs0"]["filter"] == "blur(10px)"
    assert res["bsHalf"]["filter"] == "blur(5px)"
    assert res["bs1"]["opacity"] == "1"
    assert res["bs1"]["transform"] == "translate3d(0, 0px, 0)"
    assert res["bs1"]["filter"] == "none"

    # Assert: maskedRiseStyle
    assert res["mr0"]["display"] == "inline-block"
    assert res["mr0"]["opacity"] == "0"
    assert res["mr0"]["transform"] == "translate3d(0, 110%, 0)"
    assert res["mrHalf"]["opacity"] == "1"
    assert res["mrHalf"]["transform"] == "translate3d(0, 55%, 0)"
    assert res["mr1"]["opacity"] == "1"
    assert res["mr1"]["transform"] == "translate3d(0, 0%, 0)"

    # Assert: markerUnderlineSvg
    mk0_root = ET.fromstring(res["mk0"])
    mk1_root = ET.fromstring(res["mk1"])
    assert _svg_local_tag(mk0_root) == "svg"
    assert 'opacity="0"' in res["mk0"]
    assert 'opacity="0.86"' in res["mk1"]
    assert 'stroke-dashoffset="0"' in res["mk1"]
    assert 'stroke="#059669"' in res["mk1"]
    assert "<script" not in res["mkXss"]
    mk_xss_root = ET.fromstring(res["mkXss"])
    for elem in mk_xss_root.iter():
        assert all(not a.lower().startswith("on") for a in elem.attrib)


def test_digit_roll_offset_and_columns() -> None:
    # Arrange
    script = """
    return {
      off3: fx.digitRollOffset(3, 1.2),
      offWrap: fx.digitRollOffset(13, 1.2),
      offNeg: fx.digitRollOffset(-1, 1),
      colsStart: fx.digitRollColumns(0, 100, 0),
      colsEnd: fx.digitRollColumns(0, 100, 1),
      colsDecNeg: fx.digitRollColumns(-12.5, 42.75, 0),
      colsDecEnd: fx.digitRollColumns(-12.5, 42.75, 1),
      colsRollover: fx.digitRollColumns(0, 20, 0.495),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert
    assert res["off3"] == "translateY(-3.6em)"
    assert res["offWrap"] == "translateY(-3.6em)"
    assert res["offNeg"] == "translateY(-9em)"

    assert [c["char"] for c in res["colsStart"]] == ["0"]
    assert [c["char"] for c in res["colsEnd"]] == ["1", "0", "0"]
    assert [c["digit"] for c in res["colsEnd"]] == [1, 0, 0]

    assert [c["char"] for c in res["colsDecNeg"]] == ["-", "1", "2", ".", "5", "0"]
    assert res["colsDecNeg"][0]["isDigit"] is False and res["colsDecNeg"][0]["digit"] is None
    assert res["colsDecNeg"][3]["isDigit"] is False and res["colsDecNeg"][3]["digit"] is None
    assert [c["char"] for c in res["colsDecEnd"]] == ["4", "2", ".", "7", "5"]

    # At cur = 9.9 (toFixed(0) -> "10"), tens wheel cascades smoothly (0.9) alongside ones wheel (9.9)
    assert len(res["colsRollover"]) == 2
    tens_col, ones_col = res["colsRollover"]
    assert tens_col["isDigit"] is True
    assert tens_col["digit"] == 0
    assert tens_col["wheel"] == pytest.approx(0.9, abs=0.05)
    assert tens_col["offsetEm"] == pytest.approx(-0.9, abs=0.05)
    assert ones_col["isDigit"] is True
    assert ones_col["digit"] == 9
    assert ones_col["wheel"] == pytest.approx(9.9, abs=0.05)
    assert ones_col["offsetEm"] == pytest.approx(-9.9, abs=0.05)


def test_transitions_flash_whip_before_after_and_reticle_brackets() -> None:
    # Arrange
    script = """
    return {
      flash0: fx.flashCutStyle(0, { peak: 0.85, color: "#ffffff" }),
      flashPeak: fx.flashCutStyle(0.25, { peak: 0.85, color: "#ffffff" }),
      flash1: fx.flashCutStyle(1, { peak: 0.85, color: "#ffffff" }),
      whip0: fx.whipBrakeOffset(0, { distancePx: 960, dir: 1 }),
      whipNeg0: fx.whipBrakeOffset(0, { distancePx: 960, dir: -1 }),
      whipHalf: fx.whipBrakeOffset(0.5, { distancePx: 960, dir: 1 }),
      whip1: fx.whipBrakeOffset(1, { distancePx: 960, dir: 1 }),
      ba0: fx.beforeAfterClip(0),
      baHalf: fx.beforeAfterClip(0.5, { overshoot: 0 }),
      baOver: fx.beforeAfterClip(0.5, { overshoot: 0.12 }),
      ba1: fx.beforeAfterClip(1, { overshoot: 0.12 }),
      retObj: fx.reticleBracketsSvg({ boundsNorm: { x: 0.2, y: 0.2, w: 0.4, h: 0.3 }, p: 1, color: "#059669" }),
      retArr: fx.reticleBracketsSvg({ boundsNorm: [0.2, 0.2, 0.4, 0.3], p: 1, color: "#059669" }),
      retStart: fx.reticleBracketsSvg({ boundsNorm: [0.2, 0.2, 0.4, 0.3], p: 0 }),
      retXss: fx.reticleBracketsSvg({ color: '#059669"><script>alert(1)</script>' }),
    };
    """

    # Act
    res = _run_node_fx(script)

    # Assert: flashCutStyle
    assert res["flash0"]["display"] == "none"
    assert res["flashPeak"]["display"] == "block"
    assert float(res["flashPeak"]["opacity"]) == pytest.approx(0.85)
    assert res["flash1"]["display"] == "none"

    # Assert: whipBrakeOffset
    assert res["whip0"] == 960
    assert res["whipNeg0"] == -960
    assert 0 < res["whipHalf"] < 960
    assert res["whip1"] == 0

    # Assert: beforeAfterClip
    assert res["ba0"] == {"clipPath": "inset(0 100% 0 0)", "dividerLeftPct": 0}
    assert res["baHalf"] == {"clipPath": "inset(0 50% 0 0)", "dividerLeftPct": 50}
    assert res["baOver"]["dividerLeftPct"] > 50
    assert res["ba1"] == {"clipPath": "inset(0 0% 0 0)", "dividerLeftPct": 100}

    # Assert: reticleBracketsSvg
    assert res["retObj"] == res["retArr"]
    ret_root = ET.fromstring(res["retObj"])
    assert _svg_local_tag(ret_root) == "svg"
    assert res["retObj"].count(" V ") == 4 and res["retObj"].count(" H ") == 4
    assert 'opacity="1"' in res["retObj"]
    assert 'opacity="0"' in res["retStart"]
    assert res["retObj"] != res["retStart"]
    assert "<script" not in res["retXss"]
    ET.fromstring(res["retXss"])


# ---------------------------------------------------------------------------
# Live Chrome CDP Runtime Smoke Test
# ---------------------------------------------------------------------------


def test_starter_html_chrome_cdp_stills_smoke(tmp_path: Path) -> None:
    # Arrange
    if not find_chromium_browser():
        pytest.skip("No Chromium-based browser available for live CDP smoke test")

    comp_dir = tmp_path / "composition"
    comp_dir.mkdir(parents=True)
    for src in (STARTER_HTML_PATH, FX_JS_PATH, BACKGROUNDS_JS_PATH):
        shutil.copy2(src, comp_dir / src.name)
    out_dir = tmp_path / "stills"

    # Act: render real stills via render_frames.py CLI
    proc = subprocess.run(
        [
            sys.executable,
            str(RENDER_FRAMES_SCRIPT),
            str(comp_dir / "starter.html"),
            "--out-dir",
            str(out_dir),
            "--format",
            "landscape",
            "--duration",
            "4.0",
            "--fps",
            "30",
            "--stills",
            "0.5,1.5",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )

    # Assert: CLI succeeded cleanly with expected JSON metadata & valid animated PNGs
    assert proc.returncode == 0, f"render_frames.py failed:\nSTDERR: {proc.stderr}\nSTDOUT: {proc.stdout}"
    assert proc.stderr.strip() == "", f"Unexpected stderr output: {proc.stderr}"
    summary = json.loads(proc.stdout)
    assert summary["rendered_count"] == 2
    assert summary["mode"] == "stills"

    still_0 = out_dir / "still_00_00.50s.png"
    still_1 = out_dir / "still_01_01.50s.png"
    assert still_0.is_file() and still_1.is_file()

    bytes_0 = still_0.read_bytes()
    bytes_1 = still_1.read_bytes()
    assert len(bytes_0) > 1024 and len(bytes_1) > 1024
    assert _parse_png_dimensions(bytes_0) == (1920, 1080)
    assert _parse_png_dimensions(bytes_1) == (1920, 1080)
    assert bytes_0 != bytes_1, "Stills at 0.5s and 1.5s should show distinct rendered motion frames"


def test_starter_html_chrome_cdp_zero_js_exceptions(tmp_path: Path) -> None:
    # Arrange
    if not find_chromium_browser():
        pytest.skip("No Chromium-based browser available for live CDP runtime test")

    comp_dir = tmp_path / "composition"
    comp_dir.mkdir(parents=True)
    for src in (STARTER_HTML_PATH, FX_JS_PATH, BACKGROUNDS_JS_PATH):
        shutil.copy2(src, comp_dir / src.name)

    server, port = render_frames._start_static_server(comp_dir)
    try:
        # Act: navigate & seek across Scene 1 and Scene 2 in real headless Chrome
        with ChromeSession(width=1280, height=720, device_scale_factor=1.0) as cdp:
            cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}/starter.html"})
            eval_js = """
            (async () => {
              if (document.readyState !== 'complete') {
                await new Promise(r => window.addEventListener('load', r, { once: true }));
              }
              const errors = [];
              window.addEventListener('error', (e) => errors.push(String(e.message || e)));
              window.addEventListener('unhandledrejection', (e) => errors.push(String(e.reason || e)));
              const seek05 = window.__DEMOCRAFT_SEEK__(0.5);
              const seek15 = window.__DEMOCRAFT_SEEK__(1.5);
              const seek35 = window.__DEMOCRAFT_SEEK__(3.5);
              const lfEll = window.DemoCraftFX.lampFocus({ boundsNorm: [0.3, 0.3, 0.2, 0.1], shape: 'ellipse', focusP: 0.7 });
              const lfCir = window.DemoCraftFX.lampFocus({ boundsNorm: [0.3, 0.3, 0.2, 0.1], shape: 'circle', mode: 'theater' });
              const lfRect = window.DemoCraftFX.lampFocus({ boundsNorm: [0.3, 0.3, 0.2, 0.1], shape: 'rounded-rect', mode: 'theater' });
              return {
                hasFx: typeof window.DemoCraftFX === 'object' && window.DemoCraftFX !== null,
                hasBg: typeof window.DemoCraftBg === 'object' && window.DemoCraftBg !== null,
                seekResults: [seek05, seek15, seek35],
                cardShadow: document.getElementById('card-1').style.boxShadow,
                vignetteBg: document.getElementById('vignette-overlay').style.background,
                lampKinds: [lfEll.kind, lfCir.kind, lfRect.kind],
                lampRectHasSvg: lfRect.svg.startsWith('<svg ') && lfRect.beamStyle !== null,
                errors,
              };
            })()
            """
            res = cdp.call(
                "Runtime.evaluate",
                {"expression": eval_js, "awaitPromise": True, "returnByValue": True},
            )
    finally:
        server.shutdown()
        server.server_close()

    # Assert
    assert "exceptionDetails" not in res, f"Uncaught JS exception in starter.html: {res}"
    payload = res["result"]["value"]
    assert payload["hasFx"] is True
    assert payload["hasBg"] is True
    assert payload["seekResults"] == [True, True, True]
    assert "rgba(" in payload["cardShadow"]
    assert "radial-gradient(" in payload["vignetteBg"]
    assert payload["lampKinds"] == ["css", "css", "svg"]
    assert payload["lampRectHasSvg"] is True
    assert payload["errors"] == []
