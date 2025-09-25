#!/usr/bin/env python3
"""
Database Connection Test Script for InstaMed CMS
Tests various connection methods to help diagnose database connectivity issues
"""

import os
import sys
from dotenv import load_dotenv
import mysql.connector
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

# Load environment variables
load_dotenv()

def test_basic_mysql_connection():
    """Test basic MySQL connection using mysql.connector"""
    print("\n🔍 Testing Basic MySQL Connection...")
    
    try:
        config = {
            'host': os.getenv('DB_HOST', 'cai.instamedications.com'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', '$l92Lo7qTB@037HGTnps_'),
            'database': os.getenv('DB_NAME', 'instamed_ai'),
            'connection_timeout': 15,
            'autocommit': True
        }
        
        print(f"   Host: {config['host']}")
        print(f"   Port: {config['port']}")
        print(f"   User: {config['user']}")
        print(f"   Database: {config['database']}")
        
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        
        # Test basic query
        cursor.execute("SELECT 1 as test")
        result = cursor.fetchone()
        
        if result and result[0] == 1:
            print("✅ Basic MySQL connection successful!")
            
            # Test if chat table exists
            cursor.execute("SHOW TABLES LIKE 'chat'")
            chat_table = cursor.fetchone()
            
            if chat_table:
                print("✅ Chat table found in database")
                
                # Get count of chat records
                cursor.execute("SELECT COUNT(*) FROM chat WHERE inactive = 0")
                count = cursor.fetchone()[0]
                print(f"✅ Found {count} active chat records")
                
                # Get sample record
                cursor.execute("SELECT id, id_ses, type, user_name, dt_inserted FROM chat WHERE inactive = 0 LIMIT 1")
                sample = cursor.fetchone()
                if sample:
                    print(f"📄 Sample record: ID={sample[0]}, Session={sample[1]}, Type={sample[2]}, User={sample[3]}")
                
            else:
                print("⚠️  Chat table not found in database")
                
                # List available tables
                cursor.execute("SHOW TABLES")
                tables = cursor.fetchall()
                print(f"Available tables: {[table[0] for table in tables]}")
                
        cursor.close()
        conn.close()
        return True
        
    except mysql.connector.Error as e:
        print(f"❌ MySQL connection failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_sqlalchemy_connection():
    """Test SQLAlchemy connection"""
    print("\n🔍 Testing SQLAlchemy Connection...")
    
    try:
        # Build connection URL
        host = os.getenv('DB_HOST', 'cai.instamedications.com')
        port = os.getenv('DB_PORT', 3306)
        user = os.getenv('DB_USER', 'root')
        password = os.getenv('DB_PASSWORD', '$l92Lo7qTB@037HGTnps_')
        database = os.getenv('DB_NAME', 'instamed_ai')
        
        # URL encode password to handle special characters
        encoded_password = quote_plus(password)
        
        database_url = f"mysql+mysqlconnector://{user}:{encoded_password}@{host}:{port}/{database}"
        print(f"   Connection URL: mysql+mysqlconnector://{user}:***@{host}:{port}/{database}")
        
        engine = create_engine(
            database_url,
            echo=False,
            pool_pre_ping=True,
            connect_args={"connection_timeout": 15}
        )
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test"))
            test_result = result.fetchone()
            
            if test_result and test_result[0] == 1:
                print("✅ SQLAlchemy connection successful!")
                return True
            else:
                print("⚠️  SQLAlchemy connected but test query failed")
                return False
                
    except Exception as e:
        print(f"❌ SQLAlchemy connection failed: {e}")
        return False

def test_network_connectivity():
    """Test basic network connectivity to the host"""
    print("\n🔍 Testing Network Connectivity...")
    
    import socket
    
    host = os.getenv('DB_HOST', 'cai.instamedications.com')
    port = int(os.getenv('DB_PORT', 3306))
    
    print(f"   Testing connection to {host}:{port}")
    
    try:
        sock = socket.create_connection((host, port), timeout=10)
        sock.close()
        print(f"✅ Network connection to {host}:{port} successful!")
        return True
    except socket.timeout:
        print(f"❌ Connection to {host}:{port} timed out")
        return False
    except socket.error as e:
        print(f"❌ Network connection failed: {e}")
        return False

def main():
    print("🚀 InstaMed Database Connection Diagnostic Tool")
    print("=" * 50)
    
    print(f"Environment Configuration:")
    print(f"  DB_HOST: {os.getenv('DB_HOST', 'cai.instamedications.com')}")
    print(f"  DB_PORT: {os.getenv('DB_PORT', 3306)}")
    print(f"  DB_NAME: {os.getenv('DB_NAME', 'instamed_ai')}")
    print(f"  DB_USER: {os.getenv('DB_USER', 'root')}")
    print(f"  DB_PASSWORD: {'*' * len(os.getenv('DB_PASSWORD', ''))}")
    
    # Run all tests
    results = []
    
    results.append(("Network Connectivity", test_network_connectivity()))
    results.append(("Basic MySQL Connection", test_basic_mysql_connection()))
    results.append(("SQLAlchemy Connection", test_sqlalchemy_connection()))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {test_name}: {status}")
    
    successful_tests = sum(1 for _, success in results if success)
    total_tests = len(results)
    
    print(f"\nOverall: {successful_tests}/{total_tests} tests passed")
    
    if successful_tests == total_tests:
        print("🎉 All tests passed! Database should be accessible.")
    elif successful_tests == 0:
        print("💡 All tests failed. Check network connectivity and server configuration.")
    else:
        print("⚠️  Some tests passed. Database might be partially accessible.")

if __name__ == "__main__":
    main()