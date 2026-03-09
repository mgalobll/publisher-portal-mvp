# Publisher Portal MVP

FastAPI + React MVP for campaign onboarding with role-based auth and external ticket/chat sync hooks.

## What was added
- Session auth (`Bearer` token) with two roles:
  - `publisher`: read scoped publisher page/campaigns and post only ticket messages.
  - `admin`: manage admins, publisher pages, publisher users, campaigns, profile edits, checklist/files, and sync controls.
- Admin CRUD foundations:
  - Create admin accounts.
  - Create publisher pages with links/info + Slack channel mapping.
  - Create publisher users tied to a publisher page.
  - Create campaigns under a publisher with Jira/Monday links.
- External integration service:
  - Jira comments mapped to integration ticket threads.
  - Monday updates mapped to compliance ticket threads.
  - Slack channel history/messages mapped to publisher Slack thread.
  - Inbound history sync + recurring background sync (`SYNC_INTERVAL_SECONDS`, default `120`).

## Seeded logins
- Admin: `admin@portal.local` / `admin123`
- Publisher: `publisher@acme.local` / `publisher123`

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

## Optional external sync env vars
- Jira:
  - `JIRA_BASE_URL`
  - `JIRA_EMAIL`
  - `JIRA_API_TOKEN`
- Monday:
  - `MONDAY_API_TOKEN`
- Slack:
  - `SLACK_BOT_TOKEN`
  - `SLACK_BOT_USER_ID` (optional, prevents echoing bot messages)
- Sync interval:
  - `SYNC_INTERVAL_SECONDS` (default `120`)

If credentials are not set, sync remains in `not_configured` mode and local ticket messaging still works.

## Key API routes
- Auth:
  - `POST /api/auth/login`
  - `GET /api/auth/me`
- Publisher-scoped:
  - `GET /api/publisher-profile`
  - `GET /api/publisher-slack`
  - `GET /api/campaigns`
  - `GET /api/campaigns/{campaign_id}`
  - `POST /api/campaigns/{campaign_id}/integrations/updates`
  - `POST /api/campaigns/{campaign_id}/compliance/updates`
- Admin:
  - `GET /api/admin/users`
  - `POST /api/admin/admin-users`
  - `POST /api/admin/users`
  - `GET /api/admin/publishers`
  - `POST /api/admin/publishers`
  - `POST /api/admin/publishers/{publisher_id}/campaigns`
  - `GET /api/admin/sync/status`
  - `POST /api/admin/sync/run`
  - `PUT /api/publisher-profile`
  - `PATCH /api/campaigns/{campaign_id}/checklist`
  - `POST /api/campaigns/{campaign_id}/compliance/files`
  - `POST /api/publisher-slack/messages?publisher_id={publisher_id}`
