from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from routers import conversations, analytics, auth
from database import init_database, Base, engine, database_available
from config import get_settings

# Create database tables
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Starting InstaMed CMS API...")
    
    # Initialize database connection
    init_database()
    
    # Create database tables if connection is available
    if database_available and engine:
        try:
            Base.metadata.create_all(bind=engine)
            print("✅ Database tables created successfully")
        except Exception as e:
            print(f"❌ Database table creation error: {e}")
    else:
        print("⚠️  Running without database - using mock data")
    
    yield
    
    # Shutdown
    print("🔽 Shutting down InstaMed CMS API...")

# Initialize FastAPI app
app = FastAPI(
    title="InstaMed CMS API",
    description="API for managing InstaMed CAI chat data and analytics",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Get settings
settings = get_settings()

# Configure CORS
allowed_origins = settings.ALLOWED_ORIGINS.split(",") if settings.ALLOWED_ORIGINS else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["Conversations"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])

# Health check endpoint
@app.get("/api/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint to verify API is running
    """
    from database import get_database_status
    
    db_status = get_database_status()
    
    return {
        "status": "healthy",
        "message": "InstaMed CMS API is running",
        "version": "1.0.0",
        "database": db_status,
        "timestamp": "2025-09-25T00:00:00Z"
    }

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint with API information
    """
    return {
        "message": "InstaMed CMS API",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "health_check": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG
    )