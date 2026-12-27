# ProjectPath AI — Local generation and semantic search

A greenfield academic project guidance application. Phase 1 includes real registration, sign-in, sign-out, database-persisted student profiles, a responsive dashboard, account settings, and a modular React/FastAPI foundation. AGENTS.md is the authoritative product/design specification.

## Requirements

- Python 3.11 or newer (3.12 tested here)
- Node.js 20+ and npm (Node 24 tested here)
- VS Code or your preferred editor
- SQLite for local development; PostgreSQL is the production target.

No AI provider keys are required for the default mock mode. Live research uses public GitHub and Crossref metadata. Phase 4 adds planning and task progress. Phase 5 adds project assistance and editable documentation.

## Local AI without a subscription

This workstation uses Ollama 0.40.26 on loopback, Qwen3 0.6B Q4_K_M for generation and all-minilm:22m for 384-dimensional semantic vectors. It needs no hosted AI key. Requests are made by FastAPI. GitHub and Crossref still receive the search query when the student chooses to search. Existing saved mock results keep their original labels. Generate a fresh batch or compare evidence again to use the new models.

Start the local AI service in a separate PowerShell terminal at the project root. Leave it running while using the app.

```powershell
powershell.exe -NoProfile -File .\scripts\start-local-ai.ps1
```

On this computer the models are already installed. On a new Windows machine install [Ollama for Windows](https://ollama.com/download/windows), make ollama.exe available on PATH, start the script above and run the one-time importer in a second terminal. It verifies the Qwen file checksum and downloads MiniLM. The ignored .local-ai directory contains local artifacts. Keep port 11437 private.

```powershell
powershell.exe -NoProfile -File .\scripts\import-local-models.ps1
```

For a fresh checkout, start from backend/.env.example and set these values in backend/.env. Retain existing database, session and origin settings. Restart FastAPI after changes.

```dotenv
MOCK_AI=false
LLM_PROVIDER=ollama
LLM_MODEL=projectpath-qwen:0.6b
OLLAMA_PORT=11437
LOCAL_TIMEOUT=120
EMBEDDING_MODEL=all-minilm:22m
```

MOCK_AI=true explicitly selects templates and lexical TF-IDF comparison for development. With MOCK_AI=false, an empty EMBEDDING_MODEL selects TF-IDF while leaving generation enabled. Set LLM_PROVIDER=gemini only if intentionally switching to external processing with compatible Gemini model IDs and a backend credential. The hosted path has not been verified with a key. No automatic hosted or mock fallback occurs on local model errors.

The CPU service loads one model at a time. The first request and switching models can take longer. Local generation validates JSON against Pydantic contracts, limits output to at most 2,400 tokens per attempt and rejects malformed results and unchanged debugging patches. Review code, estimates, citations and suggested improvements. Small models can give inaccurate answers even when the format is valid. Avoid secrets. Submitted code is never executed by the app.

### Local model verification

Start Ollama as above. From backend with the local .env configured:

```powershell
$env:RUN_LOCAL_AI='1'
$env:RUN_SEMANTIC='1'
.\.venv\Scripts\python.exe -m pytest -q -s --basetemp="test-results/$([guid]::NewGuid())"
Remove-Item Env:RUN_LOCAL_AI, Env:RUN_SEMANTIC
```

The live generation test uses an isolated database and synthetic evidence. The ranking fixture uses ten hand-written queries and ten paraphrases, with strict first place required to count a match. MiniLM ranked 10/10 first, TF-IDF 0/10 on this intentionally low-word-overlap set. MiniLM match scores ranged from 0.417 to 0.780. Five fell below 0.60, and the highest cross-topic score was 0.463. This diagnostic set is too small to set general thresholds. Review sources even for low scores. Local comparison averages vectors for 96-word windows and rejects invalid batches. Project and candidate windows are sent together to the same model.

The separate tests/local_ai_browser.py script uses a temporary application pair on ports 8014 and 5184. Set DATABASE_URL to a fresh test SQLite file, FRONTEND_ORIGIN to http://localhost:5184, apply migrations and run Uvicorn on 8014. Start Vite with VITE_PROXY_TARGET=http://127.0.0.1:8014 on localhost:5184. Run the browser script from the root with the backend Python and CHROMIUM_EXECUTABLE set as below. This test creates a disposable account, uses live public research and downloads a PDF. The original tests/browser_smoke.py remains the deterministic mock-mode test.

## Run locally on Windows (PowerShell)

Extract the delivered archive into a new project folder. Open that folder in VS Code. Open two terminals.

### Terminal 1: backend

From the project root:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

If you have Python 3.12 instead, use `py -3.12 -m venv .venv`. Using the virtual environment's Python directly avoids PowerShell activation-policy issues.

If `py -0p` misses an installed per-user Python 3.12, create the environment from the backend folder with `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv`. For an existing installation, reuse the working environment and preserve your local .env files. See [PROJECT_MEMORY.md](PROJECT_MEMORY.md) for the latest verification and phase status.

### Terminal 2: frontend

Open a second terminal from the project root:

```powershell
cd frontend
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

Open **http://localhost:5173** using the configured hostname. Browse sample projects immediately. Selecting View project details or Recommended projects opens sign-in for visitors. You can register in the dialog or dismiss it with Escape. After authentication, sample details open directly. Recommended projects opens Discover after sign-in. Add an interest or domain to your profile, generate suggestions, save one, then use Find related projects. Use Dashboard to open the workspace and sign out from the account menu or Account settings.

Backend health: http://127.0.0.1:8000/api/v1/health
API documentation: http://127.0.0.1:8000/docs

The frontend forwards /api requests to FastAPI through Vite's proxy. SQLite data is stored at `backend/projectpath.db`. Do not commit or share that file.

### macOS / Linux equivalents

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

In a separate terminal from the project root: `cd frontend && npm ci && test -f .env || cp .env.example .env && npm run dev`.

## Architecture

```text
Browser (React + Vite)
    /api/v1 via same-origin Vite proxy
FastAPI routes --> Pydantic validation --> service / auth dependencies
    SQLAlchemy --> SQLite locally / PostgreSQL target
    Alembic manages schema revisions
```

```text
AGENTS.md
README.md
frontend/
  src/
    components/     Brand, fields, feedback
    layouts/        Authenticated app layout and navigation
    pages/          Authentication, dashboard, profile, settings
    features/       Auth context and profile completion
    hooks/          Profile data fetching
    services/       API client
    styles/         Exact AGENTS.md design tokens and responsive CSS
    tests/          Component and completion tests
backend/
  app/
    core/           Configuration, session security
    db/             Engine, session dependency
    models/         User, session, student profile
    schemas/        Auth and profile validation
    routers/        Auth/profile APIs
    services/       Authentication throttling
  alembic/          Initial migration
  tests/            API, persistence and authorization tests
tests/
  browser_smoke.py # Actual browser workflow
```

## Phase 6 verification and deployment

The Phase 6 baseline passed 22 backend tests on SQLite and the same 22 on PostgreSQL 17.12, 9 frontend tests, the Vite production build, pip check and Alembic schema checks. PostgreSQL was upgraded, rolled back to base and upgraded again in a disposable cluster. The Chrome workflow ran against PostgreSQL with mock generation and live GitHub and Crossref results, through task editing, chat, saved document edits and both downloads. One Starlette TestClient warning about an AnyIO alias remains.

The optional axe-core 4.14.1 scan found no violations of its selected WCAG A/AA rules across 11 tested states. Checks included the login form, dashboard, profile, mobile browse, sign-in dialog, recommendations, analysis, plan, roadmap, assistant and documents. Smoke tests also exercised a visible skip link, reduced motion, dialog dismissal, keyboard operation and horizontal overflow at narrow widths. These checks do not constitute accessibility certification. Manual screen-reader review and broader browser testing remain advisable.

### Reproduce the Windows PostgreSQL and browser checks

Use the existing backend environment with Playwright installed and Chrome available. From the repository root run the following. If PostgreSQL 17 is already installed, PG_BIN can point to the installation's bin directory instead of the test package. The npm packages below are test-only.

```powershell
npm.cmd install --prefix test-results/quality --ignore-scripts --no-audit --no-fund "@embedded-postgres/windows-x64@17.12.0-beta.19" axe-core@4.14.1
$env:PG_BIN = (Resolve-Path 'test-results/quality/node_modules/@embedded-postgres/windows-x64/native/bin').Path
$env:AXE_SCRIPT = (Resolve-Path 'test-results/quality/node_modules/axe-core/axe.min.js').Path
$env:CHROMIUM_EXECUTABLE = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
.\backend\.venv\Scripts\python.exe tests\postgres_check.py --browser
```

The runner creates a temporary password-protected loopback PostgreSQL cluster with a random port. It runs migrations and tests against a separate projectpath_test_quality database, then shuts down the cluster and removes the temporary directory. The browser option uses ports 8014 and 5184. Omit --browser for isolated API and migration tests without external research. The local app continues to use its configured database. Never set TEST_POSTGRES_URL to a database with student data.

### Deployment configuration

Use a separate server with a public hostname, Caddy, built frontend assets and a protected PostgreSQL database. Configure DATABASE_URL through the server's secret store. Set FRONTEND_ORIGIN to the exact HTTPS origin without a trailing slash, COOKIE_SECURE=true and MOCK_AI according to provider availability. The production factory rejects SQLite, non-HTTPS origins, insecure cookies and incomplete live model configuration. Run from backend on the server:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.production:create_app --factory --host 127.0.0.1 --port 8000
```

Set PROJECTPATH_HOST to the bare public hostname and PROJECTPATH_DIST to the absolute frontend/dist directory. With Caddy installed, validate the supplied reverse-proxy configuration from the repository root:

```powershell
caddy validate --config deploy/Caddyfile --adapter caddyfile
```

Use a service manager for FastAPI and Caddy. Serve only the built frontend directory. Keep the API bound to loopback and the database private. Before release verify HTTPS, DNS, backup restoration, secret handling, provider quotas and production limits. This project has not been published. Live Gemini generation and embeddings still need credentialed tests. Mock mode is for development and demonstrations.

## Phases 4 and 5 development workspace

For an existing installation stop FastAPI and back up the local database first. From backend in PowerShell, run the following commands. Keep your existing .env.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Revision 2365a9946d2d adds plans, roadmaps, tasks, chat_messages and documents. ReportLab 4.5.1 renders PDFs locally. No additional frontend packages or environment variables are required.

Open My projects and select a project. Overview & research contains the evidence workflow. The remaining views share the same project and signed-in owner.

1. **Plan** generates MVP scope, enhancements, stack rationale, modules, architecture, data, risks, dependencies and estimated person-hours. Editing the project makes earlier plans outdated.
2. **Roadmap** generates ordered tasks from the current plan. Initial due dates use cumulative estimated person-hours divided by team weekly capacity starting today in UTC. Missing availability defaults to six hours per week and one person. Review the deadline warning and edit dates as needed. Each new task initially depends on its predecessor. Edit prerequisites, title, milestone, criteria, priority, hours, notes and blockers. Cycles, foreign dependencies and completion before prerequisites are rejected.
3. Progress is completed tasks divided by all tasks, rounded to one decimal percent. Empty roadmaps show zero and “No tasks yet”. The dashboard shows up to five upcoming project actions. Replanning copies existing tasks into a new version, keeps completed dates, edits and dependencies, and replaces unfinished due dates. When a plan changes, new task titles are appended. Review retained tasks for obsolete scope.
4. **Assistant** saves questions and replies by project. The UI restores up to 100 messages. Coding mode accepts language, file context, code, error and intended behavior. No submitted code runs on the server. Separate input fields for snippets and errors are not stored as user messages. Replies may include excerpts. Avoid personal data and secrets.
5. **Documents** generates a Markdown draft with nine sections including references assembled from the latest saved research page for the current revision. Review it, edit it, save a new version and download Markdown or PDF. Choose earlier saved versions to review or export. The PDF is a plain text layout with headings and bundled Vera fonts. For scripts outside that font's coverage use UTF-8 Markdown. Draft edits are limited to 30,000 characters and the API request size limit also applies.

With MOCK_AI=true, suggestions and debugging examples are deterministic templates. Local debugging handles a few common Python and JavaScript errors and gives general steps for other cases. For hosted generation only, set LLM_PROVIDER=gemini and supply LLM_API_KEY and LLM_MODEL. Generation sends the selected brief, plan, skills and constraints. Project questions include progress and up to six messages. Debugging uses the submitted request and project title. Review outputs before using them. Live generation has not been verified with credentials.

| Method | Owner-scoped route under /api/v1 | Action |
| --- | --- | --- |
| POST, GET | /projects/{id}/plan | Generate or read the latest plan |
| POST, GET | /projects/{id}/roadmap | Generate, replan or read progress |
| PATCH | /tasks/{id} | Edit a current roadmap task |
| GET | /upcoming | List next actions |
| POST, GET | /projects/{id}/assistant | Ask or read project messages |
| POST, GET | /projects/{id}/documents | Generate or list versions |
| PATCH | /documents/{id} | Save body with latest_version conflict check |
| GET | /documents/{id}/export?format=md or format=pdf | Download a saved version |

Deleting the project also removes its planning, task, chat and document records. Historical profile-based suggestions and account-level run metadata are separate. Use the Tests section below to run the backend, frontend and Chrome workflow. Browser tests use a disposable database and exercise both file downloads.

## Phase 3 evidence and refinement

Phase 3 introduced revision 99c0d96efce5. Sign in, open My projects and choose a project. Run Find related projects, review the sources and choose Compare evidence. Assess innovation, inspect the citations and choose Generate alternatives. Save a proposed feature to create a new revision. The saved refinement contains its source links, data needs, limitation and validation plan.

The analyses table stores versioned output, source identifiers, timestamps and nullable scores. Each analysis links to a search and through it to a project revision. The active chain uses the latest search page and the most recent comparison, assessment and alternatives in that order. Refreshing research, rerunning a step or editing a brief invalidates downstream selections. The API rejects stale choices. Prior reports remain in storage until project deletion. The UI only displays the active chain.

| Method | Path under /api/v1/projects/{id} | Purpose |
| --- | --- | --- |
| GET | /analysis | Current chain and outdated status |
| GET, POST | /similarity | Read or compute ranked cosine results |
| GET, POST | /innovation | Read or create an evidence-linked assessment |
| POST | /ideas | Generate two or three alternatives |
| POST | /revisions | Adopt one saved alternative |

Send version and search_id from research on POST. Include parent_id from the preceding response after similarity. For revisions include a zero-based alternative index. All operations require the project owner's session and the existing mutation guard.

**Comparison method.** Local mode uses local-tfidf-v1. The title, problem, abstract and features share a vocabulary with candidate titles and excerpts. Term counts use smoothed inverse document frequency, 1 + ln((1 + document count) / (1 + document frequency)). Cosine is the dot product of normalized vectors. A zero vector yields no score. Raw cosine runs from −1 to 1. High starts at 0.80 and moderate at 0.60. Bands are provisional. A feature match requires all its significant words in the candidate text. This does not prove implementation. Page composition, incomplete metadata and synonyms can change the ranking. No plagiarism or novelty claims are made.

**Providers.** MOCK_AI=true keeps comparison and guidance local. Mock assessments and alternatives illustrate the workflow. For live Gemini generation configure the Phase 2 settings and MOCK_AI=false. To enable semantic comparison also set EMBEDDING_MODEL to a Gemini model ID supporting batchEmbedContents. Leave it empty for local comparison. Remote comparison sends the brief text and candidate titles and excerpts. Live assessment and refinement send the brief, selected profile constraints, skills and up to five bounded citations. Never include sensitive data. Provider failures surface as errors. Neither live Gemini path was tested with credentials.

**Innovation.** Each rating ranges from 1 to 5. The provisional index weights differentiation 35%, user impact 25%, feasibility 25% and validation readiness 15%. It requires all four ratings, recorded skills and two distinct relevant cited excerpts among the top five. Each qualifying excerpt needs at least 40 characters plus two shared terms, a feature match or cosine of at least 0.60. This heuristic remains uncalibrated. Insufficient evidence leaves the score empty. Verify cited claims manually.

The expanded browser smoke test requires at least one live result for the public learning analytics query. The backend tests use isolated fixtures and do not require provider keys.

## Phase 2 storage and discovery

The local database is backend/projectpath.db when starting from backend with the default DATABASE_URL. It survives sign-out and restarts. This SQLite file contains private student data and has no application-level file encryption. Protect it with OS permissions, keep backups private and never upload it. The browser keeps a session cookie. The app database holds account and project data.

| Tables | Contents |
| --- | --- |
| users, sessions | Name, email, Argon2id password hash, session token digests and expiry |
| student_profiles | Academic details, skills, interests and constraints |
| recommendations, ai_runs | Input snapshots, ranked suggestions and separate generation metadata |
| projects, project_revisions | Owner, project summary and versioned briefs |
| research_searches, research_results | Revision, query, page, source status, UTC retrieval time and evidence |

Revision 8dd114f07911 added six tables. Deleting a project removes its revisions, searches, results and analyses. Recommendation history remains independent. Use PostgreSQL before deployment and plan a separate data transfer if moving existing SQLite records. Changing DATABASE_URL alone does not copy records.

All endpoints below require an authenticated session. See backend/app/routers/discovery.py and frontend/src/pages/Discovery.jsx and Workspace.jsx.

| Method | Path under /api/v1 | Purpose |
| --- | --- | --- |
| GET | /discovery/settings | Current generation mode and public model identifiers |
| POST, GET | /recommendations | Generate or list last ten batches |
| POST, GET | /projects | Save a brief or list owned projects |
| GET, PATCH, DELETE | /projects/{id} | Read, replace brief with version check, delete |
| POST, GET | /projects/{id}/research | Search or read last persisted search |

**Recommendation mode.** MOCK_AI=true defaults to four deterministic SDG 4 education templates tailored to the first interest or domain. No model credentials are needed. To try Gemini set LLM_PROVIDER=gemini, MOCK_AI=false, LLM_MODEL to an available Gemini model ID and LLM_API_KEY in backend/.env and restart FastAPI. Never place credentials in frontend variables. Live requests share skills, interests, domains, career goal, preferred SDGs, difficulty, time, deadline, budget and team size. Avoid identifiers in free text. Invalid output fails validation and is retried within PROVIDER_RETRIES. See .env.example for timeout, prompt version and token limits. Live Gemini generation has not been verified with a key.

The provisional fit score uses skill fit (30%), relevance (25%), feasibility (25%) and learning value (20%). Required skills count as 0/60/85/100 for absent/beginner/intermediate/advanced, averaged. Relevance is the percent of interest and domain terms present in the title, abstract, domain or features. Feasibility uses remaining team hours divided by estimated hours, capped at 100%, multiplied by 0.75 for difficulty mismatch. Missing time inputs start at 50. Learning value assigns 100 for one missing skill, 60 for none, 40 for several. Check budget, SDG alignment and scope manually. These heuristics are uncalibrated.

**Research is independent of mock AI.** Only the submitted search text and retrieval parameters go to GitHub and Crossref. GITHUB_TOKEN is optional and sent only to GitHub. Five records per source per page, up to ten pages. An identical repeat of the latest complete search on a revision uses the cache for 15 minutes. Refresh bypasses cache. The workspace displays the latest stored search, flags stale revisions and distinguishes provider failures, partial coverage and empty results. Search hits are candidates for review.

## Phase 1 endpoints

All paths are relative to /api/v1.

| Method | Endpoint | Access |
|---|---|---|
| GET | /health | Public |
| GET | /examples/{slug} | Authenticated sample project brief |
| POST | /auth/register | Public; creates user and session |
| POST | /auth/login | Public; authenticates |
| POST | /auth/logout | Revokes current session |
| GET | /auth/me | Authenticated |
| GET | /profile | Authenticated; current user's profile |
| PUT | /profile | Authenticated; replaces current user's profile |
| POST | /profile/analyze | Authenticated review of saved skills and latest suggestions |

Mutating requests require the `X-ProjectPath-Request: 1` header; browser requests must originate from the configured frontend origin. The application handles this automatically. If trying mutations using Swagger UI, use a client that sends the required header (or the frontend).

Profile completion counts five sections equally. Partial profiles can be saved. Select Analyze saved skills on the profile page. Intermediate and advanced skills are listed as self-reported strengths. Missing skills come from the signed-in student's latest suggestion batch. Up to three beginner and missing skills are prioritized by frequency in those suggestions. The review is deterministic and does not contact an AI provider.

## Configuration and security

`backend/.env.example` defines:

- `DATABASE_URL`: SQLite local default; use `postgresql+psycopg://USER:PASSWORD@HOST/DB` for PostgreSQL.
- `FRONTEND_ORIGIN`: exact allowed browser origin, including scheme and port where required.
- `SESSION_HOURS`: default 8 hours, absolute expiry; 1–24 permitted.
- `COOKIE_SECURE`: false for local HTTP, **true for production HTTPS**.

Passwords are hashed using Argon2id. A cryptographically random session token lives in an HttpOnly, SameSite=Lax cookie; only its SHA-256 digest is stored in the database. Sessions are rotated on login and registration and revoked server-side on logout. No credentials or auth token are stored in localStorage. Owner-scoped queries use the authenticated identity, not a submitted user ID. CSRF protection combines exact-origin validation, a required custom request header, restricted CORS and SameSite cookies. Login and registration have a bounded, process-local IP throttle. The request guard rejects declared or streamed mutation bodies over 64 KiB, and Pydantic bounds individual fields.

Deploy behind HTTPS, serve the built frontend and proxy /api/v1 to FastAPI on the same public origin, set FRONTEND_ORIGIN to that public origin and COOKIE_SECURE=true. Run Alembic before starting the backend. Use a trusted reverse proxy, shared rate-limiting storage for multi-worker deployment, a reverse-proxy body size limit, and managed database credentials. Production PostgreSQL integration, secret rotation and operational security verification remain deployment gates. Local PostgreSQL integration passed on a disposable instance. SQLite is for local development only.

For local backups, stop the backend and copy projectpath.db to a secure location. To restore, stop the backend and copy a known-good backup over the database, then run Alembic upgrade head. For PostgreSQL use protected pg_dump/pg_restore backups with tested restoration and restricted access. User account deletion, password recovery and email verification are not implemented in Phase 1.

## Tests

Backend, from the backend folder:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic check
```

If pytest reports a Windows permission error creating temporary directories, use a fresh directory for each run from backend:

```powershell
New-Item -ItemType Directory -Force test-results | Out-Null
.\.venv\Scripts\python.exe -m pytest -q --basetemp="test-results/$([guid]::NewGuid())"
```

Frontend, from frontend:

```powershell
npm test
npm run build
```

Browser smoke test (optional; install Playwright into the backend venv), from the project root while both apps are running:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install playwright
.\backend\.venv\Scripts\python.exe -m playwright install chromium
.\backend\.venv\Scripts\python.exe tests\browser_smoke.py
```

The browser test requires MOCK_AI=true and sends the public query 'learning analytics' to GitHub and Crossref. It creates a uniquely named test account; use a disposable local database rather than production or a database containing real student records. Test with desktop and narrow mobile widths.

## Historical Phase 1 verification

- Initial Alembic migration applied to SQLite; schema comparison passed.
- Backend tests: 5 passed (registration, logout/revocation, password hashing, duplicate email, invalid credentials, session expiry, CSRF, profile persistence and isolation).
- Frontend tests: 3 passed (completion and accessible form labeling).
- Vite production build succeeded.
- Browser smoke test passed on desktop and 390px mobile (320px width overflow check also passed): registration, mismatch validation, password visibility, profile save/reload, profile completion, mobile navigation, logout, protected routes, login, account menu keyboard closing and mobile menu focus/keyboard dismissal.
- Visual review: dashboard, mobile profile and login. Core contrast pairs checked (Mahogany on white 8.85:1; muted Ink on white 6.63:1; Ink on Vanilla 13.2:1). WCAG 2.2 AA is the target, not a claim of a completed accessibility audit or HFI certification.


### Administration
Register the intended owner using the regular account form. Set ADMIN_EMAILS in backend/.env to that registered email, then restart FastAPI. Sign in normally and open /admin or Account settings > Open administration. Multiple admin emails may be comma separated. Empty ADMIN_EMAILS grants nobody access. The read-only page lists accounts and unexpired sessions with pagination. It does not track online presence.

### Free hosted deployment
See [deploy/HOSTING.md](deploy/HOSTING.md) for GitHub, Netlify, Render and Neon setup, key replacement and updates. No hosting account or live deployment is created by these files.
