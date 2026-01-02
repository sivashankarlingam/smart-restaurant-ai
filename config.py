import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-in-production'
    MONGO_URI = os.environ.get('MONGO_URI') or 'mongodb://localhost:27017/smart_restaurant'
    REMEMBER_COOKIE_DURATION = 3600
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    UPLOAD_FOLDER = 'static/uploads'

    # AI Model settings
    MODELS_PATH = 'trained_models/'
    RECOMMENDATION_COUNT = 5
