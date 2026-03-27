import os
import uuid
import re
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import current_app

def generate_order_number():
    """Generate a unique order number"""
    timestamp = datetime.now().strftime('%Y%m%d')
    unique_id = str(uuid.uuid4())[:8].upper()
    return f"ORD-{timestamp}-{unique_id}"

def generate_slug(text):
    """Generate a URL-friendly slug from text"""
    # Convert to lowercase and replace spaces with hyphens
    slug = re.sub(r'[^\w\s-]', '', text.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug.strip('-')

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def save_uploaded_file(file, folder='uploads'):
    """Save uploaded file and return the filename"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to prevent filename conflicts
        name, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{name}_{timestamp}{ext}"
        
        upload_path = os.path.join(current_app.static_folder, folder)
        os.makedirs(upload_path, exist_ok=True)
        
        file_path = os.path.join(upload_path, filename)
        file.save(file_path)
        
        return f"static/{folder}/{filename}"
    return None

def format_price(price):
    """Format price with currency symbol"""
    return f"₹{price:.2f}"

def calculate_tax(subtotal, tax_rate=0.08):
    """Calculate tax amount"""
    return subtotal * tax_rate

def calculate_shipping(subtotal, free_shipping_threshold=50):
    """Calculate shipping cost"""
    if subtotal >= free_shipping_threshold:
        return 0
    return 5.00  # Flat rate shipping

def paginate_query(query, page, per_page):
    """Paginate a database query"""
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return items, total

def get_pagination_info(page, per_page, total):
    """Get pagination information"""
    pages = (total + per_page - 1) // per_page
    has_prev = page > 1
    has_next = page < pages
    
    return {
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': pages,
        'has_prev': has_prev,
        'has_next': has_next,
        'prev_num': page - 1 if has_prev else None,
        'next_num': page + 1 if has_next else None
    }

def validate_email(email):
    """Basic email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def sanitize_input(text):
    """Basic input sanitization"""
    if not text:
        return ""
    # Remove potentially dangerous characters
    text = re.sub(r'[<>"\']', '', text)
    return text.strip()

def get_product_image_url(product):
    """Get product image URL with fallback"""
    if product.image_url:
        return product.image_url
    return '/static/images/placeholder.jpg'

def format_date(date):
    """Format date for display"""
    if isinstance(date, str):
        date = datetime.fromisoformat(date.replace('Z', '+00:00'))
    return date.strftime('%B %d, %Y')

def truncate_text(text, max_length=100):
    """Truncate text to specified length"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + '...'

def get_order_status_badge(status):
    """Get CSS class for order status badge"""
    status_classes = {
        'pending': 'badge-warning',
        'confirmed': 'badge-info',
        'processing': 'badge-primary',
        'shipped': 'badge-success',
        'delivered': 'badge-success',
        'cancelled': 'badge-danger'
    }
    return status_classes.get(status, 'badge-secondary')

def get_payment_status_badge(status):
    """Get CSS class for payment status badge"""
    status_classes = {
        'pending': 'badge-warning',
        'paid': 'badge-success',
        'failed': 'badge-danger',
        'refunded': 'badge-info'
    }
    return status_classes.get(status, 'badge-secondary') 