import firebase_admin
from firebase_admin import credentials, auth, firestore, storage
import uuid

class FirebaseHelper:
    def __init__(self, key_path="firebase_config.json"):
        try:
            if not firebase_admin._apps:
                cred = credentials.Certificate(key_path)
                firebase_admin.initialize_app(cred, {
                    'storageBucket': 'agrowaste-connect.appspot.com'
                })
            self.db = firestore.client()
            self.bucket = storage.bucket()
        except Exception as e:
            print(f"Error initializing Firebase: {e}")
            self.db = None
            self.bucket = None

    # Auth Operations
    def verify_token(self, id_token):
        try:
            decoded_token = auth.verify_id_token(id_token)
            return decoded_token
        except Exception as e:
            print(f"Token verification failed: {e}")
            return None

    # Listing Operations (CRUD)
    def create_listing(self, user_info, data):
        if not self.db:
            raise RuntimeError("Firebase DB is not initialized")
        data['farmer_id'] = user_info['uid']
        data['farmer_name'] = user_info.get('name', 'Anonymous')
        doc_ref = self.db.collection('listings').document()
        data['id'] = doc_ref.id
        doc_ref.set(data)
        return data

    def get_listings(self, category=None):
        query = self.db.collection('listings')
        if category:
            query = query.where('category', '==', category)
        docs = query.stream()
        return [doc.to_dict() for doc in docs]

    def update_listing(self, listing_id, data):
        self.db.collection('listings').document(listing_id).update(data)

    def delete_listing(self, listing_id):
        self.db.collection('listings').document(listing_id).delete()

    # Cart Operations
    def add_to_cart(self, user_id, item_data):
        cart_ref = self.db.collection('carts').document(user_id)
        cart = cart_ref.get()
        if cart.exists:
            items = cart.to_dict().get('items', [])
            items.append(item_data)
            cart_ref.update({'items': items})
        else:
            cart_ref.set({'items': [item_data]})

    def get_cart(self, user_id):
        cart = self.db.collection('carts').document(user_id).get()
        return cart.to_dict() if cart.exists else {'items': []}

    # Order Operations
    def place_order(self, user_id, order_data):
        order_data['buyer_id'] = user_id
        order_data['timestamp'] = firestore.SERVER_TIMESTAMP
        doc_ref = self.db.collection('orders').document()
        order_data['id'] = doc_ref.id
        doc_ref.set(order_data)
        # Clear cart
        self.db.collection('carts').document(user_id).delete()
        return order_data

    # Admin Operations
    def get_all_users(self):
        # This usually requires admin SDK to list users, or we store them in 'users' collection
        docs = self.db.collection('users').stream()
        return [doc.to_dict() for doc in docs]

    def manage_user(self, user_id, action):
        # Placeholder for banning/activating users
        pass
