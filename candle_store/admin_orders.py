from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from .db import get_db
from functools import wraps
from datetime import datetime, timedelta
import sqlite3

bp = Blueprint('admin_orders', __name__, url_prefix='/admin/orders')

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
def order_list():
    """Advanced order list with filtering and search"""
    db_conn = get_db()
    
    # Get filter parameters
    status = request.args.get('status', '')
    payment_status = request.args.get('payment_status', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    search = request.args.get('search', '')
    sort_by = request.args.get('sort', 'created_at')
    sort_order = request.args.get('order', 'desc')
    
    # Build query
    query = """
        SELECT o.*, u.username, u.email,
               COUNT(oi.id) as item_count,
               GROUP_CONCAT(p.name, ', ') as product_names
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        LEFT JOIN order_items oi ON o.id = oi.order_id
        LEFT JOIN products p ON oi.product_id = p.id
        WHERE 1=1
    """
    params = []
    
    if status:
        query += " AND o.status = ?"
        params.append(status)
    
    if payment_status:
        query += " AND o.payment_status = ?"
        params.append(payment_status)
    
    if date_from:
        query += " AND DATE(o.created_at) >= ?"
        params.append(date_from)
    
    if date_to:
        query += " AND DATE(o.created_at) <= ?"
        params.append(date_to)
    
    if search:
        query += " AND (o.order_number LIKE ? OR o.customer_name LIKE ? OR o.customer_email LIKE ? OR u.username LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term, search_term])
    
    query += " GROUP BY o.id"
    
    # Apply sorting
    if sort_by == 'total':
        query += f" ORDER BY o.total {sort_order.upper()}"
    elif sort_by == 'customer':
        query += f" ORDER BY o.customer_name {sort_order.upper()}"
    elif sort_by == 'status':
        query += f" ORDER BY o.status {sort_order.upper()}"
    else:
        query += f" ORDER BY o.created_at {sort_order.upper()}"
    
    orders = db_conn.execute(query, params).fetchall()
    
    # Get order statistics
    stats = get_order_statistics(db_conn)
    
    return render_template('admin/order_list.html',
                         orders=orders,
                         stats=stats,
                         status=status,
                         payment_status=payment_status,
                         date_from=date_from,
                         date_to=date_to,
                         search=search,
                         sort_by=sort_by,
                         sort_order=sort_order)

@bp.route('/<int:order_id>')
@admin_required
def order_detail(order_id):
    """Detailed order view with processing options"""
    db_conn = get_db()
    
    # Get order details
    order = db_conn.execute("""
        SELECT o.*, u.username, u.email
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        WHERE o.id = ?
    """, (order_id,)).fetchone()
    
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('admin_orders.order_list'))
    
    # Get order items
    order_items = db_conn.execute("""
        SELECT oi.*, p.name as product_name, p.image_url
        FROM order_items oi
        LEFT JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = ?
    """, (order_id,)).fetchall()
    
    # Get order history
    order_history = get_order_history(db_conn, order_id)
    
    return render_template('admin/order_detail.html',
                         order=order,
                         order_items=order_items,
                         order_history=order_history)

@bp.route('/<int:order_id>/update-status', methods=['POST'])
@admin_required
def update_order_status(order_id):
    """Update order status"""
    db_conn = get_db()
    new_status = request.form.get('status', '').strip()
    notes = request.form.get('notes', '').strip()
    
    if not new_status:
        flash('Status is required.', 'error')
        return redirect(url_for('admin_orders.order_detail', order_id=order_id))
    
    try:
        # Update order status
        db_conn.execute("""
            UPDATE orders 
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_status, order_id))
        
        # Add status change to history
        db_conn.execute("""
            INSERT INTO order_history (order_id, admin_id, action, details, created_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (order_id, request.session.get('user_id'), 'status_update', f'Status changed to {new_status}. {notes}'))
        
        db_conn.commit()
        flash(f'Order status updated to {new_status}.', 'success')
        
        # Handle specific status actions
        if new_status == 'shipped':
            handle_order_shipped(db_conn, order_id)
        elif new_status == 'delivered':
            handle_order_delivered(db_conn, order_id)
        elif new_status == 'cancelled':
            handle_order_cancelled(db_conn, order_id)
            
    except sqlite3.Error as e:
        flash(f'Error updating order status: {e}', 'error')
    
    return redirect(url_for('admin_orders.order_detail', order_id=order_id))

@bp.route('/<int:order_id>/update-payment', methods=['POST'])
@admin_required
def update_payment_status(order_id):
    """Update payment status"""
    db_conn = get_db()
    payment_status = request.form.get('payment_status', '').strip()
    payment_method = request.form.get('payment_method', '').strip()
    
    if not payment_status:
        flash('Payment status is required.', 'error')
        return redirect(url_for('admin_orders.order_detail', order_id=order_id))
    
    try:
        db_conn.execute("""
            UPDATE orders 
            SET payment_status = ?, payment_method = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (payment_status, payment_method, order_id))
        
        # Add payment update to history
        db_conn.execute("""
            INSERT INTO order_history (order_id, admin_id, action, details, created_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (order_id, request.session.get('user_id'), 'payment_update', f'Payment status: {payment_status}, Method: {payment_method}'))
        
        db_conn.commit()
        flash(f'Payment status updated to {payment_status}.', 'success')
        
    except sqlite3.Error as e:
        flash(f'Error updating payment status: {e}', 'error')
    
    return redirect(url_for('admin_orders.order_detail', order_id=order_id))

@bp.route('/<int:order_id>/add-note', methods=['POST'])
@admin_required
def add_order_note(order_id):
    """Add internal note to order"""
    db_conn = get_db()
    note = request.form.get('note', '').strip()
    
    if not note:
        flash('Note cannot be empty.', 'error')
        return redirect(url_for('admin_orders.order_detail', order_id=order_id))
    
    try:
        db_conn.execute("""
            INSERT INTO order_history (order_id, admin_id, action, details, created_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (order_id, request.session.get('user_id'), 'note', note))
        db_conn.commit()
        flash('Note added successfully!', 'success')
    except sqlite3.Error as e:
        flash(f'Error adding note: {e}', 'error')
    
    return redirect(url_for('admin_orders.order_detail', order_id=order_id))

@bp.route('/<int:order_id>/refund', methods=['GET', 'POST'])
@admin_required
def process_refund(order_id):
    """Process refund for order"""
    db_conn = get_db()
    
    order = db_conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('admin_orders.order_list'))
    
    if request.method == 'POST':
        refund_amount = request.form.get('refund_amount', type=float)
        refund_reason = request.form.get('refund_reason', '').strip()
        
        if not refund_amount or refund_amount <= 0:
            flash('Valid refund amount is required.', 'error')
            return redirect(url_for('admin_orders.process_refund', order_id=order_id))
        
        if refund_amount > order['total']:
            flash('Refund amount cannot exceed order total.', 'error')
            return redirect(url_for('admin_orders.process_refund', order_id=order_id))
        
        try:
            # Update order status
            db_conn.execute("""
                UPDATE orders 
                SET status = 'refunded', payment_status = 'refunded', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (order_id,))
            
            # Add refund to history
            db_conn.execute("""
                INSERT INTO order_history (order_id, admin_id, action, details, created_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (order_id, request.session.get('user_id'), 'refund', f'Refunded ${refund_amount:.2f}. Reason: {refund_reason}'))
            
            # Restore inventory if needed
            restore_inventory(db_conn, order_id)
            
            db_conn.commit()
            flash(f'Refund processed successfully for ${refund_amount:.2f}.', 'success')
            return redirect(url_for('admin_orders.order_detail', order_id=order_id))
            
        except sqlite3.Error as e:
            flash(f'Error processing refund: {e}', 'error')
    
    return render_template('admin/process_refund.html', order=order)

@bp.route('/bulk-update', methods=['POST'])
@admin_required
def bulk_update_orders():
    """Bulk update order statuses"""
    db_conn = get_db()
    order_ids = request.form.getlist('order_ids')
    new_status = request.form.get('bulk_status', '').strip()
    
    if not order_ids:
        flash('No orders selected.', 'error')
        return redirect(url_for('admin_orders.order_list'))
    
    if not new_status:
        flash('Status is required.', 'error')
        return redirect(url_for('admin_orders.order_list'))
    
    try:
        for order_id in order_ids:
            db_conn.execute("""
                UPDATE orders 
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_status, order_id))
            
            # Add to history
            db_conn.execute("""
                INSERT INTO order_history (order_id, admin_id, action, details, created_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (order_id, request.session.get('user_id'), 'bulk_status_update', f'Bulk status update to {new_status}'))
        
        db_conn.commit()
        flash(f'Updated {len(order_ids)} orders to {new_status}.', 'success')
        
    except sqlite3.Error as e:
        flash(f'Error updating orders: {e}', 'error')
    
    return redirect(url_for('admin_orders.order_list'))

@bp.route('/export')
@admin_required
def export_orders():
    """Export orders to CSV"""
    db_conn = get_db()
    
    orders = db_conn.execute("""
        SELECT o.order_number, o.customer_name, o.customer_email, o.total,
               o.status, o.payment_status, o.created_at,
               u.username, COUNT(oi.id) as item_count
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        LEFT JOIN order_items oi ON o.id = oi.order_id
        GROUP BY o.id
        ORDER BY o.created_at DESC
    """).fetchall()
    
    # Create CSV content
    csv_content = "Order Number,Customer Name,Email,Total,Status,Payment Status,Created At,Username,Item Count\n"
    for order in orders:
        csv_content += f"{order['order_number']},{order['customer_name']},{order['customer_email']},{order['total']},{order['status']},{order['payment_status']},{order['created_at']},{order['username'] or 'Guest'},{order['item_count']}\n"
    
    from flask import Response
    return Response(csv_content, mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=orders.csv'})

def get_order_statistics(db_conn):
    """Get order statistics"""
    # Total orders
    total_orders = db_conn.execute("SELECT COUNT(*) as count FROM orders").fetchone()['count']
    
    # Pending orders
    pending_orders = db_conn.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'pending'").fetchone()['count']
    
    # Processing orders
    processing_orders = db_conn.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'processing'").fetchone()['count']
    
    # Shipped orders
    shipped_orders = db_conn.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'shipped'").fetchone()['count']
    
    # Total revenue
    total_revenue = db_conn.execute("SELECT SUM(total) as total FROM orders WHERE payment_status = 'paid'").fetchone()['total'] or 0
    
    # Average order value
    avg_order_value = db_conn.execute("SELECT AVG(total) as avg_value FROM orders").fetchone()['avg_value'] or 0
    
    return {
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'processing_orders': processing_orders,
        'shipped_orders': shipped_orders,
        'total_revenue': float(total_revenue),
        'avg_order_value': float(avg_order_value)
    }

def get_order_history(db_conn, order_id):
    """Get order history/activity log"""
    return db_conn.execute("""
        SELECT oh.*, u.username as admin_name
        FROM order_history oh
        LEFT JOIN users u ON oh.admin_id = u.id
        WHERE oh.order_id = ?
        ORDER BY oh.created_at DESC
    """, (order_id,)).fetchall()

def handle_order_shipped(db_conn, order_id):
    """Handle order shipped status"""
    # Send shipping confirmation email (placeholder)
    # Update inventory
    pass

def handle_order_delivered(db_conn, order_id):
    """Handle order delivered status"""
    # Send delivery confirmation email (placeholder)
    # Update customer satisfaction metrics
    pass

def handle_order_cancelled(db_conn, order_id):
    """Handle order cancelled status"""
    # Restore inventory
    restore_inventory(db_conn, order_id)
    # Send cancellation email (placeholder)
    pass

def restore_inventory(db_conn, order_id):
    """Restore inventory for cancelled/refunded orders"""
    order_items = db_conn.execute("""
        SELECT oi.product_id, oi.quantity
        FROM order_items oi
        WHERE oi.order_id = ?
    """, (order_id,)).fetchall()
    
    for item in order_items:
        db_conn.execute("""
            UPDATE products 
            SET stock_quantity = stock_quantity + ?
            WHERE id = ?
        """, (item['quantity'], item['product_id'])) 