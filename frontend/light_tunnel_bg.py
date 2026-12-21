"""React Bits LightTunnel WebGL2 background integration for DermaAI."""

from typing import Any

import streamlit as st

DEFAULT_LIGHT_TUNNEL_CONFIG: dict[str, Any] = {
    "cableColor": "#B84C4C",
    "pulseColor": "#B84C4C",
    "tunnelColor": "#B84C4C",
    "tunnelOpacity": 0.12,
    "speed": 0.05,
    "flowDirection": "inward",
    "pulseSpeed": 1,
    "pulseLength": 0.28,
    "pulseBlend": 0.65,
    "pulseWidth": 0.8,
    "pulseDensity": 0.25,
    "cableCount": 28,
    "thickness": 0.65,
    "rimWidth": 0.2,
    "waviness": 0.25,
    "sway": 0.3,
    "bend": 0.25,
    "size": 1,
    "centerX": 0,
    "centerY": 0,
    "glow": 0.4,
    "fadeNear": 0.6,
    "fadeFar": 2,
    "brightness": 0.7,
    "colorVariance": True,
    "grain": False,
    "grainIntensity": 0.05,
    "opacity": 0.65,
    "mouseInteraction": False,
    "mouseStrength": 0.1,
    "clickSurge": False,
    "intro": True,
    "variation": 0,
    "lightMode": True,
    "dpr": 1.25,
}

_LIGHT_TUNNEL_PAGE_CSS = """<style>
[data-testid="stElementContainer"]:has(.derma-light-tunnel-bg-marker),
[data-testid="stElementContainer"]:has(.derma-light-tunnel-bg-marker) + [data-testid="stElementContainer"] {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
    pointer-events: none !important;
}
.stApp:has(.derma-light-tunnel-bg-marker) [data-testid="stAppViewContainer"] {
    position: relative !important;
    z-index: 1 !important;
    background: transparent !important;
    background-color: transparent !important;
}
.stApp:has(.derma-light-tunnel-bg-marker) [data-testid="stMain"] {
    position: relative !important;
    z-index: 1 !important;
    background: transparent !important;
    background-color: transparent !important;
}
.derma-light-tunnel-host {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    contain: strict;
    transform: translateZ(0);
}
.light-tunnel-container {
    position: relative;
    width: 100%;
    height: 100%;
    overflow: hidden;
    pointer-events: none;
}
.light-tunnel-canvas {
    position: absolute;
    inset: 0;
    display: block;
    width: 100%;
    height: 100%;
    pointer-events: none;
}
</style>"""

_LIGHT_TUNNEL_HTML = """<span class="derma-light-tunnel-mount-anchor" aria-hidden="true"></span>"""

_LIGHT_TUNNEL_JS = r"""
const INTRO_SECONDS = 1.8;
const FRAME_INTERVAL_MS = 1000 / 32;
const CONTAINER_ID = 'derma-light-tunnel-bg';
const GLOBAL_KEY = '__dermaLightTunnelBg';

const VERTEX = `#version 300 es
in vec2 aPosition;
void main() {
  gl_Position = vec4(aPosition, 0.0, 1.0);
}`;

const FRAGMENT = `#version 300 es
precision highp float;
uniform vec2 uResolution;
uniform vec2 uCenter;
uniform float uScale;
uniform float uRatio;
uniform float uTime;
uniform float uDrift;
uniform vec2 uSteer;
uniform float uBend;
uniform float uCount;
uniform float uSwing;
uniform float uWave;
uniform float uWidth;
uniform float uPulseWidth;
uniform float uHead;
uniform float uTail;
uniform float uChance;
uniform float uSpacing;
uniform float uPulseSpeed;
uniform float uFlow;
uniform float uHalo;
uniform float uGlow;
uniform float uBrightness;
uniform float uVariance;
uniform float uBody;
uniform float uFadeNear;
uniform float uFadeFar;
uniform vec3 uCable;
uniform vec3 uPulse;
uniform vec3 uTunnel;
uniform vec3 uSurge;
uniform float uReveal;
uniform float uGrain;
uniform float uSeed;
uniform float uLight;
uniform float uOpacity;
out vec4 outColor;

const float TAU = 6.2831853;

vec3 inkOf(vec3 color, float depthOfInk) {
  float luma = dot(color, vec3(0.2126, 0.7152, 0.0722));
  float peak = max(color.r, max(color.g, color.b));
  float chroma = (peak - min(color.r, min(color.g, color.b))) / max(peak, 0.001);
  return color * min(1.0, mix(depthOfInk, depthOfInk * 1.7, chroma) / max(luma, 0.001));
}

float hash(float n) {
  return fract(sin(n * 127.1 + uSeed * 311.7) * 43758.5453);
}

vec2 bendAt(float depth) {
  float reach = 1.0 - exp(-max(depth, 0.0) * 0.55);
  vec2 wobble = vec2(sin(uDrift * 0.37 + depth * 0.31), cos(uDrift * 0.29 + depth * 0.23)) * uBend;
  return (wobble + uSteer) * reach;
}

void main() {
  vec2 p = (gl_FragCoord.xy - 0.5 * uResolution - uCenter) / uScale;
  float depth = -log(max(length(p), 1e-5));
  vec2 q = p;
  for (int i = 0; i < 3; i++) {
    q = p - bendAt(depth);
    depth = -log(max(length(q), 1e-5));
  }
  float r = length(q);
  float rr = r * 0.25;
  float fade = smoothstep(0.0, uFadeNear, rr) * smoothstep(uFadeFar, uFadeFar * 0.55, rr);
  fade *= smoothstep(uReveal - 0.6, uReveal, depth);
  if (fade <= 0.001) {
    outColor = vec4(0.0);
    return;
  }

  float px = r * uScale;
  float turn = atan(q.y, q.x) / TAU;
  float s = turn - uSwing - uWave * sin(depth * 1.2 + uDrift * 0.5);
  float cell = floor(s * uCount);
  float spacing = TAU * px / uCount;
  float near = smoothstep(0.55, 1.25, r);
  float width = uWidth * (1.0 + near * 1.2);
  float soft = uRatio * (0.55 + near * 0.9);
  float tight = uRatio * uHalo * (1.0 + near);
  float wide = tight * 4.5;

  float lines = 0.0;
  float body = 0.0;
  vec3 glow = vec3(0.0);
  float strokes = 0.0;
  for (int k = -2; k <= 2; k++) {
    float i = cell + float(k);
    float id = mod(i, uCount);
    float h1 = hash(id);
    float h2 = hash(id + 17.0);
    float h3 = hash(id + 41.0);
    float h4 = hash(id + 73.0);
    float center = (i + 0.5 + (h1 - 0.5) * 0.55) / uCount;
    center += 0.12 * sin(depth * (0.8 + h2 * 0.9) + uDrift * (0.4 + h3 * 0.5) + h4 * TAU) / uCount;
    float d = abs(s - center) * TAU * px;
    float shade = 1.0 + uVariance * (h3 - 0.5) * 0.9;
    float reach = smoothstep(spacing * 2.4, spacing * 1.4, d);

    lines += smoothstep(width + soft, width - soft, d) * shade;
    body += exp(-d / max(spacing * 0.22, 0.001)) * shade * reach;

    float x = depth * uSpacing + uTime * uPulseSpeed * (0.55 + h2 * 0.6) * uFlow + h4 * 7.0;
    float lit = step(hash(id * 3.7 + floor(x) * 13.1), uChance);
    float ring = uSurge.y > 0.001 ? uSurge.y * exp(-pow((depth - uSurge.x) / uSurge.z, 2.0)) : 0.0;
    if (lit > 0.5 || ring > 0.001) {
      float lead = (fract(x) - 0.5) / uSpacing * uFlow;
      float limit = 0.5 / uSpacing;
      float head = exp(-pow(max(-lead, 0.0) / uHead, 2.0)) * smoothstep(-limit, -limit * 0.8, lead);
      float tail = exp(-max(lead, 0.0) / uTail) * smoothstep(limit, limit * 0.55, lead);
      float pulse = max((lead < 0.0 ? head : tail) * lit, ring);
      if (pulse > 0.001) {
        float hot = pulse * (lead < 0.0 ? 1.0 : exp(-max(lead, 0.0) / (uTail * 0.35)));
        float core = uPulseWidth * width + 0.35 * uRatio;
        float stroke = smoothstep(core + soft, core - soft, d);
        float bloom = (exp(-d / tight) * 0.7 + exp(-d / wide) * 0.18) * uGlow * reach;
        vec3 tint = mix(uPulse, vec3(1.0), hot * 0.55 * (1.0 - uLight));
        glow += tint * pulse * (stroke * 1.5 + bloom) * shade;
        strokes += pulse * stroke * shade;
      }
    }
  }

  float lod = smoothstep(4.0, 1.2, spacing);
  float average = min(2.0 * uWidth / max(spacing, 0.001), 1.0);
  lines = mix(lines, average, lod);
  glow = mix(glow, uPulse * average * 0.6 * uChance, lod);
  strokes = mix(strokes, average * 0.6 * uChance, lod);
  body = mix(body, 1.0, lod) * uBody;

  float grain = 1.0;
  if (uGrain > 0.0) {
    grain += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)) + uTime * 7.0) * 43758.5453) - 0.5) * uGrain * 4.0;
  }

  if (uLight > 0.5) {
    float hairline = clamp(lines * 0.26 + body * 0.2, 0.0, 1.0);
    float stroke = clamp(strokes * 1.6, 0.0, 1.0);
    float haze = clamp(length(glow) * 0.12, 0.0, 0.25);
    float ink = clamp(hairline + stroke + haze, 0.0, 1.0) * fade * uOpacity * grain;
    vec3 tone = mix(inkOf(uCable, 0.3), inkOf(uPulse, 0.16), clamp(stroke + haze * 2.0, 0.0, 1.0));
    tone = mix(tone, inkOf(uTunnel, 0.3), clamp(body * uBody, 0.0, 1.0) * 0.5);
    outColor = vec4(tone * ink, ink);
    return;
  }

  vec3 light = (uCable * lines * 0.12 + uTunnel * body * 0.35 + glow) * uBrightness * fade * grain;
  vec3 mapped = (1.0 - exp(-light * 1.4)) * uOpacity;
  outColor = vec4(mapped, max(mapped.r, max(mapped.g, mapped.b)));
}`;

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

const compile = (gl, type, source) => {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (gl.getShaderParameter(shader, gl.COMPILE_STATUS)) return shader;
  gl.deleteShader(shader);
  return null;
};

const link = gl => {
  const vertex = compile(gl, gl.VERTEX_SHADER, VERTEX);
  const fragment = compile(gl, gl.FRAGMENT_SHADER, FRAGMENT);
  const program = gl.createProgram();
  if (!vertex || !fragment || !program) return null;
  gl.attachShader(program, vertex);
  gl.attachShader(program, fragment);
  gl.bindAttribLocation(program, 0, 'aPosition');
  gl.linkProgram(program);
  gl.deleteShader(vertex);
  gl.deleteShader(fragment);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    return null;
  }
  const uniforms = {};
  const count = gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < count; i++) {
    const info = gl.getActiveUniform(program, i);
    if (info) uniforms[info.name] = gl.getUniformLocation(program, info.name);
  }
  return { program, uniforms };
};

const normalizeSettings = data => {
  const s = data || {};
  return {
    cableColor: s.cableColor || '#B84C4C',
    pulseColor: s.pulseColor || '#B84C4C',
    tunnelColor: s.tunnelColor || '#B84C4C',
    tunnelOpacity: clamp(s.tunnelOpacity ?? 0.12, 0, 1),
    speed: Math.max(0, s.speed ?? 0.05),
    flow: s.flowDirection === 'outward' ? 1 : -1,
    pulseSpeed: Math.max(0, s.pulseSpeed ?? 1),
    pulseLength: clamp(s.pulseLength ?? 0.28, 0.02, 1),
    pulseBlend: clamp(s.pulseBlend ?? 0.65, 0, 1),
    pulseWidth: clamp(s.pulseWidth ?? 0.8, 0.1, 3),
    pulseDensity: clamp(s.pulseDensity ?? 0.25, 0, 1),
    cableCount: clamp(Math.round(s.cableCount ?? 28), 4, 200),
    thickness: clamp(s.thickness ?? 0.65, 0.05, 2),
    rimWidth: clamp(s.rimWidth ?? 0.2, 0, 1),
    waviness: Math.max(0, s.waviness ?? 0.25),
    sway: Math.max(0, s.sway ?? 0.3),
    bend: Math.max(0, s.bend ?? 0.25),
    size: Math.max(0.05, s.size ?? 1),
    centerX: s.centerX ?? 0,
    centerY: s.centerY ?? 0,
    glow: Math.max(0, s.glow ?? 0.4),
    fadeNear: Math.max(0.001, s.fadeNear ?? 0.6),
    fadeFar: Math.max(0.01, s.fadeFar ?? 2),
    brightness: Math.max(0, s.brightness ?? 0.7),
    colorVariance: s.colorVariance !== undefined ? !!s.colorVariance : true,
    grain: !!s.grain,
    grainIntensity: Math.max(0, s.grainIntensity ?? 0.05),
    opacity: clamp(s.opacity ?? 0.65, 0, 1),
    mouseInteraction: !!s.mouseInteraction,
    mouseStrength: Math.max(0, s.mouseStrength ?? 0.1),
    clickSurge: !!s.clickSurge,
    intro: s.intro !== undefined ? !!s.intro : true,
    variation: s.variation ?? 0,
    lightMode: s.lightMode !== undefined ? !!s.lightMode : true,
    dpr: s.dpr ?? 1.25,
  };
};

export default function(component) {
  const { data } = component;
  const settings = normalizeSettings(data);

  const existing = window[GLOBAL_KEY];
  if (existing && existing.host && existing.host.isConnected) {
    existing.updateSettings(settings);
    return () => {
      if (window[GLOBAL_KEY] === existing) existing.destroy();
    };
  }
  if (existing && typeof existing.destroy === 'function') {
    existing.destroy();
  }

  const stale = document.getElementById(CONTAINER_ID);
  if (stale && stale.parentNode) stale.parentNode.removeChild(stale);

  const host = document.createElement('div');
  host.id = CONTAINER_ID;
  host.className = 'derma-light-tunnel-host';
  host.setAttribute('aria-hidden', 'true');

  const container = document.createElement('div');
  container.className = 'light-tunnel-container';

  const canvas = document.createElement('canvas');
  canvas.className = 'light-tunnel-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  container.appendChild(canvas);
  host.appendChild(container);

  const mountTarget = document.querySelector('.stApp') || document.body;
  if (!mountTarget) return undefined;
  mountTarget.insertBefore(host, mountTarget.firstChild);

  const gl = canvas.getContext('webgl2', {
    alpha: true,
    premultipliedAlpha: true,
    antialias: false,
    depth: false,
    stencil: false,
  });
  if (!gl) {
    if (host.parentNode) host.parentNode.removeChild(host);
    return undefined;
  }

  const program = link(gl);
  if (!program) {
    if (host.parentNode) host.parentNode.removeChild(host);
    return undefined;
  }
  const u = program.uniforms;

  const buffer = gl.createBuffer();
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

  const probe = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const cache = new Map();
  const parse = (value, fallback) => {
    if (!value) return fallback;
    const key = String(value);
    if (cache.has(key)) return cache.get(key);
    let rgb = fallback;
    if (probe) {
      probe.clearRect(0, 0, 1, 1);
      probe.fillStyle = '#000000';
      probe.fillStyle = key;
      probe.fillRect(0, 0, 1, 1);
      const [r, g, b] = probe.getImageData(0, 0, 1, 1).data;
      rgb = [r / 255, g / 255, b / 255];
    }
    cache.set(key, rgb);
    return rgb;
  };

  let currentSettings = settings;
  const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  const pointer = { x: 0, y: 0, inside: false };
  const steer = { x: 0, y: 0 };
  const surge = { age: 10 };
  let time = 0;
  let drift = 0;
  let reveal = currentSettings.intro && !reduce ? 0 : 1;
  let raf = 0;
  let resizeRaf = 0;
  let last = 0;
  let lastDraw = 0;
  let visible = true;
  let alive = true;
  let staticDirty = true;
  let pointerBound = false;
  let lastDpr = currentSettings.dpr;

  const syncStaticUniforms = () => {
    const s = currentSettings;
    const width = canvas.width;
    const height = canvas.height;
    const ratio = width / Math.max(1, container.clientWidth);
    const minSide = Math.min(width, height);
    const length = s.pulseLength * 1.2;

    gl.viewport(0, 0, width, height);
    gl.useProgram(program.program);
    gl.uniform2f(u.uResolution, width, height);
    gl.uniform2f(u.uCenter, s.centerX * minSide, s.centerY * minSide);
    gl.uniform1f(u.uScale, minSide * 0.5 * s.size);
    gl.uniform1f(u.uRatio, ratio);
    gl.uniform1f(u.uBend, s.bend * 0.45);
    gl.uniform1f(u.uCount, s.cableCount);
    gl.uniform1f(u.uWave, s.waviness * 0.15);
    gl.uniform1f(u.uWidth, (0.25 + s.thickness * 1.5) * ratio);
    gl.uniform1f(u.uPulseWidth, 0.6 + s.pulseWidth * 0.9);
    gl.uniform1f(u.uHead, length * (0.08 + s.pulseBlend * 0.22));
    gl.uniform1f(u.uTail, length * (0.5 + s.pulseBlend * 0.7));
    gl.uniform1f(u.uChance, s.pulseDensity);
    gl.uniform1f(u.uSpacing, 0.4);
    gl.uniform1f(u.uPulseSpeed, s.pulseSpeed * 4);
    gl.uniform1f(u.uFlow, s.flow);
    gl.uniform1f(u.uHalo, 1.2 + s.rimWidth * 8);
    gl.uniform1f(u.uGlow, s.glow);
    gl.uniform1f(u.uBrightness, s.brightness);
    gl.uniform1f(u.uVariance, s.colorVariance ? 1 : 0);
    gl.uniform1f(u.uBody, s.tunnelOpacity);
    gl.uniform1f(u.uFadeNear, s.fadeNear);
    gl.uniform1f(u.uFadeFar, s.fadeFar);
    gl.uniform3fv(u.uCable, parse(s.cableColor, [1, 1, 1]));
    gl.uniform3fv(u.uPulse, parse(s.pulseColor, [1, 1, 1]));
    gl.uniform3fv(u.uTunnel, parse(s.tunnelColor, [1, 1, 1]));
    gl.uniform1f(u.uGrain, s.grain ? s.grainIntensity : 0);
    gl.uniform1f(u.uSeed, s.variation);
    gl.uniform1f(u.uLight, s.lightMode ? 1 : 0);
    gl.uniform1f(u.uOpacity, s.opacity);
    staticDirty = false;
  };

  const render = () => {
    const s = currentSettings;
    if (staticDirty) syncStaticUniforms();
    const flow = s.flow;
    const span = 3.4;
    const travel = surge.age * 2.6;
    const surgeDepth = flow > 0 ? span - travel : -0.6 + travel;
    const surgeLevel = surge.age < 2.4 ? Math.min(1, surge.age / 0.12) * Math.exp(-surge.age * 1.1) : 0;
    const eased = reveal * reveal * (3 - 2 * reveal);

    gl.useProgram(program.program);
    gl.bindVertexArray(vao);
    gl.uniform1f(u.uTime, time);
    gl.uniform1f(u.uDrift, drift);
    gl.uniform2f(u.uSteer, steer.x, steer.y);
    gl.uniform1f(u.uSwing, (Math.sin(drift * 0.9) * s.sway * 0.5) / (Math.PI * 2));
    gl.uniform3f(u.uSurge, surgeDepth, surgeLevel, 0.22);
    gl.uniform1f(u.uReveal, 1.7 - eased * 3.6);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };

  const frame = now => {
    raf = 0;
    if (!alive || !visible || document.hidden) return;
    if (lastDraw && now - lastDraw < FRAME_INTERVAL_MS) {
      raf = requestAnimationFrame(frame);
      return;
    }
    const s = currentSettings;
    const dt = last ? clamp((now - last) / 1000, 0.0005, 0.06) : 1 / 32;
    last = now;
    lastDraw = now;
    const motion = reduce ? 0 : 1;
    time += dt * s.speed * motion;
    drift += dt * (s.speed + 0.2) * motion;
    surge.age += dt;
    if (s.intro && !reduce && reveal < 1) reveal = Math.min(1, reveal + dt / INTRO_SECONDS);
    else if (!s.intro || reduce) reveal = 1;

    const engaged = s.mouseInteraction && pointer.inside && !reduce;
    const reach = s.mouseStrength * 2.5;
    const target = engaged ? [pointer.x * reach, pointer.y * reach] : [0, 0];
    const follow = 1 - Math.exp(-dt / 0.6);
    steer.x += (target[0] - steer.x) * follow;
    steer.y += (target[1] - steer.y) * follow;

    render();
    const settled = Math.abs(target[0] - steer.x) < 0.0005 && Math.abs(target[1] - steer.y) < 0.0005;
    const busy = motion > 0 || !settled || reveal < 1 || surge.age < 2.4;
    if (busy) raf = requestAnimationFrame(frame);
    else last = 0;
  };

  const wake = () => {
    if (!alive) return;
    if (!raf && visible && !document.hidden) raf = requestAnimationFrame(frame);
  };

  const applyResize = () => {
    if (!alive) return;
    const s = currentSettings;
    const width = Math.max(1, container.clientWidth);
    const height = Math.max(1, container.clientHeight);
    const maxDpr = width < 768 ? Math.min(s.dpr || 1.25, 1) : (s.dpr || 1.25);
    const ratio = Math.min(window.devicePixelRatio || 1, maxDpr, 1.25);
    const nextW = Math.max(1, Math.round(width * ratio));
    const nextH = Math.max(1, Math.round(height * ratio));
    if (canvas.width !== nextW || canvas.height !== nextH) {
      canvas.width = nextW;
      canvas.height = nextH;
      staticDirty = true;
      render();
    } else if (staticDirty) {
      render();
    }
    wake();
  };

  const scheduleResize = () => {
    if (!alive || resizeRaf) return;
    resizeRaf = requestAnimationFrame(() => {
      resizeRaf = 0;
      applyResize();
    });
  };

  const locate = event => {
    const rect = container.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    pointer.inside = x >= 0 && y >= 0 && x <= rect.width && y <= rect.height;
    const scale = Math.min(rect.width, rect.height) * 0.5;
    pointer.x = (x - rect.width / 2) / Math.max(1, scale);
    pointer.y = (rect.height / 2 - y) / Math.max(1, scale);
  };

  const onPointerMove = event => {
    if (!currentSettings.mouseInteraction) return;
    locate(event);
    wake();
  };

  const onPointerDown = event => {
    if (!currentSettings.clickSurge || reduce) return;
    locate(event);
    if (!pointer.inside) return;
    surge.age = 0;
    wake();
  };

  const onPointerUp = event => {
    if (event.pointerType !== 'mouse') pointer.inside = false;
  };

  const onPointerLeave = () => {
    pointer.inside = false;
  };

  const syncPointerListeners = () => {
    const needPointer = !!(currentSettings.mouseInteraction || currentSettings.clickSurge);
    if (needPointer && !pointerBound) {
      window.addEventListener('pointermove', onPointerMove, { passive: true });
      window.addEventListener('pointerdown', onPointerDown, { passive: true });
      window.addEventListener('pointerup', onPointerUp, { passive: true });
      window.addEventListener('pointercancel', onPointerUp, { passive: true });
      document.documentElement.addEventListener('pointerleave', onPointerLeave);
      pointerBound = true;
    } else if (!needPointer && pointerBound) {
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('pointerup', onPointerUp);
      window.removeEventListener('pointercancel', onPointerUp);
      document.documentElement.removeEventListener('pointerleave', onPointerLeave);
      pointerBound = false;
    }
  };

  const onVisibility = () => {
    if (document.hidden) {
      cancelAnimationFrame(raf);
      raf = 0;
      last = 0;
      lastDraw = 0;
      return;
    }
    last = 0;
    lastDraw = 0;
    wake();
  };

  const onContextLost = event => {
    event.preventDefault();
    cancelAnimationFrame(raf);
    raf = 0;
  };

  const resizeObserver = new ResizeObserver(scheduleResize);
  resizeObserver.observe(container);
  const intersection = new IntersectionObserver(entries => {
    visible = entries.some(entry => {
      const r = entry.boundingClientRect;
      return entry.isIntersecting || (r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < window.innerHeight);
    });
    if (!visible) {
      cancelAnimationFrame(raf);
      raf = 0;
      last = 0;
      lastDraw = 0;
      return;
    }
    last = 0;
    lastDraw = 0;
    wake();
  });
  intersection.observe(container);
  canvas.addEventListener('webglcontextlost', onContextLost);
  document.addEventListener('visibilitychange', onVisibility);
  syncPointerListeners();
  applyResize();

  const controller = {
    host,
    updateSettings: next => {
      currentSettings = next;
      staticDirty = true;
      syncPointerListeners();
      if (next.dpr !== lastDpr) {
        lastDpr = next.dpr;
        applyResize();
        return;
      }
      if (!raf && visible && !document.hidden) render();
      wake();
    },
    destroy: () => {
      if (!alive) return;
      alive = false;
      cancelAnimationFrame(raf);
      cancelAnimationFrame(resizeRaf);
      raf = 0;
      resizeRaf = 0;
      resizeObserver.disconnect();
      intersection.disconnect();
      canvas.removeEventListener('webglcontextlost', onContextLost);
      if (pointerBound) {
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('pointerdown', onPointerDown);
        window.removeEventListener('pointerup', onPointerUp);
        window.removeEventListener('pointercancel', onPointerUp);
        document.documentElement.removeEventListener('pointerleave', onPointerLeave);
        pointerBound = false;
      }
      document.removeEventListener('visibilitychange', onVisibility);
      gl.deleteProgram(program.program);
      gl.deleteBuffer(buffer);
      gl.deleteVertexArray(vao);
      if (host.parentNode) host.parentNode.removeChild(host);
      if (!canvas.isConnected) gl.getExtension('WEBGL_lose_context')?.loseContext();
      if (window[GLOBAL_KEY] === controller) delete window[GLOBAL_KEY];
    },
  };

  window[GLOBAL_KEY] = controller;

  return () => {
    if (window[GLOBAL_KEY] === controller) controller.destroy();
  };
}
"""

_LIGHT_TUNNEL_COMPONENT = st.components.v2.component(
    "dermaai_light_tunnel_bg",
    html=_LIGHT_TUNNEL_HTML,
    js=_LIGHT_TUNNEL_JS,
    isolate_styles=True,
)


def render_light_tunnel_background(**overrides: Any) -> None:
    """Mount the React Bits LightTunnel WebGL2 background behind non-landing pages."""
    config = {**DEFAULT_LIGHT_TUNNEL_CONFIG, **overrides}
    st.markdown(_LIGHT_TUNNEL_PAGE_CSS, unsafe_allow_html=True)
    st.html('<span class="derma-light-tunnel-bg-marker" style="display:none;"></span>')
    _LIGHT_TUNNEL_COMPONENT(
        data=config,
        key="derma_light_tunnel_bg",
        width="content",
        height="content",
    )
