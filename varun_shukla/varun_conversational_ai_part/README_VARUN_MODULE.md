# Varun's Conversational AI Module — Expense Claim Assistant

## Files in this package
- `conversation.py`: dialogue manager, intent identification, session context, field extraction, missing-field prompts, correction handling, summary and cancellation.
- `tests/test_conversation.py`: automated unit tests for the conversational module.
- `docs/INTEGRATION_FOR_HARSHA.md`: exact change needed to connect the module to the existing FastAPI `/chat` endpoint.
- `docs/VARUN_CONTRIBUTION.md`: report-ready explanation of this member's contribution.
- `docs/GROUP_UPDATE_MESSAGE.txt`: message you can send to the group.
- `docs/TESTING_AND_RUN_GUIDE.md`: setup and run instructions.

## Run locally
From the project root (the folder containing `conversation.py`):

```bash
python -m unittest discover -s tests -v
```

Quick manual test:

```python
from conversation import process_message

sid = None
for message in [
    "I want to submit an expense claim",
    "Travel",
    "2500",
    "05-12-2026",
    "Purpose: client visit to Chandigarh",
    "Yes",
]:
    result = process_message(sid, message)
    sid = result["session_id"]
    print(result)
```

## Integration contract
`process_message(session_id, message)` returns a dictionary with:
- `session_id`
- `reply`
- `status`

The status is normally `collecting`, and becomes `ready_for_validation` when all required fields are collected. It can also be `cancelled`, `ready_for_review`, or `validation_error`.

## Current design choices / limitations
- Uses Python regular expressions and rule-based parsing; no external LLM/API is required.
- Stores session state in a Python dictionary; state is lost on server restart.
- Date is normalized to ISO format (`YYYY-MM-DD`).
- The module collects category, amount, date, description and receipt availability.
- It does not invent or enforce expense policy limits. Navya's `expense_service.py` must perform policy validation.
- The exact Navya validator function signature was not present in the provided files. The module provides `set_expense_validator()` so the team can connect the agreed function without guessing its interface.
- This is a Phase-I prototype; parsing can be expanded for natural-language dates, multilingual input and more flexible correction phrasing.
