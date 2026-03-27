from flask import Blueprint, render_template, jsonify, request
from datetime import datetime, timedelta
import sqlite3
from .db import get_db
from functools import wraps

bp = Blueprint('admin_analytics', __name__, url_prefix='/admin/analytics')

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask import session, flash, redirect, url_for
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        if not session.get('is_admin', False):
            flash('Admin access required.', 'error')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/dashboard')
@admin_required
def analytics_dashboard():
    """Enhanced analytics dashboard with charts and insights"""
    db_conn = get_db()
    
    # Get date range (last 30 days by default)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    # Sales Analytics
    sales_data = get_sales_analytics(db_conn, start_date, end_date)
    
    # Customer Analytics
    customer_data = get_customer_analytics(db_conn)
    
    # Product Analytics
    product_data = get_product_analytics(db_conn)
    
    # Inventory Analytics
    inventory_data = get_inventory_analytics(db_conn)
    
    return render_template('admin/analytics_dashboard.html',
                         sales_data=sales_data,
                         customer_data=customer_data,
                         product_data=product_data,
                         inventory_data=inventory_data)

@bp.route('/api/sales-chart')
@admin_required
def sales_chart_data():
    """API endpoint for sales chart data"""
    db_conn = get_db()
    days = request.args.get('days', 30, type=int)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    # Get daily sales data
    daily_sales = db_conn.execute("""
        SELECT DATE(created_at) as date, 
               COUNT(*) as orders,
               SUM(total) as revenue
        FROM orders 
        WHERE created_at BETWEEN ? AND ?
        GROUP BY DATE(created_at)
        ORDER BY date
    """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchall()
    
    return jsonify({
        'labels': [row['date'] for row in daily_sales],
        'orders': [row['orders'] for row in daily_sales],
        'revenue': [float(row['revenue'] or 0) for row in daily_sales]
    })

@bp.route('/api/top-products')
@admin_required
def top_products_data():
    """API endpoint for top products data"""
    db_conn = get_db()
    
    top_products = db_conn.execute("""
        SELECT p.name, 
               COUNT(oi.id) as sales_count,
               SUM(oi.total_price) as total_revenue
        FROM products p
        LEFT JOIN order_items oi ON p.id = oi.product_id
        LEFT JOIN orders o ON oi.order_id = o.id
        WHERE o.payment_status = 'paid' OR o.payment_status IS NULL
        GROUP BY p.id, p.name
        ORDER BY sales_count DESC
        LIMIT 10
    """).fetchall()
    
    return jsonify({
        'products': [row['name'] for row in top_products],
        'sales': [row['sales_count'] for row in top_products],
        'revenue': [float(row['total_revenue'] or 0) for row in top_products]
    })

def get_sales_analytics(db_conn, start_date, end_date):
    """Get comprehensive sales analytics"""
    # Total revenue
    total_revenue = db_conn.execute("""
        SELECT SUM(total) as total FROM orders 
        WHERE payment_status = 'paid' AND created_at BETWEEN ? AND ?
    """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()['total'] or 0
    
    # Total orders
    total_orders = db_conn.execute("""
        SELECT COUNT(*) as count FROM orders 
        WHERE created_at BETWEEN ? AND ?
    """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()['count']
    
    # Average order value
    avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
    
    # Revenue growth (compare with previous period)
    prev_start = start_date - timedelta(days=(end_date - start_date).days)
    prev_revenue = db_conn.execute("""
        SELECT SUM(total) as total FROM orders 
        WHERE payment_status = 'paid' AND created_at BETWEEN ? AND ?
    """, (prev_start.strftime('%Y-%m-%d'), start_date.strftime('%Y-%m-%d'))).fetchone()['total'] or 0
    
    revenue_growth = ((total_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue > 0 else 0
    
    return {
        'total_revenue': float(total_revenue),
        'total_orders': total_orders,
        'avg_order_value': float(avg_order_value),
        'revenue_growth': round(revenue_growth, 2),
        'period': f"{start_date.strftime('%b %d')} - {end_date.strftime('%b %d')}"
    }

def get_customer_analytics(db_conn):
    """Get customer analytics"""
    # Total customers
    total_customers = db_conn.execute("""
        SELECT COUNT(*) as count FROM users WHERE is_admin = 0
    """).fetchone()['count']
    
    # New customers this month
    new_customers = db_conn.execute("""
        SELECT COUNT(*) as count FROM users 
        WHERE is_admin = 0 AND created_at >= date('now', 'start of month')
    """).fetchone()['count']
    
    # Top customers by order value
    top_customers = db_conn.execute("""
        SELECT u.username, u.email, COUNT(o.id) as orders, SUM(o.total) as total_spent
        FROM users u
        LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.is_admin = 0
        GROUP BY u.id, u.username, u.email
        ORDER BY total_spent DESC
        LIMIT 5
    """).fetchall()
    
    return {
        'total_customers': total_customers,
        'new_customers': new_customers,
        'top_customers': top_customers
    }

def get_product_analytics(db_conn):
    """Get product analytics"""
    # Total products
    total_products = db_conn.execute("SELECT COUNT(*) as count FROM products").fetchone()['count']
    
    # Low stock products
    low_stock_products = db_conn.execute("""
        SELECT name, stock_quantity FROM products 
        WHERE stock_quantity <= 10 AND is_active = 1
        ORDER BY stock_quantity ASC
        LIMIT 5
    """).fetchall()
    
    # Top selling products
    top_products = db_conn.execute("""
        SELECT p.name, COUNT(oi.id) as sales_count
        FROM products p
        LEFT JOIN order_items oi ON p.id = oi.product_id
        GROUP BY p.id, p.name
        ORDER BY sales_count DESC
        LIMIT 5
    """).fetchall()
    
    return {
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'top_products': top_products
    }

def get_inventory_analytics(db_conn):
    """Get inventory analytics"""
    # Total inventory value
    total_value = db_conn.execute("""
        SELECT SUM(stock_quantity * price) as total_value FROM products WHERE is_active = 1
    """).fetchone()['total_value'] or 0
    
    # Out of stock products
    out_of_stock = db_conn.execute("""
        SELECT COUNT(*) as count FROM products WHERE stock_quantity = 0 AND is_active = 1
    """).fetchone()['count']
    
    # Low stock products
    low_stock = db_conn.execute("""
        SELECT COUNT(*) as count FROM products WHERE stock_quantity <= 10 AND stock_quantity > 0 AND is_active = 1
    """).fetchone()['count']
    
    return {
        'total_value': float(total_value),
        'out_of_stock': out_of_stock,
        'low_stock': low_stock
    } 