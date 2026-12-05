# Capstonex AI

**Tagline:** *"From Idea → Validation → Architecture → Implementation → Mentorship"*

Capstonex AI is a full-stack engineering capstone lifecycle platform uniting personalized project discovery, explainable multi-criteria evaluation, live evidence validation, system architecture generation, constrained MVP scoping, adaptive roadmaps, real-time Kanban collaboration, cybersecurity threat assessment, GitHub activity syncing, risk analytics, and faculty/mentor review workflows.

## Strict Theme System

- **Charcoal:** `#2A2A2A` (main), `#333333` (secondary), `#383838` (cards), `#414141` (elevated), `#555555` (borders)
- **Silver:** `#C0C0C0` (secondary text & borders), `#F5F5F5` (primary text)
- **Red:** `#E10600` (primary CTA, active navigation, progress bars, highlights), `#FF2520` (hover)

## Architecture Overview

```
React + TypeScript + Tailwind SPA (Vite, TanStack Query, Recharts, Mermaid)
        │  REST (/api/v1/*) + WebSockets (/api/v1/ws/*)
        ▼
FastAPI Modular Monolith (Argon2id, JWT + Refresh Rotation, RBAC, Rate Limiter)
        │
        ├── Domain Services (Projects, Teams, Tasks, Milestones, Mentors, Feedback)
        ├── AI Orchestrator (Gemini / OpenAI abstraction + explicit heuristic fallback)
        ├── Evidence & Research Engine (GitHub, OpenAlex, arXiv + TF-IDF/ST similarity)
        ├── Security Engine (STRIDE threat model + local Bandit execution adapter)
        └── Risk & Adaptive Roadmap Engine (Rule-based heuristics, non-destructive proposals)
        │
        ▼
PostgreSQL (pgvector image in Docker) / SQLite (local fallback) + Alembic Migrations
```

## Quick Start (Docker Compose)

1. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
   Update `JWT_SECRET_KEY` and any optional API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `GITHUB_TOKEN`).
2. Start PostgreSQL, FastAPI backend (with automatic `alembic upgrade head`), and React frontend:
   ```bash
   docker compose up --build
   ```
3. Open `http://localhost:5173` (Frontend) and `http://localhost:8000/docs` (OpenAPI Swagger).

## Local Development (Without Docker)

### Backend
```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

See `.env.example` for all variables:
- `DATABASE_URL`: PostgreSQL (`postgresql+psycopg2://...`) or local SQLite (`sqlite:///./capstonex.db`)
- `JWT_SECRET_KEY`: Cryptographic signing key for JWT access tokens
- `LLM_PROVIDER`: `heuristic` (default offline-safe structured synthesis), `gemini`, or `openai`
- `GEMINI_API_KEY` / `OPENAI_API_KEY`: Optional credentials for live LLM calls
- `GITHUB_TOKEN`: Optional GitHub personal access token for higher API rate limits
- `VITE_API_BASE_URL` / `VITE_WS_BASE_URL`: Frontend API and WebSocket endpoints

## Testing

### Backend (Pytest)
```bash
cd backend
pytest -v
```

### Frontend (TypeScript, Build & Vitest)
```bash
cd frontend
npm run build
npm run test
```

### End-to-End (Playwright)
With backend (`:8000`) and frontend (`:5173`) running:
```bash
cd frontend
npm run test:e2e
```
