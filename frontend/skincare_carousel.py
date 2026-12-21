"""Reelmark-inspired curved cylindrical skincare image carousel for DermaAI landing page."""

import html
from typing import Any

import streamlit as st

from frontend.components import get_image_data_uri

CAROUSEL_ITEMS: list[dict[str, str]] = [
    {
        "file": "carousel/carousel_01_natural_products.jpg",
        "alt": "Minimalist unbranded frosted glass serum bottles and ceramic skincare jars with eucalyptus on warm travertine",
        "label": "Natural Formulations",
        "tag": "Botanical Care",
    },
    {
        "file": "carousel/carousel_02_serum_application.jpg",
        "alt": "Close-up of a hand applying a drop of clear hydrating facial serum onto glowing skin in morning sunlight",
        "label": "Serum Application",
        "tag": "Targeted Drops",
    },
    {
        "file": "carousel/carousel_03_moisturizer_texture.jpg",
        "alt": "Silky whipped ivory and soft blush moisturizer cream texture swirled on warm stone",
        "label": "Velvet Textures",
        "tag": "Barrier Cream",
    },
    {
        "file": "carousel/carousel_04_glowing_skin.jpg",
        "alt": "Portrait of healthy radiant dewy skin bathed in gentle golden morning window light",
        "label": "Healthy Glow",
        "tag": "Skin Harmony",
    },
    {
        "file": "carousel/carousel_05_facial_routine.jpg",
        "alt": "Serene morning skincare routine flatlay with jade gua sha, ivory waffle towel, and frosted toner bottle",
        "label": "Facial Rituals",
        "tag": "AM & PM Steps",
    },
    {
        "file": "carousel/carousel_06_botanical_ingredients.jpg",
        "alt": "Fresh aloe vera slices, white chamomile blossoms, green tea leaves, and water droplets on ivory stone",
        "label": "Botanical Actives",
        "tag": "Gentle Origin",
    },
    {
        "file": "carousel/carousel_07_product_photography.jpg",
        "alt": "Sculptural cream lotion bottle and pale blush glass mist bottle on plaster pedestal with leaf shadows",
        "label": "Curated Studio",
        "tag": "Clean Design",
    },
    {
        "file": "carousel/carousel_08_gentle_cleansing.jpg",
        "alt": "Delicate airy white cleanser foam bubbles and clear water splash on warm beige marble",
        "label": "Gentle Cleansing",
        "tag": "Soft Purify",
    },
    {
        "file": "carousel/carousel_09_hydrating_treatment.jpg",
        "alt": "Glass pipette releasing a crystal-clear hyaluronic essence droplet into rippling blush-tinted water",
        "label": "Hydration Therapy",
        "tag": "Deep Moisture",
    },
    {
        "file": "carousel/carousel_10_natural_botanicals.jpg",
        "alt": "Dried rose petals, eucalyptus sprigs, golden botanical oil bowl, and river pebbles on oatmeal linen",
        "label": "Pure Botanicals",
        "tag": "Calming Extracts",
    },
]

_CAROUSEL_CSS = """<style>
.derma-carousel-section {
    position: relative;
    width: 100%;
    padding: 0.75rem 0 0.55rem 0;
    margin: 0.35rem 0 0.25rem 0;
    z-index: 2;
}
.derma-carousel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    padding: 0 0.2rem 0.65rem 0.2rem;
}
.derma-carousel-kicker {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.71rem;
    font-weight: 700;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: var(--derma-sage, #5E8068);
}
.derma-carousel-kicker-dot {
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: var(--derma-rose, #D49A93);
    display: inline-block;
}
.derma-carousel-hint {
    font-size: 0.74rem;
    font-weight: 500;
    color: var(--derma-muted, #6C5850);
    letter-spacing: 0.02em;
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
}
.derma-carousel-hint-arrows {
    color: var(--derma-terracotta, #B84C4C);
    font-weight: 700;
    letter-spacing: -0.05em;
}
.derma-carousel-breakout {
    position: relative;
    width: 100vw;
    max-width: 100vw;
    margin-left: calc(50% - 50vw);
    margin-right: calc(50% - 50vw);
    overflow: hidden;
    box-sizing: border-box;
}
.derma-carousel-viewport {
    position: relative;
    width: 100%;
    height: 360px;
    overflow: hidden;
    cursor: grab;
    touch-action: pan-y;
    user-select: none;
    -webkit-user-select: none;
    -webkit-tap-highlight-color: transparent;
    outline: none;
}
.derma-carousel-viewport:focus-visible {
    outline: 2px solid var(--derma-rose, #D49A93);
    outline-offset: -2px;
    border-radius: 16px;
}
.derma-carousel-viewport.is-dragging {
    cursor: grabbing;
}
.derma-carousel-fade-left,
.derma-carousel-fade-right {
    position: absolute;
    top: 0;
    bottom: 0;
    width: clamp(28px, 6vw, 92px);
    pointer-events: none;
    z-index: 6;
}
.derma-carousel-fade-left {
    left: 0;
    background: linear-gradient(90deg, rgba(250, 247, 242, 0.96) 0%, rgba(250, 247, 242, 0.55) 45%, rgba(250, 247, 242, 0) 100%);
}
.derma-carousel-fade-right {
    right: 0;
    background: linear-gradient(270deg, rgba(250, 247, 242, 0.96) 0%, rgba(250, 247, 242, 0.55) 45%, rgba(250, 247, 242, 0) 100%);
}
.derma-carousel-stage {
    position: relative;
    width: 100%;
    height: 100%;
    overflow: hidden;
}
/* Graceful static fallback layout before JS initializes */
.derma-carousel-stage[data-ready="false"] {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0 1.25rem;
    overflow-x: auto;
    scrollbar-width: none;
}
.derma-carousel-stage[data-ready="false"]::-webkit-scrollbar {
    display: none;
}
.derma-carousel-stage[data-ready="false"] .derma-cc-card {
    position: relative;
    flex: 0 0 176px;
    height: 268px;
    border-radius: 16px;
    overflow: hidden;
    transform: none;
}
.derma-cc-card {
    position: absolute;
    top: 0;
    left: 0;
    width: 170px;
    height: 280px;
    will-change: transform;
    transform-origin: center center;
    filter: drop-shadow(0 12px 22px rgba(102, 37, 23, 0.11));
    transition: filter 0.32s cubic-bezier(0.22, 1, 0.36, 1);
    cursor: inherit;
    z-index: 2;
}
.derma-cc-card.is-hovered {
    filter: drop-shadow(0 20px 30px rgba(102, 37, 23, 0.2));
    z-index: 5 !important;
}
.derma-cc-clip {
    position: relative;
    width: 100%;
    height: 100%;
    overflow: hidden;
    border-radius: 15px;
    background: linear-gradient(145deg, #F2E9DC 0%, #E8DCCB 100%);
    will-change: clip-path;
}
.derma-cc-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center center;
    display: block;
    pointer-events: none;
    user-select: none;
    -webkit-user-drag: none;
    transform: scale(1.01);
    transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1), filter 0.35s ease;
}
.derma-cc-card.is-hovered .derma-cc-img {
    transform: scale(1.065);
    filter: saturate(1.05) contrast(1.02);
}
.derma-cc-scrim {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(21, 6, 4, 0) 52%, rgba(21, 6, 4, 0.42) 100%);
    opacity: 0.58;
    transition: opacity 0.32s ease;
    pointer-events: none;
}
.derma-cc-card.is-hovered .derma-cc-scrim {
    opacity: 0.88;
}
.derma-cc-ring {
    position: absolute;
    inset: 0;
    border-radius: inherit;
    box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.42);
    pointer-events: none;
}
.derma-cc-meta {
    position: absolute;
    left: 11px;
    right: 11px;
    bottom: 11px;
    display: flex;
    align-items: center;
    gap: 7px;
    pointer-events: none;
    z-index: 3;
}
.derma-cc-dot-badge {
    width: 24px;
    height: 24px;
    border-radius: 999px;
    background: rgba(250, 247, 242, 0.82);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.75);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 3px 10px rgba(21, 6, 4, 0.14);
    transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.25s ease;
}
.derma-cc-card.is-hovered .derma-cc-dot-badge {
    transform: scale(1.08);
    background: rgba(255, 255, 255, 0.96);
}
.derma-cc-caption {
    min-width: 0;
    opacity: 0.92;
    transform: translateY(2px);
    transition: opacity 0.3s ease, transform 0.3s cubic-bezier(0.22, 1, 0.36, 1);
}
.derma-cc-card.is-hovered .derma-cc-caption {
    opacity: 1;
    transform: translateY(0);
}
.derma-cc-tag {
    font-size: 0.56rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: rgba(250, 247, 242, 0.88);
    line-height: 1.1;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.derma-cc-label {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 0.88rem;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.12;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    text-shadow: 0 1px 6px rgba(21, 6, 4, 0.35);
}

/* Entrance animation for carousel */
@keyframes dermaCarouselRise {
    0% { opacity: 0; transform: translateY(22px) scale(0.985); }
    100% { opacity: 1; transform: translateY(0) scale(1); }
}
.derma-carousel-section.is-visible .derma-carousel-breakout,
.derma-carousel-section:not(.is-pending) .derma-carousel-breakout {
    animation: dermaCarouselRise 0.85s cubic-bezier(0.22, 1, 0.36, 1) 0.12s both;
}

@media (max-width: 820px) {
    .derma-carousel-viewport {
        height: 260px;
    }
    .derma-carousel-head {
        padding: 0 0.15rem 0.45rem 0.15rem;
    }
    .derma-cc-tag {
        font-size: 0.5rem;
    }
    .derma-cc-label {
        font-size: 0.78rem;
    }
    .derma-cc-dot-badge {
        width: 20px;
        height: 20px;
    }
    .derma-carousel-stage[data-ready="false"] .derma-cc-card {
        flex: 0 0 138px;
        height: 210px;
    }
}

@media (max-width: 520px) {
    .derma-carousel-viewport {
        height: 244px;
    }
    .derma-carousel-hint {
        font-size: 0.68rem;
    }
}

@media (prefers-reduced-motion: reduce) {
    .derma-carousel-section .derma-carousel-breakout,
    .derma-cc-card,
    .derma-cc-img,
    .derma-cc-scrim,
    .derma-cc-dot-badge,
    .derma-cc-caption {
        animation: none !important;
        transition: none !important;
    }
}
</style>"""

_CAROUSEL_CTRL_HTML = """<span class="derma-carousel-ctrl-anchor" aria-hidden="true"></span>"""

_CAROUSEL_CTRL_JS = r"""
const GLOBAL_KEY = '__dermaSkincareCarousel';
const SECTION_ID = 'derma-curved-carousel';
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function buildRoundedQuadPath(w, boxH, hL, hR, radius) {
  const topL = (boxH - hL) * 0.5;
  const botL = (boxH + hL) * 0.5;
  const topR = (boxH - hR) * 0.5;
  const botR = (boxH + hR) * 0.5;

  const p0 = [0, topL];
  const p1 = [w, topR];
  const p2 = [w, botR];
  const p3 = [0, botL];

  const lenTop = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
  const lenBot = Math.hypot(p2[0] - p3[0], p2[1] - p3[1]);
  const r = clamp(radius, 2, Math.min(w * 0.22, hL * 0.22, hR * 0.22, lenTop * 0.35, lenBot * 0.35));

  const ptAlong = (a, b, dist) => {
    const len = Math.max(0.001, Math.hypot(b[0] - a[0], b[1] - a[1]));
    const t = dist / len;
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  };

  const f = n => n.toFixed(2);
  const t0 = ptAlong(p0, p1, r);
  const t1 = ptAlong(p1, p0, r);
  const r0 = ptAlong(p1, p2, r);
  const r1 = ptAlong(p2, p1, r);
  const b0 = ptAlong(p2, p3, r);
  const b1 = ptAlong(p3, p2, r);
  const l0 = ptAlong(p3, p0, r);
  const l1 = ptAlong(p0, p3, r);

  return `path('M ${f(t0[0])} ${f(t0[1])} L ${f(t1[0])} ${f(t1[1])} Q ${f(p1[0])} ${f(p1[1])} ${f(r0[0])} ${f(r0[1])} L ${f(r1[0])} ${f(r1[1])} Q ${f(p2[0])} ${f(p2[1])} ${f(b0[0])} ${f(b0[1])} L ${f(b1[0])} ${f(b1[1])} Q ${f(p3[0])} ${f(p3[1])} ${f(l0[0])} ${f(l0[1])} L ${f(l1[0])} ${f(l1[1])} Q ${f(p0[0])} ${f(p0[1])} ${f(t0[0])} ${f(t0[1])} Z')`;
}

export default function(component) {
  const payload = component?.data || {};
  const fallbackUri = String(payload.fallbackUri || '');

  const existing = window[GLOBAL_KEY];
  if (existing && typeof existing.destroy === 'function') {
    existing.destroy();
  }

  let alive = true;
  let initTimer = 0;
  let raf = 0;
  let stage = null;
  let viewport = null;
  let cards = [];
  let resizeObserver = null;
  let intersection = null;
  let boundCleanups = [];

  const bind = (target, type, handler, opts) => {
    target.addEventListener(type, handler, opts);
    boundCleanups.push(() => target.removeEventListener(type, handler, opts));
  };

  const attach = () => {
    if (!alive) return;
    const section = document.getElementById(SECTION_ID);
    if (!section) {
      initTimer = window.setTimeout(attach, 60);
      return;
    }
    viewport = section.querySelector('.derma-carousel-viewport');
    stage = section.querySelector('.derma-carousel-stage');
    if (!viewport || !stage) return;

    cards = Array.from(stage.querySelectorAll('.derma-cc-card'));
    if (!cards.length) return;

    const clips = cards.map(c => c.querySelector('.derma-cc-clip'));
    const imgs = cards.map(c => c.querySelector('img'));

    // Attach resilient image error fallback listeners
    imgs.forEach(img => {
      if (!img) return;
      const onErr = () => {
        if (img.dataset.fallbackUsed === '1' || !fallbackUri) return;
        img.dataset.fallbackUsed = '1';
        img.src = fallbackUri;
      };
      bind(img, 'error', onErr);
      if (img.complete && img.naturalWidth === 0) onErr();
    });

    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
    const N = cards.length;
    const state = {
      width: 1200,
      height: 360,
      u: 0.85,
      pitch: 166,
      totalW: 1660,
      scroll: 0,
      momentum: 0,
      autoFactor: 1,
      dragging: false,
      pointerId: null,
      lastX: 0,
      lastTime: 0,
      dragVel: 0,
      hoveredIndex: -1,
      visible: true,
      lastFrame: 0,
    };

    const computeMetrics = () => {
      const vw = Math.max(300, viewport.clientWidth || window.innerWidth || 1200);
      let u;
      let bandH;
      let heightBoost;
      if (vw <= 520) {
        u = clamp(vw / 640, 0.54, 0.76);
        bandH = Math.round(clamp(390 * u, 230, 256));
        heightBoost = 54;
      } else if (vw <= 820) {
        u = clamp(vw / 980, 0.60, 0.82);
        bandH = Math.round(clamp(405 * u, 262, 316));
        heightBoost = 72;
      } else {
        u = clamp(vw / 1440, 0.62, 1.04);
        bandH = Math.round(clamp(416 * u, 276, 408));
        heightBoost = 92;
      }
      state.width = vw;
      state.height = bandH;
      state.u = u;
      state.heightBoost = heightBoost;
      state.pitch = 196 * u;
      state.totalW = N * state.pitch;
      viewport.style.height = bandH + 'px';
    };

    const layoutCards = () => {
      const { width, height, u, pitch, totalW, scroll, hoveredIndex } = state;
      const heightBoost = state.heightBoost || 92;
      const maxCardH = Math.max(120, height - 20);
      const cx = width * 0.5;
      const centerY = height * 0.5 + 2 * u;
      const halfSpan = Math.max(width * 0.5, 260);
      const halfTotal = totalW * 0.5;

      for (let i = 0; i < N; i++) {
        let t = (i * pitch + scroll) % totalW;
        if (t > halfTotal) t -= totalW;
        if (t < -halfTotal) t += totalW;

        const dRaw = Math.abs(t) / halfSpan;
        const d = Math.min(dRaw, 1.28);
        const isHovered = i === hoveredIndex && !state.dragging && !reduce;

        const w = (170 + 48 * d * d) * u;
        const pushedX = cx + t * (1 + 0.083 * Math.pow(Math.min(dRaw, 1.38), 2));

        const xL = pushedX - w * 0.5;
        const xR = pushedX + w * 0.5;
        const qL = Math.min(Math.abs(xL - cx) / halfSpan, 1.25);
        const qR = Math.min(Math.abs(xR - cx) / halfSpan, 1.25);

        const hL = Math.min(maxCardH, (280 + heightBoost * Math.pow(qL, 2.6)) * u);
        const hR = Math.min(maxCardH, (280 + heightBoost * Math.pow(qR, 2.6)) * u);
        const boxH = Math.max(hL, hR);
        const yCenter = centerY - 12 * d * d * u;

        const card = cards[i];
        const clip = clips[i];

        const offscreen = xR < -w * 0.8 || xL > width + w * 0.8;
        if (offscreen) {
          card.style.visibility = 'hidden';
          continue;
        }
        card.style.visibility = 'visible';

        const hoverScale = isHovered ? 1.032 : 1;
        const hoverLift = isHovered ? -5 * u : 0;
        const tx = pushedX - w * 0.5;
        const ty = yCenter - boxH * 0.5 + hoverLift;

        card.style.width = w.toFixed(2) + 'px';
        card.style.height = boxH.toFixed(2) + 'px';
        card.style.transform = `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${hoverScale})`;
        card.style.zIndex = String(isHovered ? 40 : Math.max(1, Math.round(25 - d * 10)));

        if (clip) {
          const r = 15 * u;
          clip.style.clipPath = buildRoundedQuadPath(w, boxH, hL, hR, r);
          clip.style.webkitClipPath = clip.style.clipPath;
        }
      }
    };

    const tick = now => {
      raf = 0;
      if (!alive || !state.visible || document.hidden) return;
      const dt = state.lastFrame ? clamp((now - state.lastFrame) / 1000, 0.001, 0.05) : 1 / 60;
      state.lastFrame = now;

      if (!state.dragging) {
        // Momentum decay ~95% per second (exp(-3.0 * 1) ~= 0.05)
        if (Math.abs(state.momentum) > 0.35) {
          state.scroll += state.momentum * dt;
          state.momentum *= Math.exp(-3.0 * dt);
        } else {
          state.momentum = 0;
        }

        if (!reduce) {
          // Smoothly blend auto-scroll speed (slower when hovering a card to admire it)
          const targetFactor = state.hoveredIndex >= 0 ? 0.18 : 1.0;
          state.autoFactor += (targetFactor - state.autoFactor) * Math.min(1, dt * 4.5);
          const baseSpeed = 48 * state.u; // ~48u/sec right -> left
          state.scroll -= baseSpeed * state.autoFactor * dt;
        }
      }

      // Wrap scroll offset safely to avoid floating-point drift over long sessions
      if (state.totalW > 0) {
        state.scroll = ((state.scroll % state.totalW) + state.totalW) % state.totalW;
      }

      layoutCards();

      if (!reduce || state.dragging || Math.abs(state.momentum) > 0.35) {
        raf = requestAnimationFrame(tick);
      } else {
        state.lastFrame = 0;
      }
    };

    const wake = () => {
      if (!alive || !state.visible || document.hidden) return;
      if (!raf) raf = requestAnimationFrame(tick);
    };

    const onPointerDown = e => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      state.dragging = true;
      state.pointerId = e.pointerId;
      state.lastX = e.clientX;
      state.lastTime = performance.now();
      state.dragVel = 0;
      state.momentum = 0;
      viewport.classList.add('is-dragging');
      try { viewport.setPointerCapture(e.pointerId); } catch (_) {}
      wake();
    };

    const onPointerMove = e => {
      if (!state.dragging || e.pointerId !== state.pointerId) return;
      const now = performance.now();
      const dx = e.clientX - state.lastX;
      const dt = Math.max(0.004, (now - state.lastTime) / 1000);
      state.lastX = e.clientX;
      state.lastTime = now;
      state.scroll += dx;
      const instVel = dx / dt;
      state.dragVel = state.dragVel * 0.55 + clamp(instVel, -2400, 2400) * 0.45;
      layoutCards();
    };

    const endDrag = e => {
      if (!state.dragging) return;
      if (e && e.pointerId !== undefined && e.pointerId !== state.pointerId) return;
      state.dragging = false;
      state.momentum = state.dragVel;
      state.dragVel = 0;
      if (state.pointerId !== null) {
        try { viewport.releasePointerCapture(state.pointerId); } catch (_) {}
        state.pointerId = null;
      }
      viewport.classList.remove('is-dragging');
      wake();
    };

    const onKeyDown = e => {
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        state.momentum = 520 * state.u;
        wake();
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        state.momentum = -520 * state.u;
        wake();
      }
    };

    cards.forEach((card, idx) => {
      bind(card, 'pointerenter', e => {
        if (e.pointerType !== 'mouse') return;
        state.hoveredIndex = idx;
        card.classList.add('is-hovered');
        wake();
      });
      bind(card, 'pointerleave', () => {
        if (state.hoveredIndex === idx) state.hoveredIndex = -1;
        card.classList.remove('is-hovered');
        wake();
      });
    });

    bind(viewport, 'pointerdown', onPointerDown);
    bind(viewport, 'pointermove', onPointerMove);
    bind(viewport, 'pointerup', endDrag);
    bind(viewport, 'pointercancel', endDrag);
    bind(viewport, 'keydown', onKeyDown);
    bind(document, 'visibilitychange', () => {
      state.lastFrame = 0;
      wake();
    });

    resizeObserver = new ResizeObserver(() => {
      computeMetrics();
      layoutCards();
    });
    resizeObserver.observe(viewport);

    intersection = new IntersectionObserver(entries => {
      state.visible = entries.some(entry => entry.isIntersecting);
      if (state.visible) {
        state.lastFrame = 0;
        wake();
      }
    }, { threshold: 0.02 });
    intersection.observe(section);

    computeMetrics();
    stage.setAttribute('data-ready', 'true');
    // Offset slightly so card 3/4 sits harmoniously centered on first paint
    state.scroll = state.pitch * 0.5;
    layoutCards();
    wake();
  };

  attach();

  const controller = {
    destroy: () => {
      if (!alive) return;
      alive = false;
      window.clearTimeout(initTimer);
      cancelAnimationFrame(raf);
      raf = 0;
      if (resizeObserver) resizeObserver.disconnect();
      if (intersection) intersection.disconnect();
      boundCleanups.forEach(fn => fn());
      boundCleanups = [];
      if (window[GLOBAL_KEY] === controller) delete window[GLOBAL_KEY];
    },
  };

  window[GLOBAL_KEY] = controller;
  return () => {
    if (window[GLOBAL_KEY] === controller) controller.destroy();
  };
}
"""

_CAROUSEL_COMPONENT = st.components.v2.component(
    "dermaai_skincare_carousel",
    html=_CAROUSEL_CTRL_HTML,
    js=_CAROUSEL_CTRL_JS,
    isolate_styles=True,
)


def _resolve_card_uri(filename: str, fallback_uri: str) -> str:
    """Resolve a local carousel image URI with a guaranteed fallback if missing."""
    uri = get_image_data_uri(filename)
    return uri if uri else fallback_uri


def render_skincare_carousel() -> None:
    """Render the Reelmark-inspired curved skincare image carousel on the DermaAI homepage."""
    fallback_uri = get_image_data_uri("botanical_ritual.jpg") or get_image_data_uri("product_serum.jpg")

    cards_html: list[str] = []
    for item in CAROUSEL_ITEMS:
        img_uri = _resolve_card_uri(item["file"], fallback_uri)
        alt_text = html.escape(item["alt"])
        label = html.escape(item["label"])
        tag = html.escape(item["tag"])
        cards_html.append(
            f'<figure class="derma-cc-card" aria-label="{label}">'
            f'<div class="derma-cc-clip">'
            f'<img class="derma-cc-img" src="{img_uri}" alt="{alt_text}" loading="lazy" decoding="async" draggable="false" />'
            f'<div class="derma-cc-scrim" aria-hidden="true"></div>'
            f'<div class="derma-cc-ring" aria-hidden="true"></div>'
            f'<figcaption class="derma-cc-meta">'
            f'<span class="derma-cc-dot-badge" aria-hidden="true">'
            f'<svg width="11" height="11" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
            f'<path d="M12 3C12 3 17 8.8 17 13.2C17 16.4 14.8 19 12 19C9.2 19 7 16.4 7 13.2C7 8.8 12 3 12 3Z" stroke="#5E8068" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</svg>'
            f'</span>'
            f'<span class="derma-cc-caption">'
            f'<span class="derma-cc-tag" style="display:block;">{tag}</span>'
            f'<span class="derma-cc-label" style="display:block;">{label}</span>'
            f'</span>'
            f'</figcaption>'
            f'</div>'
            f'</figure>'
        )

    st.markdown(_CAROUSEL_CSS, unsafe_allow_html=True)
    st.html(
        f'<section id="derma-curved-carousel" class="derma-carousel-section derma-reveal" '
        f'aria-roledescription="carousel" aria-label="Curated skincare photography carousel">'
        f'<div class="derma-carousel-head">'
        f'<span class="derma-carousel-kicker"><span class="derma-carousel-kicker-dot" aria-hidden="true"></span>'
        f'Curated Skincare Rituals</span>'
        f'<span class="derma-carousel-hint" aria-hidden="true">'
        f'<span class="derma-carousel-hint-arrows">&lsaquo;&rsaquo;</span> Drag to explore</span>'
        f'</div>'
        f'<div class="derma-carousel-breakout">'
        f'<div class="derma-carousel-viewport" tabindex="0" '
        f'aria-label="Scrollable skincare gallery. Use arrow keys or drag horizontally to browse.">'
        f'<div class="derma-carousel-fade-left" aria-hidden="true"></div>'
        f'<div class="derma-carousel-stage" data-ready="false">'
        f'{"".join(cards_html)}'
        f'</div>'
        f'<div class="derma-carousel-fade-right" aria-hidden="true"></div>'
        f'</div>'
        f'</div>'
        f'</section>'
    )
    _CAROUSEL_COMPONENT(
        data={"fallbackUri": fallback_uri},
        key="derma_skincare_carousel",
        width="content",
        height="content",
    )
