#!/usr/bin/env python3
"""
Script to add sample products with sale prices and featured status
"""

import sqlite3
import os
from werkzeug.security import generate_password_hash

def get_db():
    """Get database connection"""
    db_path = os.path.join(os.path.dirname(__file__), 'candle_store.db')
    return sqlite3.connect(db_path)

def add_sample_products():
    """Add sample products with sale prices and featured status"""
    db_conn = get_db()
    
    # Sample products with sale prices and featured status
    sample_products = [
        {
            'name': 'Lavender Dreams',
            'slug': 'lavender-dreams',
            'description': 'A soothing lavender-scented candle perfect for relaxation and stress relief. Made with natural soy wax and pure lavender essential oils.',
            'short_description': 'Soothing lavender for ultimate relaxation',
            'price': 18.00,
            'sale_price': 14.99,
            'stock_quantity': 25,
            'sku': 'LD001',
            'category_id': 1,  # Aromatherapy
            'image_url': 'static/images/lavender.HEIC',
            'is_featured': True,
            'is_active': True
        },
        {
            'name': 'Vanilla Comfort',
            'slug': 'vanilla-comfort',
            'description': 'Warm and comforting vanilla-scented candle that creates a cozy atmosphere. Perfect for creating a welcoming home environment.',
            'short_description': 'Warm vanilla for cozy comfort',
            'price': 16.50,
            'sale_price': 12.99,
            'stock_quantity': 30,
            'sku': 'VC002',
            'category_id': 2,  # Decorative
            'image_url': 'static/images/jasmine.jpeg',
            'is_featured': True,
            'is_active': True
        },
        {
            'name': 'Citrus Burst',
            'slug': 'citrus-burst',
            'description': 'Energizing citrus blend with notes of lemon, lime, and orange. Perfect for morning routines and boosting productivity.',
            'short_description': 'Energizing citrus blend',
            'price': 15.00,
            'sale_price': 11.99,
            'stock_quantity': 20,
            'sku': 'CB003',
            'category_id': 1,  # Aromatherapy
            'image_url': 'static/images/snow.jpg',
            'is_featured': False,
            'is_active': True
        },
        {
            'name': 'Rose Romance',
            'slug': 'rose-romance',
            'description': 'Elegant rose-scented candle with romantic floral notes. Perfect for romantic evenings and special occasions.',
            'short_description': 'Romantic rose fragrance',
            'price': 19.99,
            'sale_price': 15.99,
            'stock_quantity': 15,
            'sku': 'RR004',
            'category_id': 2,  # Decorative
            'image_url': 'static/images/placeholder.jpg',
            'is_featured': True,
            'is_active': True
        },
        {
            'name': 'Ocean Breeze',
            'slug': 'ocean-breeze',
            'description': 'Fresh and clean ocean-inspired scent that brings the seaside indoors. Great for meditation and stress relief.',
            'short_description': 'Fresh ocean breeze scent',
            'price': 17.50,
            'sale_price': 13.99,
            'stock_quantity': 18,
            'sku': 'OB005',
            'category_id': 1,  # Aromatherapy
            'image_url': 'static/images/christmas2.HEIC',
            'is_featured': False,
            'is_active': True
        },
        {
            'name': 'Cinnamon Spice',
            'slug': 'cinnamon-spice',
            'description': 'Warm and spicy cinnamon candle perfect for cozy evenings and holiday celebrations. Creates a festive atmosphere.',
            'short_description': 'Warm cinnamon spice',
            'price': 16.00,
            'sale_price': 12.99,
            'stock_quantity': 22,
            'sku': 'CS006',
            'category_id': 3,  # Seasonal
            'image_url': 'static/images/christmas.HEIC',
            'is_featured': True,
            'is_active': True
        },
        {
            'name': 'Jasmine Serenity',
            'slug': 'jasmine-serenity',
            'description': 'Exotic jasmine-scented candle for deep relaxation and meditation. Helps create a peaceful and serene environment.',
            'short_description': 'Exotic jasmine for serenity',
            'price': 20.00,
            'sale_price': 16.99,
            'stock_quantity': 12,
            'sku': 'JS007',
            'category_id': 1,  # Aromatherapy
            'image_url': 'static/images/jasmine.jpeg',
            'is_featured': False,
            'is_active': True
        },
        {
            'name': 'Sage Wisdom',
            'slug': 'sage-wisdom',
            'description': 'Purifying sage-scented candle for cleansing and clarity. Perfect for meditation and spiritual practices.',
            'short_description': 'Purifying sage wisdom',
            'price': 18.50,
            'sale_price': 14.99,
            'stock_quantity': 16,
            'sku': 'SW008',
            'category_id': 1,  # Aromatherapy
            'image_url': 'static/images/placeholder.jpg',
            'is_featured': False,
            'is_active': True
        }
    ]
    
    try:
        # Check if products already exist
        existing_products = db_conn.execute("SELECT slug FROM products").fetchall()
        existing_slugs = [row[0] for row in existing_products]
        
        added_count = 0
        for product in sample_products:
            if product['slug'] not in existing_slugs:
                db_conn.execute("""
                    INSERT INTO products (name, slug, description, short_description, price, sale_price, 
                                        stock_quantity, sku, category_id, image_url, is_featured, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    product['name'], product['slug'], product['description'], product['short_description'],
                    product['price'], product['sale_price'], product['stock_quantity'], product['sku'],
                    product['category_id'], product['image_url'], product['is_featured'], product['is_active']
                ))
                added_count += 1
                print(f"Added product: {product['name']}")
            else:
                print(f"Product already exists: {product['name']}")
        
        db_conn.commit()
        print(f"\nSuccessfully added {added_count} new products!")
        
        # Show summary
        total_products = db_conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        featured_products = db_conn.execute("SELECT COUNT(*) FROM products WHERE is_featured = 1").fetchone()[0]
        sale_products = db_conn.execute("SELECT COUNT(*) FROM products WHERE sale_price IS NOT NULL").fetchone()[0]
        
        print(f"\nDatabase Summary:")
        print(f"Total products: {total_products}")
        print(f"Featured products: {featured_products}")
        print(f"Products on sale: {sale_products}")
        
    except Exception as e:
        print(f"Error adding products: {e}")
        db_conn.rollback()
    finally:
        db_conn.close()

if __name__ == '__main__':
    print("Adding sample products with sale prices and featured status...")
    add_sample_products()
    print("Done!") 