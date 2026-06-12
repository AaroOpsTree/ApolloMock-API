# ApolloMock-API
# Apollo Mock Server — OpsTree GTM Platform

## Step 1 — Capture real Apollo responses (run once)
```bash
pip install -r requirements.txt
cp .env.example .env
# Add your real Apollo API key to .env
python capture_apollo.py
```
This burns 2 Apollo credits. Run only once.
Saves real responses to `fixtures/`.

## Step 2 — Start the mock server
```bash
uvicorn mock_apollo.main:app --port 8001 --reload
```

## Step 3 — Point your FastAPI backend at the mock
In your main backend `.env`:
```env
APOLLO_BASE_URL=http://localhost:8001
```
All Apollo calls in your backend hit the mock.
Zero credits consumed during development.

## Error simulation
```bash
POST http://localhost:8001/api/v1/mixed_companies/search?simulate_error=true
POST http://localhost:8001/api/v1/mixed_companies/search?simulate_empty=true
```
