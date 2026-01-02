from pymongo import MongoClient
from werkzeug.security import generate_password_hash
from datetime import datetime
import pandas as pd

client = MongoClient('mongodb://localhost:27017/')
db = client['smart_restaurant']

print("Clearing existing data...")
db.users.delete_many({})
db.menu.delete_many({})
db.orders.delete_many({})

print("Creating admin user...")
admin_user = {
    'username': 'admin',
    'email': 'admin@restaurant.com',
    'password': generate_password_hash('admin123'),
    'phone': '1234567890',
    'role': 'admin',
    'created_at': datetime.now(),
    'order_history': [],
    'preferences': {'favorite_category': None}
}
db.users.insert_one(admin_user)

print("Creating sample users...")
sample_users = [
    {
        'username': 'john_doe',
        'email': 'john@example.com',
        'password': generate_password_hash('password123'),
        'phone': '9876543210',
        'role': 'user',
        'created_at': datetime.now(),
        'order_history': [],
        'preferences': {}
    },
    {
        'username': 'jane_smith',
        'email': 'jane@example.com',
        'password': generate_password_hash('password123'),
        'phone': '9876543211',
        'role': 'user',
        'created_at': datetime.now(),
        'order_history': [],
        'preferences': {}
    }
]
db.users.insert_many(sample_users)

print("Creating menu items...")
menu_items = [
    {'name': 'Margherita Pizza', 'description': 'Classic pizza with fresh tomatoes and mozzarella', 'price': 299, 'category': 'Main Course', 'image_url': 'https://images.unsplash.com/photo-1513104890138-7c749659a591?w=300&h=200&fit=crop', 'available': True, 'created_at': datetime.now()},
    {'name': 'Grilled Chicken Tikka', 'description': 'Tender grilled chicken marinated in Indian spices', 'price': 399, 'category': 'Main Course', 'image_url': 'https://images.unsplash.com/photo-1565299624946-b28f40a0ca4b?w=300&h=200&fit=crop', 'available': True, 'created_at': datetime.now()},
    {'name': 'Vegetable Spring Rolls', 'description': 'Crispy rolls filled with fresh vegetables', 'price': 199, 'category': 'Starters', 'image_url': 'https://images.unsplash.com/photo-1559314809-0f31657def5e?w=300&h=200&fit=crop', 'available': True, 'created_at': datetime.now()},
    {'name': 'Chocolate Cake', 'description': 'Rich and moist chocolate cake', 'price': 179, 'category': 'Desserts', 'image_url': 'https://images.unsplash.com/photo-1562440499-64b4f1b6caf5?w=300&h=200&fit=crop', 'available': True, 'created_at': datetime.now()},
    {'name': 'Fresh Orange Juice', 'description': 'Freshly squeezed orange juice', 'price': 99, 'category': 'Beverages', 'image_url': 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=300&h=200&fit=crop', 'available': True, 'created_at': datetime.now()},
]
db.menu.insert_many(menu_items)

print("\n✅ Database initialized successfully!")
print("Admin: admin@restaurant.com / admin123")
print("User: john@example.com / password123")
