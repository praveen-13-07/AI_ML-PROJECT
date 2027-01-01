"""React Bits FallingText (Matter.js) integration for the DermaAI dashboard welcome banner."""

from pathlib import Path
from typing import Any

import streamlit as st

_MATTER_JS_PATH = Path(__file__).resolve().parent / "assets" / "js" / "matter.min.js"
_MATTER_JS_SOURCE = _MATTER_JS_PATH.read_text(encoding="utf-8")

DEFAULT_FALLING_TEXT_CONFIG: dict[str, Any] = {
    "trigger": "hover",
    "variant": "text",
    "split": "words",
    "order": "sequence",
    "stagger": 0.05,
    "gravity": 1,
    "bounciness": 0.2,
    "scatter": 0.3,
    "draggable": False,
    "mouseConstraintStiffness": 0.2,
    "cursorPush": 0.5,
    "restoreDelay": 1.5,
    "accentColor": "#A95E55",
    "backgroundColor": "transparent",
    "wireframes": False,
}

# Per-page photograph-matched editorial banner palettes (seamless feathered full-banner design)
PAGE_BANNER_THEMES: dict[str, dict[str, str]] = {
    "derma_dashboard_welcome_banner": {
        "bg": "#E6DCCE",
        "border": "#D8CBB8",
        "accent": "#6E4F3E",
        "imgPos": "center 24%",
    },
    "derma_banner_ai_chatbot": {
        "bg": "#E7DDD0",
        "border": "#D8CBBA",
        "accent": "#58705C",
        "imgPos": "58% 48%",
    },
    "derma_banner_skin_analysis": {
        "bg": "#ECDDD1",
        "border": "#DECBC0",
        "accent": "#8F5847",
        "imgPos": "center 40%",
    },
    "derma_banner_analysis_results": {
        "bg": "#EAE3D7",
        "border": "#DBD1C2",
        "accent": "#765E4B",
        "imgPos": "58% 24%",
    },
    "derma_banner_progress_tracker": {
        "bg": "#E8D8CC",
        "border": "#DAC5B6",
        "accent": "#885345",
        "imgPos": "46% 42%",
    },
    "derma_banner_skin_profile": {
        "bg": "#EDE0DA",
        "border": "#DFCEC7",
        "accent": "#945658",
        "imgPos": "48% 30%",
    },
    "derma_banner_recommendations": {
        "bg": "#E4E5DD",
        "border": "#D1D4C7",
        "accent": "#4D6B56",
        "imgPos": "center 30%",
    },
    "derma_banner_skincare_routine": {
        "bg": "#ECDCD8",
        "border": "#DFC9C3",
        "accent": "#974B4E",
        "imgPos": "52% 46%",
    },
    "derma_banner_ingredient_explorer": {
        "bg": "#E3E8DC",
        "border": "#CED6C4",
        "accent": "#46684C",
        "imgPos": "center 48%",
    },
}

_DEFAULT_BANNER_THEME = PAGE_BANNER_THEMES["derma_dashboard_welcome_banner"]

_FALLING_BANNER_HTML = """<div class="nue-page-banner">
  <img class="nue-page-banner-img" alt="" />
  <div class="nue-page-banner-scrim" aria-hidden="true"></div>
  <div class="nue-page-banner-copy" data-falling-stage>
    <div class="falling-text falling-text--banner derma-eyebrow" data-ft-block="eyebrow" data-trigger="hover">
      <div class="falling-text__text"></div>
    </div>
    <h1 class="falling-text falling-text--banner derma-page-title" data-ft-block="title" data-trigger="hover">
      <div class="falling-text__text"></div>
    </h1>
    <div class="falling-text falling-text--banner derma-page-sub" data-ft-block="subtitle" data-trigger="hover">
      <div class="falling-text__text"></div>
    </div>
  </div>
</div>"""

_FALLING_BANNER_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.nue-page-banner {
  position: relative;
  display: flex;
  align-items: center;
  min-height: clamp(300px, 22vw, 330px);
  background: radial-gradient(75% 120% at 14% 18%, color-mix(in srgb, var(--ft-bg, #E6DCCE) 88%, #FFFFFF) 0%, var(--ft-bg, #E6DCCE) 62%, color-mix(in srgb, var(--ft-bg, #E6DCCE) 96%, #000000) 100%);
  border: 1px solid var(--ft-border, #DCCBC0);
  border-radius: 22px;
  overflow: hidden;
  margin-bottom: 0;
  box-shadow: 0 8px 24px rgba(64, 48, 43, 0.065);
  width: 100%;
  box-sizing: border-box;
}

/* Seamless feathered editorial photograph filling right banner area into matched tone */
.nue-page-banner-img {
  position: absolute;
  top: 0;
  right: 0;
  width: min(52%, 740px);
  height: 100%;
  object-fit: cover;
  object-position: var(--ft-img-pos, center 24%);
  display: block;
  z-index: 0;
  pointer-events: none;
  -webkit-mask-image: linear-gradient(90deg, transparent 0%, rgba(0, 0, 0, 0.25) 14%, rgba(0, 0, 0, 0.8) 30%, #000 46%, #000 100%);
  mask-image: linear-gradient(90deg, transparent 0%, rgba(0, 0, 0, 0.25) 14%, rgba(0, 0, 0, 0.8) 30%, #000 46%, #000 100%);
}

.nue-page-banner-scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background: linear-gradient(
    90deg,
    color-mix(in srgb, var(--ft-bg, #E6DCCE) 100%, transparent) 0%,
    color-mix(in srgb, var(--ft-bg, #E6DCCE) 96%, transparent) 44%,
    color-mix(in srgb, var(--ft-bg, #E6DCCE) 64%, transparent) 54%,
    color-mix(in srgb, var(--ft-bg, #E6DCCE) 16%, transparent) 64%,
    transparent 74%
  );
}

.nue-page-banner-copy {
  position: relative;
  z-index: 2;
  padding: 1.5rem 2.15rem;
  min-width: 0;
  width: min(64%, 720px);
  min-height: clamp(300px, 22vw, 330px);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  justify-content: center;
  overflow: hidden;
}

/* Refined editorial serif & crisp sans typography matching reference */
.derma-eyebrow {
  color: var(--ft-accent, #6E4F3E);
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 0.69rem;
  font-weight: 600;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  line-height: 1.35;
  margin: 0 0 0.45rem 0;
  opacity: 0.92;
}

.derma-page-title {
  margin: 0 0 0.45rem 0;
  font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif;
  font-size: clamp(2rem, 3vw, 2.55rem);
  font-weight: 400;
  color: #40302B;
  letter-spacing: -0.025em;
  line-height: 1.07;
}

.derma-page-sub {
  margin: 0;
  max-width: 520px;
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 0.93rem;
  font-weight: 400;
  color: #65534B;
  line-height: 1.52;
}

@media (max-width: 800px) {
  .nue-page-banner {
    min-height: 260px;
  }
  .nue-page-banner-img {
    width: 100%;
    opacity: 0.52;
    -webkit-mask-image: linear-gradient(90deg, rgba(0, 0, 0, 0.25) 0%, rgba(0, 0, 0, 0.65) 55%, #000 100%);
    mask-image: linear-gradient(90deg, rgba(0, 0, 0, 0.25) 0%, rgba(0, 0, 0, 0.65) 55%, #000 100%);
  }
  .nue-page-banner-scrim {
    background: linear-gradient(
      90deg,
      color-mix(in srgb, var(--ft-bg, #E6DCCE) 92%, transparent) 0%,
      color-mix(in srgb, var(--ft-bg, #E6DCCE) 76%, transparent) 62%,
      color-mix(in srgb, var(--ft-bg, #E6DCCE) 42%, transparent) 100%
    );
  }
  .nue-page-banner-copy {
    width: 100%;
    max-width: 100%;
    min-height: 260px;
    padding: 1.75rem 1.45rem;
  }
  .derma-page-title {
    font-size: clamp(1.85rem, 6vw, 2.25rem);
  }
}

@media (max-width: 480px) {
  .nue-page-banner {
    min-height: 230px;
    border-radius: 18px;
  }
  .nue-page-banner-copy {
    min-height: 230px;
    padding: 1.35rem 1.1rem;
  }
  .derma-page-title {
    font-size: clamp(1.5rem, 6.8vw, 1.9rem);
    overflow-wrap: break-word;
  }
  .derma-page-sub {
    font-size: 0.85rem;
    line-height: 1.48;
  }
  .falling-text--banner {
    max-width: 100%;
    overflow-wrap: break-word;
  }
  .falling-text--banner .falling-text__piece {
    max-width: 100%;
    white-space: normal;
  }
}

@media (hover: none), (pointer: coarse) {
  .nue-page-banner-copy {
    touch-action: manipulation;
    cursor: pointer;
  }
}

@media (max-width: 374px) {
  .nue-page-banner {
    min-height: 210px;
  }
  .nue-page-banner-copy {
    min-height: 210px;
    padding: 1.15rem 0.9rem;
  }
  .derma-page-title {
    font-size: 1.42rem;
  }
  .derma-page-sub {
    font-size: 0.82rem;
  }
}

/* React Bits FallingText CSS (adapted cleanly for left-aligned banner blocks) */
.falling-text {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  overflow: hidden;
  box-sizing: border-box;
  user-select: none;
  -webkit-user-select: none;
  -webkit-tap-highlight-color: transparent;
}

.falling-text--banner {
  position: static;
  display: block;
  width: 100%;
  height: auto;
  overflow: visible;
}

.falling-text[data-trigger='click']:not([data-phase]) {
  cursor: pointer;
}

.falling-text__text {
  max-width: 100%;
  padding: 1em;
  box-sizing: border-box;
  line-height: 1.4;
  text-align: center;
  text-wrap: balance;
}

.falling-text--banner .falling-text__text {
  padding: 0;
  line-height: inherit;
  text-align: left;
  text-wrap: normal;
}

.falling-text__group {
  white-space: nowrap;
}

.falling-text__piece {
  display: inline-block;
  white-space: pre;
}

.falling-text__piece[data-highlight] {
  color: var(--falling-text-accent);
  font-weight: 600;
}

.falling-text[data-phase] .falling-text__piece {
  will-change: transform;
}

.falling-text--wireframes .falling-text__piece {
  outline: 1px solid currentColor;
  outline-offset: -1px;
}
"""

_FALLING_BANNER_JS_TEMPLATE = r"""
const Matter = (() => {
  if (typeof window !== 'undefined' && window.Matter) return window.Matter;
  const fakeModule = { exports: {} };
  ((module, exports) => {
    __MATTER_JS__
  })(fakeModule, fakeModule.exports);
  if (typeof window !== 'undefined') window.Matter = fakeModule.exports;
  return fakeModule.exports;
})();

const STEP = 1000 / 120;
const WALL = 400;
const SPRING =
  'linear(0, 0.0603, 0.2033, 0.3821, 0.5633, 0.7258, 0.8584, 0.9574, 1.0242, 1.0634, 1.0809, 1.0828, 1.0747, 1.0613, 1.046, 1.0313, 1.0186, 1.0085, 1.0012, 0.9965, 0.994, 0.9931, 0.9933, 0.9941, 0.9953, 0.9966, 0.9978, 0.9988, 1)';

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

const springEase = () =>
  typeof CSS !== 'undefined' && CSS.supports?.('transition-timing-function', 'linear(0, 1)')
    ? SPRING
    : 'cubic-bezier(0.34, 1.4, 0.64, 1)';

const instanceStore = new WeakMap();

export default function(component) {
  const { data, parentElement } = component;
  const stage = parentElement.querySelector('[data-falling-stage]');
  const banner = parentElement.querySelector('.nue-page-banner');
  const img = parentElement.querySelector('.nue-page-banner-img');
  if (!stage || !img || !data) return;

  if (banner && data.theme) {
    if (data.theme.bg) banner.style.setProperty('--ft-bg', data.theme.bg);
    if (data.theme.border) banner.style.setProperty('--ft-border', data.theme.border);
    if (data.theme.accent) banner.style.setProperty('--ft-accent', data.theme.accent);
    if (data.theme.imgPos) banner.style.setProperty('--ft-img-pos', data.theme.imgPos);
  }

  const eyebrowEl = stage.querySelector('[data-ft-block="eyebrow"]');
  const titleEl = stage.querySelector('[data-ft-block="title"]');
  const subEl = stage.querySelector('[data-ft-block="subtitle"]');
  if (!eyebrowEl || !titleEl || !subEl) return;

  const cfg = data.config || {};
  const settings = {
    trigger: cfg.trigger || 'hover',
    variant: cfg.variant || 'text',
    split: cfg.split || 'words',
    order: cfg.order || 'sequence',
    stagger: cfg.stagger ?? 0.05,
    gravity: cfg.gravity ?? 1,
    bounciness: cfg.bounciness ?? 0.2,
    scatter: cfg.scatter ?? 0.3,
    draggable: !!cfg.draggable,
    mouseConstraintStiffness: cfg.mouseConstraintStiffness ?? 0.2,
    cursorPush: cfg.cursorPush ?? 0.5,
    restoreDelay: cfg.restoreDelay ?? 1.5,
    accentColor: cfg.accentColor || '#C05252',
    backgroundColor: cfg.backgroundColor || 'transparent',
    wireframes: !!cfg.wireframes,
  };

  let ctrl = instanceStore.get(stage);

  const populateBlock = (hostEl, textValue) => {
    const textWrap = hostEl.querySelector('.falling-text__text');
    if (!textWrap) return;
    hostEl.style.setProperty('--falling-text-accent', settings.accentColor);
    hostEl.style.background = settings.backgroundColor;
    hostEl.dataset.trigger = settings.trigger;
    if (settings.wireframes) hostEl.classList.add('falling-text--wireframes');
    else hostEl.classList.remove('falling-text--wireframes');

    textWrap.innerHTML = '';
    const words = String(textValue || '').split(/\s+/).filter(Boolean);
    words.forEach((word, index) => {
      if (index > 0) textWrap.appendChild(document.createTextNode(' '));
      if (settings.split === 'letters') {
        const grp = document.createElement('span');
        grp.className = 'falling-text__group';
        [...word].forEach(ch => {
          const piece = document.createElement('span');
          piece.className = 'falling-text__piece';
          piece.setAttribute('data-piece', '');
          piece.textContent = ch;
          grp.appendChild(piece);
        });
        textWrap.appendChild(grp);
      } else {
        const piece = document.createElement('span');
        piece.className = 'falling-text__piece';
        piece.setAttribute('data-piece', '');
        piece.textContent = word;
        textWrap.appendChild(piece);
      }
    });
  };

  const nextSignature = `${data.eyebrow || ''}\0${data.title || ''}\0${data.subtitle || ''}\0${data.imageUri || ''}`;

  if (!ctrl) {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const blocks = [eyebrowEl, titleEl, subEl];
    const blockTexts = blocks.map(el => el.querySelector('.falling-text__text'));

    ctrl = {
      signature: '',
      settings,
      phase: 'idle',
      engine: null,
      pieces: [],
      walls: [],
      raf: 0,
      last: 0,
      clock: 0,
      accumulator: 0,
      quietSince: null,
      inside: false,
      visible: true,
      lastBounciness: null,
      pointer: { x: 0, y: 0, vx: 0, vy: 0, time: 0 },
    };
    instanceStore.set(stage, ctrl);

    const local = event => {
      const box = stage.getBoundingClientRect();
      return { x: event.clientX - box.left - stage.clientLeft, y: event.clientY - box.top - stage.clientTop };
    };

    const placeWalls = () => {
      if (!ctrl.engine) return;
      const width = stage.clientWidth;
      const height = stage.clientHeight;
      const [floor, left, right, ceiling] = ctrl.walls;
      Matter.Body.setPosition(floor, { x: width / 2, y: height + WALL / 2 });
      Matter.Body.setPosition(left, { x: -WALL / 2, y: height / 2 });
      Matter.Body.setPosition(right, { x: width + WALL / 2, y: height / 2 });
      Matter.Body.setPosition(ceiling, { x: width / 2, y: -WALL / 2 });
      ctrl.pieces.forEach(piece => Matter.Sleeping.set(piece.body, false));
    };

    const draw = alpha => {
      for (const piece of ctrl.pieces) {
        const { body } = piece;
        const x = piece.px + (body.position.x - piece.px) * alpha;
        const y = piece.py + (body.position.y - piece.py) * alpha;
        const angle = piece.pa + (body.angle - piece.pa) * alpha;
        if (Math.abs(x - piece.dx) < 0.01 && Math.abs(y - piece.dy) < 0.01 && Math.abs(angle - piece.da) < 0.0001) {
          continue;
        }
        piece.dx = x;
        piece.dy = y;
        piece.da = angle;
        piece.element.style.transform = `translate3d(${(x - piece.w / 2).toFixed(2)}px, ${(y - piece.h / 2).toFixed(2)}px, 0) rotate(${angle.toFixed(4)}rad)`;
      }
    };

    const release = piece => {
      const s = ctrl.settings;
      piece.released = true;
      Matter.Body.setStatic(piece.body, false);
      Matter.Sleeping.set(piece.body, false);
      const kick = clamp(s.scatter, 0, 1) * (piece.knocked ? 0.4 : 1);
      Matter.Body.setVelocity(piece.body, { x: (Math.random() - 0.5) * 6 * kick, y: -Math.random() * 2.5 * kick });
      Matter.Body.setAngularVelocity(piece.body, (Math.random() - 0.5) * 0.12 * kick);
    };

    const reset = () => {
      cancelAnimationFrame(ctrl.raf);
      ctrl.raf = 0;
      if (ctrl.engine) {
        Matter.Composite.clear(ctrl.engine.world, false);
        Matter.Engine.clear(ctrl.engine);
      }
      ctrl.engine = null;
      for (const piece of ctrl.pieces) {
        piece.element.getAnimations().forEach(animation => animation.cancel());
        piece.element.style.position = '';
        piece.element.style.left = '';
        piece.element.style.top = '';
        piece.element.style.width = '';
        piece.element.style.height = '';
        piece.element.style.margin = '';
        piece.element.style.transform = '';
      }
      ctrl.pieces = [];
      ctrl.walls = [];
      blockTexts.forEach(bt => {
        if (bt) {
          bt.style.minHeight = '';
          bt.style.minWidth = '';
        }
      });
      blocks.forEach(b => delete b.dataset.phase);
      ctrl.phase = 'idle';
      delete stage.dataset.phase;
    };

    const restore = () => {
      if (ctrl.phase !== 'falling') return;
      ctrl.phase = 'restoring';
      stage.dataset.phase = 'restoring';
      blocks.forEach(b => { b.dataset.phase = 'restoring'; });
      cancelAnimationFrame(ctrl.raf);
      ctrl.raf = 0;
      const easing = springEase();
      const ordered = [...ctrl.pieces].sort((a, b) => a.body.position.y - b.body.position.y);
      const animations = ordered.map((piece, index) => {
        const angle = Math.atan2(Math.sin(piece.body.angle), Math.cos(piece.body.angle));
        const from = `translate3d(${(piece.body.position.x - piece.w / 2).toFixed(2)}px, ${(piece.body.position.y - piece.h / 2).toFixed(2)}px, 0) rotate(${angle.toFixed(4)}rad)`;
        const to = `translate3d(${piece.x0}px, ${piece.y0}px, 0) rotate(0rad)`;
        piece.element.style.transform = to;
        return piece.element.animate([{ transform: from }, { transform: to }], {
          duration: 760,
          delay: Math.min(index * 14, 360),
          easing,
          fill: 'backwards',
        });
      });
      Promise.all(animations.map(animation => animation.finished.catch(() => null))).then(() => {
        if (ctrl.phase !== 'restoring') return;
        reset();
      });
    };

    const frame = now => {
      ctrl.raf = 0;
      if (!ctrl.engine || !ctrl.visible) return;
      const dt = Math.min(0.05, ctrl.last ? (now - ctrl.last) / 1000 : 1 / 60);
      ctrl.last = now;
      ctrl.clock += dt;
      const s = ctrl.settings;
      ctrl.engine.gravity.y = clamp(s.gravity, -3, 4) * 1.4;
      const bounce = clamp(s.bounciness, 0, 1);
      if (bounce !== ctrl.lastBounciness) {
        ctrl.lastBounciness = bounce;
        ctrl.pieces.forEach(piece => {
          piece.body.restitution = bounce;
        });
      }
      for (const piece of ctrl.pieces) {
        if (!piece.released && (ctrl.clock >= piece.at || piece.knocked)) release(piece);
      }
      ctrl.accumulator += dt * 1000;
      while (ctrl.accumulator >= STEP) {
        for (const piece of ctrl.pieces) {
          piece.px = piece.body.position.x;
          piece.py = piece.body.position.y;
          piece.pa = piece.body.angle;
        }
        Matter.Engine.update(ctrl.engine, STEP);
        ctrl.accumulator -= STEP;
      }
      draw(ctrl.accumulator / STEP);
      const settled = ctrl.pieces.every(piece => piece.released && (piece.body.isSleeping || piece.body.speed < 0.05));
      if (s.restoreDelay > 0 && settled && !ctrl.inside) {
        ctrl.quietSince ??= now;
        if (now - ctrl.quietSince > s.restoreDelay * 1000) {
          restore();
          return;
        }
      } else {
        ctrl.quietSince = null;
      }
      ctrl.raf = requestAnimationFrame(frame);
    };

    const wake = () => {
      if (!ctrl.raf && ctrl.engine && ctrl.visible) {
        ctrl.last = 0;
        ctrl.raf = requestAnimationFrame(frame);
      }
    };

    const fall = () => {
      if (ctrl.phase !== 'idle' || reduced) return;
      const s = ctrl.settings;
      const box = stage.getBoundingClientRect();
      const originX = box.left + stage.clientLeft;
      const originY = box.top + stage.clientTop;

      const blockEntries = blocks.map((b, blockIdx) => {
        const bt = blockTexts[blockIdx];
        const els = bt ? [...bt.querySelectorAll('[data-piece]')] : [];
        const rects = els.map(element => {
          const rect = element.getBoundingClientRect();
          return { x: rect.left - originX, y: rect.top - originY, w: rect.width, h: rect.height };
        });
        return { b, bt, els, rects };
      });

      const allPiecesCount = blockEntries.reduce((sum, entry) => sum + entry.els.length, 0);
      if (!allPiecesCount) return;

      blockEntries.forEach(({ bt }) => {
        if (bt) {
          bt.style.minHeight = `${bt.offsetHeight}px`;
          bt.style.minWidth = `${Math.min(bt.offsetWidth, stage.clientWidth)}px`;
        }
      });

      const world = Matter.Engine.create({ enableSleeping: true, positionIterations: 10, velocityIterations: 8 });
      world.gravity.y = clamp(s.gravity, -3, 4) * 1.4;
      ctrl.walls = [
        Matter.Bodies.rectangle(0, 0, 10000, WALL, { isStatic: true, friction: 0.8 }),
        Matter.Bodies.rectangle(0, 0, WALL, 10000, { isStatic: true, friction: 0.3 }),
        Matter.Bodies.rectangle(0, 0, WALL, 10000, { isStatic: true, friction: 0.3 }),
        Matter.Bodies.rectangle(0, 0, 10000, WALL, { isStatic: true, friction: 0.3 }),
      ];

      const createdPieces = [];
      let globalSeq = 0;

      blockEntries.forEach(({ els, rects }) => {
        const count = rects.length;
        if (!count) return;
        const center = rects.reduce((sum, rect) => sum + rect.x + rect.w / 2, 0) / count;
        const span = Math.max(1, ...rects.map(rect => Math.abs(rect.x + rect.w / 2 - center)));
        const shuffled = rects.map((_, idx) => idx).sort(() => Math.random() - 0.5);

        els.forEach((element, index) => {
          const rect = rects[index];
          const radius = Math.max(0, Math.min(4, rect.w / 2 - 1, rect.h / 2 - 1));
          const body = Matter.Bodies.rectangle(
            rect.x + rect.w / 2,
            rect.y + rect.h / 2,
            Math.max(2, rect.w - 1),
            Math.max(2, rect.h - 1),
            {
              chamfer: radius > 0.5 ? { radius } : undefined,
              restitution: clamp(s.bounciness, 0, 1),
              friction: 0.4,
              frictionStatic: 0.8,
              frictionAir: 0.012,
              density: 0.0015,
              slop: 0.02,
            }
          );
          Matter.Body.setStatic(body, true);
          const rank =
            s.order === 'random'
              ? shuffled.indexOf(index)
              : s.order === 'center'
                ? (Math.abs(rect.x + rect.w / 2 - center) / span) * (count - 1)
                : globalSeq;
          globalSeq++;

          element.style.position = 'absolute';
          element.style.left = '0';
          element.style.top = '0';
          element.style.width = `${rect.w}px`;
          element.style.height = `${rect.h}px`;
          element.style.margin = '0';
          element.style.transform = `translate3d(${rect.x}px, ${rect.y}px, 0)`;

          createdPieces.push({
            element,
            body,
            w: rect.w,
            h: rect.h,
            x0: rect.x,
            y0: rect.y,
            px: body.position.x,
            py: body.position.y,
            pa: 0,
            dx: body.position.x,
            dy: body.position.y,
            da: 0,
            at: s.order === 'together' ? 0 : rank * Math.max(0, s.stagger),
            released: false,
            knocked: false,
          });
        });
      });

      ctrl.pieces = createdPieces;
      Matter.Composite.add(world.world, [...ctrl.walls, ...ctrl.pieces.map(piece => piece.body)]);
      const byBody = new Map(ctrl.pieces.map(piece => [piece.body, piece]));
      Matter.Events.on(world, 'collisionStart', event => {
        const down = Math.sign(world.gravity.y) || 1;
        for (const pair of event.pairs) {
          const a = byBody.get(pair.bodyA);
          const b = byBody.get(pair.bodyB);
          if (!a || !b || a.released === b.released) continue;
          const [moving, still] = a.released ? [a, b] : [b, a];
          if ((still.body.position.y - moving.body.position.y) * down > still.h * 0.25) {
            still.knocked = true;
          }
        }
      });

      ctrl.engine = world;
      placeWalls();
      ctrl.phase = 'falling';
      stage.dataset.phase = 'falling';
      blocks.forEach(b => { b.dataset.phase = 'falling'; });
      ctrl.clock = 0;
      ctrl.accumulator = 0;
      ctrl.quietSince = null;
      ctrl.lastBounciness = clamp(s.bounciness, 0, 1);
      wake();
    };

    const onEnter = event => {
      if (event.pointerType !== 'mouse') return;
      ctrl.inside = true;
      if (ctrl.settings.trigger === 'hover') fall();
    };

    const onLeave = event => {
      if (event.pointerType !== 'mouse') return;
      ctrl.inside = false;
    };

    const onDown = event => {
      const point = local(event);
      ctrl.pointer.x = point.x;
      ctrl.pointer.y = point.y;
      ctrl.pointer.vx = 0;
      ctrl.pointer.vy = 0;
      ctrl.pointer.time = performance.now();
      ctrl.inside = true;
      if (ctrl.phase === 'idle') fall();
      else if (ctrl.phase === 'falling' && event.pointerType !== 'mouse') {
        // Gentle tap impulse so mobile users can also scatter settled words
        let touched = false;
        const push = clamp(ctrl.settings.cursorPush, 0, 2);
        for (const piece of ctrl.pieces) {
          if (!piece.released) continue;
          const { body } = piece;
          const dx = body.position.x - point.x;
          const dy = body.position.y - point.y;
          const reach = Math.max(piece.w, piece.h) / 2 + 48;
          const distance = Math.hypot(dx, dy);
          if (distance > reach) continue;
          const falloff = 1 - (distance / reach) ** 2;
          const kick = Math.min(12, Math.max(3, 8 * push * falloff));
          const nx = distance > 0.01 ? dx / distance : (Math.random() - 0.5);
          Matter.Sleeping.set(body, false);
          Matter.Body.setVelocity(body, {
            x: body.velocity.x + nx * kick * 0.65,
            y: body.velocity.y - kick,
          });
          Matter.Body.setAngularVelocity(body, body.angularVelocity + (Math.random() - 0.5) * 0.08 * push);
          touched = true;
        }
        if (touched) wake();
      }
    };

    const onUpOrCancel = event => {
      if (event.pointerType !== 'mouse') {
        ctrl.inside = false;
        ctrl.pointer.time = 0;
        ctrl.pointer.vx = 0;
        ctrl.pointer.vy = 0;
        if (ctrl.phase === 'falling') wake();
      }
    };

    const onClick = () => {
      if (ctrl.phase === 'idle') fall();
    };

    const onMove = event => {
      const point = local(event);
      const now = performance.now();
      const dt = Math.max(1, now - ctrl.pointer.time);
      if (ctrl.pointer.time && dt < 120) {
        const blend = Math.min(1, dt / 40);
        ctrl.pointer.vx += ((point.x - ctrl.pointer.x) / dt - ctrl.pointer.vx) * blend;
        ctrl.pointer.vy += ((point.y - ctrl.pointer.y) / dt - ctrl.pointer.vy) * blend;
      } else {
        ctrl.pointer.vx = 0;
        ctrl.pointer.vy = 0;
      }
      ctrl.pointer.x = point.x;
      ctrl.pointer.y = point.y;
      ctrl.pointer.time = now;
      if (event.pointerType === 'mouse') {
        ctrl.inside = true;
        if (ctrl.phase === 'idle' && ctrl.settings.trigger === 'hover') fall();
      }
      if (ctrl.phase !== 'falling') return;

      const push = clamp(ctrl.settings.cursorPush, 0, 2);
      const speed = Math.hypot(ctrl.pointer.vx, ctrl.pointer.vy);
      if (!push || speed < 0.35) return;
      let touched = false;
      for (const piece of ctrl.pieces) {
        if (!piece.released) continue;
        const { body } = piece;
        const reach = Math.max(piece.w, piece.h) / 2 + 18;
        const distance = Math.hypot(body.position.x - point.x, body.position.y - point.y);
        if (distance > reach) continue;
        if (now - (piece.pushed || 0) < 60) continue;
        piece.pushed = now;
        const falloff = 1 - (distance / reach) ** 2;
        const kick = Math.min(20, speed * push * falloff * 16);
        Matter.Sleeping.set(body, false);
        Matter.Body.setVelocity(body, {
          x: body.velocity.x + (ctrl.pointer.vx / speed) * kick,
          y: body.velocity.y + (ctrl.pointer.vy / speed) * kick - kick * 0.7,
        });
        Matter.Body.setAngularVelocity(body, body.angularVelocity + (Math.random() - 0.5) * 0.06 * push);
        touched = true;
      }
      if (touched) wake();
    };

    const observer =
      typeof IntersectionObserver === 'undefined'
        ? null
        : new IntersectionObserver(entries => {
            const entry = entries[entries.length - 1];
            ctrl.visible = entry.isIntersecting;
            if (ctrl.visible) wake();
          });
    observer?.observe(stage);

    let lastStageW = stage.clientWidth;
    const resizeObserver = new ResizeObserver(() => {
      const nextW = stage.clientWidth;
      if (ctrl.phase === 'falling') {
        if (Math.abs(nextW - lastStageW) > 36) {
          reset();
        } else {
          placeWalls();
          wake();
        }
      }
      lastStageW = nextW;
    });
    resizeObserver.observe(stage);

    stage.addEventListener('pointerenter', onEnter);
    stage.addEventListener('pointerleave', onLeave);
    stage.addEventListener('pointermove', onMove, { passive: true });
    stage.addEventListener('pointerdown', onDown, { passive: true });
    stage.addEventListener('pointerup', onUpOrCancel, { passive: true });
    stage.addEventListener('pointercancel', onUpOrCancel, { passive: true });
    stage.addEventListener('click', onClick);

    ctrl.reset = reset;
    ctrl.destroy = () => {
      observer?.disconnect();
      resizeObserver.disconnect();
      stage.removeEventListener('pointerenter', onEnter);
      stage.removeEventListener('pointerleave', onLeave);
      stage.removeEventListener('pointermove', onMove);
      stage.removeEventListener('pointerdown', onDown);
      stage.removeEventListener('pointerup', onUpOrCancel);
      stage.removeEventListener('pointercancel', onUpOrCancel);
      stage.removeEventListener('click', onClick);
      reset();
    };
  } else {
    ctrl.settings = settings;
  }

  if (ctrl.signature !== nextSignature) {
    ctrl.reset();
    ctrl.signature = nextSignature;
    populateBlock(eyebrowEl, data.eyebrow);
    populateBlock(titleEl, data.title);
    populateBlock(subEl, data.subtitle);
    img.src = data.imageUri || '';
    img.alt = data.title || 'DermaAI Skin Ritual';
  }

  return () => {
    ctrl.destroy();
    instanceStore.delete(stage);
  };
}
"""

_FALLING_BANNER_JS = _FALLING_BANNER_JS_TEMPLATE.replace("__MATTER_JS__", _MATTER_JS_SOURCE)

_FALLING_BANNER_COMPONENT = st.components.v2.component(
    "dermaai_falling_welcome_banner",
    html=_FALLING_BANNER_HTML,
    css=_FALLING_BANNER_CSS,
    js=_FALLING_BANNER_JS,
    isolate_styles=True,
)


def render_falling_welcome_banner(
    eyebrow: str,
    title: str,
    subtitle: str,
    image_uri: str,
    key: str = "derma_dashboard_welcome_banner",
    **overrides: Any,
) -> None:
    """Render a page header banner with React Bits FallingText physics on all 3 text elements."""
    config = {**DEFAULT_FALLING_TEXT_CONFIG, **overrides}
    theme = PAGE_BANNER_THEMES.get(key, _DEFAULT_BANNER_THEME)
    payload = {
        "eyebrow": eyebrow,
        "title": title,
        "subtitle": subtitle,
        "imageUri": image_uri,
        "config": config,
        "theme": theme,
    }
    _FALLING_BANNER_COMPONENT(
        data=payload,
        key=key,
        width="stretch",
        height="content",
    )
