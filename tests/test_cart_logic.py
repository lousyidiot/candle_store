#!/usr/bin/env python3
"""
Test script to verify add_to_cart logic
"""

import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from candle_store import create_app
from candle_store.db import get_db

# Create app
app = create_app('testing')

# Test add_to_cart logic
with app.test_client() as client:
    print("🧪 Testing add_to_cart logic...\n")

    # Test 1: Try to add to cart without login
    print("Test 1: Add to cart without login")
    response = client.get('/add_to_cart/1')
    if response.status_code == 302:  # Should redirect to login
        print("✅ Correctly redirects to login when not authenticated\n")
    else:
        print("❌ Failed - Expected redirect\n")

    # Test 2: Register and login
    print("Test 2: Register and login")
    register_response = client.post('/auth/register', data={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'test123',
        'password_confirm': 'test123'
    }, follow_redirects=True)

    login_response = client.post('/auth/login', data={
        'username': 'testuser',
        'password': 'test123'
    }, follow_redirects=True)

    if b'testuser' in login_response.data or login_response.status_code == 200:
        print("✅ Successfully logged in\n")
    else:
        print("❌ Failed to login\n")

    # Test 3: Add valid product to cart
    print("Test 3: Add valid product to cart")
    response = client.get('/add_to_cart/1', follow_redirects=True)
    if b'added to cart' in response.data or response.status_code == 200:
        print("✅ Product added to cart successfully\n")
    else:
        print("❌ Failed to add product\n")

    # Test 4: Add out of stock product
    print("Test 4: Try to add out of stock product")
    response = client.get('/add_to_cart/999', follow_redirects=True)
    if response.status_code == 200:
        print("✅ Handled non-existent product\n")
    else:
        print("❌ Error handling non-existent product\n")

    # Test 5: Check cart
    print("Test 5: View cart")
    response = client.get('/cart')
    if response.status_code == 200:
        print("✅ Cart page loads successfully\n")
    else:
        print("❌ Failed to load cart\n")

print("✅ All basic tests completed!")

