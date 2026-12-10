# Integration notes for Harsha (main.py)

Replace the fixed-response body of the existing /chat endpoint with:

from conversation import process_message

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    result = process_message(request.session_id, request.message)
    return ChatResponse(
        session_id=result["session_id"],
        reply=result["reply"],
        status=result["status"]
    )

Do not keep the old fixed reply after integrating; it bypasses the conversational engine.

Important:
1. Keep the existing ChatRequest and ChatResponse models.
2. The conversation module returns a session_id even when the incoming session_id is null.
3. Each new message must pass the session_id returned by the previous response.
4. Navya's validation function is not yet connected because her exact function name,
   parameters and return structure are not available in the files shared so far.
   Once agreed, Harsha/Varun can register it using:
       from conversation import set_expense_validator
       set_expense_validator(Navya's agreed callable)
   The callable should accept one dictionary containing the collected claim fields.
5. Current session storage is in-memory. Sessions reset if the API process restarts;
   this is acceptable for a Phase-I prototype if documented as a limitation.
