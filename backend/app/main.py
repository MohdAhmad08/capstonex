import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.analytics_admin import admin_router, analytics_router, ws_router
from app.api.v1.auth import router as auth_router
from app.api.v1.mentors_feedback import feedback_router, mentors_router, notifications_router
from app.api.v1.project_lifecycle import router as lifecycle_router
from app.api.v1.projects import router as projects_router
from app.api.v1.security_github_risks import github_router, risks_router, security_router
from app.api.v1.teams_tasks import milestones_router, tasks_router, teams_router
from app.api.v1.users_profiles import profiles_router, users_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import RateLimitMiddleware, SecurityHeadersMiddleware
from app.db.seed import seed_reference_data
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    try:
        if os.getenv("VERCEL") and settings.is_sqlite:
            Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        seed_reference_data(db)
        db.close()
    except Exception:
        # Tables may not be migrated yet before `alembic upgrade head`
        pass
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Capstonex AI — From Idea -> Validation -> Architecture -> Implementation -> Mentorship",
        lifespan=lifespan,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.API_V1_PREFIX
    app.include_router(auth_router, prefix=prefix)
    app.include_router(users_router, prefix=prefix)
    app.include_router(profiles_router, prefix=prefix)
    app.include_router(projects_router, prefix=prefix)
    app.include_router(lifecycle_router, prefix=prefix)
    app.include_router(teams_router, prefix=prefix)
    app.include_router(tasks_router, prefix=prefix)
    app.include_router(milestones_router, prefix=prefix)
    app.include_router(mentors_router, prefix=prefix)
    app.include_router(feedback_router, prefix=prefix)
    app.include_router(notifications_router, prefix=prefix)
    app.include_router(github_router, prefix=prefix)
    app.include_router(security_router, prefix=prefix)
    app.include_router(risks_router, prefix=prefix)
    app.include_router(analytics_router, prefix=prefix)
    app.include_router(admin_router, prefix=prefix)
    app.include_router(ws_router, prefix=prefix)

    @app.get("/", tags=["Health"])
    def root():
        return {"service": settings.APP_NAME, "docs": "/docs", "health": "/health"}

    @app.get("/health", tags=["Health"])
    def health_check():
        from sqlalchemy import text

        db_ok = False
        try:
            with SessionLocal() as db:
                db.execute(text("SELECT 1"))
                db_ok = True
        except Exception:
            db_ok = False
        return {
            "status": "healthy" if db_ok else "degraded",
            "database": "connected" if db_ok else "unavailable",
            "service": settings.APP_NAME,
            "env": settings.APP_ENV,
        }

    return app


app = create_app()
