# Async GitHub Developer Analyzer

A concurrent Python data pipeline that fetches and validates GitHub developer profiles and top repositories asynchronously.

## Key Features
- **Concurrent Execution:** Uses `asyncio.gather` and `httpx.AsyncClient` to fetch multiple profiles and repository lists in parallel.
- **Rate-Limit Protection:** Uses `asyncio.Semaphore` to cap concurrent requests and prevent `429 Too Many Requests` errors.
- **Automatic Retries:** Implements retry logic with async backoff for transient HTTP errors (`429`, `500`, `502`, `503`, `504`).
- **Strict Data Validation:** Enforces type safety and schema validation on environment variables and API responses using **Pydantic v2** and **pydantic-settings**.
- **Fault Tolerance:** Isolates per-user failures (such as `404 Not Found`) so a single invalid username never crashes the batch.

## Tech Stack
- Python 3.12+ & `uv`
- `httpx` (Async HTTP client)
- `pydantic` & `pydantic-settings`

## Setup & Run
1. Clone the repository and install dependencies:
   ```bash
   uv sync