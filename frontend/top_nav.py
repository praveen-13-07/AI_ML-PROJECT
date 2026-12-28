"""Luxury horizontal top navigation bar with React Bits GooeyNav (WebGL2) for DermaAI."""

from typing import Any

import streamlit as st

from frontend.branched_menu import resolve_active_key

LOGOUT_ACTION = "__logout__"

NAV_LINKS: list[dict[str, Any]] = [
    {"type": "link", "value": "dashboard", "label": "Home & Dashboard", "icon": "home"},
    {"type": "link", "value": "ai_chatbot", "label": "AI Chatbot", "icon": "chat"},
    {
        "type": "dropdown",
        "id": "skin_studio",
        "label": "Skin Studio",
        "icon": "scan",
        "items": [
            {"value": "skin_analysis", "label": "Skin Analysis", "icon": "scan"},
            {"value": "analysis_results", "label": "Analysis Results", "icon": "chart"},
            {"value": "progress_tracker", "label": "Progress Tracker", "icon": "trend"},
        ],
    },
    {
        "type": "dropdown",
        "id": "rituals_care",
        "label": "Rituals & Care",
        "icon": "spa",
        "items": [
            {"value": "skin_profile", "label": "Skin Profile", "icon": "spa"},
            {"value": "recommendations", "label": "Recommendations", "icon": "bag"},
            {"value": "skincare_routine", "label": "Skincare Routine", "icon": "sun"},
            {"value": "ingredient_explorer", "label": "Ingredient Explorer", "icon": "science"},
        ],
    },
]

_AUTHENTICATED_LAYOUT_CSS = """<style>
[data-testid="stElementContainer"]:has(.derma-topnav-page-marker) {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
}
[data-testid="stElementContainer"]:has(.derma-topnav-page-marker) + [data-testid="stElementContainer"] {
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    width: 0 !important;
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
    z-index: 950 !important;
}
/* Pin existing native Streamlit profile popover cleanly inside the right edge of the 74px top bar */
.stApp:has(.derma-topnav-page-marker) [data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
}
.stApp:has(.derma-topnav-page-marker) [data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] {
    position: fixed !important;
    top: 16px !important;
    right: clamp(16px, 2.5vw, 44px) !important;
    width: 42px !important;
    height: 42px !important;
    min-height: 42px !important;
    margin: 0 !important;
    padding: 0 !important;
    z-index: 965 !important;
    overflow: visible !important;
}
.stApp:has(.derma-topnav-page-marker) [data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] [data-testid="stPopover"] {
    width: 42px !important;
    height: 42px !important;
}
.stApp:has(.derma-topnav-page-marker) section[data-testid="stSidebar"],
.stApp:has(.derma-topnav-page-marker) [data-testid="collapsedControl"],
.stApp:has(.derma-topnav-page-marker) [data-testid="stSidebarCollapsedControl"],
.stApp:has(.derma-topnav-page-marker) header[data-testid="stHeader"] {
    display: none !important;
    width: 0 !important;
    min-width: 0 !important;
    max-width: 0 !important;
}
.stApp:has(.derma-topnav-page-marker) [data-testid="stMain"] {
    margin-left: 0 !important;
    width: 100% !important;
    max-width: 100vw !important;
    overflow-x: clip !important;
}
.stApp:has(.derma-topnav-page-marker) .block-container {
    padding-top: calc(74px + 1.05rem) !important;
    padding-bottom: 2.5rem !important;
    padding-left: clamp(1rem, 2.5vw, 2.75rem) !important;
    padding-right: clamp(1rem, 2.5vw, 2.75rem) !important;
    max-width: 100% !important;
    width: 100% !important;
    margin: 0 !important;
    box-sizing: border-box !important;
}
.stApp:has(.derma-topnav-page-marker) [data-testid="stElementContainer"]:has([data-testid="stBidiComponent"]) {
    overflow: visible !important;
}
@media (max-width: 760px) {
    .stApp:has(.derma-topnav-page-marker) .block-container {
        padding-top: calc(74px + 0.8rem) !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
    .stApp:has(.derma-topnav-page-marker) [data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] {
        right: 66px !important;
    }
}
@media (max-width: 400px) {
    .stApp:has(.derma-topnav-page-marker) .block-container {
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
    }
    .stApp:has(.derma-topnav-page-marker) [data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] {
        right: 58px !important;
    }
}
</style>"""

_TOP_NAV_HTML = """<div class="tn-root">
  <header class="tn-bar" role="banner">
    <div class="tn-inner">
      <button type="button" class="tn-brand" aria-label="Go to DermaAI Home">
        <span class="tn-brand-mark" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 3C12 3 17.5 9.4 17.5 13.8C17.5 16.9 15.0 19.5 12 19.5C9.0 19.5 6.5 16.9 6.5 13.8C6.5 9.4 12 3 12 3Z" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
            <circle cx="12" cy="14" r="1.5" fill="#D6B75C"/>
          </svg>
        </span>
        <span class="tn-brand-text">
          <span class="tn-brand-name">dermaAI</span>
          <span class="tn-brand-sub">Skin Intelligence</span>
        </span>
      </button>

      <div class="tn-center">
        <nav class="gooey-nav gooey-nav--md gooey-nav--framed" aria-label="Primary navigation">
          <span class="gooey-nav__rim" aria-hidden="true"></span>
          <div class="gooey-nav__stage">
            <canvas class="gooey-nav__canvas" aria-hidden="true"></canvas>
            <span class="gooey-nav__fallback" aria-hidden="true"></span>
            <ul class="gooey-nav__list" data-gooey-list></ul>
            <ul class="gooey-nav__list gooey-nav__list--active" data-gooey-overlay aria-hidden="true"></ul>
          </div>
        </nav>
      </div>

      <div class="tn-right">
        <div class="tn-profile-slot" aria-hidden="true"></div>
        <button type="button" class="tn-burger" aria-label="Toggle navigation menu" aria-expanded="false">
          <svg class="tn-burger-open" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>
          <svg class="tn-burger-close" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>
        </button>
      </div>
    </div>
    <div class="tn-dropdown-layer"></div>
  </header>
  <div class="tn-mobile-backdrop" aria-hidden="true"></div>
  <nav class="tn-mobile-drawer" aria-label="Mobile navigation"></nav>
</div>"""

_TOP_NAV_CSS = """
:host {
  display: block;
  width: 0;
  height: 0;
  overflow: visible;
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.tn-root {
  --tn-bg: #FFFCFA;
  --tn-bg-translucent: rgba(255, 252, 250, 0.94);
  --tn-active-bg: #F7E5E5;
  --tn-active-fg: #B94F58;
  --tn-fg: #655B57;
  --tn-ink: #150604;
  --tn-border: #EADDD6;
  --tn-hover-bg: #FBF5F0;
  --tn-terracotta: #B84C4C;
  --tn-brown: #662517;

  /* GooeyNav warm ivory, blush & rose luxury theme tokens */
  --gn-frame: rgba(247, 236, 231, 0.72);
  --gn-frame-edge: rgba(184, 76, 76, 0.12);
  --gn-frame-highlight: rgba(255, 255, 255, 0.92);
  --gn-frame-shadow: 0 12px 30px -18px rgba(102, 37, 23, 0.28), 0 4px 12px -8px rgba(102, 37, 23, 0.14);
  --gn-ink: #150604;
  --gn-muted: #655B57;
  --gn-pill: #B84C4C;
  --gn-active-ink: #FFFFFF;

  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.tn-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 74px;
  z-index: 950;
  background: var(--tn-bg-translucent);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--tn-border);
  box-shadow: 0 4px 20px rgba(102, 37, 23, 0.045);
  box-sizing: border-box;
  overflow: visible;
}

.tn-inner {
  width: 100%;
  height: 100%;
  padding: 0 clamp(16px, 2.5vw, 44px);
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 16px;
  box-sizing: border-box;
}

/* Brand */
.tn-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 6px 8px 6px 0;
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;
  outline: none;
  flex-shrink: 0;
  -webkit-tap-highlight-color: transparent;
}
.tn-brand:focus-visible {
  outline: 2px solid rgba(185, 79, 88, 0.45);
  outline-offset: 2px;
  border-radius: 10px;
}
.tn-brand-mark {
  width: 34px;
  height: 34px;
  border-radius: 999px;
  background: var(--tn-terracotta);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(184, 76, 76, 0.22);
}
.tn-brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1;
}
.tn-brand-name {
  font-family: 'Cormorant Garamond', Georgia, serif;
  font-size: 1.48rem;
  font-weight: 700;
  color: var(--tn-ink);
  letter-spacing: -0.02em;
}
.tn-brand-sub {
  font-size: 0.61rem;
  font-weight: 600;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  color: var(--tn-fg);
  margin-top: 3px;
}

/* Center GooeyNav track */
.tn-center {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
}

/* React Bits GooeyNav CSS (adapted cleanly to DermaAI typography & palette) */
.gooey-nav {
  --gn-pad: 5px;
  --gn-gap: 4px;
  --gn-font: 13.5px;
  --gn-x: 15px;
  --gn-y: 8px;
  position: relative;
  display: inline-flex;
  max-width: 100%;
  font-size: var(--gn-font);
  line-height: 1.2;
}

.gooey-nav--framed {
  padding: var(--gn-pad);
  border-radius: 999px;
  background: var(--gn-frame);
  box-shadow: var(--gn-frame-shadow);
  -webkit-backdrop-filter: blur(20px) saturate(1.4);
  backdrop-filter: blur(20px) saturate(1.4);
}

.gooey-nav__stage {
  position: relative;
  max-width: 100%;
}

.gooey-nav__canvas {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.gooey-nav__fallback {
  position: absolute;
  top: 0;
  left: 0;
  display: none;
  border-radius: 999px;
  background: var(--gn-pill);
  pointer-events: none;
  transition: transform 260ms cubic-bezier(0.22, 1, 0.36, 1), width 260ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease;
}

.gooey-nav__list {
  position: relative;
  display: flex;
  flex-wrap: nowrap;
  gap: var(--gn-gap);
  margin: 0;
  padding: 0;
  list-style: none;
}

.gooey-nav__list--active {
  position: absolute;
  inset: 0;
  color: var(--gn-active-ink);
  visibility: hidden;
  clip-path: inset(100%);
  pointer-events: none;
}

.gooey-nav__item {
  display: flex;
}

.gooey-nav__link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: var(--gn-y) var(--gn-x);
  border: none;
  border-radius: 999px;
  background: none;
  color: var(--gn-muted);
  font: inherit;
  font-weight: 600;
  letter-spacing: 0.005em;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: color 0.2s ease;
  -webkit-tap-highlight-color: transparent;
  outline: none;
}

.gooey-nav__list--active .gooey-nav__link {
  color: inherit;
}

.gooey-nav__item[data-active] .gooey-nav__link {
  color: var(--gn-ink);
}

.gooey-nav__link:focus-visible {
  outline: 2px solid var(--tn-terracotta);
  outline-offset: 2px;
}

.gooey-nav__icon {
  display: inline-flex;
  flex: none;
  opacity: 0.88;
}

.gooey-nav__icon svg {
  width: 1.08em;
  height: 1.08em;
}

.gooey-nav__caret {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-left: -2px;
  transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
}

.gooey-nav__link[aria-expanded="true"] .gooey-nav__caret,
.gooey-nav__item[data-open] .gooey-nav__caret {
  transform: rotate(180deg);
}

.gooey-nav__rim {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  box-shadow:
    inset 0 0 0 1px var(--gn-frame-edge),
    inset 0 1px 0 var(--gn-frame-highlight);
  pointer-events: none;
}

@media (hover: hover) {
  .gooey-nav__link:hover {
    color: var(--gn-ink);
  }
}

/* Floating dropdown layer */
.tn-dropdown-layer {
  position: fixed;
  top: 0;
  left: 0;
  width: 0;
  height: 0;
  overflow: visible;
  pointer-events: none;
  z-index: 960;
}

.tn-menu {
  position: fixed;
  min-width: 232px;
  padding: 7px;
  border-radius: 16px;
  background: var(--tn-bg);
  border: 1px solid var(--tn-border);
  box-shadow: 0 18px 42px rgba(102, 37, 23, 0.12), 0 4px 12px rgba(102, 37, 23, 0.05);
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform: translateY(-6px) scale(0.98);
  transform-origin: top center;
  transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), transform 200ms cubic-bezier(0.22, 1, 0.36, 1), visibility 180ms ease;
  box-sizing: border-box;
}
.tn-menu[data-open] {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
  transform: translateY(0) scale(1);
}

.tn-menu-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 11px;
  border: none;
  background: transparent;
  color: var(--tn-fg);
  font-family: inherit;
  font-size: 0.855rem;
  font-weight: 500;
  text-align: left;
  cursor: pointer;
  outline: none;
  transition: background-color 150ms ease, color 150ms ease;
  box-sizing: border-box;
}
.tn-menu-item:hover {
  background: var(--tn-hover-bg);
  color: var(--tn-ink);
}
.tn-menu-item:focus-visible {
  outline: 2px solid rgba(185, 79, 88, 0.45);
  outline-offset: -2px;
}
.tn-menu-item[data-active] {
  background: var(--tn-active-bg);
  color: var(--tn-active-fg);
  font-weight: 600;
}
.tn-menu-item--danger:hover {
  background: #FBECEE;
  color: #A6343F;
}
.tn-menu-ico {
  width: 16px;
  height: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  opacity: 0.88;
}
.tn-menu-sep {
  height: 1px;
  background: var(--tn-border);
  margin: 6px 6px;
}

/* Right slot reserves space for the pinned native Streamlit circular profile popover */
.tn-right {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}
.tn-profile-slot {
  width: 42px;
  height: 42px;
  flex-shrink: 0;
  pointer-events: none;
}

/* Mobile hamburger & drawer */
.tn-burger {
  display: none;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  border: 1px solid var(--tn-border);
  background: #FFFFFF;
  color: var(--tn-ink);
  cursor: pointer;
  outline: none;
  transition: background-color 160ms ease, border-color 160ms ease;
}
.tn-burger:hover {
  background: var(--tn-hover-bg);
}
.tn-burger .tn-burger-close {
  display: none;
}
.tn-burger[aria-expanded="true"] .tn-burger-open {
  display: none;
}
.tn-burger[aria-expanded="true"] .tn-burger-close {
  display: block;
}

.tn-mobile-backdrop {
  position: fixed;
  inset: 74px 0 0 0;
  background: rgba(21, 6, 4, 0.24);
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transition: opacity 200ms ease, visibility 200ms ease;
  z-index: 940;
}
.tn-mobile-backdrop[data-open] {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
}

.tn-mobile-drawer {
  position: fixed;
  top: 74px;
  left: 0;
  right: 0;
  max-height: calc(100vh - 74px);
  max-height: calc(100dvh - 74px);
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  background: var(--tn-bg);
  border-bottom: 1px solid var(--tn-border);
  box-shadow: 0 22px 48px rgba(102, 37, 23, 0.14);
  padding: 12px 16px 18px 16px;
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform: translateY(-10px);
  transition: opacity 200ms cubic-bezier(0.22, 1, 0.36, 1), transform 220ms cubic-bezier(0.22, 1, 0.36, 1), visibility 200ms ease;
  z-index: 945;
  box-sizing: border-box;
  display: none;
  flex-direction: column;
  gap: 4px;
}
.tn-mobile-drawer[data-open] {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
  transform: translateY(0);
}
.tn-profile-head {
  padding: 9px 12px 10px 12px;
}
.tn-profile-fullname {
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--tn-ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tn-profile-handle {
  font-size: 0.74rem;
  color: var(--tn-fg);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tn-mob-link {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 13px;
  border-radius: 12px;
  border: none;
  background: transparent;
  color: var(--tn-fg);
  font-family: inherit;
  font-size: 0.92rem;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  box-sizing: border-box;
}
.tn-mob-link:hover {
  background: var(--tn-hover-bg);
  color: var(--tn-ink);
}
.tn-mob-link[data-active] {
  background: var(--tn-active-bg);
  color: var(--tn-active-fg);
}
.tn-mob-link-left {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
.tn-mob-group-items {
  display: none;
  flex-direction: column;
  gap: 2px;
  padding: 2px 0 6px 26px;
}
.tn-mob-group[data-open] .tn-mob-group-items {
  display: flex;
}
.tn-mob-sub {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 10px;
  border: none;
  background: transparent;
  color: var(--tn-fg);
  font-family: inherit;
  font-size: 0.87rem;
  font-weight: 500;
  text-align: left;
  cursor: pointer;
  box-sizing: border-box;
}
.tn-mob-sub:hover {
  background: var(--tn-hover-bg);
  color: var(--tn-ink);
}
.tn-mob-sub[data-active] {
  background: var(--tn-active-bg);
  color: var(--tn-active-fg);
  font-weight: 600;
}
.tn-caret {
  display: inline-flex;
  align-items: center;
  transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
}
[aria-expanded="true"] > .tn-caret {
  transform: rotate(180deg);
}

/* Tablet */
@media (max-width: 1060px) {
  .gooey-nav {
    --gn-pad: 4px;
    --gn-gap: 2px;
    --gn-font: 12.5px;
    --gn-x: 11px;
    --gn-y: 7px;
  }
  .gooey-nav__icon {
    display: none;
  }
}

/* Mobile */
@media (max-width: 760px) {
  .tn-center {
    display: none;
  }
  .tn-burger {
    display: inline-flex;
  }
  .tn-mobile-drawer {
    display: flex;
  }
  .tn-inner {
    grid-template-columns: auto auto;
    justify-content: space-between;
  }
}
@media (max-width: 400px) {
  .tn-inner {
    padding: 0 12px;
    gap: 8px;
  }
  .tn-brand {
    gap: 8px;
  }
  .tn-brand-mark {
    width: 30px;
    height: 30px;
  }
  .tn-brand-name {
    font-size: 1.28rem;
  }
  .tn-brand-sub {
    display: none;
  }
  .tn-right {
    gap: 6px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .gooey-nav__link, .gooey-nav__caret, .gooey-nav__fallback, .tn-menu, .tn-mobile-backdrop, .tn-mobile-drawer, .tn-menu-item, .tn-caret {
    transition: none !important;
  }
}
"""

_TOP_NAV_JS = r"""
const ICONS = {
  home: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/></svg>',
  chat: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H8l-4 4V5a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2z"/></svg>',
  scan: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7V5a1 1 0 0 1 1-1h2"/><path d="M17 4h2a1 1 0 0 1 1 1v2"/><path d="M20 17v2a1 1 0 0 1-1 1h-2"/><path d="M7 20H5a1 1 0 0 1-1-1v-2"/><circle cx="12" cy="12" r="3"/></svg>',
  chart: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><rect x="7" y="12" width="3" height="6"/><rect x="12" y="8" width="3" height="10"/><rect x="17" y="5" width="3" height="13"/></svg>',
  trend: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg>',
  spa: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c3 4 6 6.5 6 10a6 6 0 0 1-12 0c0-3.5 3-6 6-10Z"/></svg>',
  bag: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 7h12l1 13H5L6 7Z"/><path d="M9 7a3 3 0 0 1 6 0"/></svg>',
  sun: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
  science: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6"/><path d="M10 3v6l-5 9a2 2 0 0 0 1.8 3h10.4a2 2 0 0 0 1.8-3l-5-9V3"/></svg>',
  user: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 20c1.5-4 5-6 8-6s6.5 2 8 6"/></svg>',
  settings: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1.02 1.41 1.1H21a2 2 0 0 1 0 4h-.09c-.64.08-1.15.5-1.51 1.1Z"/></svg>',
  logout: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>',
};

const CARET_SVG = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';

// React Bits GooeyNav WebGL2 SDF Metaball Engine
const MAX_DROPS = 32;
const MAX_PILLS = 4;
const MARGIN = 72;
const LAST_IDX_KEY = '__dermaGooeyLastIdx';

const VERTEX = `#version 300 es
in vec2 aPosition;
void main() {
  gl_Position = vec4(aPosition, 0.0, 1.0);
}`;

const FRAGMENT = `#version 300 es
precision highp float;

uniform vec2 uSize;
uniform float uRatio;
uniform vec4 uPills[${MAX_PILLS}];
uniform vec4 uHover;
uniform vec4 uDrops[${MAX_DROPS}];
uniform vec2 uTails[${MAX_DROPS}];
uniform vec3 uTints[${MAX_DROPS}];
uniform int uCount;
uniform float uSmooth;
uniform vec3 uPill;
uniform vec4 uHoverColor;
uniform float uShadow;

out vec4 outColor;

float sdPill(vec2 p, vec4 box) {
  vec2 extent = max(box.zw, vec2(0.0));
  float r = min(extent.x, extent.y);
  vec2 q = abs(p - box.xy) - extent + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float sdCapsule(vec2 p, vec2 a, vec2 b, float r) {
  vec2 pa = p - a;
  vec2 ba = b - a;
  float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.0001), 0.0, 1.0);
  return length(pa - ba * h) - r;
}

vec4 blend(vec4 a, vec4 b, float k) {
  float h = clamp(0.5 + 0.5 * (b.w - a.w) / k, 0.0, 1.0);
  return vec4(mix(b.rgb, a.rgb, h), mix(b.w, a.w, h) - k * h * (1.0 - h));
}

vec4 field(vec2 p) {
  vec4 shape = vec4(uPill, 1e5);
  for (int i = 0; i < ${MAX_PILLS}; i++) {
    vec4 pill = uPills[i];
    if (pill.z <= 0.0) continue;
    shape = blend(shape, vec4(uPill, sdPill(p, pill)), uSmooth);
  }
  for (int i = 0; i < ${MAX_DROPS}; i++) {
    if (i >= uCount) break;
    vec4 drop = uDrops[i];
    if (drop.z <= 0.0) continue;
    float d = sdCapsule(p, drop.xy, drop.xy - uTails[i], drop.z);
    if (d > shape.w + uSmooth) continue;
    shape = blend(shape, vec4(uTints[i], d), uSmooth);
  }
  return shape;
}

void main() {
  vec2 p = vec2(gl_FragCoord.x, uSize.y * uRatio - gl_FragCoord.y) / uRatio;
  vec4 shape = field(p);
  float d = shape.w;
  float aa = max(fwidth(d), 0.35);
  float body = clamp(0.5 - d / aa, 0.0, 1.0);

  vec2 grad = vec2(dFdx(d), -dFdy(d));
  vec2 n = length(grad) > 0.0001 ? normalize(grad) : vec2(0.0, 1.0);
  float rim = (1.0 - smoothstep(0.0, 1.6, -d)) * max(0.0, -n.y) * 0.28;
  vec3 fill = mix(shape.rgb, vec3(1.0), rim) * (1.0 - 0.06 * max(0.0, n.y) * (1.0 - smoothstep(0.0, 6.0, -d)));

  float lifted = field(p - vec2(0.0, 3.0)).w;
  float shadow = (1.0 - smoothstep(-3.0, 9.0, lifted)) * uShadow * (1.0 - body);

  float hover = clamp(0.5 - sdPill(p, uHover) / aa, 0.0, 1.0) * uHoverColor.a;

  vec4 color = vec4(0.0, 0.0, 0.0, shadow);
  color = vec4(uHoverColor.rgb * hover, hover) + color * (1.0 - hover);
  color = vec4(fill * body, body) + color * (1.0 - body);
  outColor = color;
}`;

const UNIFORMS = [
  'uSize', 'uRatio', 'uPills', 'uHover', 'uDrops', 'uTails', 'uTints',
  'uCount', 'uSmooth', 'uPill', 'uHoverColor', 'uShadow',
];

const parseColor = value => {
  const match = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(value).trim());
  if (match) {
    const hex = match[1].length === 3 ? match[1].replace(/./g, digit => digit + digit) : match[1];
    return [0, 2, 4].map(index => parseInt(hex.slice(index, index + 2), 16) / 255).concat(1);
  }
  const rgba = /rgba?\(([^)]+)\)/i.exec(String(value));
  if (rgba) {
    const parts = rgba[1].split(',').map(part => parseFloat(part));
    return [parts[0] / 255, parts[1] / 255, parts[2] / 255, parts[3] ?? 1];
  }
  return [0.72, 0.3, 0.3, 1];
};

const clamp01 = value => Math.min(1, Math.max(0, value));
const travelEase = t => {
  const x = clamp01(t);
  return x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2;
};
const bezier = (a, b, c, d, t) => {
  const u = 1 - t;
  return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d;
};
const pillPath = (x, y, w, h) => {
  if (w <= 0.5 || h <= 0.5) return '';
  const r = Math.min(w, h) / 2;
  return `M${x + r},${y}H${x + w - r}A${r},${r} 0 0 1 ${x + w},${y + r}V${y + h - r}A${r},${r} 0 0 1 ${x + w - r},${y + h}H${x + r}A${r},${r} 0 0 1 ${x},${y + h - r}V${y + r}A${r},${r} 0 0 1 ${x + r},${y}Z`;
};

const compileShader = (gl, type, source) => {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
};

const buildPipeline = gl => {
  const vs = compileShader(gl, gl.VERTEX_SHADER, VERTEX);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAGMENT);
  const program = gl.createProgram();
  if (!vs || !fs || !program) return null;
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    return null;
  }
  const uniforms = Object.fromEntries(UNIFORMS.map(name => [name, gl.getUniformLocation(program, name)]));
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  return { program, uniforms, buffer, position: gl.getAttribLocation(program, 'aPosition') };
};

const createGooeyEngine = (stage, canvas, list, overlay, fallback, config) => {
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  const gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false });
  const pipeline = gl ? buildPipeline(gl) : null;
  fallback.style.display = pipeline ? 'none' : 'block';
  canvas.style.display = pipeline ? 'block' : 'none';

  const s = {
    animationTime: config.animationTime ?? 600,
    particleCount: config.particleCount ?? 15,
    timeVariance: config.timeVariance ?? 300,
    spread: config.spread ?? 52,
    gooeyness: config.gooeyness ?? 0.5,
    wobble: config.wobble ?? 0.5,
    hoverEffect: config.hoverEffect !== false,
    pillRgb: parseColor(config.color || '#B84C4C'),
    tints: (config.colors || ['#B84C4C', '#C96868', '#D49A93']).map(parseColor),
    hoverRgb: parseColor(config.hoverColor || 'rgba(184, 76, 76, 0.08)'),
    shadow: config.shadow ?? 0.22,
  };

  const view = { width: 0, height: 0 };
  let rects = [];
  let target = -1;
  const pills = new Map();
  const drops = [];
  const hover = { x: 0, y: 0, w: 0, h: 0, alpha: 0, index: -1 };
  const pillData = new Float32Array(MAX_PILLS * 4);
  const dropData = new Float32Array(MAX_DROPS * 4);
  const tailData = new Float32Array(MAX_DROPS * 2);
  const tintData = new Float32Array(MAX_DROPS * 3);
  let raf = 0;
  let last = 0;
  let disposed = false;

  const measure = () => {
    const box = stage.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    view.width = box.width;
    view.height = box.height;
    const outerWidth = box.width + MARGIN * 2;
    const outerHeight = box.height + MARGIN * 2;
    Object.assign(canvas.style, {
      left: `${-MARGIN}px`,
      top: `${-MARGIN}px`,
      width: `${outerWidth}px`,
      height: `${outerHeight}px`,
    });
    const width = Math.max(1, Math.round(outerWidth * ratio));
    const height = Math.max(1, Math.round(outerHeight * ratio));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    rects = Array.from(list.children).map(item => {
      const rect = item.getBoundingClientRect();
      return { x: rect.left - box.left, y: rect.top - box.top, w: rect.width, h: rect.height };
    });
  };

  const trace = (boxes, blobs, smooth) => {
    const field = (x, y) => {
      let d = 1e5;
      const merge = value => {
        const h = clamp01(0.5 + (0.5 * (value - d)) / smooth);
        d = value + (d - value) * h - smooth * h * (1 - h);
      };
      for (const box of boxes) {
        const r = Math.min(box.hw, box.hh);
        const qx = Math.abs(x - box.cx) - box.hw + r;
        const qy = Math.abs(y - box.cy) - box.hh + r;
        merge(Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - r);
      }
      for (const blob of blobs) {
        const px = x - blob.x;
        const py = y - blob.y;
        const bx = -blob.tx;
        const by = -blob.ty;
        const span = bx * bx + by * by;
        const h = span > 0.0001 ? clamp01((px * bx + py * by) / span) : 0;
        const value = Math.hypot(px - bx * h, py - by * h) - blob.r;
        if (value > d + smooth) continue;
        merge(value);
      }
      return d;
    };
    const step = 2;
    const parts = [];
    for (let y = 0; y < view.height; y += 1) {
      const cy = y + 0.5;
      let previous = field(0, cy);
      let start = previous < 0 ? 0 : null;
      for (let x = step; x <= view.width + step; x += step) {
        const value = field(Math.min(x, view.width), cy);
        if ((previous < 0) !== (value < 0)) {
          const cross = x - step + (step * previous) / (previous - value);
          if (value < 0) start = cross;
          else if (start !== null) {
            parts.push(`M${start.toFixed(1)},${y}H${cross.toFixed(1)}V${y + 1}H${start.toFixed(1)}Z`);
            start = null;
          }
        }
        previous = value;
      }
      if (start !== null) parts.push(`M${start.toFixed(1)},${y}H${view.width}V${y + 1}H${start.toFixed(1)}Z`);
    }
    return parts.join('');
  };

  const getPill = index => {
    if (!pills.has(index)) pills.set(index, { mass: 0, scale: 0, velocity: 0, outgoing: 0 });
    return pills.get(index);
  };

  const getShape = (index, amount) => {
    const rect = rects[index];
    if (!rect || amount <= 0.002) return null;
    const h = rect.h * Math.min(1.08, 0.42 + 0.58 * Math.sqrt(Math.max(0, amount)));
    const w = Math.max(h, rect.w * Math.max(0, amount) ** 0.75);
    return { x: rect.x + rect.w / 2 - w / 2, y: rect.y + rect.h / 2 - h / 2, w, h };
  };

  const planDrop = (drop, index, now, fresh) => {
    const rect = rects[index];
    if (!rect) return;
    const reach = Math.max(0, s.spread);
    const ex = rect.x + rect.w / 2 + (Math.random() - 0.5) * rect.w * 0.45;
    const ey = rect.y + rect.h / 2 + (Math.random() - 0.5) * rect.h * 0.2;
    const base = Math.max(0.15, s.animationTime / 1000);
    const variance = (Math.random() - 0.5) * (Math.max(0, s.timeVariance) / 1000);
    const duration = Math.max(0.15, base * (0.62 + Math.random() * 0.32) + variance * 0.6);
    const out = Math.random() * Math.PI * 2;
    const into = Math.random() * Math.PI * 2;
    const burst = reach * (0.7 + Math.random() * 0.6);
    const swing = reach * (0.55 + Math.random() * 0.55);
    const carry = Math.min(duration / 3, 0.12);
    drop.index = index;
    drop.start = now;
    drop.duration = duration;
    drop.path = [
      drop.x, drop.y,
      fresh ? drop.x + Math.cos(out) * burst * 1.6 : drop.x + drop.vx * carry,
      fresh ? drop.y + Math.sin(out) * burst * 1.6 : drop.y + drop.vy * carry,
      ex + Math.cos(into) * swing * 1.5,
      ey + Math.sin(into) * swing * 1.5,
      ex, ey,
    ];
  };

  const emitDrops = (from, to, now) => {
    const source = pills.get(from);
    const rect = rects[from];
    if (!source || !rect || !rects[to]) return;
    const available = source.mass - source.outgoing;
    if (available <= 0.002) return;
    const room = MAX_DROPS - drops.length;
    const count = Math.min(room, Math.max(1, Math.round(Math.max(1, s.particleCount) * available)));
    if (count <= 0) return;
    const windowMs = Math.max(0.15, s.animationTime / 1000) * 0.16;
    for (let i = 0; i < count; i++) {
      const mass = available / count;
      source.outgoing += mass;
      drops.push({
        x: rect.x + rect.w / 2 + (Math.random() - 0.5) * rect.w * 0.6,
        y: rect.y + rect.h / 2 + (Math.random() - 0.5) * rect.h * 0.3,
        vx: 0, vy: 0, mass,
        size: 0.8 + Math.random() * 0.4,
        given: 0, source: from, index: to,
        leave: now + Math.random() * windowMs * 1000,
        emerged: 0, absorbed: 0, state: 'waiting',
        tint: s.tints.length ? s.tints[Math.floor(Math.random() * s.tints.length)] : null,
      });
    }
  };

  const render = () => {
    const height = rects[target]?.h ?? rects[0]?.h ?? 36;
    const smooth = height * (0.18 + 0.5 * clamp01(s.gooeyness));
    const boxes = [];
    const blobs = [];
    for (const [index, st] of pills) {
      const box = getShape(index, st.scale);
      if (box) boxes.push({ cx: box.x + box.w / 2, cy: box.y + box.h / 2, hw: box.w / 2, hh: box.h / 2 });
    }
    for (const drop of drops) {
      if (drop.state === 'waiting') continue;
      const radius = 0.26 * height * drop.size * Math.min(drop.emerged, 1 - drop.absorbed);
      if (radius <= 0.05) continue;
      const speed = Math.hypot(drop.vx, drop.vy);
      const length = Math.min(radius * 1.1, speed * 0.018);
      blobs.push({
        x: drop.x, y: drop.y, r: radius,
        tx: speed > 0.01 ? (drop.vx / speed) * length : 0,
        ty: speed > 0.01 ? (drop.vy / speed) * length : 0,
        tint: drop.tint,
      });
    }

    if (boxes.length === 1 && !blobs.length) {
      const box = boxes[0];
      overlay.style.clipPath = `path('${pillPath(box.cx - box.hw, box.cy - box.hh, box.hw * 2, box.hh * 2)}')`;
      overlay.style.visibility = 'visible';
    } else if (!boxes.length && !blobs.length) {
      overlay.style.clipPath = 'inset(100%)';
      overlay.style.visibility = 'hidden';
    } else {
      overlay.style.clipPath = `path('${trace(boxes, blobs, smooth) || 'M0,0Z'}')`;
      overlay.style.visibility = 'visible';
    }

    if (!pipeline || !gl) {
      const box = target >= 0 ? getShape(target, 1) : null;
      if (box) {
        fallback.style.transform = `translate(${box.x.toFixed(2)}px, ${box.y.toFixed(2)}px)`;
        fallback.style.width = `${box.w}px`;
        fallback.style.height = `${box.h}px`;
      }
      fallback.style.opacity = box ? '1' : '0';
      return;
    }

    let slot = 0;
    for (const box of boxes) {
      if (slot >= MAX_PILLS) break;
      pillData[slot * 4] = box.cx + MARGIN;
      pillData[slot * 4 + 1] = box.cy + MARGIN;
      pillData[slot * 4 + 2] = box.hw;
      pillData[slot * 4 + 3] = box.hh;
      slot += 1;
    }
    pillData.fill(0, slot * 4);

    let count = 0;
    for (const blob of blobs) {
      if (count >= MAX_DROPS) break;
      dropData[count * 4] = blob.x + MARGIN;
      dropData[count * 4 + 1] = blob.y + MARGIN;
      dropData[count * 4 + 2] = blob.r;
      dropData[count * 4 + 3] = 0;
      tailData[count * 2] = blob.tx;
      tailData[count * 2 + 1] = blob.ty;
      const tint = blob.tint || s.pillRgb;
      tintData[count * 3] = tint[0];
      tintData[count * 3 + 1] = tint[1];
      tintData[count * 3 + 2] = tint[2];
      count += 1;
    }

    const { program, uniforms, buffer, position } = pipeline;
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    gl.uniform2f(uniforms.uSize, view.width + MARGIN * 2, view.height + MARGIN * 2);
    gl.uniform1f(uniforms.uRatio, canvas.width / Math.max(1, view.width + MARGIN * 2));
    gl.uniform4fv(uniforms.uPills, pillData);
    gl.uniform4f(uniforms.uHover, hover.x + MARGIN, hover.y + MARGIN, hover.w / 2, hover.h / 2);
    gl.uniform4fv(uniforms.uDrops, dropData);
    gl.uniform2fv(uniforms.uTails, tailData);
    gl.uniform3fv(uniforms.uTints, tintData);
    gl.uniform1i(uniforms.uCount, count);
    gl.uniform1f(uniforms.uSmooth, smooth);
    gl.uniform3f(uniforms.uPill, s.pillRgb[0], s.pillRgb[1], s.pillRgb[2]);
    gl.uniform4f(uniforms.uHoverColor, s.hoverRgb[0], s.hoverRgb[1], s.hoverRgb[2], s.hoverRgb[3] * hover.alpha);
    gl.uniform1f(uniforms.uShadow, s.shadow);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  };

  const frame = now => {
    raf = 0;
    if (disposed) return;
    const dt = Math.min(0.05, (now - last) / 1000 || 0);
    last = now;
    const emergeTime = 0.09;
    const absorbTime = 0.12;

    for (let i = drops.length - 1; i >= 0; i--) {
      const drop = drops[i];
      if (drop.state === 'waiting') {
        if (now < drop.leave) continue;
        drop.state = 'flying';
        planDrop(drop, drop.index, now, true);
      }
      if (drop.state === 'flying') {
        drop.emerged = Math.min(1, drop.emerged + dt / emergeTime);
        const source = pills.get(drop.source);
        if (source && drop.given < drop.mass) {
          const step = Math.min(drop.mass * (dt / emergeTime), drop.mass - drop.given);
          source.mass = Math.max(0, source.mass - step);
          source.outgoing = Math.max(0, source.outgoing - step);
          drop.given += step;
        }
        const t = clamp01((now - drop.start) / 1000 / drop.duration);
        const eased = travelEase(t);
        const [x0, y0, x1, y1, x2, y2, x3, y3] = drop.path;
        const x = bezier(x0, x1, x2, x3, eased);
        const y = bezier(y0, y1, y2, y3, eased);
        if (dt > 0) {
          drop.vx = (x - drop.x) / dt;
          drop.vy = (y - drop.y) / dt;
        }
        drop.x = x;
        drop.y = y;
        if (t >= 1) drop.state = 'absorbing';
      }
      if (drop.state === 'absorbing') {
        const step = Math.min(1 - drop.absorbed, dt / absorbTime);
        drop.absorbed += step;
        drop.vx *= 0.8;
        drop.vy *= 0.8;
        const host = getPill(drop.index);
        host.mass = Math.min(1, host.mass + drop.mass * step);
        if (drop.absorbed >= 1) drops.splice(i, 1);
      }
    }

    const zeta = reduced ? 1 : 1 - 0.72 * clamp01(s.wobble);
    const omega = 26;
    const steps = Math.max(1, Math.ceil(dt / (1 / 240)));
    const h = dt / steps;
    for (const [index, st] of pills) {
      for (let n = 0; n < steps; n++) {
        st.velocity += (omega * omega * (st.mass - st.scale) - 2 * zeta * omega * st.velocity) * h;
        st.scale += st.velocity * h;
      }
      if (index !== target && st.mass <= 0.002 && st.outgoing <= 0.002 && Math.abs(st.scale) < 0.004) {
        pills.delete(index);
      }
    }

    if (hover.index >= 0 && rects[hover.index]) {
      const rect = rects[hover.index];
      const k = 1 - Math.exp(-dt / 0.06);
      hover.x += (rect.x + rect.w / 2 - hover.x) * k;
      hover.y += (rect.y + rect.h / 2 - hover.y) * k;
      hover.w += (rect.w - hover.w) * k;
      hover.h += (rect.h - hover.h) * k;
    }
    const hoverGoal = s.hoverEffect && hover.index >= 0 && hover.index !== target ? 1 : 0;
    hover.alpha += (hoverGoal - hover.alpha) * (1 - Math.exp(-dt / 0.08));

    render();

    const host = target >= 0 ? pills.get(target) : null;
    const resting =
      drops.length === 0 &&
      ((target < 0 && pills.size === 0) ||
        (pills.size === 1 && host && Math.abs(host.mass - host.scale) < 0.0008 && Math.abs(host.velocity) < 0.004));
    const hoverRect = rects[hover.index];
    const hovering =
      Math.abs(hoverGoal - hover.alpha) > 0.003 ||
      (hoverRect && Math.abs(hoverRect.x + hoverRect.w / 2 - hover.x) + Math.abs(hoverRect.w - hover.w) > 0.1);
    if (!resting || hovering) raf = requestAnimationFrame(frame);
    else {
      if (host) {
        host.mass = 1;
        host.scale = 1;
        host.velocity = 0;
      }
      hover.alpha = hoverGoal;
      render();
    }
  };

  const wake = () => {
    if (raf || disposed) return;
    last = performance.now();
    raf = requestAnimationFrame(frame);
  };

  const settle = index => {
    pills.clear();
    drops.length = 0;
    target = index;
    if (index >= 0 && rects[index]) {
      const st = getPill(index);
      st.mass = 1;
      st.scale = 1;
      st.velocity = 0;
    }
    render();
  };

  const go = (index, animate) => {
    if (index === target) return;
    if (index < 0 || !rects[index] || !animate || reduced || target < 0) {
      settle(index);
      return;
    }
    const now = performance.now();
    target = index;
    getPill(index);
    for (const drop of drops) {
      drop.index = index;
      if (drop.state === 'flying') planDrop(drop, index, now, false);
      if (drop.state === 'absorbing') {
        drop.state = 'flying';
        drop.mass *= 1 - drop.absorbed;
        drop.absorbed = 0;
        planDrop(drop, index, now, false);
      }
    }
    for (const from of [...pills.keys()]) {
      if (from !== index) emitDrops(from, index, now);
    }
    wake();
  };

  const onOver = event => {
    const item = event.target.closest?.('[data-gooey-index]');
    if (!item || !list.contains(item)) return;
    const index = Number(item.dataset.gooeyIndex);
    const rect = rects[index];
    if (!rect) return;
    if (hover.alpha < 0.01) {
      hover.x = rect.x + rect.w / 2;
      hover.y = rect.y + rect.h / 2;
      hover.w = rect.w;
      hover.h = rect.h;
    }
    hover.index = index;
    wake();
  };

  const onLeave = () => {
    hover.index = -1;
    wake();
  };

  const resizeObserver = new ResizeObserver(() => {
    measure();
    if (!drops.length) settle(target);
    else render();
  });
  resizeObserver.observe(stage);
  resizeObserver.observe(list);

  list.addEventListener('pointerover', onOver);
  list.addEventListener('pointerleave', onLeave);

  measure();
  document.fonts?.ready.then(() => {
    if (disposed) return;
    measure();
    if (!drops.length) settle(target);
  });

  return {
    settle,
    go: index => go(index, true),
    measure,
    getRect: index => list.children[index]?.getBoundingClientRect() || null,
    destroy: () => {
      disposed = true;
      cancelAnimationFrame(raf);
      resizeObserver.disconnect();
      list.removeEventListener('pointerover', onOver);
      list.removeEventListener('pointerleave', onLeave);
      if (gl && pipeline) {
        gl.deleteBuffer(pipeline.buffer);
        gl.deleteProgram(pipeline.program);
      }
    },
  };
};

const store = new WeakMap();

export default function(component) {
  const { data, parentElement, setTriggerValue } = component;
  const root = parentElement.querySelector('.tn-root');
  if (!root || !data) return;

  const bar = root.querySelector('.tn-bar');
  const brandBtn = root.querySelector('.tn-brand');
  const stage = root.querySelector('.gooey-nav__stage');
  const canvas = root.querySelector('.gooey-nav__canvas');
  const list = root.querySelector('[data-gooey-list]');
  const overlay = root.querySelector('[data-gooey-overlay]');
  const fallback = root.querySelector('.gooey-nav__fallback');
  const dropdownLayer = root.querySelector('.tn-dropdown-layer');
  const burgerBtn = root.querySelector('.tn-burger');
  const mobileBackdrop = root.querySelector('.tn-mobile-backdrop');
  const mobileDrawer = root.querySelector('.tn-mobile-drawer');

  const navItems = Array.isArray(data.items) ? data.items : [];
  const activeKey = String(data.active || 'dashboard');
  const user = data.user || {};
  const logoutAction = String(data.logoutAction || '__logout__');

  const findActiveTopIndex = () => {
    for (let i = 0; i < navItems.length; i++) {
      const entry = navItems[i];
      if (entry.type === 'link' && entry.value === activeKey) return i;
      if (entry.type === 'dropdown' && (entry.items || []).some(it => it.value === activeKey)) return i;
    }
    return -1;
  };
  const activeTopIndex = findActiveTopIndex();

  let state = store.get(root);
  if (!state) {
    state = { openDropdown: null, mobileOpen: false, mobExpanded: new Set(), cleanups: [], engine: null, prevIdx: -1 };
    store.set(root, state);
  } else {
    state.cleanups.forEach(fn => fn());
    state.cleanups = [];
    if (state.engine) {
      state.engine.destroy();
      state.engine = null;
    }
  }

  const menuById = new Map();
  const triggerById = new Map();

  const positionMenu = id => {
    const menu = menuById.get(id);
    const trigger = triggerById.get(id);
    if (!menu || !trigger) return;
    const rect = trigger.getBoundingClientRect();
    const menuW = Math.max(232, menu.offsetWidth || 232);
    const vw = window.innerWidth || 1280;
    const desiredLeft = rect.left + rect.width * 0.5 - menuW * 0.5;
    const clampedLeft = Math.max(12, Math.min(vw - menuW - 12, desiredLeft));
    menu.style.left = `${clampedLeft.toFixed(1)}px`;
    menu.style.top = `${(bar.getBoundingClientRect().bottom + 8).toFixed(1)}px`;
  };

  const syncOpenState = () => {
    menuById.forEach((menu, id) => {
      const isOpen = state.openDropdown === id;
      const trig = triggerById.get(id);
      if (isOpen) {
        positionMenu(id);
        menu.setAttribute('data-open', '');
        trig?.setAttribute('aria-expanded', 'true');
        trig?.closest('.gooey-nav__item')?.setAttribute('data-open', '');
      } else {
        menu.removeAttribute('data-open');
        trig?.setAttribute('aria-expanded', 'false');
        trig?.closest('.gooey-nav__item')?.removeAttribute('data-open');
      }
    });

    burgerBtn.setAttribute('aria-expanded', String(state.mobileOpen));
    if (state.mobileOpen) {
      mobileDrawer.setAttribute('data-open', '');
      mobileBackdrop.setAttribute('data-open', '');
    } else {
      mobileDrawer.removeAttribute('data-open');
      mobileBackdrop.removeAttribute('data-open');
    }
  };

  const closeAll = () => {
    state.openDropdown = null;
    state.mobileOpen = false;
    syncOpenState();
  };

  const bind = (el, evt, handler) => {
    el.addEventListener(evt, handler);
    state.cleanups.push(() => el.removeEventListener(evt, handler));
  };

  const navigateTo = (value, targetTopIdx) => {
    state.openDropdown = null;
    state.mobileOpen = false;
    syncOpenState();
    if (value === logoutAction) {
      setTriggerValue('selected', logoutAction);
      return;
    }
    if (value && value !== activeKey) {
      if (typeof window !== 'undefined') window[LAST_IDX_KEY] = activeTopIndex;
      if (targetTopIdx >= 0 && state.engine) state.engine.go(targetTopIdx);
      setTriggerValue('selected', value);
    }
  };

  // Build mirrored GooeyNav item lists (interactive + active white-ink clipped overlay)
  const buildLabelContent = (entry, includeCaret) => {
    const frag = document.createDocumentFragment();
    if (entry.icon && ICONS[entry.icon]) {
      const ico = document.createElement('span');
      ico.className = 'gooey-nav__icon';
      ico.setAttribute('aria-hidden', 'true');
      ico.innerHTML = ICONS[entry.icon];
      frag.appendChild(ico);
    }
    const lbl = document.createElement('span');
    lbl.className = 'gooey-nav__label';
    lbl.textContent = entry.label;
    frag.appendChild(lbl);
    if (includeCaret && entry.type === 'dropdown') {
      const caret = document.createElement('span');
      caret.className = 'gooey-nav__caret';
      caret.setAttribute('aria-hidden', 'true');
      caret.innerHTML = CARET_SVG;
      frag.appendChild(caret);
    }
    return frag;
  };

  list.innerHTML = '';
  overlay.innerHTML = '';
  dropdownLayer.innerHTML = '';

  navItems.forEach((entry, index) => {
    const li = document.createElement('li');
    li.className = 'gooey-nav__item';
    li.setAttribute('data-gooey-index', String(index));
    if (index === activeTopIndex) li.setAttribute('data-active', '');

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'gooey-nav__link';
    if (entry.type === 'link' && entry.value === activeKey) btn.setAttribute('aria-current', 'page');
    if (entry.type === 'dropdown') {
      btn.setAttribute('aria-haspopup', 'menu');
      btn.setAttribute('aria-expanded', 'false');
    }
    btn.appendChild(buildLabelContent(entry, true));
    li.appendChild(btn);
    list.appendChild(li);

    // Mirror item in active overlay
    const oli = document.createElement('li');
    oli.className = 'gooey-nav__item';
    const ospan = document.createElement('span');
    ospan.className = 'gooey-nav__link';
    ospan.appendChild(buildLabelContent(entry, true));
    oli.appendChild(ospan);
    overlay.appendChild(oli);

    if (entry.type === 'link') {
      bind(btn, 'click', e => {
        e.preventDefault();
        navigateTo(entry.value, index);
      });
    } else if (entry.type === 'dropdown') {
      triggerById.set(entry.id, btn);
      const menu = document.createElement('div');
      menu.className = 'tn-menu';
      menu.setAttribute('role', 'menu');
      menu.setAttribute('aria-label', entry.label);

      (entry.items || []).forEach(it => {
        const mi = document.createElement('button');
        mi.type = 'button';
        mi.className = 'tn-menu-item';
        mi.setAttribute('role', 'menuitem');
        if (it.value === activeKey) {
          mi.setAttribute('data-active', '');
          mi.setAttribute('aria-current', 'page');
        }
        const ico = document.createElement('span');
        ico.className = 'tn-menu-ico';
        ico.setAttribute('aria-hidden', 'true');
        ico.innerHTML = ICONS[it.icon] || '';
        const txt = document.createElement('span');
        txt.textContent = it.label;
        mi.appendChild(ico);
        mi.appendChild(txt);
        bind(mi, 'click', e => {
          e.preventDefault();
          navigateTo(it.value, index);
        });
        menu.appendChild(mi);
      });

      menuById.set(entry.id, menu);
      dropdownLayer.appendChild(menu);

      bind(btn, 'click', e => {
        e.preventDefault();
        e.stopPropagation();
        state.openDropdown = state.openDropdown === entry.id ? null : entry.id;
        syncOpenState();
      });
    }
  });

  // Boot React Bits GooeyNav WebGL2 engine with terracotta-rose & blush liquid droplets
  const engine = createGooeyEngine(stage, canvas, list, overlay, fallback, {
    color: '#B84C4C',
    colors: ['#B84C4C', '#C96868', '#D49A93'],
    hoverColor: 'rgba(184, 76, 76, 0.08)',
    shadow: 0.22,
    particleCount: 15,
    spread: 52,
    animationTime: 600,
    timeVariance: 260,
    gooeyness: 0.52,
    wobble: 0.48,
    hoverEffect: true,
  });
  state.engine = engine;

  // Trigger cross-page droplet flight from the previously active pill index
  const lastIdx = typeof window !== 'undefined' && typeof window[LAST_IDX_KEY] === 'number'
    ? window[LAST_IDX_KEY]
    : activeTopIndex;
  if (lastIdx >= 0 && lastIdx !== activeTopIndex && activeTopIndex >= 0) {
    engine.settle(lastIdx);
    const rafId = requestAnimationFrame(() => engine.go(activeTopIndex));
    state.cleanups.push(() => cancelAnimationFrame(rafId));
  } else {
    engine.settle(activeTopIndex);
  }
  if (typeof window !== 'undefined') window[LAST_IDX_KEY] = activeTopIndex;

  // Build mobile drawer
  mobileDrawer.innerHTML = '';
  const fullName = String(user.fullName || user.username || 'Member');
  const handle = user.username ? `@${user.username}` : '';
  const metaLine = user.email ? (handle ? `${handle} · ${user.email}` : user.email) : handle;

  navItems.forEach((entry, index) => {
    if (entry.type === 'link') {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tn-mob-link';
      if (entry.value === activeKey) {
        btn.setAttribute('data-active', '');
        btn.setAttribute('aria-current', 'page');
      }
      const left = document.createElement('span');
      left.className = 'tn-mob-link-left';
      const ico = document.createElement('span');
      ico.className = 'tn-menu-ico';
      ico.setAttribute('aria-hidden', 'true');
      ico.innerHTML = ICONS[entry.icon] || '';
      const txt = document.createElement('span');
      txt.textContent = entry.label;
      left.appendChild(ico);
      left.appendChild(txt);
      btn.appendChild(left);
      bind(btn, 'click', e => {
        e.preventDefault();
        navigateTo(entry.value, index);
      });
      mobileDrawer.appendChild(btn);
    } else if (entry.type === 'dropdown') {
      const grp = document.createElement('div');
      grp.className = 'tn-mob-group';
      const items = Array.isArray(entry.items) ? entry.items : [];
      const hasActiveChild = items.some(it => it.value === activeKey);
      if (hasActiveChild) state.mobExpanded.add(entry.id);
      if (state.mobExpanded.has(entry.id)) grp.setAttribute('data-open', '');

      const head = document.createElement('button');
      head.type = 'button';
      head.className = 'tn-mob-link';
      head.setAttribute('aria-expanded', String(state.mobExpanded.has(entry.id)));
      if (hasActiveChild) head.setAttribute('data-active', '');
      const lbl = document.createElement('span');
      lbl.textContent = entry.label;
      const caret = document.createElement('span');
      caret.className = 'tn-caret';
      caret.setAttribute('aria-hidden', 'true');
      caret.innerHTML = CARET_SVG;
      head.appendChild(lbl);
      head.appendChild(caret);

      const subWrap = document.createElement('div');
      subWrap.className = 'tn-mob-group-items';
      items.forEach(it => {
        const sb = document.createElement('button');
        sb.type = 'button';
        sb.className = 'tn-mob-sub';
        if (it.value === activeKey) {
          sb.setAttribute('data-active', '');
          sb.setAttribute('aria-current', 'page');
        }
        const ico = document.createElement('span');
        ico.className = 'tn-menu-ico';
        ico.setAttribute('aria-hidden', 'true');
        ico.innerHTML = ICONS[it.icon] || '';
        const txt = document.createElement('span');
        txt.textContent = it.label;
        sb.appendChild(ico);
        sb.appendChild(txt);
        bind(sb, 'click', e => {
          e.preventDefault();
          navigateTo(it.value, index);
        });
        subWrap.appendChild(sb);
      });

      bind(head, 'click', e => {
        e.preventDefault();
        if (state.mobExpanded.has(entry.id)) state.mobExpanded.delete(entry.id);
        else state.mobExpanded.add(entry.id);
        const nowOpen = state.mobExpanded.has(entry.id);
        head.setAttribute('aria-expanded', String(nowOpen));
        if (nowOpen) grp.setAttribute('data-open', '');
        else grp.removeAttribute('data-open');
      });

      grp.appendChild(head);
      grp.appendChild(subWrap);
      mobileDrawer.appendChild(grp);
    }
  });

  const mobSep = document.createElement('div');
  mobSep.className = 'tn-menu-sep';
  mobileDrawer.appendChild(mobSep);

  const head = document.createElement('div');
  head.className = 'tn-profile-head';
  const fn = document.createElement('div');
  fn.className = 'tn-profile-fullname';
  fn.textContent = fullName;
  const hd = document.createElement('div');
  hd.className = 'tn-profile-handle';
  hd.textContent = metaLine || 'DermaAI Member';
  head.appendChild(fn);
  head.appendChild(hd);
  mobileDrawer.appendChild(head);

  const addMobAccountItem = (label, iconKey, value, danger) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tn-mob-sub' + (danger ? ' tn-menu-item--danger' : '');
    if (value === activeKey && !danger) {
      btn.setAttribute('data-active', '');
      btn.setAttribute('aria-current', 'page');
    }
    const ico = document.createElement('span');
    ico.className = 'tn-menu-ico';
    ico.setAttribute('aria-hidden', 'true');
    ico.innerHTML = ICONS[iconKey] || '';
    const txt = document.createElement('span');
    txt.textContent = label;
    btn.appendChild(ico);
    btn.appendChild(txt);
    bind(btn, 'click', e => {
      e.preventDefault();
      navigateTo(value, -1);
    });
    mobileDrawer.appendChild(btn);
  };
  addMobAccountItem('User Profile', 'user', 'skin_profile', false);
  addMobAccountItem('Settings & Privacy', 'settings', 'settings', false);
  addMobAccountItem('Logout', 'logout', logoutAction, true);

  bind(brandBtn, 'click', e => {
    e.preventDefault();
    navigateTo('dashboard', 0);
  });
  bind(burgerBtn, 'click', e => {
    e.preventDefault();
    e.stopPropagation();
    state.mobileOpen = !state.mobileOpen;
    state.openDropdown = null;
    syncOpenState();
  });
  bind(mobileBackdrop, 'click', () => closeAll());
  bind(window, 'resize', () => {
    if (state.openDropdown) positionMenu(state.openDropdown);
  });
  bind(document, 'pointerdown', e => {
    if (!state.openDropdown && !state.mobileOpen) return;
    const path = typeof e.composedPath === 'function' ? e.composedPath() : [];
    if (path.includes(bar) || path.includes(dropdownLayer) || path.includes(mobileDrawer)) return;
    closeAll();
  });
  bind(document, 'keydown', e => {
    if (e.key === 'Escape' && (state.openDropdown || state.mobileOpen)) closeAll();
  });

  syncOpenState();

  return () => {
    state.cleanups.forEach(fn => fn());
    state.cleanups = [];
    if (state.engine) {
      state.engine.destroy();
      state.engine = null;
    }
  };
}
"""

_TOP_NAV_COMPONENT = st.components.v2.component(
    "dermaai_top_nav",
    html=_TOP_NAV_HTML,
    css=_TOP_NAV_CSS,
    js=_TOP_NAV_JS,
    isolate_styles=True,
)


def _user_initials(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    if parts:
        return parts[0][:2].upper()
    return "DA"


def render_authenticated_top_nav(current_url_path: str) -> str | None:
    """Render the full-width GooeyNav horizontal top navigation bar and return any selected route/action."""
    user = st.session_state.get("auth_user") or {}
    raw_name = str(user.get("full_name") or user.get("username") or "Member")
    active_key = resolve_active_key(current_url_path)

    st.markdown(_AUTHENTICATED_LAYOUT_CSS, unsafe_allow_html=True)
    st.html('<span class="derma-topnav-page-marker" style="display:none;" aria-hidden="true"></span>')

    result = _TOP_NAV_COMPONENT(
        data={
            "items": NAV_LINKS,
            "active": active_key,
            "logoutAction": LOGOUT_ACTION,
            "user": {
                "fullName": raw_name,
                "username": str(user.get("username") or ""),
                "email": str(user.get("email") or ""),
                "initials": _user_initials(raw_name),
            },
        },
        key="derma_authenticated_top_nav",
        width="content",
        height="content",
        on_selected_change=lambda: None,
    )

    selected = getattr(result, "selected", None)
    return str(selected) if selected else None
