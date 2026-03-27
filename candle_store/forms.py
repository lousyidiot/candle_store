from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, DecimalField, SelectField, FileField, BooleanField, SubmitField, IntegerField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional
from wtforms.widgets import TextArea


class RegisterForm(FlaskForm):
    """Registration form with validation"""
    username = StringField('Username', validators=[
        DataRequired(message='Username is required'),
        Length(min=3, max=50, message='Username must be between 3 and 50 characters')
    ])
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address'),
        Length(max=120, message='Email must be less than 120 characters')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=8, message='Password must be at least 8 characters')
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password'),
        EqualTo('password', message='Passwords must match')
    ])
    agree_terms = BooleanField('I agree to the Terms and Conditions', validators=[
        DataRequired(message='You must agree to the terms and conditions')
    ])
    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    """Login form with validation"""
    username = StringField('Username', validators=[
        DataRequired(message='Username is required'),
        Length(min=3, max=50, message='Username must be between 3 and 50 characters')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=6, message='Password must be at least 6 characters')
    ])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField("Login")


class ProductForm(FlaskForm):
    """Product form for adding/editing products"""
    name = StringField('Product Name', validators=[
        DataRequired(message='Product name is required'),
        Length(max=100, message='Product name must be less than 100 characters')
    ])
    description = TextAreaField('Description', validators=[
        DataRequired(message='Description is required'),
        Length(max=500, message='Description must be less than 500 characters')
    ], widget=TextArea())
    short_description = TextAreaField('Short Description', validators=[
        Optional(),
        Length(max=200, message='Short description must be less than 200 characters')
    ], widget=TextArea())
    price = DecimalField('Regular Price', validators=[
        DataRequired(message='Price is required'),
        NumberRange(min=0.01, message='Price must be greater than 0')
    ])
    sale_price = DecimalField('Sale Price', validators=[
        Optional(),
        NumberRange(min=0.01, message='Sale price must be greater than 0')
    ])
    stock_quantity = IntegerField('Stock Quantity', validators=[
        Optional(),
        NumberRange(min=0, message='Stock quantity must be 0 or greater')
    ])
    sku = StringField('SKU', validators=[
        Optional(),
        Length(max=50, message='SKU must be less than 50 characters')
    ])
    image_url = StringField('Image URL', validators=[
        Optional(),
        Length(max=255, message='Image URL must be less than 255 characters')
    ])
    category = SelectField('Category', choices=[
        ('aromatherapy', 'Aromatherapy'),
        ('decorative', 'Decorative'),
        ('seasonal', 'Seasonal'),
        ('gift', 'Gift'),
        ('luxury', 'Luxury')
    ], validators=[DataRequired(message='Category is required')])
    is_featured = BooleanField('Featured Product')
    is_active = BooleanField('Active Product', default=True)
    submit = SubmitField('Save Product')


class CheckoutForm(FlaskForm):
    """Checkout form for order completion"""
    name = StringField('Full Name', validators=[
        DataRequired(message='Full name is required'),
        Length(max=100, message='Name must be less than 100 characters')
    ])
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])
    address = TextAreaField('Shipping Address', validators=[
        DataRequired(message='Shipping address is required'),
        Length(max=300, message='Address must be less than 300 characters')
    ], widget=TextArea())
    phone = StringField('Phone Number', validators=[
        Optional(),
        Length(max=20, message='Phone number must be less than 20 characters')
    ])
    notes = TextAreaField('Order Notes', validators=[
        Optional(),
        Length(max=200, message='Notes must be less than 200 characters')
    ], widget=TextArea())


class SearchForm(FlaskForm):
    """Search form for product filtering"""
    query = StringField('Search', validators=[
        Optional(),
        Length(max=100, message='Search query must be less than 100 characters')
    ])
    category = SelectField('Category', choices=[
        ('', 'All Categories'),
        ('aromatherapy', 'Aromatherapy'),
        ('decorative', 'Decorative'),
        ('seasonal', 'Seasonal'),
        ('gift', 'Gift'),
        ('luxury', 'Luxury')
    ])
    min_price = DecimalField('Min Price', validators=[
        Optional(),
        NumberRange(min=0, message='Minimum price must be 0 or greater')
    ])
    max_price = DecimalField('Max Price', validators=[
        Optional(),
        NumberRange(min=0, message='Maximum price must be 0 or greater')
    ])
