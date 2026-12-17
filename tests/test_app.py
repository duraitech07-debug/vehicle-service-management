"""Unit tests for the Vehicle Service Management System API and multi-page routes."""

from datetime import date, timedelta
import os
import tempfile
import unittest

from app import create_app


class VehicleServiceTests(unittest.TestCase):
    """Test multi-page routes, service booking, cost estimator, and maintenance tracking."""

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.app = create_app(db_path=self.db_path, seed=False)
        self.client = self.app.test_client()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_all_pages_render(self):
        pages = [
            ("/", b"Complete Vehicle Care"),
            ("/products", b"Service Products"),
            ("/calculator", b"Calculate Periodic Maintenance Cost"),
            ("/book", b"Book A Service"),
            ("/workshop", b"Service Records"),
            ("/maintenance", b"Maintenance Tracking"),
            ("/customers", b"Customers &amp; Vehicles"),
        ]
        for path, expected in pages:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Failed on {path}")
            self.assertIn(expected, res.data)
            self.assertIn(b"id=\"theme-toggle\"", res.data)
            self.assertIn(b"id=\"menu-toggle\"", res.data)
            self.assertIn(b"Service Support", res.data)

    def test_service_cost_estimator(self):
        res = self.client.post(
            "/api/estimate",
            json={
                "vehicle_type": "Car",
                "fuel_type": "Diesel",
                "service_type": "Periodic Maintenance",
                "addons": ["Interior Enrichment", "RSA Plus (1 Year)"],
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["parts_cost"], 2650)
        self.assertEqual(data["labor_cost"], 1100)
        self.assertEqual(data["addon_total"], 3232)
        self.assertEqual(data["total_estimate"], 6982)

    def test_online_book_service_creates_customer_vehicle_and_job(self):
        res = self.client.post(
            "/api/book-service",
            json={
                "customer_name": "Sanjay Verma",
                "phone": "+91 98765 00001",
                "email": "sanjay@example.com",
                "city": "Theni",
                "make": "Honda",
                "model": "City ZX",
                "registration_number": "tn60cd5555",
                "vehicle_type": "Car",
                "service_type": "AC Service",
                "odometer_km": 18000,
                "addons": ["AC Evaporator Cleaning"],
            },
        )
        self.assertEqual(res.status_code, 201)
        job = res.get_json()
        self.assertEqual(job["job_code"], "JOB-101")
        self.assertEqual(job["registration_number"], "TN60CD5555")
        self.assertEqual(job["status"], "Pending")
        self.assertEqual(job["estimated_cost"], 3350.0)

        bad_res = self.client.post(
            "/api/book-service",
            json={
                "customer_name": "Bad Input",
                "phone": "+91 98765 00002",
                "model": "City",
                "registration_number": "TN60XX0001",
                "odometer_km": -50,
            },
        )
        self.assertEqual(bad_res.status_code, 400)

    def test_customer_vehicle_service_and_maintenance_flow(self):
        cust_res = self.client.post(
            "/api/customers",
            json={"full_name": "Deepak Raj", "phone": "+91 90000 11111", "email": "deepak@example.com"},
        )
        self.assertEqual(cust_res.status_code, 201)
        customer_id = cust_res.get_json()["id"]

        dup_cust = self.client.post(
            "/api/customers",
            json={"full_name": "Duplicate", "phone": "+91 90000 11111"},
        )
        self.assertEqual(dup_cust.status_code, 409)

        veh_res = self.client.post(
            "/api/vehicles",
            json={
                "customer_id": customer_id,
                "registration_number": "tn60xy9999",
                "make": "Honda",
                "model": "Activa 6G",
                "year": 2023,
                "vehicle_type": "Motorcycle",
                "odometer_km": 12000,
            },
        )
        self.assertEqual(veh_res.status_code, 201)
        vehicle_id = veh_res.get_json()["id"]

        svc_res = self.client.post(
            "/api/services",
            json={
                "vehicle_id": vehicle_id,
                "service_type": "General Service",
                "issue_description": "Oil change and brake adjustment",
                "mechanic_name": "Suresh",
                "estimated_cost": 1500,
            },
        )
        self.assertEqual(svc_res.status_code, 201)
        svc = svc_res.get_json()

        upd_res = self.client.patch(
            f"/api/services/{svc['id']}",
            json={"status": "Completed", "final_cost": 1450},
        )
        self.assertEqual(upd_res.status_code, 200)
        self.assertEqual(upd_res.get_json()["status"], "Completed")

        maint_res = self.client.post(
            "/api/maintenance",
            json={
                "vehicle_id": vehicle_id,
                "task_name": "Belt Inspection",
                "due_date": (date.today() + timedelta(days=30)).isoformat(),
                "due_km": 12500,
            },
        )
        self.assertEqual(maint_res.status_code, 201)
        self.assertEqual(maint_res.get_json()["effective_status"], "Due Soon")

        self.client.patch(f"/api/vehicles/{vehicle_id}", json={"odometer_km": 12600})
        list_maint = self.client.get(f"/api/maintenance?vehicle_id={vehicle_id}").get_json()
        self.assertEqual(list_maint[0]["effective_status"], "Overdue")

        done_res = self.client.patch(
            f"/api/maintenance/{list_maint[0]['id']}",
            json={"status": "Completed"},
        )
        self.assertEqual(done_res.status_code, 200)
        self.assertEqual(done_res.get_json()["effective_status"], "Completed")

        dash = self.client.get("/api/dashboard").get_json()
        self.assertEqual(dash["total_customers"], 1)
        self.assertEqual(dash["total_vehicles"], 1)
        self.assertEqual(dash["completed_services"], 1)
        self.assertEqual(dash["due_maintenance"], 0)
        self.assertEqual(dash["total_revenue"], 1450.0)


if __name__ == "__main__":
    unittest.main()
