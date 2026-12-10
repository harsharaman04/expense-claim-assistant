# Testing and Run Guide

## Prerequisites
- Python 3.9 or later recommended.
- No third-party package is required to run `conversation.py` unit tests.

## Run tests
Run from the root of the project:

```bash
python -m unittest discover -s tests -v
```

The test suite covers:
1. Session creation and initial prompt.
2. Category collection.
3. Bare numeric amount as an answer to the amount prompt.
4. Date parsing and normalization.
5. Description collection.
6. Positive receipt response.
7. Negative receipt response.
8. Amount correction.
9. Summary request.
10. Cancellation and reset.
11. Empty input rejection.
12. Invalid date handling.

## Test the FastAPI application after integration
Install project dependencies from the group's `requirements.txt` if available, then run:

```bash
uvicorn main:app --reload
```

Open `/docs` in the browser and test `POST /chat`.
Use the returned `session_id` in the next request so the conversation continues in the same session.

## Evidence checklist
- Screenshot of passing unit tests.
- Screenshot of `/docs` showing the `/chat` endpoint.
- Screenshot or screen recording of a complete claim conversation.
- Screenshot of a correction and a negative/edge test.
