# DermaAI — User Guide

Welcome to **DermaAI**! This guide walks you through every page of the Streamlit application (`http://localhost:8501`).

> **Reminder:** DermaAI provides cosmetic skincare education only. Always patch-test new products and consult a qualified dermatologist for persistent, painful, or worsening skin concerns.

---

## 1. Account Registration & Login
1. Open `http://localhost:8501` in your browser.
2. In the **left sidebar**, select **Register** (first-time users) or **Login** (returning users).
3. Enter your email, username, optional full name, and an 8+ character password, then click **Create Account** or **Sign In**.
4. Your session stays active across all 10 pages until you click **Log Out** or your token expires (24 hours).

---

## 2. Dashboard (`Dashboard`)
- Shows your estimated skin profile, total saved analyses, latest observed SCIN attributes, recommended product preview, AM/PM routine preview, and backend/ML status.
- Use the **Quick Navigation** buttons at the bottom to jump directly to Skin Analysis, Skin Profile, Recommendations, or DermaAI Assistant.

---

## 3. Uploading a Photo & Running Skin Analysis (`Skin Analysis`)
1. Prepare a sharp, well-lit, front-facing **JPG, JPEG, or PNG** photo (even natural lighting, no harsh shadows or motion blur).
2. Upload the file to see an immediate preview and resolution check.
3. **Privacy choice:** Leave *"Consent to store this image securely"* **unchecked** if you only want numeric analysis results saved, or check it to keep the image for personal tracking.
4. If you are uploading a close-up cheek/forehead crop without a full face, check *"Allow close-up skin patch mode"*.
5. Click **Run Skin Analysis**. You will see image quality metrics (resolution, sharpness, brightness, face count), a bar chart of the 5 SCIN attributes, and honest limitations.

---

## 4. Reviewing Results & Progress (`Analysis Results` & `Progress Tracker`)
- **Analysis Results:** Select any past session to view attribute scores vs. thresholds, plain-language meanings, and a side-by-side comparison table against an earlier session.
- **Progress Tracker:** Filter your historical snapshots by date range and view longitudinal score trends. Remember that lighting and camera angle changes affect visual scores.

---

## 5. Skin Questionnaire & Allergies (`Skin Profile`)
1. Answer the 5 self-reported skin questions (*oiliness during the day*, *tightness after washing*, *cheek dryness*, *T-zone oiliness*, *frequent irritation*).
2. Declare any ingredient allergies (such as **Fragrance**, **Salicylic Acid**, **Retinol**, etc.) and sensitivities—these are strictly excluded from all recommendations.
3. Choose your preferred budget tier (`Budget`, `Mid-range`, `Premium`, or `Custom` USD cap) and routine complexity (`simple` or `standard`), then click **Save Profile & Estimate Skin Type**.

---

## 6. Personalized Recommendations & Routines (`Recommendations` & `Skincare Routine`)
- **Recommendations:** Filter by budget and click **Generate Personalized Recommendations** to see ranked sample catalog products, why each was selected, matched ingredients, and an expandable **Excluded Products** transparency log showing why allergens or over-budget items were skipped.
- **Skincare Routine:** Click **Generate & Save AM/PM Routine** to create step-by-step morning (Cleanser, optional Serum, Moisturizer, SPF 30+ Sunscreen) and evening (Cleanser, compatible Treatment, Moisturizer) plans with compatibility checks. Expand any step to customize its product name or personal note.

---

## 7. Ingredient Explorer & AI Chatbot (`Ingredient Explorer` & `AI Chatbot`)
- **Ingredient Explorer:** Search by ingredient name or filter by cosmetic concern to inspect benefits, usage instructions, skin compatibility, irritation warnings, and combination cautions.
- **AI Chatbot (DermaAI Assistant):** Click any suggested question or type your own question. Use **New Chat** to start a fresh screen or **Clear Saved History** to erase past chat turns from SQLite. *(Requires `OPENAI_API_KEY` or `GEMINI_API_KEY` configured in `.env`.)*

---

## 8. Privacy, Image Deletion & Logout (`Settings & Privacy`)
- Update your full name or default image-storage consent.
- Click **Delete** next to any past analysis to permanently remove both its database record and any stored facial image file from disk.
- Click **Clear Saved Chat History** or **Log Out** anytime.
