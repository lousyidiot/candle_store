from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from .db import get_db
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

bp = Blueprint('admin_users', __name__, url_prefix='/admin/users')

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
def user_list():
    """List all admin users"""
    db_conn = get_db()
    
    # Get all admin users
    users = db_conn.execute("""
        SELECT id, username, email, first_name, last_name, is_admin, is_active, 
               created_at, last_login, 
               (SELECT COUNT(*) FROM orders WHERE user_id = users.id) as order_count
        FROM users 
        WHERE is_admin = 1 
        ORDER BY created_at DESC
    """).fetchall()
    
    return render_template('admin/user_list.html', users=users)

@bp.route('/add', methods=['GET', 'POST'])
@admin_required
def add_admin():
    """Add a new admin user"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        admin_level = request.form.get('admin_level', 'admin')  # admin, super_admin
        
        error = None
        
        # Validation
        if not username:
            error = 'Username is required.'
        elif not email:
            error = 'Email is required.'
        elif not password:
            error = 'Password is required.'
        elif len(password) < 8:
            error = 'Password must be at least 8 characters long.'
        elif password != confirm_password:
            error = 'Passwords do not match.'
        
        if error is None:
            db_conn = get_db()
            try:
                # Check if username or email already exists
                existing_user = db_conn.execute(
                    'SELECT id FROM users WHERE username = ? OR email = ?', 
                    (username, email)
                ).fetchone()
                
                if existing_user:
                    error = 'Username or email already exists.'
                else:
                    # Create new admin user
                    db_conn.execute("""
                        INSERT INTO users (username, email, password_hash, first_name, last_name, 
                                         is_admin, admin_level, is_active, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """, (username, email, generate_password_hash(password, method="pbkdf2:sha256"), 
                         first_name, last_name, True, admin_level, True))
                    db_conn.commit()
                    
                    flash(f'Admin user "{username}" created successfully!', 'success')
                    return redirect(url_for('admin_users.user_list'))
                    
            except sqlite3.Error as e:
                error = f'Database error: {e}'
        
        if error:
            flash(error, 'error')
    
    return render_template('admin/add_admin.html')

@bp.route('/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_admin(user_id):
    """Edit an admin user"""
    db_conn = get_db()
    
    # Get the user to edit
    user = db_conn.execute(
        'SELECT * FROM users WHERE id = ? AND is_admin = 1', 
        (user_id,)
    ).fetchone()
    
    if not user:
        flash('Admin user not found.', 'error')
        return redirect(url_for('admin_users.user_list'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        admin_level = request.form.get('admin_level', 'admin')
        is_active = request.form.get('is_active') == 'on'
        
        # Check if trying to deactivate self
        if not is_active and user_id == request.session.get('user_id'):
            flash('You cannot deactivate your own account.', 'error')
        else:
            try:
                db_conn.execute("""
                    UPDATE users 
                    SET email = ?, first_name = ?, last_name = ?, admin_level = ?, 
                        is_active = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (email, first_name, last_name, admin_level, is_active, user_id))
                db_conn.commit()
                
                flash(f'Admin user "{user["username"]}" updated successfully!', 'success')
                return redirect(url_for('admin_users.user_list'))
                
            except sqlite3.Error as e:
                flash(f'Database error: {e}', 'error')
    
    return render_template('admin/edit_admin.html', user=user)

@bp.route('/<int:user_id>/change_password', methods=['GET', 'POST'])
@admin_required
def change_admin_password(user_id):
    """Change password for an admin user"""
    db_conn = get_db()
    
    user = db_conn.execute(
        'SELECT * FROM users WHERE id = ? AND is_admin = 1', 
        (user_id,)
    ).fetchone()
    
    if not user:
        flash('Admin user not found.', 'error')
        return redirect(url_for('admin_users.user_list'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        error = None
        
        if not new_password:
            error = 'New password is required.'
        elif len(new_password) < 8:
            error = 'Password must be at least 8 characters long.'
        elif new_password != confirm_password:
            error = 'Passwords do not match.'
        
        if error is None:
            try:
                db_conn.execute("""
                    UPDATE users 
                    SET password_hash = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (generate_password_hash(new_password, method="pbkdf2:sha256"), user_id))
                db_conn.commit()
                
                flash(f'Password for "{user["username"]}" changed successfully!', 'success')
                return redirect(url_for('admin_users.user_list'))
                
            except sqlite3.Error as e:
                flash(f'Database error: {e}', 'error')
        else:
            flash(error, 'error')
    
    return render_template('admin/change_admin_password.html', user=user)

@bp.route('/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_admin(user_id):
    """Delete an admin user (soft delete)"""
    db_conn = get_db()
    
    # Check if trying to delete self
    if user_id == request.session.get('user_id'):
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('admin_users.user_list'))
    
    user = db_conn.execute(
        'SELECT username FROM users WHERE id = ? AND is_admin = 1', 
        (user_id,)
    ).fetchone()
    
    if not user:
        flash('Admin user not found.', 'error')
        return redirect(url_for('admin_users.user_list'))
    
    try:
        # Soft delete - set is_active to False
        db_conn.execute("""
            UPDATE users 
            SET is_active = 0, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (user_id,))
        db_conn.commit()
        
        flash(f'Admin user "{user["username"]}" deactivated successfully!', 'success')
        
    except sqlite3.Error as e:
        flash(f'Database error: {e}', 'error')
    
    return redirect(url_for('admin_users.user_list'))

@bp.route('/<int:user_id>/activate', methods=['POST'])
@admin_required
def activate_admin(user_id):
    """Reactivate a deactivated admin user"""
    db_conn = get_db()
    
    user = db_conn.execute(
        'SELECT username FROM users WHERE id = ? AND is_admin = 1', 
        (user_id,)
    ).fetchone()
    
    if not user:
        flash('Admin user not found.', 'error')
        return redirect(url_for('admin_users.user_list'))
    
    try:
        db_conn.execute("""
            UPDATE users 
            SET is_active = 1, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (user_id,))
        db_conn.commit()
        
        flash(f'Admin user "{user["username"]}" activated successfully!', 'success')
        
    except sqlite3.Error as e:
        flash(f'Database error: {e}', 'error')
    
    return redirect(url_for('admin_users.user_list')) 