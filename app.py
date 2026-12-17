"""Flask application for the Vehicle Service Management System."""

from datetime import date, datetime
import os
import sqlite3
from flask import Flask, jsonify, render_template, request

from config import SITE_CONFIG
from db import (
    DEFAULT_DB_PATH,
    SERVICE_STATUSES,
    calculate_service_estimate,
    generate_job_code,
    get_connection,
    get_maintenance_status,
    init_db,
)


def create_app(db_path=None, seed=True):
    """Create and configure the Flask app with an initialized SQLite database."""
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or os.environ.get("VSMS_DB_PATH", DEFAULT_DB_PATH)
    init_db(app.config["DB_PATH"], seed=seed)

    @app.context_processor
    def inject_site_config():
        return {"site": SITE_CONFIG}

    def db():
        return get_connection(app.config["DB_PATH"])

    def error_response(message, status_code=400):
        return jsonify({"error": message}), status_code

    def parse_json():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    # --- Multi-Page HTML Routes ---

    @app.route("/")
    def home_page():
        return render_template("home.html", active_page="home")

    @app.route("/products")
    def products_page():
        return render_template("products.html", active_page="products")

    @app.route("/calculator")
    def calculator_page():
        return render_template("calculator.html", active_page="calculator")

    @app.route("/book")
    def book_page():
        return render_template("book.html", active_page="book")

    @app.route("/workshop")
    def workshop_page():
        return render_template("workshop.html", active_page="workshop")

    @app.route("/maintenance")
    def maintenance_page():
        return render_template("maintenance.html", active_page="maintenance")

    @app.route("/customers")
    def customers_page():
        return render_template("customers.html", active_page="customers")

    # --- JSON API Routes ---

    @app.route("/api/estimate", methods=["POST"])
    def estimate_service_cost():
        data = parse_json()
        vehicle_type = str(data.get("vehicle_type", "Car")).strip()
        fuel_type = str(data.get("fuel_type", "Petrol")).strip()
        service_type = str(data.get("service_type", "Periodic Maintenance")).strip()
        addons = data.get("addons", [])
        if not isinstance(addons, list):
            addons = []
        estimate = calculate_service_estimate(vehicle_type, fuel_type, service_type, addons)
        return jsonify(estimate)

    @app.route("/api/book-service", methods=["POST"])
    def book_service():
        """Create/match customer & vehicle and schedule a new service job in one flow."""
        data = parse_json()
        customer_name = str(data.get("customer_name", "")).strip()
        phone = str(data.get("phone", "")).strip()
        email = str(data.get("email", "")).strip()
        city = str(data.get("city", "")).strip()
        reg_no = str(data.get("registration_number", "")).strip().upper()
        make = str(data.get("make", "")).strip() or "Honda"
        model = str(data.get("model", "")).strip()
        vehicle_type = str(data.get("vehicle_type", "Car")).strip() or "Car"
        service_type = str(data.get("service_type", "Periodic Maintenance")).strip()
        preferred_date = str(data.get("preferred_date", "")).strip() or date.today().isoformat()
        issue_description = str(data.get("issue_description", "")).strip()
        addons = data.get("addons", [])
        if not isinstance(addons, list):
            addons = []

        if not customer_name or not phone or not reg_no or not model:
            return error_response(
                "Customer name, mobile number, vehicle registration number, and model are required."
            )

        try:
            odometer_km = int(data.get("odometer_km", 0) or 0)
            estimated_cost = float(data.get("estimated_cost", 0) or 0)
        except (TypeError, ValueError):
            return error_response("Odometer and estimated cost must be valid numbers.")

        if odometer_km < 0 or estimated_cost < 0:
            return error_response("Odometer and estimated cost cannot be negative.")

        if estimated_cost == 0:
            est = calculate_service_estimate(
                vehicle_type, str(data.get("fuel_type", "Petrol")), service_type, addons
            )
            estimated_cost = est["total_estimate"]

        if not issue_description:
            issue_description = f"Online booking for {service_type}"
            if addons:
                issue_description += f" with {', '.join(addons)}"

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = db()
        try:
            cust = conn.execute("SELECT id FROM customers WHERE phone = ?", (phone,)).fetchone()
            if cust is None:
                cur = conn.execute(
                    """
                    INSERT INTO customers (full_name, phone, email, address, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (customer_name, phone, email, city, now_str),
                )
                customer_id = cur.lastrowid
            else:
                customer_id = cust["id"]

            veh = conn.execute(
                "SELECT id FROM vehicles WHERE registration_number = ?", (reg_no,)
            ).fetchone()
            if veh is None:
                cur = conn.execute(
                    """
                    INSERT INTO vehicles (
                        customer_id, registration_number, make, model, year, vehicle_type, odometer_km, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (customer_id, reg_no, make, model, date.today().year, vehicle_type, odometer_km, now_str),
                )
                vehicle_id = cur.lastrowid
            else:
                vehicle_id = veh["id"]
                if odometer_km > 0:
                    conn.execute(
                        "UPDATE vehicles SET odometer_km = ? WHERE id = ?",
                        (odometer_km, vehicle_id),
                    )

            job_code = generate_job_code(conn)
            cur = conn.execute(
                """
                INSERT INTO service_records (
                    job_code, vehicle_id, service_type, issue_description, status,
                    mechanic_name, estimated_cost, final_cost, notes, intake_date, completed_date
                ) VALUES (?, ?, ?, ?, 'Pending', 'Service Advisor', ?, 0, ?, ?, '')
                """,
                (
                    job_code,
                    vehicle_id,
                    service_type,
                    issue_description,
                    estimated_cost,
                    f"Booked online ({city})" if city else "Booked via Service Portal",
                    preferred_date,
                ),
            )
            conn.commit()

            created = conn.execute(
                """
                SELECT s.*,
                       v.registration_number, v.make, v.model, v.vehicle_type,
                       c.full_name AS customer_name, c.phone AS customer_phone
                FROM service_records s
                JOIN vehicles v ON v.id = s.vehicle_id
                JOIN customers c ON c.id = v.customer_id
                WHERE s.id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            return jsonify(dict(created)), 201
        finally:
            conn.close()

    @app.route("/api/dashboard", methods=["GET"])
    def get_dashboard():
        conn = db()
        try:
            customers = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
            vehicles = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
            services = conn.execute("SELECT status, final_cost FROM service_records").fetchall()

            counts = {status: 0 for status in SERVICE_STATUSES}
            total_revenue = 0.0
            for row in services:
                status = row["status"]
                if status in counts:
                    counts[status] += 1
                if status in ("Completed", "Delivered"):
                    total_revenue += float(row["final_cost"] or 0)

            maint_rows = conn.execute(
                """
                SELECT m.status, m.due_date, m.due_km, v.odometer_km
                FROM maintenance_records m
                JOIN vehicles v ON v.id = m.vehicle_id
                """
            ).fetchall()

            due_maintenance = 0
            for m in maint_rows:
                effective = get_maintenance_status(
                    m["status"], m["due_date"], m["due_km"], m["odometer_km"]
                )
                if effective in ("Due Soon", "Overdue"):
                    due_maintenance += 1

            return jsonify(
                {
                    "total_customers": customers,
                    "total_vehicles": vehicles,
                    "active_services": counts["Pending"] + counts["In Progress"],
                    "completed_services": counts["Completed"] + counts["Delivered"],
                    "due_maintenance": due_maintenance,
                    "total_revenue": round(total_revenue, 2),
                    "status_breakdown": counts,
                }
            )
        finally:
            conn.close()

    @app.route("/api/customers", methods=["GET", "POST"])
    def handle_customers():
        conn = db()
        try:
            if request.method == "GET":
                rows = conn.execute(
                    """
                    SELECT c.*,
                           COUNT(DISTINCT v.id) AS vehicle_count,
                           COUNT(DISTINCT s.id) AS service_count
                    FROM customers c
                    LEFT JOIN vehicles v ON v.customer_id = c.id
                    LEFT JOIN service_records s ON s.vehicle_id = v.id
                    GROUP BY c.id
                    ORDER BY c.id DESC
                    """
                ).fetchall()
                return jsonify([dict(r) for r in rows])

            data = parse_json()
            full_name = str(data.get("full_name", "")).strip()
            phone = str(data.get("phone", "")).strip()
            email = str(data.get("email", "")).strip()
            address = str(data.get("address", "")).strip()

            if not full_name or not phone:
                return error_response("Customer name and phone number are required.")

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                cur = conn.execute(
                    """
                    INSERT INTO customers (full_name, phone, email, address, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (full_name, phone, email, address, now_str),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                return error_response("A customer with this phone number already exists.", 409)

            created = conn.execute(
                "SELECT * FROM customers WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return jsonify(dict(created)), 201
        finally:
            conn.close()

    @app.route("/api/vehicles", methods=["GET", "POST"])
    def handle_vehicles():
        conn = db()
        try:
            if request.method == "GET":
                customer_id = request.args.get("customer_id")
                query = """
                    SELECT v.*, c.full_name AS customer_name, c.phone AS customer_phone
                    FROM vehicles v
                    JOIN customers c ON c.id = v.customer_id
                """
                params = []
                if customer_id:
                    query += " WHERE v.customer_id = ?"
                    params.append(customer_id)
                query += " ORDER BY v.id DESC"
                rows = conn.execute(query, params).fetchall()
                return jsonify([dict(r) for r in rows])

            data = parse_json()
            customer_id = data.get("customer_id")
            reg_no = str(data.get("registration_number", "")).strip().upper()
            make = str(data.get("make", "")).strip()
            model = str(data.get("model", "")).strip()
            vehicle_type = str(data.get("vehicle_type", "Car")).strip() or "Car"

            try:
                year = int(data["year"]) if data.get("year") else None
                odometer_km = int(data.get("odometer_km", 0) or 0)
            except (TypeError, ValueError):
                return error_response("Year and odometer must be valid numbers.")

            if not customer_id or not reg_no or not make or not model:
                return error_response("Customer, registration number, make, and model are required.")

            if odometer_km < 0:
                return error_response("Odometer reading cannot be negative.")

            customer = conn.execute(
                "SELECT id FROM customers WHERE id = ?", (customer_id,)
            ).fetchone()
            if customer is None:
                return error_response("Selected customer does not exist.", 404)

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                cur = conn.execute(
                    """
                    INSERT INTO vehicles (
                        customer_id, registration_number, make, model, year, vehicle_type, odometer_km, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (customer_id, reg_no, make, model, year, vehicle_type, odometer_km, now_str),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                return error_response("A vehicle with this registration number already exists.", 409)

            created = conn.execute(
                """
                SELECT v.*, c.full_name AS customer_name, c.phone AS customer_phone
                FROM vehicles v
                JOIN customers c ON c.id = v.customer_id
                WHERE v.id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            return jsonify(dict(created)), 201
        finally:
            conn.close()

    @app.route("/api/vehicles/<int:vehicle_id>", methods=["PATCH"])
    def update_vehicle(vehicle_id):
        conn = db()
        try:
            vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
            if vehicle is None:
                return error_response("Vehicle not found.", 404)

            data = parse_json()
            try:
                odometer_km = int(data.get("odometer_km", vehicle["odometer_km"]))
            except (TypeError, ValueError):
                return error_response("Odometer must be a valid integer.")

            if odometer_km < 0:
                return error_response("Odometer reading cannot be negative.")

            conn.execute(
                "UPDATE vehicles SET odometer_km = ? WHERE id = ?",
                (odometer_km, vehicle_id),
            )
            conn.commit()
            updated = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
            return jsonify(dict(updated))
        finally:
            conn.close()

    @app.route("/api/services", methods=["GET", "POST"])
    def handle_services():
        conn = db()
        try:
            if request.method == "GET":
                status_filter = request.args.get("status", "").strip()
                search = request.args.get("q", "").strip().lower()
                vehicle_id = request.args.get("vehicle_id", "").strip()

                query = """
                    SELECT s.*,
                           v.registration_number, v.make, v.model, v.vehicle_type, v.odometer_km,
                           c.id AS customer_id, c.full_name AS customer_name, c.phone AS customer_phone
                    FROM service_records s
                    JOIN vehicles v ON v.id = s.vehicle_id
                    JOIN customers c ON c.id = v.customer_id
                    WHERE 1=1
                """
                params = []

                if status_filter and status_filter != "All":
                    query += " AND s.status = ?"
                    params.append(status_filter)

                if vehicle_id:
                    query += " AND s.vehicle_id = ?"
                    params.append(vehicle_id)

                if search:
                    like = f"%{search}%"
                    query += """
                        AND (
                            LOWER(s.job_code) LIKE ?
                            OR LOWER(v.registration_number) LIKE ?
                            OR LOWER(c.full_name) LIKE ?
                            OR LOWER(s.service_type) LIKE ?
                            OR LOWER(s.mechanic_name) LIKE ?
                        )
                    """
                    params.extend([like, like, like, like, like])

                query += " ORDER BY s.id DESC"
                rows = conn.execute(query, params).fetchall()
                return jsonify([dict(r) for r in rows])

            data = parse_json()
            vehicle_id = data.get("vehicle_id")
            service_type = str(data.get("service_type", "")).strip()
            issue_description = str(data.get("issue_description", "")).strip()
            mechanic_name = str(data.get("mechanic_name", "")).strip()
            notes = str(data.get("notes", "")).strip()
            status = str(data.get("status", "Pending")).strip() or "Pending"

            if status not in SERVICE_STATUSES:
                return error_response(f"Status must be one of: {', '.join(SERVICE_STATUSES)}.")

            if not vehicle_id or not service_type or not issue_description:
                return error_response("Vehicle, service type, and issue description are required.")

            try:
                estimated_cost = float(data.get("estimated_cost", 0) or 0)
                final_cost = float(data.get("final_cost", 0) or 0)
            except (TypeError, ValueError):
                return error_response("Cost values must be valid numbers.")

            if estimated_cost < 0 or final_cost < 0:
                return error_response("Costs cannot be negative.")

            vehicle = conn.execute("SELECT id FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
            if vehicle is None:
                return error_response("Selected vehicle does not exist.", 404)

            job_code = generate_job_code(conn)
            intake_date = str(data.get("intake_date") or date.today().isoformat())
            completed_date = date.today().isoformat() if status in ("Completed", "Delivered") else ""

            cur = conn.execute(
                """
                INSERT INTO service_records (
                    job_code, vehicle_id, service_type, issue_description, status,
                    mechanic_name, estimated_cost, final_cost, notes, intake_date, completed_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_code, vehicle_id, service_type, issue_description, status,
                    mechanic_name, estimated_cost, final_cost, notes, intake_date, completed_date,
                ),
            )
            conn.commit()

            created = conn.execute(
                """
                SELECT s.*,
                       v.registration_number, v.make, v.model, v.vehicle_type,
                       c.full_name AS customer_name, c.phone AS customer_phone
                FROM service_records s
                JOIN vehicles v ON v.id = s.vehicle_id
                JOIN customers c ON c.id = v.customer_id
                WHERE s.id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            return jsonify(dict(created)), 201
        finally:
            conn.close()

    @app.route("/api/services/<int:service_id>", methods=["PATCH", "DELETE"])
    def handle_service_item(service_id):
        conn = db()
        try:
            existing = conn.execute(
                "SELECT * FROM service_records WHERE id = ?", (service_id,)
            ).fetchone()
            if existing is None:
                return error_response("Service record not found.", 404)

            if request.method == "DELETE":
                conn.execute("DELETE FROM service_records WHERE id = ?", (service_id,))
                conn.commit()
                return jsonify({"deleted": True, "id": service_id})

            data = parse_json()
            new_status = str(data.get("status", existing["status"])).strip()
            if new_status not in SERVICE_STATUSES:
                return error_response(f"Status must be one of: {', '.join(SERVICE_STATUSES)}.")

            mechanic_name = str(data.get("mechanic_name", existing["mechanic_name"])).strip()
            notes = str(data.get("notes", existing["notes"])).strip()

            try:
                estimated_cost = float(
                    data["estimated_cost"] if "estimated_cost" in data else existing["estimated_cost"]
                )
                final_cost = float(
                    data["final_cost"] if "final_cost" in data else existing["final_cost"]
                )
            except (TypeError, ValueError):
                return error_response("Cost values must be valid numbers.")

            if estimated_cost < 0 or final_cost < 0:
                return error_response("Costs cannot be negative.")

            completed_date = existing["completed_date"]
            if new_status in ("Completed", "Delivered") and not completed_date:
                completed_date = date.today().isoformat()
            elif new_status in ("Pending", "In Progress"):
                completed_date = ""

            conn.execute(
                """
                UPDATE service_records
                SET status = ?, mechanic_name = ?, estimated_cost = ?, final_cost = ?,
                    notes = ?, completed_date = ?
                WHERE id = ?
                """,
                (new_status, mechanic_name, estimated_cost, final_cost, notes, completed_date, service_id),
            )
            conn.commit()

            updated = conn.execute(
                """
                SELECT s.*,
                       v.registration_number, v.make, v.model, v.vehicle_type,
                       c.full_name AS customer_name, c.phone AS customer_phone
                FROM service_records s
                JOIN vehicles v ON v.id = s.vehicle_id
                JOIN customers c ON c.id = v.customer_id
                WHERE s.id = ?
                """,
                (service_id,),
            ).fetchone()
            return jsonify(dict(updated))
        finally:
            conn.close()

    @app.route("/api/maintenance", methods=["GET", "POST"])
    def handle_maintenance():
        conn = db()
        try:
            if request.method == "GET":
                vehicle_id = request.args.get("vehicle_id", "").strip()
                query = """
                    SELECT m.*, v.registration_number, v.make, v.model, v.odometer_km,
                           c.full_name AS customer_name, c.phone AS customer_phone
                    FROM maintenance_records m
                    JOIN vehicles v ON v.id = m.vehicle_id
                    JOIN customers c ON c.id = v.customer_id
                """
                params = []
                if vehicle_id:
                    query += " WHERE m.vehicle_id = ?"
                    params.append(vehicle_id)
                query += " ORDER BY m.due_date ASC, m.id DESC"
                rows = conn.execute(query, params).fetchall()

                result = []
                for row in rows:
                    item = dict(row)
                    item["effective_status"] = get_maintenance_status(
                        item["status"], item["due_date"], item["due_km"], item["odometer_km"]
                    )
                    result.append(item)
                return jsonify(result)

            data = parse_json()
            vehicle_id = data.get("vehicle_id")
            task_name = str(data.get("task_name", "")).strip()
            due_date = str(data.get("due_date", "")).strip()
            notes = str(data.get("notes", "")).strip()

            try:
                due_km = int(data.get("due_km", 0) or 0)
            except (TypeError, ValueError):
                return error_response("Due km must be a valid number.")

            if not vehicle_id or not task_name or not due_date:
                return error_response("Vehicle, maintenance task, and due date are required.")

            vehicle = conn.execute("SELECT id, odometer_km FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
            if vehicle is None:
                return error_response("Selected vehicle does not exist.", 404)

            cur = conn.execute(
                """
                INSERT INTO maintenance_records (
                    vehicle_id, task_name, due_date, due_km, status, last_done_date, notes
                ) VALUES (?, ?, ?, ?, 'Scheduled', '', ?)
                """,
                (vehicle_id, task_name, due_date, due_km, notes),
            )
            conn.commit()

            created = conn.execute(
                """
                SELECT m.*, v.registration_number, v.make, v.model, v.odometer_km,
                       c.full_name AS customer_name, c.phone AS customer_phone
                FROM maintenance_records m
                JOIN vehicles v ON v.id = m.vehicle_id
                JOIN customers c ON c.id = v.customer_id
                WHERE m.id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            item = dict(created)
            item["effective_status"] = get_maintenance_status(
                item["status"], item["due_date"], item["due_km"], item["odometer_km"]
            )
            return jsonify(item), 201
        finally:
            conn.close()

    @app.route("/api/maintenance/<int:maint_id>", methods=["PATCH", "DELETE"])
    def handle_maintenance_item(maint_id):
        conn = db()
        try:
            existing = conn.execute(
                "SELECT * FROM maintenance_records WHERE id = ?", (maint_id,)
            ).fetchone()
            if existing is None:
                return error_response("Maintenance record not found.", 404)

            if request.method == "DELETE":
                conn.execute("DELETE FROM maintenance_records WHERE id = ?", (maint_id,))
                conn.commit()
                return jsonify({"deleted": True, "id": maint_id})

            data = parse_json()
            new_status = str(data.get("status", existing["status"])).strip()
            if new_status not in ("Scheduled", "Completed"):
                return error_response("Status must be Scheduled or Completed.")

            last_done = date.today().isoformat() if new_status == "Completed" else existing["last_done_date"]
            notes = str(data.get("notes", existing["notes"])).strip()

            conn.execute(
                "UPDATE maintenance_records SET status = ?, last_done_date = ?, notes = ? WHERE id = ?",
                (new_status, last_done, notes, maint_id),
            )
            conn.commit()

            updated = conn.execute(
                """
                SELECT m.*, v.registration_number, v.make, v.model, v.odometer_km,
                       c.full_name AS customer_name, c.phone AS customer_phone
                FROM maintenance_records m
                JOIN vehicles v ON v.id = m.vehicle_id
                JOIN customers c ON c.id = v.customer_id
                WHERE m.id = ?
                """,
                (maint_id,),
            ).fetchone()
            item = dict(updated)
            item["effective_status"] = get_maintenance_status(
                item["status"], item["due_date"], item["due_km"], item["odometer_km"]
            )
            return jsonify(item)
        finally:
            conn.close()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
