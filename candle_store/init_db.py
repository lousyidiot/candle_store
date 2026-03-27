#!/usr/bin/env python3
"""
Database initialization script
"""

import sqlite3
import os

def init_db():
    """Initialize the database with schema"""
    db_path = os.path.join(os.path.dirname(__file__), 'candle_store.db')
    
    # Remove existing database if it exists
    if os.path.exists(db_path):
        os.remove(db_path)
        print("Removed existing database")
    
    # Read schema file
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r') as f:
        schema = f.read()
    
    # Create database and execute schema
    db_conn = sqlite3.connect(db_path)
    try:
        db_conn.executescript(schema)
        db_conn.commit()
        print("Database initialized successfully!")
        
        # Show summary
        total_products = db_conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        total_categories = db_conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        total_users = db_conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        
        print(f"\nDatabase Summary:")
        print(f"Products: {total_products}")
        print(f"Categories: {total_categories}")
        print(f"Users: {total_users}")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        db_conn.rollback()
    finally:
        db_conn.close()

if __name__ == '__main__':
    print("Initializing database...")
    init_db()
    print("Done!") 