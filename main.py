from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import Optional

from conversation import (
    process_message,
    set_expense_validator,
    conversation_manager
)

from expense_service import validate_expense, process_expense	

set_expense_validator(validate_expense)

app = FastAPI(title="Expense Claim Assistant API", version="1.0")

class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(min_length=1)

class ChatResponse(BaseModel):
    session_id: str
    reply: str
    status: str

@app.get("/")
def home():
    return {"message": "Welcome to Expense Claim Assistant"}

@app.get("/health")
def health():
    return {"status": "healthy", "service": "Expense Claim Assistant"}

confirmed_claims = {}
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    session_id = request.session_id
    message = request.message.strip().lower()

    # Handle claim confirmation
    if message == "confirm":
        if session_id in confirmed_claims:
            return ChatResponse(
                session_id=session_id,
                reply=(
                    "This claim has already been confirmed. "
                    f"Mock Claim ID: {confirmed_claims[session_id]}"
                ),
                status="completed"
            )

        if not session_id:
            return ChatResponse(
                session_id="",
                reply="Please complete an expense claim first.",
                status="error"
            )

        claim = conversation_manager.get_claim(session_id)

        if not claim:
            return ChatResponse(
                session_id=session_id,
                reply="No expense claim found. Please start again.",
                status="error"
            )

        required_fields = [
            "category",
            "amount",
            "date",
            "description",
            "receipt_attached"
        ]

        if any(claim.get(field) is None for field in required_fields):
            return ChatResponse(
                session_id=session_id,
                reply="Please complete all expense details before confirming.",
                status="collecting"
            )

        try:
            result = process_expense(claim, confirmed=True)
            confirmed_claims[session_id] = result["claim_id"]

            return ChatResponse(
                session_id=session_id,
                reply=(
                    "Expense claim confirmed successfully! "
                    f"Mock Claim ID: {result['claim_id']}"
                ),
                status="completed"
            )

        except ValueError as error:
            return ChatResponse(
                session_id=session_id,
                reply=f"Claim cannot be confirmed: {error}",
                status="validation_error"
            )

    # Handle normal conversation
    result = process_message(
        request.session_id,
        request.message
    )

    return ChatResponse(
        session_id=result["session_id"],
        reply=result["reply"],
        status=result["status"]
    )