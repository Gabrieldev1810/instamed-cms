from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from datetime import datetime

# Base schemas
class ConversationBase(BaseModel):
    id_ses: str
    sid: str
    cid: Optional[str] = None
    type: str
    lang: str = "fil-PH"
    user_name: Optional[str] = None
    user_phone: Optional[str] = None
    user_email: Optional[str] = None
    user_purpose: Optional[str] = None
    preferred_date: Optional[str] = None
    preferred_time: Optional[str] = None

class ConversationResponse(ConversationBase):
    id: int
    dt_inserted: datetime
    archived: bool = False
    inactive: bool = False
    email_confirmation_sent: bool = False
    user_details_extracted: bool = False
    
    class Config:
        from_attributes = True

class ConversationDetail(ConversationResponse):
    msg: List[Dict[str, Any]] = []
    r_sid: Optional[str] = None
    r_url: Optional[str] = None
    tr_text: Optional[str] = None
    dt_deleted: Optional[datetime] = None
    dt_archived: Optional[datetime] = None
    calendar_event_id: Optional[str] = None

class ConversationList(BaseModel):
    conversations: List[ConversationResponse]
    total: int
    page: int
    limit: int
    total_pages: int

# Analytics schemas
class DashboardStats(BaseModel):
    total_conversations: int
    today_conversations: int
    total_appointments: int
    pending_appointments: int
    success_rate: float
    popular_services: List[Dict[str, Any]]

class ConversationTrends(BaseModel):
    dates: List[str]
    counts: List[int]
    types: Dict[str, int]

class ServiceStats(BaseModel):
    service_type: str
    count: int
    percentage: float

# Authentication schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class User(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = False

class UserInDB(User):
    hashed_password: str

class UserLogin(BaseModel):
    username: str
    password: str