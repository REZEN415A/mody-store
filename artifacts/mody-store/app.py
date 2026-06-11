import os
import json
import uuid
import math
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import (
    Flask, render_template, redirect, url_for, request,
    flash, session, jsonify, abort
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'mody_store.db')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'mody-store-secret-2024-xk9p')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DATABASE_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)


# ─────────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────────

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    orders = db.relationship('Order', backref='customer', lazy=True)
    reviews = db.relationship('Review', backref='author', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    old_price = db.Column(db.Float, nullable=True)
    category = db.Column(db.String(80), nullable=False)
    stock = db.Column(db.Integer, default=0)
    is_visible = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)
    status_featured = db.Column(db.Boolean, default=False)
    status_new = db.Column(db.Boolean, default=False)
    status_bestseller = db.Column(db.Boolean, default=False)
    status_sale = db.Column(db.Boolean, default=False)
    status_coming_soon = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    images = db.relationship('ProductImage', backref='product', lazy=True, cascade='all, delete-orphan')
    colors = db.relationship('ProductColor', backref='product', lazy=True, cascade='all, delete-orphan')
    sizes = db.relationship('ProductSize', backref='product', lazy=True, cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='product', lazy=True, cascade='all, delete-orphan')
    order_items = db.relationship('OrderItem', backref='product', lazy=True)

    @property
    def main_image(self):
        img = ProductImage.query.filter_by(product_id=self.id, is_main=True).first()
        if img:
            return img.filename
        img = ProductImage.query.filter_by(product_id=self.id).first()
        return img.filename if img else 'placeholder.png'

    @property
    def avg_rating(self):
        visible = [r for r in self.reviews if r.is_visible]
        if not visible:
            return 0
        return round(sum(r.rating for r in visible) / len(visible), 1)

    @property
    def review_count(self):
        return len([r for r in self.reviews if r.is_visible])

    @property
    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return int(((self.old_price - self.price) / self.old_price) * 100)
        return 0

    @property
    def color_list(self):
        return [c.name for c in self.colors]

    @property
    def size_list(self):
        return [s.name for s in self.sizes]

    def images_for_color(self, color_name):
        imgs = ProductImage.query.filter_by(product_id=self.id, color=color_name).all()
        if not imgs:
            imgs = ProductImage.query.filter_by(product_id=self.id).all()
        return [i.filename for i in imgs]


class ProductImage(db.Model):
    __tablename__ = 'product_images'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    filename = db.Column(db.String(200), nullable=False)
    is_main = db.Column(db.Boolean, default=False)
    color = db.Column(db.String(80), nullable=True)
    sort_order = db.Column(db.Integer, default=0)


class ProductColor(db.Model):
    __tablename__ = 'product_colors'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    hex_code = db.Column(db.String(10), nullable=True)


class ProductSize(db.Model):
    __tablename__ = 'product_sizes'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    name = db.Column(db.String(40), nullable=False)


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(40), default='pending')
    whatsapp_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')


class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    color = db.Column(db.String(80), nullable=True)
    size = db.Column(db.String(40), nullable=True)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)


class Review(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    is_visible = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_image(file):
    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(UPLOAD_FOLDER, filename))
        return filename
    return None


def get_cart():
    return session.get('cart', [])


def save_cart(cart):
    session['cart'] = cart
    session.modified = True


def cart_count():
    return sum(item['quantity'] for item in get_cart())


def cart_total():
    return sum(item['price'] * item['quantity'] for item in get_cart())


@app.context_processor
def inject_globals():
    return {
        'cart_count': cart_count(),
        'categories': ['T-Shirts', 'Hoodies', 'Pants', 'Shoes', 'Accessories'],
        'current_year': datetime.utcnow().year,
    }


# ─────────────────────────────────────────────
# PUBLIC ROUTES
# ─────────────────────────────────────────────

@app.route('/')
def index():
    featured = Product.query.filter_by(is_visible=True, status_featured=True).order_by(Product.sort_order).all()
    new_products = Product.query.filter_by(is_visible=True, status_new=True).order_by(Product.created_at.desc()).limit(12).all()
    bestsellers = Product.query.filter_by(is_visible=True, status_bestseller=True).order_by(Product.sort_order).limit(12).all()
    cat_products = {}
    for cat in ['T-Shirts', 'Hoodies', 'Pants', 'Shoes', 'Accessories']:
        cat_products[cat] = Product.query.filter_by(is_visible=True, category=cat).order_by(Product.sort_order).limit(12).all()
    return render_template('index.html',
                           featured=featured,
                           new_products=new_products,
                           bestsellers=bestsellers,
                           cat_products=cat_products)


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    if not product.is_visible and (not current_user.is_authenticated or not current_user.is_admin):
        abort(404)
    visible_reviews = [r for r in product.reviews if r.is_visible]
    positive_reviews = [r for r in visible_reviews if r.rating >= 4][:2]
    negative_reviews = [r for r in visible_reviews if r.rating <= 2][:1]
    shown_reviews = positive_reviews + negative_reviews
    user_purchased = False
    user_reviewed = False
    if current_user.is_authenticated:
        purchased_ids = {item.product_id for order in current_user.orders for item in order.items}
        user_purchased = product.id in purchased_ids
        user_reviewed = any(r.user_id == current_user.id for r in product.reviews)
    all_images = ProductImage.query.filter_by(product_id=product.id).order_by(ProductImage.sort_order).all()
    color_images = {}
    for color in product.colors:
        imgs = [i.filename for i in all_images if i.color == color.name]
        if not imgs:
            imgs = [i.filename for i in all_images]
        color_images[color.name] = imgs
    return render_template('product.html',
                           product=product,
                           shown_reviews=shown_reviews,
                           total_reviews=len(visible_reviews),
                           user_purchased=user_purchased,
                           user_reviewed=user_reviewed,
                           color_images=json.dumps(color_images),
                           all_images=all_images)


@app.route('/product/<int:product_id>/reviews')
def all_reviews(product_id):
    product = Product.query.get_or_404(product_id)
    page = request.args.get('page', 1, type=int)
    per_page = 10
    visible_reviews = [r for r in product.reviews if r.is_visible]
    total = len(visible_reviews)
    start = (page - 1) * per_page
    reviews = visible_reviews[start:start + per_page]
    total_pages = math.ceil(total / per_page) if total > 0 else 1
    return render_template('reviews.html',
                           product=product,
                           reviews=reviews,
                           page=page,
                           total_pages=total_pages,
                           total=total)


@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '')
    sort = request.args.get('sort', 'relevance')
    query = Product.query.filter_by(is_visible=True)
    if q:
        query = query.filter(
            db.or_(
                Product.name.ilike(f'%{q}%'),
                Product.description.ilike(f'%{q}%'),
                Product.category.ilike(f'%{q}%')
            )
        )
    if category:
        query = query.filter_by(category=category)
    if sort == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort == 'newest':
        query = query.order_by(Product.created_at.desc())
    else:
        query = query.order_by(Product.sort_order)
    products = query.all()
    return render_template('search.html', products=products, q=q, category=category, sort=sort)


@app.route('/category/<category_name>')
def category(category_name):
    products = Product.query.filter_by(is_visible=True, category=category_name).order_by(Product.sort_order).all()
    return render_template('search.html', products=products, q='', category=category_name, sort='relevance')


# ─────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        errors = []
        if not full_name or len(full_name) < 2:
            errors.append('يجب أن يكون الاسم الكامل حرفين على الأقل.')
        if not email or '@' not in email:
            errors.append('الرجاء إدخال بريد إلكتروني صحيح.')
        if len(password) < 6:
            errors.append('يجب أن تكون كلمة المرور 6 أحرف على الأقل.')
        if password != confirm:
            errors.append('كلمتا المرور غير متطابقتين.')
        if User.query.filter_by(email=email).first():
            errors.append('هذا البريد الإلكتروني مسجّل مسبقاً.')
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('register.html', full_name=full_name, email=email)
        user = User(full_name=full_name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('أهلاً بك في متجر ModY! تم إنشاء حسابك بنجاح.', 'success')
        return redirect(url_for('index'))
    return render_template('register.html', full_name='', email='')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            flash(f'مرحباً بعودتك، {user.full_name}!', 'success')
            return redirect(next_page or url_for('index'))
        flash('البريد الإلكتروني أو كلمة المرور غير صحيحة.', 'error')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('تم تسجيل الخروج بنجاح.', 'info')
    return redirect(url_for('index'))


# ─────────────────────────────────────────────
# CART ROUTES
# ─────────────────────────────────────────────

@app.route('/cart')
def cart():
    cart_items = get_cart()
    enriched = []
    for item in cart_items:
        prod = db.session.get(Product, item['product_id'])
        if prod:
            enriched.append({**item, 'product': prod})
    total = sum(i['price'] * i['quantity'] for i in cart_items)
    return render_template('cart.html', cart_items=enriched, total=total)


@app.route('/cart/add', methods=['POST'])
def cart_add():
    if not current_user.is_authenticated:
        return jsonify({'error': 'login_required', 'message': 'Please log in to add items to your cart.'}), 401
    data = request.get_json()
    product_id = data.get('product_id')
    color = data.get('color', '')
    size = data.get('size', '')
    quantity = int(data.get('quantity', 1))
    product = db.session.get(Product, product_id)
    if not product or not product.is_visible:
        return jsonify({'error': 'Product not found'}), 404
    if product.stock <= 0:
        return jsonify({'error': 'Out of stock'}), 400
    cart = get_cart()
    key = f"{product_id}_{color}_{size}"
    for item in cart:
        if item.get('key') == key:
            item['quantity'] = min(item['quantity'] + quantity, product.stock)
            save_cart(cart)
            return jsonify({'success': True, 'cart_count': cart_count(), 'message': 'Cart updated'})
    cart.append({
        'key': key,
        'product_id': product_id,
        'name': product.name,
        'color': color,
        'size': size,
        'quantity': quantity,
        'price': product.price,
        'image': product.main_image,
    })
    save_cart(cart)
    return jsonify({'success': True, 'cart_count': cart_count(), 'message': 'Added to cart'})


@app.route('/cart/update', methods=['POST'])
def cart_update():
    data = request.get_json()
    key = data.get('key')
    quantity = int(data.get('quantity', 1))
    cart = get_cart()
    for item in cart:
        if item.get('key') == key:
            if quantity <= 0:
                cart.remove(item)
            else:
                item['quantity'] = quantity
            break
    save_cart(cart)
    total = cart_total()
    return jsonify({'success': True, 'cart_count': cart_count(), 'cart_total': total})


@app.route('/cart/remove', methods=['POST'])
def cart_remove():
    data = request.get_json()
    key = data.get('key')
    cart = [i for i in get_cart() if i.get('key') != key]
    save_cart(cart)
    return jsonify({'success': True, 'cart_count': cart_count()})


@app.route('/checkout/whatsapp', methods=['POST'])
@login_required
def checkout_whatsapp():
    cart = get_cart()
    if not cart:
        flash('سلة التسوق فارغة.', 'error')
        return redirect(url_for('cart'))
    total = cart_total()
    lines = [f"🛍️ *طلب جديد من متجر ModY*\n"]
    lines.append(f"👤 *العميل:* {current_user.full_name}")
    lines.append(f"📧 *البريد:* {current_user.email}\n")
    lines.append("*تفاصيل الطلب:*")
    for i, item in enumerate(cart, 1):
        lines.append(f"{i}. {item['name']}")
        if item.get('color'):
            lines.append(f"   • اللون: {item['color']}")
        if item.get('size'):
            lines.append(f"   • المقاس: {item['size']}")
        lines.append(f"   • الكمية: {item['quantity']} × {item['price']:.0f} ج.م = {item['quantity']*item['price']:.0f} ج.م")
   # lines.append(f"\n💰 *الإجمالي: {total:.0f} ج.م*")
   # lines.append("\nشكراً لتسوقك من متجر ModY! ✨")
    message = '\n'.join(lines)
    order = Order(
        user_id=current_user.id,
        total_price=total,
        status='pending',
        whatsapp_message=message
    )
    db.session.add(order)
    db.session.flush()
    for item in cart:
        oi = OrderItem(
            order_id=order.id,
            product_id=item['product_id'],
            product_name=item['name'],
            color=item.get('color', ''),
            size=item.get('size', ''),
            quantity=item['quantity'],
            price=item['price']
        )
        db.session.add(oi)
        prod = db.session.get(Product, item['product_id'])
        if prod and prod.stock > 0:
            prod.stock = max(0, prod.stock - item['quantity'])
        for rev_q in db.session.query(Review).filter_by(
            user_id=current_user.id, product_id=item['product_id']
        ).all():
            rev_q.is_verified = True
    db.session.commit()
    save_cart([])
    phone = '201155797789'
    import urllib.parse
    wa_url = f"https://wa.me/{phone}?text={urllib.parse.quote(message)}"
    flash('تم تسجيل طلبك! جارٍ التحويل إلى واتساب...', 'success')
    return render_template('checkout_success.html', wa_url=wa_url, message=message, order=order)


# ─────────────────────────────────────────────
# REVIEW ROUTES
# ─────────────────────────────────────────────

@app.route('/product/<int:product_id>/review', methods=['POST'])
@login_required
def submit_review(product_id):
    product = Product.query.get_or_404(product_id)
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment', '').strip()
    if not rating or rating < 1 or rating > 5:
        flash('الرجاء اختيار تقييم من 1 إلى 5.', 'error')
        return redirect(url_for('product_detail', product_id=product_id))
    existing = Review.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing:
        flash('لقد قيّمت هذا المنتج مسبقاً.', 'error')
        return redirect(url_for('product_detail', product_id=product_id))
    purchased_ids = {item.product_id for order in current_user.orders for item in order.items}
    is_verified = product_id in purchased_ids
    review = Review(
        product_id=product_id,
        user_id=current_user.id,
        rating=rating,
        comment=comment,
        is_verified=is_verified
    )
    db.session.add(review)
    db.session.commit()
    flash('شكراً على تقييمك! تم إرساله بنجاح.', 'success')
    return redirect(url_for('product_detail', product_id=product_id))


# ─────────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────────

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    total_products = Product.query.count()
    total_users = User.query.filter_by(is_admin=False).count()
    total_orders = Order.query.count()
    low_stock = Product.query.filter(Product.stock > 0, Product.stock <= 5).all()
    out_of_stock = Product.query.filter_by(stock=0).count()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    bestselling = db.session.query(
        OrderItem.product_name,
        db.func.sum(OrderItem.quantity).label('total_sold')
    ).group_by(OrderItem.product_name).order_by(db.desc('total_sold')).limit(5).all()
    return render_template('admin/dashboard.html',
                           total_products=total_products,
                           total_users=total_users,
                           total_orders=total_orders,
                           low_stock=low_stock,
                           out_of_stock=out_of_stock,
                           recent_orders=recent_orders,
                           bestselling=bestselling)


@app.route('/admin/products')
@login_required
@admin_required
def admin_products():
    products = Product.query.order_by(Product.sort_order, Product.id).all()
    return render_template('admin/products.html', products=products)


@app.route('/admin/products/new', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_product_new():
    if request.method == 'POST':
        return _save_product(None)
    return render_template('admin/product_form.html', product=None, images=[], colors=[], sizes=[])


@app.route('/admin/products/<int:product_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        return _save_product(product)
    images = ProductImage.query.filter_by(product_id=product.id).order_by(ProductImage.sort_order).all()
    return render_template('admin/product_form.html', product=product,
                           images=images,
                           colors=product.colors,
                           sizes=product.sizes)


def _save_product(product):
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    price = request.form.get('price', type=float)
    old_price = request.form.get('old_price', type=float)
    category = request.form.get('category', '').strip()
    stock = request.form.get('stock', 0, type=int)
    sort_order = request.form.get('sort_order', 0, type=int)
    errors = []
    if not name:
        errors.append('Product name is required.')
    if not price or price <= 0:
        errors.append('Price must be greater than 0.')
    if not category:
        errors.append('Category is required.')
    if errors:
        for e in errors:
            flash(e, 'error')
        product_id = product.id if product else None
        if product_id:
            return redirect(url_for('admin_product_edit', product_id=product_id))
        return redirect(url_for('admin_product_new'))
    if not product:
        product = Product()
        db.session.add(product)
    product.name = name
    product.description = description
    product.price = price
    product.old_price = old_price
    product.category = category
    product.stock = stock
    product.sort_order = sort_order
    product.is_visible = bool(request.form.get('is_visible'))
    product.status_featured = bool(request.form.get('status_featured'))
    product.status_new = bool(request.form.get('status_new'))
    product.status_bestseller = bool(request.form.get('status_bestseller'))
    product.status_sale = bool(request.form.get('status_sale'))
    product.status_coming_soon = bool(request.form.get('status_coming_soon'))
    db.session.flush()
    colors_raw = request.form.get('colors', '')
    sizes_raw = request.form.get('sizes', '')
    ProductColor.query.filter_by(product_id=product.id).delete()
    ProductSize.query.filter_by(product_id=product.id).delete()
    for c in [x.strip() for x in colors_raw.split(',') if x.strip()]:
        db.session.add(ProductColor(product_id=product.id, name=c))
    for s in [x.strip() for x in sizes_raw.split(',') if x.strip()]:
        db.session.add(ProductSize(product_id=product.id, name=s))
    files = request.files.getlist('images')
    main_image_id = request.form.get('main_image_id', type=int)
    image_colors = request.form.getlist('image_color')
    for idx, f in enumerate(files):
        if f and f.filename:
            filename = save_image(f)
            if filename:
                color_tag = image_colors[idx] if idx < len(image_colors) else ''
                img = ProductImage(product_id=product.id, filename=filename,
                                   is_main=False, color=color_tag, sort_order=idx)
                db.session.add(img)
    db.session.flush()
    if main_image_id:
        ProductImage.query.filter_by(product_id=product.id).update({'is_main': False})
        img_to_set = db.session.get(ProductImage, main_image_id)
        if img_to_set and img_to_set.product_id == product.id:
            img_to_set.is_main = True
    else:
        first_img = ProductImage.query.filter_by(product_id=product.id).first()
        if first_img:
            first_img.is_main = True
    db.session.commit()
    flash('تم حفظ المنتج بنجاح.', 'success')
    return redirect(url_for('admin_products'))


@app.route('/admin/products/<int:product_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    for img in product.images:
        img_path = os.path.join(UPLOAD_FOLDER, img.filename)
        if os.path.exists(img_path):
            os.remove(img_path)
    db.session.delete(product)
    db.session.commit()
    flash('تم حذف المنتج بنجاح.', 'success')
    return redirect(url_for('admin_products'))


@app.route('/admin/products/<int:product_id>/toggle', methods=['POST'])
@login_required
@admin_required
def admin_product_toggle(product_id):
    product = Product.query.get_or_404(product_id)
    product.is_visible = not product.is_visible
    db.session.commit()
    return jsonify({'visible': product.is_visible})


@app.route('/admin/products/<int:product_id>/set-main-image', methods=['POST'])
@login_required
@admin_required
def admin_set_main_image(product_id):
    product = Product.query.get_or_404(product_id)
    image_id = request.json.get('image_id')
    ProductImage.query.filter_by(product_id=product.id).update({'is_main': False})
    img = db.session.get(ProductImage, image_id)
    if img and img.product_id == product.id:
        img.is_main = True
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False}), 400


@app.route('/admin/products/<int:product_id>/delete-image', methods=['POST'])
@login_required
@admin_required
def admin_delete_image(product_id):
    image_id = request.json.get('image_id')
    img = db.session.get(ProductImage, image_id)
    if img and img.product_id == product_id:
        path = os.path.join(UPLOAD_FOLDER, img.filename)
        if os.path.exists(path):
            os.remove(path)
        db.session.delete(img)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False}), 400


@app.route('/admin/orders')
@login_required
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)


@app.route('/admin/orders/<int:order_id>/status', methods=['POST'])
@login_required
@admin_required
def admin_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = request.form.get('status', order.status)
    db.session.commit()
    flash('تم تحديث حالة الطلب بنجاح.', 'success')
    return redirect(url_for('admin_orders'))


@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users)


@app.route('/admin/reviews')
@login_required
@admin_required
def admin_reviews():
    reviews = Review.query.order_by(Review.created_at.desc()).all()
    return render_template('admin/reviews.html', reviews=reviews)


@app.route('/admin/reviews/<int:review_id>/toggle', methods=['POST'])
@login_required
@admin_required
def admin_review_toggle(review_id):
    review = Review.query.get_or_404(review_id)
    review.is_visible = not review.is_visible
    db.session.commit()
    return jsonify({'visible': review.is_visible})


@app.route('/admin/reviews/<int:review_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_review_delete(review_id):
    review = Review.query.get_or_404(review_id)
    db.session.delete(review)
    db.session.commit()
    flash('تم حذف التقييم بنجاح.', 'success')
    return redirect(url_for('admin_reviews'))


@app.route('/admin/reorder', methods=['POST'])
@login_required
@admin_required
def admin_reorder():
    data = request.get_json()
    for item in data.get('order', []):
        prod = db.session.get(Product, item['id'])
        if prod:
            prod.sort_order = item['sort']
    db.session.commit()
    return jsonify({'success': True})


# ─────────────────────────────────────────────
# ERROR HANDLERS
# ─────────────────────────────────────────────

@app.errorhandler(403)
def forbidden(e):
    return render_template('error.html', code=403, message='Access forbidden.'), 403


@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message='Page not found.'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', code=500, message='Internal server error.'), 500


# ─────────────────────────────────────────────
# INIT DB
# ─────────────────────────────────────────────

def init_db():
    with app.app_context():
        db.create_all()
        admin_email = 'asdfghjkluhbvgy134@gmail.com'
        if not User.query.filter_by(email=admin_email).first():
            admin = User(
                full_name='Admin',
                email=admin_email,
                is_admin=True
            )
            admin.set_password('mody_store/admin')
            db.session.add(admin)
            db.session.commit()
            print('✅ Default admin account created.')
        print('✅ Database initialized.')


if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
