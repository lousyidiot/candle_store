# Candle Store - Enhanced E-commerce Platform

A modern, feature-rich e-commerce platform for selling handcrafted candles, built with Flask and enhanced with modern web technologies.

## ✨ Features

### 🛍️ E-commerce Features
- **Product Catalog**: Browse products with search and filtering
- **Shopping Cart**: Add, update, and manage cart items
- **User Authentication**: Secure login/registration system
- **Order Management**: Complete order processing workflow
- **Product Categories**: Organized product browsing
- **Stock Management**: Real-time inventory tracking
- **Sale Pricing**: Support for discounted products

### 🎨 User Experience
- **Responsive Design**: Mobile-friendly interface
- **Modern UI/UX**: Clean, intuitive design
- **Product Details**: Comprehensive product information
- **Search & Filter**: Advanced product discovery
- **Pagination**: Efficient product browsing
- **Flash Messages**: User feedback system

### 🔐 Security & Admin
- **Secure Authentication**: Password hashing and session management
- **Admin Dashboard**: Complete store management
- **User Management**: Customer account administration
- **Order Tracking**: Order status management
- **Product Management**: Add, edit, delete products
- **Input Validation**: Form validation and sanitization

### 🚀 Technical Features
- **Database**: SQLite with optimized schema
- **Configuration Management**: Environment-based settings
- **Error Handling**: Comprehensive error pages
- **Performance**: Optimized queries and caching
- **Code Organization**: Modular, maintainable structure

## 🛠️ Technology Stack

- **Backend**: Flask 3.0.0
- **Database**: SQLite
- **Frontend**: HTML5, CSS3, JavaScript
- **Styling**: Custom CSS with modern design
- **Forms**: WTForms with validation
- **Security**: Werkzeug password hashing
- **Icons**: Font Awesome

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## 🚀 Installation & Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd candle_store
```

### 2. Create Virtual Environment
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables
Create a `.env` file in the project root:
```env
FLASK_APP=__init__.py
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
DATABASE=candles_db.db
```

### 5. Initialize Database
```bash
flask init-db
```

### 6. Run the Application
```bash
flask run
```

The application will be available at `http://localhost:5000`

## 👤 Default Users

### Admin User
- **Username**: admin
- **Password**: admin123
- **Access**: Full admin privileges

### Test User
- **Username**: testuser
- **Password**: user123
- **Access**: Regular customer account

## 📁 Project Structure

```
candle_store/
├── __init__.py              # Main application factory
├── auth.py                  # Authentication blueprint
├── db.py                    # Database utilities
├── forms.py                 # WTForms definitions
├── utils.py                 # Utility functions
├── config.py                # Configuration management
├── schema.sql               # Database schema
├── requirements.txt         # Python dependencies
├── README.md               # Project documentation
├── static/                 # Static files
│   ├── styles.css          # Main stylesheet
│   ├── images/             # Product images
│   └── uploads/            # User uploaded files
└── templates/              # HTML templates
    ├── base.html           # Base template
    ├── home.html           # Homepage
    ├── shop.html           # Product catalog
    ├── product_detail.html # Product details
    ├── cart.html           # Shopping cart
    ├── checkout.html       # Checkout process
    ├── auth/               # Authentication templates
    └── admin/              # Admin templates
```

## 🔧 Configuration

### Environment Variables
- `FLASK_ENV`: Application environment (development/production)
- `SECRET_KEY`: Secret key for session management
- `DATABASE`: Database file path
- `MAIL_SERVER`: SMTP server for email notifications
- `MAIL_PORT`: SMTP port
- `MAIL_USERNAME`: Email username
- `MAIL_PASSWORD`: Email password

### Database Configuration
The application uses SQLite by default. For production, consider using PostgreSQL or MySQL.

## 🛒 Usage Guide

### For Customers
1. **Browse Products**: Visit the shop page to see all available candles
2. **Search & Filter**: Use search bar and category filters to find specific products
3. **View Details**: Click on products to see detailed information
4. **Add to Cart**: Add desired items to your shopping cart
5. **Checkout**: Complete your purchase with shipping information
6. **Track Orders**: View order history and status in your profile

### For Administrators
1. **Dashboard**: Access admin dashboard for store overview
2. **Product Management**: Add, edit, or remove products
3. **Order Management**: Process and track customer orders
4. **User Management**: Manage customer accounts
5. **Inventory**: Monitor stock levels and sales

## 🔒 Security Features

- **Password Hashing**: Secure password storage using PBKDF2
- **Session Management**: Secure session handling
- **Input Validation**: Form validation and sanitization
- **SQL Injection Protection**: Parameterized queries
- **XSS Protection**: Input sanitization
- **CSRF Protection**: Form token validation

## 🎨 Customization

### Styling
- Modify `static/styles.css` for custom styling
- Update color scheme in CSS variables
- Add custom fonts and icons

### Functionality
- Extend forms in `forms.py`
- Add new routes in `__init__.py`
- Create new blueprints for additional features

### Database
- Modify `schema.sql` for database changes
- Add new tables and relationships
- Update existing queries as needed

## 🚀 Deployment

### Development
```bash
flask run
```

### Production
1. Set `FLASK_ENV=production`
2. Use a production WSGI server (Gunicorn, uWSGI)
3. Set up a reverse proxy (Nginx)
4. Configure SSL certificates
5. Use a production database (PostgreSQL/MySQL)

### Docker Deployment
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["flask", "run", "--host=0.0.0.0"]
```

## 🧪 Testing

Run tests to ensure functionality:
```bash
python -m pytest tests/
```

## 📈 Performance Optimization

- **Database Indexing**: Optimized queries with proper indexes
- **Image Optimization**: Compressed product images
- **Caching**: Implement Redis for session and data caching
- **CDN**: Use CDN for static assets
- **Database Connection Pooling**: For production databases

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the documentation
- Review the code comments

## 🔄 Changelog

### Version 2.0.0 (Enhanced)
- ✅ Enhanced database schema with categories and order items
- ✅ Improved authentication with better security
- ✅ Advanced product search and filtering
- ✅ Responsive design with modern UI/UX
- ✅ Admin dashboard with comprehensive management
- ✅ Form validation and error handling
- ✅ Pagination and performance optimizations
- ✅ Product detail pages with related products
- ✅ Enhanced cart functionality with quantity management
- ✅ Better configuration management

### Version 1.0.0 (Initial)
- ✅ Basic e-commerce functionality
- ✅ User authentication
- ✅ Product catalog
- ✅ Shopping cart
- ✅ Order processing

---

**Happy Shopping! 🕯️✨** 