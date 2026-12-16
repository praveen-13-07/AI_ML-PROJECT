"""Global FlipCard-inspired glossy 3D spring hover effect for DermaAI cards."""

import streamlit as st

CARD_SELECTOR = ", ".join(
    [
        '[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:not(:has(.derma-auth-anchor))',
        '[data-testid="stMain"] .nue-product-card',
        '[data-testid="stMain"] .derma-metric',
        '[data-testid="stMain"] .ft-report-card',
        '[data-testid="stMain"] .ft-ring-item',
        '[data-testid="stMain"] .ft-rec-tile',
        '[data-testid="stMain"] .derma-notice-card',
        '[data-testid="stMain"] .pt-kpi-card',
        '[data-testid="stMain"] .pt-insights-card',
        '[data-testid="stMain"] .pt-attr-card',
        '[data-testid="stMain"] .nue-routine-col',
        '[data-testid="stMain"] .lux-prod-card',
        '[data-testid="stMain"] .lux-about-card',
        '[data-testid="stMain"] .lux-ai-steps-card',
        '[data-testid="stMain"] .lux-pillar-item',
    ]
)

GLOSSY_CARDS_CSS = """
@media (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference) {
    [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:not(:has(.derma-auth-anchor)),
    [data-testid="stMain"] .nue-product-card,
    [data-testid="stMain"] .derma-metric,
    [data-testid="stMain"] .ft-report-card,
    [data-testid="stMain"] .ft-ring-item,
    [data-testid="stMain"] .ft-rec-tile,
    [data-testid="stMain"] .derma-notice-card,
    [data-testid="stMain"] .pt-kpi-card,
    [data-testid="stMain"] .pt-insights-card,
    [data-testid="stMain"] .pt-attr-card,
    [data-testid="stMain"] .nue-routine-col,
    [data-testid="stMain"] .lux-prod-card,
    [data-testid="stMain"] .lux-about-card,
    [data-testid="stMain"] .lux-ai-steps-card,
    [data-testid="stMain"] .lux-pillar-item {
        position: relative !important;
        transform-style: preserve-3d;
        will-change: transform;
        transition: box-shadow 260ms cubic-bezier(0.22, 1, 0.36, 1) !important;
    }

    [data-testid="stMain"] .derma-metric,
    [data-testid="stMain"] .ft-ring-item,
    [data-testid="stMain"] .ft-rec-tile,
    [data-testid="stMain"] .derma-notice-card,
    [data-testid="stMain"] .pt-kpi-card,
    [data-testid="stMain"] .pt-insights-card,
    [data-testid="stMain"] .pt-attr-card,
    [data-testid="stMain"] .nue-routine-col,
    [data-testid="stMain"] .lux-about-card,
    [data-testid="stMain"] .lux-ai-steps-card,
    [data-testid="stMain"] .lux-pillar-item {
        overflow: hidden;
    }

    [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:not(:has(.derma-auth-anchor))::after,
    [data-testid="stMain"] .nue-product-card::after,
    [data-testid="stMain"] .derma-metric::after,
    [data-testid="stMain"] .ft-report-card::after,
    [data-testid="stMain"] .ft-ring-item::after,
    [data-testid="stMain"] .ft-rec-tile::after,
    [data-testid="stMain"] .derma-notice-card::after,
    [data-testid="stMain"] .pt-kpi-card::after,
    [data-testid="stMain"] .pt-insights-card::after,
    [data-testid="stMain"] .pt-attr-card::after,
    [data-testid="stMain"] .nue-routine-col::after,
    [data-testid="stMain"] .lux-prod-card::after,
    [data-testid="stMain"] .lux-about-card::after,
    [data-testid="stMain"] .lux-ai-steps-card::after,
    [data-testid="stMain"] .lux-pillar-item::after {
        content: '';
        position: absolute;
        inset: 0;
        border-radius: inherit;
        pointer-events: none;
        z-index: 8;
        opacity: var(--dg-sheen, 0);
        background: radial-gradient(
            circle farthest-side at var(--dg-gx, 50%) var(--dg-gy, 50%),
            rgba(255, 255, 255, 0.18) 0%,
            rgba(255, 255, 255, 0.137) 12%,
            rgba(255, 255, 255, 0.09) 26%,
            rgba(255, 255, 255, 0.05) 42%,
            rgba(255, 255, 255, 0.022) 60%,
            rgba(255, 255, 255, 0.007) 78%,
            rgba(255, 255, 255, 0) 100%
        );
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.52);
        transition: opacity 180ms ease;
    }

    [data-testid="stMain"] .is-glossy-hovered {
        box-shadow: 0 18px 38px rgba(21, 6, 4, 0.16), 0 6px 16px rgba(102, 37, 23, 0.08) !important;
    }

    [data-testid="stMain"] .lux-prod-card:hover {
        transform: none;
    }
}
"""

_GLOSSY_CARDS_HTML = """<span class="derma-glossy-cards-anchor" aria-hidden="true"></span>"""

_GLOSSY_CARDS_JS = r"""
const GLOBAL_KEY = '__dermaGlossyCards';
const TILT_MAX = 5;
const HOVER_SCALE = 1.015;
const PERSPECTIVE = 1100;
const TILT_SPRING = { stiffness: 240, damping: 24, mass: 0.6 };
const LIFT_SPRING = { stiffness: 320, damping: 26, mass: 1.0 };
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

const stepSpring = (val, vel, target, spring, dt) => {
  const force = -spring.stiffness * (val - target) - spring.damping * vel;
  const accel = force / spring.mass;
  const nextVel = vel + accel * dt;
  const nextVal = val + nextVel * dt;
  return [nextVal, nextVel];
};

export default function(component) {
  const { data } = component;
  const selector = (data && data.selector) || '';
  if (!selector) return;

  const existing = window[GLOBAL_KEY];
  if (existing && existing.alive) {
    existing.selector = selector;
    return () => {
      if (window[GLOBAL_KEY] === existing) existing.destroy();
    };
  }

  const reduceQuery = window.matchMedia?.('(prefers-reduced-motion: reduce)');
  const finePointerQuery = window.matchMedia?.('(hover: hover) and (pointer: fine)');

  const states = new WeakMap();
  const activeSet = new Set();
  let currentCard = null;
  let raf = 0;
  let last = 0;

  const isEnabled = () => {
    const reduced = reduceQuery ? reduceQuery.matches : false;
    const fine = finePointerQuery ? finePointerQuery.matches : true;
    return !reduced && fine;
  };

  const getState = card => {
    let s = states.get(card);
    if (!s) {
      s = {
        tiltX: 0,
        vx: 0,
        targetTiltX: 0,
        tiltY: 0,
        vy: 0,
        targetTiltY: 0,
        lift: 1,
        vl: 0,
        targetLift: 1,
        gx: 50,
        gy: 50,
        sheen: 0,
        resting: true,
      };
      states.set(card, s);
    }
    return s;
  };

  const restCard = card => {
    if (!card) return;
    const s = getState(card);
    s.targetTiltX = 0;
    s.targetTiltY = 0;
    s.targetLift = 1;
    s.sheen = 0;
    s.resting = true;
    card.classList.remove('is-glossy-hovered');
    card.style.setProperty('--dg-sheen', '0');
    activeSet.add(card);
    wake();
  };

  const clearCardInline = card => {
    card.classList.remove('is-glossy-hovered');
    card.style.transform = '';
    card.style.removeProperty('--dg-gx');
    card.style.removeProperty('--dg-gy');
    card.style.removeProperty('--dg-sheen');
  };

  const frame = now => {
    raf = 0;
    const dt = last ? Math.min(0.032, (now - last) / 1000) : 1 / 60;
    last = now;
    const h = dt / 2;

    for (const card of [...activeSet]) {
      if (!card.isConnected) {
        activeSet.delete(card);
        continue;
      }
      const s = getState(card);
      for (let step = 0; step < 2; step++) {
        [s.tiltX, s.vx] = stepSpring(s.tiltX, s.vx, s.targetTiltX, TILT_SPRING, h);
        [s.tiltY, s.vy] = stepSpring(s.tiltY, s.vy, s.targetTiltY, TILT_SPRING, h);
        [s.lift, s.vl] = stepSpring(s.lift, s.vl, s.targetLift, LIFT_SPRING, h);
      }

      const settled =
        s.resting &&
        Math.abs(s.tiltX) < 0.01 &&
        Math.abs(s.vx) < 0.02 &&
        Math.abs(s.tiltY) < 0.01 &&
        Math.abs(s.vy) < 0.02 &&
        Math.abs(s.lift - 1) < 0.0005 &&
        Math.abs(s.vl) < 0.005;

      if (settled) {
        s.tiltX = 0;
        s.vx = 0;
        s.tiltY = 0;
        s.vy = 0;
        s.lift = 1;
        s.vl = 0;
        clearCardInline(card);
        activeSet.delete(card);
        continue;
      }

      card.style.transform =
        `perspective(${PERSPECTIVE}px) rotateX(${s.tiltX.toFixed(3)}deg) rotateY(${s.tiltY.toFixed(3)}deg) scale(${s.lift.toFixed(4)})`;
      if (!s.resting) {
        card.style.setProperty('--dg-gx', `${s.gx.toFixed(2)}%`);
        card.style.setProperty('--dg-gy', `${s.gy.toFixed(2)}%`);
        card.style.setProperty('--dg-sheen', '1');
      }
    }

    if (activeSet.size > 0) raf = requestAnimationFrame(frame);
    else last = 0;
  };

  const wake = () => {
    if (!raf && activeSet.size > 0) raf = requestAnimationFrame(frame);
  };

  const findCard = target => {
    if (!target || typeof target.closest !== 'function') return null;
    try {
      return target.closest(ctrl.selector);
    } catch (e) {
      return null;
    }
  };

  const onPointerMove = e => {
    if (!isEnabled() || e.pointerType === 'touch') {
      if (currentCard) {
        restCard(currentCard);
        currentCard = null;
      }
      return;
    }
    const card = findCard(e.target);
    if (card !== currentCard) {
      if (currentCard) restCard(currentCard);
      currentCard = card;
    }
    if (!card) return;

    const r = card.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return;

    const px = clamp((e.clientX - r.left) / r.width, 0, 1);
    const py = clamp((e.clientY - r.top) / r.height, 0, 1);
    const s = getState(card);
    s.targetTiltX = (0.5 - py) * 2 * TILT_MAX;
    s.targetTiltY = (px - 0.5) * 2 * TILT_MAX;
    s.targetLift = HOVER_SCALE;
    s.gx = px * 100;
    s.gy = py * 100;
    s.sheen = 1;
    s.resting = false;

    card.classList.add('is-glossy-hovered');
    activeSet.add(card);
    wake();
  };

  const onPointerOut = e => {
    if (!currentCard) return;
    const nextCard = findCard(e.relatedTarget);
    if (nextCard !== currentCard) {
      restCard(currentCard);
      currentCard = nextCard || null;
    }
  };

  const resetAll = () => {
    if (currentCard) {
      restCard(currentCard);
      currentCard = null;
    }
  };

  document.addEventListener('pointermove', onPointerMove, { passive: true });
  document.addEventListener('pointerout', onPointerOut, { passive: true });
  document.documentElement.addEventListener('pointerleave', resetAll);
  window.addEventListener('blur', resetAll);

  const ctrl = {
    alive: true,
    selector,
    destroy: () => {
      if (!ctrl.alive) return;
      ctrl.alive = false;
      cancelAnimationFrame(raf);
      raf = 0;
      document.removeEventListener('pointermove', onPointerMove);
      document.removeEventListener('pointerout', onPointerOut);
      document.documentElement.removeEventListener('pointerleave', resetAll);
      window.removeEventListener('blur', resetAll);
      for (const card of activeSet) {
        if (card.isConnected) clearCardInline(card);
      }
      if (currentCard && currentCard.isConnected) clearCardInline(currentCard);
      activeSet.clear();
      currentCard = null;
      if (window[GLOBAL_KEY] === ctrl) delete window[GLOBAL_KEY];
    },
  };

  window[GLOBAL_KEY] = ctrl;

  return () => {
    if (window[GLOBAL_KEY] === ctrl) ctrl.destroy();
  };
}
"""

_GLOSSY_CARDS_COMPONENT = st.components.v2.component(
    "dermaai_glossy_cards",
    html=_GLOSSY_CARDS_HTML,
    js=_GLOSSY_CARDS_JS,
    isolate_styles=True,
)


def install_glossy_card_hover() -> None:
    """Mount the global FlipCard-inspired glossy 3D hover controller across app pages."""
    _GLOSSY_CARDS_COMPONENT(
        data={"selector": CARD_SELECTOR},
        key="derma_glossy_cards",
        width="content",
        height="content",
    )
