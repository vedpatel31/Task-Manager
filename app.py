import os
from flask import Flask, redirect, url_for
from flask_login import LoginManager, current_user
from flask_session import Session
from config import Config
from database.connection import DatabaseManager
from models.user import User

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize Database Connection
    DatabaseManager.initialize()

    # Initialize Flask-Session
    Session(app)

    # Initialize Flask-Login Manager
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.get(user_id)

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.user import user_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)

    # Root route redirection
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('user.dashboard'))
        return redirect(url_for('auth.login'))

    # Global context processor to make datetime available in templates
    @app.context_processor
    def inject_datetime():
        import datetime
        return dict(datetime=datetime)

    # Seed Admin User if not exists
    seed_admin_user()

    return app

def seed_admin_user():
    db = DatabaseManager.get_db()
    if db is None:
        print("Cannot seed admin: Database connection is not active.")
        return

    # Check if admin user exists
    admin_exists = db.users.find_one({"role": "admin"})
    if not admin_exists:
        try:
            admin_user = User.create(
                name="System Administrator",
                username="admin",
                email="admin@taskpro.com",
                password="AdminPassword123!",
                role="admin",
                status="active"
            )
            print("==========================================================")
            print("Seeded default admin user:")
            print("  Username: admin")
            print("  Password: AdminPassword123!")
            print("  Email:    admin@taskpro.com")
            print("  Role:     admin")
            print("  (Please change this password after your first login!)")
            print("==========================================================")
        except Exception as e:
            print(f"Error seeding admin user: {e}")
    else:
        print("Admin user already exists in database. Skipping seed.")

if __name__ == '__main__':
    app = create_app()
    # Run the application on all interfaces, port 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
