# app.py - main Flask application for the Vehicle Service Management System
import hashlib
import re
from datetime import date

from flask import Flask, render_template, request, redirect, url_for, session, flash
from mysql.connector import Error

from database import fetch_all, fetch_one, execute

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

SERVICE_TYPES = ["General Service", "Oil Change", "Brake Repair", "Tyre Replacement",
                 "Battery Replacement", "Engine Repair", "AC Service", "Wheel Alignment"]
VEHICLE_TYPES = ["Car", "Bike", "Scooter", "Truck", "Bus", "Other"]
STATUSES = ["Pending", "In Progress", "Completed"]
GST_RATE = 0.18


# ---------------------------------------------------------------- helpers
@app.before_request
def check_login():
    """Every page except login and static files needs an admin session."""
    if request.endpoint in ("login", "static"):
        return None
    if "admin" not in session:
        return redirect(url_for("login"))
    return None


@app.errorhandler(Error)
def database_error(error):
    """Show a friendly page if MySQL is down or a query fails."""
    return render_template("error.html", title="Database Error", message=str(error)), 500


def get_form(*fields):
    """Read the given fields from the submitted form and strip spaces."""
    data = {}
    for field in fields:
        data[field] = request.form.get(field, "").strip()
    return data


def show_errors(errors):
    for message in errors:
        flash(message, "error")


def validate_customer(data):
    errors = []
    if len(data["name"]) < 2:
        errors.append("Name must have at least 2 characters.")
    if not re.fullmatch(r"[0-9]{10}", data["phone"]):
        errors.append("Phone number must be exactly 10 digits.")
    if data["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]):
        errors.append("Email address is not valid.")
    if len(data["address"]) < 3:
        errors.append("Address is required.")
    return errors


def validate_vehicle(data, vehicle_id=0):
    """Checks vehicle form data. vehicle_id is used while editing."""
    errors = []
    data["vehicle_number"] = re.sub(r"[\s-]", "", data["vehicle_number"]).upper()
    if not data["customer_id"].isdigit() or not fetch_one(
            "SELECT customer_id FROM customer WHERE customer_id = %s", (data["customer_id"],)):
        errors.append("Please select a valid customer.")
    if not re.fullmatch(r"[A-Z0-9]{6,12}", data["vehicle_number"]):
        errors.append("Vehicle number must be 6-12 letters/digits (example: OD02AB1234).")
    elif fetch_one("SELECT vehicle_id FROM vehicle WHERE vehicle_number = %s AND vehicle_id != %s",
                   (data["vehicle_number"], vehicle_id)):
        errors.append("This vehicle number is already registered.")
    if not data["brand"] or not data["model"]:
        errors.append("Brand and model are required.")
    if data["vehicle_type"] not in VEHICLE_TYPES:
        errors.append("Please select a vehicle type.")
    if not data["year"].isdigit() or not 1980 <= int(data["year"]) <= date.today().year + 1:
        errors.append("Enter a valid manufacturing year (1980 onwards).")
    return errors


def to_money(text):
    """Convert text to a non-negative number. Returns None if invalid."""
    try:
        value = float(text)
    except ValueError:
        return None
    if value < 0:
        return None
    return round(value, 2)


# ---------------------------------------------------------------- login
@app.route("/")
def home():
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Please enter username and password.", "error")
        else:
            hashed = hashlib.sha256(password.encode()).hexdigest()
            admin = fetch_one("SELECT * FROM admin WHERE username = %s AND password = %s",
                              (username, hashed))
            if admin:
                session["admin"] = admin["full_name"]
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# ---------------------------------------------------------------- dashboard
@app.route("/dashboard")
def dashboard():
    stats = {
        "customers": fetch_one("SELECT COUNT(*) AS total FROM customer")["total"],
        "vehicles": fetch_one("SELECT COUNT(*) AS total FROM vehicle")["total"],
        "services": fetch_one("SELECT COUNT(*) AS total FROM service")["total"],
        "Pending": 0, "In Progress": 0, "Completed": 0,
    }
    for row in fetch_all("SELECT status, COUNT(*) AS total FROM service GROUP BY status"):
        stats[row["status"]] = row["total"]
    revenue = fetch_one("SELECT COALESCE(SUM(labour_charge + parts_charge), 0) AS total "
                        "FROM service WHERE status = 'Completed'")["total"]
    recent = fetch_all("SELECT s.service_id, v.vehicle_number, c.name, s.service_type, "
                       "s.service_date, s.status FROM service s "
                       "JOIN vehicle v ON s.vehicle_id = v.vehicle_id "
                       "JOIN customer c ON v.customer_id = c.customer_id "
                       "ORDER BY s.service_id DESC LIMIT 5")
    return render_template("dashboard.html", title="Dashboard", stats=stats,
                           revenue=float(revenue), recent=recent)


# ---------------------------------------------------------------- customers
@app.route("/customers")
def customers():
    rows = fetch_all("SELECT * FROM customer ORDER BY customer_id")
    return render_template("customers.html", title="Customers", customers=rows)


@app.route("/customers/add", methods=["GET", "POST"])
def add_customer():
    data = {}
    if request.method == "POST":
        data = get_form("name", "phone", "email", "address")
        errors = validate_customer(data)
        if errors:
            show_errors(errors)
        else:
            execute("INSERT INTO customer (name, phone, email, address) VALUES (%s, %s, %s, %s)",
                    (data["name"], data["phone"], data["email"] or None, data["address"]))
            flash("Customer added successfully.", "success")
            return redirect(url_for("customers"))
    return render_template("customer_form.html", title="Add Customer", data=data)


@app.route("/customers/edit/<int:customer_id>", methods=["GET", "POST"])
def edit_customer(customer_id):
    customer = fetch_one("SELECT * FROM customer WHERE customer_id = %s", (customer_id,))
    if not customer:
        flash("Customer not found.", "error")
        return redirect(url_for("customers"))
    data = customer
    if request.method == "POST":
        data = get_form("name", "phone", "email", "address")
        errors = validate_customer(data)
        if errors:
            show_errors(errors)
        else:
            execute("UPDATE customer SET name=%s, phone=%s, email=%s, address=%s "
                    "WHERE customer_id=%s",
                    (data["name"], data["phone"], data["email"] or None, data["address"], customer_id))
            flash("Customer updated successfully.", "success")
            return redirect(url_for("customers"))
    return render_template("customer_form.html", title="Update Customer", data=data)


@app.route("/customers/delete/<int:customer_id>", methods=["POST"])
def delete_customer(customer_id):
    execute("DELETE FROM customer WHERE customer_id = %s", (customer_id,))
    flash("Customer deleted (their vehicles and services were removed too).", "success")
    return redirect(url_for("customers"))


# ---------------------------------------------------------------- vehicles
VEHICLE_FIELDS = ("customer_id", "vehicle_number", "brand", "model", "vehicle_type", "year")


@app.route("/vehicles")
def vehicles():
    rows = fetch_all("SELECT v.*, c.name AS customer_name FROM vehicle v "
                     "JOIN customer c ON v.customer_id = c.customer_id ORDER BY v.vehicle_id")
    return render_template("vehicles.html", title="Vehicles", vehicles=rows)


@app.route("/vehicles/add", methods=["GET", "POST"])
def add_vehicle():
    data = {}
    if request.method == "POST":
        data = get_form(*VEHICLE_FIELDS)
        errors = validate_vehicle(data)
        if errors:
            show_errors(errors)
        else:
            execute("INSERT INTO vehicle (customer_id, vehicle_number, brand, model, vehicle_type, year) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (data["customer_id"], data["vehicle_number"], data["brand"],
                     data["model"], data["vehicle_type"], data["year"]))
            flash("Vehicle added successfully.", "success")
            return redirect(url_for("vehicles"))
    all_customers = fetch_all("SELECT customer_id, name FROM customer ORDER BY name")
    return render_template("vehicle_form.html", title="Add Vehicle", data=data,
                           customers=all_customers, vehicle_types=VEHICLE_TYPES)


@app.route("/vehicles/edit/<int:vehicle_id>", methods=["GET", "POST"])
def edit_vehicle(vehicle_id):
    vehicle = fetch_one("SELECT * FROM vehicle WHERE vehicle_id = %s", (vehicle_id,))
    if not vehicle:
        flash("Vehicle not found.", "error")
        return redirect(url_for("vehicles"))
    data = vehicle
    if request.method == "POST":
        data = get_form(*VEHICLE_FIELDS)
        errors = validate_vehicle(data, vehicle_id)
        if errors:
            show_errors(errors)
        else:
            execute("UPDATE vehicle SET customer_id=%s, vehicle_number=%s, brand=%s, model=%s, "
                    "vehicle_type=%s, year=%s WHERE vehicle_id=%s",
                    (data["customer_id"], data["vehicle_number"], data["brand"], data["model"],
                     data["vehicle_type"], data["year"], vehicle_id))
            flash("Vehicle updated successfully.", "success")
            return redirect(url_for("vehicles"))
    all_customers = fetch_all("SELECT customer_id, name FROM customer ORDER BY name")
    return render_template("vehicle_form.html", title="Update Vehicle", data=data,
                           customers=all_customers, vehicle_types=VEHICLE_TYPES)


@app.route("/vehicles/delete/<int:vehicle_id>", methods=["POST"])
def delete_vehicle(vehicle_id):
    execute("DELETE FROM vehicle WHERE vehicle_id = %s", (vehicle_id,))
    flash("Vehicle deleted (its service records were removed too).", "success")
    return redirect(url_for("vehicles"))


# ---------------------------------------------------------------- services
SERVICE_JOIN = ("SELECT s.*, v.vehicle_number, v.brand, v.model, c.name AS customer_name, "
                "c.phone, c.address FROM service s "
                "JOIN vehicle v ON s.vehicle_id = v.vehicle_id "
                "JOIN customer c ON v.customer_id = c.customer_id ")


@app.route("/services")
def services():
    status = request.args.get("status", "")
    if status in STATUSES:
        rows = fetch_all(SERVICE_JOIN + "WHERE s.status = %s ORDER BY s.service_id DESC", (status,))
    else:
        status = ""
        rows = fetch_all(SERVICE_JOIN + "ORDER BY s.service_id DESC")
    return render_template("services.html", title="Service Bookings", services=rows,
                           statuses=STATUSES, current=status)


@app.route("/services/book", methods=["GET", "POST"])
def book_service():
    data = {"service_date": date.today().isoformat()}
    if request.method == "POST":
        data = get_form("vehicle_id", "service_type", "service_date", "description")
        errors = []
        if not data["vehicle_id"].isdigit() or not fetch_one(
                "SELECT vehicle_id FROM vehicle WHERE vehicle_id = %s", (data["vehicle_id"],)):
            errors.append("Please select a valid vehicle.")
        if data["service_type"] not in SERVICE_TYPES:
            errors.append("Please select a service type.")
        try:
            date.fromisoformat(data["service_date"])
        except ValueError:
            errors.append("Please enter a valid service date.")
        if len(data["description"]) > 255:
            errors.append("Description is too long (maximum 255 characters).")
        if errors:
            show_errors(errors)
        else:
            execute("INSERT INTO service (vehicle_id, service_type, description, service_date, status) "
                    "VALUES (%s, %s, %s, %s, 'Pending')",
                    (data["vehicle_id"], data["service_type"], data["description"] or None,
                     data["service_date"]))
            flash("Service booked successfully.", "success")
            return redirect(url_for("services"))
    all_vehicles = fetch_all("SELECT v.vehicle_id, v.vehicle_number, v.brand, v.model, "
                             "c.name AS customer_name FROM vehicle v "
                             "JOIN customer c ON v.customer_id = c.customer_id "
                             "ORDER BY v.vehicle_number")
    return render_template("book_service.html", title="Book Service", data=data,
                           vehicles=all_vehicles, service_types=SERVICE_TYPES)


@app.route("/services/update/<int:service_id>", methods=["GET", "POST"])
def update_service(service_id):
    service = fetch_one(SERVICE_JOIN + "WHERE s.service_id = %s", (service_id,))
    if not service:
        flash("Service booking not found.", "error")
        return redirect(url_for("services"))
    if request.method == "POST":
        status = request.form.get("status", "")
        labour = to_money(request.form.get("labour_charge", ""))
        parts = to_money(request.form.get("parts_charge", ""))
        errors = []
        if status not in STATUSES:
            errors.append("Please select a valid status.")
        if labour is None or parts is None:
            errors.append("Labour and parts charges must be numbers (0 or more).")
        if errors:
            show_errors(errors)
        else:
            execute("UPDATE service SET status=%s, labour_charge=%s, parts_charge=%s "
                    "WHERE service_id=%s", (status, labour, parts, service_id))
            flash("Service status updated.", "success")
            return redirect(url_for("services"))
    return render_template("update_service.html", title="Update Service Status",
                           service=service, statuses=STATUSES)


@app.route("/services/delete/<int:service_id>", methods=["POST"])
def delete_service(service_id):
    execute("DELETE FROM service WHERE service_id = %s", (service_id,))
    flash("Service booking deleted.", "success")
    return redirect(url_for("services"))


# ---------------------------------------------------------------- search and bill
@app.route("/search")
def search():
    query = re.sub(r"[\s-]", "", request.args.get("q", "")).upper()
    vehicles_found = []
    services_found = []
    if query:
        pattern = "%" + query + "%"
        vehicles_found = fetch_all("SELECT v.*, c.name AS customer_name, c.phone FROM vehicle v "
                                   "JOIN customer c ON v.customer_id = c.customer_id "
                                   "WHERE v.vehicle_number LIKE %s", (pattern,))
        services_found = fetch_all(SERVICE_JOIN + "WHERE v.vehicle_number LIKE %s "
                                   "ORDER BY s.service_date DESC", (pattern,))
    return render_template("search.html", title="Search Vehicle", query=query,
                           vehicles=vehicles_found, services=services_found)


@app.route("/bill/<int:service_id>")
def bill(service_id):
    service = fetch_one(SERVICE_JOIN + "WHERE s.service_id = %s", (service_id,))
    if not service:
        flash("Service booking not found.", "error")
        return redirect(url_for("services"))
    labour = float(service["labour_charge"])
    parts = float(service["parts_charge"])
    subtotal = labour + parts
    gst = round(subtotal * GST_RATE, 2)
    total = round(subtotal + gst, 2)
    return render_template("bill.html", title="Service Bill", s=service, labour=labour,
                           parts=parts, subtotal=subtotal, gst=gst, total=total,
                           today=date.today().isoformat())


if __name__ == "__main__":
    app.run(debug=True)
