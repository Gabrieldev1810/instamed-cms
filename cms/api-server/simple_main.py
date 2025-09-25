from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from datetime import datetime
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the parent directory to sys.path to import database functions
parent_dir = os.path.join(os.path.dirname(__file__), '..', '..')
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    # Import from the main database.py in the parent directory
    import importlib.util
    db_spec = importlib.util.spec_from_file_location("main_database", os.path.join(parent_dir, "database.py"))
    main_database = importlib.util.module_from_spec(db_spec)
    db_spec.loader.exec_module(main_database)
    
    get_db_connection = main_database.get_db_connection
    test_db_connection = main_database.test_db_connection
    DATABASE_AVAILABLE = True
    print("✅ Main database module imported successfully")
except ImportError as e:
    DATABASE_AVAILABLE = False
    print(f"⚠️  Main database module not available: {e}")
except Exception as e:
    DATABASE_AVAILABLE = False
    print(f"⚠️  Error importing main database module: {e}")

# Simple FastAPI app with real database integration
app = FastAPI(
    title="InstaMed CMS API - Enhanced",
    description="Enhanced API for InstaMed CMS with real database integration",
    version="1.0.0"
)

@app.on_event("startup")
async def startup_event():
    """Test database connection on startup"""
    global DATABASE_AVAILABLE
    if DATABASE_AVAILABLE:
        try:
            connection = get_db_connection()
            if connection:
                connection.close()
                print("✅ Database connection successful!")
            else:
                print("❌ Database connection failed!")
                DATABASE_AVAILABLE = False
        except Exception as e:
            print(f"❌ Database connection error: {e}")
            DATABASE_AVAILABLE = False
    else:
        print("⚠️  Database not available - using mock data only")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock data
def get_mock_conversations():
    """Return realistic mock conversation data based on InstaMed structure"""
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
            "r_sid": "recording_001",
            "r_url": "https://recordings.instamed.com/001",
            "tr_text": "Patient requested prescription refill for Amlodipine 5mg. Appointment scheduled for tomorrow 10 AM.",
            "msg": [
                {"r": "1", "m": "Good morning po. Kailangan ko po ng refill para sa blood pressure medication ko."},
                {"r": "2", "m": "Good morning! I'll be happy to help you with your prescription refill. May I have your name and the medication you need?"},
                {"r": "1", "m": "Maria Santos po. Amlodipine 5mg po ang medication ko."},
                {"r": "2", "m": "Thank you, Maria. I can help you schedule an appointment for your prescription refill. When would be convenient for you?"},
                {"r": "1", "m": "Bukas po sana, mga 10 AM if available."},
                {"r": "2", "m": "Perfect! I have an opening tomorrow at 10:00 AM. I'll send you a confirmation email with the details."}
            ]
        },
        {
            "id": 2,
            "id_ses": "ses_20250925_002",
            "sid": "sys_002",
            "cid": "cid_002",
            "type": "phone",
            "lang": "en-US",
            "user_name": "John Rodriguez",
            "user_email": "j.rodriguez@yahoo.com",
            "user_phone": "+639280987654",
            "user_purpose": "New patient consultation for diabetes management",
            "preferred_date": "2025-09-27",
            "preferred_time": "2:00 PM",
            "dt_inserted": (base_date - timedelta(hours=5)).isoformat(),
            "archived": False,
            "inactive": False,
            "email_confirmation_sent": False,
            "user_details_extracted": True,
            "calendar_event_id": None,
            "r_sid": "recording_002",
            "r_url": "https://recordings.instamed.com/002",
            "tr_text": "New patient inquiry for diabetes management consultation. Call scheduled for Friday 2 PM.",
            "msg": [
                {"r": "1", "m": "Hi, I'm a new patient and I need help managing my diabetes."},
                {"r": "2", "m": "Hello John! Welcome to InstaMed. I'd be happy to help you with diabetes management. Could you tell me more about your current situation?"},
                {"r": "1", "m": "I was recently diagnosed with Type 2 diabetes and my doctor said I should monitor my blood sugar more carefully."},
                {"r": "2", "m": "I understand. Our specialists can definitely help you with a comprehensive diabetes management plan. Would you like to schedule a consultation?"},
                {"r": "1", "m": "Yes, that would be great. When are you available?"},
                {"r": "2", "m": "I can schedule you for Friday at 2:00 PM. Does that work for you?"},
                {"r": "1", "m": "Perfect, yes. Thank you so much."}
            ]
        },
        {
            "id": 3,
            "id_ses": "ses_20250924_003",
            "sid": "sys_003",
            "cid": "cid_003",
            "type": "web",
            "lang": "fil-PH",
            "user_name": "Ana Dela Cruz",
            "user_email": "ana.delacruz@gmail.com",
            "user_phone": "+639175555678",
            "user_purpose": "Follow-up appointment for medication side effects",
            "preferred_date": "2025-09-25",
            "preferred_time": "3:00 PM",
            "dt_inserted": (base_date - timedelta(days=1)).isoformat(),
            "archived": True,
            "inactive": False,
            "email_confirmation_sent": True,
            "user_details_extracted": True,
            "calendar_event_id": "cal_evt_003",
            "r_sid": "recording_003",
            "r_url": "https://recordings.instamed.com/003",
            "tr_text": "Patient reported side effects from new medication. Follow-up appointment completed successfully.",
            "msg": [
                {"r": "1", "m": "Hello po, may side effects ako sa new medication na binigay sakin last week."},
                {"r": "2", "m": "I'm sorry to hear about the side effects, Ana. Can you describe what you're experiencing?"},
                {"r": "1", "m": "Nahihilo po ako and may nausea. Hindi ko po kaya."},
                {"r": "2", "m": "Those are concerning symptoms. Let me schedule you for an immediate follow-up so we can adjust your medication."},
                {"r": "1", "m": "Thank you po. Kailan po pwede?"},
                {"r": "2", "m": "I can fit you in today at 3:00 PM. Our doctor will review your medication and make the necessary adjustments."}
            ]
        },
        {
            "id": 4,
            "id_ses": "ses_20250924_004",
            "sid": "sys_004",
            "cid": "cid_004",
            "type": "web",
            "lang": "en-US",
            "user_name": "Michael Chen",
            "user_email": "m.chen@outlook.com",
            "user_phone": "+639162223333",
            "user_purpose": "Annual physical examination booking",
            "preferred_date": "2025-10-01",
            "preferred_time": "9:00 AM",
            "dt_inserted": (base_date - timedelta(days=1, hours=3)).isoformat(),
            "archived": False,
            "inactive": False,
            "email_confirmation_sent": True,
            "user_details_extracted": True,
            "calendar_event_id": "cal_evt_004",
            "r_sid": None,
            "r_url": None,
            "tr_text": "Annual physical examination scheduled for next week. Standard health checkup package requested.",
            "msg": [
                {"r": "1", "m": "I'd like to schedule my annual physical examination."},
                {"r": "2", "m": "Certainly! I can help you book your annual physical. Do you have any specific concerns or is this a routine checkup?"},
                {"r": "1", "m": "Just a routine checkup. It's been about a year since my last physical."},
                {"r": "2", "m": "Perfect. Our comprehensive physical examination includes blood work, vital signs, and consultation with our physician. When would you prefer to come in?"},
                {"r": "1", "m": "Next week would be ideal, preferably in the morning."},
                {"r": "2", "m": "I have availability on October 1st at 9:00 AM. Would that work for you?"},
                {"r": "1", "m": "That's perfect. Please book it."}
            ]
        },
        {
            "id": 5,
            "id_ses": "ses_20250923_005",
            "sid": "sys_005",
            "cid": "cid_005",
            "type": "phone",
            "lang": "fil-PH",
            "user_name": "Rosa Morales",
            "user_email": "rosa.morales@gmail.com",
            "user_phone": "+639181112222",
            "user_purpose": "Emergency prescription for asthma inhaler",
            "preferred_date": "2025-09-23",
            "preferred_time": "ASAP",
            "dt_inserted": (base_date - timedelta(days=2)).isoformat(),
            "archived": True,
            "inactive": False,
            "email_confirmation_sent": True,
            "user_details_extracted": True,
            "calendar_event_id": "cal_evt_005",
            "r_sid": "recording_005",
            "r_url": "https://recordings.instamed.com/005",
            "tr_text": "Emergency prescription request for asthma inhaler. Same-day appointment provided and medication dispensed.",
            "msg": [
                {"r": "1", "m": "Emergency po! Naubusan ako ng inhaler and may asthma attack ako."},
                {"r": "2", "m": "This is an emergency situation. I'm prioritizing your call. Can you confirm your name and current medication?"},
                {"r": "1", "m": "Rosa Morales po. Ventolin inhaler ang gamit ko."},
                {"r": "2", "m": "Understood, Rosa. I'm scheduling you for an immediate consultation today. Can you come in within the next hour?"},
                {"r": "1", "m": "Yes po, oo. Pupunta ako agad."},
                {"r": "2", "m": "Perfect. I'm also calling ahead to have your prescription ready. Please come to our clinic immediately."}
            ]
        }
    ]

def get_mock_analytics():
    """Return realistic mock analytics data based on InstaMed operations"""
    from datetime import datetime, timedelta
    
    base_date = datetime.now()
    
    return {
        "total_conversations": 342,
        "today_conversations": 12,
        "total_appointments": 298,
        "avg_response_time": "1.8m",
        "resolution_rate": "87.4%"
    }

def get_real_conversations_from_db():
    """Get real conversations from the database"""
    if not DATABASE_AVAILABLE:
        print("⚠️  Database not available, falling back to mock data")
        return get_mock_conversations()
    
    try:
        print("🔍 Attempting to fetch real conversations from database...")
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get conversations from chat table
        cursor.execute("""
            SELECT id, id_ses, sid, cid, type, lang, msg, r_sid, r_url, tr_text,
                   user_name, user_email, user_phone, user_purpose, preferred_date, 
                   preferred_time, dt_inserted, archived, inactive, 
                   email_confirmation_sent, user_details_extracted, calendar_event_id
            FROM chat 
            WHERE inactive = FALSE 
            ORDER BY dt_inserted DESC 
            LIMIT 100
        """)
        
        rows = cursor.fetchall()
        
        if not rows:
            print("📝 No conversations found in database, using mock data")
            return get_mock_conversations()
        
        conversations = []
        for row in rows:
            conversation = {
                "id": row[0],
                "id_ses": row[1],
                "sid": row[2],
                "cid": row[3],
                "type": row[4] or "web",
                "lang": row[5] or "fil-PH",
                "user_name": row[10] or f"User {row[0]}",
                "user_email": row[11] or f"user{row[0]}@example.com",
                "user_phone": row[12] or "+639171234567",
                "user_purpose": row[13] or "Medical consultation",
                "preferred_date": row[14] or datetime.now().strftime("%Y-%m-%d"),
                "preferred_time": row[15] or "10:00 AM",
                "dt_inserted": row[16].isoformat() if row[16] else datetime.now().isoformat(),
                "archived": bool(row[17]) if row[17] is not None else False,
                "inactive": bool(row[18]) if row[18] is not None else False,
                "email_confirmation_sent": bool(row[19]) if row[19] is not None else False,
                "user_details_extracted": bool(row[20]) if row[20] is not None else False,
                "calendar_event_id": row[21],
                "r_sid": row[7],
                "r_url": row[8],
                "tr_text": row[9] or "Consultation completed successfully",
                "msg": []
            }
            
            # Parse JSON message if available
            if row[6]:  # msg field
                try:
                    import json
                    conversation["msg"] = json.loads(row[6]) if isinstance(row[6], str) else row[6]
                except:
                    conversation["msg"] = []
            
            conversations.append(conversation)
        
        cursor.close()
        conn.close()
        
        print(f"✅ Successfully fetched {len(conversations)} real conversations from database")
        return conversations
        
    except Exception as e:
        print(f"❌ Error fetching real conversations: {e}")
        print("📝 Falling back to mock data")
        return get_mock_conversations()

# Authentication models and endpoints
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta

# JWT Configuration
JWT_SECRET_KEY = "cf0349f3f0c8176b92d3887f7a203812ae208388399361494ea6dfaa5d7c3b6d"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

def create_access_token(data: dict):
    """Create JWT access token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def verify_access_token(token: str):
    """Verify JWT access token"""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.JWTError:
        return None

class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    token: str = None
    user: dict = None

# Simple authentication endpoints
@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """Simple login endpoint with JWT authentication"""
    
    # Mock authentication - accept any email/password combination
    # For demo purposes, we'll check for specific demo credentials
    if request.email == "admin@instamed.com" and request.password == "Admin@2025!":
        
        user_data = {
            "id": 1,
            "email": request.email,
            "first_name": "Admin",
            "last_name": "User",
            "role": "super_admin",
            "full_name": "Admin User"
        }
        
        # Create JWT token with user data
        token_data = {
            "sub": request.email,
            "user_id": user_data["id"],
            "role": user_data["role"],
            "full_name": user_data["full_name"]
        }
        access_token = create_access_token(token_data)
        
        return LoginResponse(
            success=True,
            message="Login successful",
            token=access_token,
            user=user_data
        )
    else:
        return LoginResponse(
            success=False,
            message="Invalid email or password"
        )

@app.post("/api/auth/verify")
async def verify_token(token: dict):
    """Verify JWT token endpoint"""
    try:
        token_str = token.get("token")
        if not token_str:
            return {"valid": False, "message": "No token provided"}
        
        payload = verify_access_token(token_str)
        if payload:
            user_data = {
                "id": payload.get("user_id", 1),
                "email": payload.get("sub"),
                "first_name": "Admin",
                "last_name": "User", 
                "role": payload.get("role", "admin"),
                "full_name": payload.get("full_name", "Admin User")
            }
            return {"valid": True, "user": user_data}
        else:
            return {"valid": False, "message": "Invalid or expired token"}
    except Exception as e:
        return {"valid": False, "message": str(e)}

# Health endpoint
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "InstaMed CMS API is running",
        "version": "1.0.0-simple",
        "database": {
            "available": False,
            "engine_status": "mock_data_mode",
            "database_url": "using_mock_data"
        },
        "timestamp": datetime.now().isoformat()
    }

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "InstaMed CMS API - Simple Mode",
        "docs_url": "/docs",
        "health_check": "/api/health"
    }

# Conversations endpoint
@app.get("/api/conversations")
async def get_conversations(
    page: int = 1,
    limit: int = 20,
    search: str = None,
    type: str = None,
    archived: bool = None
):
    print(f"📝 API Request: page={page}, limit={limit}, search={search}, type={type}, archived={archived}")
    
    # Try to get real conversations from database first, fallback to mock data
    conversations = get_real_conversations_from_db()
    
    # Apply basic filtering
    if search:
        search_lower = search.lower()
        conversations = [
            conv for conv in conversations 
            if (search_lower in conv.get("user_name", "").lower() or 
                search_lower in conv.get("user_email", "").lower() or 
                search_lower in conv.get("user_purpose", "").lower())
        ]
    
    if type:
        conversations = [conv for conv in conversations if conv.get("type") == type]
    
    if archived is not None:
        conversations = [conv for conv in conversations if conv.get("archived") == archived]
    
    total = len(conversations)
    
    # Apply pagination
    offset = (page - 1) * limit
    paginated_conversations = conversations[offset:offset + limit]
    
    # Transform the data to match the expected frontend format
    formatted_conversations = []
    for conv in paginated_conversations:
        formatted_conversations.append({
            "id": conv["id"],
            "user": conv["user_name"],
            "sessionId": conv["id_ses"],
            "message": conv["user_purpose"],
            "response": conv.get("tr_text", "Consultation completed successfully"),
            "timestamp": conv["dt_inserted"],
            "created_at": conv["dt_inserted"],
            "sentiment": "neutral",
            "category": "general",
            "tags": []
        })
    
    result = {
        "success": True,
        "data": formatted_conversations,
        "pagination": {
            "current_page": page,
            "total_pages": (total + limit - 1) // limit,
            "total_count": total,
            "limit": limit
        }
    }
    
    print(f"✅ Returning {len(formatted_conversations)} conversations out of {total} total")
    return result

# Analytics endpoint
@app.get("/api/analytics/dashboard")
async def get_dashboard_analytics():
    print("📈 Dashboard analytics requested")
    analytics = get_mock_analytics()
    print(f"✅ Returning analytics: {analytics}")
    return analytics

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)