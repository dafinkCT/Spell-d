# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Import database functions
from .database import init_db, load_dataset, get_db_connection

# Import routers
from .sessions import router as sessions_router
from .practice import router as practice_router
from .stats import router as stats_router  # <--- NEW IMPORT

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Initializing database...")
    init_db()
    load_dataset()
    yield
    # Shutdown
    print("Closing connections...")

app = FastAPI(
    title="Spelling Practice API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(sessions_router)
app.include_router(practice_router)
app.include_router(stats_router) 

def get_db():
    return get_db_connection()

@app.get("/")
async def root():
    return {"status": "running"}