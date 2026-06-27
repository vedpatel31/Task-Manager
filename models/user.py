from datetime import datetime
from utils.helpers import get_india_time
from bson import ObjectId
import bcrypt
from flask_login import UserMixin
from database.connection import DatabaseManager

class User(UserMixin):
    def __init__(self, user_dict):
        self.id = str(user_dict['_id'])
        self.name = user_dict.get('name')
        self.username = user_dict.get('username')
        self.email = user_dict.get('email')
        self.password_hash = user_dict.get('password_hash')
        self.role = user_dict.get('role', 'user')
        self.status = user_dict.get('status', 'active')
        self.must_change_password = user_dict.get('must_change_password', False)
        self.created_at = user_dict.get('created_at', get_india_time())

    @property
    def is_active(self):
        return self.status == 'active'

    @staticmethod
    def hash_password(password):
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password, hashed):
        if not password or not hashed:
            return False
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except Exception:
            return False

    @classmethod
    def get(cls, user_id):
        if not user_id:
            return None
        db = DatabaseManager.get_db()
        if db is None:
            return None
        try:
            user_data = db.users.find_one({"_id": ObjectId(user_id)})
            return cls(user_data) if user_data else None
        except Exception:
            return None

    @classmethod
    def find_by_username(cls, username):
        db = DatabaseManager.get_db()
        if db is None:
            return None
        user_data = db.users.find_one({"username": username})
        return cls(user_data) if user_data else None

    @classmethod
    def find_by_email(cls, email):
        db = DatabaseManager.get_db()
        if db is None:
            return None
        user_data = db.users.find_one({"email": email})
        return cls(user_data) if user_data else None

    @classmethod
    def create(cls, name, username, email, password, role='user', status='active'):
        db = DatabaseManager.get_db()
        if db is None:
            raise Exception("Database not connected")
        
        # Check if username or email already exists
        if db.users.find_one({"username": username}):
            raise ValueError("Username already exists")
        if db.users.find_one({"email": email}):
            raise ValueError("Email already exists")

        user_dict = {
            "name": name,
            "username": username,
            "email": email,
            "password_hash": cls.hash_password(password),
            "role": role,
            "status": status,
            "must_change_password": False,
            "created_at": get_india_time()
        }
        
        result = db.users.insert_one(user_dict)
        user_dict['_id'] = result.inserted_id
        return cls(user_dict)

    @classmethod
    def update(cls, user_id, updates):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        
        # If password is in updates, hash it
        if 'password' in updates:
            updates['password_hash'] = cls.hash_password(updates.pop('password'))
            
        result = db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": updates}
        )
        return result.modified_count > 0

    @classmethod
    def delete(cls, user_id):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        
        # Delete user's tasks or unassign them? Let's unassign user's tasks
        # First, find username of user being deleted
        user = cls.get(user_id)
        if user:
            db.tasks.update_many(
                {"assigned_user": user.username},
                {"$set": {"assigned_user": None}}
            )
        
        result = db.users.delete_one({"_id": ObjectId(user_id)})
        return result.deleted_count > 0

    @classmethod
    def list_all(cls, search_query=None, role_filter=None, status_filter=None):
        db = DatabaseManager.get_db()
        if db is None:
            return []
        
        query = {}
        if search_query:
            query["$or"] = [
                {"name": {"$regex": search_query, "$options": "i"}},
                {"username": {"$regex": search_query, "$options": "i"}},
                {"email": {"$regex": search_query, "$options": "i"}}
            ]
        if role_filter:
            query["role"] = role_filter
        if status_filter:
            query["status"] = status_filter
            
        users_cursor = db.users.find(query).sort("created_at", -1)
        return [cls(u) for u in users_cursor]
