from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from .db import get_db
from functools import wraps
from datetime import datetime, timedelta
import sqlite3

bp = Blueprint('admin_customers', __name__, url_prefix='/admin/customers')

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

@bp.route('/')
@admin_required
def customer_list():
    """Customer list with search and filtering"""
    db_conn = get_db()
    
    # Get search parameters
    search = request.args.get('search', '')
    segment = request.args.get('segment', '')
    sort_by = request.args.get('sort', 'created_at')
    sort_order = request.args.get('order', 'desc')
    
    # Build query
    query = """
        SELECT u.*, 
               COUNT(o.id) as total_orders,
               SUM(o.total) as total_spent,
               MAX(o.created_at) as last_order_date
        FROM users u
        LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.is_admin = 0
    """
    params = []
    
    if search:
        query += " AND (u.username LIKE ? OR u.email LIKE ? OR u.first_name LIKE ? OR u.last_name LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term, search_term])
    
    query += " GROUP BY u.id"
    
    # Apply segmentation
    if segment == 'vip':
        query += " HAVING total_spent >= 100"
    elif segment == 'regular':
        query += " HAVING total_spent >= 50 AND total_spent < 100"
    elif segment == 'new':
        query += " HAVING total_orders = 0 OR total_orders IS NULL"
    elif segment == 'inactive':
        query += " HAVING last_order_date < date('now', '-30 days') OR last_order_date IS NULL"
    
    # Apply sorting
    if sort_by == 'total_spent':
        query += f" ORDER BY total_spent {sort_order.upper()}"
    elif sort_by == 'total_orders':
        query += f" ORDER BY total_orders {sort_order.upper()}"
    elif sort_by == 'last_order':
        query += f" ORDER BY last_order_date {sort_order.upper()}"
    else:
        query += f" ORDER BY u.created_at {sort_order.upper()}"
    
    customers = db_conn.execute(query, params).fetchall()
    
    # Get customer statistics
    stats = get_customer_statistics(db_conn)
    
    return render_template('admin/customer_list.html',
                         customers=customers,
                         stats=stats,
                         search=search,
                         segment=segment,
                         sort_by=sort_by,
                         sort_order=sort_order)

@bp.route('/<int:customer_id>')
@admin_required
def customer_detail(customer_id):
    """Detailed customer profile"""
    db_conn = get_db()
    
    # Get customer info
    customer = db_conn.execute("""
        SELECT u.*, 
               COUNT(o.id) as total_orders,
               SUM(o.total) as total_spent,
               AVG(o.total) as avg_order_value,
               MAX(o.created_at) as last_order_date,
               MIN(o.created_at) as first_order_date
        FROM users u
        LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.id = ? AND u.is_admin = 0
        GROUP BY u.id
    """, (customer_id,)).fetchone()
    
    if not customer:
        flash('Customer not found.', 'error')
        return redirect(url_for('admin_customers.customer_list'))
    
    # Get customer orders
    orders = db_conn.execute("""
        SELECT o.*, COUNT(oi.id) as item_count
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        WHERE o.user_id = ?
        GROUP BY o.id
        ORDER BY o.created_at DESC
    """, (customer_id,)).fetchall()
    
    # Get customer segments
    segments = get_customer_segments(db_conn, customer)
    
    # Get communication history
    communications = get_communication_history(db_conn, customer_id)
    
    return render_template('admin/customer_detail.html',
                         customer=customer,
                         orders=orders,
                         segments=segments,
                         communications=communications)

@bp.route('/<int:customer_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_customer(customer_id):
    """Edit customer information"""
    db_conn = get_db()
    
    customer = db_conn.execute("SELECT * FROM users WHERE id = ? AND is_admin = 0", 
                              (customer_id,)).fetchone()
    
    if not customer:
        flash('Customer not found.', 'error')
        return redirect(url_for('admin_customers.customer_list'))
    
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        is_active = 'is_active' in request.form
        
        try:
            db_conn.execute("""
                UPDATE users 
                SET first_name = ?, last_name = ?, email = ?, phone = ?, 
                    is_active = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (first_name, last_name, email, phone, is_active, customer_id))
            db_conn.commit()
            flash('Customer updated successfully!', 'success')
            return redirect(url_for('admin_customers.customer_detail', customer_id=customer_id))
        except sqlite3.Error as e:
            flash(f'Error updating customer: {e}', 'error')
    
    return render_template('admin/edit_customer.html', customer=customer)

@bp.route('/<int:customer_id>/add-note', methods=['POST'])
@admin_required
def add_customer_note(customer_id):
    """Add a note to customer profile"""
    db_conn = get_db()
    note = request.form.get('note', '').strip()
    
    if not note:
        flash('Note cannot be empty.', 'error')
        return redirect(url_for('admin_customers.customer_detail', customer_id=customer_id))
    
    try:
        db_conn.execute("""
            INSERT INTO customer_notes (customer_id, admin_id, note, created_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """, (customer_id, request.session.get('user_id'), note))
        db_conn.commit()
        flash('Note added successfully!', 'success')
    except sqlite3.Error as e:
        flash(f'Error adding note: {e}', 'error')
    
    return redirect(url_for('admin_customers.customer_detail', customer_id=customer_id))

@bp.route('/segments')
@admin_required
def customer_segments():
    """Customer segmentation analysis"""
    db_conn = get_db()
    
    segments = {
        'vip': get_segment_customers(db_conn, 'vip'),
        'regular': get_segment_customers(db_conn, 'regular'),
        'new': get_segment_customers(db_conn, 'new'),
        'inactive': get_segment_customers(db_conn, 'inactive')
    }
    
    return render_template('admin/customer_segments.html', segments=segments)

@bp.route('/export')
@admin_required
def export_customers():
    """Export customer data to CSV"""
    db_conn = get_db()
    
    customers = db_conn.execute("""
        SELECT u.username, u.email, u.first_name, u.last_name, u.phone,
               u.created_at, u.is_active,
               COUNT(o.id) as total_orders,
               SUM(o.total) as total_spent
        FROM users u
        LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.is_admin = 0
        GROUP BY u.id
        ORDER BY u.created_at DESC
    """).fetchall()
    
    # Create CSV content
    csv_content = "Username,Email,First Name,Last Name,Phone,Created At,Active,Total Orders,Total Spent\n"
    for customer in customers:
        csv_content += f"{customer['username']},{customer['email']},{customer['first_name'] or ''},{customer['last_name'] or ''},{customer['phone'] or ''},{customer['created_at']},{customer['is_active']},{customer['total_orders']},{customer['total_spent'] or 0}\n"
    
    from flask import Response
    return Response(csv_content, mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=customers.csv'})

def get_customer_statistics(db_conn):
    """Get customer statistics"""
    # Total customers
    total_customers = db_conn.execute("SELECT COUNT(*) as count FROM users WHERE is_admin = 0").fetchone()['count']
    
    # Active customers (ordered in last 30 days)
    active_customers = db_conn.execute("""
        SELECT COUNT(DISTINCT u.id) as count 
        FROM users u
        JOIN orders o ON u.id = o.user_id
        WHERE u.is_admin = 0 AND o.created_at >= date('now', '-30 days')
    """).fetchone()['count']
    
    # New customers this month
    new_customers = db_conn.execute("""
        SELECT COUNT(*) as count FROM users 
        WHERE is_admin = 0 AND created_at >= date('now', 'start of month')
    """).fetchone()['count']
    
    # Average customer lifetime value
    avg_clv = db_conn.execute("""
        SELECT AVG(total_spent) as avg_clv FROM (
            SELECT u.id, SUM(o.total) as total_spent
            FROM users u
            LEFT JOIN orders o ON u.id = o.user_id
            WHERE u.is_admin = 0
            GROUP BY u.id
        )
    """).fetchone()['avg_clv'] or 0
    
    return {
        'total_customers': total_customers,
        'active_customers': active_customers,
        'new_customers': new_customers,
        'avg_clv': float(avg_clv)
    }

def get_customer_segments(db_conn, customer):
    """Get customer segments"""
    segments = []
    
    # VIP customers (spent $100+)
    if customer['total_spent'] and customer['total_spent'] >= 100:
        segments.append('VIP Customer')
    
    # Regular customers (spent $50-$99)
    elif customer['total_spent'] and customer['total_spent'] >= 50:
        segments.append('Regular Customer')
    
    # New customers (no orders)
    if not customer['total_orders'] or customer['total_orders'] == 0:
        segments.append('New Customer')
    
    # Inactive customers (no orders in 30 days)
    if customer['last_order_date']:
        last_order = datetime.strptime(customer['last_order_date'], '%Y-%m-%d %H:%M:%S')
        if last_order < datetime.now() - timedelta(days=30):
            segments.append('Inactive Customer')
    
    return segments

def get_communication_history(db_conn, customer_id):
    """Get communication history for customer"""
    # This would typically come from a communications table
    # For now, return empty list
    return []

def get_segment_customers(db_conn, segment):
    """Get customers for specific segment"""
    if segment == 'vip':
        return db_conn.execute("""
            SELECT u.*, COUNT(o.id) as total_orders, SUM(o.total) as total_spent
            FROM users u
            LEFT JOIN orders o ON u.id = o.user_id
            WHERE u.is_admin = 0
            GROUP BY u.id
            HAVING total_spent >= 100
            ORDER BY total_spent DESC
        """).fetchall()
    elif segment == 'regular':
        return db_conn.execute("""
            SELECT u.*, COUNT(o.id) as total_orders, SUM(o.total) as total_spent
            FROM users u
            LEFT JOIN orders o ON u.id = o.user_id
            WHERE u.is_admin = 0
            GROUP BY u.id
            HAVING total_spent >= 50 AND total_spent < 100
            ORDER BY total_spent DESC
        """).fetchall()
    elif segment == 'new':
        return db_conn.execute("""
            SELECT u.*, COUNT(o.id) as total_orders, SUM(o.total) as total_spent
            FROM users u
            LEFT JOIN orders o ON u.id = o.user_id
            WHERE u.is_admin = 0
            GROUP BY u.id
            HAVING total_orders = 0 OR total_orders IS NULL
            ORDER BY u.created_at DESC
        """).fetchall()
    elif segment == 'inactive':
        return db_conn.execute("""
            SELECT u.*, COUNT(o.id) as total_orders, SUM(o.total) as total_spent,
                   MAX(o.created_at) as last_order_date
            FROM users u
            LEFT JOIN orders o ON u.id = o.user_id
            WHERE u.is_admin = 0
            GROUP BY u.id
            HAVING last_order_date < date('now', '-30 days') OR last_order_date IS NULL
            ORDER BY last_order_date DESC
        """).fetchall()
    
    return [] 