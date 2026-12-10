from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import Optional

from conversation import process_message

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

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    result = process_message(request.session_id, request.message)
    return ChatResponse(
        session_id=result["session_id"],
        reply=result["reply"],
        status=result["status"],
    )
