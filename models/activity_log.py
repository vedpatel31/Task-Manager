from datetime import datetime
from utils.helpers import get_india_time
from bson import ObjectId
from database.connection import DatabaseManager

class ActivityLog:
    def __init__(self, log_dict):
        self.id = str(log_dict['_id'])
        self.user_id = str(log_dict['user_id']) if log_dict.get('user_id') else None
        self.username = log_dict.get('username', 'System')
        self.action = log_dict.get('action')
        self.details = log_dict.get('details')
        self.created_at = log_dict.get('created_at', get_india_time())

    @classmethod
    def log(cls, action, details, user_id=None, username=None):
        db = DatabaseManager.get_db()
        if db is None:
            return None
            
        uid = ObjectId(user_id) if user_id else None
        
        log_dict = {
            "user_id": uid,
            "username": username or 'System',
            "action": action,
            "details": details,
            "created_at": get_india_time()
        }
        
        result = db.activity_logs.insert_one(log_dict)
        log_dict['_id'] = result.inserted_id
        return cls(log_dict)

    @classmethod
    def list_recent(cls, limit=10):
        db = DatabaseManager.get_db()
        if db is None:
            return []
            
        cursor = db.activity_logs.find().sort("created_at", -1).limit(limit)
        return [cls(l) for l in cursor]
