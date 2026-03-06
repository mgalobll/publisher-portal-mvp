# Publisher Portal MVP

FastAPI + React MVP for campaign onboarding with ticket-level communication.

## Product Structure
- Home page with campaign cards and status previews
- Separate Profile (Account Settings) page for global publisher data
- Campaign page with checklist and links to ticket views
- Resources page for FAQ and spec links
- Dedicated ticket pages for:
  - Integrations (Jira-linked, includes pinned description)
  - Compliance (Monday-linked + file uploads)
- Separate publisher-level Slack page (single channel for the whole publisher)

## Backend Integrations Model (Dummy Data)
- Integrations maps to Jira ticket keys
- Compliance maps to Monday item IDs
- Compliance supports file uploads (stored as in-memory metadata in MVP)
- Slack is publisher-level, not campaign-level
- Publisher messages and internal messages are shown in one thread per ticket

## Run backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Run frontend
```bash
cd frontend
npm install
npm run dev
```

Frontend: `http://127.0.0.1:5173`
Backend: `http://127.0.0.1:8000`

## API summary
- `GET /api/publisher-profile`
- `PUT /api/publisher-profile`
- `GET /api/publisher-slack`
- `POST /api/publisher-slack/messages`
- `GET /api/campaigns`
- `GET /api/campaigns/{campaign_id}`
- `PATCH /api/campaigns/{campaign_id}/checklist`
- `POST /api/campaigns/{campaign_id}/integrations/updates`
- `POST /api/campaigns/{campaign_id}/integrations/updates/internal`
- `POST /api/campaigns/{campaign_id}/compliance/updates`
- `POST /api/campaigns/{campaign_id}/compliance/updates/internal`
- `POST /api/campaigns/{campaign_id}/compliance/files` (multipart form upload)

### Message payload
```json
{
  "message": "We uploaded the latest payload samples.",
  "author": "Publisher"
}
```
`author` is optional and defaults to `Publisher`.
