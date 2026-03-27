#!/usr/bin/env python3
"""
Script to update admin and test user passwords in the database
"""
import sqlite3
from werkzeug.security import generate_password_hash

def update_user_passwords():
    # Connect to database
    db = sqlite3.connect('candles_db.db')
    
    # Update admin user password
    admin_password_hash = generate_password_hash('admin123', method="pbkdf2:sha256")
    db.execute(
        'UPDATE users SET password_hash = ? WHERE username = ?',
        (admin_password_hash, 'admin')
    )
    
    # Update test user password
    testuser_password_hash = generate_password_hash('user123', method="pbkdf2:sha256")
    db.execute(
        'UPDATE users SET password_hash = ? WHERE username = ?',
        (testuser_password_hash, 'testuser')
    )
    
    db.commit()
    
    print(f"✅ User passwords updated successfully!")
    print(f"👤 Admin - Username: admin, Password: admin123")
    print(f"👤 Test User - Username: testuser, Password: user123")
    
    db.close()

if __name__ == "__main__":
    update_user_passwords() 