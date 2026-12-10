from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import assistant, audit, auth, deadlines, legal
from app.core.config import settings
from app.db.session import AsyncSessionLocal, init_db
from app.services.legal_seed import seed_pilot_legal_corpus


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    async with AsyncSessionLocal() as db:
        await seed_pilot_legal_corpus(db)
    yield


def create_app() -> FastAPI:
    """Construye la instancia principal del monolito modular JUSTICE-IA."""
    app = FastAPI(
        title="JUSTICE-IA API",
        version="0.9.0",
        description="Plataforma pública y gratuita de orientación e investigación jurídica para Colombia.",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
        lifespan=lifespan,
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )

    api_v1 = APIRouter(prefix=settings.api_v1_prefix)

    @api_v1.get("/health", tags=["system"])
    def health_check() -> dict[str, str]:
        """Verifica que el servicio API esté operativo sin exponer información sensible."""
        return {
            "status": "ok",
            "service": settings.app_name,
            "env": settings.app_env,
            "mode": "BETA_DOCUMENTAL_PILOTO",
        }

    api_v1.include_router(auth.router)
    api_v1.include_router(legal.router)
    api_v1.include_router(audit.router)
    api_v1.include_router(deadlines.router)
    api_v1.include_router(assistant.router)
    app.include_router(api_v1)
    return app


app = create_app()
