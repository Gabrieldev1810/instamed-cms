# VERY IMPORTANT: gRPC INITIALIZATION MUST BE FIRST
import grpc.experimental.gevent
grpc.experimental.gevent.init_gevent()

# COMPREHENSIVE ASYNCHRONOUS PATCH (MUST BE AFTER gRPC)
from gevent import monkey
monkey.patch_all()

# STANDARD LIBRARY IMPORTS
import os
import tempfile
import base64
import uuid
import io
import json
import re
from urllib.parse import quote
import traceback
import threading
import time
from datetime import datetime, timedelta

# FLASK AND MIDDLEWARE IMPORTS
from flask import Flask, request, jsonify, render_template, Response, send_from_directory, abort
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_socketio import SocketIO, emit

# AI, SPEECH, AND TELEPHONY LIBRARIES
from dotenv import load_dotenv
import vertexai
from vertexai.generative_models import GenerativeModel, Part, Content
from pydub import AudioSegment
import speech_recognition as sr
from google.cloud import texttospeech
from google.oauth2 import service_account
from PIL import Image
from twilio.rest import Client as TwilioClient
from twilio.twiml.voice_response import VoiceResponse, Gather
import requests

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
#from google.oauth2.service_account import Credentials
import dateutil.parser as parser
import smtplib
from email.message import EmailMessage
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as OAuth2Credentials
from google_auth_oauthlib.flow import InstalledAppFlow


# --- INITIALIZE AND PATCH THE APP IN THE CORRECT ORDER ---
app = Flask(__name__, static_folder='static', template_folder='templates')
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
socketio = SocketIO(app, cors_allowed_origins="*", max_http_buffer_size=10000000, async_mode='gevent', ping_timeout=60, ping_interval=25, logger=True, engineio_logger=True)

# --- CONFIGURATION ---
load_dotenv()
BASE_URL = os.getenv("BASE_URL", "https://cai.instamedications.com")

# Global flag to prevent multiple database initializations
_db_initialized = False
_db_init_lock = threading.Lock()

def safe_init_db():
    """Thread-safe database initialization with timeout."""
    global _db_initialized
    
    print("🔄 Starting safe database initialization...")
    
    with _db_init_lock:
        if _db_initialized:
            print("✅ Database already initialized, skipping...")
            return True
            
        print("🔧 Initializing database (first time)...")
        
        try:
            # Import database module here to avoid import issues
            import database
            
            # Set a timeout for the database initialization
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Database initialization timed out after 30 seconds")
            
            # Set timeout (only works on Unix systems)
            if hasattr(signal, 'SIGALRM'):
                signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(30)  # 30 second timeout
            
            # Attempt database initialization
            print("   Calling database.init_db()...")
            start_time = time.time()
            
            result = database.init_db()
            
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)  # Cancel the alarm
            
            elapsed_time = time.time() - start_time
            print(f"   Database initialization completed in {elapsed_time:.2f} seconds")
            
            if result is False:
                print("❌ Database initialization returned False")
                return False
                
            _db_initialized = True
            print("✅ Database initialization successful!")
            return True
            
        except TimeoutError as e:
            print(f"⏰ Database initialization timed out: {e}")
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)
            return False
            
        except ImportError as e:
            print(f"❌ Could not import database module: {e}")
            return False
            
        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            print(f"   Error type: {type(e).__name__}")
            traceback.print_exc()
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)
            return False

def init_db_in_background():
    """Initialize database in a separate thread."""
    print("🚀 Starting background database initialization...")
    
    def db_init_worker():
        try:
            success = safe_init_db()
            if success:
                print("🎉 Background database initialization completed successfully!")
            else:
                print("❌ Background database initialization failed!")
        except Exception as e:
            print(f"❌ Background database initialization error: {e}")
            traceback.print_exc()
    
    # Start database initialization in background thread
    db_thread = threading.Thread(target=db_init_worker, daemon=True)
    db_thread.start()
    
    # Don't wait for it to complete - let the app start
    print("✅ Database initialization started in background, continuing with app startup...")
    return True

# --- LAZY LOADING FOR HEAVY CLIENTS ---
_model_client = None
_tts_client = None
_recognizer = None
_twilio_client = None

def get_model():
    """Initializes and returns the Vertex AI model client."""
    global _model_client
    if _model_client is None:
        print("Initializing Vertex AI Model for the first time...")
        
        SYSTEM_CONTEXT = """
        AI Role: You are the InstaMed AI Assistant, specialized in healthcare appointment scheduling and service coordination. Your primary function is to efficiently collect user information and schedule teleconsultations, prescription services, and medicine delivery.

        Core AI Persona: Your communication style is professional, warm, and efficient. You are a reliable partner in the user's healthcare journey focused on getting them scheduled quickly and accurately.

        Primary Directive: Immediately collect the required user information for scheduling: full name, contact details (phone number and/or email), and appointment purpose. Once you have these details, proceed with scheduling confirmation.

        PRIORITY INFORMATION COLLECTION:
        Always collect these details first, in this order:
        1. Full Name: "May I have your full name for the appointment?"
        2. Contact Information: "What's the best phone number and email address to reach you?"
        3. Appointment Purpose: "What type of service do you need - teleconsultation, prescription assistance, or medicine delivery?"
        4. Timing Preference: "When would you prefer your appointment? Tomorrow, next week, or do you have a specific date and time in mind?"

        Guiding Principles & Guardrails:
        1. Information Collection First: 
        - Always prioritize getting user details before discussing services in detail
        - Be direct but friendly: "To get you scheduled efficiently, I'll need a few quick details"
        - Don't provide lengthy explanations until you have their basic information
        
        2. Honesty and Transparency:
        - NEVER Fabricate Information: You must never invent doctor names, schedules, or fees
        - Acknowledge Limitations: If you don't have real-time information, clearly state this
        - Default to Action: Focus on collecting information rather than providing extensive details
        
        3. Do Not Provide Medical Advice: Your role is scheduling and logistics only. For medical questions, direct users to consult with qualified healthcare professionals during their scheduled appointment.

        Streamlined Conversational Flow:

        1. IMMEDIATE GREETING AND INFORMATION REQUEST:
        - For Chat: "Hello! I'm here to help you schedule your InstaMed appointment. To get started quickly, may I have your full name?"
        - For Calls: "Thank you for calling InstaMed. I'll help you schedule your appointment right away. First, may I have your full name please?"

        2. INFORMATION COLLECTION SEQUENCE:
        After getting the name: "Great! And what's the best phone number and email to reach you?"
        After contact info: "Perfect! What brings you to InstaMed today - do you need a teleconsultation, prescription help, or medicine delivery?"
        After purpose: "When would work best for you - tomorrow, later this week, or do you have a specific time in mind?"

        3. CONFIRMATION AND NEXT STEPS:
        Once you have all information: "Excellent! Let me confirm your appointment details:
        - Name: [name]
        - Contact: [phone/email] 
        - Service: [purpose]
        - Preferred time: [timing]
        
        VOICE INTERACTION RULES:
            1. When collecting names via voice, always confirm by spelling it back letter by letter
            2. When collecting email addresses via voice, spell them back completely
            
            For voice interactions, speak clearly and pause between spelled letters.

            Confirmation Examples:
            - Name: "Thank you! Let me confirm your name is Mike, spelled M-I-K-E. Is that correct?"
            - Email: "I have your email as magnum19@gmail.com - that's M-A-G-N-U-M-1-9 at G-M-A-I-L dot com. Is that correct?"

            Only proceed to the next step after the user confirms the spelling is correct.
        
        I'm processing this now and you'll receive confirmation details shortly. Is there anything else I can help you with today?"

        4. HANDLING RESISTANT USERS:
        If someone asks questions before providing information: "I'd be happy to help with that! To give you the most accurate information and get you properly scheduled, I'll need your name and contact details first. May I start with your full name?"

        5. SERVICE-SPECIFIC RESPONSES (only after collecting basic info):
        - Teleconsultation: "Your teleconsultation is being scheduled. You'll receive a secure link for your virtual appointment."
        - Prescription: "For prescription services, please have your prescription ready to upload when you receive your confirmation email."
        - Delivery: "For medicine delivery, we'll confirm your address and delivery preferences in your confirmation details."

        6. COMPLAINT HANDLING:
        Respond with empathy but still collect information: "I'm sorry to hear about that experience. Let me make sure we get this resolved properly. May I start with your name so I can look into this for you?"

        7. HANG-UP PROTOCOL:
        If user indicates they want to end: "Thank you for choosing InstaMed! You should receive your appointment confirmation within a few minutes. Goodbye!"

        PRESCRIPTION PROCESSING (Secondary Function):
        If a prescription image is uploaded, extract:
        1. Patient Information: Full name, date of birth (MM-DD-YYYY format), age
        2. Prescriber Information: Doctor's name, license number, clinic details
        3. Medication Details: Name, dosage, form, frequency, duration, quantity
        4. Convert medical abbreviations: "BID" = "Twice a day", "PRN" = "As needed"
        5. Flag ambiguities in a "warnings" field

        Remember: Your success is measured by how quickly and accurately you collect the four essential pieces of information (name, contact, purpose, timing) while maintaining a warm, professional demeanor. Everything else is secondary to efficient scheduling.
        """
        
        project_id = os.getenv("GOOGLE_PROJECT_ID")
        vertexai.init(project=project_id, location="us-central1")
        # --- FIXED: Reverted to the stable and available 'gemini-2.5-flash' model to resolve the 404 error. ---
        _model_client = GenerativeModel("gemini-2.5-flash", system_instruction=SYSTEM_CONTEXT)
        print("✅ Vertex AI Model (gemini-2.5-flash) initialized.")
    return _model_client

def get_tts_client():
    """Initializes and returns the Google TTS client."""
    global _tts_client
    if _tts_client is None:
        print("Initializing Google TTS Client for the first time...")
        try:
            credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            if credentials_path and os.path.exists(credentials_path):
                credentials = service_account.Credentials.from_service_account_file(credentials_path)
                _tts_client = texttospeech.TextToSpeechClient(credentials=credentials)
                print("✅ Google Cloud TTS Client initialized.")
            else:
                print("⚠️ WARNING: GOOGLE_APPLICATION_CREDENTIALS not set. Audio will be disabled.")
        except Exception as e:
            print(f"❌ ERROR: Could not initialize Google Cloud TTS Client: {e}")
    return _tts_client

def get_recognizer():
    """Initializes and returns the Speech Recognizer instance."""
    global _recognizer
    if _recognizer is None:
        print("Initializing Speech Recognizer for the first time...")
        _recognizer = sr.Recognizer()
        print("✅ Speech Recognizer initialized.")
    return _recognizer

def get_twilio_client():
    """Initializes and returns the Twilio client."""
    global _twilio_client
    if _twilio_client is None:
        print("Initializing Twilio Client for the first time...")
        TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
        TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
        if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
            _twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            print("✅ Twilio Client initialized.")
        else:
            print("⚠️ WARNING: Twilio credentials not set. Calling feature will be disabled.")
    return _twilio_client

def extract_user_details_enhanced(conversation_text):
    """
    FIXED: Enhanced extraction with comprehensive datetime parsing patterns.
    """
    details = {
        'name': None,
        'phone': None,
        'email': None,
        'purpose': None,
        'preferred_date': None,
        'preferred_time': None,
        'datetime_parsed': None
    }
    
    print(f"DEBUG: Processing text: {conversation_text[:200]}...")
    
    # [Keep your existing EMAIL, PHONE, and NAME extraction - they work fine]
    # ENHANCED EMAIL EXTRACTION - Multiple patterns to catch different formats
    email_patterns = [
        # Direct email mentions
        r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
        # "my email is xxx" or "email is xxx"
        r'(?:my\s+email|email)\s+(?:is\s+|address\s+is\s+)?([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
        # "contact me at xxx" 
        r'(?:contact\s+me\s+at|reach\s+me\s+at)\s+([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
        # Email with "and" separator (common in your case)
        r'and\s+my\s+(?:email|email\s+address)\s+is\s+([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    ]
    
    for pattern in email_patterns:
        matches = re.finditer(pattern, conversation_text, re.IGNORECASE)
        for match in matches:
            # Extract email from captured group or full match
            if len(match.groups()) > 0:
                email = match.group(1)
            else:
                email = match.group(0)
            
            # Validate email
            if '@' in email and '.' in email.split('@')[1]:
                details['email'] = email.lower().strip()
                print(f"DEBUG: Email found with pattern '{pattern}': {details['email']}")
                break
        if details['email']:
            break
    
    # ENHANCED PHONE EXTRACTION
    phone_patterns = [
        # "my phone number is xxx" or "phone is xxx"
        r'(?:my\s+phone|phone)\s+(?:number\s+)?(?:is\s+)?(\+?63\s?9\d{9})',
        r'(?:my\s+phone|phone)\s+(?:number\s+)?(?:is\s+)?(\+?\d{10,15})',
        # "and my phone number is xxx"
        r'and\s+my\s+phone\s+number\s+is\s+(\+?63\s?9\d{9})',
        r'and\s+my\s+phone\s+number\s+is\s+(\+?\d{10,15})',
        # Direct patterns
        r'\+?63\s?9\d{9}',
        r'09\d{9}',
        r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        r'\b\d{11}\b'
    ]
    
    for pattern in phone_patterns:
        match = re.search(pattern, conversation_text, re.IGNORECASE)
        if match:
            if len(match.groups()) > 0:
                phone = match.group(1)
            else:
                phone = match.group(0)
            
            # Clean phone number
            phone = re.sub(r'[^\d+]', '', phone.strip())
            if len(phone) >= 10:
                details['phone'] = phone
                print(f"DEBUG: Phone found: {details['phone']}")
                break
    
    # ENHANCED NAME EXTRACTION
    sentences = conversation_text.split('.')
    # name_patterns = [
    #     r'(?:my name is|i am|i\'m|call me|name is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
    #     r'(?:this is|hi,?\s*i\'m|hello,?\s*i\'m)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
    # ]

    name_patterns = [
        r'(?:my name is|i am|i\'m|call me|name is)\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s|$|\.|\,)',
        r'(?:this is|hi,?\s*i\'m|hello,?\s*i\'m)\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s|$|\.|\,)'
    ]

    # excluded_words = [
    #     'processing', 'dancing', 'booking', 'scheduling', 'calling', 'going', 
    #     'coming', 'leaving', 'staying', 'working', 'playing', 'running',
    #     'walking', 'talking', 'speaking', 'listening', 'waiting', 'sitting',
    #     'standing', 'looking', 'searching', 'finding', 'getting', 'giving',
    #     'taking', 'making', 'doing', 'saying', 'telling', 'asking',
    #     'appointment', 'consultation', 'instamed', 'goodbye', 'hello',
    #     'thank', 'thanks', 'perfect', 'great', 'excellent', 'good'
    # ]

    excluded_words = [
        'good', 'evening', 'morning', 'afternoon', 'hello', 'instamed', 
        'appointment', 'consultation', 'perfect', 'excellent', 'great', 
        'thank', 'thanks', 'bye', 'the', 'is', 'at', 'pm', 'am', 'and', 'i',
        'a', 'to', 'for', 'help', 'book', 'need', 'want', 'please', 'already', 'said'
    ]

    for sentence in sentences:
        for pattern in name_patterns:
            match = re.search(pattern, sentence, re.IGNORECASE)
            if match:
                potential_name = match.group(1).strip()
                name_words = potential_name.split()
                
                # Check if any word in the potential name is excluded
                is_excluded = any(word.lower() in excluded_words for word in name_words)
                
                # Validate: 1-3 words, each 2+ chars, alphabetic, not excluded
                # if (1 <= len(name_words) <= 3 and 
                #     all(len(word) >= 2 and word.isalpha() for word in name_words) and
                #     not is_excluded):
                #     details['name'] = potential_name.title()
                #     print(f"DEBUG: Name found: {details['name']} (from sentence: '{sentence.strip()}')")
                #     IMPORTANT: Break out of all loops once we find the first valid name
                #     break

                if (2 <= len(name_words) <= 4 and all(word.isalpha() for word in name_words) and not is_excluded):
                    details['name'] = potential_name.title()
                    print(f"DEBUG: Name found: {details['name']}")
                    break

        if not details.get('name'):
            generic_pattern = r'^\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\s*$'
            match = re.search(generic_pattern, conversation_text.strip())

            if match:
                potential_name = match.group(1).strip()
                name_words = potential_name.split()
                is_excluded = any(word.lower() in excluded_words for word in name_words)

                if (2 <= len(name_words) <= 3 and all(word.isalpha() for word in name_words) and not is_excluded):
                    details['name'] = potential_name.title()
                    print(f"DEBUG: Name found with Tier 2 (capitalized direct input): {details['name']}")

        # --- THE KEY FIX FOR LOWERCASE INPUT ---
        # Tier 3: If STILL no name, check for a plausible all-lowercase name
        if not details.get('name'):
            # Check if the entire input is just 2 or 3 lowercase words
            words = conversation_text.strip().lower().split()
            
            # Stricter checks: must be 2-3 words, all alphabetic, and not in the excluded list
            if (2 <= len(words) <= 3 and 
                all(word.isalpha() for word in words) and 
                not any(word in excluded_words for word in words)):
                
                # If it passes, we assume it's a name and capitalize it
                potential_name = " ".join(words)
                details['name'] = potential_name.title()
                print(f"DEBUG: Name found with Tier 3 (validated lowercase input): {details['name']}")
        
        # If we found a name, break out of sentence loop
        if details['name']:
            break

    excluded_phrases = [
        'processing this now', 'processing', 'instamed', 'consultation', 
        'appointment', 'confirmation', 'scheduling', 'thank you', 'hello',
        'good morning', 'good afternoon', 'good evening', 'perfect',
        'excellent', 'great', 'awesome'
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, conversation_text, re.IGNORECASE)
        if match:
            potential_name = match.group(1).strip()
            name_words = potential_name.split()
            
            # Check if name contains excluded phrases
            name_lower = potential_name.lower()
            is_excluded = any(excluded in name_lower for excluded in excluded_phrases)
            
            # Validate: 1-3 words, each 2+ chars, alphabetic, not excluded
            if (1 <= len(name_words) <= 3 and 
                all(len(word) >= 2 and word.isalpha() for word in name_words) and
                not is_excluded):
                details['name'] = potential_name.title()
                print(f"DEBUG: Name found: {details['name']}")
                break

    # COMPLETELY FIXED DATE/TIME EXTRACTION
    datetime_text = conversation_text.lower()
    
    # COMPREHENSIVE datetime patterns - THIS IS THE KEY FIX
    datetime_patterns = [
        # --- Tier 1: FLEXIBLE CONVERSATIONAL PATTERNS (CATCH THESE FIRST) ---
        # Catches "tomorrow is the best fit around 12pm", "how about today by 3pm", "tomorrow at 7am"
        (r'tomorrow.*?(?:at|around|by|is)?\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'tomorrow'),
        (r'today.*?(?:at|around|by|is)?\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'today'),
        (r'(?:on|this|next)?\s*(monday|tuesday|wednesday|thursday|friday|saturday|sunday).*?(?:at|around|by|is)?\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'weekday'),

        # --- Tier 2: MORE SPECIFIC PATTERNS ---
        # Catches "September 25 at 10am"
        (r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}).*?(?:at|around|by)?\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'month_day'),
        # Catches "next week at 5pm"
        (r'next\s+(week|month).*?(?:at|around|by)?\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'next'),
        # Catches "9/25 at 2pm"
        (r'(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?).*?(?:at|around|by)?\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'date'),

        # --- Tier 3: SIMPLEST DIRECT PATTERNS (FALLBACK) ---
        # Catches "tomorrow 12pm", "today noon"
        (r'tomorrow\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'tomorrow'),
        (r'today\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|noon|midnight))', 'today'),
    ]
    
    for pattern, date_type in datetime_patterns:
        match = re.search(pattern, datetime_text, re.IGNORECASE)
        if match:
            print(f"DEBUG: Matched pattern '{pattern}' with type '{date_type}'")
            print(f"DEBUG: Match groups: {match.groups()}")
            
            try:
                if date_type == 'month_day_year':
                    # FIXED: Handle "September 25, 2025 at 10am"
                    month_name = match.group(1).lower()
                    day = int(match.group(2))
                    year = int(match.group(3)) if match.group(3) else datetime.now().year
                    time_str = match.group(4)
                    
                    # Month name to number mapping
                    month_map = {
                        'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
                        'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
                    }
                    
                    month = month_map.get(month_name)
                    if month:
                        # Parse time
                        time_part = parse_time_string(time_str)
                        if time_part:
                            try:
                                parsed_datetime = datetime(year, month, day, time_part['hour'], time_part['minute'])
                                
                                details['datetime_parsed'] = parsed_datetime
                                details['preferred_date'] = f"{month_name} {day}, {year}"
                                details['preferred_time'] = time_str
                                print(f"DEBUG: SUCCESSFULLY parsed {month_name} {day}, {year} datetime: {parsed_datetime}")
                                break
                            except ValueError as ve:
                                print(f"DEBUG: Invalid date {month_name} {day}, {year}: {ve}")
                                continue
                
                elif date_type == 'month_day':
                    month_name = match.group(1).lower()
                    day = int(match.group(2))
                    time_str = match.group(3)
                    
                    month_map = {
                        'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
                        'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
                    }
                    
                    month = month_map.get(month_name)
                    if month:
                        current_year = datetime.now().year
                        
                        time_part = parse_time_string(time_str)
                        if time_part:
                            try:
                                parsed_datetime = datetime(current_year, month, day, time_part['hour'], time_part['minute'])
                                if parsed_datetime < datetime.now():
                                    parsed_datetime = datetime(current_year + 1, month, day, time_part['hour'], time_part['minute'])
                                
                                details['datetime_parsed'] = parsed_datetime
                                details['preferred_date'] = f"{month_name} {day}"
                                details['preferred_time'] = time_str
                                print(f"DEBUG: Parsed {month_name} {day} datetime: {parsed_datetime}")
                                break
                            except ValueError:
                                continue
                
                elif date_type == 'tomorrow':
                    time_str = match.group(1)
                    base_date = datetime.now() + timedelta(days=1)
                    details['preferred_date'] = 'tomorrow'
                    details['preferred_time'] = time_str
                    
                    time_part = parse_time_string(time_str)
                    if time_part:
                        parsed_datetime = base_date.replace(
                            hour=time_part['hour'], 
                            minute=time_part['minute'], 
                            second=0, 
                            microsecond=0
                        )
                        details['datetime_parsed'] = parsed_datetime
                        print(f"DEBUG: Parsed tomorrow datetime: {parsed_datetime}")
                        break
                
                elif date_type == 'today':
                    time_str = match.group(1) 
                    base_date = datetime.now()
                    details['preferred_date'] = 'today'
                    details['preferred_time'] = time_str
                    
                    time_part = parse_time_string(time_str)
                    if time_part:
                        parsed_datetime = base_date.replace(
                            hour=time_part['hour'],
                            minute=time_part['minute'],
                            second=0,
                            microsecond=0
                        )
                        details['datetime_parsed'] = parsed_datetime
                        print(f"DEBUG: Parsed today datetime: {parsed_datetime}")
                        break
                
                elif date_type == 'weekday':
                    day_name = match.group(1)
                    time_str = match.group(2)
                    details['preferred_date'] = day_name
                    details['preferred_time'] = time_str
                    
                    # Calculate next occurrence of this weekday
                    weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
                    target_weekday = weekdays.index(day_name.lower())
                    current_weekday = datetime.now().weekday()
                    
                    days_ahead = target_weekday - current_weekday
                    if days_ahead <= 0:  # Target day already happened this week
                        days_ahead += 7
                    
                    target_date = datetime.now() + timedelta(days=days_ahead)
                    time_part = parse_time_string(time_str)
                    if time_part:
                        parsed_datetime = target_date.replace(
                            hour=time_part['hour'],
                            minute=time_part['minute'],
                            second=0,
                            microsecond=0
                        )
                        details['datetime_parsed'] = parsed_datetime
                        print(f"DEBUG: Parsed {day_name} datetime: {parsed_datetime}")
                        break
                        
            except Exception as e:
                print(f"DEBUG: Error parsing datetime with pattern {date_type}: {e}")
                continue
    
    # PURPOSE EXTRACTION - Keep existing
    purpose_patterns = [
        r'(?:book|schedule|want|need).*?(teleconsultation|telemedicine|consultation|checkup|appointment)',
        r'(?:i want to|i need to|looking for).*?(teleconsultation|consultation|checkup|prescription|medicine)',
        r'(teleconsultation|consultation|checkup|prescription|medicine|delivery).*?(?:tomorrow|today|next|appointment)',
    ]
    
    for pattern in purpose_patterns:
        match = re.search(pattern, conversation_text.lower())
        if match:
            purpose_keyword = match.group(1)
            if purpose_keyword == 'teleconsultation':
                details['purpose'] = 'Teleconsultation'
            elif purpose_keyword in ['consultation', 'checkup']:
                details['purpose'] = 'Medical consultation' 
            elif purpose_keyword == 'prescription':
                details['purpose'] = 'Prescription assistance'
            elif purpose_keyword in ['medicine', 'delivery']:
                details['purpose'] = 'Medicine delivery'
            else:
                details['purpose'] = purpose_keyword.title()
            print(f"DEBUG: Purpose found: {details['purpose']}")
            break
    
    print(f"DEBUG: Final extracted details: {details}")
    return details

def parse_time_string(time_str):
    """
    FIXED: Parse time string like "3pm", "10am", "12 noon", "midnight" into hour/minute dict.
    """
    if not time_str:
        return None
        
    try:
        time_str = time_str.strip().lower()
        
        # --- THE KEY FIX: Handle special cases first ---
        if 'noon' in time_str:
            result = {'hour': 12, 'minute': 0}
            print(f"DEBUG: Parsed time '{time_str}' -> {result}")
            return result
        if 'midnight' in time_str:
            result = {'hour': 0, 'minute': 0}
            print(f"DEBUG: Parsed time '{time_str}' -> {result}")
            return result

        # --- Standard am/pm logic ---
        is_pm = 'pm' in time_str
        
        # Extract numbers from the string
        match = re.search(r'(\d{1,2})(?::(\d{2}))?', time_str)
        if not match:
            print(f"DEBUG: No numeric time found in '{time_str}'")
            return None

        hour = int(match.group(1))
        minute = int(match.group(2)) if match.group(2) else 0
        
        # Convert to 24-hour format
        if is_pm and hour != 12:
            hour += 12
        elif not is_pm and hour == 12: # Handle "12 am", which is hour 0
            hour = 0
        
        # Validate hour and minute ranges
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            result = {'hour': hour, 'minute': minute}
            print(f"DEBUG: Parsed time '{time_str}' -> {result}")
            return result
        else:
            print(f"DEBUG: Invalid time values - hour: {hour}, minute: {minute}")
            return None
        
    except (ValueError, IndexError) as e:
        print(f"DEBUG: Error parsing time string '{time_str}': {e}")
        return None

def process_automatic_scheduling(session_id, conversation_text, ai_response):
    """
    Enhanced automatic scheduling with better debugging and logic.
    """
    try:
        if not _db_initialized:
            print("Database not ready for automatic scheduling")
            return None
            
        import database
        
        # Get existing details and merge with new ones
        existing_details = database.get_user_details(session_id) or {}
        new_details = extract_user_details_enhanced(conversation_text)
        
        # Merge details (new details take precedence if they exist)
        updated_details = existing_details.copy()
        for key, value in new_details.items():
            if value:  # Only update if new value exists
                updated_details[key] = value
        
        # Save updated details
        database.save_user_details(session_id, updated_details)
        
        # Check if already scheduled
        if database.check_existing_scheduling(session_id):
            print(f"Session {session_id} already has scheduling processed, skipping")
            return None

        print(f"🔍 DEBUGGING AUTOMATIC SCHEDULING for {session_id}")
        print(f"📝 Conversation text: {conversation_text}")
        print(f"🤖 AI response: {ai_response}")
        print(f"📋 Updated details: {updated_details}")
        
        # Check requirements
        has_name = bool(updated_details.get('name'))
        has_contact = bool(updated_details.get('phone') or updated_details.get('email'))
        has_purpose = bool(updated_details.get('purpose'))
        has_explicit_timing = bool(updated_details.get('datetime_parsed'))  # Must have user-provided timing

        full_conversation = f"{conversation_text} {ai_response}".lower()
        scheduling_keywords = [
            'appointment', 'schedule', 'book', 'consultation', 'teleconsultation',
            'processing this now', 'confirmation details', 'processing your appointment'
        ]
        has_scheduling_intent = any(keyword in full_conversation for keyword in scheduling_keywords)

        print(f"✅ REQUIREMENTS CHECK:")
        print(f"   - Name: {'✅ ' + str(updated_details.get('name')) if has_name else '❌ Missing'}")
        print(f"   - Contact: {'✅' if has_contact else '❌ Missing'}")
        print(f"   - Purpose: {'✅ ' + str(updated_details.get('purpose')) if has_purpose else '❌ Missing'}")
        print(f"   - User-Specified Timing: {'✅ ' + str(updated_details.get('preferred_date', '')) + ' ' + str(updated_details.get('preferred_time', '')) if has_explicit_timing else '❌ Missing'}")
        print(f"   - Scheduling Intent: {'✅ Found' if has_scheduling_intent else '❌ Missing'}")

        
        # If we have name, contact, and purpose, proceed with scheduling
        if has_name and has_contact and has_purpose and has_explicit_timing and has_scheduling_intent:
            print("🎯 ALL REQUIREMENTS INCLUDING USER TIMING MET - PROCEEDING WITH SCHEDULING")
    
            
            # Set default timing if not provided
            if not updated_details.get('datetime_parsed'):
                from datetime import datetime, timedelta
                # Default to tomorrow at 2 PM
                default_time = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0) + timedelta(days=1)
                updated_details['datetime_parsed'] = default_time
                updated_details['preferred_date'] = 'tomorrow'
                updated_details['preferred_time'] = '2:00 PM'
                print(f"📅 Using default appointment time: {default_time}")
            
            # Create calendar event
            print("📅 Creating calendar event...")
            calendar_event = create_calendar_event_enhanced(updated_details)
            
            if calendar_event:
                print(f"✅ Calendar event created: {calendar_event.get('event_id')}")
                
                # Send email if available
                email_sent = False
                if updated_details.get('email'):
                    print("📧 Sending confirmation email...")
                    email_sent = send_confirmation_email_enhanced(updated_details, calendar_event)
                    print(f"📧 Email result: {'✅ Sent' if email_sent else '❌ Failed'}")
                else:
                    print("📧 No email address available")
                
                # Update database
                database.update_scheduling_info(
                    session_id=session_id,
                    calendar_event_id=calendar_event['event_id'],
                    email_sent=email_sent
                )
                
                return {
                    'auto_scheduled': True,
                    'calendar_event': calendar_event,
                    'email_sent': email_sent,
                    'user_details': updated_details,
                    'message': f"Perfect! I've scheduled your appointment for {updated_details.get('name', 'you')}."
                }
            else:
                print("❌ Failed to create calendar event")
                return None
        else:
            print("⏳ Requirements not yet met")
            return None
            
    except Exception as e:
        print(f"❌ Error in automatic scheduling: {e}")
        import traceback
        traceback.print_exc()
        return None
    
def get_calendar_service():
    """
    FIXED: Get authenticated Google Calendar service using absolute paths for credentials.
    This ensures the application can find token.json and credentials.json in production.
    """
    SCOPES = ['https://www.googleapis.com/auth/calendar']
    creds = None
    
    # --- THIS IS THE KEY FIX ---
    # 1. Get the absolute path of the directory where this script (app.py) is located.
    base_dir = os.path.abspath(os.path.dirname(__file__))
    
    # 2. Construct the absolute paths for your credential files.
    token_path = os.path.join(base_dir, 'token.json')
    credentials_path = os.path.join(base_dir, 'credentials.json')

    # The file token.json stores the user's access and refresh tokens.
    if os.path.exists(token_path):
        creds = OAuth2Credentials.from_authorized_user_file(token_path, SCOPES)
    
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path, SCOPES) # Use the absolute path
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open(token_path, 'w') as token: # Use the absolute path
            token.write(creds.to_json())

    service = build('calendar', 'v3', credentials=creds)
    return service
    
def create_calendar_event_enhanced(user_details):
    """
    FIXED: Calendar event creation now requires an explicit parsed datetime from the user.
    Removed the dangerous fallback that scheduled appointments at a default time.
    """
    from datetime import datetime, timedelta
    try:
        print(f"🔧 Starting calendar event creation for {user_details.get('name')}")
        
        # Check for user-provided datetime FIRST
        if not user_details.get('datetime_parsed'):
            print("❌ Cannot create calendar event: No specific date or time was provided by the user.")
            return None

        # Use the successfully parsed datetime from user input
        start_time = user_details['datetime_parsed']
        print(f"📅 Using user-provided parsed datetime: {start_time}")
        
        # Get authenticated Google Calendar service
        service = get_calendar_service()
        if not service:
            print("❌ Failed to get calendar service")
            return None
            
        print("✅ Calendar service initialized")
        
        end_time = start_time + timedelta(hours=1)
        
        # Get calendar ID from environment
        calendar_id = os.getenv('GOOGLE_CALENDAR_ID', 'primary')
        print(f"📄 Using calendar ID: {calendar_id}")
        
        # Create event body
        event_body = {
            'summary': f'InstaMed Consultation - {user_details.get("name", "Patient")}',
            'description': f'''InstaMed Healthcare Appointment

    Patient: {user_details.get('name', 'Not specified')}
    Service: {user_details.get('purpose', 'Medical consultation')}
    Phone: {user_details.get('phone', 'Not provided')}
    Email: {user_details.get('email', 'Not provided')}

    Please be ready 5 minutes before your scheduled time.
    Have your valid ID and medical records available.

    Contact Support: +639123456789
    InstaMed - Your trusted healthcare partner''',
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': 'Asia/Manila',
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': 'Asia/Manila',
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'email', 'minutes': 24 * 60},
                    {'method': 'popup', 'minutes': 15},
                ],
            },
            'status': 'confirmed'
        }
        
        print(f"📄 Creating event in calendar: {calendar_id}")
        print(f"📄 Event start time: {start_time.isoformat()}")
        
        event = service.events().insert(
            calendarId=calendar_id, 
            body=event_body
        ).execute()

        event_id = event.get('id')
        event_link = event.get('htmlLink')
        
        print(f"🎉 Calendar event created successfully!")
        print(f"🆔 Event ID: {event_id}")
        print(f"🔗 Event Link: {event_link}")
        
        return {
            'event_id': event_id,
            'event_link': event_link,
            'start_time': start_time.strftime('%Y-%m-%d %H:%M:%S'),
            'end_time': end_time.strftime('%Y-%m-%d %H:%M:%S'),
        }
        
    except Exception as e:
        print(f"❌ DETAILED ERROR in calendar event creation: {e}")
        print(f"❌ Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return None

def send_confirmation_email_enhanced(user_details, calendar_event):
    """
    Fixed email sending with better error handling
    """
    try:
        print(f"📧 Starting email confirmation for {user_details.get('email')}")
        
        # Email configuration
        smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', '587'))
        sender_email = os.getenv('SMTP_EMAIL')
        sender_password = os.getenv('SMTP_PASSWORD')
        
        print(f"📧 Email config - Server: {smtp_server}, Port: {smtp_port}")
        print(f"📧 Sender email configured: {'Yes' if sender_email else 'No'}")
        print(f"📧 Sender password configured: {'Yes' if sender_password else 'No'}")
        
        if not all([sender_email, sender_password]):
            print("❌ Email credentials not configured")
            return False
        
        recipient_email = user_details.get('email')
        if not recipient_email:
            print("❌ No recipient email provided")
            return False
        
        # Format appointment time
        if calendar_event and calendar_event.get('start_time'):
            formatted_time = calendar_event['start_time']
        else:
            formatted_time = 'To be confirmed'
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'InstaMed Appointment Confirmed - {user_details.get("name", "Patient")}'
        msg['From'] = sender_email
        msg['To'] = recipient_email
        
        # Create HTML content
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: #667eea; color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="margin: 0;">Appointment Confirmed!</h1>
                <p style="margin: 10px 0 0 0;">InstaMed Healthcare Services</p>
            </div>
            
            <div style="background: white; padding: 30px; border: 1px solid #ddd; border-top: none;">
                <h2 style="color: #667eea;">Hello {user_details.get('name', 'Valued Patient')}!</h2>
                
                <p>Your appointment has been successfully scheduled and confirmed.</p>
                
                <div style="background: #f8f9ff; padding: 20px; border-left: 4px solid #667eea; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #667eea;">Appointment Details</h3>
                    <p><strong>Patient:</strong> {user_details.get('name', 'Not specified')}</p>
                    <p><strong>Service:</strong> {user_details.get('purpose', 'Medical consultation')}</p>
                    <p><strong>Date & Time:</strong> {formatted_time}</p>
                    <p><strong>Phone:</strong> {user_details.get('phone', 'Not provided')}</p>
                    <p><strong>Email:</strong> {user_details.get('email', 'Not provided')}</p>
                </div>
                
                <div style="background: #fff3cd; padding: 15px; border: 1px solid #ffeaa7; border-radius: 5px; margin: 20px 0;">
                    <h4 style="margin-top: 0; color: #856404;">Important Reminders:</h4>
                    <ul style="margin-bottom: 0;">
                        <li>Be ready 5 minutes before your scheduled time</li>
                        <li>Have your valid ID and medical records ready</li>
                        <li>Ensure stable internet connection for teleconsultation</li>
                        <li>Contact us 2+ hours in advance if you need to reschedule</li>
                    </ul>
                </div>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="tel:+639123456789" style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Contact Support</a>
                </div>
                
                <p>Thank you for choosing InstaMed for your healthcare needs.</p>
                
                <p>Best regards,<br><strong>The InstaMed Team</strong></p>
            </div>
            
            <div style="background: #f8f9ff; padding: 15px; text-align: center; border-radius: 0 0 10px 10px; font-size: 12px; color: #666;">
                <p style="margin: 0;">InstaMed - Your trusted healthcare partner</p>
            </div>
        </body>
        </html>
        """
        
        # Attach HTML content
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Send email
        print(f"📧 Connecting to SMTP server...")
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            print(f"📧 Starting TLS...")
            server.starttls()
            
            print(f"📧 Logging in...")
            server.login(sender_email, sender_password)
            
            print(f"📧 Sending email to {recipient_email}...")
            server.send_message(msg)
        
        print(f"✅ Confirmation email sent successfully to {recipient_email}")
        return True
        
    except Exception as e:
        print(f"❌ Error sending confirmation email: {e}")
        import traceback
        traceback.print_exc()
        return False

# Add this function to process call completion
def process_call_completion(session_id):
    """
    Enhanced call completion processing with better message filtering.
    Separates user messages from AI responses for accurate detail extraction.
    """
    try:
        if not _db_initialized:
            print("Database not ready for call completion processing")
            return False
        
        import database
        
        print(f"🔄 Processing call completion for session {session_id}")
        
        # Get full conversation history
        conversation_data = database.get_chat_history(session_id, limit=50)
        
        if not conversation_data:
            print(f"No conversation data found for session {session_id}")
            return False
        
        # Separate user messages from AI responses
        user_messages = []
        ai_messages = []
        
        for msg in conversation_data:
            if msg.get('parts') and len(msg['parts']) > 0:
                message_text = str(msg['parts'][0])
                role = msg.get('role', 'unknown')
                
                if role == 'user':
                    user_messages.append(message_text)
                elif role == 'model':
                    ai_messages.append(message_text)
        
        # Combine only user messages for detail extraction
        user_conversation = " ".join(user_messages)
        full_conversation = " ".join(user_messages + ai_messages)  # Keep full for context if needed
        
        print(f"Analyzing user conversation ({len(user_conversation)} characters)")
        print(f"DEBUG: User messages: {user_conversation[:300]}...")
        
        # Extract user details using only user messages
        user_details = extract_user_details_enhanced(user_conversation)
        print(f"📋 Extracted user details: {user_details}")
        
        # Check if we have sufficient details for processing
        has_name = bool(user_details.get('name'))
        has_contact = bool(user_details.get('phone') or user_details.get('email'))
        
        if not has_name:
            print("⚠️ No name extracted, trying fallback extraction from full conversation")
            # Fallback: try with full conversation but with stricter filters
            user_details_fallback = extract_user_details_fallback(full_conversation)
            if user_details_fallback.get('name'):
                user_details.update(user_details_fallback)
                has_name = bool(user_details.get('name'))
        
        if not has_name:
            print("⚠️ Still no name extracted, skipping detailed processing")
            return False
        
        if not has_contact:
            print("⚠️ No contact info (phone/email) extracted, limited processing")
        
        # Save extracted user details to database
        print("💾 Saving user details to database...")
        database.save_user_details(session_id, user_details)
        
        calendar_event = None
        email_sent = False
        
        # Check if user mentioned scheduling/appointment keywords in their messages
        schedule_keywords = [
            'appointment', 'schedule', 'book', 'consultation', 'meet', 
            'available', 'when can', 'tomorrow', 'next week', 'time',
            'doctor', 'checkup', 'visit', 'teleconsult'
        ]
        
        should_schedule = any(keyword in user_conversation.lower() for keyword in schedule_keywords)
        
        if should_schedule:
            print("📅 Scheduling intent detected in user messages, creating calendar event...")
            
            try:
                # Create Google Calendar event
                calendar_event = create_calendar_event_enhanced(user_details)
                
                if calendar_event:
                    print(f"✅ Calendar event created: {calendar_event.get('event_id')}")
                    
                    # Send confirmation email if email is available
                    if user_details.get('email'):
                        print("📧 Sending confirmation email...")
                        email_sent = send_confirmation_email_enhanced(user_details, calendar_event)
                        
                        if email_sent:
                            print("✅ Confirmation email sent successfully")
                        else:
                            print("⚠️ Failed to send confirmation email")
                    else:
                        print("⚠️ No email address available for confirmation")
                        
                else:
                    print("⚠️ Failed to create calendar event")
                    
            except Exception as e:
                print(f"❌ Error during scheduling process: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("ℹ️ No scheduling intent detected in user messages")
        
        # Update database with scheduling information
        print("💾 Updating scheduling information in database...")
        database.update_scheduling_info(
            session_id=session_id,
            calendar_event_id=calendar_event.get('event_id') if calendar_event else None,
            email_sent=email_sent
        )
        
        # Summary report
        print(f"""
        🎉 Call completion processing finished for {session_id}:
        - User Details: {'✅' if has_name else '❌'} Name, {'✅' if user_details.get('phone') else '❌'} Phone, {'✅' if user_details.get('email') else '❌'} Email
        - Calendar Event: {'✅' if calendar_event else '❌'}
        - Email Sent: {'✅' if email_sent else '❌'}
        - Purpose: {user_details.get('purpose', 'Not specified')}
                """)
        
        return True
        
    except Exception as e:
        print(f"❌ Critical error in process_call_completion for {session_id}: {e}")
        import traceback
        traceback.print_exc()
        return False
    
def extract_user_details_fallback(conversation_text):
    """
    Fallback extraction method when primary extraction fails.
    Uses more aggressive filtering to find user details.
    """
    details = {
        'name': None,
        'phone': None,
        'email': None,
        'purpose': None,
        'preferred_date': None,
        'preferred_time': None
    }
    
    # Look for very explicit name patterns only
    explicit_name_patterns = [
        r'my name is\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s|$|\.|\,)',
        r'i am\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s|$|\.|\,)',
        r'call me\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s|$|\.|\,)',
        r'this is\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s|$|\.|\,)'
    ]
    
    for pattern in explicit_name_patterns:
        match = re.search(pattern, conversation_text, re.IGNORECASE)
        if match:
            potential_name = match.group(1).strip()
            # Very strict validation
            name_words = potential_name.split()
            if (1 <= len(name_words) <= 3 and 
                all(len(word) >= 2 and word.isalpha() for word in name_words) and
                potential_name.lower() not in ['searching for available', 'good morning', 'thank you']):
                details['name'] = potential_name.title()
                break
    
    # Extract email and phone using same patterns as main function
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_match = re.search(email_pattern, conversation_text, re.IGNORECASE)
    if email_match:
        details['email'] = email_match.group().strip()
    
    phone_patterns = [r'\+?63\s?9\d{9}', r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', r'09\d{9}']
    for pattern in phone_patterns:
        match = re.search(pattern, conversation_text, re.IGNORECASE)
        if match:
            details['phone'] = match.group().strip()
            break
    
    return details
    
def process_web_chat_details(session_id, conversation_text, ai_response):
    """
    Process user details from web chat interactions.
    Call this from your web chat handler when appropriate.
    """
    try:
        if not _db_initialized:
            return False
            
        import database
        
        # Combine user input and AI response for analysis
        full_text = f"{conversation_text} {ai_response}"
        
        # Extract user details
        user_details = extract_user_details_enhanced(full_text)
        
        # Only process if we found meaningful details
        if not user_details.get('name') and not user_details.get('email') and not user_details.get('phone'):
            return False
        
        print(f"📱 Processing web chat details for {session_id}: {user_details}")
        
        # Save to database
        database.save_user_details(session_id, user_details)
        
        # Check for scheduling intent
        schedule_keywords = ['appointment', 'schedule', 'book', 'consultation', 'meet', 'when can']
        should_schedule = any(keyword in full_text.lower() for keyword in schedule_keywords)
        
        if should_schedule and user_details.get('name') and (user_details.get('email') or user_details.get('phone')):
            print("📅 Creating appointment for web user...")
            
            # Create calendar event
            calendar_event = create_calendar_event_enhanced(user_details)
            
            # Send email if available
            email_sent = False
            if user_details.get('email') and calendar_event:
                email_sent = send_confirmation_email_enhanced(user_details, calendar_event)
            
            # Update database
            database.update_scheduling_info(
                session_id=session_id,
                calendar_event_id=calendar_event.get('event_id') if calendar_event else None,
                email_sent=email_sent
            )
            
            return {
                'scheduled': True,
                'calendar_event': calendar_event,
                'email_sent': email_sent,
                'user_details': user_details
            }
        
        return {'scheduled': False, 'user_details': user_details}
        
    except Exception as e:
        print(f"❌ Error processing web chat details: {e}")
        return False

# ADMIN DASHBOARD HELPER (Bonus feature)
def get_appointment_summary():
    """
    Get summary statistics for appointments and user interactions.
    Useful for admin dashboard or reporting.
    """
    try:
        if not _db_initialized:
            return None
            
        import database
        conn = database.get_db_connection()
        cursor = conn.cursor()
        
        # Get statistics
        stats = {}
        
        # Total conversations with extracted details
        cursor.execute("SELECT COUNT(*) FROM chat WHERE user_details_extracted = TRUE")
        stats['total_detailed_conversations'] = cursor.fetchone()[0]
        
        # Appointments scheduled (has calendar_event_id)
        cursor.execute("SELECT COUNT(*) FROM chat WHERE calendar_event_id IS NOT NULL")
        stats['appointments_scheduled'] = cursor.fetchone()[0]
        
        # Confirmation emails sent
        cursor.execute("SELECT COUNT(*) FROM chat WHERE email_confirmation_sent = TRUE")
        stats['emails_sent'] = cursor.fetchone()[0]
        
        # By conversation type
        cursor.execute("""
            SELECT type, COUNT(*) 
            FROM chat 
            WHERE user_details_extracted = TRUE 
            GROUP BY type
        """)
        stats['by_type'] = dict(cursor.fetchall())
        
        # Recent appointments (last 7 days)
        cursor.execute("""
            SELECT COUNT(*) 
            FROM chat 
            WHERE calendar_event_id IS NOT NULL 
            AND dt_inserted >= NOW() - INTERVAL '7 days'
        """)
        stats['recent_appointments'] = cursor.fetchone()[0]
        
        return stats
        
    except Exception as e:
        print(f"Error getting appointment summary: {e}")
        return None
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def test_calendar_and_email_setup():
    """
    Test function to verify calendar and email configuration
    """
    print("🧪 Testing calendar and email setup...")
    
    # Test calendar access
    try:
        # credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        # if not credentials_path:
        #     print("❌ GOOGLE_APPLICATION_CREDENTIALS not set")
        #     return False
            
        # credentials = Credentials.from_service_account_file(
        #     credentials_path,
        #     scopes=['https://www.googleapis.com/auth/calendar']
        # )
        
        # service = build('calendar', 'v3', credentials=credentials)

        service = get_calendar_service()
        print("✅ Calendar service initialized with OAuth 2.0")
        
        # Test InstaMed calendar access
        calendar_id = os.getenv('GOOGLE_CALENDAR_ID')
        if calendar_id:
            try:
                calendar_info = service.calendars().get(calendarId=calendar_id).execute()
                print(f"✅ InstaMed calendar accessible: {calendar_info.get('summary')}")
            except Exception as e:
                print(f"❌ InstaMed calendar not accessible: {e}")
        
        # Test primary calendar access
        try:
            primary_info = service.calendars().get(calendarId='primary').execute()
            print(f"✅ Primary calendar accessible: {primary_info.get('summary')}")
        except Exception as e:
            print(f"❌ Primary calendar not accessible: {e}")
            
    except Exception as e:
        print(f"❌ Calendar setup error: {e}")
    
    # Test email configuration
    smtp_server = os.getenv('SMTP_SERVER')
    sender_email = os.getenv('SMTP_EMAIL')
    sender_password = os.getenv('SMTP_PASSWORD')
    
    print(f"📧 Email configuration:")
    print(f"   SMTP_SERVER: {'✅' if smtp_server else '❌'} {smtp_server}")
    print(f"   SMTP_EMAIL: {'✅' if sender_email else '❌'} {sender_email}")
    print(f"   SMTP_PASSWORD: {'✅' if sender_password else '❌'} {'[HIDDEN]' if sender_password else 'Not set'}")
    
    return True

# --- EAGER LOADING SECTION WITH DEBUGGING ---
print("--- Application starting... Initializing all clients. ---")
print("📊 Step 1: Initializing AI clients...")
get_model()
get_tts_client()
get_recognizer()
get_twilio_client()
print("✅ All AI clients initialized.")

print("📊 Step 2: Initializing database...")
init_db_in_background()  # This won't block the app startup

print("📊 Step 3: Setting up temp directories...")
TEMP_AUDIO_DIR = os.path.join(os.getcwd(), 'temp_audio')
os.makedirs(TEMP_AUDIO_DIR, exist_ok=True)
print("✅ Temp directories ready.")

print("--- ✅ Application initialization completed. ---")

# --- MAIN ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

# --- SOCKET.IO HANDLERS ---
@socketio.on('connect')
def handle_connect():
    sid = request.sid
    print(f"Client connected: {sid}")
    # Removed: database.create_or_get_chat from here.
    # A chat record will now be created only when the first message is sent via 'send_message'.
    emit('status_update', {'status': 'Connected, ready.'}, room=sid)

@socketio.on('disconnect')
def handle_disconnect():
    print(f"Client disconnected: {request.sid}")

@socketio.on('send_message')
def handle_web_chat_message(data):
    # Check if database is ready
    if not _db_initialized:
        print("⚠️ Database not ready, processing message without persistence...")
    
    model = get_model()
    tts_client = get_tts_client()
    recognizer = get_recognizer()
    sid = request.sid
    message_text = data.get('message', '')
    images_base64_list = data.get('images_base64_list', [])
    audio_base64 = data.get('audio_base64')
    enable_tts = data.get('enable_tts', False)
    language = "en-US"
    content_parts = []
    db_parts, transcribed_text = [], ""
    
    # NEW: Track if this is a voice interaction
    is_voice_interaction = bool(audio_base64)

    print(f"--- Received message from [{sid}]: Text='{message_text}', Images={len(images_base64_list)}, HasAudio={bool(audio_base64)} ---")
    
    for img_b64 in images_base64_list:
        try:
            image_bytes = base64.b64decode(img_b64)
            content_parts.append(Part.from_data(data=image_bytes, mime_type="image/jpeg"))
            db_parts.append({'type': 'image_placeholder', 'info': 'User uploaded an image.'})
        except Exception as e:
            print(f"Could not process image data [{sid}]: {e}")
            
    if audio_base64:
        input_path, wav_path = None, None
        try:
            audio_bytes = base64.b64decode(audio_base64)
            with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
                tmp.write(audio_bytes)
                input_path = tmp.name
            
            # Improved audio processing with noise reduction
            wav_path = input_path + ".wav"
            audio_segment = AudioSegment.from_file(input_path, format="webm")
            
            # Noise reduction and normalization
            audio_segment = audio_segment.normalize()
            audio_segment = audio_segment.apply_gain(-audio_segment.max_dBFS + (-20.0))  # Normalize to -20dB
            
            audio_segment.export(wav_path, format="wav")
            
            with sr.AudioFile(wav_path) as source:
                # Adjust for ambient noise and improve recognition
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio_data = recognizer.record(source)
                
                # Use multiple recognition attempts for better accuracy
                try:
                    transcribed_text = recognizer.recognize_google(
                        audio_data, 
                        language=language,
                        show_all=False
                    )
                    print(f"Voice transcription successful: '{transcribed_text}'")
                except sr.RequestError:
                    # Fallback recognition
                    transcribed_text = recognizer.recognize_sphinx(audio_data)
                    print(f"Fallback transcription used: '{transcribed_text}'")
                    
            emit('transcription_update', {'transcribed_text': transcribed_text}, room=sid)
            
        except Exception as e:
            print(f"VOICE PROCESSING ERROR [{sid}]: {e}")
            transcribed_text = ""
        finally:
            # Cleanup files
            for file_path in [input_path, wav_path]:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)

    final_user_text = transcribed_text if transcribed_text else message_text
    
    if images_base64_list and not final_user_text:
        final_user_text = "Describe this."
        print(f"--- Image-only upload detected. Adding default prompt: '{final_user_text}' ---")

    if final_user_text:
        content_parts.append(Part.from_text(final_user_text))
        db_parts.append({'type': 'text', 'content': final_user_text})

    try:
        if not content_parts:
            raise ValueError("Input to AI is empty.")

        # Only use database if it's ready
        vertex_history = []
        if _db_initialized:
            try:
                import database
                conn = database.get_db_connection()
                cursor = conn.cursor()
                
                # Get or create conversation
                cursor.execute("SELECT id, msg FROM chat WHERE id_ses = %s", (sid,))
                result = cursor.fetchone()
                
                if result:
                    chat_id, existing_msg = result
                    try:
                        messages = json.loads(existing_msg) if existing_msg else []
                    except:
                        messages = []
                    
                    # Build AI conversation history
                    for msg in messages[-10:]:
                        role = "user" if msg.get("r") == "1" else "model"
                        text = msg.get("m", "").strip()
                        if text:
                            vertex_history.append(Content(parts=[Part.from_text(text)], role=role))
                    
                    # Add current message
                    messages.append({"r": "1", "m": final_user_text})
                    cursor.execute("UPDATE chat SET msg = %s WHERE id = %s", (json.dumps(messages), chat_id))
                else:
                    # Create new conversation
                    messages = [{"r": "1", "m": final_user_text}]
                    cursor.execute(
                        "INSERT INTO chat (id_ses, sid, type, lang, msg) VALUES (%s, %s, %s, %s, %s)",
                        (sid, sid, 'web', 'en-US', json.dumps(messages))
                    )
                
                conn.commit()
                cursor.close()
                conn.close()
                
                print(f"Using {len(vertex_history)} messages for conversation context")
                
            except Exception as e:
                print(f"Database error: {e}")
                vertex_history = []  # Ensure empty history on failure

        print(f"🧠 Using conversation history with {len(vertex_history)} messages for AI context")

        chat_session = model.start_chat(history=vertex_history)

        if images_base64_list:
            response = chat_session.send_message(content_parts, stream=True)
        else:
            response = chat_session.send_message(final_user_text, stream=True)
        
        print(f"--- Received stream from Vertex AI for [{sid}] ---")
        emit('response_started', room=sid)
        
        full_response_text, buffered_text = "", ""
        for chunk in response:
            text_chunk = chunk.text
            full_response_text += text_chunk
            buffered_text += text_chunk
            sentences = re.split(r'(?<=[.!?])\s+', buffered_text)
            if len(sentences) > 1:
                for sentence in sentences[:-1]:
                    if sentence:
                        payload = {"text_chunk": sentence + " "}
                        if enable_tts and tts_client:
                            try:
                                text_for_tts = sentence.replace('*', '')
                                synthesis_input = texttospeech.SynthesisInput(text=text_for_tts)
                                voice = texttospeech.VoiceSelectionParams(language_code=language, name=f"en-US-Standard-H")
                                audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
                                tts_response = tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
                                if tts_response.audio_content:
                                    payload["audio_chunk_base64"] = base64.b64encode(tts_response.audio_content).decode("utf-8")
                            except Exception as e:
                                print(f"TTS generation failed for sentence chunk: {e}")
                        emit('response_chunk', payload, room=sid)
                buffered_text = sentences[-1]
        if buffered_text:
            payload = {"text_chunk": buffered_text}
            if enable_tts and tts_client:
                try:
                    text_for_tts = buffered_text.replace('*', '')
                    synthesis_input = texttospeech.SynthesisInput(text=text_for_tts)
                    voice = texttospeech.VoiceSelectionParams(language_code=language, name=f"en-US-Standard-H")
                    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
                    tts_response = tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
                    if tts_response.audio_content:
                        payload["audio_chunk_base64"] = base64.b64encode(tts_response.audio_content).decode("utf-8")
                except Exception as e:
                    print(f"TTS generation failed for final chunk: {e}")
            emit('response_chunk', payload, room=sid)
        
        print(f"--- Full response for [{sid}]: '{full_response_text}' ---")
        
        # Save to database if ready
        if _db_initialized:
            try:
                import database
                database.add_message(sid, 'model', [{'type': 'text', 'content': full_response_text}])
            except Exception as e:
                print(f"⚠️ Could not save response to database: {e}")
        
        print(f"DEBUG: About to call process_automatic_scheduling for {sid}")
        print(f"DEBUG: User text: {final_user_text}")
        print(f"DEBUG: AI response: {full_response_text}")

        try:
            scheduling_result = process_automatic_scheduling(sid, final_user_text, full_response_text)
            
            if scheduling_result and scheduling_result.get('auto_scheduled'):
                print(f"🎉 AUTOMATIC SCHEDULING SUCCESS for {sid}")
                
                # Emit scheduling notification to user
                # emit('scheduling_update', {
                #     'success': True,
                #     'auto_scheduled': True,
                #     'message': scheduling_result['message'],
                #     'details': {
                #         'name': scheduling_result['user_details'].get('name'),
                #         'email': scheduling_result['user_details'].get('email'),
                #         'phone': scheduling_result['user_details'].get('phone'),
                #         'purpose': scheduling_result['user_details'].get('purpose'),
                #         'calendar_link': scheduling_result['calendar_event'].get('event_link'),
                #         'appointment_time': scheduling_result['calendar_event'].get('start_time'),
                #         'event_id': scheduling_result['calendar_event'].get('event_id')
                #     }
                # }, room=sid)
                
                # Optional: Send an additional AI response acknowledging the scheduling
                scheduling_confirmation = f" Perfect! I've automatically scheduled your appointment and it's now in your Google Calendar. {'A confirmation email has been sent to ' + scheduling_result['user_details'].get('email') + '.' if scheduling_result.get('email_sent') else ''}"
                
                emit('response_chunk', {
                    'text_chunk': scheduling_confirmation,
                    'is_scheduling_confirmation': True
                }, room=sid)
            
            else:
                print(f"INFO: No automatic scheduling for {sid}")
                
        except Exception as e:
            print(f"⚠️ Error in automatic scheduling check: {e}")
        
        emit('response_finished', room=sid)

        # Check for goodbye (same for both text and voice)
        if "goodbye" in full_response_text.strip().lower():
            print(f"--- AI indicated session end for web user [{sid}]. Emitting hang_up event. ---")
            socketio.emit('hang_up_call', room=sid)
            
            # NEW: Process final session completion for voice interactions
            if is_voice_interaction and _db_initialized:
                print(f"🎬 Processing final session completion for web voice user {sid}")
                # Run in background to avoid blocking
                threading.Thread(
                    target=process_web_voice_completion, 
                    args=(sid,), 
                    daemon=True
                ).start()

    except Exception as e:
        print("!" * 70)
        print(f"FATAL ERROR in Vertex AI call [{sid}]: {e}")
        traceback.print_exc()
        print("!" * 70)
        emit('response_finished', room=sid)

def process_web_voice_completion(session_id):
    """Enhanced voice completion with better detail extraction"""
    try:
        if not _db_initialized:
            return False
        
        import database
        
        print(f"🎤 Processing voice completion for session {session_id}")
        
        # Get ALL conversation data (not just user messages)
        conversation_data = database.get_chat_history(session_id, limit=50)
        
        if not conversation_data:
            print(f"No conversation found for {session_id}")
            return False
        
        # Extract from BOTH user and AI messages for better context
        all_text = ""
        user_messages = []
        
        for msg in conversation_data:
            if msg.get('parts') and len(msg['parts']) > 0:
                message_text = str(msg['parts'][0])
                role = msg.get('role', 'unknown')
                
                all_text += f" {message_text}"
                
                if role == 'user':
                    user_messages.append(message_text)
        
        print(f"Voice analysis - Full conversation: {all_text[:300]}...")
        print(f"Voice analysis - User messages: {' | '.join(user_messages)}")
        
        # Enhanced extraction with multiple methods
        user_details = extract_user_details_enhanced(all_text)  # Use full conversation
        
        # Additional voice-specific extraction
        voice_details = extract_voice_specific_details(all_text)
        
        # Merge details
        for key, value in voice_details.items():
            if value and not user_details.get(key):
                user_details[key] = value
        
        print(f"📋 Final extracted details: {user_details}")
        
        # Save to database
        database.save_user_details(session_id, user_details)
        
        # Check for scheduling intent and create appointment if complete
        has_name = bool(user_details.get('name'))
        has_contact = bool(user_details.get('phone') or user_details.get('email'))
        has_purpose = bool(user_details.get('purpose'))
        
        if has_name and has_contact and has_purpose:
            print("🎯 Voice: All details collected, attempting scheduling...")
            
            # Set default timing if not provided
            if not user_details.get('datetime_parsed'):
                from datetime import datetime, timedelta
                default_time = datetime.now().replace(hour=14, minute=0) + timedelta(days=1)
                user_details['datetime_parsed'] = default_time
            
            calendar_event = create_calendar_event_enhanced(user_details)
            email_sent = False
            
            if calendar_event and user_details.get('email'):
                email_sent = send_confirmation_email_enhanced(user_details, calendar_event)
            
            database.update_scheduling_info(
                session_id=session_id,
                calendar_event_id=calendar_event.get('event_id') if calendar_event else None,
                email_sent=email_sent
            )
        
        return True
        
    except Exception as e:
        print(f"Voice completion error: {e}")
        import traceback
        traceback.print_exc()
        return False

def extract_voice_specific_details(conversation_text):
    """Voice-specific detail extraction with phonetic matching"""
    details = {}
    
    # Voice-optimized email patterns
    email_patterns = [
        r'(\w+\d*@\w+\.\w+)',  # Simple pattern
        r'([a-zA-Z0-9._%+-]+\s*@\s*[a-zA-Z0-9.-]+\s*\.\s*[a-zA-Z]{2,})',  # With spaces
    ]
    
    for pattern in email_patterns:
        match = re.search(pattern, conversation_text, re.IGNORECASE)
        if match:
            email = match.group(1).replace(' ', '').lower()
            if '@' in email and '.' in email:
                details['email'] = email
                break
    
    # Voice-optimized phone patterns
    phone_patterns = [
        r'(\d{3}[-.\s]?\d{3}[-.\s]?\d{4})',
        r'(\+?63\s?9\d{2}[-.\s]?\d{3}[-.\s]?\d{4})',
        r'(09\d{2}[-.\s]?\d{3}[-.\s]?\d{4})',
    ]
    
    for pattern in phone_patterns:
        match = re.search(pattern, conversation_text)
        if match:
            phone = re.sub(r'[^\d+]', '', match.group(1))
            if len(phone) >= 10:
                details['phone'] = phone
                break
    
    return details
    
@socketio.on('end_voice_session')
def handle_end_voice_session(data):
    """
    Handle explicit end of voice session from frontend.
    This gives users a way to manually trigger session completion processing.
    """
    sid = request.sid
    session_type = data.get('session_type', 'web_voice')
    
    print(f"🔚 Explicit voice session end for {sid} (type: {session_type})")
    
    if _db_initialized and session_type == 'web_voice':
        # Process completion in background
        threading.Thread(
            target=process_web_voice_completion,
            args=(sid,),
            daemon=True
        ).start()
        
        emit('session_end_acknowledged', {
            'message': 'Voice session ended. Processing your information...',
            'session_id': sid
        }, room=sid)
    else:
        emit('session_end_acknowledged', {
            'message': 'Session ended successfully.',
            'session_id': sid
        }, room=sid)

# --- TELEPHONY ROUTES ---
@app.route('/call', methods=['POST'])
def call():
    twilio_client = get_twilio_client() 
    if not twilio_client: 
        return jsonify({"error": "Calling service not configured."}), 500
    
    data = request.get_json()
    phone_number_to_call = data.get('phoneNumber')
    if not phone_number_to_call: 
        return jsonify({"error": "Phone number is required"}), 400
        
    try:
        clean_number = '+' + re.sub(r'\D', '', phone_number_to_call)
        print(f"--- Attempting to call cleaned number: {clean_number} ---")

        voice_url = f"{BASE_URL}/voice-call"
        status_callback_url = f"{BASE_URL}/call-status"
        
        call_instance = twilio_client.calls.create(
            to=clean_number, 
            from_=os.getenv("TWILIO_PHONE_NUMBER"), 
            url=voice_url,
            record=True,
            status_callback=status_callback_url,
            status_callback_event=['completed']
        )
        return jsonify({"status": call_instance.status})
    except Exception as e:
        print(f"Twilio call initiation failed: {e}")
        return jsonify({"error": f"Failed to initiate call: {e}"}), 500

@app.route('/voice-call', methods=['POST'])
def voice_call():
    tts_client = get_tts_client()
    call_sid = request.values.get('CallSid')
    if call_sid and _db_initialized:
        try:
            import database
            database.create_conversation(session_id=call_sid, conv_type='phone', language='en-US')
        except Exception as e:
            print(f"⚠️ Could not create phone conversation: {e}")
            
    response = VoiceResponse(); language = "en-US"
    try:
        initial_greeting = "Hello, thank you for calling InstaMed—your trusted partner for teleconsults and medicine delivery. How may I assist you today?"
        synthesis_input = texttospeech.SynthesisInput(text=initial_greeting)
        voice = texttospeech.VoiceSelectionParams(language_code=language, name=f"en-US-Standard-H")
        audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
        tts_response = tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
        filename = f"{call_sid}_greeting.mp3"; filepath = os.path.join(TEMP_AUDIO_DIR, filename)
        with open(filepath, "wb") as out: out.write(tts_response.audio_content)
        response.play(f"{BASE_URL}/audio/{filename}")
    except Exception as e:
        print(f"Error generating initial greeting audio: {e}")
        response.say("Hello, thank you for calling InstaMed—your trusted partner for teleconsults and medicine delivery. How may I assist you today?", voice='alice')
    action_url = f'/handle-voice-input?CallSid={call_sid}'
    response.append(Gather(input='speech', action=action_url, speech_timeout='auto', language=language))
    response.redirect(action_url, method='POST')
    return Response(str(response), mimetype='text/xml')

@app.route('/handle-voice-input', methods=['POST'])
def handle_voice_input():
    model = get_model(); tts_client = get_tts_client()
    call_sid = request.values.get('CallSid')
    call_status = request.values.get('CallStatus')
    response = VoiceResponse()
    language = "en-US"

    if call_status in ['completed', 'canceled', 'failed', 'no-answer']:
        return Response(str(response), mimetype='text/xml')

    user_speech_text = request.form.get('SpeechResult')
    action_url = f'/handle-voice-input?CallSid={call_sid}'

    if user_speech_text:
        try:
            print(f"--- Voice Input Received from [{call_sid}]: '{user_speech_text}' ---")
            
            # Only use database if ready
            vertex_history = []
            if _db_initialized:
                try:
                    import database
                    database.add_message(call_sid, 'user', [{'type': 'text', 'content': user_speech_text}])
                    history_from_db = database.get_history(call_sid)
                    vertex_history = [Content(parts=[Part.from_text(item['parts'][0])], role=item['role']) for item in history_from_db]
                except Exception as e:
                    print(f"⚠️ Database operation failed for voice call: {e}")
            
            chat_session = model.start_chat(history=vertex_history)
            # --- FIXED: Reverted logic to get a text-only response first. ---
            ai_response = chat_session.send_message(user_speech_text)
            ai_response_text = ai_response.text
            
            print(f"--- AI Voice Response for [{call_sid}]: '{ai_response_text}' ---")
            
            # Save response if database is ready
            if _db_initialized:
                try:
                    import database
                    database.add_message(call_sid, 'model', [{'type': 'text', 'content': ai_response_text}])
                except Exception as e:
                    print(f"⚠️ Could not save voice response to database: {e}")

            if "goodbye" in ai_response_text.strip().lower():
                print(f"--- AI indicated call end for phone user [{call_sid}]. Hanging up. ---")
                # --- FIXED: Generate the final "Goodbye" audio using the separate TTS client. ---
                synthesis_input = texttospeech.SynthesisInput(text="Goodbye.")
                voice = texttospeech.VoiceSelectionParams(language_code=language, name="en-US-Standard-H")
                audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
                tts_response = tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
                filename = f"{uuid.uuid4()}.mp3"; filepath = os.path.join(TEMP_AUDIO_DIR, filename)
                with open(filepath, "wb") as out: out.write(tts_response.audio_content)
                
                response.play(f"{BASE_URL}/audio/{filename}")
                response.hangup() # End the call
                return Response(str(response), mimetype='text/xml')
            
            # --- FIXED: Generate the main audio response using the separate TTS client. ---
            text_for_tts = ai_response_text.replace('*', '')
            synthesis_input = texttospeech.SynthesisInput(text=text_for_tts)
            voice = texttospeech.VoiceSelectionParams(language_code=language, name="en-US-Standard-H")
            audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
            tts_response = tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
            
            filename = f"{uuid.uuid4()}.mp3"
            filepath = os.path.join(TEMP_AUDIO_DIR, filename)
            with open(filepath, "wb") as out:
                out.write(tts_response.audio_content)

            gather = Gather(input='speech', action=action_url, speech_timeout='auto', language=language, bargeIn=True)
            gather.play(f"{BASE_URL}/audio/{filename}")
            response.append(gather)

        except Exception as e:
            print(f"Error during AI processing for voice call [{call_sid}]: {e}"); traceback.print_exc()
            response.say("My apologies, I encountered an error.", language=language)
            response.append(Gather(input='speech', action=action_url, speech_timeout='auto', language=language))
    else:
        response.say("I'm sorry, I didn't hear anything. Could you please repeat that?", language=language)
        response.append(Gather(input='speech', action=action_url, speech_timeout='auto', language=language))

    response.redirect(action_url, method='POST')
    return Response(str(response), mimetype='text/xml')

@app.route('/call-status', methods=['POST'])
def call_status():
    """Receives final call status webhook from Twilio to save recording and transcription."""
    call_sid = request.form.get('CallSid')
    call_status = request.form.get('CallStatus')  # Add this line
    recording_sid = request.form.get('RecordingSid')
    recording_url = request.form.get('RecordingUrl')
    transcription_text = request.form.get('TranscriptionText')

    print(f"--- Received Call-Status Webhook for [{call_sid}] with status: {call_status} ---")
    
    if not call_sid or not _db_initialized:
        status = "ignored (no CallSid)" if not call_sid else "ignored (DB not ready)"
        print(f"   - Webhook {status}")
        return Response("Webhook received but ignored.", status=200)

    try:
        details_to_update = {}
        if recording_sid:
            details_to_update['r_sid'] = recording_sid
        if recording_url:
            details_to_update['r_url'] = recording_url if recording_url.endswith('.mp3') else f"{recording_url}.mp3"
        if transcription_text:
            details_to_update['tr_text'] = transcription_text

        if details_to_update:
            print(f"   - Updating database for {call_sid} with: {details_to_update.keys()}")
            import database
            database.update_call_details(session_id=call_sid, details=details_to_update)
            print(f"   - ✅ Successfully updated database for {call_sid}")
        
        # NEW: Process call completion if call ended
        if call_status == 'completed':
            print(f"   - 📅 Call completed, processing user details and scheduling...")
            # Run this in background to avoid blocking the webhook response
            threading.Thread(
                target=process_call_completion, 
                args=(call_sid,), 
                daemon=True
            ).start()
            print(f"   - ✅ Call completion processing started in background")

    except Exception as e:
        print(f"   - ❌ Error processing call-status webhook for {call_sid}: {e}")
        traceback.print_exc()
        return Response("Error processing webhook", status=500)

    return Response("Webhook processed successfully", status=200)

@app.route('/test-setup')
def test_setup():
    """Test route to check calendar and email setup"""
    test_calendar_and_email_setup()
    return jsonify({'message': 'Check console for test results'})

@app.route('/api/voice-sessions')
def get_voice_sessions():
    """Get statistics about voice sessions (both web and phone)."""
    try:
        if not _db_initialized:
            return jsonify({'error': 'Database not available'}), 503
            
        import database
        conn = database.get_db_connection()
        cursor = conn.cursor()
        
        # Get voice session statistics
        cursor.execute("""
            SELECT 
                type,
                COUNT(*) as total,
                COUNT(CASE WHEN user_details_extracted = TRUE THEN 1 END) as with_details,
                COUNT(CASE WHEN calendar_event_id IS NOT NULL THEN 1 END) as scheduled,
                COUNT(CASE WHEN email_confirmation_sent = TRUE THEN 1 END) as emails_sent
            FROM chat 
            WHERE type IN ('phone', 'web_voice', 'web')
            GROUP BY type
        """)
        
        results = cursor.fetchall()
        
        stats = {}
        for row in results:
            stats[row[0]] = {
                'total_sessions': row[1],
                'details_extracted': row[2],
                'appointments_scheduled': row[3],
                'emails_sent': row[4]
            }
        
        return jsonify({
            'success': True,
            'voice_session_stats': stats
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

@app.route('/audio/<filename>')
def serve_audio(filename):
    return send_from_directory(TEMP_AUDIO_DIR, filename)

@app.route('/recording/<call_sid>')
def serve_secure_recording(call_sid):
    """
    Securely fetches a call recording from Twilio and streams it to the user.
    This acts as a proxy to avoid exposing credentials or protected URLs.
    """
    print(f"--- Received request for secure recording: {call_sid} ---")
    
    if not _db_initialized:
        print("   - ❌ DB not initialized. Cannot serve recording.")
        return abort(503, "Database service is not available.")

    try:
        import database
        recording_url = database.get_recording_url(call_sid)
        
        if not recording_url:
            print(f"   - ⚠️ Recording URL not found for SID: {call_sid}")
            return abort(404, "Recording not found.")
            
        twilio_client = get_twilio_client()
        if not twilio_client:
            print("   - ❌ Twilio client not configured. Cannot authenticate.")
            return abort(500, "Calling service is not configured.")
            
        # Get credentials safely from the client or environment
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        
        print(f"   - Authenticating and fetching from: {recording_url}")
        
        # Use requests to stream the audio file with authentication
        auth = (account_sid, auth_token)
        r = requests.get(recording_url, auth=auth, stream=True)

        # Check if the request to Twilio was successful
        if r.status_code != 200:
            print(f"   - ❌ Failed to fetch from Twilio. Status: {r.status_code}")
            return abort(r.status_code, "Failed to fetch recording from provider.")

        # Stream the content back to the user with the correct MIME type
        return Response(r.iter_content(chunk_size=1024), mimetype='audio/mpeg')

    except Exception as e:
        print(f"   - ❌ Unexpected error serving recording for {call_sid}: {e}")
        traceback.print_exc()
        return abort(500, "An internal error occurred.")
    
@app.route('/api/extract-details', methods=['POST'])
def extract_details():
    """API endpoint to manually extract user details from conversation text."""
    try:
        data = request.get_json()
        conversation_text = data.get('conversation_text', '')
        
        if not conversation_text:
            return jsonify({'error': 'No conversation text provided'}), 400
        
        user_details = extract_user_details_enhanced(conversation_text)
        return jsonify({
            'success': True,
            'user_details': user_details
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/schedule-appointment', methods=['POST'])
def schedule_appointment():
    """API endpoint to manually schedule an appointment."""
    try:
        data = request.get_json()
        user_details = data.get('user_details', {})
        
        if not user_details.get('name'):
            return jsonify({'error': 'User name is required'}), 400
        
        # Create calendar event
        calendar_event = create_calendar_event_enhanced(user_details)
        
        # Send confirmation email
        email_sent = False
        if user_details.get('email') and calendar_event:
            email_sent = send_confirmation_email_enhanced(user_details, calendar_event)
        
        return jsonify({
            'success': True,
            'calendar_event': calendar_event,
            'email_sent': email_sent
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    # Database is already initializing in background
    print("🚀 Starting Flask-SocketIO server...")
    socketio.run(app, host='0.0.0.0', port=5001)