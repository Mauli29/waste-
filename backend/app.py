from flask import Flask, request, jsonify
from flask_cors import CORS
from firebase_helper import FirebaseHelper
import os

static_folder_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
app = Flask(__name__, static_url_path='', static_folder=static_folder_path)
CORS(app)

# Initialize Firebase Helper
firebase = FirebaseHelper("firebase_config.json")

# Middleware to verify Firebase Auth Token
def get_user_from_token():
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        # Demo fallback for local dev without Firebase auth token
        return {'uid': 'demo_user', 'name': 'Demo Farmer', 'email': 'demo@agrowaste.local'}

    token = auth_header.split(' ')[1]
    if token.startswith('demo-token-'):
        email = token.replace('demo-token-', '')
        username = email.split('@')[0] if '@' in email else email
        return {'uid': f'demo_{username}', 'name': username.capitalize(), 'email': email}

    user = firebase.verify_token(token)
    if user:
        return user

    # If token fails, fall back to demo user for local testing
    return {'uid': 'demo_user', 'name': 'Demo Farmer', 'email': 'demo@agrowaste.local'}

@app.route('/')
def home():
    return app.send_static_file('index.html')

@app.route('/<path:path>')
def serve_page(path):
    # Keep API endpoints working and serve frontend for others
    if path.startswith('api/'):
        return jsonify({"message": "Not found"}), 404
    if os.path.exists(os.path.join(app.static_folder, path)):
        return app.send_static_file(path)
    return app.send_static_file('index.html')

# Auth Routes
@app.route('/api/auth/verify', methods=['POST'])
def verify_auth():
    user = get_user_from_token()
    if user:
        return jsonify({"status": "success", "user": user})
    return jsonify({"status": "error", "message": "Unauthorized"}), 401

# Listing Routes
@app.route('/api/listings', methods=['GET'])
def get_listings():
    category = request.args.get('category')
    listings = firebase.get_listings(category)
    return jsonify(listings)

@app.route('/api/listings', methods=['POST'])
def create_listing():
    user = get_user_from_token()
    if not user:
        return jsonify({"message": "Unauthorized"}), 401
    
    data = request.json
    # Validation
    if not data.get('title') or not data.get('price'):
        return jsonify({"message": "Missing title or price"}), 400
        
    result = firebase.create_listing(user, data)
    return jsonify(result), 201

# Cart Routes
@app.route('/api/cart', methods=['GET'])
def get_cart():
    user = get_user_from_token()
    if not user:
        return jsonify({"message": "Unauthorized"}), 401
    cart = firebase.get_cart(user['uid'])
    return jsonify(cart)

@app.route('/api/cart', methods=['POST'])
def add_to_cart():
    user = get_user_from_token()
    if not user:
        return jsonify({"message": "Unauthorized"}), 401
    item_data = request.json
    firebase.add_to_cart(user['uid'], item_data)
    return jsonify({"message": "Item added to cart"})

# Order Routes
@app.route('/api/orders', methods=['POST'])
def place_order():
    user = get_user_from_token()
    if not user:
        return jsonify({"message": "Unauthorized"}), 401
    order_data = request.json
    result = firebase.place_order(user['uid'], order_data)
    return jsonify(result), 201

# Admin Routes
@app.route('/api/admin/users', methods=['GET'])
def get_users():
    user = get_user_from_token()
    # Check for admin role in token claims
    if not user or not user.get('admin'):
        return jsonify({"message": "Forbidden"}), 403
    users = firebase.get_all_users()
    return jsonify(users)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
