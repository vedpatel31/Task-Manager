from datetime import datetime
from utils.helpers import get_india_time
from bson import ObjectId
from database.connection import DatabaseManager

class Notification:
    def __init__(self, notif_dict):
        self.id = str(notif_dict['_id'])
        self.type = notif_dict.get('type', 'info') # info, success, warning, danger
        self.message = notif_dict.get('message')
        # user_id can be a string (ObjectId) or None
        self.user_id = str(notif_dict['user_id']) if notif_dict.get('user_id') else None
        self.role = notif_dict.get('role') # admin or user
        self.is_read = notif_dict.get('is_read', False)
        self.created_at = notif_dict.get('created_at', get_india_time())

    @classmethod
    def get(cls, notif_id):
        db = DatabaseManager.get_db()
        if db is None:
            return None
        try:
            data = db.notifications.find_one({"_id": ObjectId(notif_id)})
            return cls(data) if data else None
        except Exception:
            return None

    @classmethod
    def create(cls, message, type='info', user_id=None, role=None):
        db = DatabaseManager.get_db()
        if db is None:
            return None
            
        target_uid = ObjectId(user_id) if user_id else None
        
        notif_dict = {
            "type": type,
            "message": message,
            "user_id": target_uid,
            "role": role,
            "is_read": False,
            "created_at": get_india_time()
        }
        
        result = db.notifications.insert_one(notif_dict)
        notif_dict['_id'] = result.inserted_id
        return cls(notif_dict)

    @classmethod
    def list_by_user(cls, user_id, role=None, limit=50, unread_only=False):
        db = DatabaseManager.get_db()
        if db is None:
            return []
            
        query = {}
        
        # Build query for notification list:
        # 1. Specifically assigned to this user
        # 2. Or assigned to the user's role (like 'admin' notification) and user_id is None
        user_clause = {"user_id": ObjectId(user_id)}
        role_clause = None
        
        if role:
            role_clause = {"role": role, "user_id": None}
            
        if role_clause:
            query["$or"] = [user_clause, role_clause]
        else:
            query["user_id"] = ObjectId(user_id)
            
        if unread_only:
            query["is_read"] = False
            
        cursor = db.notifications.find(query).sort("created_at", -1).limit(limit)
        return [cls(n) for n in cursor]

    @classmethod
    def get_unread_count(cls, user_id, role=None):
        db = DatabaseManager.get_db()
        if db is None:
            return 0
            
        query = {"is_read": False}
        user_clause = {"user_id": ObjectId(user_id)}
        
        if role:
            role_clause = {"role": role, "user_id": None}
            query["$or"] = [user_clause, role_clause]
        else:
            query["user_id"] = ObjectId(user_id)
            
        return db.notifications.count_documents(query)

    @classmethod
    def mark_all_read(cls, user_id, role=None):
        db = DatabaseManager.get_db()
        if db is None:
            return False
            
        query = {"is_read": False}
        user_clause = {"user_id": ObjectId(user_id)}
        
        if role:
            role_clause = {"role": role, "user_id": None}
            query["$or"] = [user_clause, role_clause]
        else:
            query["user_id"] = ObjectId(user_id)
            
        result = db.notifications.update_many(query, {"$set": {"is_read": True}})
        return result.modified_count > 0

    @classmethod
    def mark_as_read(cls, notif_id):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        try:
            result = db.notifications.update_one(
                {"_id": ObjectId(notif_id)},
                {"$set": {"is_read": True}}
            )
            return result.modified_count > 0
        except Exception:
            return False
            
    @classmethod
    def delete_old(cls, days=30):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        # Clean up older notifications
        import datetime as dt
        cutoff = get_india_time() - dt.timedelta(days=days)
        result = db.notifications.delete_many({"created_at": {"$lt": cutoff}})
        return result.deleted_count > 0
