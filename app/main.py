"""JanaSevanam API — FastAPI backend with Google OAuth"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from app.models.database import init_db, close_db
from app.routers import auth, providers, services, bookings, categories, reviews, location

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()

app = FastAPI(
    title="JanaSeva API",
    description="Find Trusted Tutors, Home Repair & Local Experts",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(providers.router, prefix="/api/providers", tags=["Providers"])
app.include_router(services.router, prefix="/api/services", tags=["Services"])
app.include_router(bookings.router, prefix="/api/bookings", tags=["Bookings"])
app.include_router(categories.router, prefix="/api/categories", tags=["Categories"])
app.include_router(reviews.router, prefix="/api/reviews", tags=["Reviews"])
app.include_router(location.router, prefix="/api/location", tags=["Location"])

@app.get("/")
async def root():
    return {"status": "ok", "service": "JanaSeva API"}


@app.head("/")
async def root_head():
    from fastapi.responses import Response
    return Response(status_code=200)

@app.get("/health")
async def health():
    return {"status": "healthy"}
