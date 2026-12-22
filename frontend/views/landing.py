"""Public Animated Luxury Skincare Landing Page (Unauthenticated Visitor Experience)."""

import html

import streamlit as st
import streamlit.components.v1 as components

from frontend.circular_gallery import render_circular_gallery
from frontend.components import (
    get_image_data_uri,
    inject_scroll_reveal_observer,
    render_public_navbar,
)
from frontend.skincare_carousel import render_skincare_carousel
from frontend.waves_bg import render_waves_background


def _navigate_public(target_key: str) -> None:
    """Transition smoothly to a public route (`home`, `login`, or `signup`)."""
    if target_key == "login":
        st.session_state["auth_mode"] = "login"
    elif target_key == "signup":
        st.session_state["auth_mode"] = "register"
    pub_refs = st.session_state.get("public_page_refs") or {}
    target = pub_refs.get(target_key)
    if target is not None:
        st.switch_page(target)
    st.rerun()


def _scroll_to_about() -> None:
    """Smoothly scroll the parent window to the About DermaAI section."""
    components.html(
        """<script>
(function() {
  try {
    var doc = window.parent.document;
    var target = doc.getElementById('about-dermaai');
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  } catch (e) {}
})();
</script>""",
        height=0,
        scrolling=False,
    )


def _render_hero_section() -> None:
    """Render the split-screen luxury skincare hero with floating serum and moisturizer cards."""
    hero_uri = get_image_data_uri("hero_model.jpg")
    serum_uri = get_image_data_uri("product_serum.jpg")
    moist_uri = get_image_data_uri("product_moisturizer.jpg")

    with st.container():
        st.html('<div class="derma-route-animate lux-hero-shell" style="padding:0;overflow:hidden;border:none;background:transparent;box-shadow:none;"></div>')
        col_left, col_right = st.columns([1.0, 1.08], vertical_alignment="center", gap="large")

        with col_left:
            st.html(
                '<div class="derma-route-animate" style="padding:0.4rem 0.2rem;">'
                '<span class="lux-hero-eyebrow">Botanical &amp; AI Skin Intelligence</span>'
                '<h1 class="lux-hero-title">'
                '<span class="lux-title-line lux-tl-1">Experience the</span> '
                '<em class="lux-title-line lux-tl-2">Purest Form</em> '
                '<span class="lux-title-line lux-tl-3">of Skin Intelligence</span>'
                '</h1>'
                '<p class="lux-hero-desc">'
                'Discover your skin, understand your needs and experience personalized skincare powered by AI.'
                '</p>'
                '</div>'
            )

            btn_explore, btn_start, _ = st.columns([1.15, 1.15, 0.55], gap="small")
            with btn_explore:
                if st.button("Explore DermaAI", key="hero_explore_btn", use_container_width=True):
                    st.session_state["_scroll_to_about"] = True
            with btn_start:
                if st.button("Get Started", key="hero_get_started_btn", type="primary", use_container_width=True):
                    _navigate_public("signup")

            st.html(
                '<div class="lux-hero-trust-row">'
                '<span class="lux-trust-pill"><span class="lux-trust-dot" style="background:#5E8068;"></span>Barrier-First Rituals</span>'
                '<span class="lux-trust-pill"><span class="lux-trust-dot" style="background:#D49A93;"></span>Allergy-Safe Matching</span>'
                '<span class="lux-trust-pill"><span class="lux-trust-dot" style="background:#B84C4C;"></span>Tailored AM &amp; PM Care</span>'
                '</div>'
            )

        with col_right:
            st.html(
                f'<div class="lux-hero-visual derma-route-animate">'
                f'<img class="lux-hero-photo" src="{hero_uri}" alt="Glowing natural skin skincare portrait" />'
                f'<div class="lux-hero-scrim"></div>'
                f'<div class="lux-float-card-serum">'
                f'<img class="lux-float-thumb" src="{serum_uri}" alt="Hydrating botanical facial serum bottle" />'
                f'<div class="lux-float-kicker">Concentrated Serum</div>'
                f'<div class="lux-float-title">Radiance Balance Drops</div>'
                f'<div class="lux-float-sub">Niacinamide · Botanical Peptides</div>'
                f'</div>'
                f'<div class="lux-float-card-moisturizer">'
                f'<img class="lux-float-mini-thumb" src="{moist_uri}" alt="Luxury ceramide moisturizer jar" />'
                f'<div>'
                f'<div class="lux-float-kicker">Daily Moisture</div>'
                f'<div class="lux-float-title">Cloud Barrier Cream</div>'
                f'<div class="lux-float-sub">Ceramides · Squalane</div>'
                f'</div>'
                f'</div>'
                f'<div class="lux-hero-badge-pill">Natural Light Skin Insight</div>'
                f'</div>'
            )


def _render_about_section() -> None:
    """Render the About DermaAI editorial section in warm ivory, muted rose, and sage."""
    botanical_uri = get_image_data_uri("botanical_ritual.jpg")
    cream_uri = get_image_data_uri("editorial_cream_model.jpg")
    texture_uri = get_image_data_uri("skin_texture_macro.jpg")

    st.html(
        f'<div id="about-dermaai" class="lux-section-pad derma-reveal">'
        f'<div class="lux-about-grid">'
        f'<div class="lux-about-media">'
        f'<img src="{botanical_uri}" alt="Minimalist frosted serum bottle and ceramic cream jar with eucalyptus leaves" />'
        f'</div>'
        f'<div class="lux-about-card">'
        f'<div>'
        f'<span class="lux-eyebrow-rose">About DermaAI</span>'
        f'<h2 class="lux-section-h2">Calm Science Meets <em>Mindful Ritual</em></h2>'
        f'<p class="lux-section-sub" style="margin-bottom:0.85rem;">'
        f'Born from a belief that skincare should feel serene, honest, and deeply personal '
        f'<img class="nue-inline-chip" src="{cream_uri}" alt="Skincare cream application" /> '
        f'DermaAI translates visual surface cues '
        f'<img class="nue-inline-chip" src="{texture_uri}" alt="Natural glowing skin texture" /> '
        f'into gentle, ingredient-aware care tailored to your skin\'s rhythm.'
        f'</p>'
        f'</div>'
        f'<div class="lux-pillar-list">'
        f'<div class="lux-pillar-item">'
        f'<div class="lux-pillar-title">Surface Clarity</div>'
        f'<div class="lux-pillar-copy">Observe hydration, texture smoothness, and visible tone balance without guesswork.</div>'
        f'</div>'
        f'<div class="lux-pillar-item">'
        f'<div class="lux-pillar-title">Gentle Formulas</div>'
        f'<div class="lux-pillar-copy">Every suggestion respects declared sensitivities, fragrance preferences, and comfort.</div>'
        f'</div>'
        f'<div class="lux-pillar-item">'
        f'<div class="lux-pillar-title">Daily Balance</div>'
        f'<div class="lux-pillar-copy">Structured morning and evening steps crafted to support a resilient skin barrier.</div>'
        f'</div>'
        f'</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )


def _render_ai_analysis_intro() -> None:
    """Render the AI-powered skin analysis introduction with visual preview."""
    model_serum_uri = get_image_data_uri("serum_application_model.jpg")

    st.html('<div class="lux-section-pad derma-reveal"></div>')
    col_copy, col_visual = st.columns([1.04, 1.0], vertical_alignment="center", gap="large")

    with col_copy:
        st.html(
            '<div class="lux-ai-steps-card derma-reveal">'
            '<div>'
            '<span class="lux-eyebrow-sage">AI-Powered Skin Analysis</span>'
            '<h2 class="lux-section-h2">Understand Your Skin in <em>Three Calm Steps</em></h2>'
            '<p class="lux-section-sub" style="margin-bottom:1.15rem;">'
            'A thoughtful visual reflection designed to help you build a cleaner, gentler daily routine.'
            '</p>'
            '<div class="lux-step-row">'
            '<div class="lux-step-num">1</div>'
            '<div><strong style="color:#150604;font-size:0.92rem;">Capture in Soft Daylight</strong>'
            '<div style="font-size:0.82rem;color:#6C5850;margin-top:0.12rem;">Share a natural photo with full privacy control over image storage.</div></div>'
            '</div>'
            '<div class="lux-step-row">'
            '<div class="lux-step-num">2</div>'
            '<div><strong style="color:#150604;font-size:0.92rem;">Visual Attribute Insights</strong>'
            '<div style="font-size:0.82rem;color:#6C5850;margin-top:0.12rem;">Review clear cosmetic indicators for surface smoothness, dryness, and tone clarity.</div></div>'
            '</div>'
            '<div class="lux-step-row" style="margin-bottom:0;">'
            '<div class="lux-step-num">3</div>'
            '<div><strong style="color:#150604;font-size:0.92rem;">Curated Ritual Guidance</strong>'
            '<div style="font-size:0.82rem;color:#6C5850;margin-top:0.12rem;">Receive balanced morning and evening routines matched to your profile.</div></div>'
            '</div>'
            '</div>'
            '</div>'
        )

    with col_visual:
        st.html(
            f'<div class="lux-ai-preview derma-reveal">'
            f'<img src="{model_serum_uri}" alt="Woman applying facial serum with glass dropper in morning sunlight" />'
            f'<div class="lux-ai-scan-beam" aria-hidden="true"></div>'
            f'<div class="lux-ai-overlay-card">'
            f'<div>'
            f'<div style="font-size:0.68rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#5E8068;">Skin Intelligence Preview</div>'
            f'<div style="font-family:\'Cormorant Garamond\',Georgia,serif;font-size:1.25rem;font-weight:700;color:#150604;">Observable Surface Harmony</div>'
            f'</div>'
            f'<div class="lux-mini-metrics">'
            f'<span class="derma-pill-sage">Hydration Focus</span>'
            f'<span class="derma-pill-tag">Smooth Texture</span>'
            f'<span class="derma-pill-gold">Tone Clarity</span>'
            f'</div>'
            f'</div>'
            f'</div>'
        )


def _render_personalized_recommendations_section() -> None:
    """Render the curated luxury product recommendation showcase for visitors."""
    curated_cards = [
        {
            "category": "Cleanser",
            "title": "Silk Amino Cream Wash",
            "subtitle": "Calming Barrier Cleanse",
            "desc": "Softly lifts impurities while cushioning delicate skin with amino acids and glycerin.",
            "tags": ["Ceramides", "Glycerin"],
            "image": "product_cleanser.jpg",
            "pill_cls": "derma-pill-sage",
        },
        {
            "category": "Serum",
            "title": "Niacinamide Glow Drops",
            "subtitle": "Tone & Pore Refinement",
            "desc": "Concentrated daily hydration to support luminosity, balanced sebum, and an even finish.",
            "tags": ["Niacinamide", "Hyaluronic Acid"],
            "image": "product_serum.jpg",
            "pill_cls": "derma-pill-accent",
        },
        {
            "category": "Moisturizer",
            "title": "Velvet Lipid Recovery Cream",
            "subtitle": "Deep Moisture Cushion",
            "desc": "Restores comfort to dry or tight patches with skin-identical lipids and botanical squalane.",
            "tags": ["Squalane", "Panthenol"],
            "image": "product_moisturizer.jpg",
            "pill_cls": "derma-pill-gold",
        },
        {
            "category": "Night Ritual",
            "title": "Botanical Renewal Elixir",
            "subtitle": "Overnight Barrier Support",
            "desc": "Nourishing evening emulsion crafted to wake up to softer, visibly rested skin texture.",
            "tags": ["Bakuchiol", "Peptides"],
            "image": "product_night_treatment.jpg",
            "pill_cls": "derma-pill-tag",
        },
        {
            "category": "Sunscreen",
            "title": "Mineral Cloud SPF 50 Fluid",
            "subtitle": "Daily UV Barrier Shield",
            "desc": "Sheer, non-chalky broad-spectrum protection with mineral zinc oxide and soothing glycerin.",
            "tags": ["Zinc Oxide", "Glycerin"],
            "image": "product_sunscreen.jpg",
            "pill_cls": "derma-pill-sage",
        },
        {
            "category": "Essence",
            "title": "Hydro-Calm Barrier Essence",
            "subtitle": "Replenishing Prep & Mist",
            "desc": "Weightless humectant hydration that preps cleansed skin with hyaluronic acid and panthenol.",
            "tags": ["Hyaluronic Acid", "Panthenol"],
            "image": "carousel/carousel_07_product_photography.jpg",
            "pill_cls": "derma-pill-accent",
        },
    ]

    st.html(
        '<div class="lux-section-pad derma-reveal">'
        '<div class="lux-section-header">'
        '<span class="lux-eyebrow-rose">Personalized Skincare &amp; Formulations</span>'
        '<h2 class="lux-section-h2">Curated Formulations for <em>Every Skin Story</em></h2>'
        '<p class="lux-section-sub">'
        'Each formula in your personal studio is filtered by your allergies, sensitivities, and daily routine rhythm.'
        '</p>'
        '</div>'
        '</div>'
    )

    gallery_items: list[dict[str, object]] = [
        {
            "image": get_image_data_uri(item["image"]),
            "text": item["title"],
            "category": item["category"],
            "subtitle": item["subtitle"],
            "description": item["desc"],
            "tags": item["tags"],
            "alt": f"{item['title']} — {item['category']}: {item['subtitle']}",
        }
        for item in curated_cards
    ]
    render_circular_gallery(gallery_items, key="derma_homepage_recommendations_gallery")

    st.html('<div style="height:1.15rem;"></div>')
    cards_html: list[str] = []
    for item in curated_cards[:4]:
        img_uri = get_image_data_uri(item["image"])
        tags_html = "".join(
            f'<span class="{item["pill_cls"]}">{html.escape(tag)}</span>'
            for tag in item["tags"]
        )
        cards_html.append(
            f'<div class="lux-prod-card">'
            f'<div class="lux-prod-media">'
            f'<img src="{img_uri}" alt="{html.escape(item["title"])}" />'
            f'<span class="nue-product-float-cat">{html.escape(item["category"])}</span>'
            f'</div>'
            f'<div class="lux-prod-body">'
            f'<div>'
            f'<h3 class="nue-product-title">{html.escape(item["title"])}</h3>'
            f'<div class="nue-product-meta">{html.escape(item["subtitle"])}</div>'
            f'<div class="nue-product-rationale">{html.escape(item["desc"])}</div>'
            f'</div>'
            f'<div>{tags_html}</div>'
            f'</div>'
            f'</div>'
        )

    st.html(f'<div class="lux-product-grid derma-reveal">{"".join(cards_html)}</div>')

    st.html('<div style="height:0.95rem;"></div>')
    st.html(
        '<div class="lux-cta-banner derma-reveal">'
        '<h2>Begin Your Personalized Skin Ritual</h2>'
        '<p>Create your account to unlock AI facial attribute insights, allergy-safe recommendations, and your custom AM/PM routine.</p>'
        '</div>'
    )

    _, cta_col1, cta_col2, _ = st.columns([1.2, 1.0, 1.0, 1.2], gap="small")
    with cta_col1:
        if st.button("Get Started Free", key="footer_signup_btn", type="primary", use_container_width=True):
            _navigate_public("signup")
    with cta_col2:
        if st.button("Sign In", key="footer_login_btn", use_container_width=True):
            _navigate_public("login")

    st.html(
        '<div class="lux-footer-note">'
        'dermaAI · Cosmetic &amp; educational skincare guidance only · Designed for mindful daily rituals'
        '</div>'
    )


def _render_floating_botanicals() -> None:
    """Render ultra-subtle floating botanical silhouettes behind homepage content."""
    st.html(
        '<div class="derma-botanical-layer" aria-hidden="true">'
        '<svg class="derma-botanical-el derma-botanical-a" width="140" height="140" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M22 98C34 62 62 34 98 22C86 58 58 86 22 98Z" fill="#5E8068"/>'
        '<path d="M22 98L98 22" stroke="#FAF7F2" stroke-width="1.6" stroke-linecap="round"/>'
        '</svg>'
        '<svg class="derma-botanical-el derma-botanical-b" width="118" height="118" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M60 16C60 16 94 52 94 76C94 94.8 78.8 110 60 110C41.2 110 26 94.8 26 76C26 52 60 16 60 16Z" fill="#D49A93"/>'
        '</svg>'
        '<svg class="derma-botanical-el derma-botanical-c" width="96" height="96" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M18 82C36 48 68 32 104 30C88 64 56 84 18 82Z" fill="#5E8068"/>'
        '</svg>'
        '</div>'
    )


def render_landing_page() -> None:
    """Render the complete public, animated luxury skincare landing page."""
    render_public_navbar(active_page="home")
    _render_hero_section()
    render_skincare_carousel()
    _render_about_section()
    _render_ai_analysis_intro()
    _render_personalized_recommendations_section()
    _render_floating_botanicals()

    if st.session_state.pop("_scroll_to_about", False):
        _scroll_to_about()

    inject_scroll_reveal_observer()
    render_waves_background()
