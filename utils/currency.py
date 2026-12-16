"""Shared currency conversion and Indian Rupee (INR) formatting utilities."""

import re
from typing import Any

# Verified mid-market USD to INR exchange rate (December 2026: ~92.20 - 93.15 INR/USD).
USD_TO_INR_RATE: float = 92.5
DEFAULT_CURRENCY: str = "INR"

INR_BUDGET_CEILINGS: dict[str, float | None] = {
    "budget": 500.0,
    "low": 500.0,
    "mid-range": 1000.0,
    "midrange": 1000.0,
    "mid": 1000.0,
    "medium": 1000.0,
    "premium": None,
    "high": None,
}

_USD_TOKEN_RE = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)")
_INR_TOKEN_RE = re.compile(r"₹\s*([\d,]+(?:\.\d+)?)")


def convert_usd_to_inr(amount_usd: float) -> float:
    """Convert a USD amount into INR using the configured exchange rate."""
    return round(max(0.0, float(amount_usd)) * USD_TO_INR_RATE, 2)


def convert_inr_to_usd(amount_inr: float) -> float:
    """Convert an INR amount into USD for legacy secondary compatibility fields."""
    return round(max(0.0, float(amount_inr)) / USD_TO_INR_RATE, 2)


def ensure_inr_amount(amount: float, original_currency: str = "INR") -> float:
    """Convert `amount` to INR only if `original_currency` is `'USD'`."""
    curr = (original_currency or "INR").strip().upper()
    if curr == "USD":
        return convert_usd_to_inr(amount)
    return round(max(0.0, float(amount)), 2)


def resolve_price_inr(
    price_inr: float | int | None = None,
    price_usd: float | int | None = None,
    original_currency: str | None = "INR",
    fallback_text: str = "",
) -> float | None:
    """Resolve an item's authoritative INR price without ever double-converting.

    - If `price_inr > 0`, it is already stored in INR and returned as-is regardless of `original_currency`.
    - Otherwise, if `price_usd > 0`, converts from USD once using `USD_TO_INR_RATE`.
    - Otherwise, parses legacy `$` or `₹` strings once if available.
    """
    if price_inr is not None and float(price_inr) > 0:
        return round(float(price_inr), 2)
    if price_usd is not None and float(price_usd) > 0:
        return convert_usd_to_inr(float(price_usd))
    raw = str(fallback_text or "").strip()
    if raw:
        m_usd = _USD_TOKEN_RE.search(raw)
        if m_usd:
            return convert_usd_to_inr(float(m_usd.group(1).replace(",", "")))
        m_inr = _INR_TOKEN_RE.search(raw)
        if m_inr:
            return round(float(m_inr.group(1).replace(",", "")), 2)
    return None


def _format_indian_integer(num: int) -> str:
    """Format a non-negative integer using Indian digit grouping (e.g., 1,25,000)."""
    s = str(abs(num))
    if len(s) <= 3:
        out = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups: list[str] = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        out = ",".join(groups) + "," + last3
    return f"-{out}" if num < 0 else out


def format_inr(amount: float | int, include_decimals: bool = False) -> str:
    """Format a numeric amount as Indian Rupees with Indian number grouping (e.g., ₹1,199)."""
    val = float(amount or 0.0)
    rounded = round(val, 2)
    if not include_decimals:
        return f"₹{_format_indian_integer(int(round(rounded)))}"
    if abs(rounded - round(rounded)) < 1e-6:
        return f"₹{_format_indian_integer(int(round(rounded)))}"
    whole = int(rounded)
    frac = f"{rounded:.2f}".split(".")[1]
    return f"₹{_format_indian_integer(whole)}.{frac}"


def normalize_price_range_label(raw_text: str, price_inr: float = 0.0) -> tuple[float, str]:
    """Normalize a legacy `estimated_price_range` string and return `(price_inr, clean_inr_label)`."""
    raw = str(raw_text or "").strip()
    resolved = resolve_price_inr(price_inr=price_inr, fallback_text=raw)
    if resolved is None:
        return 0.0, raw
    if _USD_TOKEN_RE.search(raw):
        return resolved, _USD_TOKEN_RE.sub(format_inr(resolved), raw)
    if _INR_TOKEN_RE.search(raw):
        return resolved, _INR_TOKEN_RE.sub(format_inr(resolved), raw)
    return resolved, raw or format_inr(resolved)


def format_budget_label(budget_range: str | None, custom_budget_max: float | None = None) -> str:
    """Return a user-friendly INR budget label."""
    if custom_budget_max is not None and custom_budget_max > 0 and (budget_range or "").strip().lower() == "custom":
        return f"Custom (Up to {format_inr(custom_budget_max)})"
    norm = (budget_range or "Mid-range").strip().lower()
    if norm in {"budget", "low"}:
        return "Budget (Under ₹500)"
    if norm in {"mid-range", "midrange", "mid", "medium"}:
        return "Mid-range (Up to ₹1,000)"
    if norm in {"premium", "high"}:
        return "Premium (All Prices)"
    if norm == "custom":
        return "Custom (INR)"
    return "Mid-range (Up to ₹1,000)"


def normalize_match_score(score: float | int | None) -> float:
    """Clamp/normalize a recommendation match score safely into [0.0, 1.0]."""
    if score is None:
        return 0.0
    val = float(score)
    if val > 1.0:
        val = val / 16.0 if val <= 20.0 else val / 100.0
    return round(max(0.0, min(1.0, val)), 4)


def extract_item_price_inr(item: dict[str, Any]) -> float | None:
    """Resolve an item's INR price safely without double conversion."""
    return resolve_price_inr(
        price_inr=item.get("price_inr"),
        price_usd=item.get("price_usd"),
        original_currency=item.get("original_currency"),
        fallback_text=str(item.get("estimated_price_range") or ""),
    )
