from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from database import get_db, Chat
from schemas import ConversationResponse, ConversationList, ConversationDetail
from auth import verify_token

router = APIRouter()

# Mock data for when database is unavailable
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

@router.get("/", response_model=ConversationList)
async def get_conversations(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search in user name, email, or purpose"),
    type: Optional[str] = Query(None, description="Filter by conversation type (web/phone)"),
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    archived: Optional[bool] = Query(None, description="Filter by archived status"),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of conversations with optional filtering
    """
    # If database is not available, return mock data
    if db is None:
        print("📝 Database unavailable - returning mock data")
        mock_conversations = get_mock_conversations()
        
        # Apply basic filtering to mock data
        filtered_conversations = mock_conversations
        
        if search:
            search_lower = search.lower()
            filtered_conversations = [
                conv for conv in filtered_conversations 
                if (search_lower in conv.get("user_name", "").lower() or 
                    search_lower in conv.get("user_email", "").lower() or 
                    search_lower in conv.get("user_purpose", "").lower())
            ]
        
        if type:
            filtered_conversations = [conv for conv in filtered_conversations if conv.get("type") == type]
        
        if archived is not None:
            filtered_conversations = [conv for conv in filtered_conversations if conv.get("archived") == archived]
        
        total = len(filtered_conversations)
        
        # Apply pagination to mock data
        offset = (page - 1) * limit
        paginated_conversations = filtered_conversations[offset:offset + limit]
        
        return ConversationList(
            conversations=paginated_conversations,
            total=total,
            page=page,
            limit=limit,
            total_pages=(total + limit - 1) // limit
        )
    
    # Original database logic
    try:
        # Start with base query
        query = db.query(Chat)
        
        # Apply filters
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                (Chat.user_name.ilike(search_filter)) |
                (Chat.user_email.ilike(search_filter)) |
                (Chat.user_purpose.ilike(search_filter))
            )
        
        if type:
            query = query.filter(Chat.type == type)
            
        if archived is not None:
            query = query.filter(Chat.archived == archived)
            
        if date_from:
            try:
                date_from_obj = datetime.strptime(date_from, "%Y-%m-%d")
                query = query.filter(Chat.dt_inserted >= date_from_obj)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid date_from format. Use YYYY-MM-DD")
                raise HTTPException(status_code=400, detail="Invalid date_from format. Use YYYY-MM-DD")
                
        if date_to:
            try:
                date_to_obj = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
                query = query.filter(Chat.dt_inserted < date_to_obj)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid date_to format. Use YYYY-MM-DD")
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * limit
        conversations = query.order_by(Chat.dt_inserted.desc()).offset(offset).limit(limit).all()
        
        return ConversationList(
            conversations=conversations,
            total=total,
            page=page,
            limit=limit,
            total_pages=(total + limit - 1) // limit
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(verify_token)
):
    """
    Get detailed information about a specific conversation
    """
    conversation = db.query(Chat).filter(Chat.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return conversation

@router.put("/{conversation_id}/archive")
async def archive_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(verify_token)
):
    """
    Archive a conversation
    """
    conversation = db.query(Chat).filter(Chat.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    conversation.archived = True
    conversation.dt_archived = datetime.now()
    
    try:
        db.commit()
        return {"message": "Conversation archived successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error archiving conversation: {str(e)}")

@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(verify_token)
):
    """
    Delete a conversation (soft delete)
    """
    conversation = db.query(Chat).filter(Chat.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    conversation.inactive = True
    conversation.dt_deleted = datetime.now()
    
    try:
        db.commit()
        return {"message": "Conversation deleted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error deleting conversation: {str(e)}")

@router.get("/search/")
async def search_conversations(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Maximum results"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(verify_token)
):
    """
    Search conversations by user details or content
    """
    search_filter = f"%{q}%"
    
    conversations = db.query(Chat).filter(
        (Chat.user_name.ilike(search_filter)) |
        (Chat.user_email.ilike(search_filter)) |
        (Chat.user_purpose.ilike(search_filter)) |
        (Chat.tr_text.ilike(search_filter))
    ).filter(Chat.inactive == False).limit(limit).all()
    
    return {
        "query": q,
        "results": conversations,
        "count": len(conversations)
    }