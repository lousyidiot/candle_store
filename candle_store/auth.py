from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
from .db import get_db
from . import forms
from . import utils

bp = Blueprint('auth', __name__, url_prefix='/auth')


# def get_db():
#     """Get a database connection."""
#     db_path = os.path.join(os.path.dirname(__file__), 'instance', 'candles_db.db')
#     db = sqlite3.connect(db_path)
#     db.row_factory = sqlite3.Row
#     return db


@bp.route('/register', methods=['GET', 'POST'])
def register():
    form = forms.RegisterForm()
    
    if request.method == 'POST' and form.validate_on_submit():
        username = utils.sanitize_input(form.username.data)
        email = form.email.data.lower().strip() if form.email.data else ""
        password = form.password.data or ""

        error = None

        if not username:
            error = 'Username is required.'
        elif not email:
            error = 'Email is required.'
        elif not utils.validate_email(email):
            error = 'Please enter a valid email address.'
        elif not password:
            error = 'Password is required.'
        elif len(password) < 8:
            error = 'Password must be at least 8 characters long.'

        if error is None:
            try:
                db = get_db()
                # Check if username or email already exists
                existing_user = db.execute(
                    'SELECT id FROM users WHERE username = ? OR email = ?', 
                    (username, email,)
                ).fetchone()

                if existing_user:
                    error = 'Username or email already registered.'
                else:
                    # Create new user
                    db.execute(
                        'INSERT INTO users (username, email, password_hash, is_admin, email_verified) VALUES (?, ?, ?, ?, ?)',
                        (username, email, generate_password_hash(password, method="pbkdf2:sha256"), False, False)
                    )
                    db.commit()
                    flash('Registration successful! Please log in.', 'success')
                    return redirect(url_for('auth.login'))

            except sqlite3.Error as e:
                error = f'Database error: {e}'

        if error:
            flash(error, 'error')

    return render_template('auth/register.html', form=form)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    form = forms.LoginForm()
    
    if request.method == 'POST' and form.validate_on_submit():
        username = utils.sanitize_input(form.username.data)
        password = form.password.data or ""
        remember_me = form.remember_me.data
        error = None

        db = get_db()
        user = db.execute(
            'SELECT * FROM users WHERE username = ? AND is_active = 1', 
            (username,)
        ).fetchone()

        if user is None:
            error = 'Incorrect username or account is inactive.'
        elif not check_password_hash(user['password_hash'], password):
            error = 'Incorrect password.'

        if error is None:
            # Clear any existing session
            session.clear()
            
            # Set session variables
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = bool(user['is_admin'])
            
            # Set session as permanent if remember me is checked
            if remember_me:
                session.permanent = True

            flash(f'Welcome back, {user["username"]}!', 'success')

            # Redirect to next page or home
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            return redirect(url_for('home'))

        flash(error, 'error')

    return render_template('auth/login.html', form=form)


@bp.route('/logout')
def logout():
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}!', 'info')
    return redirect(url_for('home'))


@bp.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        flash('Please log in to access your profile.', 'warning')
        return redirect(url_for('auth.login'))
    
    db = get_db()
    user = db.execute(
        'SELECT * FROM users WHERE id = ?', 
        (session['user_id'],)
    ).fetchone()
    
    if request.method == 'POST':
        # Handle profile update
        first_name = utils.sanitize_input(request.form.get('first_name', ''))
        last_name = utils.sanitize_input(request.form.get('last_name', ''))
        email = request.form.get('email', '').lower().strip()
        phone = utils.sanitize_input(request.form.get('phone', ''))
        
        error = None
        
        if email and not utils.validate_email(email):
            error = 'Please enter a valid email address.'
        
        if error is None:
            try:
                db.execute(
                    'UPDATE users SET first_name = ?, last_name = ?, email = ?, phone = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                    (first_name, last_name, email, phone, session['user_id'])
                )
                db.commit()
                flash('Profile updated successfully!', 'success')
                return redirect(url_for('auth.profile'))
            except sqlite3.Error as e:
                flash(f'Error updating profile: {e}', 'error')
        else:
            flash(error, 'error')
    
    return render_template('auth/profile.html', user=user)


@bp.route('/change_password', methods=['GET', 'POST'])
def change_password():
    if 'user_id' not in session:
        flash('Please log in to change your password.', 'warning')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        current_password = request.form.get('current_password') or ""
        new_password = request.form.get('new_password') or ""
        confirm_password = request.form.get('confirm_password') or ""
        
        error = None
        
        if not current_password:
            error = 'Current password is required.'
        elif not new_password:
            error = 'New password is required.'
        elif len(new_password) < 8:
            error = 'New password must be at least 8 characters long.'
        elif new_password != confirm_password:
            error = 'New passwords do not match.'
        
        if error is None:
            db = get_db()
            user = db.execute(
                'SELECT password_hash FROM users WHERE id = ?', 
                (session['user_id'],)
            ).fetchone()
            
            if not check_password_hash(user['password_hash'], current_password):
                error = 'Current password is incorrect.'
            else:
                try:
                    db.execute(
                        'UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                        (generate_password_hash(new_password, method="pbkdf2:sha256"), session['user_id'])
                    )
                    db.commit()
                    flash('Password changed successfully!', 'success')
                    return redirect(url_for('auth.profile'))
                except sqlite3.Error as e:
                    flash(f'Error changing password: {e}', 'error')
        
        if error:
            flash(error, 'error')
    
    return render_template('auth/change_password.html')


@bp.before_app_request
def load_logged_in_user():
    """Load user info into g object for templates"""
    user_id = session.get('user_id')

    if user_id is None:
        g.user = None
    else:
        db = get_db()
        g.user = db.execute(
            'SELECT * FROM users WHERE id = ? AND is_active = 1', 
            (user_id,)
        ).fetchone()
        
        # If user is not found or inactive, clear session
        if g.user is None:
            session.clear()