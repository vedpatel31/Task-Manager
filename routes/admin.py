from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, send_file, abort
from flask_login import login_required, current_user
from datetime import datetime
from functools import wraps
from models.user import User
from models.task import Task
from models.notification import Notification
from models.password_reset import PasswordResetRequest
from models.activity_log import ActivityLog
from utils.helpers import generate_temp_password, export_tasks_excel, export_tasks_pdf

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.before_request
@login_required
@admin_required
def before_request():
    # Enforce that admin must change password if forced (checked in auth.py anyway)
    pass

@admin_bp.route('/dashboard')
def dashboard():
    # Metrics
    metrics = Task.get_metrics()
    user_count = len(User.list_all())
    metrics['total_users'] = user_count
    
    # Recent Activities
    recent_logs = ActivityLog.list_recent(8)
    
    # Password Reset Requests
    reset_requests = PasswordResetRequest.list_all(status='Pending')
    
    # Unread admin notification count
    unread_notif_count = Notification.get_unread_count(current_user.id, role='admin')
    
    # Recent unread notifications
    recent_notifs = Notification.list_by_user(current_user.id, role='admin', limit=5, unread_only=True)

    return render_template(
        'admin/dashboard.html',
        metrics=metrics,
        recent_logs=recent_logs,
        reset_requests=reset_requests,
        unread_notif_count=unread_notif_count,
        recent_notifs=recent_notifs
    )

@admin_bp.route('/users', methods=['GET', 'POST'])
def users():
    search_query = request.args.get('search', '').strip()
    role_filter = request.args.get('role', '').strip()
    status_filter = request.args.get('status', '').strip()

    if request.method == 'POST':
        # Add new user
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        status = request.form.get('status', 'active')

        if not name or not username or not email or not password:
            flash('All fields are required.', 'danger')
        else:
            try:
                new_user = User.create(name, username, email, password, role, status)
                ActivityLog.log('User Created', f"Admin created user {username} ({role}).", current_user.id, current_user.username)
                flash(f"User {username} created successfully!", "success")
            except ValueError as e:
                flash(str(e), "danger")
            except Exception:
                flash("An error occurred while creating user.", "danger")
        return redirect(url_for('admin.users'))

    users_list = User.list_all(search_query, role_filter, status_filter)
    return render_template('admin/users.html', users=users_list, search=search_query, role=role_filter, status=status_filter)

@admin_bp.route('/users/update/<user_id>', methods=['POST'])
def update_user(user_id):
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    role = request.form.get('role', 'user')
    status = request.form.get('status', 'active')
    password = request.form.get('password', '').strip()

    updates = {
        "name": name,
        "email": email,
        "role": role,
        "status": status
    }
    
    if password:
        updates["password"] = password

    # Ensure we don't deactivate or demote ourselves
    if str(current_user.id) == user_id:
        updates["role"] = "admin"
        updates["status"] = "active"

    success = User.update(user_id, updates)
    if success:
        target_user = User.get(user_id)
        ActivityLog.log('User Updated', f"Admin updated user {target_user.username}.", current_user.id, current_user.username)
        flash("User updated successfully!", "success")
    else:
        flash("Failed to update user or no changes made.", "warning")
        
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/delete/<user_id>', methods=['POST'])
def delete_user(user_id):
    if str(current_user.id) == user_id:
        flash("You cannot delete your own admin account!", "danger")
        return redirect(url_for('admin.users'))

    target_user = User.get(user_id)
    if target_user:
        username = target_user.username
        success = User.delete(user_id)
        if success:
            ActivityLog.log('User Deleted', f"Admin deleted user {username}.", current_user.id, current_user.username)
            flash(f"User {username} deleted successfully.", "success")
        else:
            flash("Failed to delete user.", "danger")
    else:
        flash("User not found.", "danger")
        
    return redirect(url_for('admin.users'))

@admin_bp.route('/tasks', methods=['GET', 'POST'])
def tasks():
    search_query = request.args.get('search', '').strip()
    priority_filter = request.args.get('priority', '').strip()
    category_filter = request.args.get('category', '').strip()
    status_filter = request.args.get('status', '').strip()
    assigned_filter = request.args.get('assigned', '').strip()
    due_filter = request.args.get('due', '').strip()

    if request.method == 'POST':
        # Create Task
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'Medium')
        category = request.form.get('category', 'Work')
        deadline = request.form.get('deadline')
        assigned_user = request.form.get('assigned_user')

        if not title or not deadline:
            flash("Task Title and Deadline are required.", "danger")
        else:
            try:
                task = Task.create(title, description, priority, category, deadline, assigned_user)
                ActivityLog.log('Task Created', f"Admin created task: '{title}' assigned to {assigned_user or 'Unassigned'}.", current_user.id, current_user.username)
                
                # Notify User
                if assigned_user:
                    target_u = User.find_by_username(assigned_user)
                    if target_u:
                        Notification.create(
                            message=f"New Task Assigned: '{title}' (Deadline: {deadline})",
                            type="info",
                            user_id=target_u.id
                        )
                flash(f"Task '{title}' created successfully!", "success")
            except Exception as e:
                flash(f"Error creating task: {str(e)}", "danger")
        return redirect(url_for('admin.tasks'))

    # Load active users list to populate dropdown
    active_users = [u for u in User.list_all() if u.status == 'active' and u.role == 'user']
    tasks_list = Task.list_tasks(
        search_query=search_query,
        priority_filter=priority_filter,
        category_filter=category_filter,
        status_filter=status_filter,
        assigned_user=assigned_filter if assigned_filter else None,
        due_filter=due_filter
    )
    
    return render_template(
        'admin/tasks.html',
        tasks=tasks_list,
        users=active_users,
        search=search_query,
        priority=priority_filter,
        category=category_filter,
        status=status_filter,
        assigned=assigned_filter,
        due=due_filter
    )

@admin_bp.route('/tasks/update/<task_id>', methods=['POST'])
def update_task(task_id):
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    priority = request.form.get('priority', 'Medium')
    category = request.form.get('category', 'Work')
    deadline = request.form.get('deadline')
    assigned_user = request.form.get('assigned_user')
    status = request.form.get('status', 'Pending')

    updates = {
        "title": title,
        "description": description,
        "priority": priority,
        "category": category,
        "deadline": deadline,
        "assigned_user": assigned_user,
        "status": status
    }

    # Find existing task to check for changes
    existing_task = Task.get(task_id)
    if not existing_task:
        flash("Task not found.", "danger")
        return redirect(url_for('admin.tasks'))

    success = Task.update(task_id, updates)
    if success:
        ActivityLog.log('Task Updated', f"Admin updated task: '{title}'.", current_user.id, current_user.username)
        
        # Notify user if assignment changed or updated
        if assigned_user:
            target_u = User.find_by_username(assigned_user)
            if target_u:
                Notification.create(
                    message=f"Task Updated: '{title}' (Priority: {priority}, Status: {status})",
                    type="info",
                    user_id=target_u.id
                )
        flash("Task updated successfully!", "success")
    else:
        flash("Failed to update task or no changes made.", "warning")
        
    return redirect(url_for('admin.tasks'))

@admin_bp.route('/tasks/delete/<task_id>', methods=['POST'])
def delete_task(task_id):
    existing = Task.get(task_id)
    if existing:
        title = existing.title
        assigned = existing.assigned_user
        success = Task.delete(task_id)
        if success:
            ActivityLog.log('Task Deleted', f"Admin deleted task '{title}'.", current_user.id, current_user.username)
            if assigned:
                target_u = User.find_by_username(assigned)
                if target_u:
                    Notification.create(
                        message=f"Task Deleted by Admin: '{title}'",
                        type="danger",
                        user_id=target_u.id
                    )
            flash(f"Task '{title}' deleted successfully.", "success")
        else:
            flash("Failed to delete task.", "danger")
    else:
        flash("Task not found.", "danger")
        
    return redirect(url_for('admin.tasks'))

@admin_bp.route('/statistics')
def statistics():
    metrics = Task.get_metrics()
    return render_template('admin/statistics.html', metrics=metrics)

@admin_bp.route('/statistics/data')
def statistics_data():
    data = Task.get_statistics_data()
    return jsonify(data)

@admin_bp.route('/notifications')
def notifications():
    notifs = Notification.list_by_user(current_user.id, role='admin', limit=50)
    # Mark read
    Notification.mark_all_read(current_user.id, role='admin')
    return render_template('admin/notifications.html', notifications=notifs)

@admin_bp.route('/notifications/read-all', methods=['POST'])
def read_all_notifications():
    Notification.mark_all_read(current_user.id, role='admin')
    return jsonify({"success": True})

@admin_bp.route('/notifications/unread-count')
def unread_count():
    count = Notification.get_unread_count(current_user.id, role='admin')
    return jsonify({"count": count})

@admin_bp.route('/password-resets')
def password_resets():
    reqs = PasswordResetRequest.list_all()
    return render_template('admin/password_resets.html', requests=reqs)

@admin_bp.route('/password-resets/approve/<req_id>', methods=['POST'])
def approve_password_reset(req_id):
    req = PasswordResetRequest.get(req_id)
    if not req:
        flash("Reset request not found.", "danger")
        return redirect(url_for('admin.dashboard'))
        
    temp_pass = generate_temp_password()
    
    # 1. Update user password and set must change flag
    user_success = User.update(req.user_id, {
        "password": temp_pass,
        "must_change_password": True
    })
    
    if user_success:
        # 2. Approve reset request and record the temporary password
        PasswordResetRequest.approve(req_id, temp_pass)
        
        # 3. Create notifications
        Notification.create(
            message=f"Password reset request approved for user: {req.username}",
            type="success",
            role="admin"
        )
        
        # In-app notification for the user
        Notification.create(
            message="Your password reset request was approved. Please use the temporary password provided by your admin.",
            type="warning",
            user_id=req.user_id
        )
        
        ActivityLog.log('Password Reset Approved', f"Admin approved password reset for user {req.username}. Generated temp password.", current_user.id, current_user.username)
        flash(f"Request approved! Temporary password is: {temp_pass} (Copy this and send to user)", "success")
    else:
        flash("Failed to update user password.", "danger")
        
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/password-resets/reject/<req_id>', methods=['POST'])
def reject_password_reset(req_id):
    req = PasswordResetRequest.get(req_id)
    if not req:
        flash("Reset request not found.", "danger")
        return redirect(url_for('admin.dashboard'))
        
    success = PasswordResetRequest.reject(req_id)
    if success:
        Notification.create(
            message=f"Password reset request rejected for user: {req.username}",
            type="danger",
            role="admin"
        )
        ActivityLog.log('Password Reset Rejected', f"Admin rejected password reset for user {req.username}.", current_user.id, current_user.username)
        flash("Request rejected successfully.", "info")
    else:
        flash("Failed to reject request.", "danger")
        
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/export/excel')
def export_excel():
    tasks = Task.list_tasks()
    output = export_tasks_excel(tasks)
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"Smart_Tasks_{datetime.utcnow().strftime('%Y%m%d')}.xlsx"
    )

@admin_bp.route('/export/pdf')
def export_pdf():
    tasks = Task.list_tasks()
    output = export_tasks_pdf(tasks)
    return send_file(
        output,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"Smart_Tasks_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
    )

@admin_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        updates = {"name": name, "email": email}
        if password:
            if len(password) < 6:
                flash('Password must be at least 6 characters long.', 'danger')
                return render_template('admin/profile.html')
            updates["password"] = password
            
        success = User.update(current_user.id, updates)
        if success:
            ActivityLog.log('Profile Updated', "Admin updated profile details.", current_user.id, current_user.username)
            flash("Profile updated successfully!", "success")
        else:
            flash("No changes made or update failed.", "warning")
            
        return redirect(url_for('admin.profile'))
        
    return render_template('admin/profile.html')
