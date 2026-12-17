"""Unit tests for the Vehicle Service Management System API and workflow."""

from datetime import date, timedelta
import os
import tempfile
import unittest

from app import create_app


class VehicleServiceTests(unittest.TestCase):
    """Test core customer, vehicle, service workflow, and maintenance tracking."""

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.app = create_app(db_path=self.db_path, seed=False)
        self.client = self.app.test_client()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_homepage_renders(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Vehicle Service Management System", res.data)

    def test_customer_vehicle_service_and_maintenance_flow(self):
        # 1. Create customer
        cust_res = self.client.post(
            "/api/customers",
            json={"full_name": "Deepak Raj", "phone": "+91 90000 11111", "email": "deepak@example.com"},
        )
        self.assertEqual(cust_res.status_code, 201)
        customer_id = cust_res.get_json()["id"]

        # Duplicate phone check
        dup_cust = self.client.post(
            "/api/customers",
            json={"full_name": "Duplicate", "phone": "+91 90000 11111"},
        )
        self.assertEqual(dup_cust.status_code, 409)

        # 2. Register vehicle
        veh_res = self.client.post(
            "/api/vehicles",
            json={
                "customer_id": customer_id,
                "registration_number": "tn60xy9999",
                "make": "Suzuki",
                "model": "Access 125",
                "year": 2023,
                "vehicle_type": "Motorcycle",
                "odometer_km": 12000,
            },
        )
        self.assertEqual(veh_res.status_code, 201)
        vehicle_data = veh_res.get_json()
        self.assertEqual(vehicle_data["registration_number"], "TN60XY9999")
        vehicle_id = vehicle_data["id"]

        # 3. Create service job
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
        self.assertEqual(svc["job_code"], "JOB-101")
        self.assertEqual(svc["status"], "Pending")

        # 4. Update status to Completed with final cost
        upd_res = self.client.patch(
            f"/api/services/{svc['id']}",
            json={"status": "Completed", "final_cost": 1450},
        )
        self.assertEqual(upd_res.status_code, 200)
        updated = upd_res.get_json()
        self.assertEqual(updated["status"], "Completed")
        self.assertTrue(updated["completed_date"])

        # 5. Schedule maintenance and check odometer-based overdue detection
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

        # Increase odometer past due_km -> becomes Overdue
        self.client.patch(f"/api/vehicles/{vehicle_id}", json={"odometer_km": 12600})
        list_maint = self.client.get(f"/api/maintenance?vehicle_id={vehicle_id}").get_json()
        self.assertEqual(list_maint[0]["effective_status"], "Overdue")

        # Mark maintenance completed
        done_res = self.client.patch(
            f"/api/maintenance/{list_maint[0]['id']}",
            json={"status": "Completed"},
        )
        self.assertEqual(done_res.status_code, 200)
        self.assertEqual(done_res.get_json()["effective_status"], "Completed")

        # 6. Verify dashboard stats
        dash = self.client.get("/api/dashboard").get_json()
        self.assertEqual(dash["total_customers"], 1)
        self.assertEqual(dash["total_vehicles"], 1)
        self.assertEqual(dash["completed_services"], 1)
        self.assertEqual(dash["due_maintenance"], 0)
        self.assertEqual(dash["total_revenue"], 1450.0)


if __name__ == "__main__":
    unittest.main()
