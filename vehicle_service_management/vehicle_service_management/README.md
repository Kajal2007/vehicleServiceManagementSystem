# Vehicle Service Management System

A beginner-friendly web project built with **HTML, CSS, Python (Flask) and MySQL**
(database connection using `mysql-connector-python`).

## Features
1. Admin login / logout
2. Admin dashboard (counts, income, recent bookings)
3. Customers: add, view, update, delete
4. Vehicles: add, view, update, delete
5. Book vehicle service
6. View service bookings (with status filter)
7. Update service status and charges
8. Search vehicle by number (shows service history)
9. Generate and print service bill (18% GST)

## Folder Structure
```
vehicle_service_management/
├── app.py              # Flask routes, validation, main logic
├── database.py         # MySQL connection + helper functions
├── schema.sql          # Database tables + sample data
├── requirements.txt    # Python packages
├── README.md
├── static/css/style.css
└── templates/
    ├── base.html           # Layout with sidebar (all pages extend this)
    ├── login.html
    ├── dashboard.html
    ├── customers.html / customer_form.html
    ├── vehicles.html  / vehicle_form.html
    ├── book_service.html / services.html / update_service.html
    ├── search.html
    ├── bill.html
    └── error.html
```

## Requirements
* Windows laptop with **Python 3.9 or newer** (tick "Add Python to PATH" while installing)
* **MySQL Server 8** (+ MySQL Workbench is optional)
* VS Code

## Setup Steps

### 1. Create the database
**Option A – MySQL Workbench:** open `schema.sql` → click the lightning (Execute) button.

**Option B – Command Prompt:**
```
cd path\to\vehicle_service_management
mysql -u root -p < schema.sql
```
(If `mysql` is not recognised, use the MySQL Command Line Client and run `source C:/path/to/schema.sql;`)

### 2. Set your MySQL password
Open `database.py` and change:
```python
"password": "your_mysql_password",
```
to your real MySQL root password.

### 3. Install packages (VS Code terminal)
```
cd path\to\vehicle_service_management
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
(If PowerShell blocks activation, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)

### 4. Run the project
```
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

### 5. Login
* Username: `admin`
* Password: `admin123`

## Database Design
| Table | Primary Key | Foreign Key |
|-------|-------------|-------------|
| admin | admin_id | – |
| customer | customer_id | – |
| vehicle | vehicle_id | customer_id → customer |
| service | service_id | vehicle_id → vehicle |

Relationship: one customer → many vehicles → many services.
Foreign keys use `ON DELETE CASCADE`, so deleting a customer also deletes their vehicles and services.

## Troubleshooting
| Problem | Fix |
|---------|-----|
| `Access denied for user 'root'` | Wrong password in `database.py` |
| `Unknown database 'vehicle_service_db'` | Run `schema.sql` (Step 1) |
| `Can't connect to MySQL server` | Start the MySQL service (Windows Services → MySQL80) |
| `No module named flask` | Activate venv and run `pip install -r requirements.txt` |

## Interview Notes (short answers)
* **Why Flask?** Lightweight Python web framework; routes are plain functions.
* **How does the DB connect?** `database.py` uses `mysql.connector.connect()`; helper functions `fetch_all`, `fetch_one`, `execute` run queries.
* **How is SQL injection avoided?** Parameterised queries (`%s` placeholders), never string concatenation.
* **How is the password stored?** As a SHA-256 hash (`SHA2()` in MySQL, `hashlib` in Python).
* **How is login protected?** `before_request` checks `session` on every page except login.
* **Why POST for delete?** Deleting changes data; POST prevents accidental deletes through links.
* **What is a JOIN used for?** To show customer name with vehicle, and vehicle/customer details with service.
* **Where is validation?** HTML attributes (browser side) + Python `validate_*` functions (server side).
