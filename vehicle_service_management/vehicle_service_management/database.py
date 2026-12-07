# database.py - all MySQL connection code is kept in this one file.
import mysql.connector

# Change the password below to YOUR MySQL root password.
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "kajal",
    "database": "vehicle_service_db",
}


def get_connection():
    """Open a new connection to the MySQL database."""
    return mysql.connector.connect(**DB_CONFIG)


def fetch_all(sql, params=()):
    """Run a SELECT query and return all rows as a list of dictionaries."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows
    finally:
        connection.close()


def fetch_one(sql, params=()):
    """Run a SELECT query and return one row (or None if nothing found)."""
    rows = fetch_all(sql, params)
    if rows:
        return rows[0]
    return None


def execute(sql, params=()):
    """Run an INSERT / UPDATE / DELETE query and save the change."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(sql, params)
        connection.commit()
        new_id = cursor.lastrowid
        cursor.close()
        return new_id
    finally:
        connection.close()
