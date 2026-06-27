import os
from dotenv import load_dotenv

# Load env variables from .env if present
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', '59cd19f6-300d-47d2-abfc-8ce99643c463-secret-key-taskpro')
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
    DB_NAME = os.environ.get('DB_NAME', 'smart_task_manager_pro')
    
    # Session Configuration (Flask-Session)
    SESSION_TYPE = 'filesystem'
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    
    # Pagination
    ITEMS_PER_PAGE = 10
