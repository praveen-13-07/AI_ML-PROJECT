"""React Bits CircularGallery (WebGL2) adapted as a Streamlit v2 component for DermaAI."""

from typing import Any

import streamlit as st

DEFAULT_CIRCULAR_GALLERY_CONFIG: dict[str, Any] = {
    "bend": 2.2,
    "textColor": "#150604",
    "borderRadius": 0.06,
    "font": '500 28px "Newsreader", "Cormorant Garamond", Georgia, serif',
    "fontUrl": "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600&display=swap",
    "scrollSpeed": 2.0,
    "scrollEase": 0.06,
    "itemSize": 0.96,
    "itemAspect": 0.84,
    "gap": 0.28,
    "wave": 0.75,
    "fadeEdges": 0.10,
    "shadow": 0.16,
    "grayscale": False,
    "showTitles": True,
    "snap": True,
    "autoScroll": 0,
    "openOnClick": True,
    "intro": True,
}

_CIRCULAR_GALLERY_HTML = """<div class="derma-cg-shell">
  <div class="circular-gallery" role="region" aria-roledescription="carousel" aria-label="Curated skincare formulations gallery">
    <canvas class="circular-gallery-canvas" aria-hidden="true"></canvas>
    <div class="circular-gallery-labels" aria-hidden="true"></div>
    <div class="circular-gallery-caption" aria-hidden="true">
      <div class="circular-gallery-caption-meta"></div>
      <p class="circular-gallery-caption-text"></p>
      <div class="circular-gallery-caption-tags"></div>
    </div>
    <button type="button" class="circular-gallery-close" data-gallery-close="" tabindex="-1" aria-label="Close">
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
        <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
      </svg>
    </button>
    <ul class="circular-gallery-hidden" data-gallery-list=""></ul>
    <div class="circular-gallery-hidden" data-gallery-live="" aria-live="polite"></div>
  </div>
  <div class="derma-cg-hint" aria-hidden="true">
    <span class="derma-cg-hint-pill">Drag or scroll to explore</span>
    <span class="derma-cg-hint-sep">&middot;</span>
    <span>Click any formula to inspect details</span>
  </div>
</div>"""

_CIRCULAR_GALLERY_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.derma-cg-shell {
  position: relative;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
}

/* React Bits CircularGallery CSS */
.circular-gallery {
  position: relative;
  width: 100%;
  height: clamp(380px, 36vw, 460px);
  overflow: hidden;
  touch-action: pan-y;
  user-select: none;
  -webkit-user-select: none;
  cursor: grab;
}

.circular-gallery[data-pointer] {
  cursor: pointer;
}

.circular-gallery[data-dragging] {
  cursor: grabbing;
}

.circular-gallery-canvas {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
}

.circular-gallery-labels {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.circular-gallery-label {
  position: absolute;
  top: 0;
  left: 0;
  line-height: 1.2;
  white-space: nowrap;
  letter-spacing: -0.015em;
  will-change: transform, opacity;
}

.circular-gallery-caption {
  position: absolute;
  top: 0;
  left: 50%;
  width: min(92%, 34rem);
  text-align: center;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.16s ease;
}

.circular-gallery-caption-meta {
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #B84C4C;
  margin-bottom: 0.28rem;
}

.circular-gallery-caption-text {
  margin: 0;
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 0.86rem;
  line-height: 1.5;
  color: #564840;
}

.circular-gallery-caption-tags {
  margin-top: 0.45rem;
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.circular-gallery-tag {
  display: inline-block;
  padding: 0.16rem 0.6rem;
  border-radius: 999px;
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 0.7rem;
  font-weight: 600;
  color: #662517;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid #E5D9C8;
}

.circular-gallery-close {
  position: absolute;
  top: 12px;
  right: 12px;
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  padding: 0;
  border: 1px solid #E5D9C8;
  border-radius: 50%;
  background: rgba(250, 247, 242, 0.92);
  color: #150604;
  cursor: pointer;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease, background-color 0.2s ease;
  box-shadow: 0 4px 14px rgba(102, 37, 23, 0.08);
}

.circular-gallery-close[data-visible] {
  opacity: 0.9;
  pointer-events: auto;
}

.circular-gallery-close:hover {
  opacity: 1;
  background: #FFFFFF;
}

.circular-gallery-close:focus-visible {
  outline: 2px solid currentColor;
  outline-offset: 2px;
}

.circular-gallery-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.derma-cg-hint {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-top: 0.65rem;
  padding: 0.62rem 1.45rem;
  min-height: 42px;
  max-width: min(100%, 38rem);
  box-sizing: border-box;
  border-radius: 999px;
  font-size: 0.86rem;
  line-height: 1.4;
  font-weight: 500;
  letter-spacing: 0.015em;
  color: #49332E;
  background: #F2E8E0;
  border: 1px solid rgba(182, 92, 89, 0.28);
  box-shadow: 0 4px 14px rgba(73, 51, 46, 0.06);
}

.derma-cg-hint-pill {
  font-weight: 600;
  color: #B65C59;
}

.derma-cg-hint-sep {
  color: #B65C59;
  opacity: 0.55;
}

.derma-cg-fallback {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 1rem;
  width: 100%;
  padding: 0.5rem 0;
}

.derma-cg-fallback-card {
  background: #FFFFFF;
  border: 1px solid #E5D9C8;
  border-radius: 18px;
  overflow: hidden;
  text-align: left;
}

.derma-cg-fallback-card img {
  width: 100%;
  height: 210px;
  object-fit: cover;
  display: block;
}

.derma-cg-fallback-body {
  padding: 0.85rem 1rem 1rem 1rem;
}

.derma-cg-fallback-title {
  margin: 0 0 0.2rem 0;
  font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif;
  font-size: 1.15rem;
  font-weight: 500;
  color: #150604;
}

.derma-cg-fallback-desc {
  margin: 0;
  font-size: 0.8rem;
  line-height: 1.45;
  color: #564840;
}

@media (max-width: 720px) {
  .circular-gallery {
    height: clamp(360px, 86vw, 430px);
  }
  .circular-gallery-caption-text {
    font-size: 0.8rem;
  }
}
"""

_CIRCULAR_GALLERY_JS = r"""
const DEFAULT_FONT = 'bold 30px Figtree';
const DEFAULT_FONT_URL = 'https://fonts.googleapis.com/css2?family=Figtree:wght@400;700&display=swap';
const SEGMENTS_X = 32;
const SEGMENTS_Y = 24;
const INTRO_SECONDS = 1.4;
const WORLD_HEIGHT = 16.57;
const CLASSES = {
  label: 'circular-gallery-label',
};
const STEPS = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };

const VERTEX = `#version 300 es
in vec2 aPosition;
uniform vec2 uResolution;
uniform vec2 uCenter;
uniform vec2 uSize;
uniform float uAngle;
uniform float uPad;
uniform float uWave;
uniform float uWaveTime;
uniform float uFocal;
out vec2 vLocal;
void main() {
  vec2 local = aPosition * (uSize + 2.0 * uPad);
  vec2 unit = local / max(uSize, vec2(1.0));
  float z = uWave * (sin(unit.x * 4.0 + uWaveTime) + cos(unit.y * 2.0 + uWaveTime)) * 0.5;
  float depth = uFocal / max(uFocal - z, 1.0);
  float c = cos(uAngle);
  float s = sin(uAngle);
  vec2 turned = vec2(c * local.x - s * local.y, s * local.x + c * local.y);
  vLocal = local;
  gl_Position = vec4((uCenter + turned * depth) / (uResolution * 0.5), 0.0, 1.0);
}`;

const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D uTexture;
uniform vec2 uResolution;
uniform vec2 uSize;
uniform float uRadius;
uniform float uImageAspect;
uniform float uReady;
uniform vec3 uPlaceholder;
uniform float uGray;
uniform float uDim;
uniform float uAlpha;
uniform float uRing;
uniform vec3 uRingColor;
uniform float uRingWidth;
uniform float uRingGap;
uniform float uFade;
uniform float uShadow;
uniform float uBlur;
uniform vec2 uShadowOffset;
in vec2 vLocal;
out vec4 outColor;

float roundBox(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float smoother(float x) {
  x = clamp(x, 0.0, 1.0);
  return x * x * x * (x * (x * 6.0 - 15.0) + 10.0);
}

float edgeFade() {
  if (uFade <= 0.0) return 1.0;
  float u = gl_FragCoord.x / uResolution.x;
  return smoother(u / uFade) * smoother((1.0 - u) / uFade);
}

void main() {
  vec2 extent = uSize * 0.5;
  if (uShadow > 0.0) {
    float d = roundBox(vLocal - uShadowOffset, extent, uRadius);
    float a = uShadow * (1.0 - smoothstep(-uBlur, uBlur, d)) * uAlpha * edgeFade();
    outColor = vec4(0.0, 0.0, 0.0, a);
    return;
  }
  float d = roundBox(vLocal, extent, uRadius);
  float pixel = max(length(vec2(dFdx(d), dFdy(d))), 1e-4);
  float cover = clamp(0.5 - d / pixel, 0.0, 1.0);
  vec2 uv = vLocal / uSize + 0.5;
  float aspect = uSize.x / uSize.y;
  vec2 crop = aspect > uImageAspect ? vec2(1.0, uImageAspect / aspect) : vec2(aspect / uImageAspect, 1.0);
  vec3 image = texture(uTexture, (uv - 0.5) * crop + 0.5).rgb;
  vec3 color = mix(uPlaceholder, image, uReady);
  float luma = dot(color, vec3(0.2126, 0.7152, 0.0722));
  color = mix(color, vec3(luma), uGray) * (1.0 - uDim);
  float body = cover * mix(0.08, 1.0, uReady);
  float band = abs(d - uRingGap - uRingWidth * 0.5) - uRingWidth * 0.5;
  float ring = clamp(0.5 - band / pixel, 0.0, 1.0) * uRing;
  vec4 card = vec4(color * body, body);
  vec4 outline = vec4(uRingColor * ring, ring);
  outColor = (card + outline * (1.0 - card.a)) * uAlpha * edgeFade();
}`;

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const mix = (a, b, t) => a + (b - a) * t;
const ease = value => value * value * (3 - 2 * value);
const wrap = (value, length) => ((value % length) + length) % length;

function deriveFontFamilyFromUrl(url) {
  const fileName = (url.split('/').pop() || 'custom-font').split('?')[0];
  const base = fileName.replace(/\.(woff2?|ttf|otf|eot)$/i, '');
  return base.replace(/[^a-zA-Z0-9-_ ]/g, '').trim() || 'CircularGalleryFont';
}

async function loadFontFromStylesheet(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Failed to fetch font stylesheet (${response.status})`);
  const cssText = await response.text();
  const faceBlocks = cssText.match(/@font-face\s*{[^}]*}/g) || [];
  let family = null;
  const fontFaces = [];
  for (const block of faceBlocks) {
    const familyMatch = block.match(/font-family:\s*['"]?([^;'"]+)['"]?/);
    const urlMatch = block.match(/url\(\s*['"]?([^'")]+)['"]?\s*\)/);
    if (!familyMatch || !urlMatch) continue;
    family = familyMatch[1].trim();
    const descriptors = {};
    const weightMatch = block.match(/font-weight:\s*([^;]+);/);
    const styleMatch = block.match(/font-style:\s*([^;]+);/);
    const rangeMatch = block.match(/unicode-range:\s*([^;]+);/);
    if (weightMatch) descriptors.weight = weightMatch[1].trim();
    if (styleMatch) descriptors.style = styleMatch[1].trim();
    if (rangeMatch) descriptors.unicodeRange = rangeMatch[1].trim();
    fontFaces.push(new FontFace(family, `url(${urlMatch[1]})`, descriptors));
  }
  if (!family) throw new Error('No @font-face rule found in the stylesheet');
  await Promise.allSettled(
    fontFaces.map(async face => {
      await face.load();
      document.fonts.add(face);
    })
  );
  return family;
}

async function loadFontFromFile(url) {
  const family = deriveFontFamilyFromUrl(url);
  const fontFace = new FontFace(family, `url(${url})`);
  await fontFace.load();
  document.fonts.add(fontFace);
  return family;
}

async function resolveFont(font, fontUrl) {
  const url = fontUrl || (font === DEFAULT_FONT ? DEFAULT_FONT_URL : null);
  if (!url) return font;
  try {
    const isStylesheet = url.includes('fonts.googleapis.com') || /\.css(\?.*)?$/i.test(url);
    const family = isStylesheet ? await loadFontFromStylesheet(url) : await loadFontFromFile(url);
    const sizeMatch = font.match(/^\s*(.*?\d+px)/);
    return `${sizeMatch ? sizeMatch[1].trim() : '500 28px'} "${family}", "Cormorant Garamond", Georgia, serif`;
  } catch {
    return font;
  }
}

const fontScale = font => {
  const match = String(font).match(/(\d+(?:\.\d+)?)px/);
  return match ? parseFloat(match[1]) / 30 : 1;
};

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

const renderFallback = (container, items) => {
  container.style.height = 'auto';
  container.style.overflow = 'visible';
  container.style.cursor = 'default';
  container.replaceChildren();
  const grid = document.createElement('div');
  grid.className = 'derma-cg-fallback';
  items.forEach(item => {
    const card = document.createElement('div');
    card.className = 'derma-cg-fallback-card';
    const img = document.createElement('img');
    img.src = item.image || '';
    img.alt = item.alt || item.text || 'Skincare product';
    const body = document.createElement('div');
    body.className = 'derma-cg-fallback-body';
    const title = document.createElement('h3');
    title.className = 'derma-cg-fallback-title';
    title.textContent = item.text || '';
    const desc = document.createElement('p');
    desc.className = 'derma-cg-fallback-desc';
    desc.textContent = item.description || '';
    body.append(title, desc);
    card.append(img, body);
    grid.appendChild(card);
  });
  container.appendChild(grid);
};

const engineStore = new WeakMap();

export default function(component) {
  const { data, parentElement } = component;
  const container = parentElement.querySelector('.circular-gallery');
  const canvas = parentElement.querySelector('.circular-gallery-canvas');
  const labelLayer = parentElement.querySelector('.circular-gallery-labels');
  const caption = parentElement.querySelector('.circular-gallery-caption');
  const captionMeta = parentElement.querySelector('.circular-gallery-caption-meta');
  const captionText = parentElement.querySelector('.circular-gallery-caption-text');
  const captionTags = parentElement.querySelector('.circular-gallery-caption-tags');
  const closeBtn = parentElement.querySelector('[data-gallery-close]');
  const listEl = parentElement.querySelector('[data-gallery-list]');
  const liveEl = parentElement.querySelector('[data-gallery-live]');
  if (!container || !canvas || !labelLayer || !caption || !closeBtn || !listEl || !data) return;

  const list = Array.isArray(data.items) && data.items.length ? data.items : [];
  const cfg = data.config || {};
  const nextSettings = {
    items: list,
    bend: cfg.bend ?? 2.2,
    textColor: cfg.textColor || '#150604',
    borderRadius: clamp(cfg.borderRadius ?? 0.06, 0, 0.5),
    font: cfg.font || DEFAULT_FONT,
    fontUrl: cfg.fontUrl,
    scrollSpeed: Math.max(0, cfg.scrollSpeed ?? 2),
    scrollEase: clamp(cfg.scrollEase ?? 0.06, 0.001, 1),
    itemSize: clamp(cfg.itemSize ?? 0.96, 0.2, 2),
    itemAspect: clamp(cfg.itemAspect ?? 0.84, 0.2, 5),
    gap: Math.max(0, cfg.gap ?? 0.28),
    wave: Math.max(0, cfg.wave ?? 0.75),
    fadeEdges: clamp(cfg.fadeEdges ?? 0.1, 0, 0.5),
    shadow: clamp(cfg.shadow ?? 0.16, 0, 1),
    grayscale: !!cfg.grayscale,
    showTitles: cfg.showTitles !== false,
    snap: cfg.snap !== false,
    autoScroll: cfg.autoScroll ?? 0,
    openOnClick: cfg.openOnClick !== false,
    intro: cfg.intro !== false,
    dpr: cfg.dpr,
  };

  container.style.color = nextSettings.textColor;

  let ctrl = engineStore.get(container);
  if (ctrl) {
    ctrl.update(nextSettings);
    return () => {
      ctrl.destroy();
      engineStore.delete(container);
    };
  }

  const gl = canvas.getContext('webgl2', {
    alpha: true,
    premultipliedAlpha: true,
    antialias: false,
    depth: false,
    stencil: false,
  });
  if (!gl) {
    renderFallback(container, list);
    return;
  }

  const program = link(gl);
  if (!program) {
    renderFallback(container, list);
    return;
  }
  const u = program.uniforms;

  const vertices = [];
  for (let y = 0; y <= SEGMENTS_Y; y++) {
    for (let x = 0; x <= SEGMENTS_X; x++) vertices.push(x / SEGMENTS_X - 0.5, y / SEGMENTS_Y - 0.5);
  }
  const indices = [];
  for (let y = 0; y < SEGMENTS_Y; y++) {
    for (let x = 0; x < SEGMENTS_X; x++) {
      const a = y * (SEGMENTS_X + 1) + x;
      const b = a + 1;
      const c = a + SEGMENTS_X + 1;
      const d = c + 1;
      indices.push(a, b, d, a, d, c);
    }
  }
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const vertexBuffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const indexBuffer = gl.createBuffer();
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indexBuffer);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);

  const anisotropy = gl.getExtension('EXT_texture_filter_anisotropic');
  const blank = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, blank);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]));

  const probe = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const colorCache = new Map();
  const parseColor = value => {
    const key = String(value);
    if (colorCache.has(key)) return colorCache.get(key);
    let rgb = [1, 1, 1];
    if (probe) {
      probe.clearRect(0, 0, 1, 1);
      probe.fillStyle = '#ffffff';
      probe.fillStyle = key;
      probe.fillRect(0, 0, 1, 1);
      const [r, g, b] = probe.getImageData(0, 0, 1, 1).data;
      rgb = [r / 255, g / 255, b / 255];
    }
    colorCache.set(key, rgb);
    return rgb;
  };

  let alive = true;
  let settings = nextSettings;
  let fontValue = settings.font;
  let buttons = [];
  const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  const textures = new Map();
  const view = { width: 1, height: 1, ratio: 1 };
  const state = {
    scroll: 0,
    target: 0,
    velocity: 0,
    open: 0,
    openTarget: 0,
    intro: settings.intro && !reduce ? 0 : 1,
    waveTime: 0,
    ring: 0,
    keyboard: false,
    hovered: null,
    hover: new Map(),
    focus: new Map(),
    drag: null,
    lastInput: 0,
    active: 0,
    spacing: 1,
  };
  let cards = [];
  let pool = [];
  let raf = 0;
  let last = 0;
  let visible = true;
  let snapTimer = 0;
  let lastItemsKey = '';
  let lastFontKey = '';
  let typing = false;
  let resizePending = false;

  const getActiveElement = () => {
    const root = parentElement.getRootNode?.();
    return root && 'activeElement' in root ? root.activeElement : document.activeElement;
  };

  const syncCaption = index => {
    const count = settings.items.length;
    if (!count) return;
    const item = settings.items[wrap(index, count)] || settings.items[0];
    if (captionMeta) {
      const metaParts = [item.category, item.subtitle].filter(Boolean);
      captionMeta.textContent = metaParts.join(' · ');
      captionMeta.style.display = metaParts.length ? 'block' : 'none';
    }
    if (captionText) {
      captionText.textContent = item.description || '';
    }
    if (captionTags) {
      captionTags.replaceChildren();
      const tags = Array.isArray(item.tags) ? item.tags : [];
      tags.forEach(tag => {
        const pill = document.createElement('span');
        pill.className = 'circular-gallery-tag';
        pill.textContent = String(tag);
        captionTags.appendChild(pill);
      });
      captionTags.style.display = tags.length ? 'flex' : 'none';
    }
    if (liveEl) {
      liveEl.textContent = state.openTarget > 0 ? `${item.text || item.alt || 'Product'} opened` : '';
    }
  };

  const syncAccessibleList = () => {
    listEl.replaceChildren();
    buttons = [];
    const count = settings.items.length;
    const activeIndex = count ? wrap(state.active, count) : 0;
    settings.items.forEach((item, index) => {
      const li = document.createElement('li');
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.tabIndex = index === activeIndex ? 0 : -1;
      btn.setAttribute('aria-label', `${item.text || item.alt || 'Product'}, ${index + 1} of ${count}`);
      if (index === activeIndex) btn.setAttribute('aria-current', 'true');
      btn.textContent = item.text || item.alt || `Product ${index + 1}`;
      btn.addEventListener('focus', () => setSlot(slotFor(index), false));
      btn.addEventListener('click', () => openSlot(slotFor(index)));
      buttons.push(btn);
      li.appendChild(btn);
      listEl.appendChild(li);
    });
  };

  const updateOpenA11y = isOpen => {
    caption.setAttribute('aria-hidden', String(!isOpen));
    closeBtn.tabIndex = isOpen ? 0 : -1;
    if (isOpen) closeBtn.setAttribute('data-visible', '');
    else closeBtn.removeAttribute('data-visible');
    const count = settings.items.length;
    if (count) {
      const activeIndex = wrap(state.active, count);
      buttons.forEach((btn, idx) => {
        btn.tabIndex = idx === activeIndex ? 0 : -1;
        if (idx === activeIndex) btn.setAttribute('aria-current', 'true');
        else btn.removeAttribute('aria-current');
      });
    }
  };

  const textureFor = url => {
    const existing = textures.get(url);
    if (existing) return existing;
    const entry = { texture: null, aspect: 1, ready: 0, loaded: false };
    textures.set(url, entry);
    const image = new Image();
    if (!/^data:/i.test(url)) image.crossOrigin = 'anonymous';
    image.decoding = 'async';
    image.onload = () => {
      if (!alive || !textures.has(url)) return;
      const texture = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      if (anisotropy) {
        const max = gl.getParameter(anisotropy.MAX_TEXTURE_MAX_ANISOTROPY_EXT);
        gl.texParameterf(gl.TEXTURE_2D, anisotropy.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, max));
      }
      entry.texture = texture;
      entry.aspect = image.naturalWidth / Math.max(1, image.naturalHeight);
      entry.loaded = true;
      wake();
    };
    image.src = url;
    return entry;
  };

  const prune = itemsList => {
    const keep = new Set(itemsList.map(item => item.image));
    textures.forEach((entry, url) => {
      if (keep.has(url)) return;
      if (entry.texture) gl.deleteTexture(entry.texture);
      textures.delete(url);
    });
  };

  const measure = () => {
    const height = 0.6 * view.height * settings.itemSize;
    const width = height * settings.itemAspect;
    const scale = Math.min(1, (view.width * 0.82) / width);
    return { w: width * scale, h: height * scale, spacing: width * scale * (1 + settings.gap) };
  };

  const arcOf = x => {
    if (!settings.bend) return { y: 0, angle: 0 };
    const depth = (Math.abs(settings.bend) * view.height) / WORLD_HEIGHT;
    const half = Math.max(view.width, view.height * 1.9) / 2;
    const radius = (half * half + depth * depth) / (2 * depth);
    const reach = Math.min(Math.abs(x), half, radius * 0.999);
    const arc = radius - Math.sqrt(radius * radius - reach * reach);
    const angle = Math.sign(x) * Math.asin(reach / radius);
    return settings.bend > 0 ? { y: -arc, angle: -angle } : { y: arc, angle };
  };

  const captionSize = () => clamp(view.height * 0.044, 16, 22);

  const ensurePool = spacing => {
    const size = Math.ceil(view.width / Math.max(spacing, 1)) + 8;
    if (pool.length === size) return;
    labelLayer.replaceChildren();
    pool = Array.from({ length: size }, () => {
      const el = document.createElement('span');
      el.className = CLASSES.label;
      el.style.opacity = '0';
      labelLayer.appendChild(el);
      return { el, slot: null, font: '', text: '' };
    });
  };

  const layout = () => {
    const itemsList = settings.items;
    const count = itemsList.length;
    const { w, h, spacing } = measure();
    state.spacing = spacing;
    const introEase = 1 - Math.pow(1 - state.intro, 3);
    const scroll = state.scroll + (1 - introEase) * spacing * 1.6;
    const margin = Math.max(20, Math.min(view.width, view.height) * 0.06);
    const baseLabel = h * 0.072 * fontScale(fontValue);
    const openFrame = item => {
      const aspect = textureFor(item.image).aspect || w / h;
      const titleSpace = item.text && settings.showTitles ? captionSize() * 2.15 : 0;
      const hasRichCaption = Boolean(item.category || item.subtitle || (item.tags && item.tags.length));
      const captionSpace = titleSpace + (item.description ? (hasRichCaption ? 114 : 58) : 0);
      const maxW = view.width - margin * 2;
      const maxH = Math.max(120, view.height - margin * 2 - captionSpace);
      const width = Math.min(maxW, maxH * aspect);
      return { width, height: width / aspect, y: captionSpace / 2, titleSpace };
    };
    const activeFrame = openFrame(itemsList[wrap(state.active, count)]);
    const spread = Math.max(0, activeFrame.width / 2 - w / 2);
    const activeX = state.active * spacing - scroll;
    const first = Math.floor((scroll - view.width / 2 - spacing * 2) / spacing);
    const lastSlot = Math.ceil((scroll + view.width / 2 + spacing * 2) / spacing);
    const next = [];
    let lead = null;
    for (let slot = first; slot <= lastSlot; slot++) {
      const index = wrap(slot, count);
      const item = itemsList[index];
      const entry = textureFor(item.image);
      const focus = ease(state.focus.get(slot) || 0);
      let x = slot * spacing - scroll;
      x += Math.sign(x - activeX) * state.open * (1 - focus) * spread;
      const arc = arcOf(x);
      const frame = focus > 0 ? openFrame(item) : activeFrame;
      const order = Math.abs(slot * spacing - state.scroll) / spacing;
      const shown = ease(clamp(state.intro * 2.2 - order * 0.22, 0, 1));
      const hover = state.hover.get(slot) || 0;
      const lift = 1 + hover * 0.04 * (1 - focus);
      const card = {
        slot,
        index,
        item,
        entry,
        x: mix(x, 0, focus),
        y: mix(arc.y, frame.y, focus) - (1 - shown) * h * 0.18,
        angle: arc.angle * (1 - focus),
        w: mix(w, frame.width, focus) * lift,
        h: mix(h, frame.height, focus) * lift,
        radius: settings.borderRadius * Math.min(w, h),
        alpha: shown * mix(1, 0.12, state.open * (1 - focus)),
        dim: state.open * (1 - focus) * 0.35,
        gray: settings.grayscale ? 1 - Math.max(hover, focus, slot === state.active ? state.ring : 0) : 0,
        focus,
        labelAlpha: mix(1 - state.open, 1, focus),
        labelSize: mix(baseLabel, captionSize(), focus),
        frame,
      };
      if (!lead || focus > lead.focus) lead = card;
      next.push(card);
    }
    next.sort((a, b) => a.focus - b.focus || Math.abs(b.x) - Math.abs(a.x));
    cards = next;
    const frame = lead && lead.focus > 0 ? lead.frame : activeFrame;
    return { w, h, spacing, openH: frame.height, openY: frame.y, titleSpace: frame.titleSpace };
  };

  const draw = metrics => {
    const ratio = view.ratio;
    const speed = Math.min(Math.abs(state.velocity) / Math.max(metrics.spacing * 4, 1), 1);
    const wavePx = reduce ? 0 : settings.wave * speed * view.height * 0.08 * ratio;
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(program.program);
    gl.bindVertexArray(vao);
    gl.uniform2f(u.uResolution, canvas.width, canvas.height);
    gl.uniform1f(u.uFocal, view.height * 1.207 * ratio);
    gl.uniform1f(u.uWaveTime, state.waveTime);
    gl.uniform1f(u.uFade, settings.fadeEdges);
    gl.uniform3fv(u.uPlaceholder, parseColor(settings.textColor));
    gl.uniform3fv(u.uRingColor, parseColor(settings.textColor));
    gl.uniform1f(u.uRingWidth, 2 * ratio);
    gl.uniform1f(u.uRingGap, 5 * ratio);
    gl.activeTexture(gl.TEXTURE0);
    gl.uniform1i(u.uTexture, 0);
    const count = SEGMENTS_X * SEGMENTS_Y * 6;
    const blur = Math.max(10, metrics.h * 0.09) * ratio;
    const place = card => {
      gl.uniform2f(u.uCenter, card.x * ratio, card.y * ratio);
      gl.uniform2f(u.uSize, card.w * ratio, card.h * ratio);
      gl.uniform1f(u.uAngle, card.angle);
      gl.uniform1f(u.uRadius, Math.min(card.radius, card.w / 2, card.h / 2) * ratio);
      gl.uniform1f(u.uWave, wavePx * (1 - card.focus));
      gl.uniform1f(u.uAlpha, card.alpha);
    };
    if (settings.shadow > 0) {
      gl.uniform1f(u.uShadow, settings.shadow);
      gl.uniform1f(u.uBlur, blur);
      gl.uniform2f(u.uShadowOffset, 0, -blur * 0.45);
      gl.uniform1f(u.uPad, blur * 1.6);
      gl.bindTexture(gl.TEXTURE_2D, blank);
      cards.forEach(card => {
        place(card);
        gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, 0);
      });
    }
    gl.uniform1f(u.uShadow, 0);
    gl.uniform1f(u.uPad, 10 * ratio);
    cards.forEach(card => {
      place(card);
      const entry = card.entry;
      gl.bindTexture(gl.TEXTURE_2D, entry.texture || blank);
      gl.uniform1f(u.uImageAspect, entry.aspect);
      gl.uniform1f(u.uReady, entry.ready);
      gl.uniform1f(u.uGray, card.gray);
      gl.uniform1f(u.uDim, card.dim);
      gl.uniform1f(u.uRing, card.slot === state.active ? state.ring * (1 - card.focus) : 0);
      gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, 0);
    });
  };

  const placeLabels = metrics => {
    ensurePool(metrics.spacing);
    const used = new Set();
    const fade = value => {
      if (settings.fadeEdges <= 0) return 1;
      const t = clamp(value / settings.fadeEdges, 0, 1);
      return t * t * t * (t * (t * 6 - 15) + 10);
    };
    if (settings.showTitles) {
      cards.forEach(card => {
        if (!card.item.text) return;
        const entry = pool[wrap(card.slot, pool.length)];
        used.add(entry);
        if (entry.slot !== card.slot || entry.text !== card.item.text) {
          entry.slot = card.slot;
          entry.text = card.item.text;
          entry.el.textContent = card.item.text;
        }
        if (entry.font !== fontValue) {
          entry.font = fontValue;
          entry.el.style.font = fontValue;
        }
        const size = card.labelSize;
        const offset = card.h / 2 + size * 1.15;
        const x = card.x + Math.sin(card.angle) * offset;
        const y = card.y - Math.cos(card.angle) * offset;
        const cssX = view.width / 2 + x;
        const cssY = view.height / 2 - y;
        const edge = fade(cssX / view.width) * fade(1 - cssX / view.width);
        entry.el.style.fontSize = `${size}px`;
        entry.el.style.color = settings.textColor;
        entry.el.style.transform = `translate(${cssX}px, ${cssY}px) translate(-50%, -50%) rotate(${-card.angle}rad)`;
        entry.el.style.opacity = String(card.alpha * card.labelAlpha * mix(edge, 1, card.focus));
      });
    }
    pool.forEach(entry => {
      if (used.has(entry)) return;
      if (entry.el.style.opacity !== '0') entry.el.style.opacity = '0';
    });
    const top = view.height / 2 - (metrics.openY - metrics.openH / 2) + metrics.titleSpace + 4;
    caption.style.transform = `translate(-50%, ${top}px)`;
    caption.style.opacity = String(ease(clamp((state.open - 0.5) / 0.5, 0, 1)));
    caption.style.color = settings.textColor;
  };

  const nearest = () => Math.round(state.target / Math.max(state.spacing, 1));

  const setSlot = (slot, announce = true) => {
    state.target = slot * state.spacing;
    if (slot !== state.active) {
      state.active = slot;
      const index = wrap(slot, settings.items.length);
      if (announce) {
        syncCaption(index);
        updateOpenA11y(state.openTarget > 0);
      }
    }
    wake();
  };

  const openSlot = slot => {
    setSlot(slot);
    state.openTarget = 1;
    syncCaption(wrap(slot, settings.items.length));
    updateOpenA11y(true);
    wake();
  };

  const close = () => {
    state.openTarget = 0;
    updateOpenA11y(false);
    if (liveEl) liveEl.textContent = '';
    wake();
  };

  const slotFor = index => {
    const count = settings.items.length;
    const slot = nearest();
    const base = slot - wrap(slot, count) + index;
    return [base - count, base, base + count].reduce((best, value) =>
      Math.abs(value - slot) < Math.abs(best - slot) ? value : best
    );
  };

  const applyItems = () => {
    const key = settings.items.map(item => `${item.image}|${item.text || ''}`).join('||');
    if (key === lastItemsKey) return;
    lastItemsKey = key;
    prune(settings.items);
    settings.items.forEach(item => textureFor(item.image));
    syncAccessibleList();
    syncCaption(wrap(state.active, settings.items.length));
  };

  const applyFont = () => {
    const key = `${settings.font}|${settings.fontUrl || ''}`;
    if (key === lastFontKey) return;
    lastFontKey = key;
    fontValue = settings.font;
    resolveFont(settings.font, settings.fontUrl).then(resolved => {
      if (!alive) return;
      fontValue = resolved;
      wake();
    });
  };

  const frame = now => {
    raf = 0;
    if (resizePending) {
      resizePending = false;
      applyResize();
    }
    if (!alive || !visible || document.hidden || !settings.items.length) return;
    const dt = last ? clamp((now - last) / 1000, 0.0005, 0.05) : 1 / 60;
    last = now;
    const idle = now - state.lastInput > 1800;
    const auto =
      settings.autoScroll &&
      !reduce &&
      !state.drag &&
      state.open < 0.01 &&
      state.hovered === null &&
      !state.keyboard &&
      idle;
    if (auto) state.target += settings.autoScroll * state.spacing * 0.25 * dt;
    const follow = reduce ? 1 : 1 - Math.pow(1 - settings.scrollEase, dt * 60);
    const before = state.scroll;
    state.scroll += (state.target - state.scroll) * follow;
    if (Math.abs(state.target - state.scroll) < 0.05) state.scroll = state.target;
    const velocity = (state.scroll - before) / dt;
    state.velocity += (velocity - state.velocity) * (1 - Math.exp(-dt / 0.08));
    if (Math.abs(state.velocity) < 0.5) state.velocity = 0;
    state.waveTime += dt * 2.4;
    const openFollow = reduce ? 1 : 1 - Math.exp(-dt / 0.14);
    state.open += (state.openTarget - state.open) * openFollow;
    if (Math.abs(state.openTarget - state.open) < 0.001) state.open = state.openTarget;
    state.ring += ((state.keyboard ? 1 : 0) - state.ring) * (1 - Math.exp(-dt / 0.1));
    if (Math.abs((state.keyboard ? 1 : 0) - state.ring) < 0.002) state.ring = state.keyboard ? 1 : 0;
    if (state.intro < 1) state.intro = Math.min(1, state.intro + dt / INTRO_SECONDS);
    let settling = false;
    state.hover.forEach((value, slot) => {
      const goal = slot === state.hovered ? 1 : 0;
      const next = value + (goal - value) * (1 - Math.exp(-dt / 0.12));
      if (Math.abs(goal - next) < 0.002) {
        if (goal === 0) state.hover.delete(slot);
        else state.hover.set(slot, 1);
      } else {
        state.hover.set(slot, next);
        settling = true;
      }
    });
    if (state.openTarget > 0 && !state.focus.has(state.active)) state.focus.set(state.active, 0);
    state.focus.forEach((value, slot) => {
      const goal = state.openTarget > 0 && slot === state.active ? 1 : 0;
      const next = reduce ? goal : value + (goal - value) * (1 - Math.exp(-dt / 0.16));
      if (Math.abs(goal - next) < 0.001) {
        if (goal === 0) state.focus.delete(slot);
        else state.focus.set(slot, 1);
      } else {
        state.focus.set(slot, next);
        settling = true;
      }
    });
    textures.forEach(entry => {
      if (!entry.loaded || entry.ready >= 1) return;
      entry.ready = reduce ? 1 : Math.min(1, entry.ready + dt / 0.45);
      settling = true;
    });
    const slot = auto ? Math.round(state.scroll / Math.max(state.spacing, 1)) : nearest();
    if (slot !== state.active && !state.drag) {
      state.active = slot;
      syncCaption(wrap(slot, settings.items.length));
      updateOpenA11y(state.openTarget > 0);
    }
    const metrics = layout();
    draw(metrics);
    placeLabels(metrics);
    const moving =
      (settings.autoScroll && !reduce) ||
      state.scroll !== state.target ||
      state.velocity !== 0 ||
      state.open !== state.openTarget ||
      state.intro < 1 ||
      (state.ring !== 0 && state.ring !== 1) ||
      settling;
    if (moving) raf = requestAnimationFrame(frame);
    else last = 0;
  };

  function wake() {
    if (alive && !raf && visible && !document.hidden) raf = requestAnimationFrame(frame);
  }

  const applyResize = () => {
    view.width = Math.max(1, container.clientWidth);
    view.height = Math.max(1, container.clientHeight);
    view.ratio = Math.min(settings.dpr || window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(view.width * view.ratio));
    canvas.height = Math.max(1, Math.round(view.height * view.ratio));
    const before = state.spacing;
    const { spacing } = measure();
    if (before > 1 && spacing !== before) {
      state.scroll = (state.scroll / before) * spacing;
      state.target = (state.target / before) * spacing;
    }
    state.spacing = spacing;
  };

  const resize = () => {
    resizePending = true;
    wake();
  };

  const point = event => {
    const rect = container.getBoundingClientRect();
    return { x: event.clientX - rect.left - rect.width / 2, y: rect.height / 2 - (event.clientY - rect.top) };
  };

  const hit = ({ x, y }) => {
    for (let i = cards.length - 1; i >= 0; i--) {
      const card = cards[i];
      if (card.alpha < 0.05) continue;
      const dx = x - card.x;
      const dy = y - card.y;
      const c = Math.cos(-card.angle);
      const s = Math.sin(-card.angle);
      const lx = c * dx - s * dy;
      const ly = s * dx + c * dy;
      if (Math.abs(lx) <= card.w / 2 && Math.abs(ly) <= card.h / 2) return card;
    }
    return null;
  };

  const setPointer = card => {
    const slot = card ? card.slot : null;
    if (slot !== state.hovered) {
      state.hovered = slot;
      if (slot !== null && !state.hover.has(slot)) state.hover.set(slot, 0);
      wake();
    }
    if (card) container.setAttribute('data-pointer', '');
    else container.removeAttribute('data-pointer');
  };

  const snapNow = () => {
    if (!settings.snap && state.open < 0.5) return;
    setSlot(nearest());
  };

  const onPointerDown = event => {
    if (event.button !== 0 || event.target.closest?.('[data-gallery-close]')) return;
    const p = point(event);
    state.drag = {
      id: event.pointerId,
      x0: event.clientX,
      y0: event.clientY,
      start: state.target,
      moved: false,
      samples: [],
      p,
    };
    state.lastInput = performance.now();
    wake();
  };

  const onPointerMove = event => {
    const drag = state.drag;
    if (drag && drag.id === event.pointerId) {
      const dx = event.clientX - drag.x0;
      const dy = event.clientY - drag.y0;
      if (!drag.moved && Math.hypot(dx, dy) > 6) {
        if (Math.abs(dy) > Math.abs(dx) && event.pointerType !== 'mouse') {
          state.drag = null;
          return;
        }
        drag.moved = true;
        container.setPointerCapture?.(event.pointerId);
        container.setAttribute('data-dragging', '');
        setPointer(null);
      }
      if (drag.moved) {
        state.target = drag.start - dx * (settings.scrollSpeed / 2);
        drag.samples.push({ x: event.clientX, t: performance.now() });
        if (drag.samples.length > 6) drag.samples.shift();
        state.lastInput = performance.now();
        wake();
      }
      return;
    }
    if (event.pointerType === 'mouse') setPointer(hit(point(event)));
  };

  const onPointerUp = event => {
    const drag = state.drag;
    if (!drag || drag.id !== event.pointerId) return;
    state.drag = null;
    container.removeAttribute('data-dragging');
    if (container.hasPointerCapture?.(event.pointerId)) container.releasePointerCapture(event.pointerId);
    if (drag.moved) {
      const samples = drag.samples;
      if (samples.length > 1) {
        const a = samples[0];
        const b = samples[samples.length - 1];
        const span = Math.max(b.t - a.t, 16);
        const speed = ((b.x - a.x) / span) * 1000;
        state.target -= speed * 0.18 * (settings.scrollSpeed / 2);
      }
      snapNow();
      return;
    }
    const card = hit(drag.p);
    if (!card) {
      if (state.open > 0.5) close();
      return;
    }
    if (!settings.openOnClick) {
      setSlot(card.slot);
      return;
    }
    if (state.open > 0.5 && card.slot === state.active) close();
    else openSlot(card.slot);
  };

  const onPointerCancel = event => {
    if (state.drag && state.drag.id === event.pointerId) {
      state.drag = null;
      container.removeAttribute('data-dragging');
      snapNow();
    }
  };

  const onPointerLeave = () => {
    setPointer(null);
  };

  const onWheel = event => {
    const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? view.height : 1;
    const delta = Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : event.deltaY;
    if (!delta) return;
    event.preventDefault();
    state.target += delta * unit * (settings.scrollSpeed / 2);
    state.lastInput = performance.now();
    clearTimeout(snapTimer);
    snapTimer = setTimeout(snapNow, 140);
    wake();
  };

  const onKeyDown = event => {
    const step = STEPS[event.key];
    state.lastInput = performance.now();
    if (step) {
      event.preventDefault();
      const activeEl = getActiveElement();
      if (activeEl && container.contains(activeEl) && activeEl !== container) state.keyboard = true;
      setSlot(nearest() + step);
      const index = wrap(state.active, settings.items.length);
      if (activeEl && container.contains(activeEl)) buttons[index]?.focus({ preventScroll: true });
      return;
    }
    if (event.key === 'Home' || event.key === 'End') {
      event.preventDefault();
      const base = nearest() - wrap(nearest(), settings.items.length);
      setSlot(event.key === 'Home' ? base : base + settings.items.length - 1);
      return;
    }
    if (event.key === 'Escape' && state.openTarget > 0) {
      event.preventDefault();
      close();
    }
  };

  const onFocusIn = event => {
    if (!event.target.closest?.('[data-gallery-list]')) return;
    state.keyboard = typing || event.target.matches?.(':focus-visible');
    wake();
  };

  const onAnyKey = event => {
    if (event.key === 'Tab' || event.key.startsWith('Arrow')) typing = true;
  };

  const onAnyPointer = () => {
    typing = false;
  };

  const onFocusOut = event => {
    if (container.contains(event.relatedTarget)) return;
    state.keyboard = false;
    wake();
  };

  const onVisibility = () => {
    last = 0;
    wake();
  };

  const onCloseClick = () => {
    close();
  };

  const onContextLost = event => {
    event.preventDefault();
    cancelAnimationFrame(raf);
    raf = 0;
  };

  const resizeObserver = new ResizeObserver(resize);
  resizeObserver.observe(container);
  const intersection = new IntersectionObserver(entries => {
    visible = entries.some(entry => entry.isIntersecting);
    if (visible) {
      last = 0;
      wake();
    }
  });
  intersection.observe(container);
  closeBtn.addEventListener('click', onCloseClick);
  canvas.addEventListener('webglcontextlost', onContextLost);
  container.addEventListener('pointerdown', onPointerDown);
  container.addEventListener('pointermove', onPointerMove);
  container.addEventListener('pointerup', onPointerUp);
  container.addEventListener('pointercancel', onPointerCancel);
  container.addEventListener('pointerleave', onPointerLeave);
  container.addEventListener('wheel', onWheel, { passive: false });
  container.addEventListener('keydown', onKeyDown);
  container.addEventListener('focusin', onFocusIn);
  container.addEventListener('focusout', onFocusOut);
  document.addEventListener('visibilitychange', onVisibility);
  document.addEventListener('keydown', onAnyKey, true);
  document.addEventListener('pointerdown', onAnyPointer, true);

  applyItems();
  applyFont();
  resize();

  ctrl = {
    update: updated => {
      settings = updated;
      container.style.color = settings.textColor;
      applyItems();
      applyFont();
      wake();
    },
    destroy: () => {
      alive = false;
      cancelAnimationFrame(raf);
      clearTimeout(snapTimer);
      resizeObserver.disconnect();
      intersection.disconnect();
      closeBtn.removeEventListener('click', onCloseClick);
      canvas.removeEventListener('webglcontextlost', onContextLost);
      container.removeEventListener('pointerdown', onPointerDown);
      container.removeEventListener('pointermove', onPointerMove);
      container.removeEventListener('pointerup', onPointerUp);
      container.removeEventListener('pointercancel', onPointerCancel);
      container.removeEventListener('pointerleave', onPointerLeave);
      container.removeEventListener('wheel', onWheel);
      container.removeEventListener('keydown', onKeyDown);
      container.removeEventListener('focusin', onFocusIn);
      container.removeEventListener('focusout', onFocusOut);
      document.removeEventListener('visibilitychange', onVisibility);
      document.removeEventListener('keydown', onAnyKey, true);
      document.removeEventListener('pointerdown', onAnyPointer, true);
      labelLayer.replaceChildren();
      textures.forEach(entry => entry.texture && gl.deleteTexture(entry.texture));
      textures.clear();
      gl.deleteTexture(blank);
      gl.deleteProgram(program.program);
      gl.deleteBuffer(vertexBuffer);
      gl.deleteBuffer(indexBuffer);
      gl.deleteVertexArray(vao);
      if (!canvas.isConnected) gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };
  engineStore.set(container, ctrl);

  return () => {
    ctrl.destroy();
    engineStore.delete(container);
  };
}
"""

_CIRCULAR_GALLERY_COMPONENT = st.components.v2.component(
    "dermaai_circular_gallery",
    html=_CIRCULAR_GALLERY_HTML,
    css=_CIRCULAR_GALLERY_CSS,
    js=_CIRCULAR_GALLERY_JS,
    isolate_styles=True,
)


def render_circular_gallery(
    items: list[dict[str, Any]],
    key: str = "derma_homepage_recommendations_gallery",
    **overrides: Any,
) -> None:
    """Render the interactive WebGL2 CircularGallery showcase."""
    config = {**DEFAULT_CIRCULAR_GALLERY_CONFIG, **overrides}
    payload = {
        "items": items,
        "config": config,
    }
    _CIRCULAR_GALLERY_COMPONENT(
        data=payload,
        key=key,
        width="stretch",
        height="content",
    )
