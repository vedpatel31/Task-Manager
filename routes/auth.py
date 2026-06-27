from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from models.user import User
from models.password_reset import PasswordResetRequest
from models.notification import Notification
from models.activity_log import ActivityLog

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('user.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = True if request.form.get('remember') else False

        user = User.find_by_username(username)
        if not user or not User.verify_password(password, user.password_hash):
            flash('Invalid username or password.', 'danger')
            return render_template('auth/login.html')

        if not user.is_active:
            flash('Your account has been deactivated. Please contact the administrator.', 'danger')
            return render_template('auth/login.html')

        login_user(user, remember=remember)
        ActivityLog.log('Login', f"User {user.username} logged in successfully.", user.id, user.username)

        # Force password change if marked
        if user.must_change_password:
            session['force_password_change'] = True
            return redirect(url_for('auth.change_password'))

        if user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('user.dashboard'))

    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not name or not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('auth/register.html')

        try:
            # Create user (role defaults to 'user', status defaults to 'active')
            user = User.create(name, username, email, password)
            
            # Create notifications
            Notification.create(
                message=f"New user registered: {name} ({username})",
                type="info",
                role="admin"
            )
            ActivityLog.log('Registration', f"New user {username} registered.", user.id, username)
            
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        except ValueError as e:
            flash(str(e), 'danger')
        except Exception as e:
            flash('An error occurred. Please try again.', 'danger')

    return render_template('auth/register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    username = current_user.username
    uid = current_user.id
    logout_user()
    session.clear()
    ActivityLog.log('Logout', f"User {username} logged out.", uid, username)
    flash('You have been logged out.', 'success')
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.find_by_email(email)
        
        if not user:
            # For security, we can display a generic success message or say user not found.
            # Let's say user not found or display message. Let's make it clear.
            flash('No account found with that email address.', 'danger')
            return render_template('auth/forgot_password.html')

        # Create Password Reset Request
        req = PasswordResetRequest.create(user.id, user.username)
        if req:
            # Notify Admin
            Notification.create(
                message=f"Password Reset Request from {user.name} ({user.username})",
                type="warning",
                role="admin"
            )
            ActivityLog.log('Password Reset Request', f"Password reset request created for user {user.username}.", user.id, user.username)
            flash('Password reset request submitted. Please wait for administrator approval.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('A request is already pending approval.', 'warning')
            return redirect(url_for('auth.login'))

    return render_template('auth/forgot_password.html')

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    # Only allow if password change is forced or user explicitly wants to change password
    # For explicit profile password change, they do it via profile, this route handles force change
    if not current_user.must_change_password and not session.get('force_password_change'):
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('user.dashboard'))

    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not new_password or not confirm_password:
            flash('Both password fields are required.', 'danger')
            return render_template('auth/change_password.html')

        if new_password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/change_password.html')

        if len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('auth/change_password.html')

        # Update password and disable force flag
        success = User.update(current_user.id, {
            "password": new_password,
            "must_change_password": False
        })

        if success:
            session.pop('force_password_change', None)
            ActivityLog.log('Password Changed', f"User {current_user.username} successfully changed their password on forced login.", current_user.id, current_user.username)
            flash('Password updated successfully. Welcome back!', 'success')
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('user.dashboard'))
        else:
            flash('Failed to update password. Please try again.', 'danger')

    return render_template('auth/change_password.html')
