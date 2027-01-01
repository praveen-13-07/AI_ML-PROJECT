"""React Bits MagicBento JS-CSS integration for DermaAI home page feature cards."""

from typing import Any

import streamlit as st

# Extracted directly from existing Login/Signup button CSS in frontend/components.py:
#   button[kind="primary"] { background-color: var(--derma-terracotta); }  -> #A95E55 (169, 94, 85)
#   button[kind="primary"]:hover { background-color: var(--derma-brown); } -> #40302B (64, 48, 43)
DEFAULT_MAGIC_BENTO_CONFIG: dict[str, Any] = {
    "selector": '[data-testid="stMain"] .lux-product-grid > .lux-prod-card',
    "gridSelector": '[data-testid="stMain"] .lux-product-grid',
    "accentColor": "#A95E55",
    "accentRgb": "169, 94, 85",
    "columns": 4,
    "rowHeight": 200,
    "gap": 12,
    "radius": 20,
    "enableBorderGlow": True,
    "enableSpotlight": True,
    "spotlightRadius": 300,
    "clickEffect": True,
    "glowAlpha": 0.52,
    "spotAlpha": 0.065,
    "rippleAlpha": 0.14,
}

_MAGIC_BENTO_CSS = """<style>
[data-testid="stElementContainer"]:has(.derma-magic-bento-marker),
[data-testid="stElementContainer"]:has(.derma-magic-bento-marker) + [data-testid="stElementContainer"] {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
    pointer-events: none !important;
}

/* Scope MagicBento CSS variables strictly to the Home page feature card grid */
[data-testid="stMain"] .lux-product-grid.mb-bento-active {
    --mb-glow-rgb: 169, 94, 85;
    --mb-accent-color: var(--derma-terracotta, #A95E55);
    --mb-radius: 20px;
    --mb-spot-size: 300px;
    --mb-border-size: 225px;
    --mb-glow-alpha: 0.52;
    --mb-spot-alpha: 0.065;
    --mb-ripple-alpha: 0.14;
}

[data-testid="stMain"] .lux-product-grid > .lux-prod-card.mb-bento-card {
    position: relative;
    isolation: isolate;
    border-radius: var(--mb-radius, 20px);
    -webkit-tap-highlight-color: transparent;
}

.mb-bento-light {
    position: absolute;
    inset: 0;
    z-index: 3;
    border-radius: inherit;
    background: radial-gradient(
        var(--mb-spot-size, 300px) circle at var(--mb-x, -999px) var(--mb-y, -999px),
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 1)) 0%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 0.973)) 15%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 0.837)) 30%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 0.593)) 45%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 0.317)) 60%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 0.104)) 75%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-spot-alpha, 0.065) * var(--mb-hot, 0) * 0.009)) 90%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), 0) 100%
    );
    pointer-events: none;
}

.mb-bento-border {
    position: absolute;
    inset: 0;
    z-index: 5;
    box-sizing: border-box;
    padding: 1.5px;
    border-radius: inherit;
    background:
        radial-gradient(
            var(--mb-border-size, 225px) circle at var(--mb-x, -999px) var(--mb-y, -999px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 1)) 0%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 0.973)) 15%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 0.837)) 30%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 0.593)) 45%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 0.317)) 60%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 0.104)) 75%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-near, 0) * 0.009)) 90%,
            rgba(var(--mb-glow-rgb, 169, 94, 85), 0) 100%
        ),
        radial-gradient(
            circle at var(--mb-wx, -999px) var(--mb-wy, -999px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), 0) calc(var(--mb-wr, 0px) - 110px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-wa, 0) * 0.1)) calc(var(--mb-wr, 0px) - 80px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-wa, 0) * 0.32)) calc(var(--mb-wr, 0px) - 52px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-wa, 0) * 0.68)) calc(var(--mb-wr, 0px) - 28px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-wa, 0) * 0.94)) calc(var(--mb-wr, 0px) - 10px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-glow-alpha, 0.52) * var(--mb-wa, 0))) calc(var(--mb-wr, 0px) - 3px),
            rgba(var(--mb-glow-rgb, 169, 94, 85), 0) var(--mb-wr, 0px)
        );
    -webkit-mask:
        linear-gradient(#000 0 0) content-box,
        linear-gradient(#000 0 0);
    -webkit-mask-composite: xor;
    mask:
        linear-gradient(#000 0 0) content-box exclude,
        linear-gradient(#000 0 0);
    pointer-events: none;
}

.mb-bento-ripple {
    position: absolute;
    z-index: 4;
    border-radius: 50%;
    pointer-events: none;
    transform: translate(-50%, -50%) scale(0);
    background: radial-gradient(
        circle,
        rgba(var(--mb-glow-rgb, 169, 94, 85), var(--mb-ripple-alpha, 0.14)) 0%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), calc(var(--mb-ripple-alpha, 0.14) * 0.45)) 42%,
        rgba(var(--mb-glow-rgb, 169, 94, 85), 0) 72%
    );
    animation: mbBentoRipple 680ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

@keyframes mbBentoRipple {
    0% {
        transform: translate(-50%, -50%) scale(0);
        opacity: 1;
    }
    100% {
        transform: translate(-50%, -50%) scale(1);
        opacity: 0;
    }
}

@media (prefers-reduced-motion: reduce) {
    .mb-bento-light,
    .mb-bento-border,
    .mb-bento-ripple {
        display: none !important;
    }
}
</style>"""

_MAGIC_BENTO_HTML = """<span class="derma-magic-bento-anchor" aria-hidden="true"></span>"""

_MAGIC_BENTO_JS = r"""
const GLOBAL_KEY = '__dermaMagicBento';
const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

const parseRgb = value => {
  if (!value) return null;
  const text = String(value).trim();
  const hex = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(text);
  if (hex) {
    const full = hex[1].length === 3 ? hex[1].replace(/./g, digit => digit + digit) : hex[1];
    return [0, 2, 4].map(index => parseInt(full.slice(index, index + 2), 16));
  }
  const numbers = text.match(/[\d.]+/g);
  if (numbers && numbers.length >= 3 && /^(rgba?\(|[\d.\s,]+$)/i.test(text)) {
    return numbers.slice(0, 3).map(channel => clamp(Math.round(parseFloat(channel)), 0, 255));
  }
  return null;
};

export default function(component) {
  const { data } = component;
  const s = data || {};
  const selector = s.selector || '[data-testid="stMain"] .lux-product-grid > .lux-prod-card';
  const gridSelector = s.gridSelector || '[data-testid="stMain"] .lux-product-grid';
  const spotlightRadius = Math.max(40, Number(s.spotlightRadius ?? 300));
  const radius = Math.max(0, Number(s.radius ?? 20));
  const enableBorderGlow = s.enableBorderGlow !== undefined ? !!s.enableBorderGlow : true;
  const enableSpotlight = s.enableSpotlight !== undefined ? !!s.enableSpotlight : true;
  const clickEffect = s.clickEffect !== undefined ? !!s.clickEffect : true;
  const glowAlpha = clamp(Number(s.glowAlpha ?? 0.52), 0, 1);
  const spotAlpha = clamp(Number(s.spotAlpha ?? 0.065), 0, 1);
  const rippleAlpha = clamp(Number(s.rippleAlpha ?? 0.14), 0, 1);

  // Extract accent color strictly from existing Login/Signup button CSS if available
  const extractAccentRgb = () => {
    try {
      const rootStyle = getComputedStyle(document.documentElement);
      const tokenVal = rootStyle.getPropertyValue('--derma-terracotta').trim();
      const parsedToken = parseRgb(tokenVal);
      if (parsedToken) return parsedToken.join(', ');
    } catch (e) {}
    const parsedConfig = parseRgb(s.accentColor) || parseRgb(s.accentRgb);
    return parsedConfig ? parsedConfig.join(', ') : '169, 94, 85';
  };

  const existing = window[GLOBAL_KEY];
  if (existing && existing.alive) {
    existing.sync();
    return () => {
      if (window[GLOBAL_KEY] === existing) existing.destroy();
    };
  }

  const motion = !(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false);
  const pointer = { x: 0, y: 0, inside: false };
  const light = { x: 0, y: 0, near: 0, ready: false };
  const wave = { x: 0, y: 0, t: -1, duration: 0.9, reach: 0 };
  const states = new WeakMap();

  let grid = null;
  let cards = [];
  let rects = [];
  let bounds = null;
  let dirty = true;
  let visible = true;
  let alive = true;
  let raf = 0;
  let last = 0;
  let visObserver = null;
  let domObserver = null;

  const stateFor = card => {
    let st = states.get(card);
    if (!st) {
      st = { hot: 0, written: {} };
      states.set(card, st);
    }
    return st;
  };

  const write = (card, state, name, value) => {
    if (state.written[name] === value) return;
    state.written[name] = value;
    card.style.setProperty(name, value);
  };

  const ensureLayers = card => {
    card.classList.add('mb-bento-card');
    if (enableSpotlight && !card.querySelector(':scope > .mb-bento-light')) {
      const el = document.createElement('span');
      el.className = 'mb-bento-light';
      el.setAttribute('aria-hidden', 'true');
      card.appendChild(el);
    }
    if (enableBorderGlow && !card.querySelector(':scope > .mb-bento-border')) {
      const el = document.createElement('span');
      el.className = 'mb-bento-border';
      el.setAttribute('aria-hidden', 'true');
      card.appendChild(el);
    }
  };

  const clearCard = card => {
    card.classList.remove('mb-bento-card');
    card.querySelectorAll(':scope > .mb-bento-light, :scope > .mb-bento-border, :scope > .mb-bento-ripple').forEach(el => {
      el.remove();
    });
    ['--mb-x', '--mb-y', '--mb-near', '--mb-hot', '--mb-wx', '--mb-wy', '--mb-wr', '--mb-wa'].forEach(prop => {
      card.style.removeProperty(prop);
    });
  };

  const bindGrid = () => {
    const nextGrid = document.querySelector(gridSelector);
    if (!nextGrid) {
      grid = null;
      cards = [];
      rects = [];
      bounds = null;
      return;
    }
    if (nextGrid !== grid) {
      if (visObserver && grid) visObserver.unobserve(grid);
      grid = nextGrid;
      grid.classList.add('mb-bento-active');
      const glowRgb = extractAccentRgb();
      grid.style.setProperty('--mb-glow-rgb', glowRgb);
      grid.style.setProperty('--mb-radius', `${radius}px`);
      grid.style.setProperty('--mb-spot-size', `${spotlightRadius}px`);
      grid.style.setProperty('--mb-border-size', `${Math.round(spotlightRadius * 0.75)}px`);
      grid.style.setProperty('--mb-glow-alpha', String(glowAlpha));
      grid.style.setProperty('--mb-spot-alpha', String(spotAlpha));
      grid.style.setProperty('--mb-ripple-alpha', String(rippleAlpha));
      if (visObserver) visObserver.observe(grid);
    }
    cards = Array.from(document.querySelectorAll(selector));
    cards.forEach(ensureLayers);
    dirty = true;
  };

  const measure = () => {
    if (!grid || !cards.length) {
      bounds = null;
      rects = [];
      dirty = false;
      return;
    }
    bounds = grid.getBoundingClientRect();
    rects = cards.map(card => card.getBoundingClientRect());
    dirty = false;
  };

  const startWave = (x, y, duration) => {
    if (!motion || !bounds) return;
    wave.x = x;
    wave.y = y;
    wave.t = 0;
    wave.duration = duration;
    wave.reach =
      Math.max(
        Math.hypot(x - bounds.left, y - bounds.top),
        Math.hypot(x - bounds.right, y - bounds.top),
        Math.hypot(x - bounds.left, y - bounds.bottom),
        Math.hypot(x - bounds.right, y - bounds.bottom)
      ) + 140;
  };

  const spawnRipple = (card, clientX, clientY) => {
    if (!motion || !clickEffect) return;
    const rect = card.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;
    const maxDist = Math.max(
      Math.hypot(x, y),
      Math.hypot(rect.width - x, y),
      Math.hypot(x, rect.height - y),
      Math.hypot(rect.width - x, rect.height - y)
    );
    const ripple = document.createElement('span');
    ripple.className = 'mb-bento-ripple';
    ripple.setAttribute('aria-hidden', 'true');
    const size = Math.ceil(maxDist * 2.1);
    ripple.style.width = `${size}px`;
    ripple.style.height = `${size}px`;
    ripple.style.left = `${x.toFixed(1)}px`;
    ripple.style.top = `${y.toFixed(1)}px`;
    card.appendChild(ripple);
    ripple.addEventListener('animationend', () => ripple.remove(), { once: true });
    window.setTimeout(() => {
      if (ripple.parentNode) ripple.remove();
    }, 800);
  };

  const frame = now => {
    raf = 0;
    if (!alive || !visible || document.hidden || !grid) return;
    const dt = Math.min(0.05, (now - last) / 1000 || 0);
    last = now;
    if (dirty) measure();
    if (!bounds || !cards.length) return;

    let busy = false;
    const margin = spotlightRadius * 0.5;
    const near =
      pointer.inside &&
      pointer.x > bounds.left - margin &&
      pointer.x < bounds.right + margin &&
      pointer.y > bounds.top - margin &&
      pointer.y < bounds.bottom + margin
        ? 1
        : 0;

    if (!light.ready && near) {
      light.x = pointer.x;
      light.y = pointer.y;
      light.ready = true;
    }

    const follow = 1 - Math.exp(-dt / 0.055);
    light.x += (pointer.x - light.x) * follow;
    light.y += (pointer.y - light.y) * follow;
    const fade = 1 - Math.exp(-dt / (near > light.near ? 0.12 : 0.38));
    light.near += (near - light.near) * fade;
    if (Math.abs(near - light.near) < 0.002) light.near = near;
    else busy = true;
    if (near > 0 && Math.abs(pointer.x - light.x) + Math.abs(pointer.y - light.y) > 0.3) busy = true;

    let waveRadius = 0;
    let waveAlpha = 0;
    if (wave.t >= 0) {
      wave.t += dt;
      const progress = Math.min(1, wave.t / wave.duration);
      waveRadius = wave.reach * (1 - Math.pow(1 - progress, 2.2));
      waveAlpha = Math.pow(1 - progress, 1.3);
      if (progress >= 1) {
        wave.t = -1;
        waveAlpha = 0;
      } else {
        busy = true;
      }
    }

    cards.forEach((card, index) => {
      const rect = rects[index];
      if (!card || !card.isConnected || !rect) return;
      const state = stateFor(card);
      const lx = light.x - rect.left;
      const ly = light.y - rect.top;
      const px = pointer.x - rect.left;
      const py = pointer.y - rect.top;
      const inside = pointer.inside && px >= 0 && py >= 0 && px <= rect.width && py <= rect.height;
      const hotTarget = inside && enableSpotlight ? 1 : 0;
      state.hot += (hotTarget - state.hot) * (1 - Math.exp(-dt / (hotTarget > state.hot ? 0.14 : 0.32)));
      if (Math.abs(hotTarget - state.hot) < 0.002) state.hot = hotTarget;
      else busy = true;

      write(card, state, '--mb-x', `${lx.toFixed(1)}px`);
      write(card, state, '--mb-y', `${ly.toFixed(1)}px`);
      write(card, state, '--mb-near', (enableBorderGlow ? light.near : 0).toFixed(3));
      write(card, state, '--mb-hot', state.hot.toFixed(3));
      write(card, state, '--mb-wx', `${(wave.x - rect.left).toFixed(1)}px`);
      write(card, state, '--mb-wy', `${(wave.y - rect.top).toFixed(1)}px`);
      write(card, state, '--mb-wr', `${waveRadius.toFixed(1)}px`);
      write(card, state, '--mb-wa', waveAlpha.toFixed(3));
    });

    if (busy && visible) raf = requestAnimationFrame(frame);
    else last = 0;
  };

  const wake = () => {
    if (!alive || !visible || document.hidden) return;
    if (!raf) {
      last = performance.now();
      raf = requestAnimationFrame(frame);
    }
  };

  const onPointerMove = event => {
    if (!motion || event.pointerType === 'touch') return;
    pointer.x = event.clientX;
    pointer.y = event.clientY;
    pointer.inside = true;
    wake();
  };

  const onPointerOut = event => {
    if (event.relatedTarget) return;
    pointer.inside = false;
    wake();
  };

  const onClick = event => {
    if (!clickEffect || !motion) return;
    const target = event.target;
    if (!(target instanceof Element)) return;
    const card = target.closest(selector);
    if (!card || !cards.includes(card)) return;
    if (dirty) measure();
    const x = event.detail === 0 ? card.getBoundingClientRect().left + card.getBoundingClientRect().width / 2 : event.clientX;
    const y = event.detail === 0 ? card.getBoundingClientRect().top + card.getBoundingClientRect().height / 2 : event.clientY;
    startWave(x, y, 0.95);
    spawnRipple(card, x, y);
    wake();
  };

  const onScrollOrResize = () => {
    dirty = true;
    wake();
  };

  if (typeof IntersectionObserver !== 'undefined') {
    visObserver = new IntersectionObserver(entries => {
      visible = entries.some(entry => entry.isIntersecting);
      if (visible) {
        dirty = true;
        wake();
      }
    });
  }

  bindGrid();

  // Re-bind cleanly if Streamlit re-renders the grid on rerun
  domObserver = new MutationObserver(() => {
    if (!alive) return;
    const curGrid = document.querySelector(gridSelector);
    const curCount = document.querySelectorAll(selector).length;
    if (curGrid !== grid || curCount !== cards.length || (curGrid && !curGrid.querySelector('.mb-bento-border'))) {
      bindGrid();
      wake();
    }
  });
  const observeRoot = document.querySelector('[data-testid="stMain"]') || document.body;
  if (observeRoot) {
    domObserver.observe(observeRoot, { childList: true, subtree: true });
  }

  window.addEventListener('pointermove', onPointerMove, { passive: true });
  window.addEventListener('scroll', onScrollOrResize, { passive: true, capture: true });
  window.addEventListener('resize', onScrollOrResize, { passive: true });
  document.addEventListener('pointerout', onPointerOut);
  document.addEventListener('click', onClick, { passive: true });

  const ctrl = {
    alive: true,
    sync: () => {
      bindGrid();
      wake();
    },
    destroy: () => {
      if (!ctrl.alive) return;
      ctrl.alive = false;
      alive = false;
      cancelAnimationFrame(raf);
      raf = 0;
      visObserver?.disconnect();
      domObserver?.disconnect();
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('scroll', onScrollOrResize, { capture: true });
      window.removeEventListener('resize', onScrollOrResize);
      document.removeEventListener('pointerout', onPointerOut);
      document.removeEventListener('click', onClick);
      if (grid && grid.isConnected) {
        grid.classList.remove('mb-bento-active');
        ['--mb-glow-rgb', '--mb-radius', '--mb-spot-size', '--mb-border-size', '--mb-glow-alpha', '--mb-spot-alpha', '--mb-ripple-alpha'].forEach(prop => {
          grid.style.removeProperty(prop);
        });
      }
      cards.forEach(card => {
        if (card && card.isConnected) clearCard(card);
      });
      cards = [];
      rects = [];
      grid = null;
      if (window[GLOBAL_KEY] === ctrl) delete window[GLOBAL_KEY];
    },
  };

  window[GLOBAL_KEY] = ctrl;

  return () => {
    if (window[GLOBAL_KEY] === ctrl) ctrl.destroy();
  };
}
"""

_MAGIC_BENTO_COMPONENT = st.components.v2.component(
    "dermaai_magic_bento",
    html=_MAGIC_BENTO_HTML,
    js=_MAGIC_BENTO_JS,
    isolate_styles=True,
)


def install_magic_bento_cards(**overrides: Any) -> None:
    """Attach subtle React Bits MagicBento border glow, spotlight, and click ripple to Home feature cards."""
    config = {**DEFAULT_MAGIC_BENTO_CONFIG, **overrides}
    st.markdown(_MAGIC_BENTO_CSS, unsafe_allow_html=True)
    st.html('<span class="derma-magic-bento-marker" style="display:none;"></span>')
    _MAGIC_BENTO_COMPONENT(
        data=config,
        key="derma_magic_bento",
        width="content",
        height="content",
    )
