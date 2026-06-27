````markdown
# 📋 Task Manager System

A full-featured **Task Management Web Application** built using **Flask, MongoDB, and Bootstrap**. The system allows administrators and users to efficiently manage tasks, notifications, profiles, and password reset requests.

---

## 🚀 Features

### 👨‍💼 Admin Features
- Admin Dashboard
- Manage Users
- View User Activities
- Manage Notifications
- Approve Password Reset Requests
- Profile Management
- System Statistics

### 👤 User Features
- User Authentication
- Dashboard Overview
- Create Tasks
- Update Tasks
- Delete Tasks
- Task Status Tracking
- Notification System
- Profile Management
- Password Reset Requests

---

## 🛠️ Tech Stack

| Technology | Usage |
|------------|-------|
| Flask | Backend Framework |
| MongoDB | Database |
| Flask-Login | Authentication |
| Flask-Session | Session Management |
| Bcrypt | Password Hashing |
| OpenPyXL | Excel Export |
| ReportLab | PDF Generation |
| HTML5 | Frontend |
| CSS3 | Styling |
| JavaScript | Client-side Functionality |

---

## 📂 Project Structure

```bash
task-manager/
│
├── app.py
├── config.py
├── requirements.txt
│
├── database/
│   └── connection.py
│
├── models/
│   ├── user.py
│   ├── task.py
│   ├── notification.py
│   ├── activity_log.py
│   └── password_reset.py
│
├── routes/
│   ├── auth.py
│   ├── admin.py
│   └── user.py
│
├── static/
│   ├── css/
│   └── js/
│
├── templates/
│   ├── admin/
│   ├── auth/
│   └── user/
│
└── flask_session/
````

---

## ⚙️ Installation

### 1. Clone Repository

```bash
git clone https://github.com/vedpatel31/task-manager.git

cd task-manager
```

### 2. Create Virtual Environment

```bash
python -m venv venv
```

Activate Environment

Windows

```bash
venv\Scripts\activate
```

Linux / Mac

```bash
source venv/bin/activate
```

---

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Configure MongoDB

Make sure MongoDB is running locally.

Example connection string

```python
mongodb://localhost:27017/
```

Update configuration inside

```python
config.py
```

---

### 5. Run Application

```bash
python app.py
```

Application will start at

```bash
http://127.0.0.1:5000
```

---

## 🔐 Default Admin Credentials

The application automatically creates an administrator account.

```text
Username : admin

Password : AdminPassword123!

Email    : admin@taskpro.com
```

⚠️ Change the default password immediately after the first login.

---

## 📦 Dependencies

```txt
Flask==3.0.3
pymongo==4.7.2
bcrypt==4.1.3
Flask-Login==0.6.3
Flask-Session==0.8.0
openpyxl==3.1.3
reportlab==4.2.0
python-dotenv==1.0.1
```

---

## 📈 Future Improvements

* Email Notifications
* Dark Mode
* Drag and Drop Tasks
* Task Attachments
* Calendar Integration
* REST API Support
* Docker Deployment

---

## 📜 License

This project is developed for educational and portfolio purposes.

---

## 👨‍💻 Author

**Ved Patel**

Flask Developer | Python Developer | Full Stack Developer

```
```
