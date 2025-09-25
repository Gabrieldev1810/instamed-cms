from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import uvicorn
import jwt
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add the parent directory to the path so we can import database functions
sys.path.append(str(Path(__file__).parent.parent))
from database import authenticate_admin, get_admin_users, create_admin_user, test_db_connection

# JWT Configuration
SECRET_KEY = "instamed-cms-secret-key-2025"  # In production, use environment variable
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

app = FastAPI(
    title="InstaMed CMS API - With Authentication",
    description="InstaMed CMS API with real database authentication",
    version="2.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Pydantic models
class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    token: str = None
    user: dict = None

class CreateAdminRequest(BaseModel):
    email: str
    password: str
    first_name: str = None
    last_name: str = None
    role: str = "admin"

def create_access_token(data: dict):
    """Create JWT access token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token and return user info"""
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        email: str = payload.get("email")
        if user_id is None or email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return {"user_id": user_id, "email": email}
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_status = "connected" if test_db_connection() else "disconnected"
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "database": db_status,
        "version": "2.0.0"
    }

# Authentication endpoints
@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate admin user and return JWT token"""
    try:
        result = authenticate_admin(request.email, request.password)
        
        if not result['success']:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=result['message']
            )
        
        # Create JWT token
        token_data = {
            "sub": result['user']['id'],
            "email": result['user']['email'],
            "role": result['user']['role']
        }
        access_token = create_access_token(token_data)
        
        return LoginResponse(
            success=True,
            message="Login successful",
            token=access_token,
            user=result['user']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error"
        )

@app.post("/api/auth/verify")
async def verify_token_endpoint(user: dict = Depends(verify_token)):
    """Verify token and return user info"""
    return {
        "valid": True,
        "user": user
    }

@app.get("/api/admin/users")
async def get_admin_users_endpoint(user: dict = Depends(verify_token)):
    """Get list of admin users (protected endpoint)"""
    users = get_admin_users()
    return {
        "success": True,
        "users": users,
        "total": len(users)
    }

@app.post("/api/admin/users")
async def create_admin_user_endpoint(request: CreateAdminRequest, user: dict = Depends(verify_token)):
    """Create new admin user (protected endpoint)"""
    result = create_admin_user(
        request.email, 
        request.password, 
        request.first_name, 
        request.last_name, 
        request.role
    )
    
    if not result['success']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result['message']
        )
    
    return result

# Existing conversation endpoints (now protected)
@app.get("/api/conversations")
async def get_conversations(
    page: int = 1,
    limit: int = 20,
    search: str = None,
    type: str = None,
    archived: bool = None,
    user: dict = Depends(verify_token)
):
    """Get conversations (protected endpoint)"""
    try:
        # Try to get data from database first
        from conversations import get_conversations_from_db
        result = get_conversations_from_db(page, limit, search, type, archived)
        
        if result['success']:
            return result
        else:
            # Fallback to mock data if database fails
            print("Database failed, using mock data")
            from simple_main import get_mock_conversations
            all_conversations = get_mock_conversations()
            
            return {
                "success": True,
                "conversations": all_conversations[:limit],
                "total": len(all_conversations),
                "page": page,
                "limit": limit,
                "pages": (len(all_conversations) + limit - 1) // limit
            }
            
    except Exception as e:
        print(f"Error getting conversations: {e}")
        # Return mock data as fallback
        from simple_main import get_mock_conversations
        all_conversations = get_mock_conversations()
        
        return {
            "success": True,
            "conversations": all_conversations[:limit],
            "total": len(all_conversations),
            "page": page,
            "limit": limit,
            "pages": (len(all_conversations) + limit - 1) // limit,
            "note": "Using mock data due to database connection issues"
        }

@app.get("/api/analytics/dashboard")
async def get_dashboard_analytics(user: dict = Depends(verify_token)):
    """Get dashboard analytics (protected endpoint)"""
    try:
        from analytics import get_dashboard_data
        result = get_dashboard_data()
        
        if result['success']:
            return result['data']
        else:
            # Fallback to mock data
            return {
                "total_conversations": 342,
                "today_conversations": 28,
                "total_appointments": 156,
                "avg_response_time": "2.1m",
                "resolution_rate": "95.8%",
                "active_chats": 12,
                "completed_today": 24,
                "pending_responses": 4
            }
            
    except Exception as e:
        print(f"Error getting analytics: {e}")
        return {
            "total_conversations": 342,
            "today_conversations": 28,
            "total_appointments": 156,
            "avg_response_time": "2.1m",
            "resolution_rate": "95.8%",
            "active_chats": 12,
            "completed_today": 24,
            "pending_responses": 4,
            "note": "Using mock data due to database connection issues"
        }

if __name__ == "__main__":
    print("🚀 Starting InstaMed CMS API Server with Authentication")
    print("📱 API Documentation: http://localhost:8003/docs")
    print("🔐 Authentication: JWT tokens required for protected endpoints")
    print("=" * 60)
    
    # Test database connection on startup
    if test_db_connection():
        print("✅ Database connection successful")
    else:
        print("⚠️  Database connection failed - using mock data")
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8003,  # Different port from simple server
        log_level="info"
    )