from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import connect_db, close_db
from app.routers import auth, users, iot, websocket


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="IoT Data Ingestion & Streaming Service",
    description="Generic IoT data ingestion, storage, and real-time streaming via WebSocket",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(iot.router)
app.include_router(websocket.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
