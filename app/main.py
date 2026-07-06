from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.tickets import router as tickets_router
from app.observability.logging_config import configure_logging
from app.observability.tracing import configure_tracing

configure_logging()
configure_tracing()

app = FastAPI(title="TriageOps", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tickets_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
