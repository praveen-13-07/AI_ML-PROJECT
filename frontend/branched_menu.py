"""React Bits BranchedMenu sidebar navigation adapted for DermaAI's Streamlit app."""

from typing import Any

import streamlit as st

SIDEBAR_SECTIONS: list[dict[str, Any]] = [
    {
        "label": "DISCOVER",
        "children": [
            {"value": "dashboard", "label": "Home & Dashboard", "icon": "home"},
            {"value": "ai_chatbot", "label": "AI Chatbot", "icon": "chat"},
        ],
    },
    {
        "label": "SKIN STUDIO",
        "children": [
            {"value": "skin_analysis", "label": "Skin Analysis", "icon": "scan"},
            {"value": "analysis_results", "label": "Analysis Results", "icon": "chart"},
            {"value": "progress_tracker", "label": "Progress Tracker", "icon": "trend"},
        ],
    },
    {
        "label": "RITUALS & CARE",
        "children": [
            {"value": "skin_profile", "label": "Skin Profile", "icon": "spa"},
            {"value": "recommendations", "label": "Recommendations", "icon": "bag"},
            {"value": "skincare_routine", "label": "Skincare Routine", "icon": "sun"},
            {"value": "ingredient_explorer", "label": "Ingredient Explorer", "icon": "science"},
        ],
    },
    {
        "label": "ACCOUNT",
        "children": [
            {"value": "settings", "label": "Settings & Privacy", "icon": "settings"},
        ],
    },
]

URL_PATH_TO_KEY: dict[str, str] = {
    "dashboard": "dashboard",
    "ai-chatbot": "ai_chatbot",
    "skin-analysis": "skin_analysis",
    "analysis-results": "analysis_results",
    "progress-tracker": "progress_tracker",
    "skin-profile": "skin_profile",
    "recommendations": "recommendations",
    "skincare-routine": "skincare_routine",
    "ingredients": "ingredient_explorer",
    "settings": "settings",
}

_BRANCHED_MENU_HTML = """<div class="bm-shell">
  <div class="bm-topbar">
    <button type="button" class="bm-collapse-btn" aria-label="Collapse sidebar" title="Collapse sidebar"></button>
  </div>
  <nav class="branched-menu" aria-label="Primary Navigation"></nav>
</div>"""

_BRANCHED_MENU_CSS = """
.bm-shell {
  display: flex;
  flex-direction: column;
  width: 100%;
  box-sizing: border-box;
}

.bm-topbar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  margin-bottom: 4px;
}

.bm-shell[data-collapsed] .bm-topbar {
  justify-content: center;
  margin-bottom: 0;
}

.bm-collapse-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: #6C5850;
  cursor: pointer;
  outline: none;
  -webkit-tap-highlight-color: transparent;
  transition: background-color 180ms ease, border-color 180ms ease, color 180ms ease;
}

@media (hover: hover) and (pointer: fine) {
  .bm-collapse-btn:hover {
    background: #F8F5F0;
    border-color: #E5D9C8;
    color: #150604;
  }
}

.bm-collapse-btn:focus-visible {
  outline: 1.5px solid color-mix(in srgb, #B84C4C 45%, transparent);
  outline-offset: 2px;
}

.bm-shell[data-collapsed] .branched-menu {
  display: none;
}

.branched-menu {
  --bm-w: 270px;
  --bm-ink: #150604;
  --bm-accent: #B84C4C;
  --bm-line: #D8CBB9;
  --bm-font: 13.5px;
  --bm-row: 36px;
  --bm-indent: 32px;
  --bm-line-w: 1.5;
  --bm-draw: 400ms;
  --bm-fold: 300ms;
  --bm-ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --bm-muted: #6C5850;

  position: relative;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  width: 100%;
  max-width: var(--bm-w);
  letter-spacing: -0.015em;
  padding-left: 10px;
  color: var(--bm-ink);
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: var(--bm-font);
  line-height: 1.2;
  user-select: none;
}

.branched-menu::before {
  content: '';
  position: absolute;
  top: 8px;
  bottom: 0;
  left: 0;
  width: 2px;
  border-radius: 1px;
  background: linear-gradient(to bottom, var(--bm-line) 0%, var(--bm-line) 72%, transparent 100%);
}

.branched-menu__marker {
  position: absolute;
  top: -1px;
  left: 0;
  z-index: 1;
  width: 2px;
  height: 16px;
  border-radius: 1px;
  background: var(--bm-accent);
  opacity: 0;
  transition:
    top 220ms var(--bm-ease-out),
    opacity 150ms ease;
}

.branched-menu__marker[data-on] {
  opacity: 1;
}

.branched-menu__section {
  display: flex;
  flex-direction: column;
}

.branched-menu__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  border-radius: 6px;
  margin: 0;
  padding: 6px 2px 6px 0;
  border: 0;
  background: none;
  color: var(--bm-muted);
  font: inherit;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-align: left;
  cursor: pointer;
  outline: none;
  -webkit-tap-highlight-color: transparent;
  transition: color 200ms ease;
}

.branched-menu__section[data-open] .branched-menu__head,
.branched-menu__head[data-active] {
  color: var(--bm-ink);
}

@media (hover: hover) and (pointer: fine) {
  .branched-menu__head:hover {
    color: var(--bm-ink);
  }
}

.branched-menu__body {
  display: grid;
  grid-template-rows: 0fr;
  transition: grid-template-rows var(--bm-fold) var(--bm-ease-out);
}

.branched-menu__section[data-open] .branched-menu__body {
  grid-template-rows: 1fr;
}

.branched-menu__fold {
  min-height: 0;
  overflow: hidden;
}

.branched-menu__tree {
  position: relative;
  padding: 6px 0;
  box-sizing: border-box;
}

.branched-menu__lines {
  position: absolute;
  top: 0;
  left: 0;
  overflow: visible;
  opacity: 0;
  pointer-events: none;
  transition: opacity 200ms ease;
}

.branched-menu__section[data-open] .branched-menu__lines {
  opacity: 1;
  transition: opacity 250ms ease 100ms;
}

.branched-menu__base,
.branched-menu__reach {
  fill: none;
  stroke-width: var(--bm-line-w);
  stroke-linecap: round;
  stroke-linejoin: round;
}

.branched-menu__base {
  stroke: var(--bm-line);
}

.branched-menu__reach {
  stroke: var(--bm-accent);
  transition: stroke-dashoffset var(--bm-draw) var(--bm-ease-out);
}

.branched-menu__item {
  display: flex;
  align-items: center;
  gap: 7px;
  width: 100%;
  height: var(--bm-row);
  margin: 0;
  position: relative;
  padding: 0 8px 0 calc(var(--bm-indent) + 6px);
  border-radius: 8px;
  border: 0;
  background: none;
  color: var(--bm-muted);
  font: inherit;
  font-size: var(--bm-font);
  font-weight: 500;
  text-align: left;
  cursor: pointer;
  outline: none;
  box-sizing: border-box;
  -webkit-tap-highlight-color: transparent;
  transition: color 200ms ease;
}

@media (hover: hover) and (pointer: fine) {
  .branched-menu__item:hover {
    color: var(--bm-ink);
  }
}

.branched-menu__item[data-active] {
  color: var(--bm-accent);
  font-weight: 600;
}

.branched-menu__icon {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
}

.branched-menu__label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.branched-menu__chevron {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  opacity: 0.68;
}

.branched-menu__section[data-open] .branched-menu__chevron {
  transform: rotate(180deg);
}

.branched-menu__item::before {
  content: '';
  position: absolute;
  inset: 2px 0 2px var(--bm-indent);
  border-radius: 8px;
  background: currentColor;
  opacity: 0;
  transition: opacity 150ms ease;
}

@media (hover: hover) {
  .branched-menu__item:hover::before {
    opacity: 0.055;
  }
}

.branched-menu__item[data-active]::before {
  background: var(--bm-accent);
  opacity: 0.10;
}

.branched-menu__head:focus-visible,
.branched-menu__item:focus-visible {
  outline: 1.5px solid color-mix(in srgb, var(--bm-accent) 45%, transparent);
  outline-offset: 2px;
}

.branched-menu__item:focus-visible {
  outline-offset: -1px;
}

@media (prefers-reduced-motion: no-preference) {
  .branched-menu__chevron,
  .branched-menu__item > span {
    transition: transform 200ms var(--bm-ease-out);
  }

  .branched-menu__item:active > span {
    transform: scale(0.97);
  }
}

@media (prefers-reduced-motion: reduce) {
  .branched-menu__marker {
    transition: opacity 150ms ease;
  }

  .branched-menu__body,
  .branched-menu__reach,
  .branched-menu__chevron {
    transition: none;
  }
}
"""

_BRANCHED_MENU_JS = r"""
const PAD = 6;
const MARK = 16;
const SVG_NS = 'http://www.w3.org/2000/svg';

const ICONS = {
  chevronsLeft: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 17l-5-5 5-5"/><path d="M18 17l-5-5 5-5"/></svg>',
  chevronsRight: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 17l5-5-5-5"/><path d="M6 17l5-5-5-5"/></svg>',
  chevron: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>',
  home: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 001 1h4.5v-6h3v6H18a1 1 0 001-1V9.5"/></svg>',
  chat: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z"/></svg>',
  scan: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7V5a1 1 0 011-1h2M20 7V5a1 1 0 00-1-1h-2M4 17v2a1 1 0 001 1h2M20 17v2a1 1 0 01-1 1h-2"/><circle cx="12" cy="11" r="3"/><path d="M8.5 17a4 4 0 017 0"/></svg>',
  chart: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h16"/><rect x="6" y="12" width="3" height="5" rx="0.8"/><rect x="10.5" y="7" width="3" height="10" rx="0.8"/><rect x="15" y="10" width="3" height="7" rx="0.8"/></svg>',
  trend: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17l6-6 4 4 8-8"/><path d="M17 7h4v4"/></svg>',
  spa: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21c4.5-2.5 7-6.2 7-10.5C19 6.5 15.8 3.5 12 3.5S5 6.5 5 10.5C5 14.8 7.5 18.5 12 21z"/><path d="M12 8v8"/><path d="M9.5 11.5L12 14l2.5-2.5"/></svg>',
  bag: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8h12l1 12H5L6 8z"/><path d="M9 8V6a3 3 0 016 0v2"/></svg>',
  sun: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>',
  science: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6"/><path d="M10 3v5.5L5.2 17.2A2 2 0 007 20h10a2 2 0 001.8-2.8L14 8.5V3"/><path d="M7.5 14.5h9"/></svg>',
  settings: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 01-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09a1.65 1.65 0 00-1-1.51 1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09a1.65 1.65 0 001.51-1 1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06a1.65 1.65 0 00-.33 1.82V9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>',
};

const createSvgEl = (tag, attrs) => {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
};

const COLLAPSE_STORAGE_KEY = 'derma_sidebar_collapsed';
const OPEN_SECTIONS_STORAGE_KEY = 'derma_sidebar_open_sections';
const stateStore = new WeakMap();

export default function(component) {
  const { data, parentElement, setTriggerValue } = component;
  const shell = parentElement.querySelector('.bm-shell');
  const collapseBtn = parentElement.querySelector('.bm-collapse-btn');
  const nav = parentElement.querySelector('.branched-menu');
  if (!shell || !collapseBtn || !nav || !data) return;

  const getStoredCollapsed = () => {
    try {
      return window.sessionStorage.getItem(COLLAPSE_STORAGE_KEY) === '1';
    } catch (e) {
      return false;
    }
  };

  const applyCollapsed = (isCollapsed, animate) => {
    const sidebar = document.querySelector('section[data-testid="stSidebar"]');
    if (sidebar) {
      if (!animate) sidebar.style.transition = 'none';
      sidebar.classList.toggle('derma-sidebar-is-collapsed', isCollapsed);
      if (!animate) {
        void sidebar.offsetWidth;
        sidebar.style.transition = '';
      }
    }
    if (isCollapsed) shell.setAttribute('data-collapsed', '');
    else shell.removeAttribute('data-collapsed');
    collapseBtn.setAttribute('aria-label', isCollapsed ? 'Expand sidebar' : 'Collapse sidebar');
    collapseBtn.setAttribute('title', isCollapsed ? 'Expand sidebar' : 'Collapse sidebar');
    collapseBtn.setAttribute('aria-expanded', String(!isCollapsed));
    collapseBtn.innerHTML = isCollapsed ? ICONS.chevronsRight : ICONS.chevronsLeft;
    try {
      window.sessionStorage.setItem(COLLAPSE_STORAGE_KEY, isCollapsed ? '1' : '0');
    } catch (e) {}
  };

  const cfg = data.config || {};
  const width = cfg.width ?? 270;
  const rowHeight = cfg.rowHeight ?? 42;
  const indent = cfg.indent ?? 40;
  const trunk = cfg.trunk ?? 14;
  const radius = cfg.radius ?? 10;
  const lineWidth = cfg.lineWidth ?? 1.5;
  const fontSize = cfg.fontSize ?? 14;
  const drawDuration = cfg.drawDuration ?? 400;
  const foldDuration = cfg.foldDuration ?? 300;
  const items = data.items || [];

  nav.style.setProperty('--bm-w', `${width}px`);
  nav.style.setProperty('--bm-ink', cfg.color || '#150604');
  nav.style.setProperty('--bm-accent', cfg.accentColor || '#B84C4C');
  nav.style.setProperty('--bm-line', cfg.lineColor || '#D8CBB9');
  nav.style.setProperty('--bm-font', `${fontSize}px`);
  nav.style.setProperty('--bm-row', `${rowHeight}px`);
  nav.style.setProperty('--bm-indent', `${indent}px`);
  nav.style.setProperty('--bm-line-w', String(lineWidth));
  nav.style.setProperty('--bm-draw', `${drawDuration}ms`);
  nav.style.setProperty('--bm-fold', `${foldDuration}ms`);

  const getStoredOpenSections = fallback => {
    try {
      const raw = window.sessionStorage.getItem(OPEN_SECTIONS_STORAGE_KEY);
      if (!raw) return fallback;
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        return parsed.filter(idx => Number.isInteger(idx) && idx >= 0 && idx < items.length);
      }
    } catch (e) {}
    return fallback;
  };

  const saveOpenSections = openSet => {
    try {
      window.sessionStorage.setItem(
        OPEN_SECTIONS_STORAGE_KEY,
        JSON.stringify(Array.from(openSet).sort((a, b) => a - b))
      );
    } catch (e) {}
  };

  let ctx = stateStore.get(nav);
  if (!ctx) {
    const initialOpen = getStoredOpenSections(
      Array.isArray(data.openSections) ? data.openSections : [0, 1, 2, 3]
    );
    ctx = {
      active: data.active || '',
      open: new Set(initialOpen),
      sections: [],
      heads: [],
      itemsByValue: new Map(),
      reachByValue: new Map(),
      marker: null,
      ro: null,
    };
    stateStore.set(nav, ctx);

    nav.innerHTML = '';
    const marker = document.createElement('span');
    marker.className = 'branched-menu__marker';
    marker.setAttribute('aria-hidden', 'true');
    nav.appendChild(marker);
    ctx.marker = marker;

    const r = Math.max(0, Math.min(radius, rowHeight / 2 - 2, indent - trunk - 8));
    const endX = Math.max(trunk, indent - 8);
    const rowY = k => PAD + k * rowHeight + rowHeight / 2;
    const branchPath = k => `M ${trunk} ${rowY(k) - r} A ${r} ${r} 0 0 0 ${trunk + r} ${rowY(k)} H ${endX}`;
    const reachPath = k => `M ${trunk} 0 V ${rowY(k) - r} A ${r} ${r} 0 0 0 ${trunk + r} ${rowY(k)} H ${endX}`;
    const reachLen = k => rowY(k) - r + (Math.PI * r) / 2 + (endX - trunk - r);

    items.forEach((section, secIndex) => {
      const kids = section.children || [];
      const secEl = document.createElement('div');
      secEl.className = 'branched-menu__section';

      const headBtn = document.createElement('button');
      headBtn.type = 'button';
      headBtn.className = 'branched-menu__head';
      headBtn.textContent = section.label;

      const chev = document.createElement('span');
      chev.className = 'branched-menu__chevron';
      chev.setAttribute('aria-hidden', 'true');
      chev.innerHTML = ICONS.chevron;
      headBtn.appendChild(chev);

      headBtn.onclick = e => {
        e.preventDefault();
        e.stopPropagation();
        if (ctx.open.has(secIndex)) ctx.open.delete(secIndex);
        else ctx.open.add(secIndex);
        saveOpenSections(ctx.open);
        applyVisuals(true);
      };

      const bodyEl = document.createElement('div');
      bodyEl.className = 'branched-menu__body';
      const foldEl = document.createElement('div');
      foldEl.className = 'branched-menu__fold';
      const treeEl = document.createElement('div');
      treeEl.className = 'branched-menu__tree';
      const bodyH = PAD * 2 + kids.length * rowHeight;
      treeEl.style.height = `${bodyH}px`;

      const svg = createSvgEl('svg', {
        class: 'branched-menu__lines',
        width: indent,
        height: bodyH,
        'aria-hidden': 'true',
      });
      if (kids.length > 0) {
        svg.appendChild(
          createSvgEl('path', {
            class: 'branched-menu__base',
            d: `M ${trunk} 0 V ${rowY(kids.length - 1) - r}`,
          })
        );
      }
      kids.forEach((_, k) => {
        svg.appendChild(createSvgEl('path', { class: 'branched-menu__base', d: branchPath(k) }));
      });
      kids.forEach((kid, k) => {
        const len = reachLen(k);
        const reach = createSvgEl('path', {
          class: 'branched-menu__reach',
          d: reachPath(k),
        });
        reach.style.strokeDasharray = String(len);
        reach.style.strokeDashoffset = String(len);
        svg.appendChild(reach);
        ctx.reachByValue.set(kid.value, { el: reach, len });
      });
      treeEl.appendChild(svg);

      kids.forEach(kid => {
        const itemBtn = document.createElement('button');
        itemBtn.type = 'button';
        itemBtn.className = 'branched-menu__item';

        if (kid.icon && ICONS[kid.icon]) {
          const iconSpan = document.createElement('span');
          iconSpan.className = 'branched-menu__icon';
          iconSpan.setAttribute('aria-hidden', 'true');
          iconSpan.innerHTML = ICONS[kid.icon];
          itemBtn.appendChild(iconSpan);
        }

        const labelSpan = document.createElement('span');
        labelSpan.className = 'branched-menu__label';
        labelSpan.textContent = kid.label;
        itemBtn.appendChild(labelSpan);

        itemBtn.onclick = e => {
          e.preventDefault();
          e.stopPropagation();
          if (ctx.active === kid.value) return;
          ctx.active = kid.value;
          applyVisuals(true);
          setTriggerValue('selected', kid.value);
        };

        treeEl.appendChild(itemBtn);
        ctx.itemsByValue.set(kid.value, { el: itemBtn, secIndex });
      });

      foldEl.appendChild(treeEl);
      bodyEl.appendChild(foldEl);
      secEl.appendChild(headBtn);
      secEl.appendChild(bodyEl);
      nav.appendChild(secEl);

      ctx.sections.push({ el: secEl, treeEl, kids });
      ctx.heads.push(headBtn);
    });

    if (Array.isArray(data.forceOpenSections) && data.forceOpenSections.length > 0) {
      data.forceOpenSections.forEach(idx => ctx.open.add(idx));
      saveOpenSections(ctx.open);
    }
  } else if (data.active && ctx.active !== data.active) {
    ctx.active = data.active;
    if (Array.isArray(data.forceOpenSections) && data.forceOpenSections.length > 0) {
      data.forceOpenSections.forEach(idx => ctx.open.add(idx));
      saveOpenSections(ctx.open);
    }
  }

  if (!ctx.ro) {
    let firstRo = true;
    const ro = new ResizeObserver(() => {
      if (firstRo) {
        firstRo = false;
        return;
      }
      placeMarker(false);
    });
    ro.observe(nav);
    ctx.ro = ro;
  }

  function placeMarker(glide) {
    const m = ctx.marker;
    if (!m) return;
    let activeSection = -1;
    ctx.sections.forEach((sec, idx) => {
      if (sec.kids.some(k => k.value === ctx.active)) activeSection = idx;
    });
    const el = ctx.heads[activeSection];
    const on = activeSection >= 0 && ctx.open.has(activeSection) && el;
    if (!glide) m.style.transition = 'none';
    if (on) m.style.top = `${el.offsetTop + (el.offsetHeight - MARK) / 2}px`;
    if (on) m.setAttribute('data-on', '');
    else m.removeAttribute('data-on');
    if (!glide) {
      void m.offsetHeight;
      m.style.transition = '';
    }
  }

  function applyVisuals(glide) {
    ctx.sections.forEach((sec, idx) => {
      const isOpen = ctx.open.has(idx);
      if (isOpen) sec.el.setAttribute('data-open', '');
      else sec.el.removeAttribute('data-open');
      sec.treeEl.setAttribute('aria-hidden', String(!isOpen));
      ctx.heads[idx].setAttribute('aria-expanded', String(isOpen));
      sec.kids.forEach(kid => {
        const item = ctx.itemsByValue.get(kid.value);
        if (item) item.el.tabIndex = isOpen ? 0 : -1;
      });
    });

    ctx.itemsByValue.forEach((item, val) => {
      const isAct = val === ctx.active;
      if (isAct) {
        item.el.setAttribute('data-active', '');
        item.el.setAttribute('aria-current', 'true');
      } else {
        item.el.removeAttribute('data-active');
        item.el.removeAttribute('aria-current');
      }
    });

    ctx.reachByValue.forEach((reach, val) => {
      reach.el.style.strokeDashoffset = val === ctx.active ? '0' : String(reach.len);
    });

    placeMarker(glide);
  }

  applyVisuals(true);
  applyCollapsed(getStoredCollapsed(), false);

  collapseBtn.onclick = e => {
    e.preventDefault();
    e.stopPropagation();
    const nextCollapsed = !shell.hasAttribute('data-collapsed');
    applyCollapsed(nextCollapsed, true);
    if (!nextCollapsed) {
      window.requestAnimationFrame(() => applyVisuals(false));
    }
  };

  return () => {
    if (ctx.ro) {
      ctx.ro.disconnect();
      ctx.ro = null;
    }
  };
}
"""

_BRANCHED_MENU_COMPONENT = st.components.v2.component(
    "dermaai_branched_menu",
    html=_BRANCHED_MENU_HTML,
    css=_BRANCHED_MENU_CSS,
    js=_BRANCHED_MENU_JS,
    isolate_styles=True,
)


def resolve_active_key(current_url_path: str) -> str:
    """Resolve the active BranchedMenu item key from Streamlit's current page URL path."""
    cleaned = str(current_url_path or "dashboard").strip().lower()
    return URL_PATH_TO_KEY.get(cleaned, "dashboard")


def _section_index_for_key(item_key: str) -> int:
    for idx, section in enumerate(SIDEBAR_SECTIONS):
        if any(child["value"] == item_key for child in section["children"]):
            return idx
    return 0


def render_branched_menu_nav(active_key: str) -> str | None:
    """Render the BranchedMenu navigation inside the sidebar and return any clicked route key."""
    default_open = list(range(len(SIDEBAR_SECTIONS)))
    st.session_state.setdefault("branched_menu_open", default_open)
    open_sections = list(st.session_state.get("branched_menu_open", default_open))

    prev_active = st.session_state.get("_branched_prev_active")
    force_open: list[int] = []
    if prev_active != active_key:
        sec_idx = _section_index_for_key(active_key)
        if sec_idx not in open_sections:
            open_sections.append(sec_idx)
        force_open = [sec_idx]
        st.session_state["_branched_prev_active"] = active_key
        st.session_state["branched_menu_open"] = open_sections

    payload = {
        "items": SIDEBAR_SECTIONS,
        "active": active_key,
        "openSections": open_sections,
        "forceOpenSections": force_open,
        "config": {
            "width": 270,
            "rowHeight": 36,
            "indent": 32,
            "trunk": 11,
            "radius": 9,
            "lineWidth": 1.5,
            "fontSize": 13.5,
            "drawDuration": 400,
            "foldDuration": 300,
            "color": "#150604",
            "accentColor": "#B84C4C",
            "lineColor": "#D8CBB9",
        },
    }

    result = _BRANCHED_MENU_COMPONENT(
        data=payload,
        key="derma_branched_menu",
        width="stretch",
        height="content",
        on_selected_change=lambda: None,
    )

    selected = getattr(result, "selected", None)
    return str(selected) if selected else None
