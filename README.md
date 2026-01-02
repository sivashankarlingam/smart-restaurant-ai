# Smart Restaurant Management System with AI & ML

Complete AI-powered restaurant management system built with Flask, MongoDB, and trained ML models.

## ✨ Features

### Core Features
- User authentication with secure login/register
- MongoDB database integration
- Admin dashboard with statistics
- Menu management (CRUD operations)
- Order placement and tracking

### 🤖 AI/ML Features
- **KNN Recommendation Engine**: Personalized menu recommendations
- **Rating Prediction**: Predict item quality scores
- **Category Preference**: ML-based category suggestions
- **Real-time Predictions**: API endpoints for all models

## 🚀 Quick Start

### 1. Train Models in Google Colab
- Open `MODEL_TRAINING_COLAB.py`
- Go to https://colab.research.google.com/
- Paste code and run all cells
- Download trained models (restaurant_models.zip)

### 2. Place Models in Project
Extract downloaded ZIP and place .pkl files in:
```
smart-restaurant-ai/trained_models/
├── recommender_knn_model.pkl
├── rating_prediction_model.pkl
├── category_preference_model.pkl
├── user_item_matrix.pkl
└── category_mapping.pkl
```

### 3. Setup & Run
```bash
# Install MongoDB
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Initialize database
python init_data.py

# Run application
python app.py
```

## 🔐 Login Credentials

**Admin**
- Email: admin@restaurant.com
- Password: admin123

**User**
- Email: john@example.com
- Password: password123

## 📁 Project Structure

```
smart-restaurant-ai/
├── trained_models/           ← Place .pkl files here
├── data/
│   └── restaurant_orders.csv
├── app.py                    ← Main Flask app with ML
├── MODEL_TRAINING_COLAB.py   ← Training script
├── requirements.txt
├── init_data.py
└── templates/                ← HTML files
```

## 🤖 AI Models Explained

1. **recommender_knn_model.pkl**
   - Type: K-Nearest Neighbors
   - Purpose: Personalized menu recommendations
   - Input: User-item interaction matrix

2. **rating_prediction_model.pkl**
   - Type: Random Forest Classifier
   - Purpose: Predict item quality (high/low rating)
   - Input: Price, quantity

3. **category_preference_model.pkl**
   - Type: Random Forest Classifier
   - Purpose: Predict preferred food category
   - Input: Price, quantity, rating

## 📊 Dataset

**File**: data/restaurant_orders.csv
- 500 sample orders
- 50 unique customers
- 14 menu items
- 4 food categories

## 🛠️ Technology Stack

- **Backend**: Flask (Python 3.8+)
- **Database**: MongoDB
- **Frontend**: HTML5, CSS3, JavaScript
- **ML/AI**: scikit-learn, pandas, numpy, joblib
- **Auth**: Flask-Login, Werkzeug

## 📖 Documentation

- See `SETUP_AND_ML_GUIDE.txt` for complete setup guide
- See `MODEL_TRAINING_COLAB.py` for ML training details
- Check code comments for implementation details

## ✅ MCA Guidelines Compliance

✓ Frontend: HTML, CSS, JavaScript
✓ Backend: Python (Flask)
✓ Database: MongoDB (NoSQL)
✓ AI Integration: Trained ML models
✓ Professional UI: Modern gradients & animations
✓ CRUD Operations: Full menu management
✓ Authentication: Secure login/register
✓ Admin Panel: Complete dashboard

---

**Project**: Smart Restaurant Management System Using AI
**Year**: 2025
**Technology**: Flask + MongoDB + ML/AI
