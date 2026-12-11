"""Conversational engine for the Expense Claim Assistant.

Public integration contract:
    result = process_message(session_id, message)
    # result contains: session_id, reply, status

The module is intentionally independent of FastAPI and Streamlit.
Expense-policy validation can be connected once Navya confirms the exact
function name and arguments in expense_service.py.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, Optional

REQUIRED_FIELDS = ("category", "amount", "date", "description", "receipt_attached")

CATEGORY_ALIASES = {
    "travel": ("travel", "cab", "taxi", "flight", "train", "bus", "fuel", "transport"),
    "food": ("food", "meal", "lunch", "dinner", "breakfast", "refreshment"),
    "accommodation": ("accommodation", "hotel", "stay", "lodging"),
    "office supplies": ("office supplies", "stationery", "printer", "pen", "paper"),
    "communication": ("communication", "internet", "mobile", "phone", "telephone"),
    "other": ("other", "miscellaneous", "misc"),
}

class ConversationManager:
    """Maintains one expense-claim conversation per session ID."""

    def __init__(self, expense_validator: Optional[Callable[[Dict[str, Any]], Any]] = None):
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.expense_validator = expense_validator

    def _new_claim(self) -> Dict[str, Any]:
        return {
            "category": None,
            "amount": None,
            "date": None,
            "description": None,
            "receipt_attached": None,
            "intent": "expense_claim",
            "validation_result": None,
        }

    def create_session(self) -> str:
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = self._new_claim()
        return session_id

    def _ensure_session(self, session_id: Optional[str]) -> str:
        if not session_id:
            return self.create_session()
        if session_id not in self.sessions:
            self.sessions[session_id] = self._new_claim()
        return session_id

    @staticmethod
    def identify_intent(message: str) -> str:
        text = message.lower().strip()
        if any(x in text for x in ("cancel", "stop this claim", "abort")):
            return "cancel"
        if any(x in text for x in ("start", "submit", "file", "make")) and any(
            x in text for x in ("claim", "expense", "reimbursement")
        ):
            return "expense_claim"
        if text in ("hi", "hello", "hey", "help") or "what can you do" in text:
            return "greeting"
        if any(x in text for x in ("status", "what have i entered", "show my details")):
            return "summary"
        return "provide_details"

    @staticmethod
    def _parse_amount(text: str, allow_bare_number: bool = False) -> Optional[float]:
        # Supports ₹1,250; Rs. 1250; INR 1250; and 1250 when amount is requested.
        pattern = r"(?:₹|rs\.?\s*|inr\s*)([0-9][0-9,]*(?:\.\d{1,2})?)"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match and allow_bare_number:
            match = re.search(r"^\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*$", text)
        if not match:
            return None
        try:
            amount = float(match.group(1).replace(",", ""))
            return amount if amount > 0 else None
        except ValueError:
            return None

    @staticmethod
    def _parse_date(text: str) -> Optional[str]:
        patterns = (
            r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{4})\b",
            r"\b(\d{4}-\d{1,2}-\d{1,2})\b",
        )
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                raw = match.group(1)
                for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
                    try:
                        return datetime.strptime(raw, fmt).date().isoformat()
                    except ValueError:
                        continue
        return None

    @staticmethod
    def _parse_category(text: str) -> Optional[str]:
        lower = text.lower()
        for category, aliases in CATEGORY_ALIASES.items():
            if any(re.search(r"\b" + re.escape(alias) + r"\b", lower) for alias in aliases):
                return category
        return None

    @staticmethod
    def _parse_receipt(text: str) -> Optional[bool]:
        lower = text.lower().strip()
        negative = ("no", "no receipt", "not attached", "not available", "don't have", "do not have")
        positive = ("yes", "yes receipt", "attached", "available", "have the receipt")
        if lower in ("no", "n") or any(x in lower for x in negative):
            return False
        if lower in ("yes", "y") or any(x in lower for x in positive):
            return True
        return None

    def _extract_information(self, claim: Dict[str, Any], message: str) -> None:
        text = message.strip()
        lower = text.lower()

        category = self._parse_category(text)
        if category:
            claim["category"] = category

        amount = self._parse_amount(text, allow_bare_number=(claim["amount"] is None))
        if amount is not None:
            claim["amount"] = amount

        date_value = self._parse_date(text)
        if date_value:
            claim["date"] = date_value

        receipt = self._parse_receipt(text)
        if receipt is not None and ("receipt" in lower or lower in ("yes", "y", "no", "n")):
            claim["receipt_attached"] = receipt

        desc_match = re.search(r"(?:description|purpose|reason)\s*[:=-]\s*(.+)", text, re.IGNORECASE)
        if desc_match:
            claim["description"] = desc_match.group(1).strip()
        elif len(text.split()) >= 3 and not category and amount is None and not date_value:
            # Free-text purpose is accepted only when it is not a short answer to a field prompt.
            if not any(word in lower for word in ("receipt", "attached", "available")):
                claim["description"] = text

    @staticmethod
    def _missing_fields(claim: Dict[str, Any]):
        return [field for field in REQUIRED_FIELDS if claim.get(field) is None]

    @staticmethod
    def _question_for(field: str) -> str:
        questions = {
            "category": "What is the expense category? For example: travel, food, accommodation, office supplies or communication.",
            "amount": "What is the expense amount in INR? For example: ₹1,250.",
            "date": "What was the expense date? Please use DD-MM-YYYY.",
            "description": "Please provide a short description or purpose of this expense.",
            "receipt_attached": "Do you have the receipt? Please answer Yes or No.",
        }
        return questions[field]

    @staticmethod
    def _apply_correction(claim: Dict[str, Any], message: str) -> bool:
        match = re.search(
            r"(?:change|correct|update|replace)\s+(category|amount|date|description|receipt)\s+(?:to|as|with)\s+(.+)",
            message.strip(), re.IGNORECASE
        )
        if not match:
            return False
        field, value = match.group(1).lower(), match.group(2).strip()
        if field == "category":
            parsed = ConversationManager._parse_category(value)
            if parsed:
                claim["category"] = parsed
                return True
        elif field == "amount":
            parsed = ConversationManager._parse_amount(value, allow_bare_number=True)
            if parsed is not None:
                claim["amount"] = parsed
                return True
        elif field == "date":
            parsed = ConversationManager._parse_date(value)
            if parsed:
                claim["date"] = parsed
                return True
        elif field == "description":
            claim["description"] = value
            return True
        elif field == "receipt":
            parsed = ConversationManager._parse_receipt(value)
            if parsed is not None:
                claim["receipt_attached"] = parsed
                return True
        return False

    @staticmethod
    def _summary(claim: Dict[str, Any]) -> str:
        receipt = "Yes" if claim.get("receipt_attached") is True else (
            "No" if claim.get("receipt_attached") is False else "Not provided"
        )
        return (
            "Here are the details collected so far:\n"
            f"- Category: {claim.get('category') or 'Not provided'}\n"
            f"- Amount: {claim.get('amount') if claim.get('amount') is not None else 'Not provided'}\n"
            f"- Date: {claim.get('date') or 'Not provided'}\n"
            f"- Description: {claim.get('description') or 'Not provided'}\n"
            f"- Receipt attached: {receipt}"
        )

    def process_message(self, session_id: Optional[str], message: str) -> Dict[str, str]:
        if not isinstance(message, str) or not message.strip():
            raise ValueError("message must be a non-empty string")

        session_id = self._ensure_session(session_id)
        claim = self.sessions[session_id]
        intent = self.identify_intent(message)

        if intent == "cancel":
            self.sessions[session_id] = self._new_claim()
            return {"session_id": session_id, "reply": "This expense claim conversation has been reset. You can start again whenever you're ready.", "status": "cancelled"}

        if intent == "greeting":
            return {"session_id": session_id, "reply": "Hello! I can help you prepare an expense claim. Tell me the expense category, amount, date, purpose and whether you have a receipt.", "status": "collecting"}

        if intent == "summary":
            return {"session_id": session_id, "reply": self._summary(claim), "status": "collecting"}

        if intent == "expense_claim" and not any(claim.get(k) is not None for k in REQUIRED_FIELDS):
            return {"session_id": session_id, "reply": self._question_for("category"), "status": "collecting"}

        corrected = self._apply_correction(claim, message)
        if not corrected:
            self._extract_information(claim, message)

        missing = self._missing_fields(claim)
        if missing:
            prefix = "I've updated that detail. " if corrected else ""
            return {"session_id": session_id, "reply": prefix + self._question_for(missing[0]), "status": "collecting"}

        if self.expense_validator:
            try:
                validation = self.expense_validator(dict(claim))
                claim["validation_result"] = validation
                return {"session_id": session_id, "reply": f"All required details are collected. Expense validation result: {validation}", "status": "ready_for_review"}
            except Exception as exc:
                return {"session_id": session_id, "reply": f"All details are collected, but validation could not be completed: {exc}", "status": "validation_error"}

        return {
            "session_id": session_id,
            "reply": "All required details have been collected. The claim is ready for expense-policy validation. " + self._summary(claim),
            "status": "ready_for_validation",
        }

    def get_claim(self, session_id: str) -> Optional[Dict[str, Any]]:
        claim = self.sessions.get(session_id)
        return dict(claim) if claim else None


conversation_manager = ConversationManager()

def process_message(session_id: Optional[str], message: str) -> Dict[str, str]:
    """Function called by main.py: returns session_id, reply and status."""
    return conversation_manager.process_message(session_id, message)

def set_expense_validator(validator: Callable[[Dict[str, Any]], Any]) -> None:
    """Register Navya's validator after the team agrees on its function signature."""
    conversation_manager.expense_validator = validator
