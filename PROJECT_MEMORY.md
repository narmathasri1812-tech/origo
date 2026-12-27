# ProjectPath AI

Read AGENTS.md and this file before every task. AGENTS.md v2.0 governs requirements. Update this record after each task with changes, test outcomes, outstanding issues and next steps. Keep secrets and student data out of this file.

**Priorities 1 and 2 now run locally with real Qwen generation and MiniLM embeddings. Production release remains pending. The latest entry supersedes earlier status notes.**

## Purpose and requirements

Help undergraduate and postgraduate students choose feasible academic projects, investigate related work, identify evidence-supported improvements, and plan, develop and document their work. Support SDG 4 (Quality Education) and SDG 8 (Decent Work and Economic Growth). Avoid guarantees of novelty, learning outcomes or employment. Exclude arbitrary code execution, GitHub writes, plagiarism certification, patent assessment and foundation model training.

## Phase 1 baseline

- FR-01 supports registration, unique email, login, session restoration, protected routes and logout. Argon2id hashes passwords. An HttpOnly SameSite=Lax cookie carries a random token. Only its digest is stored. Sessions expire after eight hours by default. Mutations require X-ProjectPath-Request set to 1 and check the supplied Origin. Login and registration use process-local throttling.
- FR-02 supports partial and complete profile saves, editing and owner-scoped retrieval. Five equally weighted sections cover academic details, skills and proficiency, interests and domains, career and SDGs, and preferences (difficulty, weekly hours, deadline, budget and team size). Dashboard completion measures filled sections. Strengths, skill gaps and learning priorities remain pending.
- Responsive authenticated layout, dashboard, profile, account details and sign-out are available. No project or AI screens have been built.

## Architecture and local operation

- React 19, JavaScript, React Router, Lucide, CSS and Vite 6. See frontend/src/App.jsx, layouts, pages, features, hooks and services/api.js. The client includes cookies, handles expiry and times out after 15 seconds.
- Vite forwards /api/v1 to FastAPI via Uvicorn. See backend/app/main.py, routers, schemas (Pydantic), core, services, models and db. Public GET /health checks database connectivity. POST /auth/register, /auth/login and /auth/logout manage sessions. GET /auth/me and GET or PUT /profile use the authenticated identity.
- SQLAlchemy and Alembic revision 192fb4ca8e7f manage users, sessions and student profiles. SQLite is local only. PostgreSQL with psycopg is the deployment target.
- See README.md for setup, test and backup commands. Keep local .env files private. Backend defaults use DATABASE_URL=sqlite:///./projectpath.db, FRONTEND_ORIGIN=http://localhost:5173, SESSION_HOURS=8 and COOKIE_SECURE=false for local HTTP. Frontend uses VITE_API_BASE_URL=/api/v1 and VITE_PROXY_TARGET=http://127.0.0.1:8000. No provider keys needed.
- From backend in PowerShell run `.\.venv\Scripts\python.exe -m alembic upgrade head` then `.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000`. From frontend run `npm.cmd run dev`. Open http://localhost:5173.

## Design system

Use frontend/src/styles/tokens.css and globals.css. White-led academic workspace with restrained neutral surfaces, readable type, consistent line icons, visible focus, keyboard navigation, mobile menus, reduced motion and clear feedback. Target WCAG 2.2 AA and HFI-informed usability. Avoid ornamental dashboards and unverified claims.

| Token or role | Hex |
| --- | --- |
| Mahogany primary and focus | #584738 |
| Tobacco secondary | #B59E7D |
| Sand tertiary | #CEC1A8 |
| Vanilla surface tint | #F1EADA |
| Mountain decorative neutral | #AAA396 |
| White background and surface | #FFFFFF |
| Ink text | #25221F |
| Muted text | #655B51 |
| Border | #E7E2DA |
| Success | #246446 |
| Warning | #805800 |
| Error | #A52A2A |

Use dark text on light accents and pair status colors with labels. Inter with system fallback, 6/10 px radii and 4/8/12/16/24/32/48 px spacing.

## Original phase plan

1. Resolve the remaining FR-02 analysis scope before counting the full requirement complete. Wait for explicit Phase 2 approval.
2. Phase 2 covers FR-03–04, profile-based recommendations, project CRUD, GitHub and scholarly retrieval with provenance, deduplication, partial results and clearly labeled mock mode.
3. Phase 3 covers FR-05–07, versioned embeddings, cosine similarity, evidence-linked innovation assessment and saved refined revisions. Preserve uncertainty and flag outdated reports.
4. Phase 4 covers FR-08–09 and task progress, including MVP scope, stack, milestones, dependency validation, editable tasks and replanning.
5. Phase 5 covers FR-10–12, scoped chat, debugging guidance, editable documents, Markdown and PDF export, blockers and next actions.
6. Phase 6 requires full journey, security, accessibility, responsive and live PostgreSQL checks before delivery.

Build vertical slices with migrations, ownership checks and tests. Keep provider calls server-side, minimize personal data, validate structured responses and evidence IDs, separate deterministic scoring from generation and follow AGENTS.md section 5 for rubrics. Never invent evidence.

## 2026-12-26 verification and handoff

Inspected the existing Phase 1 folder, read the specification and README, added the memory workflow to AGENTS.md, and documented Windows setup workarounds in README.md. Created local .env files from examples. No application code changes or Phase 2 work. This folder had no .git directory.

- Installed official per-user Python 3.12.10 via WinGet and backend requirements plus Playwright in backend/.venv. pip check passed. Node 26.13.1 and npm 11.20.0 installed 153 packages using npm ci.
- SQLite upgrade and alembic check passed. Both direct and proxied GET /api/v1/health returned ok with database connected after switching back to projectpath.db. Both development servers were running at handoff. Recheck after restarting Windows or ending terminal sessions.
- pytest passed 5/5 using a fresh test-results subdirectory. Coverage includes authentication, hashing, duplicate and invalid credentials, logout, CSRF, expiry, profile validation, persistence and ownership. One Starlette TestClient warning references a deprecated AnyIO alias.
- Vitest passed 3/3 for completion and field labeling. Vite 6.4.6 production build passed.
- tests/browser_smoke.py passed with installed Chrome via CHROMIUM_EXECUTABLE and a separate migrated smoke database. Verified desktop registration, validation, password visibility, profile save/reload and completion, mobile navigation and keyboard focus, sign-out, protected redirects and login. Widths included 1440, 390 and 320 px. Account settings was inspected in code but has no separate browser flow.

### Known limitations and next steps

Windows blocked the uv-created interpreter. Use backend/.venv only. Inactive .venv-bootstrap and .venv312 directories and smoke databases are ignored local artifacts. Default pytest temp access failed here, so use the README fallback. Restricted sandbox networking blocked Vite proxying and Python loopback operations. Running with local network access resolved this. No unresolved application failure was observed in the tested flows.

Live PostgreSQL, production HTTPS and shared throttling, full accessibility review, recovery, email verification and account deletion remain unverified or unimplemented. Before deployment test PostgreSQL migrations and backups, enforce secure cookies, limit request bodies upstream and review dependency warnings. Keep Phase 2 on hold.

### 2026-12-26 public browsing and sign-in

The owner confirmed that / should open directly with no login or guest prompt. Browse.jsx now shows three editorial sample summaries. View project details and Recommended projects open a native dialog reusing AuthPage for sign-in or registration. Escape and Close return to browsing. Authentication resumes the selection. Full sample briefs require an authenticated GET /api/v1/examples/{slug}. Dashboard, profile and settings retain their existing route protection.

Recommended projects shows an availability notice and profile link after authentication. Live listings, project CRUD and personalized recommendations await explicit Phase 2 approval. The earlier statement about no project screens predates this change.

Verification passed with 6 backend tests (one existing deprecation warning), 3 frontend tests, production build and the extended Chrome smoke test on disposable SQLite. New checks cover public entry, both prompts, switching to registration, Escape, signing in to the selected brief, authenticated recommendation status and API access before and after logout. Restored the normal local server.

## 2026-12-26 Phase 2 discovery and storage

The owner explicitly approved starting Phase 2. The public homepage remains accessible. Recommended projects now opens /discover after authentication. Discover, My projects, recent dashboard links and /projects/:id use the protected workspace. Students can generate, filter and save ideas, edit briefs with revision checks, confirm deletion and search from a saved project. The latest persisted research shows retrieval time, source status, links, page controls, filters, refresh and outdated revision warnings.

Applied Alembic 8dd114f07911 to backend/projectpath.db. Verified unchanged counts for users, sessions and student_profiles. The six new tables are recommendations, ai_runs, projects, project_revisions, research_searches and research_results. Ownership follows the signed-in account and revision chain. Credentials stay server-side. SQLite is local and unencrypted at the file level. See README for backup, PostgreSQL deployment, scoring and environment guidance.

MOCK_AI defaults to true. Four local education templates use the student's topic and provisional weighted ranking. Live Gemini uses validated JSON, a bounded retry and timeouts. No live key was configured or tested. Mock ideas cover SDG 4 only. Student budget and SDG preferences require manual review. No claims of validated recommendation quality. Standalone FR-02 skill analysis is still outstanding.

GitHub and Crossref are live even in mock recommendation mode. A first search timed out. Limiting Crossref fields and adjusting timeouts yielded five GitHub and five Crossref records for learning analytics. Research caching is scoped to a revision, query and page for 15 minutes. Only the latest persisted search is restored on reload. External availability and relevance may vary.

Verification passed with 10 backend tests (one existing Starlette warning), 5 frontend tests, production build, SQLite migration and schema check. Chrome smoke passed on disposable SQLite with both provider statuses live, including filtering, save, search, reload, edit, stale research warning and deletion. Local servers restarted with the normal database.

Next steps include testing live Gemini when credentials are available, broadening mock examples if needed, reviewing rubric quality and validating PostgreSQL before deployment. Phase 3 similarity and innovation work has not started.

## 2026-12-26 Phase 3 analysis and refinement

The owner requested the next phase. Implemented FR-05 through FR-07 in the authenticated project workspace. Start with a saved project and a nonempty research page, then Compare evidence, Assess innovation, Generate alternatives and Save as revision. The selected feature, plan, limitations and sources persist. A new revision or search marks old evidence or reports outdated. The UI displays the active chain only.

Backend changes include services/similarity.py, services/innovation.py, routers/analysis.py and a shared structured generation function in services/ideas.py. Migration 99c0d96efce5 adds analyses linked through searches to revisions with parent IDs for report lineage. All nine existing application table counts were preserved. The research cache reuses only an identical latest complete search within 15 minutes to avoid analyzing another page after reload. Frontend changes include pages/Analysis.jsx and Workspace.jsx.

Current settings use local TF-IDF cosine, live GitHub and Crossref research, and labeled mock assessment and refinement. Local comparison measures lexical overlap. Remote Gemini batch embeddings require MOCK_AI=false, LLM_API_KEY and EMBEDDING_MODEL. Live guidance also requires LLM_MODEL. No live Gemini credentials were tested. See README for external data flows, scoring and limitations. Scores are provisional and insufficient evidence leaves the innovation index empty. Mock mode offers two alternatives at a time from a finite set. Full semantic calibration, live Gemini, PostgreSQL and standalone profile skill analysis remain pending.

Verification passed with 15 backend tests (one Starlette deprecation warning), 7 frontend tests, production build, disposable Alembic upgrade/rollback/re-upgrade, normal database schema check and proxied health. Chrome smoke passed through authentication, discovery, live GitHub and Crossref retrieval, comparison, assessment, generating and reloading alternatives, adopting revision 2, stale report notice and project deletion. Both apps were running with normal local SQLite at handoff. Phase 4 planning, roadmaps and tasks have not started.

## 2026-12-26 Phases 4 and 5

The owner requested the next two phases. Added project navigation for Plan, Roadmap, Assistant and Documents alongside Overview & research. Phases 4 and 5 cover FR-08 through FR-12. See frontend/src/pages/Planning.jsx, Assistance.jsx, Workspace.jsx and Dashboard.jsx, plus backend/app/models/workspace.py, the planning and assistance routers and their services.

- Phase 4 adds stored plans, estimated effort, stack rationale, MVP and enhancements, editable milestone tasks, prerequisite validation, due dates, blockers, notes, progress and upcoming dashboard actions. Replanning retains task edits and completed work, recalculates unfinished dates and adds tasks with new titles from changed plans. Review retained scope manually.
- Phase 5 adds persistent project-specific questions and replies, non-executing debugging help, versioned Markdown drafts, real Markdown and PDF downloads and references from the current revision's latest research page. ReportLab 4.5.1 is pinned. Use Markdown for characters unsupported by the PDF font.
- SQLite migration 2365a9946d2d added plans, roadmaps, tasks, chat_messages and documents. Verified unchanged row counts in all ten existing application tables. Project deletion cascades to workspace records. README documents upgrade commands, external processing and limitations.
- Final checks passed with 17 backend tests (one existing Starlette warning), 9 frontend tests, Vite production build, dependency consistency, Alembic schema check, disposable rollback/re-upgrade and proxied health. First smoke run timed out locating the status dropdown. After selecting it by accessible role, isolated Chrome smoke passed through Phases 1–5 with both research sources live, task editing, replanning, persisted code guidance, version history and actual downloads of both formats. Normal servers were running at handoff.
- Live Gemini and remote embedding models remain unverified. Mock guidance is limited to templates and a few common coding examples. Standalone profile skill analysis remains pending. Phase 6 still needs production PostgreSQL testing, accessibility and security review, deployment and final journey verification.

## 2026-12-26 Recommendation readability

The owner prefers lighter text, clear content groups and minimal thin line icons. Updated the Discover screen from the supplied screenshot. frontend/src/components/IdeaCard.jsx and styles/ideas.css separate summary, metadata, score, features, matching skills and learning priorities. View details expands the weighted score breakdown and labeled evaluation notes. Save and time overrun warnings remain visible. No scoring, persistence or backend changes.

All 9 frontend tests and the production build passed. Chrome with sample responses checked expanding and collapsing, save controls and horizontal overflow at 1440, 900, 390 and 320 px. Reviewed desktop and mobile screenshots. This pass was scoped to recommendations.

## 2026-12-26 Phase 6 quality and delivery

- Added authenticated POST /profile/analyze and Analyze saved skills to finish the outstanding profile review. This is a deterministic comparison against the latest owner-scoped suggestions and self-reported levels. It uses no external provider.
- API middleware now counts streamed mutation bytes, enforces 64 KiB, adds request IDs and no-store headers on early rejections, and returns generic unexpected errors. Added secure-cookie, request-size, ownership and production configuration tests.
- Fixed UTC conversion for timezone-aware PostgreSQL reads. The previous conversion shifted timestamps by 5 hours 30 minutes on the local server. SQLite still uses naive UTC. Fixed the account button's accessible name and reduced-motion mobile menu focus.
- Added tests/postgres_check.py, PostgreSQL transaction fixtures, browser axe and keyboard checks, backend/app/production.py, deploy/Caddyfile and README instructions. PostgreSQL runs only in a temporary test cluster. The main app still uses backend/projectpath.db. Normal servers were running at handoff with a healthy proxied API.
- Final results were 22/22 backend tests on SQLite and 22/22 on PostgreSQL 17.12, 9/9 frontend tests, Vite build, pip check, Alembic upgrade/schema check/rollback/re-upgrade and Caddy configuration validation. PostgreSQL Chrome workflow passed with live sources, mock generation, saved revisions, replanning, chat and downloads. axe-core 4.14.1 reported no selected rule violations in 11 screen states. This is not an accessibility certification or security audit.
- Remaining release checks include live Gemini and embeddings with owner-supplied credentials, representative scoring calibration, production HTTPS, backup restoration, operational controls and manual accessibility review. No public deployment occurred. The existing Starlette TestClient deprecation warning remains.

## 2026-12-27 Free local generation and semantic retrieval

The owner requested real generation followed by semantic comparison without a paid subscription. ChatGPT Plus does not include API billing. Configured the ignored backend/.env for MOCK_AI=false, LLM_PROVIDER=ollama, LLM_MODEL=projectpath-qwen:0.6b, OLLAMA_PORT=11437, LOCAL_TIMEOUT=120 and EMBEDDING_MODEL=all-minilm:22m. No hosted keys required. Previous mock history remains labeled. The Gemini option is retained and unverified.

Windows blocked the standalone llama.cpp executable. Used the verified Ollama Windows 0.40.26 CPU runtime and verified Qwen3 0.6B Q4_K_M weights instead. Ollama runs on 127.0.0.1:11437 with cloud disabled and one loaded model. Qwen digest prefix 56e9cca907e5, MiniLM 1b226e2802db. The ignored .local-ai folder includes downloads, model storage and binaries. After a reboot use scripts/start-local-ai.ps1 before the regular backend and frontend commands. scripts/import-local-models.ps1 is for new installations. See README. Do not overwrite the existing .env with example settings.

The new backend/app/services/provider.py validates local JSON, limits inference and prevents silent fallback. Core recommendation, evidence assessment, alternative generation, plans, tasks, guidance, debugging and documentation share it. A live debugging test initially returned unchanged code. Repeated patches are now rejected and the corrected test produced a conditional zero guard. Generated code was never executed. The small CPU model can be slow and can make incorrect claims or optimistic estimates. Review results manually.

Local similarity uses the same 384-dimensional MiniLM model for all texts, averaging 96-word windows. Ten paraphrase fixtures ranked first 10/10 with MiniLM versus 0/10 strict first with TF-IDF. Five matches were below the provisional 0.60 cutoff. This small, deliberately paraphrased set is not a general benchmark. Keep provisional bands and review evidence.

Verification passed with 31 backend tests including both opt-in live suites, 9 frontend tests, production build, Alembic check and proxied health. Chrome completed an isolated local AI journey through live GitHub and Crossref research, semantic comparison, innovation, refinement, plan, roadmap, chat and PDF. Both PowerShell scripts passed syntax checks. The running local services were started with equivalent commands. One existing Starlette warning remains. No public deployment or hosted model calls.

### Local startup check
Frontend, FastAPI and Ollama were already running. Verified the page title, direct and proxied database health and both installed models. No restart required.

## 2026-12-27 - Documents workspace redesign
- Added thin Lucide icons to project navigation and a preview-first Documents panel with keyboard section navigation, mobile section selector, Markdown editing, version history and grouped downloads. Preview supports generated headings, paragraphs and bullet lists. Other Markdown and HTML remain plain text.
- Updated browser smoke steps for explicit Edit mode. All 10 frontend tests and the production build passed. Chrome with synthetic API fixtures verified section navigation, edit/preview/discard and no horizontal overflow at 1440, 390 and 320 px. Selected axe WCAG checks found no violations on these previews. This is not formal certification.
- Next, rerun the full live generation, save, reload and export journey. No backend or storage changes.

## 2026-12-27 - Project tool visibility
Added Plan, Roadmap and Documents shortcuts to My projects and dashboard recent projects. Explained the current plan prerequisite. Direct and proxied health and Ollama version responded. All 10 frontend tests and build passed. Chrome with simulated API responses verified all three generation controls at 1280 and 320 px and the missing-plan link. Live generation in a student account remains unverified this turn.

## 2026-12-27 - Floating assistant
Signed-in AppLayout now offers a floating assistant with a project selector, existing saved project chat and a full debugging link. Explicit commands and shortcuts propose plan, roadmap or document generation through existing authenticated endpoints. Confirmation required. Model output cannot dispatch actions. Open the result link to reload a generated panel. Navigation resets the floating panel. Chat requires a saved project.
12 frontend tests and production build passed. Chrome checks with simulated responses at 1280 and 320 covered chat, cancellation, confirmation, switching project and Escape. Next verify the new chat interface with live local inference and check concurrent changes from the full workspace. No database or model changes.

## 2026-12-27 - origo branding
Primary display name is lowercase origo with Project Path AI underneath and a freestanding black mark to the left. Updated shared Brand, favicon, page title and account copy. Mascot.jsx provides waving, front and thinking SVG poses for browsing, discovery and assistant surfaces, including the floating launcher. Both SVGs were redrawn from chat references because original files were unavailable locally. Keep internal API names unchanged.
12 frontend tests and production build passed. Chrome checked browse, login, workspace and floating chat with synthetic responses at 1280 and 320 px without horizontal overflow. Review mascot likeness against original artwork before final delivery.

## 2026-12-27 - Brand and assistant refinements
Unboxed mark now uses Mahogany, Tobacco and Sand. Subtitle reduced to .75rem. Removed the Recommended projects heading mascot. Launcher waves on hover or focus, responds to presses and chat opens with a nod. Motion respects reduced-motion preferences. All 12 frontend tests and build passed. Chrome with fixtures checked recommendations, hover wave, reduced motion and chat opening. Touch feedback still needs physical-device review.

## 2026-12-27 - CTA gradients
Primary CTA buttons now share subtle Mahogany gradient tokens with darker hover and pressed shades. Secondary outline actions retain their visual hierarchy. Frontend production build passed. No behavior changes.


## 2026-12-27 - Administration
Added protected GET /admin/access and /admin/users endpoints and frontend /admin with users, registration date and unexpired sessions. Uses server-side ADMIN_EMAILS configuration and existing authentication. Settings links to administration for admins. No default admin credentials or automatic first-user promotion. Frontend build passed. Admin email requested from owner and remains pending.
Admin authorization test passed outside sandbox, covering anonymous 401, ordinary-user 403, authorized listing and exclusion of secret hashes. Restricted test runs stalled. Existing Starlette deprecation warning remains.

Administrator email configured in ignored backend/.env using the owner-designated existing account. Restarted local FastAPI to load settings. Account existence verified without exposing credentials.


## 2026-12-27 - Gemini enabled
Configured server-only key in ignored backend/.env. Never copy its value into documentation, logs or frontend. Gemini model listing succeeded. gemini-2.5-flash-lite generation returned 404 despite listing; gemini-flash-lite-latest passed a live structured generation check. Backend restarted with Gemini generation and mock disabled. Local embeddings remain configured separately. Full workflow with Gemini still needs regression checks. Owner advised to rotate the key shared in chat.

## 2026-12-27 - Hosted deployment preparation
Initialized local Git main and intended origin narmathasri1812-tech/origo. Added netlify.toml, proxy route build script and Free Render blueprint with external Neon secrets. Added deploy/HOSTING.md with account setup, key replacement, updates and hosted acceptance checks. No accounts connected, remote repository created, commits pushed or deployment performed. Local SQLite data stays local. Credentials excluded and scan found no configured secrets among 113 publishable files. Production build and route generation passed. Backend tests 30 passed, 2 opt-in skipped. Live Gemini embedding-001 test passed and local EMBEDDING_MODEL updated to fix the previous local-model setting after switching providers. Running backend needs restart for embedding change. Hosted proxy, PostgreSQL and full Gemini workflow remain unverified.
Owner created GitHub origo repository and Netlify account. Initial local commit created with noreply author address. Staged secret scan clean. Push blocked pending GitHub authentication. No hosted deployment verified.
GitHub recheck still cannot push because Git has no authenticated credential. No GitHub or Netlify connector tools became available. Remote is reachable but upload remains blocked.
GitHub authentication now works. Verified remote main at b55d952 and successful push with upstream tracking. Repository contains the initial application and hosting configuration. Netlify, Render and Neon have not been provisioned or verified.
Local startup check: backend already listening on 8000 and returned database connected. Started Vite hidden on 5173. Owner reports Netlify connected, but no Netlify tools are available in this session to inspect its deployment.
Owner shared Netlify project origooai with deployment in progress. Authenticated dashboard is inaccessible here. Build requires BACKEND_ORIGIN pointing to the real Render backend. Render and Neon provisioning remain unconfirmed.

## Netlify missing backend fix
Owner supplied failed log. React built successfully but route script required BACKEND_ORIGIN. Build now supports public preview with explicit unavailable account and AI message until origin is configured. Local Vite API behavior unchanged. 12 frontend tests and NETLIFY=true preview build passed. Audit reports five development/test dependency advisories, still unresolved. Hosted full workflow still requires Render and Neon.
Live origooai.netlify.app check returned Netlify 401 edge-access login redirect on homepage and API. Public access is protected by Netlify; application and backend cannot be verified anonymously until visitor access is adjusted.
Hosted connectivity recheck still returns the static backend-setup message for health and auth/me. Netlify production has not switched to a backend proxy. Need the actual Render URL and BACKEND_ORIGIN in Netlify followed by a new build.
Verified Render origo-api-m4v1.onrender.com health and database connected. Netlify still serving public preview bundle. Added verified public backend origin to netlify.toml to enable API proxy and login on the next build. No credentials added.
Added signed-in Discover catalogue with 100 distinct sample idea titles across 10 domains, shared starter briefs, search, domain filter, pagination and existing authenticated save-to-workspace flow. AI recommendations retained below. Samples explicitly labeled. 13 frontend tests and production build passed. Full hosted save workflow not yet tested.
Catalogue layout updated to responsive card grid with brief disclosures and full-width save controls. Floating launcher raised to 72px above viewport bottom, chat panel also clears badge. 13 frontend tests and build passed. Chrome with fixtures verified multiple desktop columns, mobile single column, no horizontal overflow and launcher clearance at 1440 and 390px.
Refined catalogue cards using Vanilla domain headers, Tobacco accents, Sand borders and Mahogany titles and gradient save buttons. Added distinct thin domain icons, idea numbers, separated metadata and action areas. 13 frontend tests and build passed. Chrome desktop/mobile grid and assistant clearance checks passed at 1440 and 390px.
UI refinements: Discover now uses adjacent module controls with Recommended default and separate Catalogue view. Recent projects moved to dashboard top and profile panel last. Self-hosted variable DM Sans installed. Wordmark gradient added. Removed model names from user-facing generation metadata and replaced provider name with AI service in processing notices. Saved projects aligned in responsive rows; skill rows have increased spacing. Launcher and dialog header draggable with pointer and arrow-key support, clamped on resize with badge clearance. Chrome at 1440 and 390px passed switching, grid and dragging without accidental opening. Fixed sidebar overlap discovered during browser test. 13 frontend tests and production build passed. Existing five development dependency audit advisories remain.
