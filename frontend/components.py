"""Shared Streamlit UI helpers, luxury editorial theme, skeleton loaders, and chart components."""

import base64
from functools import lru_cache
import html
import importlib
import json
from pathlib import Path
import re
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from frontend.api_client import APIError, DermaAPIClient
from frontend.glossy_cards import GLOSSY_CARDS_CSS
import utils.currency as _currency_module

# Reload utils.currency if a long-running Streamlit session cached an older copy before edits.
if not hasattr(_currency_module, "normalize_price_range_label") or not hasattr(
    _currency_module, "extract_item_price_inr"
):
    _currency_module = importlib.reload(_currency_module)

from utils.currency import (
    extract_item_price_inr,
    format_budget_label,
    format_inr,
    normalize_match_score,
    normalize_price_range_label,
)

ASSETS_IMAGES_DIR = Path(__file__).resolve().parent / "assets" / "images"

CATEGORY_IMAGE_MAP: dict[str, str] = {
    "cleanser": "product_cleanser.jpg",
    "moisturizer": "product_moisturizer.jpg",
    "sunscreen": "product_sunscreen.jpg",
    "serum": "product_serum.jpg",
    "night treatment": "product_night_treatment.jpg",
}

ATTRIBUTE_LABELS: dict[str, dict[str, str]] = {
    "textures_raised_or_bumpy": {
        "label": "Raised Skin Texture",
        "explanation": "Noticeable raised spots, small bumps, or uneven surface texture.",
    },
    "textures_rough_or_flaky": {
        "label": "Rough or Dry Texture",
        "explanation": "Dry patches, mild flakiness, or a rougher surface feel.",
    },
    "textures_flat": {
        "label": "Smooth Skin Texture",
        "explanation": "Even, flat surface areas without raised bumps or flaking.",
    },
    "textures_fluid_filled": {
        "label": "Visible Surface Bumps",
        "explanation": "Localized surface bumps that benefit from gentle, non-irritating care.",
    },
    "symptom_darkening": {
        "label": "Skin Tone Darkening",
        "explanation": "Areas with deeper tone, post-blemish marks, or uneven pigmentation.",
    },
    "color_darkening": {
        "label": "Skin Tone Darkening",
        "explanation": "Areas with deeper tone, post-blemish marks, or uneven pigmentation.",
    },
    "symptoms_itchy": {
        "label": "Redness & Sensitivity",
        "explanation": "Surface redness or signs of skin sensitivity.",
    },
    "raised_or_bumpy": {
        "label": "Raised Skin Texture",
        "explanation": "Noticeable raised spots, small bumps, or uneven surface texture.",
    },
    "rough_or_flaky": {
        "label": "Rough or Dry Texture",
        "explanation": "Dry patches, mild flakiness, or a rougher surface feel.",
    },
    "flat": {
        "label": "Smooth Skin Texture",
        "explanation": "Even, flat surface areas without raised bumps or flaking.",
    },
    "fluid_filled": {
        "label": "Visible Surface Bumps",
        "explanation": "Localized surface bumps that benefit from gentle, non-irritating care.",
    },
    "darkening": {
        "label": "Skin Tone Darkening",
        "explanation": "Areas with deeper tone, post-blemish marks, or uneven pigmentation.",
    },
    "sensitivity": {
        "label": "Redness & Sensitivity",
        "explanation": "Surface redness or signs of skin sensitivity.",
    },
    "oiliness": {
        "label": "Surface Oiliness",
        "explanation": "Excess midday shine or sebum buildup.",
    },
    "uneven_tone": {
        "label": "Uneven Skin Tone",
        "explanation": "Localized tone variation across facial zones.",
    },
    "uneven_texture": {
        "label": "Uneven Skin Texture",
        "explanation": "Areas with varied surface smoothness.",
    },
    "dryness": {
        "label": "Surface Dryness",
        "explanation": "Tight or moisture-depleted outer skin patches.",
    },
    "tightness": {
        "label": "Skin Tightness",
        "explanation": "Dry tightness commonly felt after cleansing.",
    },
    "congestion": {
        "label": "Pore Congestion",
        "explanation": "Clogged pores in oil-prone areas.",
    },
}


def format_attribute_name(key: str) -> str:
    """Convert raw backend attribute keys into plain-language display labels."""
    cleaned = key.strip().lower()
    if cleaned in ATTRIBUTE_LABELS:
        return ATTRIBUTE_LABELS[cleaned]["label"]
    return key.replace("_", " ").title()


_RAW_KEY_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (r"\btextures_raised_or_bumpy\b", "Raised Skin Texture"),
    (r"\braised_or_bumpy\b", "Raised Skin Texture"),
    (r"\btextures_rough_or_flaky\b", "Rough or Dry Texture"),
    (r"\brough_or_flaky\b", "Rough or Dry Texture"),
    (r"\btextures_flat\b", "Smooth Skin Texture"),
    (r"\btextures_fluid_filled\b", "Visible Surface Bumps"),
    (r"\bfluid_filled\b", "Visible Surface Bumps"),
    (r"\bsymptom_darkening\b", "Skin Tone Darkening"),
    (r"\bcolor_darkening\b", "Skin Tone Darkening"),
    (r"\bsymptoms_itchy\b", "Redness & Sensitivity"),
    (r"\buneven_tone\b", "Uneven Skin Tone"),
    (r"\buneven_texture\b", "Uneven Skin Texture"),
    (r"\bObserved elevated model scores for:", "Key focus areas observed:"),
)


def clean_user_facing_text(text: str) -> str:
    """Replace internal backend attribute keys and markdown backticks with friendly copy."""
    if not text:
        return ""
    out = str(text)
    for pattern, repl in _RAW_KEY_REPLACEMENTS:
        out = re.sub(pattern, repl, out)
    # Replace standalone 'flat' only inside 'cosmetic focus: ...' attribute lists
    out = re.sub(
        r"(Addresses cosmetic focus:\s*[^.;\n]*?)\bflat\b",
        r"\1Smooth Skin Texture",
        out,
    )
    out = re.sub(r"\bdarkening\b", "Skin Tone Darkening", out)
    out = out.replace("`", "")
    return out


def format_analysis_summary(detail: dict[str, Any]) -> str:
    """Produce a plain-language summary sentence from actual backend predictions."""
    predictions = detail.get("predictions") or []
    if not predictions:
        return clean_user_facing_text(str(detail.get("summary_text") or ""))

    elevated = [
        format_attribute_name(p["concern_name"])
        for p in predictions
        if p.get("is_detected") and p.get("concern_name") != "textures_flat"
    ]
    has_smooth = any(
        p.get("is_detected") and p.get("concern_name") == "textures_flat"
        for p in predictions
    )

    if elevated and has_smooth:
        return f"Focus areas observed: {', '.join(elevated)}. Smooth surface regions were also noted."
    if elevated:
        return f"Focus areas observed: {', '.join(elevated)}."
    if has_smooth:
        return "Balanced surface readings with predominantly Smooth Skin Texture."
    return "All observable skin texture and tone readings are within balanced ranges."


@lru_cache(maxsize=96)
def get_image_data_uri(filename: str) -> str:
    """Load a local skincare asset image and return a base64 data URI."""
    cleaned = str(filename or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith(("http://", "https://", "data:")):
        return cleaned
    img_path = ASSETS_IMAGES_DIR / cleaned
    if not img_path.exists():
        return ""
    suffix = img_path.suffix.lower()
    mime = "image/png" if suffix == ".png" else ("image/webp" if suffix == ".webp" else "image/jpeg")
    encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def format_product_price(item: dict[str, Any]) -> str:
    """Format a product or recommendation price in INR consistently without double conversion."""
    price_inr = extract_item_price_inr(item)
    if price_inr is not None:
        return format_inr(price_inr)
    raw = str(item.get("estimated_price_range") or "").strip()
    if raw:
        resolved, _ = normalize_price_range_label(raw)
        if resolved > 0:
            return format_inr(resolved)
    return raw


def get_product_image_filename(category: str) -> str:
    """Resolve a curated studio product photo filename for a skincare category."""
    return CATEGORY_IMAGE_MAP.get(category.strip().lower(), "product_serum.jpg")


def inject_theme_css() -> None:
    """Apply DermaAI's luxury skincare analytics theme, FaceTheory report styling, and skeleton shimmer."""
    css = """<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500;1,600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --derma-ivory: #F3ECE5;
    --derma-cream: #EEE3D9;
    --derma-beige: #E5D7CA;
    --derma-rose: #C99B91;
    --derma-rose-soft: #F2E4E0;
    --derma-terracotta: #A95E55;
    --derma-brown: #40302B;
    --derma-white: #FBF8F3;
    --derma-gold: #D6B75C;
    --derma-ink: #40302B;
    --derma-muted: #65534B;
    --derma-border: #DCCBC0;
    --derma-sage: #5E8068;
    --derma-sage-soft: #E9F0EA;
}

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: var(--derma-ivory) !important;
    color: var(--derma-ink) !important;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    max-width: 100vw !important;
    overflow-x: clip !important;
}

.stApp {
    background-image:
        radial-gradient(58% 46% at 10% 6%, rgba(201, 155, 145, 0.22) 0%, rgba(201, 155, 145, 0) 68%),
        radial-gradient(54% 44% at 92% 10%, rgba(201, 155, 145, 0.16) 0%, rgba(201, 155, 145, 0) 66%),
        radial-gradient(60% 52% at 88% 88%, rgba(229, 215, 202, 0.34) 0%, rgba(229, 215, 202, 0) 68%),
        linear-gradient(155deg, #F3ECE5 0%, #EFE5DC 48%, #F3ECE5 78%, #ECE0D5 100%) !important;
}

/* Subtle fixed ambient background decorations (strictly behind content, never intercepts input) */
[data-testid="stElementContainer"]:has(.derma-ambient-bg-layer) {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
    pointer-events: none !important;
}
.derma-ambient-bg-layer {
    position: fixed;
    inset: 0;
    z-index: -1;
    pointer-events: none;
    overflow: hidden;
}
.derma-ambient-wave {
    position: absolute;
    left: -4%;
    width: 108%;
    pointer-events: none;
    opacity: 0.24;
}
.derma-ambient-wave-top {
    top: -14px;
}
.derma-ambient-wave-bottom {
    bottom: -18px;
}
.derma-ambient-orb {
    position: absolute;
    border-radius: 999px;
    pointer-events: none;
    filter: blur(48px);
}
.derma-ambient-orb-sage {
    top: 12%;
    right: -70px;
    width: 340px;
    height: 340px;
    background: radial-gradient(circle, rgba(201, 155, 145, 0.16) 0%, rgba(201, 155, 145, 0) 72%);
}
.derma-ambient-orb-blush {
    bottom: 14%;
    left: -65px;
    width: 320px;
    height: 320px;
    background: radial-gradient(circle, rgba(201, 155, 145, 0.18) 0%, rgba(201, 155, 145, 0) 72%);
}
.derma-ambient-sunlight {
    position: absolute;
    top: -120px;
    left: 22%;
    width: 58vw;
    height: 420px;
    background: radial-gradient(ellipse at center, rgba(251, 248, 243, 0.34) 0%, rgba(243, 236, 229, 0) 70%);
    pointer-events: none;
}
.derma-ambient-leaf {
    position: absolute;
    pointer-events: none;
    will-change: transform;
}
.derma-ambient-shadow {
    position: absolute;
    pointer-events: none;
    filter: blur(7px);
}
.derma-ambient-shadow-1 {
    top: -12px;
    right: -18px;
    opacity: 0.14;
}
.derma-ambient-shadow-2 {
    bottom: 2%;
    left: -22px;
    opacity: 0.11;
}
.derma-ambient-petal {
    position: absolute;
    pointer-events: none;
    will-change: transform;
}
.derma-ambient-petal-1 {
    top: 19%;
    right: 6%;
    opacity: 0.18;
    animation: dermaBotanicalDriftA 13s ease-in-out infinite;
}
.derma-ambient-petal-2 {
    top: 62%;
    left: 3.5%;
    opacity: 0.14;
    animation: dermaBotanicalDriftB 15s ease-in-out infinite;
}
.derma-ambient-petal-3 {
    bottom: 16%;
    right: 9%;
    opacity: 0.13;
    animation: dermaBotanicalDriftC 17s ease-in-out infinite;
}
.derma-ambient-drop {
    position: absolute;
    pointer-events: none;
    will-change: transform;
}
.derma-ambient-drop-1 {
    top: 34%;
    right: 2.8%;
    opacity: 0.24;
    animation: dermaBotanicalDriftB 14.5s ease-in-out infinite;
}
.derma-ambient-drop-2 {
    bottom: 30%;
    left: 2.2%;
    opacity: 0.2;
    animation: dermaBotanicalDriftA 16.5s ease-in-out infinite;
}
.derma-ambient-leaf-1 {
    top: 16%;
    right: 2.5%;
    opacity: 0.085;
    animation: dermaBotanicalDriftA 14s ease-in-out infinite;
}
.derma-ambient-leaf-2 {
    bottom: 12%;
    left: 2%;
    opacity: 0.075;
    animation: dermaBotanicalDriftB 16s ease-in-out infinite;
}
.derma-ambient-leaf-3 {
    top: 56%;
    right: 1.5%;
    opacity: 0.065;
    animation: dermaBotanicalDriftC 18s ease-in-out infinite;
}

[data-testid="stMainBlockContainer"],
[data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"],
[data-testid="stColumn"],
[data-testid="column"],
[data-testid="stElementContainer"],
[data-testid="stHtml"] {
    max-width: 100% !important;
    min-width: 0 !important;
    box-sizing: border-box !important;
}

[data-testid="stHorizontalBlock"] {
    width: 100% !important;
}

[data-testid="stImage"] img,
[data-testid="stPyplot"] img,
[data-testid="stPyplot"] > div {
    max-width: 100% !important;
    height: auto !important;
}

.stApp p, .stApp li, .stApp span, .stApp label,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
    color: var(--derma-ink);
    overflow-wrap: break-word;
}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
.stCaption {
    color: var(--derma-muted) !important;
    opacity: 1 !important;
    font-size: 0.85rem !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
    backdrop-filter: none !important;
    border-bottom: none !important;
    height: 2.4rem !important;
    pointer-events: none !important;
}

[data-testid="stToolbar"],
header[data-testid="stHeader"] button {
    pointer-events: auto !important;
}

[data-testid="stToolbar"] {
    background-color: transparent !important;
    color: var(--derma-ink) !important;
}

header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg {
    color: var(--derma-ink) !important;
    fill: currentColor;
}

.block-container {
    padding-top: 2.25rem !important;
    padding-bottom: 1.5rem !important;
    padding-left: 1.65rem !important;
    padding-right: 1.65rem !important;
    max-width: 100% !important;
    width: 100% !important;
    box-sizing: border-box !important;
}

@media (max-width: 900px) {
    .block-container {
        padding-top: 2.2rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }
}

.stApp h2 {
    font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif !important;
    font-size: 1.72rem !important;
    font-weight: 400 !important;
    letter-spacing: -0.02em !important;
    line-height: 1.15 !important;
    color: var(--derma-brown) !important;
}

.stApp h3 {
    font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif !important;
    font-size: 1.28rem !important;
    font-weight: 500 !important;
    letter-spacing: -0.015em !important;
    line-height: 1.22 !important;
    color: var(--derma-brown) !important;
}

[data-testid="stVerticalBlock"] {
    gap: 0.62rem !important;
}

section[data-testid="stSidebar"] {
    min-width: 244px !important;
    max-width: 256px !important;
    background-color: var(--derma-white) !important;
    border-right: 1px solid var(--derma-border) !important;
    color: var(--derma-ink) !important;
}

section[data-testid="stSidebar"]:has(.derma-sidebar-custom-marker) {
    width: 270px !important;
    min-width: 270px !important;
    max-width: 270px !important;
    overflow-x: hidden !important;
    transition: width 280ms cubic-bezier(0.23, 1, 0.32, 1),
                min-width 280ms cubic-bezier(0.23, 1, 0.32, 1),
                max-width 280ms cubic-bezier(0.23, 1, 0.32, 1) !important;
}

section[data-testid="stSidebar"].derma-sidebar-is-collapsed {
    width: 66px !important;
    min-width: 66px !important;
    max-width: 66px !important;
}

section[data-testid="stSidebar"]:has(.derma-sidebar-custom-marker) > div,
section[data-testid="stSidebar"]:has(.derma-sidebar-custom-marker) [data-testid="stSidebarContent"] {
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
    overflow-x: hidden !important;
}

section[data-testid="stSidebar"]:has(.derma-sidebar-custom-marker) [data-testid="stSidebarHeader"],
[data-testid="stSidebarResizeHandle"] {
    display: none !important;
}

section[data-testid="stSidebar"] > div {
    background-color: var(--derma-white) !important;
}

[data-testid="stSidebarUserContent"] {
    padding-top: 0.6rem !important;
    padding-left: 0.65rem !important;
    padding-right: 0.65rem !important;
    padding-bottom: 0.85rem !important;
}

section[data-testid="stSidebar"].derma-sidebar-is-collapsed [data-testid="stSidebarUserContent"] {
    padding: 0.6rem 0.4rem 0.85rem 0.4rem !important;
    overflow-x: hidden !important;
}

section[data-testid="stSidebar"]:has(.derma-sidebar-custom-marker) [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] {
    min-height: calc(100vh - 1.5rem) !important;
    display: flex !important;
    flex-direction: column !important;
    gap: 0.35rem !important;
}

section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.derma-sidebar-marker-only) {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
}

section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.derma-sidebar-footer-anchor) {
    margin-top: auto !important;
    padding-top: 0.55rem !important;
    border-top: 1px solid var(--derma-border) !important;
}

.derma-footer-collapsed {
    display: none;
    flex-direction: column;
    align-items: center;
    gap: 0.6rem;
    padding-top: 0.1rem;
}

section[data-testid="stSidebar"].derma-sidebar-is-collapsed .derma-footer-expanded {
    display: none !important;
}

section[data-testid="stSidebar"].derma-sidebar-is-collapsed .derma-footer-collapsed {
    display: flex !important;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4 {
    color: var(--derma-ink) !important;
    opacity: 1 !important;
}

[data-testid="stSidebarNav"] {
    max-height: none !important;
    overflow: visible !important;
    padding-top: 0.25rem !important;
}

[data-testid="stSidebarNav"] [data-testid="stNavSectionHeader"] {
    color: var(--derma-muted) !important;
    font-size: 0.69rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    margin-top: 0.55rem !important;
    margin-bottom: 0.15rem !important;
    padding-left: 0.45rem !important;
}

[data-testid="stSidebarNav"] a,
[data-testid="stSidebarNavLink"] {
    border-radius: 999px !important;
    margin: 2px 0 !important;
    padding: 0.36rem 0.75rem !important;
    color: var(--derma-ink) !important;
    transition: background-color 0.15s ease, color 0.15s ease;
}

[data-testid="stSidebarNav"] a span,
[data-testid="stSidebarNavLink"] span {
    color: var(--derma-ink) !important;
    font-size: 0.89rem !important;
    font-weight: 500 !important;
}

[data-testid="stSidebarNav"] a:hover {
    background-color: var(--derma-cream) !important;
}

[data-testid="stSidebarNav"] a[aria-current="page"] {
    background-color: var(--derma-beige) !important;
}

[data-testid="stSidebarNav"] a[aria-current="page"] span {
    color: var(--derma-brown) !important;
    font-weight: 700 !important;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 18px !important;
    box-shadow: 0 6px 20px rgba(64, 48, 43, 0.065) !important;
    padding: 0.9rem 1.05rem !important;
    box-sizing: border-box !important;
    max-width: 100% !important;
    overflow: hidden !important;
}

[data-testid="stForm"] {
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 18px !important;
    padding: 0.95rem 1.1rem !important;
    box-shadow: 0 6px 20px rgba(64, 48, 43, 0.065) !important;
}

section[data-testid="stSidebar"] [data-testid="stForm"] {
    background-color: var(--derma-cream) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 14px !important;
    padding: 0.72rem 0.78rem !important;
    box-shadow: none !important;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input,
.stDateInput input,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    background-color: var(--derma-white) !important;
    color: var(--derma-ink) !important;
    border-color: var(--derma-border) !important;
    -webkit-text-fill-color: var(--derma-ink) !important;
}

[data-baseweb="input"],
[data-baseweb="base-input"],
[data-baseweb="textarea"],
[data-baseweb="select"] > div {
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 10px !important;
    color: var(--derma-ink) !important;
}

[data-baseweb="select"] span,
[data-baseweb="select"] div {
    color: var(--derma-ink) !important;
}

input::placeholder,
textarea::placeholder {
    color: #8D7C73 !important;
    opacity: 1 !important;
    -webkit-text-fill-color: #8D7C73 !important;
}

input:disabled {
    background-color: var(--derma-cream) !important;
    color: var(--derma-muted) !important;
    -webkit-text-fill-color: var(--derma-muted) !important;
}

button[kind="primary"],
button[data-testid="stBaseButton-primary"],
div[data-testid="stFormSubmitButton"] button[kind="primary"],
div[data-testid="stFormSubmitButton"] button {
    background-color: var(--derma-terracotta) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--derma-terracotta) !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    letter-spacing: 0.02em !important;
    padding: 0.48rem 1.15rem !important;
    box-shadow: 0 3px 12px rgba(169, 94, 85, 0.24) !important;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.22s ease, border-color 0.22s ease, box-shadow 0.24s ease !important;
}

button[kind="primary"] *,
button[data-testid="stBaseButton-primary"] *,
div[data-testid="stFormSubmitButton"] button * {
    color: #FFFFFF !important;
}

button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
div[data-testid="stFormSubmitButton"] button:hover {
    background-color: var(--derma-brown) !important;
    border-color: var(--derma-brown) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 22px rgba(73, 51, 46, 0.22) !important;
}

button[kind="secondary"],
button[data-testid="stBaseButton-secondary"],
.stButton > button:not([kind="primary"]) {
    background-color: var(--derma-white) !important;
    color: var(--derma-ink) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    padding: 0.44rem 1.05rem !important;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.22s ease, border-color 0.22s ease, box-shadow 0.24s ease !important;
}

button[kind="secondary"] *,
button[data-testid="stBaseButton-secondary"] * {
    color: var(--derma-ink) !important;
}

button[kind="secondary"]:hover,
button[data-testid="stBaseButton-secondary"]:hover {
    background-color: var(--derma-beige) !important;
    border-color: var(--derma-brown) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(73, 51, 46, 0.09) !important;
}

[data-testid="stRadio"] label,
[data-testid="stCheckbox"] label,
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] p {
    color: var(--derma-ink) !important;
    font-weight: 500 !important;
    opacity: 1 !important;
}

[data-baseweb="tab-list"] {
    gap: 0.35rem !important;
    border-bottom: 1px solid var(--derma-border) !important;
}

[data-baseweb="tab"] {
    color: var(--derma-muted) !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
}

[aria-selected="true"][data-baseweb="tab"] {
    color: var(--derma-terracotta) !important;
    border-bottom-color: var(--derma-terracotta) !important;
}

[data-testid="stFileUploaderDropzone"] {
    background-color: var(--derma-cream) !important;
    border: 1.5px dashed var(--derma-beige) !important;
    border-radius: 16px !important;
    color: var(--derma-ink) !important;
}

[data-testid="stFileUploaderDropzone"] * {
    color: var(--derma-ink) !important;
}

[data-testid="stExpander"] {
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 14px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: var(--derma-ink) !important;
    font-weight: 600 !important;
}

[data-testid="stAlert"] {
    border-radius: 14px !important;
    border: 1px solid var(--derma-border) !important;
    color: var(--derma-ink) !important;
}

[data-testid="stAlert"] p {
    color: var(--derma-ink) !important;
}

[data-testid="stChatMessage"] {
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 16px !important;
    padding: 0.85rem 1.05rem !important;
}

[data-testid="stChatInput"] {
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 999px !important;
    box-shadow: 0 6px 20px rgba(56, 42, 38, 0.07) !important;
}

@keyframes derma-shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

.sk-box {
    background: linear-gradient(90deg, #E5D7CA 25%, #F3ECE5 50%, #E5D7CA 75%);
    background-size: 200% 100%;
    animation: derma-shimmer 1.45s ease-in-out infinite;
    border-radius: 10px;
}

.sk-card {
    background-color: var(--derma-white);
    border: 1px solid var(--derma-border);
    border-radius: 18px;
    padding: 1.05rem 1.15rem;
    margin-bottom: 0.65rem;
    box-sizing: border-box;
    width: 100%;
    min-width: 0;
}

.sk-line { height: 13px; border-radius: 999px; margin-bottom: 0.55rem; }
.sk-title { height: 22px; width: 55%; border-radius: 8px; margin-bottom: 0.7rem; }
.sk-pill { height: 24px; width: 88px; border-radius: 999px; display: inline-block; margin-right: 0.45rem; }
.sk-circle { width: 68px; height: 68px; border-radius: 999px; margin: 0 auto 0.45rem auto; }
.sk-grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.85rem; margin-bottom: 0.85rem; width: 100%; }
.sk-grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.95rem; margin-bottom: 0.85rem; width: 100%; }
.sk-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.85rem; margin-bottom: 0.85rem; width: 100%; }
.sk-grid-5 { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 0.65rem; width: 100%; }

@media (max-width: 1024px) {
    .sk-grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .sk-grid-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 720px) {
    .sk-grid-4, .sk-grid-3, .sk-grid-2 { grid-template-columns: 1fr; }
}

.derma-brand-wrap { display: flex; align-items: center; gap: 0.6rem; padding: 0.1rem 0 0.35rem 0; }
.derma-brand-mark { width: 32px; height: 32px; border-radius: 999px; background-color: var(--derma-terracotta); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.derma-brand-wordmark { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.42rem; font-weight: 700; color: var(--derma-ink); line-height: 1; letter-spacing: -0.02em; }
.derma-brand-sub { font-size: 0.67rem; color: var(--derma-muted); text-transform: uppercase; letter-spacing: 0.12em; font-weight: 600; margin-top: 2px; }

.nue-hero-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.14fr); gap: 1.15rem; align-items: stretch; margin-bottom: 0.5rem; width: 100%; box-sizing: border-box; }
@media (max-width: 900px) { .nue-hero-grid { grid-template-columns: 1fr; } }
.nue-hero-left { background-color: var(--derma-terracotta); border-radius: 24px; padding: 2.35rem 2.25rem 2rem 2.25rem; display: flex; flex-direction: column; justify-content: space-between; min-height: 385px; color: #FFFFFF; box-sizing: border-box; }
.nue-hero-eyebrow { display: inline-block; background-color: var(--derma-gold); color: var(--derma-ink); font-size: 0.7rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase; padding: 0.3rem 0.85rem; border-radius: 999px; align-self: flex-start; margin-bottom: 0.95rem; }
.nue-hero-h1 { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2.55rem; font-weight: 500; line-height: 1.08; letter-spacing: -0.02em; color: #FFFFFF !important; margin: 0 0 0.9rem 0; }
.nue-hero-h1 em { font-family: 'Cormorant Garamond', Georgia, serif; font-style: italic; font-weight: 600; color: #F7E8B5 !important; font-size: 2.85rem; }
.nue-hero-desc { font-size: 0.95rem; line-height: 1.55; color: rgba(255, 255, 255, 0.92) !important; margin: 0 0 1.45rem 0; max-width: 470px; }
.nue-hero-pill-bar { background-color: var(--derma-white); color: var(--derma-ink); border-radius: 999px; padding: 0.76rem 1.3rem; font-size: 0.8rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; display: flex; justify-content: space-between; align-items: center; }
.nue-hero-right { position: relative; border-radius: 24px; overflow: hidden; min-height: 385px; background-color: var(--derma-beige); }
.nue-hero-img { width: 100%; height: 100%; min-height: 385px; max-height: 430px; object-fit: cover; object-position: center 22%; display: block; }
.nue-hero-tags { position: absolute; bottom: 1rem; left: 1rem; display: flex; gap: 0.4rem; flex-wrap: wrap; z-index: 2; }
.nue-glass-tag { background: rgba(255, 255, 255, 0.25); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.55); color: #FFFFFF !important; border-radius: 999px; padding: 0.28rem 0.75rem; font-size: 0.75rem; font-weight: 600; }
.nue-glass-tag-active { background: var(--derma-white); color: var(--derma-ink) !important; border-radius: 999px; padding: 0.28rem 0.75rem; font-size: 0.75rem; font-weight: 700; }
.nue-floating-card { position: absolute; bottom: 1rem; right: 1rem; width: 205px; max-width: 46%; background: rgba(110, 86, 68, 0.62); backdrop-filter: blur(14px); border: 1px solid rgba(255, 255, 255, 0.35); border-radius: 16px; padding: 0.7rem; color: #FFFFFF; z-index: 3; box-shadow: 0 10px 26px rgba(21, 6, 4, 0.22); }
.nue-floating-card-head { display: flex; justify-content: space-between; align-items: baseline; font-size: 0.8rem; font-weight: 700; color: #FFFFFF !important; margin-bottom: 0.2rem; }
.nue-floating-card-sub { font-size: 0.68rem; line-height: 1.3; color: rgba(255, 255, 255, 0.88) !important; margin-bottom: 0.5rem; }
.nue-floating-thumb-wrap { background: #FFFFFF; border-radius: 11px; padding: 0.35rem; text-align: center; }
.nue-floating-thumb { width: 100%; height: 84px; object-fit: contain; display: block; margin: 0 auto; }

.nue-manifesto { background-color: var(--derma-white); border: 1px solid var(--derma-border); border-radius: 22px; padding: 1.65rem 2rem; text-align: center; margin: 0.25rem 0; box-sizing: border-box; width: 100%; }
.nue-gold-pill { display: inline-block; background-color: var(--derma-gold); color: var(--derma-ink) !important; font-size: 0.68rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; padding: 0.28rem 0.9rem; border-radius: 999px; margin-bottom: 0.75rem; }
.nue-manifesto-text { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.45rem; font-weight: 500; line-height: 1.45; color: var(--derma-ink) !important; max-width: 820px; margin: 0 auto; }
.nue-manifesto-text em { font-family: 'Cormorant Garamond', Georgia, serif; font-style: italic; font-weight: 600; font-size: 1.68rem; color: var(--derma-brown) !important; }
.nue-inline-chip { display: inline-block; width: 48px; height: 28px; border-radius: 8px; object-fit: cover; vertical-align: middle; margin: 0 0.25rem; border: 1px solid var(--derma-beige); }

.nue-collage-grid { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: 1rem; align-items: stretch; width: 100%; box-sizing: border-box; }
@media (max-width: 900px) { .nue-collage-grid { grid-template-columns: 1fr; } }
.nue-collage-left { background-color: var(--derma-white); border: 1px solid var(--derma-border); border-radius: 22px; padding: 1.35rem 1.4rem; display: flex; flex-direction: column; justify-content: space-between; box-sizing: border-box; }
.nue-collage-kicker { font-size: 0.7rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--derma-terracotta); margin-bottom: 0.3rem; }
.nue-collage-title { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.85rem; font-weight: 700; line-height: 1.1; color: var(--derma-ink); margin: 0 0 0.9rem 0; }
.nue-pillars { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.85rem; padding-top: 0.85rem; border-top: 1px solid var(--derma-border); }
@media (max-width: 720px) { .nue-pillars { grid-template-columns: 1fr; } }
.nue-pillar-title { font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--derma-brown); margin-bottom: 0.25rem; }
.nue-pillar-copy { font-size: 0.78rem; line-height: 1.4; color: var(--derma-muted); }
.nue-collage-right { position: relative; border-radius: 22px; overflow: hidden; min-height: 280px; background-color: var(--derma-beige); }
.nue-collage-bg { width: 100%; height: 100%; min-height: 280px; max-height: 310px; object-fit: cover; display: block; }
.nue-collage-inset { position: absolute; top: 0.9rem; right: 0.9rem; width: 120px; height: 120px; border-radius: 14px; object-fit: cover; border: 3px solid var(--derma-white); box-shadow: 0 10px 24px rgba(56, 42, 38, 0.22); }
.nue-collage-bottom-pills { position: absolute; bottom: 0.9rem; left: 0.9rem; right: 0.9rem; display: flex; gap: 0.45rem; flex-wrap: wrap; }
.nue-white-pill { background: rgba(248, 243, 237, 0.94); color: var(--derma-ink) !important; border-radius: 999px; padding: 0.32rem 0.8rem; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; box-shadow: 0 4px 12px rgba(56, 42, 38, 0.12); }

.nue-page-banner { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr); gap: 1.15rem; align-items: center; min-height: clamp(300px, 22vw, 330px); background-color: var(--derma-white); border: 1px solid var(--derma-border); border-radius: 22px; overflow: hidden; margin-bottom: 0.35rem; box-shadow: 0 6px 22px rgba(73, 51, 46, 0.06); width: 100%; box-sizing: border-box; }
.nue-page-banner-copy { padding: 1.5rem 1.85rem; min-width: 0; }
.nue-page-banner-img { width: 100%; height: clamp(300px, 22vw, 330px); object-fit: cover; object-position: center 24%; display: block; }
@media (max-width: 800px) { .nue-page-banner { grid-template-columns: 1fr; min-height: 260px; } .nue-page-banner-img { height: 220px; } }
@media (max-width: 480px) { .nue-page-banner { min-height: 230px; } .nue-page-banner-img { height: 196px; } }

.ft-report-card { background: var(--derma-white); border: 1px solid var(--derma-border); border-radius: 18px; padding: 1.05rem 1.2rem; box-shadow: 0 6px 20px rgba(64, 48, 43, 0.065); width: 100%; max-width: 100%; box-sizing: border-box; overflow: hidden; margin-bottom: 0; }
.ft-rings-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(122px, 1fr)); gap: 0.65rem; text-align: center; margin-top: 0.65rem; width: 100%; box-sizing: border-box; }
.ft-ring-item { background: var(--derma-cream); border: 1px solid var(--derma-border); border-radius: 14px; padding: 0.7rem 0.5rem; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; gap: 0.28rem; min-height: 0; box-sizing: border-box; min-width: 0; }
.ft-ring-outer { width: 68px; height: 68px; border-radius: 999px; display: flex; align-items: center; justify-content: center; margin: 0 auto; flex-shrink: 0; }
.ft-ring-inner { width: 52px; height: 52px; border-radius: 999px; background: var(--derma-cream); display: flex; align-items: center; justify-content: center; font-size: 0.9rem; font-weight: 700; color: var(--derma-ink); }
.ft-ring-label { font-size: 0.75rem; font-weight: 600; color: var(--derma-ink); line-height: 1.25; margin-top: 0.2rem; word-break: break-word; }
.ft-ring-status { font-size: 0.66rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; margin-top: 0.05rem; }

.ft-slider-row { padding: 0.5rem 0; border-bottom: 1px solid var(--derma-beige); }
.ft-slider-row:last-child { border-bottom: none; padding-bottom: 0; }
.ft-slider-head { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; font-size: 0.84rem; margin-bottom: 0.3rem; }
.ft-slider-track { position: relative; height: 7px; border-radius: 999px; background: #E2D4C8; width: 100%; }
.ft-slider-fill { height: 100%; border-radius: 999px; }
.ft-slider-dot { position: absolute; top: 50%; transform: translate(-50%, -50%); width: 11px; height: 11px; border-radius: 999px; background: var(--derma-ink); border: 2px solid var(--derma-white); box-shadow: 0 1px 4px rgba(56, 42, 38, 0.22); }

.ft-rec-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; margin-top: 0.6rem; width: 100%; box-sizing: border-box; }
@media (max-width: 900px) { .ft-rec-grid { grid-template-columns: 1fr; } }
.ft-rec-tile { background: var(--derma-cream); border: 1px solid var(--derma-border); border-radius: 14px; padding: 0.85rem 0.95rem; box-sizing: border-box; min-width: 0; }
.ft-rec-title { font-size: 0.86rem; font-weight: 700; color: var(--derma-brown); margin-bottom: 0.25rem; }
.ft-rec-body { font-size: 0.8rem; color: var(--derma-muted); line-height: 1.42; }

.ft-face-frame { position: relative; border-radius: 18px; overflow: hidden; background: var(--derma-cream); border: 1px solid var(--derma-border); width: 100%; box-sizing: border-box; }
.ft-face-img { width: 100%; height: 320px; object-fit: cover; object-position: center 20%; display: block; }
.ft-face-scale { padding: 0.8rem 0.95rem; background: var(--derma-white); border-top: 1px solid var(--derma-border); }
.ft-scale-bar { height: 7px; border-radius: 999px; background: linear-gradient(90deg, #6E8B74 0%, #D6B75C 50%, #A95E55 100%); margin: 0.35rem 0; }

.nue-routine-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 0.7rem; margin-top: 0.5rem; width: 100%; box-sizing: border-box; }
.nue-routine-col { background: var(--derma-cream); border: 1px solid var(--derma-border); border-radius: 14px; padding: 0.72rem 0.85rem; box-sizing: border-box; min-width: 0; }
.nue-routine-col-title { font-size: 0.76rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: var(--derma-brown); margin-bottom: 0.38rem; }
.nue-routine-step { font-size: 0.81rem; line-height: 1.38; color: var(--derma-ink); margin-bottom: 0.36rem; word-break: break-word; }
.nue-routine-step:last-child { margin-bottom: 0; }

.nue-product-card { background-color: var(--derma-white); border: 1px solid var(--derma-border); border-radius: 18px; overflow: hidden; box-shadow: 0 6px 18px rgba(64, 48, 43, 0.065); margin-bottom: 0; width: 100%; box-sizing: border-box; }
.nue-product-media { position: relative; background-color: var(--derma-cream); height: 185px; overflow: hidden; border-bottom: 1px solid var(--derma-border); }
.nue-product-media img { width: 100%; height: 100%; object-fit: cover; display: block; }
.nue-product-media.packshot { background-color: #FFFFFF; padding: 0.65rem; box-sizing: border-box; }
.nue-product-media.packshot img { object-fit: contain; }
.nue-product-float-cat { position: absolute; top: 0.7rem; left: 0.7rem; background: rgba(251, 248, 243, 0.96); color: var(--derma-brown); border: 1px solid var(--derma-border); border-radius: 999px; padding: 0.22rem 0.65rem; font-size: 0.7rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; }
.nue-product-float-price { position: absolute; top: 0.7rem; right: 0.7rem; background: var(--derma-gold); color: var(--derma-ink); border-radius: 999px; padding: 0.22rem 0.7rem; font-size: 0.78rem; font-weight: 700; }
.nue-product-body { padding: 0.85rem 1rem 0.95rem 1rem; }
.nue-product-title { font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif; font-size: 1.2rem; font-weight: 500; letter-spacing: -0.012em; color: var(--derma-ink); line-height: 1.22; margin: 0 0 0.25rem 0; word-break: break-word; }
.nue-product-meta { font-size: 0.78rem; color: var(--derma-terracotta); font-weight: 600; margin-bottom: 0.45rem; display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem; }
.nue-product-rating { color: #6E5410; background: #FBF6E6; border: 1px solid #EBD794; border-radius: 999px; padding: 0.08rem 0.48rem; font-size: 0.72rem; font-weight: 700; }
.nue-product-rationale { font-size: 0.84rem; color: var(--derma-ink); line-height: 1.45; margin-bottom: 0.55rem; }
.nue-product-usage { font-size: 0.78rem; color: var(--derma-muted); line-height: 1.4; margin-top: 0.45rem; }
.nue-product-link-row { margin-top: 0.65rem; }
.nue-product-link-btn { display: inline-block; background-color: var(--derma-cream); color: var(--derma-brown) !important; border: 1px solid var(--derma-beige); border-radius: 999px; padding: 0.3rem 0.85rem; font-size: 0.76rem; font-weight: 700; text-decoration: none !important; transition: background-color 0.18s ease, border-color 0.18s ease; }
.nue-product-link-btn:hover { background-color: var(--derma-beige); border-color: var(--derma-brown); }

.derma-page-header { padding-bottom: 0.65rem; margin-bottom: 0.45rem; border-bottom: 1px solid var(--derma-border); }
.derma-eyebrow { display: inline-block; color: var(--derma-terracotta); font-size: 0.72rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 0.22rem; }
.derma-page-title { margin: 0 0 0.22rem 0; font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif; font-size: 2.35rem; font-weight: 400; color: var(--derma-brown); letter-spacing: -0.025em; line-height: 1.08; }
.derma-page-sub { margin: 0; font-size: 0.94rem; color: var(--derma-muted); line-height: 1.54; }
.derma-disclaimer { background-color: var(--derma-white); border: 1px solid var(--derma-border); border-left: 3px solid var(--derma-gold); border-radius: 12px; padding: 0.5rem 0.9rem; color: var(--derma-muted); font-size: 0.83rem; line-height: 1.42; width: 100%; box-sizing: border-box; }
.derma-disclaimer strong { color: var(--derma-ink); }
.derma-notice-card { background-color: var(--derma-white); border: 1px solid var(--derma-border); border-left: 3px solid var(--derma-terracotta); border-radius: 16px; padding: 0.95rem 1.15rem; color: var(--derma-ink); font-size: 0.93rem; line-height: 1.5; width: 100%; box-sizing: border-box; }

.derma-metric { background-color: var(--derma-white); border: 1px solid var(--derma-border); border-top: 3px solid var(--derma-terracotta); border-radius: 16px; padding: 0.85rem 1.05rem; box-shadow: 0 6px 18px rgba(64, 48, 43, 0.065); min-height: 92px; display: flex; flex-direction: column; justify-content: space-between; box-sizing: border-box; width: 100%; min-width: 0; }
.derma-metric-label { font-size: 0.72rem; font-weight: 600; color: var(--derma-muted); text-transform: uppercase; letter-spacing: 0.08em; }
.derma-metric-value { font-family: 'Newsreader', 'Cormorant Garamond', Georgia, serif; font-size: 1.68rem; font-weight: 400; letter-spacing: -0.02em; color: var(--derma-brown); margin: 0.16rem 0; line-height: 1.14; word-break: break-word; }
.derma-metric-helper { font-size: 0.8rem; color: var(--derma-muted); }

/* Global top-right application header bar */
.derma-top-header-kicker { font-size: 0.82rem; font-weight: 600; color: var(--derma-muted); letter-spacing: 0.03em; line-height: 1.2; }
[data-testid="stHorizontalBlock"]:has(.derma-global-header-anchor) {
    align-items: center !important;
    padding-top: 0.25rem !important;
    padding-bottom: 0.65rem !important;
    margin-bottom: 0.45rem !important;
    border-bottom: 1px solid var(--derma-border) !important;
}
[data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] [data-testid="stPopover"] {
    display: flex !important;
    justify-content: flex-end !important;
}
[data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] button[data-testid="stPopoverButton"] {
    width: 42px !important;
    min-width: 42px !important;
    max-width: 42px !important;
    height: 42px !important;
    min-height: 42px !important;
    border-radius: 999px !important;
    padding: 0 !important;
    background: linear-gradient(135deg, var(--derma-terracotta) 0%, var(--derma-brown) 100%) !important;
    border: 2px solid var(--derma-white) !important;
    box-shadow: 0 4px 14px rgba(73, 51, 46, 0.22) !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 0 !important;
}
[data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] button[data-testid="stPopoverButton"] p {
    color: #FFFFFF !important;
    font-size: 0.84rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.03em !important;
    margin: 0 !important;
}
[data-testid="stElementContainer"]:has(.derma-avatar-popover-anchor) + [data-testid="stElementContainer"] button[data-testid="stPopoverButton"] svg {
    display: none !important;
}

/* Dedicated split-screen authentication card (Freshy editorial adaptation) */
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) {
    max-width: 1060px !important;
    margin: 0.35rem auto 1rem auto !important;
    background-color: var(--derma-white) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 26px !important;
    box-shadow: 0 22px 54px rgba(73, 51, 46, 0.1) !important;
    padding: 1.65rem 1.75rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) [data-testid="stForm"] {
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0.25rem 0 0 0 !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) [data-baseweb="input"],
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) [data-baseweb="base-input"] {
    background-color: var(--derma-ivory) !important;
    border: 1px solid var(--derma-border) !important;
    border-radius: 12px !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) .stTextInput input {
    background-color: var(--derma-ivory) !important;
    padding-top: 0.56rem !important;
    padding-bottom: 0.56rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) div[data-testid="stFormSubmitButton"] button {
    background-color: var(--derma-terracotta) !important;
    border-color: var(--derma-terracotta) !important;
    color: #FFFFFF !important;
    border-radius: 12px !important;
    padding: 0.62rem 1.2rem !important;
    font-size: 0.92rem !important;
    font-weight: 600 !important;
    box-shadow: 0 8px 20px rgba(73, 51, 46, 0.18) !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) div[data-testid="stFormSubmitButton"] button:hover {
    background-color: var(--derma-brown) !important;
    border-color: var(--derma-brown) !important;
}
.derma-auth-head { text-align: center; padding: 0.15rem 0 0.7rem 0; }
.derma-auth-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.72rem; font-weight: 700; color: var(--derma-brown); letter-spacing: -0.02em; margin: 0.55rem 0 0.25rem 0; line-height: 1.18; }
.derma-auth-sub { font-size: 0.88rem; color: var(--derma-muted); line-height: 1.45; margin: 0; }
.derma-auth-hero-card { position: relative; border-radius: 20px; overflow: hidden; min-height: 510px; background-color: var(--derma-beige); box-shadow: inset 0 0 0 1px rgba(21, 6, 4, 0.06); }
.derma-auth-hero-img { width: 100%; height: 510px; object-fit: cover; object-position: center 22%; display: block; }
.derma-auth-hero-overlay { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(21, 6, 4, 0.03) 34%, rgba(21, 6, 4, 0.42) 66%, rgba(21, 6, 4, 0.84) 100%); display: flex; flex-direction: column; justify-content: flex-end; padding: 1.85rem 1.75rem; }
.derma-auth-bars { display: flex; gap: 0.42rem; margin-bottom: 0.85rem; }
.derma-auth-bar-active { width: 32px; height: 4px; border-radius: 999px; background: #FFFFFF; }
.derma-auth-bar { width: 24px; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.42); }
.derma-auth-hero-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.68rem; font-weight: 600; color: #FFFFFF !important; line-height: 1.2; margin: 0 0 0.45rem 0; letter-spacing: -0.015em; }
.derma-auth-hero-desc { font-size: 0.9rem; line-height: 1.5; color: rgba(255, 255, 255, 0.9) !important; margin: 0; max-width: 420px; }
@media (max-width: 900px) {
    [data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) { padding: 1rem 0.95rem !important; border-radius: 20px !important; }
    .derma-auth-hero-card { min-height: 300px; }
    .derma-auth-hero-img { height: 300px; }
}

.derma-user-pill { display: flex; align-items: center; gap: 0.65rem; background-color: var(--derma-cream); border: 1px solid var(--derma-border); border-radius: 14px; padding: 0.6rem 0.75rem; color: var(--derma-ink); width: 100%; box-sizing: border-box; }
.derma-user-avatar { width: 32px; height: 32px; border-radius: 999px; background-color: var(--derma-terracotta); color: #FFFFFF; font-size: 0.76rem; font-weight: 700; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }

.derma-pill-tag { display: inline-block; background-color: var(--derma-cream); color: var(--derma-brown); border: 1px solid var(--derma-beige); padding: 0.16rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 600; margin: 0.12rem 0.28rem 0.12rem 0; }
.derma-pill-accent { display: inline-block; background-color: var(--derma-rose-soft); color: #8F4840; border: 1px solid var(--derma-rose); padding: 0.16rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 600; margin: 0.12rem 0.28rem 0.12rem 0; }
.derma-pill-gold { display: inline-block; background-color: #FBF6E6; color: #6E5410; border: 1px solid var(--derma-gold); padding: 0.16rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 600; margin: 0.12rem 0.28rem 0.12rem 0; }
.derma-pill-sage { display: inline-block; background-color: #EEF4EF; color: #3D5C47; border: 1px solid #C8DBC9; padding: 0.16rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 600; margin: 0.12rem 0.28rem 0.12rem 0; }

hr { margin: 0.7rem 0 !important; border-color: var(--derma-border) !important; }

/* === PUBLIC ANIMATED LANDING & DEDICATED AUTH ROUTES === */
@keyframes dermaPageFadeIn {
    0% { opacity: 0; transform: translateY(10px); }
    100% { opacity: 1; transform: translateY(0); }
}
@keyframes dermaNavDropIn {
    0% { opacity: 0; transform: translateY(-12px); filter: blur(4px); }
    100% { opacity: 1; transform: translateY(0); filter: blur(0); }
}
@keyframes dermaBadgePop {
    0% { opacity: 0; transform: translateY(10px) scale(0.94); filter: blur(5px); }
    100% { opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }
}
@keyframes dermaBlurRise {
    0% { opacity: 0; transform: translateY(18px); filter: blur(8px); }
    100% { opacity: 1; transform: translateY(0); filter: blur(0); }
}
@keyframes dermaTextReveal {
    0% { opacity: 0; transform: translateY(14px); filter: blur(5px); }
    100% { opacity: 1; transform: translateY(0); filter: blur(0); }
}
@keyframes dermaBtnScaleIn {
    0% { opacity: 0; transform: translateY(8px) scale(0.93); }
    100% { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes dermaCardPopIn {
    0% { opacity: 0; transform: translateY(14px) scale(0.93); }
    100% { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes dermaHeroSlowZoom {
    0% { transform: scale(1.08); opacity: 0.78; filter: blur(4px); }
    100% { transform: scale(1.0); opacity: 1; filter: blur(0); }
}
@keyframes dermaFloatSerum {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-9px); }
}
@keyframes dermaFloatMoisturizer {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(8px); }
}
@keyframes dermaBotanicalDriftA {
    0%, 100% { transform: translate3d(0, 0, 0) rotate(-6deg); }
    50% { transform: translate3d(8px, -14px, 0) rotate(2deg); }
}
@keyframes dermaBotanicalDriftB {
    0%, 100% { transform: translate3d(0, 0, 0) rotate(12deg); }
    50% { transform: translate3d(-10px, 12px, 0) rotate(5deg); }
}
@keyframes dermaBotanicalDriftC {
    0%, 100% { transform: translate3d(0, 0, 0) rotate(-14deg); }
    50% { transform: translate3d(6px, 10px, 0) rotate(-8deg); }
}
@keyframes dermaScannerBar {
    0% { top: 8%; opacity: 0; }
    15% { opacity: 0.88; }
    85% { opacity: 0.88; }
    100% { top: 88%; opacity: 0; }
}

.derma-route-animate {
    animation: dermaPageFadeIn 0.6s cubic-bezier(0.22, 1, 0.36, 1) both;
}

/* Sticky public navbar */
[data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) {
    position: sticky !important;
    top: 0 !important;
    z-index: 999 !important;
    background: rgba(245, 238, 231, 0.92) !important;
    backdrop-filter: blur(16px) !important;
    -webkit-backdrop-filter: blur(16px) !important;
    border-bottom: 1px solid var(--derma-border) !important;
    padding: 0.72rem 1.85rem !important;
    margin: -0.75rem -1.85rem 1.1rem -1.85rem !important;
    width: calc(100% + 3.7rem) !important;
    max-width: none !important;
    align-items: center !important;
    box-shadow: 0 4px 20px rgba(73, 51, 46, 0.05) !important;
    animation: dermaNavDropIn 0.58s cubic-bezier(0.22, 1, 0.36, 1) both;
}
[data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) [data-testid="stElementContainer"] {
    margin-bottom: 0 !important;
}
.derma-nav-home-wrap {
    display: flex;
    justify-content: center;
    align-items: center;
}
[data-testid="stElementContainer"]:has(.derma-nav-home-active) + [data-testid="stElementContainer"] button {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    color: var(--derma-brown) !important;
    border-bottom: 2px solid var(--derma-terracotta) !important;
    padding: 0.32rem 0.6rem !important;
    font-weight: 700 !important;
}
[data-testid="stElementContainer"]:has(.derma-nav-home-inactive) + [data-testid="stElementContainer"] button {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    color: var(--derma-muted) !important;
    padding: 0.32rem 0.6rem !important;
    font-weight: 600 !important;
}
[data-testid="stElementContainer"]:has(.derma-nav-home-inactive) + [data-testid="stElementContainer"] button:hover {
    background: transparent !important;
    color: var(--derma-ink) !important;
    box-shadow: none !important;
}

/* Public Hero Section */
.lux-hero-shell {
    background: linear-gradient(135deg, #FBF8F3 0%, #EEE3D9 56%, #F2E4E0 100%);
    border: 1px solid var(--derma-border);
    border-radius: 28px;
    padding: 2.35rem 2.5rem;
    box-shadow: 0 18px 48px rgba(73, 51, 46, 0.07);
    animation: dermaPageFadeIn 0.7s cubic-bezier(0.22, 1, 0.36, 1) both;
}
.lux-hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: var(--derma-sage-soft);
    color: #365240;
    border: 1px solid #C8DBC9;
    border-radius: 999px;
    padding: 0.34rem 0.95rem;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    margin-bottom: 1.05rem;
    animation: dermaBadgePop 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.08s both;
}
.lux-hero-title {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-size: clamp(2.35rem, 4.1vw, 3.65rem) !important;
    font-weight: 700 !important;
    line-height: 1.03 !important;
    letter-spacing: -0.02em !important;
    color: var(--derma-ink) !important;
    margin: 0 0 1.05rem 0 !important;
}
.lux-title-line {
    display: inline-block;
    will-change: transform, opacity, filter;
}
.lux-tl-1 {
    animation: dermaBlurRise 0.78s cubic-bezier(0.22, 1, 0.36, 1) 0.14s both;
}
.lux-tl-2 {
    animation: dermaBlurRise 0.82s cubic-bezier(0.22, 1, 0.36, 1) 0.24s both;
}
.lux-tl-3 {
    animation: dermaBlurRise 0.84s cubic-bezier(0.22, 1, 0.36, 1) 0.34s both;
}
.lux-hero-title em {
    font-style: italic;
    font-weight: 600;
    color: var(--derma-terracotta) !important;
}
.lux-hero-desc {
    font-size: 1.04rem;
    line-height: 1.65;
    color: var(--derma-muted) !important;
    max-width: 500px;
    margin: 0 0 1.35rem 0;
    animation: dermaTextReveal 0.75s cubic-bezier(0.22, 1, 0.36, 1) 0.38s both;
}
/* Hero button entrance & tactile feedback (dimensions/colors/labels unchanged) */
[data-testid="stColumn"]:has(.lux-hero-eyebrow) [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:nth-child(1) button {
    animation: dermaBtnScaleIn 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.46s both;
}
[data-testid="stColumn"]:has(.lux-hero-eyebrow) [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:nth-child(2) button {
    animation: dermaBtnScaleIn 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.54s both;
}
[data-testid="stColumn"]:has(.lux-hero-eyebrow) [data-testid="stHorizontalBlock"] button:active,
[data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) button:active {
    transform: scale(0.97) translateY(0) !important;
}
.lux-hero-trust-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-top: 1.1rem;
    animation: dermaTextReveal 0.75s cubic-bezier(0.22, 1, 0.36, 1) 0.58s both;
}
.lux-trust-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: rgba(248, 243, 237, 0.88);
    border: 1px solid var(--derma-border);
    border-radius: 999px;
    padding: 0.34rem 0.82rem;
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--derma-ink);
}
.lux-trust-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    display: inline-block;
}
.lux-hero-visual {
    position: relative;
    border-radius: 24px;
    overflow: hidden;
    min-height: 490px;
    background: var(--derma-beige);
    box-shadow: 0 22px 50px rgba(102, 37, 23, 0.12);
}
.lux-hero-photo {
    width: 100%;
    height: 490px;
    object-fit: cover;
    object-position: center 20%;
    display: block;
    animation: dermaHeroSlowZoom 1.9s cubic-bezier(0.22, 1, 0.36, 1) both;
}
.lux-hero-scrim {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(21, 6, 4, 0.02) 45%, rgba(21, 6, 4, 0.34) 100%);
    pointer-events: none;
}
.lux-float-card-serum {
    position: absolute;
    top: 1.25rem;
    right: 1.25rem;
    width: 186px;
    background: rgba(248, 243, 237, 0.9);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(217, 197, 186, 0.88);
    border-radius: 18px;
    padding: 0.65rem;
    box-shadow: 0 14px 32px rgba(56, 42, 38, 0.14);
    animation: dermaCardPopIn 0.72s cubic-bezier(0.22, 1, 0.36, 1) 0.36s both, dermaFloatSerum 5.5s ease-in-out 1.08s infinite;
    z-index: 3;
}
.lux-float-card-moisturizer {
    position: absolute;
    bottom: 1.25rem;
    left: 1.25rem;
    width: 214px;
    background: rgba(245, 238, 231, 0.92);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(217, 197, 186, 0.92);
    border-radius: 18px;
    padding: 0.7rem;
    display: flex;
    align-items: center;
    gap: 0.65rem;
    box-shadow: 0 14px 32px rgba(56, 42, 38, 0.16);
    animation: dermaCardPopIn 0.72s cubic-bezier(0.22, 1, 0.36, 1) 0.46s both, dermaFloatMoisturizer 6.2s ease-in-out 1.18s infinite;
    z-index: 3;
}
.lux-float-thumb {
    width: 100%;
    height: 82px;
    border-radius: 12px;
    object-fit: cover;
    display: block;
    margin-bottom: 0.45rem;
}
.lux-float-mini-thumb {
    width: 56px;
    height: 56px;
    border-radius: 12px;
    object-fit: cover;
    flex-shrink: 0;
}
.lux-float-kicker {
    font-size: 0.64rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--derma-sage);
}
.lux-float-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--derma-ink);
    line-height: 1.15;
}
.lux-float-sub {
    font-size: 0.7rem;
    color: var(--derma-muted);
    margin-top: 0.12rem;
}
.lux-hero-badge-pill {
    position: absolute;
    bottom: 1.3rem;
    right: 1.25rem;
    background: rgba(94, 128, 104, 0.92);
    color: #FFFFFF !important;
    border-radius: 999px;
    padding: 0.36rem 0.9rem;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    box-shadow: 0 8px 20px rgba(21, 6, 4, 0.16);
    animation: dermaBadgePop 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.56s both;
    z-index: 3;
}

/* Subtle floating botanical background silhouettes (decorative, pointer-events: none) */
.derma-botanical-layer {
    position: fixed;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
    z-index: 0;
}
.derma-botanical-el {
    position: absolute;
    pointer-events: none;
    will-change: transform;
}
.derma-botanical-a {
    top: 14%;
    left: -18px;
    opacity: 0.12;
    animation: dermaBotanicalDriftA 11s ease-in-out infinite;
}
.derma-botanical-b {
    top: 52%;
    right: -14px;
    opacity: 0.11;
    animation: dermaBotanicalDriftB 13.5s ease-in-out infinite;
}
.derma-botanical-c {
    bottom: 8%;
    left: 6%;
    opacity: 0.09;
    animation: dermaBotanicalDriftC 15s ease-in-out infinite;
}

/* Scroll-triggered section reveals */
.derma-reveal {
    transition: opacity 0.75s cubic-bezier(0.22, 1, 0.36, 1), transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
}
.derma-reveal.is-pending {
    opacity: 0;
    transform: translateY(24px);
}
.derma-reveal.is-visible {
    opacity: 1;
    transform: translateY(0);
}

/* Landing Sections */
.lux-section-pad {
    padding: 1.25rem 0 0.45rem 0;
}
.lux-section-header {
    text-align: center;
    max-width: 720px;
    margin: 0 auto 1.35rem auto;
}
.lux-eyebrow-rose {
    display: inline-block;
    background: var(--derma-rose-soft);
    color: var(--derma-brown);
    border: 1px solid #E8C9C4;
    border-radius: 999px;
    padding: 0.28rem 0.9rem;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 0.65rem;
}
.lux-eyebrow-sage {
    display: inline-block;
    background: var(--derma-sage-soft);
    color: #365240;
    border: 1px solid #C8DBC9;
    border-radius: 999px;
    padding: 0.28rem 0.9rem;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 0.65rem;
}
.lux-section-h2 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-size: clamp(1.9rem, 3vw, 2.55rem) !important;
    font-weight: 700 !important;
    line-height: 1.12 !important;
    color: var(--derma-ink) !important;
    margin: 0 0 0.55rem 0 !important;
}
.lux-section-h2 em {
    font-style: italic;
    color: var(--derma-terracotta) !important;
}
.lux-section-sub {
    font-size: 0.96rem;
    line-height: 1.6;
    color: var(--derma-muted) !important;
    margin: 0;
}

.lux-about-grid {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.12fr);
    gap: 1.25rem;
    align-items: stretch;
}
.lux-about-media {
    position: relative;
    border-radius: 24px;
    overflow: hidden;
    min-height: 360px;
    background: var(--derma-beige);
    border: 1px solid var(--derma-border);
}
.lux-about-media img {
    width: 100%;
    height: 100%;
    min-height: 360px;
    max-height: 410px;
    object-fit: cover;
    display: block;
    transition: transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
}
.lux-about-media:hover img {
    transform: scale(1.04);
}
.lux-about-card {
    background: var(--derma-white);
    border: 1px solid var(--derma-border);
    border-radius: 24px;
    padding: 2rem 2.1rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 8px 28px rgba(73, 51, 46, 0.06);
}
.lux-pillar-list {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.9rem;
    margin-top: 1.25rem;
    padding-top: 1.15rem;
    border-top: 1px solid var(--derma-border);
}
.lux-pillar-item {
    background: var(--derma-ivory);
    border: 1px solid var(--derma-border);
    border-radius: 16px;
    padding: 0.85rem 0.9rem;
}
.lux-pillar-title {
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--derma-brown);
    margin-bottom: 0.25rem;
}
.lux-pillar-copy {
    font-size: 0.8rem;
    line-height: 1.45;
    color: var(--derma-muted);
}

/* AI Analysis Showcase Section */
.lux-ai-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr);
    gap: 1.25rem;
    align-items: stretch;
}
.lux-ai-steps-card {
    background: linear-gradient(155deg, #FBF8F3 0%, #EEE3D9 100%);
    border: 1px solid var(--derma-border);
    border-radius: 24px;
    padding: 2rem 2.1rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.lux-step-row {
    display: flex;
    gap: 0.9rem;
    align-items: flex-start;
    padding: 0.82rem 0.95rem;
    border-radius: 16px;
    background: rgba(245, 238, 231, 0.88);
    border: 1px solid var(--derma-border);
    margin-bottom: 0.72rem;
    transition: transform 0.25s ease, border-color 0.25s ease;
}
.lux-step-row:hover {
    transform: translateX(4px);
    border-color: var(--derma-rose);
}
.lux-step-num {
    width: 30px;
    height: 30px;
    border-radius: 999px;
    background: var(--derma-terracotta);
    color: #FFFFFF;
    font-size: 0.78rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.lux-ai-preview {
    position: relative;
    border-radius: 24px;
    overflow: hidden;
    min-height: 390px;
    border: 1px solid var(--derma-border);
    background: var(--derma-beige);
}
.lux-ai-preview img {
    width: 100%;
    height: 100%;
    min-height: 390px;
    max-height: 430px;
    object-fit: cover;
    object-position: center 20%;
    display: block;
    transition: transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
}
.lux-ai-preview:hover img {
    transform: scale(1.03);
}
.lux-ai-scan-beam {
    position: absolute;
    left: 10%;
    right: 10%;
    height: 2px;
    background: linear-gradient(90deg, transparent 0%, rgba(255, 255, 255, 0.95) 50%, transparent 100%);
    box-shadow: 0 0 16px 3px rgba(214, 183, 92, 0.55);
    animation: dermaScannerBar 4.2s ease-in-out infinite;
    pointer-events: none;
}
.lux-ai-overlay-card {
    position: absolute;
    bottom: 1.1rem;
    left: 1.1rem;
    right: 1.1rem;
    background: rgba(248, 243, 237, 0.92);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(217, 197, 186, 0.92);
    border-radius: 18px;
    padding: 0.9rem 1.05rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.85rem;
    flex-wrap: wrap;
}
.lux-mini-metrics {
    display: flex;
    gap: 0.45rem;
    flex-wrap: wrap;
}

/* Curated Product Cards Hover */
.lux-product-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 1rem;
    width: 100%;
}
.lux-prod-card {
    background: var(--derma-white);
    border: 1px solid var(--derma-border);
    border-radius: 20px;
    overflow: hidden;
    box-shadow: 0 6px 20px rgba(73, 51, 46, 0.06);
    transition: transform 0.32s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.32s ease;
    display: flex;
    flex-direction: column;
}
.lux-prod-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 18px 36px rgba(73, 51, 46, 0.12);
}
.lux-prod-media {
    position: relative;
    height: 205px;
    overflow: hidden;
    background: var(--derma-cream);
    border-bottom: 1px solid var(--derma-border);
}
.lux-prod-media img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.7s cubic-bezier(0.22, 1, 0.36, 1);
}
.lux-prod-card:hover .lux-prod-media img {
    transform: scale(1.06);
}
.lux-prod-body {
    padding: 1rem 1.1rem 1.15rem 1.1rem;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

/* Bottom Editorial CTA */
.lux-cta-banner {
    background: linear-gradient(125deg, #40302B 0%, #75453E 55%, #A95E55 100%);
    border-radius: 26px;
    padding: 2.3rem 2.5rem;
    color: #FFFFFF;
    text-align: center;
    box-shadow: 0 18px 42px rgba(64, 48, 43, 0.18);
}
.lux-cta-banner h2 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-size: clamp(1.85rem, 3vw, 2.45rem) !important;
    color: #FFFFFF !important;
    margin: 0 0 0.5rem 0 !important;
}
.lux-cta-banner p {
    color: rgba(255, 255, 255, 0.88) !important;
    max-width: 600px;
    margin: 0 auto 0.25rem auto;
    font-size: 0.96rem;
    line-height: 1.55;
}
.lux-footer-note {
    text-align: center;
    padding: 1.1rem 0 0.4rem 0;
    font-size: 0.78rem;
    color: var(--derma-muted);
    border-top: 1px solid var(--derma-border);
    margin-top: 0.8rem;
}

@media (max-width: 1024px) {
    .lux-product-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .lux-about-grid, .lux-ai-grid { grid-template-columns: 1fr; }
    .lux-pillar-list { grid-template-columns: 1fr; }
}
@media (max-width: 720px) {
    .lux-hero-shell { padding: 1.35rem 1.15rem; border-radius: 22px; }
    .lux-hero-visual, .lux-hero-photo { min-height: 340px; height: 340px; }
    .lux-float-card-serum { width: 148px; top: 0.8rem; right: 0.8rem; }
    .lux-float-card-moisturizer { width: 178px; bottom: 0.8rem; left: 0.8rem; }
    .lux-product-grid { grid-template-columns: 1fr; }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) {
        padding: 0.55rem 0.9rem !important;
        margin: -0.75rem -0.9rem 0.9rem -0.9rem !important;
        width: calc(100% + 1.8rem) !important;
    }
}

@media (max-width: 1023px) {
    .lux-about-card,
    .lux-ai-steps-card {
        padding: 1.5rem 1.45rem;
    }
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        max-width: 100%;
        overflow-x: auto;
    }
}
@media (max-width: 767px) {
    /* Stack Streamlit multi-column rows cleanly on mobile (Streamlit keeps flex-nowrap in newer builds) */
    [data-testid="stHorizontalBlock"]:not(:has(.derma-public-nav-anchor)):not(:has(.derma-global-header-anchor)):not(:has(.derma-metric)) {
        flex-direction: column !important;
        flex-wrap: nowrap !important;
        align-items: stretch !important;
        gap: 0.7rem !important;
    }
    [data-testid="stHorizontalBlock"]:not(:has(.derma-public-nav-anchor)):not(:has(.derma-global-header-anchor)):not(:has(.derma-metric)) > [data-testid="stColumn"] {
        width: 100% !important;
        max-width: 100% !important;
        flex: 1 1 auto !important;
        min-width: 0 !important;
    }
    /* Keep 4-up metric rows readable as 2x2 on large phones (641px-767px) */
    [data-testid="stHorizontalBlock"]:has(.derma-metric) {
        flex-wrap: wrap !important;
        gap: 0.65rem !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-metric) > [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 0.5rem) !important;
        min-width: 140px !important;
        max-width: 100% !important;
    }
    /* Public navbar: clean 2-row compact mobile layout with full untruncated button labels */
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) {
        position: relative !important;
        flex-direction: row !important;
        flex-wrap: wrap !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 0.45rem !important;
        padding: 0.55rem 0.75rem !important;
        margin: -0.75rem -0.9rem 0.85rem -0.9rem !important;
        width: calc(100% + 1.8rem) !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) > [data-testid="stColumn"]:has(.derma-public-nav-anchor) {
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 0 !important;
        display: flex !important;
        justify-content: center !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) > [data-testid="stColumn"]:not(:has(.derma-public-nav-anchor)) {
        flex: 1 1 0% !important;
        width: auto !important;
        min-width: 72px !important;
        max-width: none !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) [data-testid="stHorizontalBlock"] {
        flex-direction: row !important;
        gap: 0 !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:has(button)) {
        display: none !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(button) {
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 0 !important;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) button {
        padding: 0.36rem 0.6rem !important;
        font-size: 0.82rem !important;
        min-height: 36px !important;
        white-space: nowrap !important;
    }
    .derma-page-title {
        font-size: 1.95rem;
    }
    .derma-disclaimer,
    .derma-notice-card {
        font-size: 0.86rem;
        padding: 0.72rem 0.9rem;
    }
    .ft-report-card {
        padding: 1.05rem 1rem;
    }
    .nue-hero-left {
        padding: 1.65rem 1.4rem;
        min-height: 300px;
    }
    .nue-hero-h1 {
        font-size: 2.05rem;
    }
    .nue-hero-h1 em {
        font-size: 2.3rem;
    }
    .nue-manifesto {
        padding: 1.25rem 1.1rem;
    }
    .nue-manifesto-text {
        font-size: 1.15rem;
    }
    .nue-manifesto-text em {
        font-size: 1.35rem;
    }
    .lux-about-card,
    .lux-ai-steps-card {
        padding: 1.35rem 1.15rem;
        border-radius: 20px;
    }
    .lux-ai-preview,
    .lux-ai-preview img {
        min-height: 300px;
    }
    .lux-ai-overlay-card {
        bottom: 0.75rem;
        left: 0.75rem;
        right: 0.75rem;
        padding: 0.75rem 0.85rem;
        gap: 0.5rem;
        border-radius: 14px;
    }
    .lux-cta-banner {
        padding: 1.75rem 1.35rem;
        border-radius: 22px;
    }
    .nue-page-banner-copy {
        padding: 1.05rem 1.1rem;
    }
    .nue-product-body {
        padding: 0.85rem 0.95rem 0.95rem;
    }
    .derma-metric {
        padding: 0.9rem 1rem;
        min-height: 98px;
    }
    .derma-metric-value {
        font-size: 1.55rem;
    }
    /* Prevent long code/URLs or tables from forcing horizontal page scroll */
    .stApp pre,
    .stApp code {
        max-width: 100%;
        overflow-wrap: anywhere;
    }
    [data-testid="stHorizontalBlock"] button {
        white-space: normal;
        line-height: 1.25;
    }
}
@media (max-width: 640px) {
    /* Keep auth form columns clean and spacious */
    [data-testid="stVerticalBlockBorderWrapper"]:has(.derma-auth-anchor) {
        margin: 0.15rem auto 0.75rem auto !important;
        padding: 1rem 0.85rem !important;
        border-radius: 18px !important;
    }
    .derma-auth-title {
        font-size: 1.5rem;
    }
}
@media (max-width: 480px) {
    [data-testid="stHorizontalBlock"]:has(.derma-metric) > [data-testid="stColumn"] {
        flex: 1 1 100% !important;
        width: 100% !important;
    }
    .lux-hero-shell {
        padding: 1.15rem 0.95rem;
        border-radius: 20px;
    }
    .lux-hero-title {
        font-size: clamp(1.9rem, 8.2vw, 2.35rem) !important;
    }
    .lux-hero-desc {
        font-size: 0.93rem;
        line-height: 1.55;
        margin-bottom: 1rem;
    }
    .lux-hero-visual,
    .lux-hero-photo {
        min-height: 360px;
        height: 360px;
        border-radius: 18px;
    }
    /* Reposition pill to top-left on small phones so floating cards never overlap */
    .lux-hero-badge-pill {
        top: 0.65rem;
        left: 0.65rem;
        right: auto;
        bottom: auto;
        max-width: calc(100% - 148px);
        padding: 0.28rem 0.65rem;
        font-size: 0.65rem;
        line-height: 1.2;
    }
    .lux-float-card-serum {
        width: 126px;
        top: 0.65rem;
        right: 0.65rem;
        padding: 0.5rem;
        border-radius: 14px;
    }
    .lux-float-thumb {
        height: 58px;
        margin-bottom: 0.3rem;
    }
    .lux-float-card-moisturizer {
        width: calc(100% - 1.3rem);
        max-width: 244px;
        bottom: 0.65rem;
        left: 0.65rem;
        padding: 0.55rem;
        gap: 0.5rem;
        border-radius: 14px;
    }
    .lux-float-mini-thumb {
        width: 46px;
        height: 46px;
    }
    .lux-float-title {
        font-size: 0.95rem;
    }
    .lux-float-sub {
        font-size: 0.64rem;
    }
    .lux-trust-pill {
        font-size: 0.71rem;
        padding: 0.28rem 0.68rem;
    }
    .lux-cta-banner {
        padding: 1.45rem 1.05rem;
        border-radius: 20px;
    }
    .derma-auth-hero-card,
    .derma-auth-hero-img {
        min-height: 230px;
        height: 230px;
    }
    .derma-auth-hero-overlay {
        padding: 1.1rem 1rem;
    }
    .derma-auth-hero-title {
        font-size: 1.32rem;
    }
    .derma-auth-hero-desc {
        font-size: 0.82rem;
    }
    .derma-page-title {
        font-size: 1.72rem;
    }
    .nue-hero-left {
        min-height: auto;
        padding: 1.35rem 1.15rem;
    }
    .nue-hero-h1 {
        font-size: 1.85rem;
    }
    .nue-hero-h1 em {
        font-size: 2.1rem;
    }
    .nue-floating-card {
        width: 152px;
        max-width: 52%;
        padding: 0.55rem;
    }
    .nue-collage-inset {
        width: 84px;
        height: 84px;
    }
    .ft-face-img {
        height: 250px;
    }
    .ft-rings-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.5rem;
    }
    .ft-ring-item {
        min-height: 122px;
        padding: 0.65rem 0.4rem;
    }
    .ft-ring-outer {
        width: 62px;
        height: 62px;
    }
    .ft-ring-inner {
        width: 48px;
        height: 48px;
        font-size: 0.84rem;
    }
    .derma-routine-step-img {
        width: 56px !important;
        height: 56px !important;
    }
    .derma-routine-step-name {
        font-size: 1.12rem !important;
    }
}
@media (max-width: 374px) {
    .block-container {
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
    }
    .lux-hero-shell {
        padding: 1rem 0.8rem;
    }
    .lux-hero-visual,
    .lux-hero-photo {
        min-height: 340px;
        height: 340px;
    }
    .lux-hero-badge-pill {
        max-width: calc(100% - 134px);
    }
    .lux-float-card-serum {
        width: 112px;
        padding: 0.42rem;
    }
    .lux-float-thumb {
        height: 50px;
    }
    .lux-float-card-moisturizer {
        max-width: 224px;
        padding: 0.48rem;
    }
    .lux-float-title {
        font-size: 0.88rem;
    }
    .lux-float-sub {
        font-size: 0.61rem;
    }
    .derma-pill-tag,
    .derma-pill-accent,
    .derma-pill-gold,
    .derma-pill-sage {
        font-size: 0.69rem;
        padding: 0.14rem 0.5rem;
    }
    .ft-ring-outer {
        width: 56px;
        height: 56px;
    }
    .ft-ring-inner {
        width: 43px;
        height: 43px;
        font-size: 0.78rem;
    }
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor) {
        padding: 0.45rem 0.55rem !important;
        margin: -0.75rem -0.65rem 0.75rem -0.65rem !important;
        width: calc(100% + 1.3rem) !important;
    }
}

@media (prefers-reduced-motion: reduce) {
    .derma-route-animate,
    [data-testid="stHorizontalBlock"]:has(.derma-public-nav-anchor),
    .lux-hero-eyebrow,
    .lux-hero-title,
    .lux-title-line,
    .lux-hero-desc,
    .lux-hero-trust-row,
    .lux-hero-photo,
    .lux-float-card-serum,
    .lux-float-card-moisturizer,
    .lux-hero-badge-pill,
    .lux-ai-scan-beam,
    .derma-botanical-el,
    .derma-ambient-leaf,
    .derma-ambient-petal,
    .derma-ambient-drop,
    .derma-reveal,
    [data-testid="stColumn"]:has(.lux-hero-eyebrow) [data-testid="stHorizontalBlock"] button {
        animation: none !important;
        transition: none !important;
        opacity: 1 !important;
        transform: none !important;
        filter: none !important;
    }
}
</style>"""
    st.markdown(css, unsafe_allow_html=True)
    st.markdown(f"<style>{GLOSSY_CARDS_CSS}</style>", unsafe_allow_html=True)


def render_ambient_page_decor() -> None:
    """Render subtle cream, blush, wave, petal, serum-drop, and botanical shadow accents behind content."""
    st.html(
        '<div class="derma-ambient-bg-layer" aria-hidden="true">'
        '<div class="derma-ambient-sunlight"></div>'
        '<div class="derma-ambient-orb derma-ambient-orb-sage"></div>'
        '<div class="derma-ambient-orb derma-ambient-orb-blush"></div>'
        # Soft flowing blush & cream wave ribbons
        '<svg class="derma-ambient-wave derma-ambient-wave-top" viewBox="0 0 1440 190" fill="none" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M0 94C250 32 490 148 780 86C1060 28 1240 112 1440 58V0H0V94Z" fill="rgba(229,215,202,0.34)"/>'
        '<path d="M0 124C290 62 540 156 850 96C1120 44 1290 120 1440 82" stroke="rgba(201,155,145,0.36)" stroke-width="1.2" fill="none"/>'
        '</svg>'
        '<svg class="derma-ambient-wave derma-ambient-wave-bottom" viewBox="0 0 1440 190" fill="none" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M0 108C270 50 530 152 840 94C1130 40 1290 118 1440 72V190H0V108Z" fill="rgba(229,215,202,0.36)"/>'
        '<path d="M0 84C310 138 590 40 890 98C1150 146 1310 74 1440 98" stroke="rgba(201,155,145,0.3)" stroke-width="1.1" fill="none"/>'
        '</svg>'
        # Soft blurred botanical shadows
        '<svg class="derma-ambient-shadow derma-ambient-shadow-1" width="220" height="220" viewBox="0 0 220 220" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M210 10C156 34 114 78 88 134C144 112 188 68 210 10Z" fill="#C9A39B"/>'
        '<path d="M180 6C142 36 108 66 76 92C116 86 156 58 180 6Z" fill="#D4B2AA"/>'
        '</svg>'
        '<svg class="derma-ambient-shadow derma-ambient-shadow-2" width="190" height="190" viewBox="0 0 220 220" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M10 210C58 178 104 134 134 78C78 104 34 150 10 210Z" fill="#C9A39B"/>'
        '</svg>'
        # Delicate floating flower petals
        '<svg class="derma-ambient-petal derma-ambient-petal-1" width="46" height="32" viewBox="0 0 46 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M3 18C9 4 28 1 43 11C38 26 19 31 3 18Z" fill="#E8C9C3"/>'
        '</svg>'
        '<svg class="derma-ambient-petal derma-ambient-petal-2" width="38" height="28" viewBox="0 0 46 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M4 16C11 3 30 2 42 14C34 27 16 29 4 16Z" fill="#F1D9D6"/>'
        '</svg>'
        '<svg class="derma-ambient-petal derma-ambient-petal-3" width="32" height="24" viewBox="0 0 46 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M4 17C12 5 29 3 41 12C35 25 18 29 4 17Z" fill="#E8C9C3"/>'
        '</svg>'
        # Minimal transparent serum-drop accents
        '<svg class="derma-ambient-drop derma-ambient-drop-1" width="28" height="38" viewBox="0 0 28 38" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M14 2C14 2 25 16.5 25 24.5C25 30.85 20.08 36 14 36C7.92 36 3 30.85 3 24.5C3 16.5 14 2 14 2Z" fill="rgba(255,255,255,0.34)" stroke="rgba(232,201,195,0.65)" stroke-width="1.1"/>'
        '<path d="M9.5 23.5C9.5 20.5 11.2 17.6 13 15.2" stroke="rgba(255,255,255,0.85)" stroke-width="1.4" stroke-linecap="round"/>'
        '</svg>'
        '<svg class="derma-ambient-drop derma-ambient-drop-2" width="22" height="30" viewBox="0 0 28 38" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M14 2C14 2 25 16.5 25 24.5C25 30.85 20.08 36 14 36C7.92 36 3 30.85 3 24.5C3 16.5 14 2 14 2Z" fill="rgba(255,255,255,0.28)" stroke="rgba(212,154,147,0.48)" stroke-width="1.05"/>'
        '<path d="M9.5 23.5C9.5 20.5 11.2 17.6 13 15.2" stroke="rgba(255,255,255,0.78)" stroke-width="1.3" stroke-linecap="round"/>'
        '</svg>'
        # Whisper-soft botanical silhouettes
        '<svg class="derma-ambient-leaf derma-ambient-leaf-1" width="128" height="128" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M22 98C34 62 62 34 98 22C86 58 58 86 22 98Z" fill="#5E8068"/>'
        '<path d="M22 98L98 22" stroke="#FBF5F0" stroke-width="1.5" stroke-linecap="round"/>'
        '</svg>'
        '<svg class="derma-ambient-leaf derma-ambient-leaf-2" width="112" height="112" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M60 18C60 18 92 52 92 75C92 92.7 77.7 107 60 107C42.3 107 28 92.7 28 75C28 52 60 18 60 18Z" fill="#D49A93"/>'
        '</svg>'
        '<svg class="derma-ambient-leaf derma-ambient-leaf-3" width="88" height="88" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M18 82C36 48 68 32 104 30C88 64 56 84 18 82Z" fill="#5E8068"/>'
        '</svg>'
        '</div>'
    )


def render_brand_logo(compact: bool = False) -> None:
    """Render the minimalist DermaAI luxury brand mark and wordmark."""
    title_size = "1.35rem" if compact else "1.6rem"
    st.html(
        f'<div class="derma-brand-wrap">'
        f'<div class="derma-brand-mark" aria-hidden="true">'
        f'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M12 3C12 3 17.5 9.4 17.5 13.8C17.5 16.9 15.0 19.5 12 19.5C9.0 19.5 6.5 16.9 6.5 13.8C6.5 9.4 12 3 12 3Z" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="12" cy="14" r="1.5" fill="#D6B75C"/>'
        f'</svg>'
        f'</div>'
        f'<div>'
        f'<div class="derma-brand-wordmark" style="font-size:{title_size};">dermaAI</div>'
        f'<div class="derma-brand-sub">Skin Intelligence</div>'
        f'</div>'
        f'</div>'
    )


# === REUSABLE SKELETON LOADERS ===


def render_skeleton_dashboard() -> None:
    """Render shimmering dashboard KPI, Skin Overview rings, chart, and routine skeletons."""
    ring_sk = '<div><div class="sk-box sk-circle"></div><div class="sk-box sk-line"></div></div>'
    st.html(
        '<div>'
        '<div class="sk-grid-4">'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:45%;"></div><div class="sk-box sk-title" style="width:65%;"></div><div class="sk-box sk-line" style="width:70%;"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:45%;"></div><div class="sk-box sk-title" style="width:65%;"></div><div class="sk-box sk-line" style="width:70%;"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:45%;"></div><div class="sk-box sk-title" style="width:65%;"></div><div class="sk-box sk-line" style="width:70%;"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:45%;"></div><div class="sk-box sk-title" style="width:65%;"></div><div class="sk-box sk-line" style="width:70%;"></div></div>'
        '</div>'
        f'<div class="sk-card"><div class="sk-box sk-title" style="width:32%;"></div><div class="sk-grid-5">{ring_sk * 5}</div></div>'
        '<div class="sk-grid-2">'
        '<div class="sk-card"><div class="sk-box sk-title"></div><div class="sk-box sk-line" style="width:92%;"></div><div class="sk-box sk-line" style="width:78%;"></div><div class="sk-box" style="height:175px;margin-top:0.7rem;"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-title"></div><div class="sk-grid-2"><div class="sk-box" style="height:120px;"></div><div class="sk-box" style="height:120px;"></div></div><div class="sk-box sk-line" style="width:80%;margin-top:0.5rem;"></div></div>'
        '</div>'
        '</div>'
    )


def render_routine_preview_card(am_steps: list[dict[str, Any]], pm_steps: list[dict[str, Any]]) -> None:
    """Render an overflow-safe two-column Morning & Evening routine preview card."""
    def _steps_html(steps: list[dict[str, Any]], empty_msg: str) -> str:
        if not steps:
            return f'<div style="font-size:0.8rem;color:#65534B;">{html.escape(empty_msg)}</div>'
        rows = []
        for s in steps[:4]:
            rows.append(
                f'<div class="nue-routine-step">'
                f'<strong>{int(s["step_order"])}. {html.escape(str(s["category"]))}:</strong> '
                f'{html.escape(str(s["product_name"]))}'
                f'</div>'
            )
        return "".join(rows)

    st.html(
        f'<div class="ft-report-card">'
        f'<div class="derma-eyebrow">Daily Ritual</div>'
        f'<h3 style="margin:0 0 0.25rem 0;font-size:1.25rem;color:#40302B;">AM &amp; PM Routine Preview</h3>'
        f'<div class="nue-routine-grid">'
        f'<div class="nue-routine-col"><div class="nue-routine-col-title">Morning (AM)</div>{_steps_html(am_steps, "No AM steps yet.")}</div>'
        f'<div class="nue-routine-col"><div class="nue-routine-col-title">Evening (PM)</div>{_steps_html(pm_steps, "No PM steps yet.")}</div>'
        f'</div></div>'
    )


def render_skeleton_analysis_report() -> None:
    """Render shimmering FaceTheory / AI Facial Scanner skeleton layout."""
    ring_sk = '<div><div class="sk-box sk-circle"></div><div class="sk-box sk-line"></div></div>'
    st.html(
        f'<div class="sk-grid-2">'
        f'<div class="sk-card" style="background:linear-gradient(160deg,#E5F3F7 0%,#F4FAFC 100%);border-color:#CBE4EC;">'
        f'<div class="sk-box" style="height:360px;border-radius:16px;background:linear-gradient(90deg,#D6ECF2 25%,#EDF7FA 50%,#D6ECF2 75%);background-size:200% 100%;"></div>'
        f'<div class="sk-box sk-line" style="width:65%;margin-top:0.85rem;"></div>'
        f'<div class="sk-box sk-line" style="width:90%;"></div>'
        f'</div>'
        f'<div>'
        f'<div class="sk-card"><div class="sk-box sk-title" style="width:40%;"></div><div class="sk-grid-5">{ring_sk * 5}</div></div>'
        f'<div class="sk-card"><div class="sk-box sk-title" style="width:45%;"></div><div class="sk-box sk-line" style="width:95%;"></div><div class="sk-box sk-line" style="width:88%;"></div><div class="sk-box sk-line" style="width:92%;"></div><div class="sk-box sk-line" style="width:82%;"></div></div>'
        f'</div>'
        f'</div>'
    )


def render_skeleton_progress_tracker() -> None:
    """Render shimmering skeletons for Progress Tracker comparison, chart, and scan history."""
    st.html(
        '<div>'
        '<div class="sk-grid-2">'
        '<div class="sk-card"><div class="sk-box" style="height:175px;"></div><div class="sk-box sk-line" style="width:60%;margin-top:0.65rem;"></div></div>'
        '<div class="sk-card"><div class="sk-box" style="height:175px;"></div><div class="sk-box sk-line" style="width:60%;margin-top:0.65rem;"></div></div>'
        '</div>'
        '<div class="sk-grid-3">'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:55%;"></div><div class="sk-box sk-title" style="width:70%;"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:55%;"></div><div class="sk-box sk-title" style="width:70%;"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-line" style="width:55%;"></div><div class="sk-box sk-title" style="width:70%;"></div></div>'
        '</div>'
        '<div class="sk-card"><div class="sk-box sk-title" style="width:35%;"></div><div class="sk-box" style="height:220px;"></div></div>'
        '</div>'
    )


def render_skeleton_product_cards(count: int = 4) -> None:
    """Render shimmering 2-column image product card skeletons."""
    card = (
        '<div class="sk-card" style="padding:0;overflow:hidden;">'
        '<div class="sk-box" style="height:175px;border-radius:0;"></div>'
        '<div style="padding:0.95rem 1.1rem;">'
        '<div class="sk-box sk-title" style="width:70%;"></div>'
        '<div class="sk-box sk-line" style="width:92%;"></div>'
        '<div class="sk-box sk-line" style="width:78%;"></div>'
        '<div style="margin-top:0.5rem;"><span class="sk-box sk-pill"></span><span class="sk-box sk-pill"></span></div>'
        '</div></div>'
    )
    st.html(f'<div class="sk-grid-2">{card * count}</div>')


def render_skeleton_routine() -> None:
    """Render shimmering AM/PM routine step skeletons."""
    step_card = (
        '<div class="sk-card">'
        '<div style="display:flex;gap:0.85rem;align-items:center;margin-bottom:0.65rem;">'
        '<div class="sk-box" style="width:68px;height:68px;border-radius:12px;flex-shrink:0;"></div>'
        '<div style="flex:1;"><div class="sk-box sk-pill"></div><div class="sk-box sk-line" style="width:75%;margin-top:0.4rem;"></div></div>'
        '</div>'
        '<div class="sk-box sk-line" style="width:90%;"></div>'
        '<div class="sk-box sk-line" style="width:70%;"></div>'
        '</div>'
    )
    st.html(f'<div class="sk-grid-2"><div>{step_card}{step_card}</div><div>{step_card}{step_card}</div></div>')


def render_skeleton_profile() -> None:
    """Render shimmering skin profile & form skeletons."""
    st.html(
        '<div>'
        '<div class="sk-card"><div class="sk-box sk-pill"></div><div class="sk-box sk-line" style="width:82%;margin-top:0.5rem;"></div></div>'
        '<div class="sk-grid-2">'
        '<div class="sk-card"><div class="sk-box sk-title"></div><div class="sk-box sk-line"></div><div class="sk-box sk-line"></div><div class="sk-box sk-line"></div></div>'
        '<div class="sk-card"><div class="sk-box sk-title"></div><div class="sk-box sk-line"></div><div class="sk-box sk-line"></div><div class="sk-box sk-line"></div></div>'
        '</div></div>'
    )


def render_skeleton_chat_reply() -> None:
    """Render a subtle shimmering assistant message skeleton while waiting for chat response."""
    st.html(
        '<div class="sk-card" style="margin-bottom:0.35rem;">'
        '<div class="sk-box sk-line" style="width:88%;"></div>'
        '<div class="sk-box sk-line" style="width:94%;"></div>'
        '<div class="sk-box sk-line" style="width:62%;margin-bottom:0;"></div>'
        '</div>'
    )


# === VISUAL REPORT WIDGETS (NATIVE SVG VIA st.html — ZERO MARKDOWN ESCAPING) ===


def render_circular_score_rings(predictions: list[dict[str, Any]], title: str = "Skin Overview") -> None:
    """Render responsive CSS conic-gradient circular progress rings for all observable skin attributes."""
    if not predictions:
        return

    rings_html: list[str] = []

    for pred in predictions:
        key = pred["concern_name"]
        prob = max(0.0, min(1.0, float(pred["probability"])))
        pct = int(round(prob * 100))
        deg = round(prob * 360.0, 1)
        is_elevated = bool(pred.get("is_detected"))

        if key == "textures_flat":
            stroke_color = "#5E8068"
            status_txt = "Even Surface" if is_elevated else "Moderate"
            status_color = "#3D5C47"
        elif is_elevated:
            stroke_color = "#A95E55"
            status_txt = "Needs Care"
            status_color = "#8F4840"
        else:
            stroke_color = "#D6B75C"
            status_txt = "Balanced"
            status_color = "#6E5410"

        label = html.escape(format_attribute_name(key))
        ring_el = (
            f'<div class="ft-ring-outer" role="img" aria-label="{label}: {pct}%" '
            f'style="background:conic-gradient({stroke_color} {deg}deg, #E2D4C8 {deg}deg 360deg);">'
            f'<div class="ft-ring-inner">{pct}%</div>'
            f'</div>'
        )

        rings_html.append(
            f'<div class="ft-ring-item">'
            f'{ring_el}'
            f'<div class="ft-ring-label">{label}</div>'
            f'<div class="ft-ring-status" style="color:{status_color};">{status_txt}</div>'
            f'</div>'
        )

    st.html(
        f'<div class="ft-report-card">'
        f'<div class="derma-eyebrow">{html.escape(title)}</div>'
        f'<div style="font-size:0.84rem;color:#65534B;">Observable skin attribute scores at a glance</div>'
        f'<div class="ft-rings-grid">{"".join(rings_html)}</div>'
        f'</div>'
    )


def render_attribute_sliders_card(
    predictions: list[dict[str, Any]], title: str = "Attribute Breakdown"
) -> None:
    """Render FaceTheory-inspired horizontal score indicators with plain-language explanations."""
    if not predictions:
        return

    rows_html: list[str] = []
    for pred in predictions:
        key = pred["concern_name"]
        prob = max(0.0, min(1.0, float(pred["probability"])))
        pct = int(round(prob * 100))
        dot_pct = max(3, min(97, pct))
        is_elevated = bool(pred.get("is_detected"))
        label = html.escape(format_attribute_name(key))
        expl = html.escape(ATTRIBUTE_LABELS.get(key, {}).get("explanation", ""))

        if key == "textures_flat":
            fill_color = "#5E8068"
            badge_cls = "derma-pill-sage"
            badge_txt = "Even Surface" if is_elevated else "Moderate"
        elif is_elevated:
            fill_color = "#A95E55"
            badge_cls = "derma-pill-accent"
            badge_txt = "Needs Attention"
        else:
            fill_color = "#D6B75C"
            badge_cls = "derma-pill-gold"
            badge_txt = "Balanced"

        rows_html.append(
            f'<div class="ft-slider-row">'
            f'<div class="ft-slider-head">'
            f'<div><strong style="color:#40302B;">{label}</strong>'
            f'<span class="{badge_cls}" style="margin-left:0.4rem;">{badge_txt}</span></div>'
            f'<strong style="color:#40302B;">{pct}%</strong>'
            f'</div>'
            f'<div class="ft-slider-track">'
            f'<div class="ft-slider-fill" style="width:{pct}%;background-color:{fill_color};"></div>'
            f'<div class="ft-slider-dot" style="left:{dot_pct}%;"></div>'
            f'</div>'
            f'<div style="font-size:0.78rem;color:#65534B;margin-top:0.28rem;">{expl}</div>'
            f'</div>'
        )

    st.html(
        f'<div class="ft-report-card">'
        f'<div class="derma-eyebrow">{html.escape(title)}</div>'
        f'<div style="font-size:0.84rem;color:#65534B;margin-bottom:0.25rem;">Observable surface characteristics translated into everyday skincare terms</div>'
        f'{"".join(rows_html)}'
        f'</div>'
    )


def render_interactive_facial_scanner(
    predictions: list[dict[str, Any]],
    face_image_uri: str | None = None,
    face_box: tuple[float, float, float, float] | None = None,
    scan_id: int | None = None,
    recorded_at: str = "",
    image_stored: bool = False,
    summary_text: str = "",
    animate_scan: bool = True,
) -> None:
    """Render an interactive AI facial skin scanner over the user's actual photograph.

    Uses `streamlit.components.v1.html` so SVG facial contours, animated scan beam,
    translucent region highlights, and clickable glowing markers render cleanly with
    instant client-side interactivity and reduced-motion accessibility support.
    """
    # Map backend concern keys to facial regions (normalized relative to the face box)
    region_specs: dict[str, dict[str, Any]] = {
        "textures_raised_or_bumpy": {
            "region": "Forehead & Upper Zone",
            "rx": 0.50,
            "ry": 0.25,
            "zone_rx": 0.28,
            "zone_ry": 0.11,
        },
        "textures_rough_or_flaky": {
            "region": "Left Cheek",
            "rx": 0.27,
            "ry": 0.57,
            "zone_rx": 0.14,
            "zone_ry": 0.13,
        },
        "textures_flat": {
            "region": "Right Cheek & Temple",
            "rx": 0.73,
            "ry": 0.53,
            "zone_rx": 0.15,
            "zone_ry": 0.14,
        },
        "textures_fluid_filled": {
            "region": "Jawline & Chin",
            "rx": 0.50,
            "ry": 0.83,
            "zone_rx": 0.20,
            "zone_ry": 0.10,
        },
        "symptom_darkening": {
            "region": "Upper Cheek & Bridge",
            "rx": 0.67,
            "ry": 0.41,
            "zone_rx": 0.14,
            "zone_ry": 0.10,
        },
        "color_darkening": {
            "region": "Upper Cheek & Bridge",
            "rx": 0.67,
            "ry": 0.41,
            "zone_rx": 0.14,
            "zone_ry": 0.10,
        },
    }

    bx, by, bw, bh = face_box if face_box else (0.24, 0.12, 0.52, 0.72)
    bx = max(0.08, min(0.45, float(bx)))
    by = max(0.05, min(0.35, float(by)))
    bw = max(0.28, min(0.84, float(bw)))
    bh = max(0.35, min(0.86, float(bh)))

    # SVG viewBox 400x440 normalized coordinates
    vw, vh = 400.0, 440.0
    cx = (bx + bw * 0.5) * vw
    cy = (by + bh * 0.5) * vh
    rx_face = bw * 0.52 * vw
    ry_face = bh * 0.52 * vh

    # Smooth anatomical face boundary path (forehead -> cheeks -> jawline -> chin)
    face_path = (
        f"M {cx:.1f} {cy - ry_face * 0.96:.1f} "
        f"C {cx + rx_face * 0.78:.1f} {cy - ry_face * 0.95:.1f}, "
        f"{cx + rx_face * 1.04:.1f} {cy - ry_face * 0.35:.1f}, "
        f"{cx + rx_face * 0.94:.1f} {cy + ry_face * 0.22:.1f} "
        f"C {cx + rx_face * 0.82:.1f} {cy + ry_face * 0.72:.1f}, "
        f"{cx + rx_face * 0.36:.1f} {cy + ry_face * 1.00:.1f}, "
        f"{cx:.1f} {cy + ry_face * 1.02:.1f} "
        f"C {cx - rx_face * 0.36:.1f} {cy + ry_face * 1.00:.1f}, "
        f"{cx - rx_face * 0.82:.1f} {cy + ry_face * 0.72:.1f}, "
        f"{cx - rx_face * 0.94:.1f} {cy + ry_face * 0.22:.1f} "
        f"C {cx - rx_face * 1.04:.1f} {cy - ry_face * 0.35:.1f}, "
        f"{cx - rx_face * 0.78:.1f} {cy - ry_face * 0.95:.1f}, "
        f"{cx:.1f} {cy - ry_face * 0.96:.1f} Z"
    )

    markers_data: list[dict[str, Any]] = []
    default_idx = 0
    for idx, pred in enumerate(predictions):
        key = pred["concern_name"]
        spec = region_specs.get(
            key,
            {"region": "Facial Zone", "rx": 0.5, "ry": 0.5, "zone_rx": 0.14, "zone_ry": 0.12},
        )
        prob = max(0.0, min(1.0, float(pred["probability"])))
        pct = int(round(prob * 100))
        is_elevated = bool(pred.get("is_detected"))

        if key == "textures_flat":
            color = "#4CA6A0"
            highlight_rgba = "rgba(76, 166, 160, 0.22)"
            status = "Even Surface" if is_elevated else "Moderate"
            badge_bg = "#E5F4F2"
            badge_fg = "#2A6B66"
        elif is_elevated:
            color = "#C95B6B"
            highlight_rgba = "rgba(201, 91, 107, 0.24)"
            status = "Needs Care"
            badge_bg = "#FCECEE"
            badge_fg = "#9E3546"
        else:
            color = "#48A3BA"
            highlight_rgba = "rgba(72, 163, 186, 0.20)"
            status = "Balanced"
            badge_bg = "#E6F4F8"
            badge_fg = "#256678"

        mx = (bx + spec["rx"] * bw) * vw
        my = (by + spec["ry"] * bh) * vh
        zrx = spec["zone_rx"] * bw * vw
        zry = spec["zone_ry"] * bh * vh

        markers_data.append(
            {
                "id": idx,
                "key": key,
                "label": format_attribute_name(key),
                "region": spec["region"],
                "pct": pct,
                "status": status,
                "color": color,
                "highlightRgba": highlight_rgba,
                "badgeBg": badge_bg,
                "badgeFg": badge_fg,
                "explanation": ATTRIBUTE_LABELS.get(key, {}).get("explanation", ""),
                "mx": round(mx, 1),
                "my": round(my, 1),
                "mxPct": round((mx / vw) * 100.0, 2),
                "myPct": round((my / vh) * 100.0, 2),
                "zrx": round(zrx, 1),
                "zry": round(zry, 1),
                "isElevated": is_elevated and key != "textures_flat",
            }
        )

    for idx, m in enumerate(markers_data):
        if m["isElevated"]:
            default_idx = idx
            break

    markers_json = json.dumps(markers_data)
    scan_badge = f"AI Scan #{scan_id}" if scan_id is not None else "AI Skin Scan"
    date_txt = recorded_at[:10] if recorded_at else ""
    privacy_note = (
        "Uploaded photo · Stored privately"
        if (face_image_uri and image_stored)
        else (
            "Uploaded photo · In-memory session preview"
            if face_image_uri
            else "Privacy Mode · Photo analyzed in memory only and not saved on server"
        )
    )

    if face_image_uri:
        photo_layer = (
            f'<img id="user-face-photo" src="{face_image_uri}" alt="Uploaded facial photograph" '
            f'class="scan-photo {"animate-in" if animate_scan else ""}" />'
        )
    else:
        photo_layer = (
            '<div class="privacy-silhouette">'
            '<div class="privacy-pill">Privacy Mode Active</div>'
            '<div class="privacy-sub">Original photo was not saved on the server. Upload a photo in Skin Analysis to view the interactive overlay on your photograph.</div>'
            '</div>'
        )

    zones_svg = "".join(
        f'<ellipse id="zone-{m["id"]}" class="zone-highlight" cx="{m["mx"]}" cy="{m["my"]}" '
        f'rx="{m["zrx"]}" ry="{m["zry"]}" fill="{m["highlightRgba"]}" stroke="{m["color"]}" '
        f'stroke-width="1.2" stroke-opacity="0.45" />'
        for m in markers_data
    )

    markers_buttons = "".join(
        f'<button type="button" class="marker-btn" data-idx="{m["id"]}" '
        f'aria-label="{html.escape(m["label"])} on {html.escape(m["region"])}: {m["pct"]}%" '
        f'style="left:{m["mxPct"]}%;top:{m["myPct"]}%;--mk-color:{m["color"]};">'
        f'<span class="marker-halo"></span>'
        f'<span class="marker-core"></span>'
        f'</button>'
        for m in markers_data
    )

    pills_html = "".join(
        f'<button type="button" class="attr-pill" data-idx="{m["id"]}">'
        f'<span class="pill-dot" style="background:{m["color"]};"></span>'
        f'{html.escape(m["label"])}'
        f'</button>'
        for m in markers_data
    )

    safe_summary = html.escape(summary_text or "Select any glowing point on your scan to inspect skin region details.")

    scanner_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
* {{ box-sizing: border-box; }}
html, body {{
    margin: 0;
    padding: 0;
    background: transparent;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #40302B;
}}
.scanner-shell {{
    background: #FBF8F3;
    border: 1px solid #DCCBC0;
    border-radius: 18px;
    padding: 12px;
    box-shadow: 0 6px 20px rgba(64, 48, 43, 0.065);
}}
.scanner-topbar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
}}
.scan-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #E8F5F8;
    color: #1F5B6E;
    border: 1px solid #C4E2EB;
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}}
.scan-dot {{
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #3B9DB5;
}}
.replay-btn {{
    background: #EEE3D9;
    color: #40302B;
    border: 1px solid #DCCBC0;
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s ease;
}}
.replay-btn:hover {{
    background: #E8F5F8;
    border-color: #8FC9D9;
}}
.viewport {{
    position: relative;
    width: 100%;
    height: 340px;
    border-radius: 14px;
    overflow: hidden;
    background: radial-gradient(circle at 50% 35%, #F2FAFC 0%, #D9EFF5 68%, #C6E5EE 100%);
    border: 1px solid #C5E2EC;
}}
.scan-photo {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 22%;
    display: block;
}}
.privacy-silhouette {{
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-end;
    padding: 18px;
    text-align: center;
    z-index: 1;
}}
.privacy-pill {{
    background: rgba(255, 255, 255, 0.92);
    color: #1F5B6E;
    border: 1px solid #BFE0EB;
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 700;
    margin-bottom: 6px;
}}
.privacy-sub {{
    background: rgba(255, 255, 255, 0.86);
    border-radius: 12px;
    padding: 8px 12px;
    font-size: 11.5px;
    color: #4A5A60;
    max-width: 310px;
    line-height: 1.4;
}}
.overlay-svg {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 2;
}}
.face-boundary {{
    fill: none;
    stroke: #3CA4BD;
    stroke-width: 2.2;
    stroke-dasharray: 5 6;
    stroke-linecap: round;
    filter: drop-shadow(0 0 6px rgba(60, 164, 189, 0.55));
}}
.face-boundary.animate {{
    stroke-dashoffset: 160;
    opacity: 0;
    animation: boundaryReveal 0.9s ease forwards 0.45s, dashDrift 14s linear infinite 1.35s;
}}
.zone-highlight {{
    opacity: 0.42;
    transition: opacity 0.25s ease, transform 0.25s ease;
    transform-origin: center;
}}
.zone-highlight.active {{
    opacity: 0.92;
    stroke-width: 2.1;
}}
.scan-beam {{
    position: absolute;
    left: 6%;
    right: 6%;
    height: 3px;
    border-radius: 999px;
    background: linear-gradient(90deg, transparent 0%, #57C4DC 20%, #FFFFFF 50%, #57C4DC 80%, transparent 100%);
    box-shadow: 0 0 18px 5px rgba(87, 196, 220, 0.55);
    top: -10px;
    opacity: 0;
    pointer-events: none;
    z-index: 3;
}}
.scan-beam.animate {{
    animation: scanSweep 1.6s cubic-bezier(0.45, 0, 0.55, 1) forwards 0.1s;
}}
.markers-layer {{
    position: absolute;
    inset: 0;
    z-index: 4;
}}
.marker-btn {{
    position: absolute;
    transform: translate(-50%, -50%);
    width: 28px;
    height: 28px;
    border: none;
    background: transparent;
    padding: 0;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    outline: none;
}}
.marker-btn.animate {{
    opacity: 0;
    animation: markerAppear 0.45s ease forwards 0.95s;
}}
.marker-halo {{
    position: absolute;
    width: 24px;
    height: 24px;
    border-radius: 999px;
    background: var(--mk-color);
    opacity: 0.34;
    transition: transform 0.2s ease, opacity 0.2s ease;
    animation: markerPulse 2.4s ease-in-out infinite;
}}
.marker-core {{
    position: relative;
    width: 12px;
    height: 12px;
    border-radius: 999px;
    background: #FFFFFF;
    border: 3px solid var(--mk-color);
    box-shadow: 0 0 10px rgba(255, 255, 255, 0.95), 0 2px 6px rgba(21, 6, 4, 0.25);
    transition: transform 0.2s ease;
}}
.marker-btn.active .marker-halo {{
    opacity: 0.65;
    transform: scale(1.38);
}}
.marker-btn.active .marker-core {{
    transform: scale(1.28);
    background: var(--mk-color);
    border-color: #FFFFFF;
}}
.legend-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin: 10px 0 8px 0;
    font-size: 11px;
    color: #65534B;
}}
.legend-items {{
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
}}
.legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
}}
.legend-dot {{
    width: 8px;
    height: 8px;
    border-radius: 999px;
    display: inline-block;
}}
.pill-strip {{
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-bottom: 10px;
}}
.attr-pill {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: #EEE3D9;
    border: 1px solid #DCCBC0;
    border-radius: 999px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 600;
    color: #40302B;
    cursor: pointer;
    transition: all 0.15s ease;
}}
.attr-pill:hover {{
    background: #EFF8FA;
    border-color: #8FC9D9;
}}
.attr-pill.active {{
    background: #E5F4F8;
    border-color: #3B9DB5;
    color: #164959;
}}
.pill-dot {{
    width: 7px;
    height: 7px;
    border-radius: 999px;
}}
.inspector-card {{
    background: #EEE3D9;
    border: 1px solid #DCCBC0;
    border-radius: 14px;
    padding: 10px 12px;
}}
.insp-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 4px;
}}
.insp-region {{
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #2B788E;
}}
.insp-score {{
    font-size: 18px;
    font-weight: 800;
    color: #40302B;
}}
.insp-title-row {{
    display: flex;
    align-items: center;
    gap: 7px;
    flex-wrap: wrap;
    margin-bottom: 4px;
}}
.insp-title {{
    font-size: 14px;
    font-weight: 700;
    color: #40302B;
}}
.insp-badge {{
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 10.5px;
    font-weight: 700;
}}
.insp-desc {{
    font-size: 12px;
    color: #65534B;
    line-height: 1.42;
}}
.insp-summary {{
    font-size: 11.5px;
    color: #65534B;
    margin-top: 8px;
    padding-top: 7px;
    border-top: 1px solid #DCCBC0;
    line-height: 1.38;
}}
@keyframes scanSweep {{
    0% {{ top: 2%; opacity: 0; }}
    12% {{ opacity: 1; }}
    85% {{ opacity: 1; }}
    100% {{ top: 96%; opacity: 0; }}
}}
@keyframes boundaryReveal {{
    0% {{ opacity: 0; stroke-dashoffset: 160; }}
    100% {{ opacity: 1; stroke-dashoffset: 0; }}
}}
@keyframes dashDrift {{
    0% {{ stroke-dashoffset: 0; }}
    100% {{ stroke-dashoffset: -44; }}
}}
@keyframes markerAppear {{
    0% {{ opacity: 0; transform: translate(-50%, -50%) scale(0.6); }}
    100% {{ opacity: 1; transform: translate(-50%, -50%) scale(1); }}
}}
@keyframes markerPulse {{
    0%, 100% {{ transform: scale(0.95); opacity: 0.30; }}
    50% {{ transform: scale(1.22); opacity: 0.50; }}
}}
@media (max-width: 420px) {{
    .scanner-shell {{ padding: 10px; border-radius: 14px; }}
    .viewport {{ height: 295px; }}
    .legend-row {{ font-size: 10.5px; gap: 6px; }}
    .insp-title {{ font-size: 13px; }}
    .insp-score {{ font-size: 16px; }}
    .privacy-sub {{ max-width: 100%; font-size: 11px; }}
}}
@media (prefers-reduced-motion: reduce) {{
    .face-boundary.animate, .scan-beam.animate, .marker-btn.animate, .marker-halo {{
        animation: none !important;
        opacity: 1 !important;
        stroke-dashoffset: 0 !important;
    }}
    .scan-beam {{ display: none !important; }}
}}
</style>
</head>
<body>
<div class="scanner-shell">
    <div class="scanner-topbar">
        <span class="scan-chip"><span class="scan-dot"></span>{html.escape(scan_badge)}{(" · " + html.escape(date_txt)) if date_txt else ""}</span>
        <button type="button" id="replay-scan-btn" class="replay-btn">Replay Scan</button>
    </div>

    <div class="viewport">
        {photo_layer}
        <svg class="overlay-svg" viewBox="0 0 400 440" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
            {zones_svg}
            <path id="face-boundary-path" class="face-boundary {"animate" if animate_scan else ""}" d="{face_path}" />
        </svg>
        <div id="scan-beam" class="scan-beam {"animate" if animate_scan else ""}"></div>
        <div class="markers-layer">
            {markers_buttons}
        </div>
    </div>

    <div class="legend-row">
        <div class="legend-items">
            <span class="legend-item"><span class="legend-dot" style="background:#C95B6B;"></span>Needs Care</span>
            <span class="legend-item"><span class="legend-dot" style="background:#48A3BA;"></span>Balanced</span>
            <span class="legend-item"><span class="legend-dot" style="background:#4CA6A0;"></span>Even Surface</span>
        </div>
        <span>{html.escape(privacy_note)}</span>
    </div>

    <div class="pill-strip">
        {pills_html}
    </div>

    <div class="inspector-card">
        <div class="insp-head">
            <span id="insp-region" class="insp-region"></span>
            <span id="insp-score" class="insp-score"></span>
        </div>
        <div class="insp-title-row">
            <span id="insp-title" class="insp-title"></span>
            <span id="insp-badge" class="insp-badge"></span>
        </div>
        <div id="insp-desc" class="insp-desc"></div>
        <div class="insp-summary">{safe_summary}</div>
    </div>
</div>

<script>
(function() {{
    const markers = {markers_json};
    let activeIdx = {default_idx};

    const markerBtns = document.querySelectorAll(".marker-btn");
    const attrPills = document.querySelectorAll(".attr-pill");
    const zoneEls = document.querySelectorAll(".zone-highlight");
    const replayBtn = document.getElementById("replay-scan-btn");
    const scanBeam = document.getElementById("scan-beam");
    const boundaryPath = document.getElementById("face-boundary-path");

    function selectMarker(idx) {{
        activeIdx = idx;
        const item = markers[idx] || markers[0];
        if (!item) return;

        markerBtns.forEach((btn) => {{
            btn.classList.toggle("active", Number(btn.dataset.idx) === idx);
        }});
        attrPills.forEach((pill) => {{
            pill.classList.toggle("active", Number(pill.dataset.idx) === idx);
        }});
        zoneEls.forEach((z) => {{
            z.classList.toggle("active", z.id === "zone-" + idx);
        }});

        document.getElementById("insp-region").textContent = item.region;
        document.getElementById("insp-score").textContent = item.pct + "%";
        document.getElementById("insp-title").textContent = item.label;
        const badge = document.getElementById("insp-badge");
        badge.textContent = item.status;
        badge.style.backgroundColor = item.badgeBg;
        badge.style.color = item.badgeFg;
        document.getElementById("insp-desc").textContent = item.explanation;
    }}

    markerBtns.forEach((btn) => {{
        btn.classList.add({"'animate'" if animate_scan else "''"});
        btn.addEventListener("click", () => selectMarker(Number(btn.dataset.idx)));
    }});
    attrPills.forEach((pill) => {{
        pill.addEventListener("click", () => selectMarker(Number(pill.dataset.idx)));
    }});

    if (replayBtn) {{
        replayBtn.addEventListener("click", () => {{
            if (scanBeam) {{
                scanBeam.classList.remove("animate");
                void scanBeam.offsetWidth;
                scanBeam.classList.add("animate");
            }}
            if (boundaryPath) {{
                boundaryPath.classList.remove("animate");
                void boundaryPath.offsetWidth;
                boundaryPath.classList.add("animate");
            }}
            markerBtns.forEach((btn) => {{
                btn.classList.remove("animate");
                void btn.offsetWidth;
                btn.classList.add("animate");
            }});
        }});
    }}

    selectMarker(activeIdx);
}})();
</script>
</body>
</html>"""

    components.html(scanner_doc, height=585, scrolling=False)


def render_ai_care_recommendations(predictions: list[dict[str, Any]]) -> None:
    """Render 3 concise skincare focus cards derived directly from actual detected concerns."""
    elevated_keys = {p["concern_name"] for p in predictions if p.get("is_detected") and p["concern_name"] != "textures_flat"}
    tiles: list[tuple[str, str]] = []

    if "textures_rough_or_flaky" in elevated_keys:
        tiles.append(("Hydrate & Cushion", "Layer hyaluronic acid and ceramide-rich moisturizers on damp skin to soften dry, flaky patches."))
    else:
        tiles.append(("Daily Hydration", "Maintain steady surface moisture with a lightweight humectant serum and barrier cream."))

    if "textures_raised_or_bumpy" in elevated_keys or "textures_fluid_filled" in elevated_keys:
        tiles.append(("Gentle Texture Care", "Keep cleansing mild and fragrance-free; avoid harsh scrubs over raised or reactive areas."))
    else:
        tiles.append(("Calm Cleansing", "Use a balanced, pH-friendly cleanser twice daily to keep pores comfortable without stripping."))

    if "symptom_darkening" in elevated_keys or "color_darkening" in elevated_keys:
        tiles.append(("Brighten & Protect", "Pair daily broad-spectrum SPF 30+ with gentle niacinamide or vitamin C to support even tone."))
    else:
        tiles.append(("Everyday Sun Shield", "Finish every morning ritual with broad-spectrum SPF to preserve skin clarity and tone."))

    tiles_html = "".join(
        f'<div class="ft-rec-tile">'
        f'<div class="ft-rec-title">{html.escape(title)}</div>'
        f'<div class="ft-rec-body">{html.escape(body)}</div>'
        f'</div>'
        for title, body in tiles[:3]
    )
    st.html(
        f'<div class="ft-report-card">'
        f'<div class="derma-eyebrow">AI Recommendations</div>'
        f'<div style="font-size:0.84rem;color:#65534B;">Focused cosmetic actions tailored to your current scan</div>'
        f'<div class="ft-rec-grid">{tiles_html}</div>'
        f'</div>'
    )


# === API & SHARED HELPERS ===


def get_api_client() -> DermaAPIClient:
    """Build an HTTP API client bound to the current Streamlit session."""
    base_url = st.session_state.get("api_base_url", "http://127.0.0.1:8000")
    token = st.session_state.get("auth_token")
    return DermaAPIClient(base_url=base_url, token=token)


def clear_auth_session() -> None:
    """Reset authentication and cached user session values."""
    for key in (
        "auth_token",
        "auth_user",
        "chat_messages",
        "last_analysis",
        "selected_analysis_id",
        "analysis_images",
        "analysis_face_boxes",
        "show_auth_page",
        "auth_mode",
        "auth_flash_message",
        "_just_authenticated",
    ):
        st.session_state.pop(key, None)
    st.session_state["_pending_cookie_op"] = ("clear", "")
    st.session_state["_cookie_checked"] = True
    st.session_state["_just_logged_out"] = True


def handle_api_error(exc: APIError) -> None:
    """Display user-friendly error feedback and clear expired tokens."""
    if exc.is_auth_expired:
        clear_auth_session()
        st.warning("Your session has expired. Please use Login in the top-right header to sign in again.")
    elif exc.status_code == 0:
        st.error("Unable to connect to the DermaAI service right now. Please check that the server is running.")
    else:
        st.error(f"Unable to complete request: {exc.message}")


def render_page_header(badge: str, title: str, subtitle: str, image_filename: str | None = None) -> None:
    """Render a luxury editorial header block, optionally paired with photography."""
    clean_badge = badge.replace("DermaAI · ", "").strip()
    safe_badge = html.escape(clean_badge)
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)

    img_uri = get_image_data_uri(image_filename) if image_filename else ""
    if img_uri:
        st.html(
            f'<div class="nue-page-banner">'
            f'<div class="nue-page-banner-copy">'
            f'<div class="derma-eyebrow">{safe_badge}</div>'
            f'<h1 class="derma-page-title">{safe_title}</h1>'
            f'<p class="derma-page-sub">{safe_sub}</p>'
            f'</div>'
            f'<img class="nue-page-banner-img" src="{img_uri}" alt="{safe_title}" />'
            f'</div>'
        )
        return

    st.html(
        f'<div class="derma-page-header">'
        f'<div class="derma-eyebrow">{safe_badge}</div>'
        f'<h1 class="derma-page-title">{safe_title}</h1>'
        f'<p class="derma-page-sub">{safe_sub}</p>'
        f'</div>'
    )


def render_nueskin_hero(
    eyebrow: str,
    headline_main: str,
    headline_italic: str,
    subtitle: str,
    cta_label: str,
    spotlight_title: str,
    spotlight_price: str,
    spotlight_sub: str,
    spotlight_image: str = "product_serum.jpg",
    model_image: str = "hero_model.jpg",
) -> None:
    """Render the signature nueskin-inspired split terracotta + model photography hero."""
    model_uri = get_image_data_uri(model_image)
    product_uri = get_image_data_uri(spotlight_image)
    st.html(
        f'<div class="nue-hero-grid">'
        f'<div class="nue-hero-left">'
        f'<div>'
        f'<span class="nue-hero-eyebrow">{html.escape(eyebrow)}</span>'
        f'<h1 class="nue-hero-h1">{html.escape(headline_main)} <em>{html.escape(headline_italic)}</em></h1>'
        f'<p class="nue-hero-desc">{html.escape(subtitle)}</p>'
        f'</div>'
        f'<div class="nue-hero-pill-bar"><span>{html.escape(cta_label)}</span><span>&rarr;</span></div>'
        f'</div>'
        f'<div class="nue-hero-right">'
        f'<img class="nue-hero-img" src="{model_uri}" alt="Natural glowing skin portrait" />'
        f'<div class="nue-hero-tags">'
        f'<span class="nue-glass-tag">Hydration</span>'
        f'<span class="nue-glass-tag-active">Brighten</span>'
        f'<span class="nue-glass-tag">Soothing</span>'
        f'</div>'
        f'<div class="nue-floating-card">'
        f'<div class="nue-floating-card-head"><span>{html.escape(spotlight_title)}</span><span>{html.escape(spotlight_price)}</span></div>'
        f'<div class="nue-floating-card-sub">{html.escape(spotlight_sub)}</div>'
        f'<div class="nue-floating-thumb-wrap"><img class="nue-floating-thumb" src="{product_uri}" alt="{html.escape(spotlight_title)}" /></div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )


def render_editorial_manifesto() -> None:
    """Render the centered luxury beauty manifesto strip with inline skin photography."""
    cream_uri = get_image_data_uri("editorial_cream_model.jpg")
    texture_uri = get_image_data_uri("skin_texture_macro.jpg")
    st.html(
        f'<div class="nue-manifesto">'
        f'<div class="nue-gold-pill">Where Skincare Meets Intelligence</div>'
        f'<div class="nue-manifesto-text">'
        f'Born from a passion for <em>skin wellness</em> and a commitment to <em>clarity</em> '
        f'<img class="nue-inline-chip" src="{cream_uri}" alt="Cream application" /> '
        f'dermaAI pairs observable skin analysis with <em>gentle, barrier-loving</em> '
        f'<img class="nue-inline-chip" src="{texture_uri}" alt="Glowing skin texture" /> '
        f'routines tailored to your allergies and daily ritual.'
        f'</div></div>'
    )


def render_editorial_feature_collage() -> None:
    """Render the asymmetric editorial collage pairing product pillars with layered beauty photography."""
    cream_uri = get_image_data_uri("editorial_cream_model.jpg")
    texture_uri = get_image_data_uri("skin_texture_macro.jpg")
    st.html(
        f'<div class="nue-collage-grid">'
        f'<div class="nue-collage-left">'
        f'<div><div class="nue-collage-kicker">Curated Formulation Intelligence</div>'
        f'<h2 class="nue-collage-title">Because Your Skin Deserves Genuine Clarity</h2></div>'
        f'<div class="nue-pillars">'
        f'<div><div class="nue-pillar-title">Texture &amp; Absorption</div><div class="nue-pillar-copy">Matched to visible surface hydration, flakiness, and oil balance.</div></div>'
        f'<div><div class="nue-pillar-title">Active Compatibility</div><div class="nue-pillar-copy">Morning and evening steps checked to avoid harsh overlapping actives.</div></div>'
        f'<div><div class="nue-pillar-title">Allergy Protection</div><div class="nue-pillar-copy">Declared allergens and sensitivities excluded across every match.</div></div>'
        f'</div></div>'
        f'<div class="nue-collage-right">'
        f'<img class="nue-collage-bg" src="{texture_uri}" alt="Close-up natural skin radiance" />'
        f'<img class="nue-collage-inset" src="{cream_uri}" alt="Gentle moisturizer swatch" />'
        f'<div class="nue-collage-bottom-pills">'
        f'<span class="nue-white-pill">Barrier-First Formulas</span>'
        f'<span class="nue-white-pill">Allergy-Safe Filtering</span>'
        f'<span class="nue-white-pill">AM / PM Rituals</span>'
        f'</div></div></div>'
    )


def render_product_showcase_card(
    title: str,
    brand: str,
    category: str,
    price_txt: str,
    rationale: str,
    ingredients: list[str] | None = None,
    usage: str = "",
    score: float | None = None,
    image_url: str = "",
    product_size: str = "",
    rating: float | None = None,
    product_url: str = "",
) -> None:
    """Render an image-rich luxury skincare product card with real brand packaging and INR price."""
    packshot_uri = get_image_data_uri(image_url) if image_url else ""
    is_packshot = bool(packshot_uri)
    img_uri = packshot_uri or get_image_data_uri(get_product_image_filename(category))
    media_cls = "nue-product-media packshot" if is_packshot else "nue-product-media"

    safe_title = html.escape(title)
    safe_brand = html.escape(brand or "Curated Skincare")
    safe_cat = html.escape(category)
    safe_price = html.escape(price_txt) if price_txt else ""
    safe_rationale = html.escape(clean_user_facing_text(rationale))
    safe_usage = html.escape(clean_user_facing_text(usage))

    price_html = f'<span class="nue-product-float-price">{safe_price}</span>' if safe_price else ""
    if score is not None:
        pct = int(round(normalize_match_score(score) * 100))
        score_html = f'<span class="derma-pill-gold">Match {pct}%</span>'
    else:
        score_html = ""

    meta_parts = [f"<span>{safe_brand}</span>"]
    if product_size:
        meta_parts.append(f'<span style="color:#65534B;">· {html.escape(product_size)}</span>')
    if rating is not None and float(rating) > 0:
        meta_parts.append(f'<span class="nue-product-rating">&#9733; {float(rating):.1f}</span>')

    ing_html = "".join(
        f'<span class="derma-pill-tag">{html.escape(ing)}</span>'
        for ing in (ingredients or [])[:4]
    )
    usage_html = f'<div class="nue-product-usage"><strong>Usage:</strong> {safe_usage}</div>' if safe_usage else ""
    link_html = ""
    if product_url and product_url.startswith(("http://", "https://")):
        safe_url = html.escape(product_url, quote=True)
        link_html = (
            f'<div class="nue-product-link-row">'
            f'<a class="nue-product-link-btn" href="{safe_url}" target="_blank" rel="noopener noreferrer">'
            f'View Product &#8599;</a></div>'
        )

    st.html(
        f'<div class="nue-product-card">'
        f'<div class="{media_cls}">'
        f'<img src="{img_uri}" alt="{safe_title}" />'
        f'<span class="nue-product-float-cat">{safe_cat}</span>{price_html}'
        f'</div>'
        f'<div class="nue-product-body">'
        f'<h4 class="nue-product-title">{safe_title}</h4>'
        f'<div class="nue-product-meta">{"".join(meta_parts)}</div>'
        f'<div class="nue-product-rationale">{safe_rationale}</div>'
        f'<div>{score_html}{ing_html}</div>{usage_html}{link_html}'
        f'</div></div>'
    )


def render_cosmetic_disclaimer() -> None:
    """Render the concise cosmetic & educational skincare disclaimer."""
    st.html(
        '<div class="derma-disclaimer">'
        '<strong>Cosmetic &amp; Educational Guidance Only:</strong> DermaAI evaluates observable cosmetic skin '
        'attributes for routine guidance and does <strong>not</strong> diagnose medical conditions or replace a dermatologist.'
        '</div>'
    )


def inject_public_layout_css() -> None:
    """Tune layout for unauthenticated public pages: flush sticky navbar and zero sidebar gutter."""
    st.markdown(
        """<style>
header[data-testid="stHeader"] {
    display: none !important;
}
section[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
    display: none !important;
}
.block-container {
    padding-top: 0.75rem !important;
    padding-bottom: 1.75rem !important;
    padding-left: 1.85rem !important;
    padding-right: 1.85rem !important;
    max-width: 1360px !important;
    margin: 0 auto !important;
}
@media (max-width: 720px) {
    .block-container {
        padding-top: 0.75rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }
}
</style>""",
        unsafe_allow_html=True,
    )


def render_public_navbar(active_page: str = "home") -> None:
    """Render the stable top navbar for visitors: DermaAI logo, Home, Login, and Sign Up."""
    nav_refs = st.session_state.get("public_page_refs") or {}

    def _go(target_key: str) -> None:
        if target_key == "login":
            st.session_state["auth_mode"] = "login"
        elif target_key == "signup":
            st.session_state["auth_mode"] = "register"
        target = nav_refs.get(target_key)
        if target is not None:
            st.switch_page(target)
        st.rerun()

    col_brand, col_home, col_login, col_signup = st.columns(
        [2.2, 3.6, 0.95, 1.05], vertical_alignment="center", gap="small"
    )
    with col_brand:
        st.html('<span class="derma-public-nav-anchor" style="display:none;"></span>')
        render_brand_logo(compact=True)
    with col_home:
        _, mid_col, _ = st.columns([1.3, 1.0, 1.3])
        with mid_col:
            cls = "derma-nav-home-active" if active_page == "home" else "derma-nav-home-inactive"
            st.html(f'<span class="{cls}" style="display:none;"></span>')
            if st.button("Home", key=f"pub_nav_home_{active_page}", use_container_width=True):
                if active_page != "home":
                    _go("home")
    with col_login:
        login_type = "primary" if active_page == "login" else "secondary"
        if st.button("Login", key=f"pub_nav_login_{active_page}", type=login_type, use_container_width=True):
            _go("login")
    with col_signup:
        signup_type = "primary" if active_page != "login" else "secondary"
        if st.button("Sign Up", key=f"pub_nav_signup_{active_page}", type=signup_type, use_container_width=True):
            _go("signup")


def inject_scroll_reveal_observer() -> None:
    """Attach a lightweight IntersectionObserver for smooth scroll-triggered section reveals."""
    components.html(
        """<script>
(function() {
  try {
    var doc = window.parent.document;
    var prefersReduced = window.parent.matchMedia && window.parent.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var els = doc.querySelectorAll('.derma-reveal');
    if (!els.length) return;
    if (prefersReduced || !('IntersectionObserver' in window.parent)) {
      els.forEach(function(el) { el.classList.remove('is-pending'); el.classList.add('is-visible'); });
      return;
    }
    var vh = window.parent.innerHeight || 800;
    els.forEach(function(el) {
      var rect = el.getBoundingClientRect();
      if (rect.top < vh * 0.92) {
        el.classList.remove('is-pending');
        el.classList.add('is-visible');
      } else {
        el.classList.add('is-pending');
      }
    });
    var io = new window.parent.IntersectionObserver(function(entries) {
      entries.forEach(function(entry) {
        if (entry.isIntersecting) {
          entry.target.classList.remove('is-pending');
          entry.target.classList.add('is-visible');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -30px 0px' });
    els.forEach(function(el) {
      if (el.classList.contains('is-pending')) io.observe(el);
    });
  } catch (e) {}
})();
</script>""",
        height=0,
        scrolling=False,
    )


def render_auth_gate(page_name: str) -> bool:
    """Check whether the user is signed in; block unauthenticated access to private views."""
    if st.session_state.get("auth_token"):
        return True
    st.html(
        f'<div class="derma-notice-card">'
        f'<strong>Sign in required to access {html.escape(page_name)}</strong><br/>'
        f'Please log in or create a DermaAI account to view your personal skin studio, '
        f'analysis results, and tailored routines.'
        f'</div>'
    )
    pub_refs = st.session_state.get("public_page_refs") or {}
    c1, c2, _ = st.columns([1.0, 1.0, 2.5], gap="small")
    with c1:
        if st.button("Login", key=f"gate_login_{page_name}", type="primary", use_container_width=True):
            st.session_state["auth_mode"] = "login"
            if pub_refs.get("login") is not None:
                st.switch_page(pub_refs["login"])
            st.rerun()
    with c2:
        if st.button("Sign Up", key=f"gate_signup_{page_name}", use_container_width=True):
            st.session_state["auth_mode"] = "register"
            if pub_refs.get("signup") is not None:
                st.switch_page(pub_refs["signup"])
            st.rerun()
    return False


def render_metric_card(label: str, value: str, helper: str = "") -> None:
    """Render a clean, warm-toned KPI card."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    safe_helper = html.escape(helper)
    st.html(
        f'<div class="derma-metric">'
        f'<div class="derma-metric-label">{safe_label}</div>'
        f'<div class="derma-metric-value">{safe_value}</div>'
        f'<div class="derma-metric-helper">{safe_helper}</div>'
        f'</div>'
    )


def render_scin_bar_chart(predictions: list[dict[str, Any]], title: str = "Skin Attribute Scores") -> None:
    """Render modern FaceTheory-inspired score bars (replaces legacy matplotlib bar chart)."""
    if not predictions:
        st.info("No prediction scores available.")
        return
    render_attribute_sliders_card(predictions, title=title)


def render_progress_chart(timeline_items: list[dict[str, Any]]) -> None:
    """Render a warm editorial multi-line progress chart across historical analyses."""
    if not timeline_items:
        st.info("No historical analyses recorded yet.")
        return

    rows = []
    for item in timeline_items:
        row: dict[str, Any] = {
            "Label": f"#{item['analysis_id']} ({item['recorded_at'][:10]})",
        }
        for key, val in (item.get("metrics") or {}).items():
            row[format_attribute_name(key)] = float(val)
        rows.append(row)

    df = pd.DataFrame(rows)
    attr_cols = [c for c in df.columns if c != "Label"]
    if not attr_cols:
        st.info("No attribute scores found in progress history.")
        return

    palette = ["#A95E55", "#40302B", "#5E8068", "#D6B75C", "#8C6D46"]
    fig, ax = plt.subplots(figsize=(7.6, 3.5), dpi=120)
    fig.patch.set_facecolor("#FBF8F3")
    ax.set_facecolor("#FBF8F3")

    for idx, col in enumerate(attr_cols):
        ax.plot(
            df["Label"],
            df[col],
            marker="o",
            linewidth=2.2,
            markersize=5.5,
            color=palette[idx % len(palette)],
            label=col,
        )

    ax.set_ylim(0.0, 1.05)
    ax.set_ylabel("Attribute Score", fontsize=9, color="#65534B")
    ax.set_title("Historical Skin Attribute Trends", fontsize=10.5, fontweight="bold", color="#40302B", pad=10)
    ax.tick_params(axis="x", rotation=20, labelsize=8, colors="#40302B")
    ax.tick_params(axis="y", labelsize=8.5, colors="#40302B")
    ax.grid(True, linestyle="--", alpha=0.45, color="#DCCBC0")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color("#DCCBC0")

    leg = ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8, facecolor="#FBF8F3", edgecolor="#DCCBC0")
    for txt in leg.get_texts():
        txt.set_color("#40302B")

    fig.tight_layout()
    with st.container(border=True):
        st.pyplot(fig, use_container_width=True)
    plt.close(fig)
