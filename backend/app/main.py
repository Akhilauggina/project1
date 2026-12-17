import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db, open_session
from app.routers import admin, auth, catalog, journeys, operations, staff


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if os.getenv("AUTO_SEED", "1") == "1":
        from app.models import User
        from app.seed import seed_demo

        db = open_session()
        try:
            if db.query(User).count() == 0:
                seed_demo(db)
        finally:
            db.close()
    yield


app = FastAPI(title="AccessFlow API", version="1.0.0", lifespan=lifespan)

origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(journeys.router)
app.include_router(operations.router)
app.include_router(admin.router)
app.include_router(staff.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "accessflow"}
