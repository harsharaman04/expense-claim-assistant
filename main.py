from fastapi import FastAPI

app = FastAPI(
    title="Expense Claim Assistant API",
    version="1.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to Expense Claim Assistant"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "Expense Claim Assistant"
    }
from pydantic import BaseModel, Field
from typing import Optional
from uuid import uuid4

class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(min_length=1)

class ChatResponse(BaseModel):
    session_id: str
    reply: str
    status: str

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid4())

    return ChatResponse(
        session_id=session_id,
        reply="What type of expense would you like to claim?",
        status="collecting"
    )