#!/usr/bin/env python3
"""
Candle Store - Run Script
A simple script to start the Flask application
"""

import os
from candle_store import create_app

# Set default environment variables
os.environ.setdefault('FLASK_APP', 'candle_store')
os.environ.setdefault('FLASK_ENV', 'development')

# Create the application
app = create_app()

if __name__ == '__main__':
    print("🕯️  Starting Candle Store...")
    print("📍 Server will be available at: http://localhost:5000")
    print("👤 Admin login: admin / admin123")
    print("👤 Test user: testuser / user123")
    print("🛑 Press Ctrl+C to stop the server")
    print("-" * 50)
    
    # Run the application
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    ) 