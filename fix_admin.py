#!/usr/bin/env python3
"""
Script to check and fix admin user in the database
"""

import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

def get_db_path():
    """Get the database path"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Check root directory first
    root_db = os.path.join(current_dir, 'candles_db.db')
    if os.path.exists(root_db):
        return root_db
    # Fallback to instance directory
    return os.path.join(current_dir, 'candle_store', 'instance', 'candles_db.db')

def check_admin_user():
    """Check if admin user exists and has correct password"""
    db_path = get_db_path()
    
    if not os.path.exists(db_path):
        print(f"❌ Database not found at: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check if admin user exists
        admin_user = cursor.execute(
            "SELECT * FROM users WHERE username = 'admin'"
        ).fetchone()
        
        if not admin_user:
            print("❌ Admin user not found in database")
            return False
        
        print(f"✅ Admin user found:")
        print(f"   ID: {admin_user['id']}")
        print(f"   Username: {admin_user['username']}")
        print(f"   Email: {admin_user['email']}")
        print(f"   Is Admin: {admin_user['is_admin']}")
        print(f"   Is Active: {admin_user['is_active']}")
        print(f"   Created: {admin_user['created_at']}")
        
        # Test password
        test_password = "admin123"
        if check_password_hash(admin_user['password_hash'], test_password):
            print(f"✅ Password 'admin123' is correct")
            return True
        else:
            print(f"❌ Password 'admin123' is incorrect")
            return False
            
    except Exception as e:
        print(f"❌ Error checking admin user: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def create_admin_user():
    """Create admin user with correct password"""
    db_path = get_db_path()
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if admin user already exists
        existing = cursor.execute(
            "SELECT id FROM users WHERE username = 'admin'"
        ).fetchone()
        
        if existing:
            print("🔄 Admin user exists, updating password...")
            # Update password
            password_hash = generate_password_hash("admin123", method="pbkdf2:sha256")
            cursor.execute(
                "UPDATE users SET password_hash = ?, is_admin = 1, is_active = 1 WHERE username = 'admin'",
                (password_hash,)
            )
        else:
            print("🔄 Creating new admin user...")
            # Create new admin user
            password_hash = generate_password_hash("admin123", method="pbkdf2:sha256")
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, is_admin, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, ("admin", "admin@candlestore.com", password_hash, 1, 1))
        
        conn.commit()
        print("✅ Admin user created/updated successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def list_all_users():
    """List all users in the database"""
    db_path = get_db_path()
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        users = cursor.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        
        print(f"\n📋 All users in database ({len(users)} total):")
        print("-" * 80)
        for user in users:
            print(f"ID: {user['id']:2d} | Username: {user['username']:15s} | Email: {user['email']:25s} | Admin: {user['is_admin']} | Active: {user['is_active']}")
        
    except Exception as e:
        print(f"❌ Error listing users: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    print("🔍 Checking admin user...")
    
    if check_admin_user():
        print("\n✅ Admin user is ready!")
    else:
        print("\n🛠️  Fixing admin user...")
        if create_admin_user():
            print("\n✅ Admin user fixed!")
            check_admin_user()
        else:
            print("\n❌ Failed to fix admin user")
    
    # List all users
    list_all_users()
    
    print("\n🎯 Login credentials:")
    print("   Username: admin")
    print("   Password: admin123") 