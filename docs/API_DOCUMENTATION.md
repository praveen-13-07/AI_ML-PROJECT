# DermaAI — API Documentation

Base URL (local development): `http://127.0.0.1:8000`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`  
Authentication: HMAC-SHA256 signed Bearer token (`Authorization: Bearer <token>`) obtained from `/api/register` or `/api/login`.

---

## 1. Complete Endpoint Inventory (23 Paths)

| Group | Method & Path | Auth | Description |
| :--- | :--- | :---: | :--- |
| **System** | `GET /` | Public | Application metadata, version (`0.8.0-phase8`), cosmetic disclaimer |
| **System** | `GET /health` | Public | SQLite connectivity, loaded ML model name, GPU/CPU device |
| **Auth** | `POST /api/register` | Public | Creates `User` + default `UserPreference`, returns `access_token` |
| **Auth** | `POST /api/login` | Public | Authenticates email or username + password, returns `access_token` |
| **Profile** | `GET /api/profile` | Bearer | Returns `UserPublic` + `UserPreferenceSchema` |
| **Profile** | `PUT /api/profile` | Bearer | Updates full name, skin profile, budget, allergies, consent |
| **Analysis** | `POST /api/analyze` | Bearer | Multipart upload (`file`, `consent_to_store_image`, `allow_close_up_skin`) -> quality gate -> MobileNetV3 inference -> SQLite |
| **Analysis** | `GET /api/analysis/history` | Bearer | Lists authenticated user's past analyses newest-first |
| **Analysis** | `GET /api/analysis/{analysis_id}` | Bearer | Full prediction breakdown for one owned analysis (`404` if not owned) |
| **Analysis** | `DELETE /api/analysis/{analysis_id}` | Bearer | Deletes analysis record and any stored facial image file from disk |
| **Progress** | `GET /api/progress` | Bearer | Chronological `ProgressHistory` snapshots for progress charting |
| **Catalog** | `GET /api/ingredients` | Public | Lists curated ingredients (`?search=&concern=`) |
| **Catalog** | `GET /api/ingredients/{ingredient_id}` | Public | Detailed ingredient benefits, cautions, compatibility (`404` if missing) |
| **Catalog** | `GET /api/products` | Public | Lists sample catalog products (`?category=&price_tier=&max_price=&skin_type=`) |
| **Catalog** | `GET /api/products/{product_id}` | Public | Full details for one sample catalog product (`404` if missing) |
| **Preferences** | `GET /api/preferences` | Bearer | Saved skincare preferences + 5-question skin survey |
| **Preferences** | `POST /api/preferences` | Bearer | Saves questionnaire, allergies, sensitivities, budget & derives skin profile |
| **Recommendations** | `GET /api/recommendations` | Bearer | Summary of latest analysis context and stored recommendations |
| **Recommendations** | `POST /api/recommendations/generate` | Bearer | Runs hybrid rule-based engine with allergy & budget filtering |
| **Recommendations** | `GET /api/recommendations/history` | Bearer | Lists persisted recommendations for the authenticated user |
| **Routines** | `POST /api/routines/generate` | Bearer | Generates & persists AM/PM routine steps with compatibility checks |
| **Routines** | `GET /api/routines` | Bearer | Retrieves saved morning and evening routine steps |
| **Routines** | `PUT /api/routines/{item_id}` | Bearer | Customizes a specific routine step's product or note |
| **Chatbot** | `POST /api/chat` | Bearer | Contextual DermaAI Assistant turn persisted to `chat_history` |
| **Chatbot** | `GET /api/chat/history` | Bearer | Chronological chat history for the authenticated user |
| **Chatbot** | `DELETE /api/chat/history` | Bearer | Clears all chat history for the authenticated user |
| **Chatbot** | `GET /api/chat/suggestions` | Optional | 6 suggested questions (tailored to user data if signed in) |

---

## 2. Key Request & Response Examples

### `POST /api/preferences`
```json
{
  "budget_range": "Mid-range",
  "allergies": ["fragrance"],
  "sensitivities": ["retinol"],
  "preferred_routine_complexity": "standard",
  "questionnaire": {
    "oily_day": true,
    "tight_after_wash": false,
    "dry_cheeks": false,
    "oily_tzone": true,
    "frequent_irritation": false
  }
}
```

### `POST /api/recommendations/generate`
```json
{
  "analysis_id": null,
  "budget_range": "Budget",
  "top_k_per_category": 2
}
```
Returns `recommendations` (ranked safe products with `rationale`, `score`, `is_sample_catalog`), `matched_ingredients`, `excluded_products` (with exact allergy/budget exclusion reasons), `safety_notices`, and `disclaimer`.

### `POST /api/chat`
```json
{
  "message": "Explain my latest skin analysis and how niacinamide fits my AM routine.",
  "analysis_id": null
}
```
- **200 OK:** Returns `reply`, `provider`, `model`, `analysis_id_used`, `safety_flags`, and `disclaimer`.
- **503 Service Unavailable:** Returned when `OPENAI_API_KEY` or `GEMINI_API_KEY` is still a placeholder in `.env`.

---

## 3. Standard Error Status Codes

| Code | Meaning |
| :---: | :--- |
| `400` | Unsupported file extension, empty upload, or corrupted image bytes |
| `401` | Invalid login credentials, missing Bearer token, or expired/tampered token |
| `404` | Requested analysis, ingredient, product, or routine item not found (or owned by another user) |
| `409` | Duplicate email or username during registration |
| `413` | Uploaded image exceeds `MAX_UPLOAD_SIZE_MB` (default `10 MB`) |
| `422` | Failed image quality gate (blurry, extreme lighting, no detectable face) or schema validation |
| `429` | Upstream LLM API rate limit / quota exceeded |
| `503` | Missing ML checkpoint or unconfigured LLM API key |
