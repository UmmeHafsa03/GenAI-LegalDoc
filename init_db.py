#!/usr/bin/env python3
"""
Database initialization script for LegalDoc AI.
Run this script to create all database tables.
"""

from backend.database import db_manager

def main():
    """Initialize database tables."""
    try:
        print("Creating database tables...")
        db_manager.create_tables()
        print("✅ Database tables created successfully!")
        
    except Exception as e:
        print(f"❌ Error creating database tables: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())