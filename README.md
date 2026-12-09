# ACIP — AI Career Intelligence & Cloud-Based Job Readiness Platform

**From resume creation to verified career readiness.**

ACIP is a React and Flask workspace for building resumes, recording skill evidence, practicing interviews and planning career development.

## Run locally on Windows

The project keeps React source in `frontend/`, the SQLite database in `database/`, and the Flask API in `backend/`.

Use Python 3.13 and Node.js 24 or compatible versions. Run setup from the project root in PowerShell. Create `.venv` once. Before reinstalling frontend dependencies, stop any running Vite server with **Ctrl+C** in its terminal.

```powershell
if (!(Test-Path .venv/Scripts/python.exe)) { python -m venv .venv }
.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
```

For regular use, start Flask with the existing environment and frontend build.

```powershell
.\run-backend.cmd
```

Open `http://127.0.0.1:5000` for the workspace or `http://127.0.0.1:5000/welcome` for the public landing page. Flask serves both the React build and the API. The launcher uses the local SQLite database at `database/acip.sqlite3` and ignores database overrides from the terminal or Flask dotenv files. Flask copies an existing database from its previous backend location on first startup if the new database is absent. Set a stable `ACIP_SECRET_KEY` to keep sessions valid across restarts.

### Run the frontend and backend separately for development

**Terminal 1 — Flask backend**

```powershell
.\run-backend.cmd --debug
```

The backend listens on port 5000. Check it at `http://127.0.0.1:5000/api/health`.

**Terminal 2 — React frontend**

```powershell
npm.cmd run dev --prefix frontend
```

Open the local URL printed by Vite, usually `http://localhost:5173`. Vite forwards API requests to Flask.

## Demonstration

1. Register and choose a target role in Settings.
2. Save a resume with Python and SQL in the skills field. Download the PDF and compare the resume with a job description mentioning Python, SQL and Docker.
3. Complete a SQL assessment and view the result in Digital Twin. Start a mock interview and check the follow-up question after the first answer.
4. Review a public GitHub project, create a roadmap and finish a task, and track a job or company preparation plan.
5. Return to Overview to see your progress.

## Verify the implementation

```powershell
$env:PYTHONPATH = 'backend'
.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
npm.cmd run build --prefix frontend
```

Tests cover account isolation and deletion, PDF and DOCX parsing, ATS reports, assessments, interviews, migration, OAuth state handling, jobs, company preparation and applications.

## Run in one Docker container

```powershell
docker compose up --build --detach --wait
```

Open `http://127.0.0.1:8000`. Docker Desktop lists one `app` container. Its startup logs identify the React frontend at `/` and the Flask backend at `/api`. Use `http://127.0.0.1:8000/api/health` to check the backend. The `acip-data` volume keeps SQLite in its `database/` folder and uploads in `files/`. Local Flask and Docker use separate databases. Copy `.env.example` to `.env` only when you need to change the port, configure GitHub OAuth, or set a signing key that keeps sessions valid across restarts.

For a clean shutdown that preserves your data, run `docker compose down`. Kubernetes and monitoring assets are in `infrastructure/` for the separate project demonstration.

```powershell
node infrastructure/docker/smoke.mjs http://127.0.0.1:8000
```

### Inspect successful sign-ins and registrations

ACIP appends one JSON line per successful registration or password sign-in to a private `login-events.jsonl` file. Each entry contains an event type, a UTC timestamp, up to four letters from the first name, and up to three characters from the part of the email before `@`. First names shorter than four letters show up to two. Existing sign-in entries created before event types were added have no `event` field.

In Docker, view the entries and count them from the project root:

```powershell
$events = @(docker compose exec -T app cat /acip/backend/instance/login-events.jsonl)
$events
$events.Count
```

For local Flask, the file is `backend/instance/login-events.jsonl`. The count includes successful registrations and sign-ins. A user can appear several times.

To list all current registered accounts with masked names and emails, including accounts created before logging was enabled:

```powershell
docker compose exec -T app python -m flask --app backend/wsgi.py users-summary
```

## Optional integrations

**GitHub account connection.** Register a GitHub OAuth app and set `ACIP_GITHUB_CLIENT_ID`, `ACIP_GITHUB_CLIENT_SECRET` and `ACIP_GITHUB_REDIRECT_URI`. Use `http://127.0.0.1:5000/api/github/callback` for Flask or `http://127.0.0.1:8000/api/github/callback` for Compose. The address used to start the connection must match the callback origin so the app receives its session cookie. Public repository reviews work without an OAuth connection. [GitHub OAuth documentation](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps)

**AI and NLP.** Install `backend/requirements-ai.txt` to use spaCy and Sentence Transformers. Set `ACIP_SPACY=1` to use spaCy tokenization. Set `ACIP_EMBEDDING_MODEL` to the path of a compatible local model directory to add semantic similarity to the ATS report. For interview coaching, set `ACIP_LLM_BASE_URL` to the provider's OpenAI-compatible API base, such as `http://127.0.0.1:11434/v1`, set `ACIP_LLM_MODEL` to an installed model, and supply `ACIP_LLM_API_KEY` if the provider requires it. The selected provider receives the interview question, answer excerpt and rubric gaps. The default offline scoring and adaptive questions work without these settings.

**Public listings.** Job Discovery reads the Remotive feed, links to original listings and remains available to signed-out visitors. Signed-in candidates can save opportunities to the tracker. [Remotive API](https://remotive.com/remote-jobs/api)

## Project files

- [Day-by-day development log](documentation/reports/daily-log.md)
- [Architecture](documentation/architecture/architecture.md)
- [Requirements](documentation/reports/requirements.md)
- [Interface design](documentation/architecture/interface-design.md)
- [Database design](documentation/database/database-design.md)
- [Implemented schema and migration](documentation/database/implementation.md)
- [Project report](documentation/reports/project-report.md)
- [PowerPoint presentation](documentation/reports/ACIP-Project-Presentation.pptx)
- [Minikube walkthrough](infrastructure/kubernetes/README.md)
- [Demonstration and viva guide](documentation/reports/demo-and-viva.md)
- [Landing page](documentation/screenshots/acip-landing.png), [desktop workspace](documentation/screenshots/acip-desktop.png) and [mobile workspace](documentation/screenshots/acip-mobile.png)
