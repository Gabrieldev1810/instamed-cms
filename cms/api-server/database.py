from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func
from datetime import datetime
from config import get_settings

# Get database settings
settings = get_settings()

# Global variables for database state
engine = None
SessionLocal = None
database_available = False

# Create Base class
Base = declarative_base()

def init_database():
    """Initialize database connection with error handling"""
    global engine, SessionLocal, database_available
    
    try:
        print(f"🔄 Attempting to connect to database at {settings.DB_HOST}:{settings.DB_PORT}")
        print(f"   Database: {settings.DB_NAME}")
        print(f"   User: {settings.DB_USER}")
        
        # Create database engine with connection pooling and timeouts
        engine = create_engine(
            settings.database_url,
            echo=settings.DEBUG,  # Log SQL queries in debug mode
            pool_pre_ping=True,   # Validate connections before use
            pool_recycle=300,     # Recycle connections every 5 minutes
            connect_args={
                "connect_timeout": 10,  # 10 second connection timeout
                "autocommit": True,
            }
        )
        
        # Create SessionLocal class
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Test connection with specific timeout
        print("🔄 Testing database connection...")
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test"))
            test_result = result.fetchone()
            if test_result and test_result[0] == 1:
                print("✅ Database connection successful - test query returned expected result")
            else:
                print("⚠️  Database connected but test query returned unexpected result")
        
        database_available = True
        return True
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Database connection failed: {error_msg}")
        
        # Provide specific error guidance
        if "timeout" in error_msg.lower() or "10060" in error_msg:
            print("💡 Connection timeout - this usually means:")
            print("   • The database server is not accessible from this network")
            print("   • Firewall is blocking the connection")
            print("   • Database is not running on the specified host/port")
            print(f"   • Try checking if {settings.DB_HOST}:{settings.DB_PORT} is accessible")
        elif "10061" in error_msg:
            print("💡 Connection refused - this usually means:")
            print("   • Database service is not running")
            print("   • Wrong port number")
            print("   • Host address is incorrect")
        elif "access denied" in error_msg.lower():
            print("💡 Access denied - check username and password")
        
        print("📝 API will continue to run with mock data")
        database_available = False
        return False

# Database dependency with fallback
def get_db():
    """Database dependency that gracefully handles connection failures"""
    if not database_available or SessionLocal is None:
        # Return None if database is not available
        yield None
        return
        
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        print(f"❌ Database session error: {e}")
        yield None
    finally:
        if db:
            db.close()

# Chat model - matches existing InstaMed database structure
class Chat(Base):
    __tablename__ = "chat"
    
    id = Column(Integer, primary_key=True, index=True)
    id_ses = Column(Text, nullable=False, index=True)
    sid = Column(Text, nullable=False)
    cid = Column(Text)
    type = Column(Text, nullable=False)  # 'web' or 'phone'
    lang = Column(String(10), nullable=False, default='fil-PH')
    msg = Column(JSON, nullable=False, default=list)  # JSON array of messages
    r_sid = Column(Text)
    r_url = Column(Text)
    tr_text = Column(Text)
    inactive = Column(Boolean, default=False)
    archived = Column(Boolean, default=False)
    dt_inserted = Column(DateTime, default=func.now())
    dt_deleted = Column(DateTime)
    dt_archived = Column(DateTime)
    
    # User information fields
    user_name = Column(Text)
    user_phone = Column(Text)
    user_email = Column(Text)
    user_purpose = Column(Text)
    preferred_date = Column(Text)
    preferred_time = Column(Text)
    calendar_event_id = Column(Text)
    email_confirmation_sent = Column(Boolean, default=False)
    user_details_extracted = Column(Boolean, default=False)
    
    def __repr__(self):
        return f"<Chat(id={self.id}, session={self.id_ses}, type={self.type})>"

# Test database connection
def test_connection():
    """Test database connection"""
    return database_available

def get_database_status():
    """Get current database status"""
    return {
        "available": database_available,
        "engine_status": "connected" if engine and database_available else "disconnected",
        "database_url": settings.database_url if database_available else "unavailable"
    }