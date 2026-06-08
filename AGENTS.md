# Agent Instructions

## Docker Compose

Always build before starting the whole stack. The daemon image includes both the Python backend and the compiled React SPA. After any source code change (backend or frontend), you must rebuild for the changes to take effect inside the container.

```bash
# Correct: build then start
docker compose up -d --build daemon

# The --build flag is required because the source is COPIED into the image
# at build time, not volume-mounted.
```

## Git Commits

Create a Git commit **after** making a change. Do not leave the working directory dirty with uncommitted changes.

Group changes into **logical commits**:
- One commit per coherent unit of work (e.g., "Add background_tasks table and TaskManager service")
- Do not mix unrelated changes in the same commit (e.g., don't combine frontend error handling and backend async tasks in one commit)
- If you fix a bug discovered while implementing a feature, commit the bugfix separately if it stands on its own

Example commit flow:
```bash
# After implementing frontend error handling
git add web/src/
git commit -m "feat: add frontend error handling with snackbars, loading states, and error boundary"

# After implementing async task pattern
git add src/irr_daemon/web/tasks.py src/irr_daemon/web/routes_tasks.py ...
git commit -m "feat: add async background task pattern with SSE progress streaming"
```

## Project Structure

- **Backend**: Python 3.12 + FastAPI + asyncpg + APScheduler
- **Frontend**: React 18 + TypeScript + Vite + MUI 6 + TanStack Query 5 + Zustand
- **Database**: PostgreSQL 16 with alembic migrations
- **RPKI Validator**: Routinator (nlnetlabs/routinator)
- **Deployment**: Docker Compose with multi-stage Dockerfile

## Key Conventions

- Source code is copied into the Docker image at build time (not volume-mounted)
- The FastAPI app serves the React SPA as static files from `/app/web/dist/`
- API routes are prefixed with `/api`
- SPA catch-all route is registered inside `lifespan()` AFTER all API routes to prevent 404s on `/api/*` GET requests
- The `POSTGRES_PASSWORD` in `.env` is used for the Docker Compose PostgreSQL container
- JWT tokens are signed with `JWT_SECRET` from settings; the default is a short test key
- `VAULT_MASTER_KEY` is required for vault encryption; without it, vault operations fail gracefully
