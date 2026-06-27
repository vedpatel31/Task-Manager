from datetime import datetime
from utils.helpers import get_india_time
from bson import ObjectId
from database.connection import DatabaseManager

class Task:
    def __init__(self, task_dict):
        self.id = str(task_dict['_id'])
        self.title = task_dict.get('title')
        self.description = task_dict.get('description')
        self.priority = task_dict.get('priority', 'Medium')  # High, Medium, Low
        self.category = task_dict.get('category', 'Work')    # Study, Work, Personal, Shopping
        self.deadline = task_dict.get('deadline')            # Datetime
        self.status = task_dict.get('status', 'Pending')      # Pending, In Progress, Completed
        self.assigned_user = task_dict.get('assigned_user')  # Username of the assigned user
        self.created_at = task_dict.get('created_at', get_india_time())
        self.updated_at = task_dict.get('updated_at', get_india_time())

    @classmethod
    def get(cls, task_id):
        db = DatabaseManager.get_db()
        if db is None:
            return None
        try:
            task_data = db.tasks.find_one({"_id": ObjectId(task_id)})
            return cls(task_data) if task_data else None
        except Exception:
            return None

    @classmethod
    def create(cls, title, description, priority, category, deadline, assigned_user):
        db = DatabaseManager.get_db()
        if db is None:
            raise Exception("Database not connected")
        
        # Convert deadline to datetime if it's a string
        if isinstance(deadline, str):
            try:
                deadline = datetime.fromisoformat(deadline)
            except ValueError:
                try:
                    deadline = datetime.strptime(deadline, "%Y-%m-%d")
                except ValueError:
                    deadline = get_india_time()

        task_dict = {
            "title": title,
            "description": description,
            "priority": priority,
            "category": category,
            "deadline": deadline,
            "status": "Pending",
            "assigned_user": assigned_user,
            "created_at": get_india_time(),
            "updated_at": get_india_time()
        }
        
        result = db.tasks.insert_one(task_dict)
        task_dict['_id'] = result.inserted_id
        return cls(task_dict)

    @classmethod
    def update(cls, task_id, updates):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        
        # Convert deadline to datetime if it's a string in updates
        if 'deadline' in updates and isinstance(updates['deadline'], str):
            try:
                updates['deadline'] = datetime.fromisoformat(updates['deadline'])
            except ValueError:
                try:
                    updates['deadline'] = datetime.strptime(updates['deadline'], "%Y-%m-%d")
                except ValueError:
                    pass
                    
        updates['updated_at'] = get_india_time()
        
        result = db.tasks.update_one(
            {"_id": ObjectId(task_id)},
            {"$set": updates}
        )
        return result.modified_count > 0

    @classmethod
    def delete(cls, task_id):
        db = DatabaseManager.get_db()
        if db is None:
            return False
        result = db.tasks.delete_one({"_id": ObjectId(task_id)})
        return result.deleted_count > 0

    @classmethod
    def list_tasks(cls, search_query=None, priority_filter=None, category_filter=None, status_filter=None, assigned_user=None, due_filter=None):
        db = DatabaseManager.get_db()
        if db is None:
            return []

        query = {}
        
        # Text search (by title or description)
        if search_query:
            query["$or"] = [
                {"title": {"$regex": search_query, "$options": "i"}},
                {"description": {"$regex": search_query, "$options": "i"}}
            ]
            
        if priority_filter:
            query["priority"] = priority_filter
            
        if category_filter:
            query["category"] = category_filter
            
        if status_filter:
            query["status"] = status_filter
            
        if assigned_user:
            query["assigned_user"] = assigned_user

        # Date/Due filter
        if due_filter:
            now = get_india_time()
            today_start = datetime(now.year, now.month, now.day)
            today_end = datetime(now.year, now.month, now.day, 23, 59, 59)
            
            if due_filter == 'due_today':
                query["deadline"] = {"$gte": today_start, "$lte": today_end}
            elif due_filter == 'overdue':
                query["deadline"] = {"$lt": now}
                # Overdue usually means deadline is past AND it is not completed
                query["status"] = {"$ne": "Completed"}
            elif due_filter == 'upcoming':
                query["deadline"] = {"$gt": now}
                
        tasks_cursor = db.tasks.find(query).sort("deadline", 1)
        return [cls(t) for t in tasks_cursor]

    @classmethod
    def get_metrics(cls, assigned_user=None):
        db = DatabaseManager.get_db()
        if db is None:
            return {
                "total": 0,
                "completed": 0,
                "pending": 0,
                "high_priority": 0,
                "completion_rate": 0
            }
            
        query = {}
        if assigned_user:
            query["assigned_user"] = assigned_user
            
        total = db.tasks.count_documents(query)
        
        # Completed
        completed_query = query.copy()
        completed_query["status"] = "Completed"
        completed = db.tasks.count_documents(completed_query)
        
        # Pending (anything that is not completed, i.e., Pending or In Progress)
        pending_query = query.copy()
        pending_query["status"] = {"$in": ["Pending", "In Progress"]}
        pending = db.tasks.count_documents(pending_query)
        
        # High Priority
        high_query = query.copy()
        high_query["priority"] = "High"
        high_priority = db.tasks.count_documents(high_query)
        
        completion_rate = round((completed / total) * 100, 1) if total > 0 else 0
        
        return {
            "total": total,
            "completed": completed,
            "pending": pending,
            "high_priority": high_priority,
            "completion_rate": completion_rate
        }

    @classmethod
    def get_statistics_data(cls):
        """
        Get aggregated task statistics data for Chart.js dashboard
        """
        db = DatabaseManager.get_db()
        if db is None:
            return {}
            
        # Priority distribution
        priority_pipeline = [
            {"$group": {"_id": "$priority", "count": {"$sum": 1}}}
        ]
        priority_res = list(db.tasks.aggregate(priority_pipeline))
        priorities = {r["_id"]: r["count"] for r in priority_res}
        for p in ["High", "Medium", "Low"]:
            priorities.setdefault(p, 0)
            
        # Category distribution
        category_pipeline = [
            {"$group": {"_id": "$category", "count": {"$sum": 1}}}
        ]
        category_res = list(db.tasks.aggregate(category_pipeline))
        categories = {r["_id"]: r["count"] for r in category_res}
        for c in ["Study", "Work", "Personal", "Shopping"]:
            categories.setdefault(c, 0)
            
        # Task Completion Rate (Completed vs Pending)
        status_pipeline = [
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        status_res = list(db.tasks.aggregate(status_pipeline))
        statuses = {r["_id"]: r["count"] for r in status_res}
        statuses.setdefault("Completed", 0)
        statuses.setdefault("Pending", 0)
        statuses.setdefault("In Progress", 0)
        
        # Monthly tasks (created over the last few months)
        # Using a simple aggregation on created_at (month names)
        # Since MongoDB handles date grouping easily:
        monthly_pipeline = [
            {
                "$project": {
                    "month": {"$month": "$created_at"},
                    "year": {"$year": "$created_at"}
                }
            },
            {
                "$group": {
                    "_id": {"month": "$month", "year": "$year"},
                    "count": {"$sum": 1}
                }
            },
            {
                "$sort": {"_id.year": 1, "_id.month": 1}
            }
        ]
        monthly_res = list(db.tasks.aggregate(monthly_pipeline))
        
        months_map = {
            1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
            7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"
        }
        
        monthly_data = []
        monthly_labels = []
        for r in monthly_res:
            m_num = r["_id"]["month"]
            m_name = f"{months_map.get(m_num, str(m_num))} {r['_id']['year']}"
            monthly_labels.append(m_name)
            monthly_data.append(r["count"])
            
        # If no monthly tasks found, return current month as 0
        if not monthly_data:
            curr_time = get_india_time()
            curr_month = curr_time.month
            curr_year = curr_time.year
            monthly_labels = [f"{months_map.get(curr_month)} {curr_year}"]
            monthly_data = [0]
            
        return {
            "priorities": priorities,
            "categories": categories,
            "statuses": statuses,
            "monthly": {
                "labels": monthly_labels,
                "data": monthly_data
            }
        }
