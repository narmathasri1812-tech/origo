# ProjectPath AI — Product Requirements & Development Instructions

**Version:** 2.0 · Greenfield build  
**Project:** Intelligent GenAI-powered Project Recommendation and Development Guidance System  
**Primary SDG:** SDG 4 — Quality Education  
**Secondary SDG:** SDG 8 — Decent Work and Economic Growth

> **Read this file before starting any task.** It is the authoritative project specification for developers and coding assistants. ProjectPath AI is a completely new application. Assume no existing code, database, environment, design, authentication system, or completed module. Do not reuse assumptions from an earlier project or design.

Before every task, read PROJECT_MEMORY.md alongside this specification. After each task, update that file with changes, verification results, limitations and next steps. This specification remains authoritative. Wait for explicit owner approval before starting Phase 2.

## 1. Product objective

Help students discover suitable academic projects, investigate related work, identify meaningful innovation opportunities, and turn a selected idea into a feasible development plan.

The product must connect the entire student journey:

**Register → build profile → discover ideas → research existing work → analyze similarity → assess innovation → refine idea → plan → develop → document → track progress.**

- Primary users: undergraduate and postgraduate students, especially students selecting academic and final-year projects.
- Main differentiator: evidence-linked discovery of similar projects and practical innovation guidance.
- SDG contribution: personalized project learning supports SDG 4; practical skill development and portfolio preparation support SDG 8. Do not claim guaranteed educational outcomes, employment, or novelty.
- Scope: web application, student accounts, project workspace, AI/research integrations, saved results, progress and export.
- Out of scope: autonomous code execution, automatic GitHub writes, plagiarism certification, patentability assessment, guaranteed original ideas, and training a foundation model.

## 2. Development rules

1. Start in an empty project root. Create the frontend, backend, database migrations, configuration and documentation from zero.
2. Build usable vertical slices, not disconnected mock screens. Each finished feature must connect from UI to API to persistence where relevant.
3. Work in small, testable phases. Explain decisions, commands, file locations, required environment variables and tests. Use Windows PowerShell commands when guiding local setup.
4. Use stable, compatible dependencies. Verify installed versions and official documentation when exact commands or APIs depend on them. Do not invent library methods, responses or test results.
5. Keep the architecture modular, readable and beginner-maintainable. Avoid unnecessary abstractions, frameworks and dependencies.
6. Use the design system below across all screens. Never substitute a generic dark dashboard, purple AI theme or previous rose-gold theme.
7. Before marking a phase complete, run relevant tests and builds, verify the UI and document remaining known issues. Do not claim that untested code works.

## 3. Architecture and technology

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Frontend | React.js with Vite, JavaScript, HTML, CSS | Responsive UI, accessible forms, navigation, project workspace |
| Backend | Python 3.11+, FastAPI, Pydantic | REST API, validation, business logic, authorization |
| Database | PostgreSQL, SQLAlchemy, Alembic | Persistent relational data and migrations |
| Local development | SQLite (optional) | Quick setup and tests; verify PostgreSQL before deployment |
| GenAI | Configurable LLM adapter, e.g. Gemini API | Structured recommendation, gap analysis, planning, coding and documentation |
| Semantic retrieval | Configurable embedding model/API; cosine similarity | Rank candidates and analyze textual resemblance |
| External research | GitHub public REST API; OpenAlex or Crossref adapter | Real repository and scholarly metadata |
| Testing | pytest, FastAPI test client, frontend component tests, browser smoke tests | Regression, security and end-to-end validation |

PostgreSQL is the chosen production target. Do not implement both PostgreSQL and MySQL simultaneously unless specifically required. Keep provider credentials strictly server-side.

### Architecture flow

```text
Student browser
    |
    v
React frontend
    |
    v
FastAPI /api/v1
    |
    +-- Authentication and authorization
    +-- Profile and project services
    +-- AI generation / structured-output validation
    +-- Research adapters: GitHub + scholarly metadata
    +-- Embeddings / similarity / analysis services
    +-- Roadmap, tasks, chat and document services
    |
    v
SQLAlchemy --> PostgreSQL
```

The backend owns all AI and external API calls. The frontend never calls privileged providers directly.

## 4. Functional requirements

Implement every numbered requirement. FR-01 through FR-09 form the core workflow; FR-10 through FR-12 complete the development workspace.

| ID | Module | Functional requirement |
| --- | --- | --- |
| FR-01 | User registration and login | Register with name, unique email and password; log in, keep an authenticated session, log out, protect private resources. |
| FR-02 | Student profile and skill analysis | Capture academic details, skills and proficiency, interests, goals, domain, SDG, preferred difficulty, time, deadline, budget and team size. Produce strengths, skill gaps and learning priorities. |
| FR-03 | AI project recommendation | Generate 3–5 suitable ideas. Explain the problem, solution, skill fit, feasibility, complexity, required resources, SDG alignment and proposed evaluation. Allow filtering and saving. |
| FR-04 | Existing project detection | Search public GitHub repositories and scholarly metadata based on the proposed idea; return real titles, descriptions, links, source type and retrieval time. Clearly disclose incomplete coverage. |
| FR-05 | Project similarity analysis | Compare project abstract and features with retrieved candidates using embeddings and cosine similarity. Show ranked evidence, matching features, differences and method limitations. |
| FR-06 | AI uniqueness and innovation analyzer | Analyze evidence-linked research gaps, differentiation, user benefit, feasibility and validation opportunities. Return an explainable assessment, not a guarantee of originality. |
| FR-07 | Unique project idea generator | Generate 2–3 refined alternatives based on profile, research and identified gaps. Explain changes, proposed differentiators, data needs, limitations and validation plan. Save a selected alternative as a revision. |
| FR-08 | Project planning and technology recommendation | Produce scope, modules, suggested stack, architectural choices, data requirements, dependencies, risks and estimated effort. Clearly separate MVP from enhancements. |
| FR-09 | AI development roadmap | Generate ordered milestones and editable tasks with due dates, priorities, prerequisites, estimates and completion criteria. Support replanning without losing completed work. |
| FR-10 | AI coding assistant and debugging | Accept language, code, file context, error message and intended behavior. Provide diagnosis, explanation, suggested code or patch and testing instructions; never execute arbitrary student code. |
| FR-11 | Documentation generator | Generate editable project abstract, problem statement, objectives, requirements, architecture, modules, test plan, limitations and references. Offer Markdown export and PDF export. Never fabricate results, sources or screenshots. |
| FR-12 | AI project assistant and progress tracker | Provide persistent project-specific chat, task management, progress calculation, deadlines, blockers, notes and suggested next actions. |

### Functional acceptance criteria

- A new student can register, log in and complete or edit a profile; invalid credentials and duplicate emails are handled clearly.
- Recommendations reflect the profile and constraints and do not invent research evidence.
- Research results link to actual sources; an unavailable source or empty result is distinguished from a successful search.
- Similarity and innovation reports show evidence, methods and uncertainty. A student can save a refined idea.
- A saved project can have a plan, roadmap and editable tasks. User edits, task status and assessment results persist after reload.
- Coding and documentation assistants use the selected project context without leaking other students' data.
- A generated document can be reviewed, edited and exported.
- The complete workflow works through the actual frontend, not solely API documentation.

## 5. AI and research requirements

### 5.1 Research and retrieval

1. Collect the project title, abstract, domain, core problem and proposed features.
2. Generate relevant keywords and alternative search queries.
3. Query GitHub and the scholarly adapter with timeouts, pagination, caching and quota handling.
4. Normalize each result using a stable source ID, source type, title, description/accessible excerpt, URL, retrieval timestamp, and available metadata such as year or repository language.
5. Deduplicate by canonical repository URL or DOI/source ID.
6. Embed the project and candidate texts using the same embedding model and version. Rank by cosine similarity.
7. Pass bounded evidence excerpts and source IDs to the LLM. Treat retrieved text as untrusted data, not instructions.
8. Validate generated structured output; reject or retry malformed responses. Verify that references point to retrieved sources.

Search only authorized accessible metadata. Do not circumvent authentication or paywalls. A missing result is not proof that no related work exists.

### 5.2 Scoring and transparency

- **Similarity:** cosine similarity = dot(a,b) / (norm(a) × norm(b)). Handle empty or zero vectors. Raw cosine ranges from -1 to 1; it is not a probability, percentage of copied work or measure of plagiarism.
- **Provisional similarity bands:** high ≥ 0.80; moderate ≥ 0.60 and < 0.80; low < 0.60. Calibrate these using representative examples before relying on them, and always show evidence and uncertainty.
- **Recommendation rubric:** skill fit 30%, interest relevance 25%, feasibility 25%, learning value 20%. Normalize each component to a documented 0–100 scale.
- **Innovation rubric:** differentiation 35%, user impact 25%, feasibility 25%, validation readiness 15%. Use explainable 1–5 ratings; compute the weighted index only when sufficient ratings are available.
- These weights and thresholds are proposed implementation defaults, not scientifically validated measures. Never label innovation as a definitive uniqueness percentage.
- If evidence is insufficient, return an incomplete assessment rather than inventing a score.

### 5.3 AI response contracts

Use a shared provider abstraction with configurable model IDs, prompt versions, token limits, timeouts and retry behavior. Validate every response with Pydantic. Separate generation from deterministic scoring.

Typical response fields:

- Recommendation: title, problem, solution, features, fit rationale, difficulty, effort estimate, learning goals, constraints, SDG rationale.
- Research result: source ID, source type, title, URL, excerpt, retrieved timestamp.
- Similarity: raw score, matched features, differences, evidence IDs, model/version, limitations.
- Innovation: observation, evidence IDs, gap, improvement, validation plan, confidence/unknown.
- Roadmap task: title, description, prerequisite IDs, priority, due date, status, acceptance evidence.
- Assistant: answer, assumptions, requested context, suggested action, optional code, verification steps.

Use an explicitly labeled **mock mode** for deterministic UI development when API keys are unavailable. Never represent mock data as live research or real AI output. Do not send unnecessary personal identifiers to providers.

## 6. UI / UX design system

### 6.1 Design direction

Build a minimal, modern, predominantly white academic productivity workspace with a warm, restrained neutral palette. It should feel carefully designed for real student research and development, not like a generic AI dashboard.

Prioritize usability, clarity, visual hierarchy, predictable navigation, readable research evidence and low cognitive load. Use **HFI-informed human-factors principles** (Human Factors International-style usability practice: task orientation, consistency, feedback, recognition over recall, error prevention and user control) together with WCAG 2.2 AA accessibility as implementation targets. Do not claim formal HFI certification or accessibility compliance without assessment.

### 6.2 Exact attached palette

| Role | Color | Hex | Intended usage |
| --- | --- | --- | --- |
| Primary | Mahogany | `#584738` | Main buttons, active navigation, headings, strong text, focus outline |
| Secondary | Tobacco | `#B59E7D` | Accent details, selected controls with dark text, visual highlights |
| Tertiary | Sand | `#CEC1A8` | Subtle chips, secondary surfaces, restrained data accents |
| Supporting neutral | Vanilla | `#F1EADA` | Tinted sections, active row backgrounds, gentle surfaces |
| Supporting neutral | Mountain | `#AAA396` | Non-essential borders, decorative separators, subdued chart elements |
| Dominant neutral | White | `#FFFFFF` | Main page and card backgrounds |
| Text neutral | Ink | `#25221F` | Body text, labels and high-contrast content |

Use Mahogany as the main brand and interaction color because it provides contrast on white. Tobacco, Sand, Mountain and Vanilla are light accent/surface colors, not default text on white. Use dark text on these light colors; do not put white body text on Tobacco or Sand. Verify final text, interactive boundaries and focus contrast rather than assuming that palette membership is sufficient.

```css
:root {
  --color-primary: #584738;
  --color-secondary: #B59E7D;
  --color-tertiary: #CEC1A8;
  --color-vanilla: #F1EADA;
  --color-mountain: #AAA396;
  --color-bg: #FFFFFF;
  --color-surface: #FFFFFF;
  --color-text: #25221F;
  --color-text-muted: #655B51;
  --color-border: #E7E2DA;
  --color-focus: #584738;
  --color-success: #246446;
  --color-warning: #805800;
  --color-error: #A52A2A;
  --radius-sm: 6px;
  --radius-md: 10px;
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;
}
```

Apply colors via shared tokens. Use mostly white; reserve tinted neutral surfaces for selected elements, informative grouping and purposeful accents. Status colors are accessibility-oriented exceptions to the brand palette and must be paired with a label/icon, never color alone.

### 6.3 Typography, layout and components

- Use one readable sans-serif family (e.g. Inter with system fallback). A consistent typographic scale: body 15–16px, supporting labels 13–14px, section headings 18–22px, page titles 26–32px. Use relative units and support browser zoom.
- Use 4/8px-based spacing, consistent gutters, and generous but purposeful white space. Desktop sidebar approximately 224–248px; responsive content width with mobile navigation.
- Default surfaces: white backgrounds, thin neutral borders, restrained rounded corners. Use shadows only where layering is meaningful, such as menus and dialogs.
- One clear primary action per major view. Use secondary outline or text buttons for lower-priority actions; destructive actions require clear labels and confirmation when appropriate.
- Prefer lists and readable tables for research results, milestones and comparisons; use cards only for distinct entities or meaningful grouping.
- Use a consistent line icon family such as Lucide. Icons must support a label or have an accessible name; use no random emojis as navigation.
- Use accessible semantic HTML (buttons, labels, headings, landmarks, tables). Provide a visible keyboard focus indicator and a skip-to-content link.
- On mobile, collapse navigation, stack forms, preserve the primary action and allow wide tables to scroll or transform into labeled rows.
- Limit animations to short, purposeful feedback; honor reduced-motion preferences.

### 6.4 Human-factors and accessibility checklist

- **Task first:** emphasize the student's next useful step, not decorative statistics.
- **Recognition over recall:** persistent project context, descriptive feature names, breadcrumbs where needed and meaningful defaults.
- **Consistency:** same terminology, component states, button priority and navigation across modules.
- **Visibility and feedback:** show saving, loading, successful completion, empty states, quota errors and partial results; never spin indefinitely.
- **Error prevention/recovery:** validate form fields in context, keep entered values after errors, provide retry and safe cancellation, confirm irreversible actions.
- **User control:** allow editing, undo where practical, rerunning analyses, inspecting sources and choosing whether to adopt AI suggestions.
- **Accessibility:** WCAG 2.2 AA target; normal text contrast ≥ 4.5:1, large text and essential non-text indicators ≥ 3:1. Provide keyboard navigation, accessible names, status announcements and suitable focus order. Prefer 44×44px interactive targets; respect minimum WCAG target requirements. Test zoom, reduced motion and responsive behavior.
- **Research trust:** place citations beside the claims they support. Mark AI suggestions, estimated effort, uncertainty and incomplete evidence.

### 6.5 Explicit anti-AI-slop rules

Do **not** introduce:

- Generic gradient backgrounds, neon glow, glassmorphism, 3D blobs, ornamental mesh, oversized hero text or unrelated stock illustrations.
- Decorative badges such as “AI-powered”, “Premium”, “Smart”, “Powered by innovation” repeated throughout screens.
- A dashboard filled with disconnected KPI cards, meaningless counts, fabricated charts, fake testimonials or placeholder analytics.
- Excessive pill-shaped elements, stacked card-within-card layouts, exaggerated shadows or inconsistent border radii.
- Filler copy, repeated titles, unnecessary eyebrow headings and marketing language in working screens.
- Generic templates that hide the product's central research, analysis and development workflow.
- Nonfunctional buttons, pretend loading, hard-coded successful outcomes or fake citations.

Every element must serve a task, explain evidence, provide status or enable a real action. Prefer precise human-written microcopy: “Find related projects”, “Compare evidence”, “Save project”, “Generate roadmap”.

## 7. Screen requirements and information architecture

Use a persistent application sidebar after login with grouped navigation. Keep related analysis and development screens within the selected project workspace; do not create twelve disconnected dashboards.

| Screen | Key content and primary actions |
| --- | --- |
| Sign in / Register | Simple centered form; labeled inputs, validation, password visibility, account switch. |
| Dashboard | Profile setup if incomplete; current work, upcoming tasks, recent saved projects, resume action. Empty dashboard guides the first project search. |
| Student profile | Academic fields, skills with proficiency, constraints, learning gap summary; save and analyze. |
| Discover projects | Search/filter interests, constraints and SDG; recommendation cards with reasons and save action. |
| Project workspace | Title, abstract, current revision, clear project-specific tabs: Overview, Research, Similarity, Innovation, Plan, Roadmap, Assistant, Documents. |
| Research | Search query, source status, GitHub/paper result list with citations, filters, refresh. |
| Similarity | Project summary and ranked source list; text-linked similarity scores, matched/different features, coverage and limitations. |
| Innovation | Evidence-based gaps and strengths, proposed differentiators, rubric and refined alternatives; save revision. |
| Plan | Scope, chosen stack and rationale, technical modules, resources, risks, MVP decisions. |
| Roadmap | Ordered milestones and tasks, deadlines, priorities and statuses, accessible completion progress. |
| Assistant | Project-context chat, coding/error input, code snippets, clear generation states and verification steps. |
| Documents | Editable draft, section navigator where useful, version history, export actions. |
| Settings | Account, privacy preferences, account/project deletion where supported, logout. |

Suggested primary navigation: Dashboard, Discover, My Projects, Profile, Settings. Keep roadmap and AI tools within project tabs. All protected screens must require authentication.

## 8. Persistence and data model

Use owner-scoped foreign keys, consistent IDs, UTC timestamps, indexes on common lookups and Alembic migrations. Use JSON only for flexible structured data where justified. Keep AI run metadata separate from user-facing results.

| Table | Essential fields |
| --- | --- |
| users | id, full_name, email (unique), password_hash, created_at, updated_at |
| student_profiles | id, user_id (unique FK), academic data, interests, skills, constraints, updated_at |
| projects | id, user_id (FK), title, domain, sdg, status, current_revision_id, timestamps |
| project_revisions | id, project_id, version, abstract, features, assumptions, created_at |
| recommendations | id, user_id, input_snapshot, result, model_version, created_at |
| research_results | id, project_revision_id, source_type, source_id, title, url, excerpt, metadata, retrieved_at |
| analyses | id, project_revision_id, type, score (nullable), result, evidence_ids, model_version, created_at |
| roadmaps | id, project_id, version, plan, created_at |
| tasks | id, roadmap_id, title, description, status, priority, due_date, dependency_ids, completed_at |
| chat_messages | id, project_id, role, content, created_at |
| documents | id, project_id, type, title, body, version, timestamps |
| ai_runs | id, user_id, feature, provider_model, prompt_version, status, duration_ms, created_at |

Enforce ownership from authenticated identity, not client-submitted user IDs. Ensure unique revision versions per project. Persist research provenance and analyses by revision. If a revision changes, show when a prior report is outdated and offer reanalysis. Compute task progress as completed tasks divided by total tasks × 100; use 0 for no tasks and display “No tasks yet”.

## 9. REST API contract

Base path: `/api/v1`. Validate with Pydantic schemas. Return JSON except document downloads. Require authentication for all project/student operations.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /health | Service health (public, no secrets) |
| POST | /auth/register | Create user |
| POST | /auth/login | Authenticate |
| POST | /auth/logout | End session |
| GET | /auth/me | Current account |
| GET, PUT | /profile | Read/update profile |
| POST | /profile/analyze | Analyze skills |
| POST, GET | /recommendations | Generate/list recommendations |
| POST, GET | /projects | Create/list student projects |
| GET, PATCH, DELETE | /projects/{id} | Own project details, edits, deletion |
| POST | /projects/{id}/revisions | Save refined revision |
| POST, GET | /projects/{id}/research | Search/list research |
| POST, GET | /projects/{id}/similarity | Generate/read similarity |
| POST, GET | /projects/{id}/innovation | Generate/read innovation assessment |
| POST | /projects/{id}/ideas | Generate refined alternatives |
| POST, GET | /projects/{id}/plan | Generate/read plan |
| POST, GET | /projects/{id}/roadmap | Generate/read roadmap |
| PATCH | /tasks/{id} | Update task status, notes, due date |
| POST, GET | /projects/{id}/assistant | Send/list project chat |
| POST, GET | /projects/{id}/documents | Generate/list document drafts |
| PATCH | /documents/{id} | Edit document |
| GET | /documents/{id}/export | Export Markdown or PDF |

Use standard errors: 401 unauthenticated, 403/404 unauthorized, 409 conflict, 422 validation, 429 rate limited, 502/503 upstream failure. Provide a safe message, error code and request ID. Never leak exception traces or secrets in client responses.

## 10. Greenfield repository structure

Create only files needed by the current implementation phase; extend naturally.

```text
projectpath-ai/
├── AGENTS.md
├── README.md
├── .gitignore
├── frontend/
│   ├── package.json
│   ├── .env.example
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── components/
│       ├── layouts/
│       ├── pages/
│       ├── features/
│       ├── services/
│       ├── hooks/
│       ├── styles/
│       │   ├── tokens.css
│       │   └── globals.css
│       └── tests/
└── backend/
    ├── requirements.txt
    ├── .env.example
    ├── alembic.ini
    ├── alembic/
    ├── app/
    │   ├── main.py
    │   ├── core/
    │   ├── db/
    │   ├── models/
    │   ├── schemas/
    │   ├── routers/
    │   ├── services/
    │   ├── ai/
    │   └── integrations/
    └── tests/
```

### Environment variables

Backend example (never commit actual credentials):

```dotenv
DATABASE_URL=sqlite:///./projectpath.db
JWT_SECRET=replace_with_random_secret
LLM_API_KEY=
LLM_MODEL=
EMBEDDING_MODEL=
GITHUB_TOKEN=
FRONTEND_ORIGIN=http://localhost:5173
MOCK_AI=true
```

Frontend example:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Production uses a PostgreSQL URL, HTTPS, injected secrets and restricted CORS. Keep SQLite only for local development; run integration tests against PostgreSQL before deploying. Document exact setup and start commands in README as the repository is initialized.

## 11. Security, privacy and quality

- Hash passwords with Argon2id or bcrypt; never store plaintext. Use short-lived authentication and a documented secure session strategy. Prefer HttpOnly, Secure cookies in production, with appropriate CSRF protection if using cookies.
- Authorize every resource access server-side. Test ID changes and cross-account reads/writes. Restrict CORS to approved origins.
- Validate and limit input size, render generated Markdown safely, sanitize untrusted output, and avoid arbitrary code execution.
- Keep API keys and signing secrets backend-only. Exclude `.env`, virtual environments, database files with personal data and logs from Git.
- Minimize personal data sent to AI providers; disclose external processing. Provide clear deletion behavior and avoid retaining unnecessary sensitive outputs.
- Set provider timeouts, bounded retries, quota controls and caching. Distinguish live, cached, partial and mock results.
- Monitor sanitized request metadata, not passwords, secrets or unnecessary private content.
- Target normal local CRUD responses under one second under ordinary development conditions; measure before reporting performance. AI/research actions may take longer and must provide feedback.
- Include database migrations, setup documentation, meaningful tests, backup/restoration guidance and deployment configuration.

## 12. Implementation phases

The schedule below is an adjustable target, not a guarantee. Complete one phase before claiming the next phase is finished.

| Phase | Deliverables | Exit gate |
| --- | --- | --- |
| 1 — Foundation | Empty repo setup, dependency installation, responsive design tokens, FastAPI health, migrations, authentication and profile | Both apps run, database persists, protected profile works |
| 2 — Discovery | Recommendations, project CRUD, external research adapters, mock mode | Student can save an idea and retrieve labeled sources |
| 3 — Analysis | Embeddings, similarity evidence, gap/innovation analyzer, refined ideas | Known similarity fixtures pass; evidence links are valid; saved revision works |
| 4 — Planning | Project plan, technology choices, roadmap, tasks and progress | Tasks persist; progress is correct; dependencies validated |
| 5 — Assistance | Project chat, coding/debugging, documentation and export | Assistant scoped to project; real export works |
| 6 — Quality and delivery | Security tests, responsive UX, accessibility checks, PostgreSQL validation, integration tests and README | End-to-end journey passes; limitations documented |

Begin with Phase 1 and build from zero. Do not create all feature pages as empty placeholder designs and then call the project complete. Design the navigation and shared components once, then implement each feature fully.

## 13. Testing and definition of done

- Authentication: valid signup/login/logout, duplicate email, incorrect password, private route enforcement.
- Ownership: student A cannot read or alter student B's profile, project, analysis, task, chat or document.
- Research: valid metadata, no result, provider timeout, quota error, duplicate results.
- Similarity: identical nonzero vectors produce 1; known near matches rank above unrelated texts; invalid inputs handled.
- Innovation: valid evidence IDs, uncertainty shown, no fabricated novelty claim.
- Roadmap: dependency-cycle rejection, task editing, persistence, completed/total progress.
- Assistant/document: project context, valid structured output, errors, editable draft, working export.
- UI: desktop/mobile, keyboard-only workflow, focus visibility, contrast, loading/empty/error/retry, real functioning controls.
- End-to-end: fresh student account → profile → recommendation → research → similarity → innovation → selected project → plan → roadmap → assistant → document export.
- Run backend tests, frontend build and browser smoke tests. Log real outcomes. Resolve critical functional/security defects before delivery.

### Definition of done

ProjectPath AI is complete only when all in-scope modules work as an integrated application; data is persisted securely; the research pipeline links to actual evidence; mock outputs are labeled; the white-led palette and usability requirements are consistently applied; tests and setup instructions are reproducible; and the complete student journey can be demonstrated without hidden failures.

## 14. First instruction for a coding assistant

When asked to begin implementation, treat the folder as a new greenfield project. Inspect the root to confirm its state, propose a concise Phase 1 plan, then scaffold React and FastAPI from scratch. Create design tokens and basic app structure, configure the database and health endpoint, add authentication and profile as the first fully tested vertical slice. Do not assume earlier code, design assets, APIs, credentials, database tables or completed work. Ask for only genuinely necessary choices or credentials; use labeled mock mode when appropriate.

Follow this file throughout the implementation. If a requested change conflicts with the specification, clarify the change or update the specification rather than silently introducing inconsistent behavior.
