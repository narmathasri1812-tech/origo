# Publish origo on free plans

Use a private GitHub repository, Netlify Free, Render Free and Neon Free.
Remain on free plans, use provider subdomains and leave billing disabled.
Free quotas can suspend service. Render sleeps after inactivity.

## 1. Replace the shared API key

Open https://aistudio.google.com/api-keys in your own browser.
Create a replacement key in a project without billing enabled.
Paste it directly into backend/.env as LLM_API_KEY and into the Render
LLM_API_KEY secret field. Do not send it in chat or place it in Netlify.
Restart the local backend and verify generation. Once local and hosted
generation work, delete the old key in Google Cloud Credentials for its project.
Keep keys restricted to the Gemini API where the console offers API restrictions.
Never put keys in variables beginning with VITE_.

## 2. GitHub

Create an empty private repository named origo. Do not add a README there.
Connect GitHub in this workspace or use GitHub Desktop to sign in.
The local repository uses main. Before publishing, review staged files.
.gitignore excludes .env files, databases, logs, local models and virtual environments.

From the project root in PowerShell after the initial commit exists

```powershell
git remote add origin https://github.com/YOUR_USERNAME/origo.git
git push -u origin main
```

Authentication stays in your browser or Git credential manager.

## 3. Neon

Create a Free PostgreSQL project. Copy the pooled connection URL into Render's
DATABASE_URL secret. Keep sslmode=require from the supplied URL.
The app accepts postgresql:// URLs and uses psycopg.
This creates a fresh hosted database. Local SQLite users and projects are
not copied automatically. Register your owner email on the hosted site
to obtain admin access there. Preserve the local database as a backup.

## 4. Render

Create a Blueprint from the private GitHub repository using render.yaml.
Review that the web service uses the Free plan. No Render database is created.
Set the prompted DATABASE_URL, ADMIN_EMAILS, LLM_API_KEY and FRONTEND_ORIGIN.
ADMIN_EMAILS should contain your registered owner email.
FRONTEND_ORIGIN must be the exact final https://YOUR_SITE.netlify.app origin.
Use that intended address initially and update after reserving the Netlify name.
Copy the Render HTTPS origin after deployment. /api/v1/health must return ok.
Migrations run before the single backend process starts.
A failed migration prevents startup. Review changes before pushing migrations.

## 5. Netlify

Import the private GitHub repository. Choose main and the Free plan.
Use the root netlify.toml settings. Without BACKEND_ORIGIN the build publishes a public preview. Account and AI requests show an explicit setup message. Set BACKEND_ORIGIN to
https://YOUR_BACKEND.onrender.com without an API path.
No database password or Gemini key belongs in Netlify.
VITE_API_BASE_URL is /api/v1 from the configuration.

The build generates a same-origin API proxy before the React fallback.
This keeps authentication on the site origin with Secure HttpOnly cookies.
Only use the production Netlify origin for write operations.
Deploy previews are not authorized by backend origin validation.
Netlify proxy timeouts and Render cold starts must be checked on the real deployment.

## 6. Verify the deployed site

Register, log out and log back in. Save a profile and project.
Generate recommendations, research, similarity, innovation, a plan, roadmap,
chat and document exports. Reload to check persistence.
Check /admin with the owner and another account. Another account must receive 403.
Test deep links, mobile navigation and an invalid login.
A local build is not evidence that all of these hosted checks passed.

## 7. Publish subsequent changes

From the project root

```powershell
git pull --ff-only
git status
git add frontend backend scripts deploy netlify.toml render.yaml README.md PROJECT_MEMORY.md .gitignore AGENTS.md tests
git diff --cached --stat
git commit -m "Describe your change"
git push origin main
```

Netlify and Render build the pushed commit automatically.
Uncommitted local edits do not update the live site. The hosted database is
separate from local SQLite. Code deployment does not synchronize student data.
If a deployment fails, inspect the provider logs and restore the previous code
deployment when appropriate. Database migrations need separate recovery planning.

Keep periodic PostgreSQL backups in a private location before schema changes.
Do not commit database exports. Free database retention is not a backup strategy.
