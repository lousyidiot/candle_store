-- Drop existing tables if they exist
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS categories;

-- Create categories table
CREATE TABLE categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create users table for authentication
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    first_name TEXT,
    last_name TEXT,
    phone TEXT,
    is_admin BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create products table with enhanced fields
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    slug TEXT UNIQUE,
    description TEXT,
    short_description TEXT,
    price REAL NOT NULL,
    sale_price REAL,
    cost_price REAL,
    sku TEXT UNIQUE,
    stock_quantity INTEGER DEFAULT 0,
    weight REAL,
    dimensions TEXT,
    image_url TEXT,
    category_id INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    is_featured BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories (id)
);

-- Create orders table with enhanced fields
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT UNIQUE NOT NULL,
    user_id INTEGER,
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'processing', 'shipped', 'delivered', 'cancelled')),
    subtotal REAL NOT NULL,
    tax_amount REAL DEFAULT 0,
    shipping_amount REAL DEFAULT 0,
    total REAL NOT NULL,
    shipping_address TEXT NOT NULL,
    billing_address TEXT,
    customer_name TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    customer_phone TEXT,
    notes TEXT,
    payment_method TEXT,
    payment_status TEXT DEFAULT 'pending' CHECK (payment_status IN ('pending', 'paid', 'failed', 'refunded')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

-- Create order_items table for order details
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    total_price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders (id),
    FOREIGN KEY (product_id) REFERENCES products (id)
);

-- Create order_history table for order activity tracking
CREATE TABLE order_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    admin_id INTEGER,
    action TEXT NOT NULL,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders (id),
    FOREIGN KEY (admin_id) REFERENCES users (id)
);

-- Create customer_notes table for customer management
CREATE TABLE customer_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    admin_id INTEGER NOT NULL,
    note TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES users (id),
    FOREIGN KEY (admin_id) REFERENCES users (id)
);

-- Create analytics_events table for tracking user behavior
CREATE TABLE analytics_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    event_type TEXT NOT NULL,
    event_data TEXT,
    ip_address TEXT,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

-- Create indexes for better performance
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_active ON products(is_active);
CREATE INDEX idx_products_featured ON products(is_featured);
CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_number ON orders(order_number);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_order_history_order ON order_history(order_id);
CREATE INDEX idx_order_history_admin ON order_history(admin_id);
CREATE INDEX idx_customer_notes_customer ON customer_notes(customer_id);
CREATE INDEX idx_customer_notes_admin ON customer_notes(admin_id);
CREATE INDEX idx_analytics_events_user ON analytics_events(user_id);
CREATE INDEX idx_analytics_events_type ON analytics_events(event_type);
CREATE INDEX idx_analytics_events_date ON analytics_events(created_at);

-- Insert sample categories
INSERT INTO categories (name, description) VALUES
    ('Aromatherapy', 'Candles designed for therapeutic benefits and relaxation'),
    ('Decorative', 'Beautiful candles that enhance home décor'),
    ('Seasonal', 'Candles perfect for specific seasons and holidays'),
    ('Gift', 'Special candles perfect for gifting'),
    ('Luxury', 'Premium candles with high-quality ingredients');

-- Insert sample products with enhanced data
INSERT INTO products (name, slug, description, short_description, price, sale_price, sku, stock_quantity, category_id, image_url, is_featured) VALUES
    ('Lavender Bliss', 'lavender-bliss', 'Relaxing lavender-scented candle perfect for unwinding after a long day. Made with natural soy wax and essential oils.', 'Soothing lavender for relaxation', 15.00, NULL, 'LB001', 50, 1, 'static/images/lavender.HEIC', TRUE),
    ('Citrus Delight', 'citrus-delight', 'Bright and zesty citrus candle that energizes any room. Perfect for morning routines and productivity.', 'Energizing citrus blend', 12.00, 10.00, 'CD002', 30, 1, 'static/images/snow.jpg', FALSE),
    ('Vanilla Dream', 'vanilla-dream', 'Sweet and creamy vanilla-scented candle with warm, comforting notes. Ideal for creating a cozy atmosphere.', 'Warm vanilla comfort', 18.00, NULL, 'VD003', 25, 2, 'static/images/jasmine.jpeg', TRUE),
    ('Rose Garden', 'rose-garden', 'Elegant rose-scented candle with a romantic floral fragrance. Perfect for romantic evenings and special occasions.', 'Romantic rose fragrance', 16.50, NULL, 'RG004', 40, 2, 'static/images/placeholder.jpg', FALSE),
    ('Ocean Breeze', 'ocean-breeze', 'Fresh and clean ocean-inspired scent that brings the seaside indoors. Great for meditation and stress relief.', 'Fresh ocean scent', 14.00, 12.00, 'OB005', 35, 1, 'static/images/christmas2.HEIC', FALSE),
    ('Cinnamon Spice', 'cinnamon-spice', 'Warm and spicy cinnamon candle perfect for cozy evenings and holiday celebrations.', 'Warm cinnamon spice', 13.50, NULL, 'CS006', 45, 3, 'static/images/christmas.HEIC', TRUE);

-- Insert sample admin user (password is 'admin123')
INSERT INTO users (username, email, password_hash, first_name, last_name, is_admin, email_verified) VALUES 
    ('admin', 'admin@candleshop.com', 'pbkdf2:sha512:260000$yElf4li2OfJ3JEGM$5068acbda1a9dcef154db0e715810ded89e0203d6d4e99174df9424b067c780f9a5f45f41c462531ef521872070dccadc2fa8d5446fb746e343cc1587043e852', 'Admin', 'User', TRUE, TRUE);

-- Insert sample regular user (password is 'user123')
INSERT INTO users (username, email, password_hash, first_name, last_name, is_admin, email_verified) VALUES 
    ('testuser', 'user@example.com', 'scrypt:32768:8:1$ABCDef2O8h4mJ7Yt$1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d', 'Test', 'User', FALSE, TRUE);

-- Insert sample orders
INSERT INTO orders (order_number, user_id, status, subtotal, tax_amount, shipping_amount, total, shipping_address, customer_name, customer_email, payment_status) VALUES
    ('ORD-2024-001', 2, 'delivered', 33.00, 2.64, 5.00, 40.64, '123 Main St, City, State 12345', 'John Doe', 'john@example.com', 'paid'),
    ('ORD-2024-002', 2, 'processing', 15.00, 1.20, 5.00, 21.20, '456 Oak Ave, Town, State 67890', 'Jane Smith', 'jane@example.com', 'paid'),
    ('ORD-2024-003', 2, 'shipped', 45.50, 3.64, 5.00, 54.14, '789 Pine Rd, Village, State 11111', 'Bob Johnson', 'bob@example.com', 'paid');

-- Insert sample order items
INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, total_price) VALUES
    (1, 1, 'Lavender Bliss', 1, 15.00, 15.00),
    (1, 3, 'Vanilla Dream', 1, 18.00, 18.00),
    (2, 1, 'Lavender Bliss', 1, 15.00, 15.00),
    (3, 2, 'Citrus Delight', 2, 12.00, 24.00),
    (3, 4, 'Rose Garden', 1, 16.50, 16.50),
    (3, 6, 'Cinnamon Spice', 1, 13.50, 13.50);