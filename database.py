import os
import psycopg2
import mysql.connector
import json
import hashlib
import secrets
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

def test_db_connection():
    """Test database connection with detailed error reporting."""
    db_type = os.getenv('DB_TYPE', '').lower()
    print(f"🔍 Testing database connection...")
    print(f"   DB_TYPE: {db_type}")
    
    if not db_type:
        print("❌ ERROR: DB_TYPE not set in .env file")
        return False
    
    try:
        if db_type == 'postgresql':
            print("   Testing PostgreSQL connection...")
            print(f"   Host: {os.getenv('DB_HOST_PG')}")
            print(f"   Port: {os.getenv('DB_PORT_PG')}")
            print(f"   Database: {os.getenv('DB_NAME_PG')}")
            print(f"   User: {os.getenv('DB_USER_PG')}")
            
            conn = psycopg2.connect(
                dbname=os.getenv('DB_NAME_PG'),
                user=os.getenv('DB_USER_PG'),
                password=os.getenv('DB_PASSWORD_PG'),
                host=os.getenv('DB_HOST_PG'),
                port=os.getenv('DB_PORT_PG'),
                connect_timeout=10  # Add timeout
            )
            
        elif db_type == 'mysql':
            print("   Testing MySQL connection...")
            print(f"   Host: {os.getenv('DB_HOST_MYSQL')}")
            print(f"   Port: {os.getenv('DB_PORT_MYSQL')}")
            print(f"   Database: {os.getenv('DB_NAME_MYSQL')}")
            print(f"   User: {os.getenv('DB_USER_MYSQL')}")
            
            conn = mysql.connector.connect(
                database=os.getenv('DB_NAME_MYSQL'),
                user=os.getenv('DB_USER_MYSQL'),
                password=os.getenv('DB_PASSWORD_MYSQL'),
                host=os.getenv('DB_HOST_MYSQL'),
                port=int(os.getenv('DB_PORT_MYSQL', 3306)),
                connection_timeout=10  # Add timeout
            )
        else:
            print(f"❌ ERROR: Unsupported DB_TYPE '{db_type}'")
            return False
        
        print("✅ Database connection successful!")
        conn.close()
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return False
    except mysql.connector.Error as e:
        print(f"❌ MySQL connection failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected database error: {e}")
        return False

def get_db_connection():
    """Establishes a connection to the database with timeout."""
    db_type = os.getenv('DB_TYPE', '').lower()
    
    if db_type == 'postgresql':
        conn = psycopg2.connect(
            dbname=os.getenv('DB_NAME_PG'),
            user=os.getenv('DB_USER_PG'),
            password=os.getenv('DB_PASSWORD_PG'),
            host=os.getenv('DB_HOST_PG'),
            port=os.getenv('DB_PORT_PG'),
            connect_timeout=10
        )
    elif db_type == 'mysql':
        conn = mysql.connector.connect(
            database=os.getenv('DB_NAME_MYSQL'),
            user=os.getenv('DB_USER_MYSQL'),
            password=os.getenv('DB_PASSWORD_MYSQL'),
            host=os.getenv('DB_HOST_MYSQL'),
            port=int(os.getenv('DB_PORT_MYSQL', 3306)),
            connection_timeout=10
        )
    else:
        raise ValueError(f"Unsupported DB_TYPE '{db_type}' specified in .env file. Use 'postgresql' or 'mysql'")
        
    return conn

def get_db_type():
    """Returns the database type from environment."""
    return os.getenv('DB_TYPE', '').lower()

def init_db():
    print("🔧 Initializing database...")
    
    # First test the connection
    if not test_db_connection():
        print("❌ Database connection failed. Please check your .env configuration.")
        return False
    
    try:
        print("📊 Creating database tables...")
        conn = get_db_connection()
        cursor = conn.cursor()
        db_type = get_db_type()
        
        print(f"   Using database type: {db_type}")
        
        if db_type == 'postgresql':
            print("   Creating PostgreSQL table...")
            sql = '''
                CREATE TABLE IF NOT EXISTS chat (
                    id SERIAL PRIMARY KEY,
                    id_ses TEXT NOT NULL,
                    sid TEXT NOT NULL,
                    cid TEXT,
                    type TEXT NOT NULL,
                    lang VARCHAR(10) NOT NULL DEFAULT 'fil-PH',
                    msg JSONB NOT NULL DEFAULT '[]'::jsonb,
                    r_sid TEXT,
                    r_url TEXT,
                    tr_text TEXT,
                    inactive BOOLEAN DEFAULT FALSE,
                    archived BOOLEAN DEFAULT FALSE,
                    dt_inserted TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    dt_deleted TIMESTAMP WITH TIME ZONE,
                    dt_archived TIMESTAMP WITH TIME ZONE,
                    user_name TEXT,
                    user_phone TEXT,
                    user_email TEXT,
                    user_purpose TEXT,
                    preferred_date TEXT,
                    preferred_time TEXT,
                    calendar_event_id TEXT,
                    email_confirmation_sent BOOLEAN DEFAULT FALSE,
                    user_details_extracted BOOLEAN DEFAULT FALSE
                )
            '''
            
        elif db_type == 'mysql':
            print("   Creating MySQL table...")
            sql = '''
                CREATE TABLE IF NOT EXISTS chat (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    id_ses TEXT NOT NULL,
                    sid TEXT NOT NULL,
                    cid TEXT,
                    type TEXT NOT NULL,
                    lang VARCHAR(10) NOT NULL DEFAULT 'fil-PH',
                    msg JSON NOT NULL,
                    r_sid TEXT,
                    r_url TEXT,
                    tr_text TEXT,
                    inactive BOOLEAN DEFAULT FALSE,
                    archived BOOLEAN DEFAULT FALSE,
                    dt_inserted TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    dt_deleted TIMESTAMP NULL,
                    dt_archived TIMESTAMP NULL,
                    user_name TEXT,
                    user_phone TEXT,
                    user_email TEXT,
                    user_purpose TEXT,
                    preferred_date TEXT,
                    preferred_time TEXT,
                    calendar_event_id TEXT,
                    email_confirmation_sent BOOLEAN DEFAULT FALSE,
                    user_details_extracted BOOLEAN DEFAULT FALSE
                )
            '''
        
        print("   Executing CREATE TABLE statement...")
        cursor.execute(sql)
        conn.commit()
        print("✅ Chat table created successfully")
        
        # Test the table
        print("   Testing table access...")
        cursor.execute("SELECT COUNT(*) FROM chat")
        count = cursor.fetchone()[0]
        print(f"✅ Table test passed - current record count: {count}")
        
        print("🎉 Database initialization completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error during database initialization: {e}")
        print(f"   Error type: {type(e).__name__}")
        if conn:
            conn.rollback()
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def hash_password(password: str) -> str:
    """Hash password using SHA-256 with salt"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}${password_hash}"

def verify_password(password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    try:
        salt, stored_hash = hashed_password.split('$')
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return password_hash == stored_hash
    except ValueError:
        return False

def init_admin_users_table():
    """Initialize admin users table for authentication"""
    print("🔧 Initializing admin users table...")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        db_type = get_db_type()
        
        if db_type == 'postgresql':
            print("   Creating PostgreSQL admin_users table...")
            sql = '''
                CREATE TABLE IF NOT EXISTS admin_users (
                    id SERIAL PRIMARY KEY,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    first_name VARCHAR(100),
                    last_name VARCHAR(100),
                    role VARCHAR(50) DEFAULT 'admin',
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP WITH TIME ZONE,
                    login_attempts INT DEFAULT 0,
                    locked_until TIMESTAMP WITH TIME ZONE
                )
            '''
            
        elif db_type == 'mysql':
            print("   Creating MySQL admin_users table...")
            sql = '''
                CREATE TABLE IF NOT EXISTS admin_users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    first_name VARCHAR(100),
                    last_name VARCHAR(100),
                    role VARCHAR(50) DEFAULT 'admin',
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    last_login TIMESTAMP NULL,
                    login_attempts INT DEFAULT 0,
                    locked_until TIMESTAMP NULL,
                    INDEX idx_email (email),
                    INDEX idx_is_active (is_active)
                )
            '''
        
        print("   Executing CREATE TABLE statement...")
        cursor.execute(sql)
        conn.commit()
        print("✅ Admin users table created successfully")
        
        # Check if default admin exists
        cursor.execute("SELECT COUNT(*) FROM admin_users WHERE email = %s", ('admin@instamed.com',))
        admin_exists = cursor.fetchone()[0] > 0
        
        if not admin_exists:
            print("   Creating default admin user...")
            default_password = "Admin@2025!"
            hashed_password = hash_password(default_password)
            
            if db_type == 'postgresql':
                insert_sql = '''
                    INSERT INTO admin_users (email, password_hash, first_name, last_name, role)
                    VALUES (%s, %s, %s, %s, %s)
                '''
            else:  # mysql
                insert_sql = '''
                    INSERT INTO admin_users (email, password_hash, first_name, last_name, role)
                    VALUES (%s, %s, %s, %s, %s)
                '''
            
            cursor.execute(insert_sql, (
                'admin@instamed.com',
                hashed_password,
                'System',
                'Administrator',
                'super_admin'
            ))
            conn.commit()
            
            print("✅ Default admin user created:")
            print("   📧 Email: admin@instamed.com")
            print("   🔑 Password: Admin@2025!")
            print("   ⚠️  Please change this password after first login!")
        else:
            print("   Default admin user already exists")
        
        print("✅ Admin users table initialization completed!")
        return True
        
    except Exception as e:
        print(f"❌ Error during admin users table initialization: {e}")
        print(f"   Error type: {type(e).__name__}")
        if conn:
            conn.rollback()
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def authenticate_admin(email: str, password: str) -> dict:
    """Authenticate admin user and return user info"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get user info
        cursor.execute("""
            SELECT id, email, password_hash, first_name, last_name, role, is_active, 
                   login_attempts, locked_until
            FROM admin_users 
            WHERE email = %s
        """, (email,))
        
        user = cursor.fetchone()
        if not user:
            return {'success': False, 'message': 'Invalid credentials'}
        
        user_id, user_email, password_hash, first_name, last_name, role, is_active, login_attempts, locked_until = user
        
        # Check if account is locked
        if locked_until and locked_until > datetime.now():
            return {'success': False, 'message': 'Account temporarily locked. Try again later.'}
        
        # Check if account is active
        if not is_active:
            return {'success': False, 'message': 'Account disabled'}
        
        # Verify password
        if not verify_password(password, password_hash):
            # Increment login attempts
            new_attempts = login_attempts + 1
            locked_until = None
            
            # Lock account after 5 failed attempts for 30 minutes
            if new_attempts >= 5:
                locked_until = datetime.now() + timedelta(minutes=30)
            
            cursor.execute("""
                UPDATE admin_users 
                SET login_attempts = %s, locked_until = %s 
                WHERE id = %s
            """, (new_attempts, locked_until, user_id))
            conn.commit()
            
            return {'success': False, 'message': 'Invalid credentials'}
        
        # Reset login attempts and update last login
        cursor.execute("""
            UPDATE admin_users 
            SET login_attempts = 0, locked_until = NULL, last_login = %s 
            WHERE id = %s
        """, (datetime.now(), user_id))
        conn.commit()
        
        return {
            'success': True,
            'user': {
                'id': user_id,
                'email': user_email,
                'first_name': first_name,
                'last_name': last_name,
                'role': role,
                'full_name': f"{first_name} {last_name}" if first_name and last_name else user_email
            }
        }
        
    except Exception as e:
        print(f"❌ Error during authentication: {e}")
        return {'success': False, 'message': 'Authentication error'}
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def create_admin_user(email: str, password: str, first_name: str = None, last_name: str = None, role: str = 'admin') -> dict:
    """Create a new admin user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if email already exists
        cursor.execute("SELECT COUNT(*) FROM admin_users WHERE email = %s", (email,))
        if cursor.fetchone()[0] > 0:
            return {'success': False, 'message': 'Email already exists'}
        
        # Hash password
        hashed_password = hash_password(password)
        
        # Insert new user
        cursor.execute("""
            INSERT INTO admin_users (email, password_hash, first_name, last_name, role)
            VALUES (%s, %s, %s, %s, %s)
        """, (email, hashed_password, first_name, last_name, role))
        
        user_id = cursor.lastrowid
        conn.commit()
        
        return {
            'success': True,
            'message': 'Admin user created successfully',
            'user_id': user_id
        }
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        return {'success': False, 'message': 'Failed to create user'}
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def get_admin_users() -> list:
    """Get list of all admin users"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, email, first_name, last_name, role, is_active, created_at, last_login
            FROM admin_users 
            ORDER BY created_at DESC
        """)
        
        users = []
        for row in cursor.fetchall():
            users.append({
                'id': row[0],
                'email': row[1],
                'first_name': row[2],
                'last_name': row[3],
                'role': row[4],
                'is_active': row[5],
                'created_at': row[6],
                'last_login': row[7],
                'full_name': f"{row[2]} {row[3]}" if row[2] and row[3] else row[1]
            })
        
        return users
        
    except Exception as e:
        print(f"❌ Error getting admin users: {e}")
        return []
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def check_existing_scheduling(session_id):
    """Check if scheduling has already been processed for this session"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT calendar_event_id, email_confirmation_sent 
            FROM chat 
            WHERE sid = %s 
            AND calendar_event_id IS NOT NULL
            LIMIT 1
        """, (session_id,))
        
        result = cursor.fetchone()
        return bool(result)
        
    except Exception as e:
        print(f"Error checking existing scheduling: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()
            
# Rest of your database functions remain the same...
def create_or_get_chat(session_id, system_id, client_id=None, chat_type='web', language='fil-PH'):
    """Creates a new chat record or gets existing one."""
    conn = get_db_connection()
    cursor = conn.cursor()
    db_type = get_db_type()
    
    try:
        # Check if chat already exists
        if db_type == 'postgresql':
            cursor.execute("SELECT id FROM chat WHERE id_ses = %s AND inactive = FALSE", (session_id,))
        else:  # mysql
            cursor.execute("SELECT id FROM chat WHERE id_ses = %s AND inactive = FALSE", (session_id,))
        
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        # Create new chat record
        if db_type == 'postgresql':
            sql = """
                INSERT INTO chat (id_ses, sid, cid, type, lang, msg, r_sid, r_url, tr_text) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) 
                RETURNING id
            """
        else:  # mysql
            sql = """
                INSERT INTO chat (id_ses, sid, cid, type, lang, msg, r_sid, r_url, tr_text) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
        
        cursor.execute(sql, (session_id, system_id, client_id, chat_type, language, '[]', None, None, None))
        # values_to_insert = (session_id, system_id, client_id, chat_type, language, '[]', None, None, None)
        # cursor.execute(sql, values_to_insert)
        
        if db_type == 'postgresql':
            chat_id = cursor.fetchone()[0]
        else:  # mysql
            chat_id = cursor.lastrowid
        
        conn.commit()
        return chat_id
        
    except Exception as e:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

def add_message_to_chat(session_id, role, message_text, system_id, client_id=None, chat_type='web', language='fil-PH'):
    """Adds a message to the chat conversation."""
    conn = get_db_connection()
    cursor = conn.cursor()
    db_type = get_db_type()
    
    try:
        chat_id = create_or_get_chat(session_id, system_id, client_id, chat_type, language)
        
        # Get current messages
        if db_type == 'postgresql':
            cursor.execute("SELECT msg FROM chat WHERE id = %s", (chat_id,))
        else:  # mysql
            cursor.execute("SELECT msg FROM chat WHERE id = %s", (chat_id,))
        
        result = cursor.fetchone()
        current_messages = json.loads(result[0]) if result and result[0] else []
        
        # Add new message
        new_message = {
            "r": "1" if role == "user" else "2",
            "m": message_text
        }
        current_messages.append(new_message)
        
        # Update chat record
        if db_type == 'postgresql':
            cursor.execute(
                "UPDATE chat SET msg = %s::jsonb WHERE id = %s",
                (json.dumps(current_messages), chat_id)
            )
        else:  # mysql
            cursor.execute(
                "UPDATE chat SET msg = %s WHERE id = %s",
                (json.dumps(current_messages), chat_id)
            )
        
        conn.commit()
        
    except Exception as e:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

def get_chat_history(session_id, limit=20):
    """Retrieves and formats the last 'limit' messages for the Gemini API."""
    conn = get_db_connection()
    cursor = conn.cursor()
    db_type = get_db_type()
    
    try:
        if db_type == 'postgresql':
            cursor.execute("SELECT msg FROM chat WHERE id_ses = %s AND inactive = FALSE ORDER BY dt_inserted ASC", (session_id,))
        else:  # mysql
            cursor.execute("SELECT msg FROM chat WHERE id_ses = %s AND inactive = FALSE ORDER BY dt_inserted ASC", (session_id,))
        
        result = cursor.fetchone()
        
        if not result or not result[0]:
            print(f"No conversation history found for session {session_id}")
            return []
        
        try:
            messages = json.loads(result[0]) if isinstance(result[0], str) else result[0]
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON for session {session_id}: {e}")
            return []
        
        # Get recent messages based on limit
        recent_messages = messages[-limit:] if len(messages) > limit else messages
        
        # Convert to Gemini format
        history = []
        for msg in recent_messages:
            try:
                role = "user" if msg.get("r") == "1" else "model"
                message_text = msg.get("m", "")
                if message_text.strip():  # Only include non-empty messages
                    history.append({
                        'role': role,
                        'parts': [message_text]
                    })
            except Exception as e:
                print(f"Error processing message in history: {e}")
                continue
        
        return history
        
    except Exception as e:
        print(f"Error retrieving chat history for {session_id}: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

# Legacy function wrappers for backward compatibility
def create_conversation(session_id, conv_type, language):
    """
    Creates a new conversation record in the chat table if one doesn't already exist.
    This is the FIX for phone calls not being saved.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    db_type = get_db_type()
    
    try:
        # Step 1: Check if a record for this session already exists.
        if db_type == 'postgresql':
            cursor.execute("SELECT id FROM chat WHERE id_ses = %s", (session_id,))
        else:  # mysql
            cursor.execute("SELECT id FROM chat WHERE id_ses = %s", (session_id,))
        
        if cursor.fetchone():
            print(f"✅ Conversation for session {session_id} already exists. Skipping creation.")
            return

        # Step 2: If no record exists, create one.
        print(f"🔧 Creating new conversation record for session_id: {session_id}, type: {conv_type}")
        
        # We use the session_id for both id_ses and sid for simplicity with calls
        system_id = session_id 
        
        if db_type == 'postgresql':
            sql = """
                INSERT INTO chat (id_ses, sid, type, lang, msg, r_sid, r_url, tr_text) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
        else:  # mysql
            # For MySQL, we can be more explicit with the JSON array
            sql = """
                INSERT INTO chat (id_ses, sid, type, lang, msg, r_sid, r_url, tr_text) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
        
        # Execute the insert statement
        cursor.execute(sql, (session_id, system_id, conv_type, language, '[]', None, None, None))
        conn.commit()
        
        print(f"✅ Successfully created conversation for session: {session_id}")

    except Exception as e:
        print(f"❌ Error in create_conversation for session {session_id}: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

def add_message(session_id, role, parts, status='ok', error_info=None):
    """Legacy function - adds a message to the database."""
    message_text = ""
    if isinstance(parts, list):
        for part in parts:
            if isinstance(part, dict) and part.get('type') == 'text':
                message_text += part.get('content', '')
            elif isinstance(part, str):
                message_text += part
    elif isinstance(parts, str):
        message_text = parts
    
    if status != 'ok' and error_info:
        message_text = f"[ERROR: {error_info}]"
    
    add_message_to_chat(session_id, role, message_text, system_id='legacy')

def get_history(session_id, limit=20):
    """Legacy function - retrieves conversation history."""
    return get_chat_history(session_id, limit)

def save_user_details(session_id, user_details):
    """
    Save extracted user details to the database, now correctly handling db_type for robustness.
    
    Args:
        session_id: The session ID to update
        user_details: Dictionary containing user information
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    # CORRECTED: Explicitly get the db_type, following best practice.
    db_type = get_db_type() 
    
    try:
        # The logic to build the SET clause is database-agnostic, which is great.
        set_clauses = []
        values = []
        
        detail_mapping = {
            'name': 'user_name',
            'phone': 'user_phone', 
            'email': 'user_email',
            'purpose': 'user_purpose',
            'preferred_date': 'preferred_date',
            'preferred_time': 'preferred_time'
        }
        
        for key, db_column in detail_mapping.items():
            # Check if the key exists and has a non-empty value
            if user_details.get(key):
                set_clauses.append(f"{db_column} = %s")
                values.append(user_details[key])
        
        # Only proceed if there is something to update
        if not set_clauses:
            print(f"No new user details to save for session {session_id}")
            return False
            
        # Always mark that an attempt to extract details was made
        set_clauses.append("user_details_extracted = %s")
        values.append(True)
        
        values.append(session_id)  # For the WHERE clause
        
        # The SQL statement is standard and works for both, but the structure is now correct.
        sql = f"UPDATE chat SET {', '.join(set_clauses)} WHERE id_ses = %s"
        
        print(f"Saving user details for session {session_id} (DB: {db_type})")
        cursor.execute(sql, tuple(values))
        conn.commit()
        
        print(f"User details saved successfully for session: {session_id}")
        return True
        
    except Exception as e:
        print(f"Error saving user details for session {session_id}: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

# In database.py, replace your existing get_user_details function with this one:

def get_user_details(session_id):
    """
    Retrieve user details for a given session, now correctly handling db_type.
    
    Args:
        session_id: The session ID to look up
        
    Returns:
        Dictionary with user details or None if not found
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    # CORRECTED: Explicitly get the db_type.
    db_type = get_db_type()
    
    try:
        # This standard SQL query works on both PostgreSQL and MySQL
        sql = """
            SELECT user_name, user_phone, user_email, user_purpose, 
                   preferred_date, preferred_time
            FROM chat 
            WHERE id_ses = %s
            LIMIT 1
        """
        
        cursor.execute(sql, (session_id,))
        result = cursor.fetchone()
        
        if not result:
            return None # Return None if no record is found for the session
            
        # Construct the details dictionary from the query result
        details = {
            'name': result[0],
            'phone': result[1], 
            'email': result[2],
            'purpose': result[3],
            'preferred_date': result[4],
            'preferred_time': result[5]
        }
        # Filter out None values to keep the state clean
        return {k: v for k, v in details.items() if v is not None}
        
    except Exception as e:
        print(f"Error retrieving user details for session {session_id} (DB: {db_type}): {e}")
        return None
    finally:
        cursor.close()
        conn.close()

def update_scheduling_info(session_id, calendar_event_id=None, email_sent=False):
    """
    Update scheduling information after creating calendar event and sending email.
    
    Args:
        session_id: The session ID to update
        calendar_event_id: Google Calendar event ID (optional)
        email_sent: Whether confirmation email was sent
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        set_clauses = []
        values = []
        
        if calendar_event_id:
            set_clauses.append("calendar_event_id = %s")
            values.append(calendar_event_id)
            
        set_clauses.append("email_confirmation_sent = %s")
        values.append(email_sent)
        
        values.append(session_id)  # For WHERE clause
        
        sql = f"UPDATE chat SET {', '.join(set_clauses)} WHERE id_ses = %s"
        
        cursor.execute(sql, tuple(values))
        conn.commit()
        
        print(f"Scheduling info updated for session: {session_id}")
        return True
        
    except Exception as e:
        print(f"Error updating scheduling info for session {session_id}: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_pending_appointments():
    """
    Get all sessions with extracted user details that might need follow-up.
    Useful for admin dashboard or reporting.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        sql = """
            SELECT id_ses, user_name, user_phone, user_email, user_purpose,
                   preferred_date, preferred_time, calendar_event_id, 
                   email_confirmation_sent, dt_inserted, type
            FROM chat 
            WHERE user_details_extracted = TRUE 
            AND archived = FALSE 
            ORDER BY dt_inserted DESC
            LIMIT 50
        """
        
        cursor.execute(sql)
        results = cursor.fetchall()
        
        appointments = []
        for row in results:
            appointments.append({
                'session_id': row[0],
                'name': row[1],
                'phone': row[2],
                'email': row[3],
                'purpose': row[4],
                'preferred_date': row[5],
                'preferred_time': row[6],
                'calendar_event_id': row[7],
                'email_sent': row[8],
                'created_at': row[9],
                'type': row[10]
            })
            
        return appointments
        
    except Exception as e:
        print(f"Error retrieving pending appointments: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def update_call_details(session_id, details):
    """
    Updates a chat record with call details and user information.
    Enhanced version that can handle both recording details and user details.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Allowed database columns for security
    allowed_columns = [
        'r_sid', 'r_url', 'tr_text',  # Original recording details
        'user_name', 'user_phone', 'user_email', 'user_purpose',  # User details
        'preferred_date', 'preferred_time', 'calendar_event_id',  # Scheduling
        'email_confirmation_sent', 'user_details_extracted'  # Status flags
    ]
    
    # Build the SET part of the SQL query dynamically
    set_clauses = []
    values = []
    for key, value in details.items():
        if key in allowed_columns:
            set_clauses.append(f"{key} = %s")
            values.append(value)
            
    if not set_clauses:
        print("No valid details provided to update_call_details")
        return False

    values.append(session_id)
    
    try:
        sql = f"UPDATE chat SET {', '.join(set_clauses)} WHERE id_ses = %s"
        
        print(f"Executing SQL: {sql} with values: {values}")
        cursor.execute(sql, tuple(values))
        conn.commit()
        
        print(f"Successfully updated call details for session: {session_id}")
        return True
        
    except Exception as e:
        print(f"Error updating call details for session {session_id}: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_recording_url(session_id):
    """Retrieves the recording URL for a given session ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    db_type = get_db_type()
    
    try:
        if db_type == 'postgresql':
            cursor.execute("SELECT r_url FROM chat WHERE id_ses = %s", (session_id,))
        else:  # mysql
            cursor.execute("SELECT r_url FROM chat WHERE id_ses = %s", (session_id,))
        
        result = cursor.fetchone()
        
        if result and result[0]:
            return result[0]
        else:
            return None
            
    except Exception as e:
        print(f"❌ Error fetching recording URL for session {session_id}: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

# Test function you can run independently
if __name__ == "__main__":
    print("🧪 Running database connection test...")
    init_db()

    test_session = "test_session_123"
    test_details = {
        'name': 'John Doe',
        'phone': '+639123456789', 
        'email': 'john@example.com',
        'purpose': 'General checkup consultation'
    }
    
    print("Testing save_user_details...")
    save_user_details(test_session, test_details)
    
    print("Testing get_user_details...")
    retrieved_details = get_user_details(test_session)
    print(f"Retrieved: {retrieved_details}")
    
    print("Testing update_scheduling_info...")
    update_scheduling_info(test_session, calendar_event_id="test_event_123", email_sent=True)
    
    print("Testing get_pending_appointments...")
    appointments = get_pending_appointments()
    print(f"Found {len(appointments)} appointments")