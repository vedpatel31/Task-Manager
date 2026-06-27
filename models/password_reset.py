from datetime import datetime
from utils.helpers import get_india_time
from bson import ObjectId
from database.connection import DatabaseManager

class PasswordResetRequest:
    def __init__(self, request_dict):
        self.id = str(request_dict['_id'])
        self.user_id = str(request_dict['user_id'])
        self.username = request_dict.get('username')
        self.status = request_dict.get('status', 'Pending') # Pending, Approved, Rejected
        self.temporary_password = request_dict.get('temporary_password')
        self.created_at = request_dict.get('created_at', get_india_time())

    @classmethod
    def get(cls, request_id):
        db = DatabaseManager.get_db()
        if db is None:
            return None
        try:
            data = db.password_reset_requests.find_one({"_id": ObjectId(request_id)})
            return cls(data) if data else None
        except Exception:
            return None

    @classmethod
    def create(cls, user_id, username):
        db = DatabaseManager.get_db()
        if db is None:
            return None
            
        # Check if there is already a Pending request for this user
        existing = db.password_reset_requests.find_one({
            "user_id": ObjectId(user_id),
            "status": "Pending"
        })
        if existing:
            return cls(existing)
            
        request_dict = {
            "user_id": ObjectId(user_id),
            "username": username,
            "status": "Pending",
            "temporary_password": None,
            "created_at": get_india_time()
        }
        
        result = db.password_reset_requests.insert_one(request_dict)
        request_dict['_id'] = result.inserted_id
        return cls(request_dict)

    @classmethod
    def list_all(cls, status=None):
        db = DatabaseManager.get_db()
        if db is None:
            return []
            
        query = {}
        if status:
            query["status"] = status
            
        cursor = db.password_reset_requests.find(query).sort("created_at", -1)
        return [cls(r) for r in cursor]

    @classmethod
    def get_pending_count(cls):
        db = DatabaseManager.get_db()
        if db is None:
            return 0
        return db.password_reset_requests.count_documents({"status": "Pending"})

    @classmethod
    def approve(cls, request_id, temp_password):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        try:
            result = db.password_reset_requests.update_one(
                {"_id": ObjectId(request_id)},
                {
                    "$set": {
                        "status": "Approved",
                        "temporary_password": temp_password,
                        "approved_at": get_india_time()
                    }
                }
            )
            return result.modified_count > 0
        except Exception:
            return False
            
    @classmethod
    def reject(cls, request_id):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        try:
            result = db.password_reset_requests.update_one(
                {"_id": ObjectId(request_id)},
                {"$set": {"status": "Rejected"}}
            )
            return result.modified_count > 0
        except Exception:
            return False
