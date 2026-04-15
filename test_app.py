import unittest
import json
from app import create_app

# Some tests (without waranty use at your own risk)
# Just makes sure I haven't broken anything


class TestDummyAPI(unittest.TestCase):
    """Test suite for the Dummy API."""

    def setUp(self):
        """Set up test client and test app."""
        self.app = create_app()
        self.client = self.app.test_client()

    def test_home_endpoint(self):
        """Test the home endpoint returns running message."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("message", data)
        self.assertEqual(data["message"], "API is running")

    def test_get_patients(self):
        """Test retrieving all patients."""
        response = self.client.get("/api/patients")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        # Verify patient structure
        if len(data) > 0:
            self.assertIn("id", data[0])
            self.assertIn("name", data[0])

    def test_get_patient_alerts(self):
        """Test retrieving alerts for a specific patient."""
        response = self.client.get("/api/patients/1/alerts")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)

    def test_get_patient_alerts_invalid_patient(self):
        """Test retrieving alerts for a non-existent patient."""
        response = self.client.get("/api/patients/9999/alerts")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data.get("error"), "Patient not found")

    def test_get_patient_sensors(self):
        """Test retrieving sensors for a patient."""
        response = self.client.get("/api/patients/1/sensors")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("ids", data)
        self.assertIsInstance(data["ids"], list)

    def test_get_patient_sensors_invalid_patient(self):
        """Test retrieving sensors for an invalid patient."""
        response = self.client.get("/api/patients/9999/sensors")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn("error", data)
        self.assertEqual(data["error"], "Patient not found")

    def test_get_sensor_info(self):
        """Test retrieving sensor information."""
        response = self.client.get("/api/patients/1/sensors/1/info")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("sensor_id", data)
        self.assertIn("data_type", data)

    def test_get_sensor_info_invalid_patient(self):
        """Test retrieving sensor info for invalid patient."""
        response = self.client.get("/api/patients/9999/sensors/101/info")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Patient not found")

    def test_get_sensor_info_invalid_sensor(self):
        """Test retrieving info for non-existent sensor."""
        response = self.client.get("/api/patients/1/sensors/9999/info")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Sensor not found")

    def test_query_sensor_data_valid(self):
        """Test querying sensor data with valid parameters."""
        response = self.client.get(
            "/api/patients/1/sensors/1/query?start=0&end=86400&interval=60"
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("data", data)
        self.assertIn("interval", data)
        self.assertIn("data_type", data)
        self.assertIsInstance(data["data"], list)

    def test_query_sensor_data_with_window(self):
        """Test querying sensor data with a day window."""
        response = self.client.get(
            "/api/patients/1/sensors/1/query?start=3600&end=90000&interval=60&window=1d"
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("data", data)

    def test_query_sensor_data_missing_parameters(self):
        """Test querying sensor data without required parameters."""
        response = self.client.get("/api/patients/1/sensors/1/query?start=0&end=86400")
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)

    def test_query_sensor_data_invalid_parameters(self):
        """Test querying sensor data with invalid parameters."""
        response = self.client.get(
            "/api/patients/1/sensors/1/query?start=100&end=50&interval=60"
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Invalid query parameters")

    def test_query_sensor_data_zero_interval(self):
        """Test querying sensor data with zero interval."""
        response = self.client.get(
            "/api/patients/1/sensors/1/query?start=0&end=86400&interval=0"
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Invalid query parameters")

    def test_query_sensor_data_invalid_patient(self):
        """Test querying sensor data for invalid patient."""
        response = self.client.get(
            "/api/patients/9999/sensors/101/query?start=0&end=86400&interval=60"
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Patient not found")

    def test_query_sensor_data_invalid_sensor(self):
        """Test querying sensor data for invalid sensor."""
        response = self.client.get(
            "/api/patients/1/sensors/9999/query?start=0&end=86400&interval=60"
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Sensor not found")

    def test_sync_sensor_data_valid(self):
        """Test syncing sensor data with valid payload."""
        payload = {
            "data": [
                {"start_time": 0, "end_time": 3600, "data": 22.5},
                {"start_time": 3600, "end_time": 7200, "data": 23.0},
            ]
        }
        response = self.client.post(
            "/api/patients/1/sensors/1/sync",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("message", data)
        self.assertEqual(data["message"], "Data synced successfully")

    def test_sync_sensor_data_empty_payload(self):
        """Test syncing sensor data with empty payload."""
        response = self.client.post(
            "/api/patients/1/sensors/1/sync",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)

    def test_sync_sensor_data_no_data_field(self):
        """Test syncing sensor data without 'data' field."""
        response = self.client.post(
            "/api/patients/1/sensors/1/sync",
            data=json.dumps({"invalid": "payload"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Invalid payload")

    def test_sync_sensor_data_invalid_patient(self):
        """Test syncing sensor data for invalid patient."""
        payload = {"data": [{"start_time": 0, "end_time": 3600, "data": 22.5}]}
        response = self.client.post(
            "/api/patients/9999/sensors/101/sync",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Patient not found")

    def test_sync_sensor_data_invalid_sensor(self):
        """Test syncing sensor data for invalid sensor."""
        payload = {"data": [{"start_time": 0, "end_time": 3600, "data": 22.5}]}
        response = self.client.post(
            "/api/patients/1/sensors/9999/sync",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Sensor not found")


if __name__ == "__main__":
    unittest.main()
