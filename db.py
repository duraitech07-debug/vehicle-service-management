"""Database setup and helper functions for the Vehicle Service Management System."""

from datetime import date, datetime, timedelta
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "vehicle_service.db")

SERVICE_STATUSES = ("Pending", "In Progress", "Completed", "Delivered")

# Standard service cost table by service package and vehicle type
BASE_SERVICE_PRICES = {
    "Periodic Maintenance": {
        "Motorcycle": {"parts": 650, "labor": 450, "items": ["Engine Oil", "Air Filter", "Spark Plug Check", "Chain Lubrication"]},
        "Car": {"parts": 2200, "labor": 1100, "items": ["Synthetic Engine Oil", "Oil Filter", "Air Filter", "25-Point Inspection"]},
        "SUV": {"parts": 3100, "labor": 1400, "items": ["Synthetic Engine Oil", "Oil & Air Filters", "Coolant Top-Up", "Brake Inspection"]},
        "Commercial": {"parts": 3400, "labor": 1600, "items": ["Heavy-Duty Engine Oil", "Fuel & Oil Filters", "Suspension Check"]},
    },
    "20,000 km Major Service": {
        "Motorcycle": {"parts": 1200, "labor": 700, "items": ["Oil & Filter", "Spark Plug", "Brake Shoe Check", "Clutch Cable"]},
        "Car": {"parts": 4100, "labor": 1800, "items": ["Synthetic Oil", "All Filters", "Brake Fluid", "Wheel Alignment", "Spark Plugs"]},
        "SUV": {"parts": 5400, "labor": 2200, "items": ["Synthetic Oil", "All Filters", "Brake & Coolant Flush", "Wheel Balancing"]},
        "Commercial": {"parts": 6000, "labor": 2500, "items": ["Oil & Filters", "Brake Overhaul", "Transmission Oil Check"]},
    },
    "General Service": {
        "Motorcycle": {"parts": 450, "labor": 400, "items": ["Engine Oil Top-Up", "Wash & Polish", "Battery Check"]},
        "Car": {"parts": 1200, "labor": 850, "items": ["Fluid Top-Up", "Wash & Vacuum", "Battery & Tire Check"]},
        "SUV": {"parts": 1600, "labor": 1000, "items": ["Fluid Top-Up", "Underbody Wash", "Battery & Tire Check"]},
        "Commercial": {"parts": 1900, "labor": 1200, "items": ["Fluid Top-Up", "Safety Lights & Brake Check"]},
    },
    "AC Service": {
        "Motorcycle": {"parts": 0, "labor": 500, "items": ["Electrical & Cooling Fan Check"]},
        "Car": {"parts": 1600, "labor": 900, "items": ["AC Gas Refill", "Condenser Cleaning", "Cabin Filter"]},
        "SUV": {"parts": 2100, "labor": 1100, "items": ["Dual-Zone AC Refill", "Evaporator Cleaning", "Cabin Filter"]},
        "Commercial": {"parts": 2200, "labor": 1200, "items": ["AC Gas Refill", "Blower & Filter Cleaning"]},
    },
    "Brake & Clutch Repair": {
        "Motorcycle": {"parts": 750, "labor": 450, "items": ["Brake Pads", "Cable Adjustment", "Drum Cleaning"]},
        "Car": {"parts": 2400, "labor": 1200, "items": ["Front Brake Pads", "Brake Fluid Bleed", "Caliper Greasing"]},
        "SUV": {"parts": 3200, "labor": 1500, "items": ["Heavy-Duty Brake Pads", "Rotor Check", "Brake Fluid Bleed"]},
        "Commercial": {"parts": 3800, "labor": 1700, "items": ["Brake Lining", "Clutch Plate Inspection"]},
    },
}

FUEL_SURCHARGE = {
    "Petrol": 0,
    "Diesel": 450,
    "CNG": 350,
    "Electric": -300,
}

VALUE_ADDED_CARE = {
    "Interior Enrichment": 950,
    "AC Evaporator Cleaning": 850,
    "Paint Protection": 1800,
    "Silencer Coating": 650,
    "Rodent Repellent": 750,
    "RSA Basic (1 Year)": 1912,
    "RSA Plus (1 Year)": 2282,
}


def calculate_service_estimate(vehicle_type, fuel_type, service_type, addons=None):
    """Calculate itemized maintenance cost estimate from service type, vehicle, and add-ons."""
    v_type = vehicle_type if vehicle_type in ("Car", "Motorcycle", "SUV", "Commercial") else "Car"
    pkg_map = BASE_SERVICE_PRICES.get(service_type, BASE_SERVICE_PRICES["Periodic Maintenance"])
    pkg = pkg_map.get(v_type, pkg_map["Car"])

    parts_cost = max(0, int(pkg["parts"]) + int(FUEL_SURCHARGE.get(fuel_type, 0)))
    labor_cost = int(pkg["labor"])
    selected_addons = []
    addon_total = 0

    for name in (addons or []):
        if name in VALUE_ADDED_CARE:
            price = VALUE_ADDED_CARE[name]
            selected_addons.append({"name": name, "price": price})
            addon_total += price

    total = parts_cost + labor_cost + addon_total
    return {
        "vehicle_type": v_type,
        "fuel_type": fuel_type,
        "service_type": service_type,
        "parts_cost": parts_cost,
        "labor_cost": labor_cost,
        "addon_total": addon_total,
        "total_estimate": total,
        "included_items": list(pkg["items"]),
        "selected_addons": selected_addons,
    }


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
            (1, "TN60AB4521", "Honda", "City ZX", 2022, "Car", 34200, now_str),
            (2, "TN58CK8810", "Honda", "Activa 6G", 2022, "Motorcycle", 14800, now_str),
            (3, "TN60PQ1904", "Honda", "Elevate", 2023, "SUV", 22500, now_str),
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
                "Engine oil change, air filter replacement, and 25-point brake check.",
                "In Progress", "Suresh", 3300, 0,
                "Synthetic oil drained; checking front brake pads.",
                (today - timedelta(days=1)).isoformat(), "",
            ),
            (
                "JOB-102", 2, "General Service",
                "Cold start issue, chain lubrication, and battery voltage check.",
                "Pending", "Vignesh", 850, 0,
                "Assigned to Express Service Bay.",
                today.isoformat(), "",
            ),
            (
                "JOB-103", 3, "AC Service",
                "Low cooling in cabin and AC evaporator cleaning.",
                "Completed", "Suresh", 3200, 3150,
                "Refrigerant refilled and cabin filter replaced.",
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
                "Recommended every 10,000 km or 6 months.",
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
