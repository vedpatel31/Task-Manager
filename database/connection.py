import sys
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from config import Config

class DatabaseManager:
    _client = None
    _db = None

    @classmethod
    def initialize(cls):
        if cls._client is None:
            try:
                cls._client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=5000)
                # Force a connection check to verify if server is available
                cls._client.admin.command('ping')
                cls._db = cls._client[Config.DB_NAME]
                print(f"Successfully connected to MongoDB at {Config.MONGO_URI}")
            except ConnectionFailure as e:
                print(f"MongoDB connection error: {e}", file=sys.stderr)
                # For development fallback, we don't crash the application start immediately,
                # but operations will fail. We'll handle errors gracefully in models.
                cls._client = None
                cls._db = None

    @classmethod
    def get_db(cls):
        if cls._db is None:
            cls.initialize()
        return cls._db

    @classmethod
    def get_client(cls):
        if cls._client is None:
            cls.initialize()
        return cls._client
