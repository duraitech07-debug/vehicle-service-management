"""Database setup and helper functions for the Vehicle Service Management System."""

from datetime import date, datetime, timedelta
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "vehicle_service.db")

SERVICE_STATUSES = ("Pending", "In Progress", "Completed", "Delivered")


def get_connection(db_path=DEFAULT_DB_PATH):
    """Open a SQLite database connection with row dictionary access."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=DEFAULT_DB_PATH, seed=True):
    """Create tables if they do not exist and optionally insert sample data."""
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL DEFAULT '',
                address TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                registration_number TEXT NOT NULL UNIQUE,
                make TEXT NOT NULL,
                model TEXT NOT NULL,
                year INTEGER,
                vehicle_type TEXT NOT NULL DEFAULT 'Car',
                odometer_km INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS service_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_code TEXT NOT NULL UNIQUE,
                vehicle_id INTEGER NOT NULL,
                service_type TEXT NOT NULL,
                issue_description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                mechanic_name TEXT NOT NULL DEFAULT '',
                estimated_cost REAL NOT NULL DEFAULT 0,
                final_cost REAL NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                intake_date TEXT NOT NULL,
                completed_date TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS maintenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                task_name TEXT NOT NULL,
                due_date TEXT NOT NULL,
                due_km INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Scheduled',
                last_done_date TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
            );
            """
        )
        if seed:
            seed_sample_data(conn)
        conn.commit()
    finally:
        conn.close()


def seed_sample_data(conn):
    """Add sample customers, vehicles, service jobs, and maintenance tasks once."""
    existing = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    if existing > 0:
        return

    today = date.today()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn.executemany(
        """
        INSERT INTO customers (full_name, phone, email, address, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            ("Arjun Kumar", "+91 98421 11223", "arjun@example.com", "Nehru Nagar, Theni", now_str),
            ("Priya Dharshini", "+91 97890 44556", "priya@example.com", "Bypass Road, Madurai", now_str),
            ("Karthik Raja", "+91 94432 77889", "karthik@example.com", "Main Road, Bodinayakanur", now_str),
        ],
    )

    conn.executemany(
        """
        INSERT INTO vehicles (
            customer_id, registration_number, make, model, year, vehicle_type, odometer_km, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (1, "TN60AB4521", "Hyundai", "i20", 2021, "Car", 34200, now_str),
            (2, "TN58CK8810", "Honda", "Activa 6G", 2022, "Motorcycle", 14800, now_str),
            (3, "TN60PQ1904", "Tata", "Nexon", 2023, "SUV", 22500, now_str),
        ],
    )

    conn.executemany(
        """
        INSERT INTO service_records (
            job_code, vehicle_id, service_type, issue_description, status,
            mechanic_name, estimated_cost, final_cost, notes, intake_date, completed_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "JOB-101", 1, "Periodic Maintenance",
                "Engine oil change, air filter replacement, and brake check.",
                "In Progress", "Suresh", 3800, 0,
                "Oil drained; checking brake pads.",
                (today - timedelta(days=1)).isoformat(), "",
            ),
            (
                "JOB-102", 2, "General Service",
                "Cold start issue, chain cleaning, and battery check.",
                "Pending", "Vignesh", 1200, 0,
                "Waiting for mechanic bay.",
                today.isoformat(), "",
            ),
            (
                "JOB-103", 3, "AC Service",
                "Low cooling in cabin and AC filter cleaning.",
                "Completed", "Suresh", 2500, 2450,
                "Refrigerant refilled and tested.",
                (today - timedelta(days=2)).isoformat(), today.isoformat(),
            ),
        ],
    )

    conn.executemany(
        """
        INSERT INTO maintenance_records (
            vehicle_id, task_name, due_date, due_km, status, last_done_date, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                1, "Wheel Alignment & Balancing",
                (today - timedelta(days=2)).isoformat(), 34000,
                "Scheduled", (today - timedelta(days=180)).isoformat(),
                "Due every 10,000 km or 6 months.",
            ),
            (
                2, "Engine Oil & Spark Plug Check",
                (today + timedelta(days=4)).isoformat(), 15000,
                "Scheduled", (today - timedelta(days=120)).isoformat(),
                "Due soon based on date and mileage.",
            ),
            (
                3, "25,000 km Major Inspection",
                (today + timedelta(days=25)).isoformat(), 25000,
                "Scheduled", (today - timedelta(days=100)).isoformat(),
                "Coolant and brake fluid inspection.",
            ),
        ],
    )


def get_maintenance_status(stored_status, due_date_str, due_km=0, current_km=0):
    """Return Scheduled, Due Soon, Overdue, or Completed based on date and odometer."""
    if stored_status == "Completed":
        return "Completed"

    today = date.today()
    is_date_overdue = False
    is_date_soon = False

    try:
        due_dt = date.fromisoformat(due_date_str)
        if due_dt < today:
            is_date_overdue = True
        elif due_dt <= today + timedelta(days=7):
            is_date_soon = True
    except ValueError:
        pass

    is_km_overdue = due_km > 0 and current_km >= due_km
    is_km_soon = due_km > 0 and not is_km_overdue and (due_km - current_km) <= 500

    if is_date_overdue or is_km_overdue:
        return "Overdue"
    if is_date_soon or is_km_soon:
        return "Due Soon"
    return "Scheduled"


def generate_job_code(conn):
    """Generate the next readable job code such as JOB-104."""
    row = conn.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM service_records").fetchone()
    return f"JOB-{101 + int(row['max_id'])}"
