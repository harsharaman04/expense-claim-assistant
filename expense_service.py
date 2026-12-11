"""Expense policy validation and mock claim processing.

The public ``validate_expense`` function accepts the claim dictionary collected
by the conversation module and returns a JSON-friendly validation result.
"""
from __future__ import annotations

import math
import uuid
from datetime import date, datetime
from typing import Any, Dict, Mapping, Optional


# Per-claim thresholds in INR. Amounts above a threshold remain valid but need
# manual review; the thresholds are sample policy values for this prototype.
CATEGORY_LIMITS: Dict[str, float] = {
    "travel": 25000.0,
    "food": 5000.0,
    "accommodation": 15000.0,
    "office supplies": 10000.0,
    "communication": 5000.0,
    "other": 5000.0,
}

CATEGORY_ALIASES = {
    "travel": ("transport", "cab", "taxi", "flight", "train", "bus", "fuel"),
    "food": ("meal", "lunch", "dinner", "breakfast", "refreshment"),
    "accommodation": ("hotel", "stay", "lodging"),
    "office supplies": ("stationery",),
    "communication": ("internet", "mobile", "phone", "telephone"),
    "other": ("misc", "miscellaneous"),
}

_REQUIRED_FIELDS = ("category", "amount", "date", "description", "receipt_attached")


def _normalize_category(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    category = " ".join(value.strip().lower().split())
    if category in CATEGORY_LIMITS:
        return category
    for canonical, aliases in CATEGORY_ALIASES.items():
        if category in aliases:
            return canonical
    return None


def _parse_expense_date(value: Any) -> Optional[date]:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None

    raw = value.strip()
    for date_format in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, date_format).date()
        except ValueError:
            continue
    return None


def validate_expense(claim: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate a collected claim against the sample policy.

    ``valid`` is false for incomplete or malformed claims. Policy exceptions
    (over-limit amounts and missing receipts) are reported in ``flags`` and
    set ``requires_review`` without rejecting the claim.
    """
    errors = []
    flags = []

    if not isinstance(claim, Mapping):
        raise TypeError("claim must be a mapping of expense fields")

    for field in _REQUIRED_FIELDS:
        value = claim.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            errors.append(f"{field} is required")

    category = _normalize_category(claim.get("category"))
    if claim.get("category") is not None and category is None:
        errors.append("category is not supported")

    amount: Optional[float] = None
    raw_amount = claim.get("amount")
    if raw_amount is not None:
        if isinstance(raw_amount, bool):
            errors.append("amount must be a finite number greater than zero")
        else:
            try:
                amount = float(raw_amount)
            except (TypeError, ValueError):
                errors.append("amount must be a finite number greater than zero")
            else:
                if not math.isfinite(amount) or amount <= 0:
                    errors.append("amount must be a finite number greater than zero")
                    amount = None

    expense_date = _parse_expense_date(claim.get("date"))
    if claim.get("date") is not None and expense_date is None:
        errors.append("date must be a valid YYYY-MM-DD, DD-MM-YYYY or DD/MM/YYYY date")

    description = claim.get("description")
    if description is not None and not isinstance(description, str):
        errors.append("description must be text")

    receipt_attached = claim.get("receipt_attached")
    if receipt_attached is not None and not isinstance(receipt_attached, bool):
        errors.append("receipt_attached must be true or false")

    limit = CATEGORY_LIMITS.get(category) if category else None
    if category and amount is not None and limit is not None and amount > limit:
        flags.append(
            f"amount exceeds the {category} guideline of INR {limit:.2f}"
        )
    if receipt_attached is False:
        flags.append("receipt is missing; supporting documentation is required")

    return {
        "valid": not errors,
        "requires_review": bool(flags),
        "errors": errors,
        "flags": flags,
        "category": category,
        "amount": amount,
        "category_limit": limit,
        "receipt_attached": receipt_attached,
    }


def generate_claim_id(claim: Mapping[str, Any], confirmed: bool = False) -> str:
    """Return a mock claim ID only for a valid claim explicitly confirmed."""
    if not confirmed:
        raise ValueError("claim must be confirmed before generating a claim ID")
    validation = validate_expense(claim)
    if not validation["valid"]:
        raise ValueError(
            "claim is invalid: " + "; ".join(validation["errors"])
        )
    return f"CLM-{uuid.uuid4().hex[:10].upper()}"


def process_expense(
    claim: Mapping[str, Any], confirmed: bool = False
) -> Dict[str, Any]:
    """Validate a claim and return its mock ID only after valid confirmation."""
    validation = validate_expense(claim)
    result: Dict[str, Any] = {"validation": validation, "claim_id": None}
    if confirmed:
        if not validation["valid"]:
            raise ValueError(
                "claim is invalid: " + "; ".join(validation["errors"])
            )
        result["claim_id"] = f"CLM-{uuid.uuid4().hex[:10].upper()}"
    return result
