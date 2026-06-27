from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_login import login_required, current_user
from datetime import datetime
from models.user import User
from models.task import Task
from models.notification import Notification
from models.activity_log import ActivityLog

user_bp = Blueprint('user', __name__, url_prefix='/user')

def user_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'user':
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@user_bp.before_request
@login_required
@user_required
def before_request():
    pass

@user_bp.route('/dashboard')
def dashboard():
    search_query = request.args.get('search', '').strip()
    priority_filter = request.args.get('priority', '').strip()
    category_filter = request.args.get('category', '').strip()
    status_filter = request.args.get('status', '').strip()
    due_filter = request.args.get('due', '').strip()

    # User Metrics
    metrics = Task.get_metrics(assigned_user=current_user.username)
    
    # Calculate overdue / upcoming counts for metrics
    tasks_all = Task.list_tasks(assigned_user=current_user.username)
    now = datetime.utcnow()
    overdue_count = sum(1 for t in tasks_all if t.status != 'Completed' and t.deadline and t.deadline < now)
    metrics['overdue'] = overdue_count

    # User Tasks list
    assigned_tasks = Task.list_tasks(
        search_query=search_query,
        priority_filter=priority_filter,
        category_filter=category_filter,
        status_filter=status_filter,
        assigned_user=current_user.username,
        due_filter=due_filter
    )

    # Notifications list
    unread_notifs = Notification.list_by_user(current_user.id, limit=5, unread_only=True)
    unread_count = Notification.get_unread_count(current_user.id)

    return render_template(
        'user/dashboard.html',
        metrics=metrics,
        tasks=assigned_tasks,
        search=search_query,
        priority=priority_filter,
        category=category_filter,
        status=status_filter,
        due=due_filter,
        unread_notifs=unread_notifs,
        unread_count=unread_count,
        now=now
    )

@user_bp.route('/tasks/progress/<task_id>', methods=['POST'])
def update_progress(task_id):
    # Users can only update tasks assigned to them
    task = Task.get(task_id)
    if not task or task.assigned_user != current_user.username:
        flash("You are not authorized to edit this task.", "danger")
        return redirect(url_for('user.dashboard'))

    new_status = request.form.get('status')
    if new_status not in ['Pending', 'In Progress', 'Completed']:
        flash("Invalid status selection.", "danger")
        return redirect(url_for('user.dashboard'))

    old_status = task.status
    success = Task.update(task_id, {"status": new_status})
    if success:
        ActivityLog.log('Task Progress Updated', f"User {current_user.username} updated status of '{task.title}' from {old_status} to {new_status}.", current_user.id, current_user.username)
        
        # If marked completed, notify admin
        if new_status == 'Completed':
            Notification.create(
                message=f"Task Completed: '{task.title}' by {current_user.name} ({current_user.username})",
                type="success",
                role="admin"
            )
        else:
            Notification.create(
                message=f"Task Status Changed: '{task.title}' is now '{new_status}'",
                type="info",
                role="admin"
            )
            
        flash(f"Task status updated to {new_status}.", "success")
    else:
        flash("Failed to update status.", "danger")

    return redirect(url_for('user.dashboard'))

@user_bp.route('/notifications')
def notifications():
    notifs = Notification.list_by_user(current_user.id, limit=50)
    Notification.mark_all_read(current_user.id)
    return render_template('user/notifications.html', notifications=notifs)

@user_bp.route('/notifications/read-all', methods=['POST'])
def read_all_notifications():
    Notification.mark_all_read(current_user.id)
    return jsonify({"success": True})

@user_bp.route('/notifications/unread-count')
def unread_count_api():
    count = Notification.get_unread_count(current_user.id)
    return jsonify({"count": count})

@user_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        updates = {"name": name, "email": email}
        if password:
            if len(password) < 6:
                flash('Password must be at least 6 characters long.', 'danger')
                return render_template('user/profile.html')
            updates["password"] = password
            
        success = User.update(current_user.id, updates)
        if success:
            ActivityLog.log('Profile Updated', f"User {current_user.username} updated profile details.", current_user.id, current_user.username)
            flash("Profile updated successfully!", "success")
        else:
            flash("No changes made or update failed.", "warning")
            
        return redirect(url_for('user.profile'))
        
    return render_template('user/profile.html')
