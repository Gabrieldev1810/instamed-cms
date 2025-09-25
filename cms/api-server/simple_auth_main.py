from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import uvicorn
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta

# JWT Configuration
SECRET_KEY = "instamed-cms-secret-key-2025"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

app = FastAPI(
    title="InstaMed CMS API - Simple Auth",
    description="InstaMed CMS API with simple authentication (no database required)",
    version="2.1.0"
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

# Mock user database (in-memory for demo)
MOCK_USERS = {
    "admin@instamed.com": {
        "id": 1,
        "email": "admin@instamed.com",
        "password_hash": "381c43fe6d171a3bae6344162b53b7c9cc6a7072",  # Correct hash of "Admin@2025!"
        "first_name": "System",
        "last_name": "Administrator",
        "role": "super_admin",
        "is_active": True,
        "created_at": "2025-09-25T10:00:00Z",
        "last_login": None
    }
}

def hash_password(password: str) -> str:
    """Simple password hashing for demo"""
    return hashlib.sha1(password.encode()).hexdigest()

def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password against hash"""
    return hash_password(password) == stored_hash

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
    first_name: str
    last_name: str
    role: str = "admin"  # Default to admin, can be "admin" or "super_admin"

class CreateAdminResponse(BaseModel):
    success: bool
    message: str
    user: dict = None

class AdminUserResponse(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    role: str
    is_active: bool
    created_at: str
    last_login: str = None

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
        print(f"🔍 Verifying token: {credentials.credentials[:50]}..." if credentials else "❌ No credentials provided")
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        email: str = payload.get("email")
        print(f"✅ Token valid for user: {email}")
        if user_id is None or email is None:
            print(f"❌ Missing user_id or email in token payload")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return {"user_id": user_id, "email": email}
    except jwt.PyJWTError as e:
        print(f"❌ JWT Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "database": "mock_data",
        "version": "2.1.0",
        "message": "InstaMed CMS API with simple authentication is running"
    }

# Authentication endpoints
@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate admin user and return JWT token"""
    try:
        print(f"🔐 Login attempt for: {request.email}")
        
        # Check if user exists
        user_data = MOCK_USERS.get(request.email)
        if not user_data:
            print(f"❌ User not found: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Verify password
        if not verify_password(request.password, user_data["password_hash"]):
            print(f"❌ Invalid password for: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Check if user is active
        if not user_data["is_active"]:
            print(f"❌ Account disabled: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account disabled"
            )
        
        # Create JWT token
        token_data = {
            "sub": user_data["id"],
            "email": user_data["email"],
            "role": user_data["role"]
        }
        access_token = create_access_token(token_data)
        
        # Update last login (in memory)
        MOCK_USERS[request.email]["last_login"] = datetime.now().isoformat()
        
        # Prepare user info for response
        user_info = {
            "id": user_data["id"],
            "email": user_data["email"],
            "first_name": user_data["first_name"],
            "last_name": user_data["last_name"],
            "role": user_data["role"],
            "full_name": f"{user_data['first_name']} {user_data['last_name']}"
        }
        
        print(f"✅ Login successful for: {request.email}")
        
        return LoginResponse(
            success=True,
            message="Login successful",
            token=access_token,
            user=user_info
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Login error: {e}")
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

# Admin User Management Endpoints
@app.post("/api/admin/users", response_model=CreateAdminResponse)
async def create_admin_user(
    request: CreateAdminRequest,
    current_user: dict = Depends(verify_token)
):
    """Create a new admin user (only super_admin can create users)"""
    try:
        print(f"🔐 Admin user creation request from: {current_user['email']}")
        
        # Check if current user is super_admin
        current_user_data = MOCK_USERS.get(current_user['email'])
        if not current_user_data or current_user_data['role'] != 'super_admin':
            print(f"❌ Access denied - user {current_user['email']} is not super_admin")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only super administrators can create new admin users"
            )
        
        # Validate role
        if request.role not in ['admin', 'super_admin']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role must be either 'admin' or 'super_admin'"
            )
        
        # Check if user already exists
        if request.email in MOCK_USERS:
            print(f"❌ User already exists: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists"
            )
        
        # Generate new user ID
        new_user_id = max([user['id'] for user in MOCK_USERS.values()]) + 1
        
        # Create new user
        new_user = {
            "id": new_user_id,
            "email": request.email,
            "password_hash": hash_password(request.password),
            "first_name": request.first_name,
            "last_name": request.last_name,
            "role": request.role,
            "is_active": True,
            "created_at": datetime.now().isoformat(),
            "last_login": None
        }
        
        # Add to mock database
        MOCK_USERS[request.email] = new_user
        
        # Return success response (without password hash)
        user_response = {
            "id": new_user["id"],
            "email": new_user["email"],
            "first_name": new_user["first_name"],
            "last_name": new_user["last_name"],
            "role": new_user["role"],
            "is_active": new_user["is_active"],
            "created_at": new_user["created_at"]
        }
        
        print(f"✅ New admin user created: {request.email} with role {request.role}")
        
        return {
            "success": True,
            "message": f"Admin user '{request.email}' created successfully",
            "user": user_response
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error creating admin user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create admin user"
        )

@app.get("/api/admin/users")
async def list_admin_users(current_user: dict = Depends(verify_token)):
    """List all admin users (only accessible by authenticated admins)"""
    try:
        print(f"📋 Listing admin users for: {current_user['email']}")
        
        # Return list of all users (without password hashes)
        users_list = []
        for user_data in MOCK_USERS.values():
            user_response = {
                "id": user_data["id"],
                "email": user_data["email"],
                "first_name": user_data["first_name"],
                "last_name": user_data["last_name"],
                "role": user_data["role"],
                "is_active": user_data["is_active"],
                "created_at": user_data["created_at"],
                "last_login": user_data["last_login"]
            }
            users_list.append(user_response)
        
        return {
            "success": True,
            "users": users_list,
            "total": len(users_list)
        }
        
    except Exception as e:
        print(f"❌ Error listing admin users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve admin users"
        )

# Mock conversation data (same as before)
def get_mock_conversations():
    """Return realistic mock conversation data"""
    from datetime import datetime, timedelta
    
    base_date = datetime.now()
    
    return [
        {
            "id": 1,
            "id_ses": "ses_20250925_001",
            "sid": "sys_001",
            "cid": "cid_001",
            "type": "web",
            "lang": "fil-PH",
            "user_name": "Maria Santos",
            "user_email": "maria.santos@gmail.com",
            "user_phone": "+639171234567",
            "user_purpose": "Prescription refill for hypertension medication",
            "preferred_date": "2025-09-26",
            "preferred_time": "10:00 AM",
            "dt_inserted": (base_date - timedelta(hours=2)).isoformat(),
            "archived": False,
            "inactive": False,
            "email_confirmation_sent": True,
            "user_details_extracted": True,
            "calendar_event_id": "cal_evt_001",
            "msg": [
                {"r": "1", "m": "Good morning! I need to refill my blood pressure medication."},
                {"r": "2", "m": "Hello Maria! I can help you with that. Can you provide your prescription details?"},
                {"r": "1", "m": "It's Amlodipine 5mg, I take it once daily."},
                {"r": "2", "m": "Thank you. I'll help you schedule a consultation for prescription renewal."}
            ]
        },
        {
            "id": 2,
            "id_ses": "ses_20250925_002",
            "sid": "sys_002",
            "type": "phone",
            "lang": "fil-PH",
            "user_name": "Juan Dela Cruz",
            "user_email": "juan.delacruz@yahoo.com",
            "user_phone": "+639171234568",
            "user_purpose": "Diabetes consultation",
            "dt_inserted": (base_date - timedelta(hours=4)).isoformat(),
            "archived": False,
            "inactive": False,
            "email_confirmation_sent": False,
            "user_details_extracted": True,
            "msg": [
                {"r": "1", "m": "Kailangan ko ng consultation para sa diabetes ko."},
                {"r": "2", "m": "Kumusta po kayo? Ano pong mga symptoms na nararanasan ninyo?"}
            ]
        }
        # Add more mock data as needed...
    ]

# Protected endpoints (require authentication)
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
    print(f"📋 Getting conversations for authenticated user: {user['email']}")
    
    conversations = get_mock_conversations()
    
    return {
        "success": True,
        "conversations": conversations[:limit],
        "total": len(conversations),
        "page": page,
        "limit": limit,
        "pages": (len(conversations) + limit - 1) // limit,
        "note": "Using mock data - authentication successful"
    }

@app.get("/api/analytics/dashboard")
async def get_dashboard_analytics(user: dict = Depends(verify_token)):
    """Get dashboard analytics (protected endpoint)"""
    print(f"📊 Getting analytics for authenticated user: {user['email']}")
    
    return {
        "total_conversations": 342,
        "today_conversations": 28,
        "total_appointments": 156,
        "avg_response_time": "2.1m",
        "resolution_rate": "95.8%",
        "active_chats": 12,
        "completed_today": 24,
        "pending_responses": 4,
        "note": "Mock analytics data - authentication successful"
    }

if __name__ == "__main__":
    print("🚀 Starting InstaMed CMS API Server with Simple Authentication")
    print("📱 API Documentation: http://localhost:8003/docs")
    print("🔐 Authentication: JWT tokens required for protected endpoints")
    print("👤 Demo Login: admin@instamed.com / Admin@2025!")
    print("=" * 60)
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8003,
        log_level="info"
    )