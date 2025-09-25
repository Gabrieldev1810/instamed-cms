#!/usr/bin/env python3
"""
Database Connection Test Script
"""
import os
from config import get_settings
from database import test_connection

def main():
    print("🔍 InstaMed CMS Database Connection Test")
    print("=" * 50)
    
    # Load settings
    settings = get_settings()
    
    print(f"Database Type: {settings.DB_TYPE}")
    print(f"Database Host: {settings.DB_HOST}")
    print(f"Database Port: {settings.DB_PORT}")
    print(f"Database Name: {settings.DB_NAME}")
    print(f"Database User: {settings.DB_USER}")
    print(f"Database URL: {settings.database_url}")
    print()
    
    # Test connection
    print("🔌 Testing database connection...")
    success = test_connection()
    
    if success:
        print("✅ Database connection successful! Ready to start API server.")
    else:
        print("❌ Database connection failed. Please check:")
        print("  1. MySQL server is running")
        print("  2. Database credentials in .env are correct")
        print("  3. Database 'instamed_ai' exists")
        print("  4. User has proper permissions")
    
    return success

if __name__ == "__main__":
    main()