from flask import Flask, render_template, request, redirect, url_for, session, flash, g, jsonify
import os
import sqlite3
from flask_cors import CORS
from functools import wraps
from flask_admin import Admin
from .config import config
from . import db
from . import auth
from . import forms
from . import utils
from . import admin_analytics
from . import admin_customers
from . import admin_orders
from . import admin_users


def create_app(config_name='default'):
    app = Flask(__name__, instance_relative_config=True)

    # Load configuration
    app.config.from_object(config[config_name])

    # Ensure instance folder exists
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Initialize extensions
    CORS(app)
    db.init_app(app)

    # Register blueprints
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin_analytics.bp)
    app.register_blueprint(admin_customers.bp)
    app.register_blueprint(admin_orders.bp)
    app.register_blueprint(admin_users.bp)

    # Login required decorator
    def login_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login', next=request.url))
            return f(*args, **kwargs)

        return decorated_function

    # Admin required decorator
    def admin_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))
            if not session.get('is_admin', False):
                flash('Admin access required.', 'error')
                return redirect(url_for('home'))
            return f(*args, **kwargs)

        return decorated_function

    # Database helper functions
    def get_db():
        return db.get_db()

    def get_products(category=None, search=None, page=1, per_page=12):
        db_conn = get_db()
        query = "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.is_active = 1"
        params = []

        if category:
            query += " AND c.name = ?"
            params.append(category)

        if search:
            query += " AND (p.name LIKE ? OR p.description LIKE ?)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term])

        # Get total count
        count_query = query.replace("SELECT p.*, c.name as category_name", "SELECT COUNT(*)")
        total = db_conn.execute(count_query, params).fetchone()[0]

        # Add pagination
        query += " ORDER BY p.is_featured DESC, p.created_at DESC LIMIT ? OFFSET ?"
        params.extend([per_page, (page - 1) * per_page])

        products = db_conn.execute(query, params).fetchall()
        return products, total

    def get_featured_products(limit=6):
        db_conn = get_db()
        return db_conn.execute(
            "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.is_featured = 1 AND p.is_active = 1 LIMIT ?",
            (limit,)
        ).fetchall()

    def get_categories():
        db_conn = get_db()
        return db_conn.execute("SELECT * FROM categories ORDER BY name").fetchall()

    # Routes
    @app.route('/')
    def home():
        # Get all active products instead of just featured ones for the home page
        db_conn = get_db()
        products = db_conn.execute(
            "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.is_active = 1 ORDER BY p.is_featured DESC, p.created_at DESC LIMIT 12",
        ).fetchall()
        categories = get_categories()

        return render_template('home.html',
                               products=products,
                               categories=categories)

    @app.route('/shop')
    def shop():
        page = request.args.get('page', 1, type=int)
        category = request.args.get('category')
        search = request.args.get('search')

        products, total = get_products(category=category, search=search, page=page)
        categories = get_categories()

        pagination = utils.get_pagination_info(page, 12, total)

        return render_template('shop.html',
                               products=products,
                               categories=categories,
                               pagination=pagination,
                               current_category=category,
                               search_query=search)

    @app.route('/product/<slug>')
    def product_detail(slug):
        db_conn = get_db()
        product = db_conn.execute(
            "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.slug = ? AND p.is_active = 1",
            (slug,)
        ).fetchone()

        if not product:
            flash('Product not found.', 'error')
            return redirect(url_for('shop'))

        # Calculate max quantity for dropdown (max 10 or stock quantity)
        max_quantity = min(10, product['stock_quantity']) if product['stock_quantity'] > 0 else 0

        # Get related products
        related_products = db_conn.execute(
            "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.category_id = ? AND p.id != ? AND p.is_active = 1 LIMIT 4",
            (product['category_id'], product['id'])
        ).fetchall()

        return render_template('product_detail.html',
                               product=product,
                               related_products=related_products,
                               max_quantity=max_quantity)

    @app.route('/about')
    def about():
        return render_template('about.html')

    @app.route('/blog')
    def blog():
        blog_posts = [
            {
                "title": "The Art of Candle Making",
                "content": "Learn the intricate process of making scented candles.",
                "date": "2024-01-15",
                "author": "Candle Master",
                "image": "static/images/lavender.HEIC"
            },
            {
                "title": "Benefits of Soy Wax Candles",
                "content": "Discover why soy wax is a sustainable choice.",
                "date": "2024-01-10",
                "author": "Eco Expert",
                "image": "static/images/snow.jpg"
            },
            {
                "title": "DIY: Make Your Own Scented Candles",
                "content": "A step-by-step guide to creating candles at home.",
                "date": "2024-01-05",
                "author": "DIY Guru",
                "image": "static/images/jasmine.jpeg"
            }
        ]
        return render_template('blog.html', posts=blog_posts)

    # Cart functionality
    @app.route('/add_to_cart/<int:product_id>')
    @login_required
    def add_to_cart(product_id):
        db_conn = get_db()
        product = db_conn.execute(
            "SELECT * FROM products WHERE id = ? AND is_active = 1",
            (product_id,)
        ).fetchone()

        if not product:
            flash('Product not found.', 'error')
            return redirect(url_for('shop'))

        if product['stock_quantity'] <= 0:
            flash('Sorry, this product is out of stock.', 'error')
            return redirect(url_for('shop'))

        if 'cart' not in session:
            session['cart'] = []

        # Check if product already in cart
        cart_item = next((item for item in session['cart'] if item['id'] == product_id), None)

        if cart_item:
            cart_item['quantity'] += 1
        else:
            session['cart'].append({
                'id': product['id'],
                'name': product['name'],
                'price': product['price'],
                'sale_price': product['sale_price'],
                'image_url': product['image_url'],
                'quantity': 1
            })

        session.modified = True
        flash(f"{product['name']} added to cart!", "success")
        return redirect(url_for('cart'))

    @app.route('/cart')
    @login_required
    def cart():
        cart_items = session.get('cart', [])
        total_items = sum(item['quantity'] for item in cart_items)
        subtotal = sum(item['quantity'] * (item.get('sale_price') or item['price']) for item in cart_items)
        tax = utils.calculate_tax(subtotal)
        shipping = utils.calculate_shipping(subtotal)
        total = subtotal + tax + shipping

        return render_template('cart.html',
                               cart_items=cart_items,
                               total_items=total_items,
                               subtotal=subtotal,
                               tax=tax,
                               shipping=shipping,
                               total=total)

    @app.route('/update_cart/<int:product_id>', methods=['POST'])
    @login_required
    def update_cart(product_id):
        quantity = request.form.get('quantity', type=int)

        if quantity is None or quantity <= 0:
            return remove_from_cart(product_id)

        cart_items = session.get('cart', [])
        for item in cart_items:
            if item['id'] == product_id:
                item['quantity'] = quantity
                break

        session['cart'] = cart_items
        session.modified = True
        flash('Cart updated!', 'success')
        return redirect(url_for('cart'))

    @app.route('/remove_from_cart/<int:product_id>')
    @login_required
    def remove_from_cart(product_id):
        cart_items = session.get('cart', [])
        cart_items = [item for item in cart_items if item['id'] != product_id]
        session['cart'] = cart_items
        session.modified = True
        flash('Item removed from cart.', 'info')
        return redirect(url_for('cart'))

    @app.route('/clear_cart')
    @login_required
    def clear_cart():
        session.pop('cart', None)
        flash("Cart cleared!", "info")
        return redirect(url_for('cart'))

    @app.route('/checkout', methods=['GET', 'POST'])
    @login_required
    def checkout():
        cart_items = session.get('cart', [])
        if not cart_items:
            flash('Your cart is empty.', 'warning')
            return redirect(url_for('shop'))

        # Calculate totals for both GET and POST requests
        subtotal = sum(item['quantity'] * (item.get('sale_price') or item['price']) for item in cart_items)
        tax = utils.calculate_tax(subtotal)
        shipping = utils.calculate_shipping(subtotal)
        total = subtotal + tax + shipping

        form = forms.CheckoutForm()

        if request.method == 'POST' and form.validate_on_submit():
            # Create order
            db_conn = get_db()
            order_number = utils.generate_order_number()

            try:
                # Insert order
                cursor = db_conn.execute(
                    """INSERT INTO orders (order_number, user_id, status, subtotal, tax_amount, 
                       shipping_amount, total, shipping_address, customer_name, customer_email, 
                       customer_phone, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (order_number, session['user_id'], 'pending', subtotal, tax, shipping, total,
                     form.address.data, form.name.data, form.email.data, form.phone.data, form.notes.data)
                )
                order_id = cursor.lastrowid

                # Insert order items
                for item in cart_items:
                    db_conn.execute(
                        """INSERT INTO order_items (order_id, product_id, product_name, quantity, 
                           unit_price, total_price) VALUES (?, ?, ?, ?, ?, ?)""",
                        (order_id, item['id'], item['name'], item['quantity'],
                         item.get('sale_price') or item['price'],
                         item['quantity'] * (item.get('sale_price') or item['price']))
                    )

                db_conn.commit()

                # Clear cart
                session.pop('cart', None)

                flash("Order placed successfully!", "success")
                return redirect(url_for('order_confirmation', order_number=order_number))

            except Exception as e:
                db_conn.rollback()
                flash(f'Error placing order: {str(e)}', 'error')

        # Pre-fill form with user data
        if not form.name.data:
            user = db.get_db().execute(
                "SELECT first_name, last_name, email FROM users WHERE id = ?",
                (session['user_id'],)
            ).fetchone()
            if user:
                form.name.data = f"{user['first_name'] or ''} {user['last_name'] or ''}".strip()
                form.email.data = user['email']

        return render_template('checkout.html',
                               form=form,
                               cart_items=cart_items,
                               subtotal=subtotal,
                               tax=tax,
                               shipping=shipping,
                               total=total)

    @app.route('/order_confirmation/<order_number>')
    @login_required
    def order_confirmation(order_number):
        db_conn = get_db()
        order = db_conn.execute(
            "SELECT * FROM orders WHERE order_number = ? AND user_id = ?",
            (order_number, session['user_id'])
        ).fetchone()

        if not order:
            flash('Order not found.', 'error')
            return redirect(url_for('my_orders'))

        order_items = db_conn.execute(
            "SELECT * FROM order_items WHERE order_id = ?",
            (order['id'],)
        ).fetchall()

        return render_template('order_confirmation.html',
                               order=order,
                               items=order_items)

    # User account routes
    @app.route('/profile')
    @login_required
    def profile():
        db_conn = get_db()
        user = db_conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (session['user_id'],)
        ).fetchone()

        orders = db_conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 5",
            (session['user_id'],)
        ).fetchall()

        return render_template('profile.html', user=user, orders=orders)

    @app.route('/my_orders')
    @login_required
    def my_orders():
        db_conn = get_db()
        orders = db_conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
            (session['user_id'],)
        ).fetchall()

        return render_template('my_orders.html', orders=orders)

    @app.route('/order/<int:order_id>')
    @login_required
    def order_detail(order_id):
        db_conn = get_db()

        # Get order details - ensure user can only see their own orders
        order = db_conn.execute(
            "SELECT * FROM orders WHERE id = ? AND user_id = ?",
            (order_id, session['user_id'])
        ).fetchone()

        if not order:
            flash('Order not found.', 'error')
            return redirect(url_for('my_orders'))

        # Get order items
        order_items = db_conn.execute(
            "SELECT * FROM order_items WHERE order_id = ?",
            (order_id,)
        ).fetchall()

        return render_template('order_detail.html',
                               order=order,
                               order_items=order_items)

    # Admin routes
    @app.route('/admin')
    @admin_required
    def admin_dashboard():
        db_conn = get_db()

        # Get statistics
        total_orders = db_conn.execute("SELECT COUNT(*) as count FROM orders").fetchone()['count']
        total_users = db_conn.execute("SELECT COUNT(*) as count FROM users WHERE is_admin = 0").fetchone()['count']
        total_products = db_conn.execute("SELECT COUNT(*) as count FROM products").fetchone()['count']
        total_revenue = \
        db_conn.execute("SELECT SUM(total) as total FROM orders WHERE payment_status = 'paid'").fetchone()['total'] or 0

        # Get recent orders
        recent_orders = db_conn.execute(
            "SELECT * FROM orders ORDER BY created_at DESC LIMIT 5"
        ).fetchall()

        # Get low stock products
        low_stock_products = db_conn.execute(
            "SELECT * FROM products WHERE stock_quantity <= 10 AND is_active = 1 LIMIT 5"
        ).fetchall()

        return render_template('admin_dashboard.html',
                               total_orders=total_orders,
                               total_users=total_users,
                               total_products=total_products,
                               total_revenue=total_revenue,
                               recent_orders=recent_orders,
                               low_stock_products=low_stock_products)

    @app.route('/admin/products')
    @admin_required
    def admin_products():
        db_conn = get_db()
        products = db_conn.execute(
            "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id ORDER BY p.created_at DESC"
        ).fetchall()

        return render_template('admin_products.html', products=products)

    @app.route('/admin/add_product', methods=['GET', 'POST'])
    @admin_required
    def add_product():
        form = forms.ProductForm()
        categories = get_categories()
        form.category.choices = [(cat['id'], cat['name']) for cat in categories]

        if request.method == 'POST' and form.validate_on_submit():
            db_conn = get_db()
            slug = utils.generate_slug(form.name.data)

            try:
                db_conn.execute(
                    """INSERT INTO products (name, slug, description, short_description, price, sale_price, 
                       stock_quantity, sku, image_url, category_id, is_featured, is_active) 
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (form.name.data, slug, form.description.data, form.short_description.data,
                     form.price.data, form.sale_price.data, form.stock_quantity.data, form.sku.data,
                     form.image_url.data, form.category.data, form.is_featured.data, form.is_active.data)
                )
                db_conn.commit()
                flash('Product added successfully!', 'success')
                return redirect(url_for('admin_products'))
            except Exception as e:
                flash(f'Error adding product: {str(e)}', 'error')

        return render_template('add_product.html', form=form)

    @app.route('/admin/edit_product/<int:product_id>', methods=['GET', 'POST'])
    @admin_required
    def edit_product(product_id):
        db_conn = get_db()
        product = db_conn.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()

        if not product:
            flash('Product not found.', 'error')
            return redirect(url_for('admin_products'))

        form = forms.ProductForm(obj=product)
        categories = get_categories()
        form.category.choices = [(cat['id'], cat['name']) for cat in categories]

        if request.method == 'POST' and form.validate_on_submit():
            try:
                db_conn.execute(
                    """UPDATE products SET name = ?, description = ?, short_description = ?, 
                       price = ?, sale_price = ?, stock_quantity = ?, sku = ?, image_url = ?, 
                       category_id = ?, is_featured = ?, is_active = ? WHERE id = ?""",
                    (form.name.data, form.description.data, form.short_description.data,
                     form.price.data, form.sale_price.data, form.stock_quantity.data, form.sku.data,
                     form.image_url.data, form.category.data, form.is_featured.data,
                     form.is_active.data, product_id)
                )
                db_conn.commit()
                flash('Product updated successfully!', 'success')
                return redirect(url_for('admin_products'))
            except Exception as e:
                flash(f'Error updating product: {str(e)}', 'error')

        return render_template('edit_product.html', form=form, product=product)

    @app.route('/admin/delete_product/<int:product_id>')
    @admin_required
    def delete_product(product_id):
        db_conn = get_db()
        try:
            db_conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
            db_conn.commit()
            flash('Product deleted successfully!', 'success')
        except Exception as e:
            flash(f'Error deleting product: {str(e)}', 'error')

        return redirect(url_for('admin_products'))

    @app.route('/admin/toggle_featured/<int:product_id>', methods=['POST'])
    @admin_required
    def toggle_featured(product_id):
        db_conn = get_db()
        data = request.get_json()
        is_featured = data.get('is_featured', False)

        try:
            db_conn.execute(
                "UPDATE products SET is_featured = ? WHERE id = ?",
                (is_featured, product_id)
            )
            db_conn.commit()
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

    @app.route('/admin/orders')
    @admin_required
    def admin_orders_page():
        db_conn = get_db()
        orders = db_conn.execute(
            "SELECT o.*, u.username FROM orders o LEFT JOIN users u ON o.user_id = u.id ORDER BY o.created_at DESC"
        ).fetchall()

        return render_template('admin_orders.html', orders=orders)

    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db_conn = get_db()
        db_conn.rollback()
        return render_template('errors/500.html'), 500

    return app

# For coverage.py configuration, see .coveragerc in project root (to be created)
