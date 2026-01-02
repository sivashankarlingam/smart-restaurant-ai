from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from datetime import datetime, timedelta
import os
import joblib
import numpy as np
from functools import wraps
import warnings
from werkzeug.utils import secure_filename
from bson.objectid import ObjectId
warnings.filterwarnings('ignore')

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['MONGO_URI'] = 'mongodb://localhost:27017/smart_restaurant'

# MongoDB connection
try:
    client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=5000)
    db = client['smart_restaurant']
    users_collection = db['users']
    menu_collection = db['menu']
    orders_collection = db['orders']
    reservations_collection = db['reservations']
    print("✓ MongoDB connected successfully!")
except Exception as e:
    print(f"MongoDB connection error: {e}")
    db = None

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ============================================================================
# LOAD TRAINED ML MODELS
# ============================================================================

print("\n" + "="*70)
print("🤖 LOADING TRAINED ML MODELS")
print("="*70)

MODELS_PATH = 'trained_models/'
MODELS = {}

# Model paths
model_files = {
    'knn_recommender': 'recommender_knn_model.pkl',
    'rating_predictor': 'rating_prediction_model.pkl',
    'category_predictor': 'category_preference_model.pkl',
    'user_item_matrix': 'user_item_matrix.pkl',
    'category_mapping': 'category_mapping.pkl'
}

# Load models
for model_name, file_name in model_files.items():
    model_path = os.path.join(MODELS_PATH, file_name)
    try:
        if os.path.exists(model_path):
            MODELS[model_name] = joblib.load(model_path)
            print(f"✅ Loaded: {model_name} from {file_name}")
        else:
            print(f"⚠️  {file_name} not found. AI features may be limited.")
            MODELS[model_name] = None
    except Exception as e:
        print(f"❌ Error loading {model_name}: {e}")
        MODELS[model_name] = None

print("="*70)

# ============================================================================
# AI RECOMMENDATION FUNCTIONS
# ============================================================================

def get_ai_recommendations(user_id):
    """
    Get personalized recommendations using trained ML models.
    Uses collaborative filtering and preference prediction.
    """
    user = users_collection.find_one({'_id': ObjectId(user_id)})

    if not user or not user.get('order_history'):
        # Return popular items for new users
        popular_items = list(menu_collection.find({'available': True}).limit(3))
        return popular_items

    try:
        # Get user's past orders
        past_order_ids = user.get('order_history', [])
        past_orders = list(orders_collection.find({'_id': {'$in': [ObjectId(oid) for oid in past_order_ids]}}))

        # Extract frequently ordered items
        item_frequency = {}
        for order in past_orders:
            for item in order.get('items', []):
                item_id = item.get('item_id')
                if item_id in item_frequency:
                    item_frequency[item_id] += 1
                else:
                    item_frequency[item_id] = 1

        # If KNN model is loaded, use it for better recommendations
        if MODELS.get('knn_recommender') and MODELS.get('user_item_matrix') is not None:
            try:
                user_item_matrix = MODELS['user_item_matrix']
                if user_id in user_item_matrix.index:
                    user_vec = user_item_matrix.loc[user_id].values.reshape(1, -1)
                    distances, indices = MODELS['knn_recommender'].kneighbors(user_vec, n_neighbors=3)
                    recommended_items = user_item_matrix.columns[indices[0]]

                    # Fetch menu items matching recommendations
                    recommendations = []
                    for item_name in recommended_items:
                        item = menu_collection.find_one({'name': item_name, 'available': True})
                        if item:
                            recommendations.append(item)

                    if recommendations:
                        return recommendations[:3]
            except Exception as e:
                print(f"KNN recommendation error: {e}")

        # Fallback: Use traditional collaborative filtering
        if item_frequency:
            most_ordered_id = max(item_frequency, key=item_frequency.get)
            most_ordered_item = menu_collection.find_one({'_id': ObjectId(most_ordered_id)})

            if most_ordered_item:
                recommendations = list(menu_collection.find({
                    'category': most_ordered_item.get('category'),
                    '_id': {'$ne': ObjectId(most_ordered_id)},
                    'available': True
                }).limit(3))

                if recommendations:
                    return recommendations

    except Exception as e:
        print(f"Recommendation error: {e}")

    # Default: Return popular items
    return list(menu_collection.find({'available': True}).limit(3))


def predict_item_quality(price, quantity):
    """
    Predict if an item will be rated high (quality prediction).
    Uses trained Random Forest model.
    """
    try:
        if MODELS.get('rating_predictor') is None:
            return 0.5  # Default confidence

        X = np.array([[price, quantity]])
        prediction = MODELS['rating_predictor'].predict(X)[0]
        confidence = MODELS['rating_predictor'].predict_proba(X)[0].max()

        return confidence if prediction == 1 else 1 - confidence
    except Exception as e:
        print(f"Quality prediction error: {e}")
        return 0.5


def predict_preferred_category(price, quantity, rating):
    """
    Predict user's preferred category.
    Uses trained category preference model.
    """
    try:
        if MODELS.get('category_predictor') is None:
            return "Main Course"

        X = np.array([[price, quantity, rating]])
        category_encoded = MODELS['category_predictor'].predict(X)[0]

        # Reverse mapping
        category_map = MODELS.get('category_mapping', {})
        reverse_map = {v: k for k, v in category_map.items()} if category_map else {}

        return reverse_map.get(category_encoded, "Main Course")
    except Exception as e:
        print(f"Category prediction error: {e}")
        return "Main Course"


# User class for Flask-Login
class User:
    def __init__(self, user_data):
        self.id = str(user_data['_id'])
        self.username = user_data['username']
        self.email = user_data['email']
        self.role = user_data.get('role', 'user')
        self.is_active = True
        self.is_authenticated = True
        self.is_anonymous = False

    def get_id(self):
        return self.id

@login_manager.user_loader
def load_user(user_id):
    user_data = users_collection.find_one({'_id': ObjectId(user_id)})
    if user_data:
        return User(user_data)
    return None

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required!', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================================
# ROUTES
# ============================================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone', '')

        # Check if user exists
        if users_collection.find_one({'email': email}):
            flash('Email already registered!', 'error')
            return redirect(url_for('register'))

        # Create new user
        hashed_password = generate_password_hash(password)
        user_data = {
            'username': username,
            'email': email,
            'password': hashed_password,
            'phone': phone,
            'role': 'user',
            'created_at': datetime.now(),
            'order_history': [],
            'preferences': {'favorite_category': None, 'dietary_restrictions': []}
        }

        users_collection.insert_one(user_data)
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user_data = users_collection.find_one({'email': email})

        if user_data and check_password_hash(user_data['password'], password):
            user = User(user_data)
            login_user(user)
            flash('Login successful!', 'success')

            # Redirect based on role
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password!', 'error')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get user's order history
    user_orders = list(orders_collection.find({'user_id': current_user.id}).sort('order_date', -1).limit(5))

    # Get AI recommendations using trained models
    recommendations = get_ai_recommendations(current_user.id)

    return render_template('dashboard.html', orders=user_orders, recommendations=recommendations)

@app.route('/menu')
@login_required
def menu():
    # Get all menu items
    menu_items = list(menu_collection.find({'available': True}))

    # Get AI recommendations
    recommendations = get_ai_recommendations(current_user.id)

    return render_template('menu.html', menu_items=menu_items, recommendations=recommendations)

@app.route('/order', methods=['GET', 'POST'])
@login_required
def place_order():
    if request.method == 'POST':
        items = request.form.getlist('items[]')
        quantities = request.form.getlist('quantities[]')

        order_items = []
        total_amount = 0

        for item_id, quantity in zip(items, quantities):
            item = menu_collection.find_one({'_id': ObjectId(item_id)})
            if item:
                qty = int(quantity)

                # Use ML model to assess item quality
                quality_score = predict_item_quality(item['price'], qty)

                order_items.append({
                    'item_id': item_id,
                    'name': item['name'],
                    'price': item['price'],
                    'quantity': qty,
                    'subtotal': item['price'] * qty,
                    'quality_score': quality_score  # 🤖 ML prediction
                })
                total_amount += item['price'] * qty

        # Create order
        order_data = {
            'user_id': current_user.id,
            'items': order_items,
            'total_amount': total_amount,
            'status': 'pending',
            'order_date': datetime.now(),
            'delivery_address': request.form.get('address', ''),
            'ai_recommended': request.form.get('ai_recommended') == 'true',
            'feedback': None
        }

        order_id = orders_collection.insert_one(order_data).inserted_id

        # Update user order history
        users_collection.update_one(
            {'_id': ObjectId(current_user.id)},
            {'$push': {'order_history': str(order_id)}}
        )

        flash('Order placed successfully!', 'success')
        return redirect(url_for('order_tracking', order_id=str(order_id)))

    menu_items = list(menu_collection.find({'available': True}))
    return render_template('order.html', menu_items=menu_items)

@app.route('/order/tracking/<order_id>', methods=['GET', 'POST'])
@login_required
def order_tracking(order_id):
    order = orders_collection.find_one({'_id': ObjectId(order_id), 'user_id': current_user.id})
    if not order:
        flash('Order not found!', 'error')
        return redirect(url_for('dashboard'))

    if request.method == 'POST' and order.get('status') == 'delivered' and not order.get('feedback'):
        rating = request.form.get('rating')
        comment = request.form.get('comment', '')

        # Map string rating to numeric
        rating_map = {'excellent': 5, 'good': 4, 'average': 3, 'bad': 2}
        numeric_rating = rating_map.get(rating, 3)

        orders_collection.update_one(
            {'_id': ObjectId(order_id)},
            {'$set': {
                'feedback': {
                    'rating': numeric_rating,
                    'text_rating': rating,
                    'comment': comment,
                    'submitted_at': datetime.now()
                }
            }}
        )
        flash('Thank you for your feedback!', 'success')
        order = orders_collection.find_one({'_id': ObjectId(order_id), 'user_id': current_user.id})  # Refresh order

    return render_template('order_tracking.html', order=order)

# ============================================================================
# ADMIN ROUTES
# ============================================================================

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    # Get statistics
    total_users = users_collection.count_documents({})
    total_orders = orders_collection.count_documents({})
    total_menu_items = menu_collection.count_documents({})
    recent_orders = list(orders_collection.find().sort('order_date', -1).limit(10))
    total_revenue = sum([order.get('total_amount', 0) for order in orders_collection.find()])

    # AI Model Status
    model_status = {
        'knn_recommender': MODELS.get('knn_recommender') is not None,
        'rating_predictor': MODELS.get('rating_predictor') is not None,
        'category_predictor': MODELS.get('category_predictor') is not None
    }

    stats = {
        'total_users': total_users,
        'total_orders': total_orders,
        'total_menu_items': total_menu_items,
        'total_revenue': total_revenue,
        'model_status': model_status
    }

    return render_template('admin/admin_dashboard.html', stats=stats, recent_orders=recent_orders)

@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_users():
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            # Add new user
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            phone = request.form.get('phone', '')
            role = request.form.get('role', 'user')
            
            if users_collection.find_one({'email': email}):
                flash('Email already exists!', 'error')
                return redirect(url_for('manage_users'))
            
            hashed_password = generate_password_hash(password)
            user_data = {
                'username': username,
                'email': email,
                'password': hashed_password,
                'phone': phone,
                'role': role,
                'created_at': datetime.now(),
                'order_history': [],
                'preferences': {'favorite_category': None, 'dietary_restrictions': []}
            }
            users_collection.insert_one(user_data)
            flash('User added successfully!', 'success')
            return redirect(url_for('manage_users'))
        
        elif action == 'update':
            # Update user
            user_id = request.form.get('user_id')
            updates = {
                'username': request.form.get('username'),
                'email': request.form.get('email'),
                'phone': request.form.get('phone', ''),
                'role': request.form.get('role')
            }
            # Don't update password unless provided
            password = request.form.get('password', '').strip()
            if password:
                updates['password'] = generate_password_hash(password)
            
            users_collection.update_one({'_id': ObjectId(user_id)}, {'$set': updates})
            flash('User updated successfully!', 'success')
            return redirect(url_for('manage_users'))
        
        elif action == 'delete':
            # Delete user
            user_id = request.form.get('user_id')
            if str(current_user.id) == user_id:
                flash('Cannot delete yourself!', 'error')
                return redirect(url_for('manage_users'))
            
            # Check if email is unique after deletion (but since deleting, no need)
            deleted_user = users_collection.find_one({'_id': ObjectId(user_id)})
            if deleted_user:
                users_collection.delete_one({'_id': ObjectId(user_id)})
                flash('User deleted successfully!', 'success')
            else:
                flash('User not found!', 'error')
            return redirect(url_for('manage_users'))

    users = list(users_collection.find())
    return render_template('admin/manage_users.html', users=users)


@app.route('/admin/menu', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_menu():
    if request.method == 'POST':
        if 'delete_id' in request.form:
            # Delete menu item
            item_id = request.form['delete_id']
            menu_collection.delete_one({'_id': ObjectId(item_id)})
            flash('Menu item deleted successfully!', 'success')
            return redirect(url_for('manage_menu'))

        # Add new menu item
        menu_item = {
            'name': request.form.get('name'),
            'description': request.form.get('description'),
            'price': float(request.form.get('price')),
            'category': request.form.get('category'),
            'available': True,
            'created_at': datetime.now()
        }

        # Handle image upload
        image_url = request.form.get('image_url', '')
        if 'image_file' in request.files:
            file = request.files['image_file']
            if file.filename != '':
                # Secure filename and save to static/images/
                filename = secure_filename(file.filename)
                if filename != '':
                    # Ensure directory exists
                    upload_dir = os.path.join('static', 'images')
                    os.makedirs(upload_dir, exist_ok=True)
                    filepath = os.path.join(upload_dir, filename)
                    file.save(filepath)
                    image_url = f'/static/images/{filename}'

        menu_item['image_url'] = image_url
        menu_collection.insert_one(menu_item)
        flash('Menu item added successfully!', 'success')
        return redirect(url_for('manage_menu'))

    menu_items = list(menu_collection.find())
    return render_template('admin/manage_menu.html', menu_items=menu_items)

@app.route('/admin/menu/delete/<item_id>', methods=['POST'])
@login_required
@admin_required
def delete_menu_item(item_id):
    menu_collection.delete_one({'_id': ObjectId(item_id)})
    flash('Menu item deleted successfully!', 'success')
    return redirect(url_for('manage_menu'))

@app.route('/admin/menu/edit/<item_id>', methods=['POST'])
@login_required
@admin_required
def edit_menu_item(item_id):
    updates = {
        'name': request.form.get('name'),
        'description': request.form.get('description'),
        'price': float(request.form.get('price')),
        'category': request.form.get('category'),
        'available': request.form.get('available') == 'true'
    }
    menu_collection.update_one({'_id': ObjectId(item_id)}, {'$set': updates})
    flash('Menu item updated successfully!', 'success')
    return redirect(url_for('manage_menu'))

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/recommendations')
@login_required
def api_recommendations():
    """API endpoint to get AI recommendations"""
    recommendations = get_ai_recommendations(current_user.id)
    return jsonify([{
        'id': str(item['_id']),
        'name': item['name'],
        'description': item.get('description', ''),
        'price': item['price'],
        'category': item.get('category', '')
    } for item in recommendations])

@app.route('/api/predict-quality', methods=['POST'])
@login_required
def api_predict_quality():
    """API endpoint for item quality prediction"""
    data = request.get_json()
    price = data.get('price', 0)
    quantity = data.get('quantity', 1)

    quality = predict_item_quality(price, quantity)
    return jsonify({'quality_score': quality, 'recommended': quality > 0.7})

@app.route('/api/predict-category', methods=['POST'])
@login_required
def api_predict_category():
    """API endpoint for category prediction"""
    data = request.get_json()
    price = data.get('price', 0)
    quantity = data.get('quantity', 1)
    rating = data.get('rating', 4.0)

    category = predict_preferred_category(price, quantity, rating)
    return jsonify({'predicted_category': category})

@app.route('/api/model-status')
@login_required
@admin_required
def api_model_status():
    """API endpoint to check model status"""
    status = {
        'knn_recommender': MODELS.get('knn_recommender') is not None,
        'rating_predictor': MODELS.get('rating_predictor') is not None,
        'category_predictor': MODELS.get('category_predictor') is not None,
        'all_models_loaded': all([
            MODELS.get('knn_recommender') is not None,
            MODELS.get('rating_predictor') is not None,
            MODELS.get('category_predictor') is not None
        ])
    }
    return jsonify(status)

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    # Create default admin user if not exists
    if db is not None and not users_collection.find_one({'role': 'admin'}):
        admin_user = {
            'username': 'admin',
            'email': 'admin@restaurant.com',
            'password': generate_password_hash('admin123'),
            'phone': '1234567890',
            'role': 'admin',
            'created_at': datetime.now(),
            'order_history': [],
            'preferences': {'favorite_category': None, 'dietary_restrictions': []}
        }
        users_collection.insert_one(admin_user)
        print("✓ Default admin user created (email: admin@restaurant.com, password: admin123)")

    app.run(debug=True, host='0.0.0.0', port=5000)
