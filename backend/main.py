from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine, Base
from routes import auth_routes, project_routes, ai_routes

# ─────────────────────────────────────────────
# CREATE DATABASE TABLES
# ─────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ─────────────────────────────────────────────
# INITIALIZE FASTAPI APP
# ─────────────────────────────────────────────
app = FastAPI(
    title="Founder OS API",
    description="Your AI Co-Founder. From Idea to actual product.",
    version="1.0.0"
)

# ─────────────────────────────────────────────
# CORS — Allow frontend to talk to backend
# ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, lock to your Vercel URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# REGISTER ROUTES
# ─────────────────────────────────────────────
app.include_router(auth_routes.router)
app.include_router(project_routes.router)
app.include_router(ai_routes.router)


# ─────────────────────────────────────────────
# ROOT ENDPOINT — Health check
# ─────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "name": "Founder OS API",
        "status": "online",
        "version": "1.0.0",
        "built_by": "Dhruv Patav"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}