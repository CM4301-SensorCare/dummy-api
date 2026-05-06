import os
import unittest
import json
import uuid
import dotenv
from app import create_app

dotenv.load_dotenv()

# hardcoded ids for reproducibility
try:
    INVALID_UUID = str(uuid.NIL)
except AttributeError:
    INVALID_UUID = "00000000-0000-0000-0000-000000000000"

RESIDENCE_UUID = "431c8e97-6eb5-42c1-a295-5892a6387b00"
DUMMY_RESIDENT_UUID = "8f5b62d2-dc4d-44da-b7fc-6a19aea687a1"
DUMMY_SENSOR_1_UUID = "1b14d49b-e719-4aeb-b850-d0eb4cea61a6"
DUMMY_SENSOR_2_UUID = "11466384-f077-4f92-88d2-50c4b2775fc0"

class TestDummyAPI(unittest.TestCase):
    """Test suite for the Dummy API."""

    def setUp(self):
        """Set up test client and test app."""
        self.app = create_app()
        self.client = self.app.test_client()

        if (os.getenv("USE_DUMMY_DATA") or "false").lower() == "false":
            self.patient_1_id = DUMMY_RESIDENT_UUID
            self.sensor_1_id = DUMMY_SENSOR_1_UUID
            self.sensor_2_id = DUMMY_SENSOR_2_UUID
        else:
            self.patient_1_id = "1"
            self.sensor_1_id = "1"
            self.sensor_2_id = "101"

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
        response = self.client.get(f"/api/patients/{self.patient_1_id}/alerts")
        print(f"Response data for patient {self.patient_1_id} alerts: {response.data}")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)

    def test_get_patient_alerts_invalid_patient(self):
        """Test retrieving alerts for a non-existent patient."""
        response = self.client.get(f"/api/patients/{INVALID_UUID}/alerts")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data.get("error"), "Patient not found")

    def test_get_patient_sensors(self):
        """Test retrieving sensors for a patient."""
        response = self.client.get(f"/api/patients/{self.patient_1_id}/sensors")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("ids", data)
        self.assertIsInstance(data["ids"], list)

    def test_get_patient_sensors_invalid_patient(self):
        """Test retrieving sensors for an invalid patient."""
        response = self.client.get(f"/api/patients/{INVALID_UUID}/sensors")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn("error", data)
        self.assertEqual(data["error"], "Patient not found")

    def test_get_sensor_info(self):
        """Test retrieving sensor information."""
        response = self.client.get(f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/info")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("sensor_id", data)
        self.assertIn("data_type", data)

    def test_get_sensor_info_invalid_patient(self):
        """Test retrieving sensor info for invalid patient."""
        response = self.client.get(f"/api/patients/{INVALID_UUID}/sensors/{self.sensor_2_id}/info")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Patient not found")

    def test_get_sensor_info_invalid_sensor(self):
        """Test retrieving info for non-existent sensor."""
        response = self.client.get(f"/api/patients/{self.patient_1_id}/sensors/{INVALID_UUID}/info")
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Sensor not found")

    def test_query_sensor_data_valid(self):
        """Test querying sensor data with valid parameters."""
        response = self.client.get(
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/query?start=0&end=86400&interval=60"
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
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/query?start=3600&end=90000&interval=60&window=1d"
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("data", data)

    def test_query_sensor_data_missing_parameters(self):
        """Test querying sensor data without required parameters."""
        response = self.client.get(f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/query?start=0&end=86400")
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)

    def test_query_sensor_data_invalid_parameters(self):
        """Test querying sensor data with invalid parameters."""
        response = self.client.get(
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/query?start=100&end=50&interval=60"
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Invalid query parameters")

    def test_query_sensor_data_zero_interval(self):
        """Test querying sensor data with zero interval."""
        response = self.client.get(
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/query?start=0&end=86400&interval=0"
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Invalid query parameters")

    def test_query_sensor_data_invalid_patient(self):
        """Test querying sensor data for invalid patient."""
        response = self.client.get(
            f"/api/patients/{INVALID_UUID}/sensors/{self.sensor_2_id}/query?start=0&end=86400&interval=60"
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Patient not found")

    def test_query_sensor_data_invalid_sensor(self):
        """Test querying sensor data for invalid sensor."""
        response = self.client.get(
            f"/api/patients/{self.patient_1_id}/sensors/{INVALID_UUID}/query?start=0&end=86400&interval=60"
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
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/sync",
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
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/sync",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)

    def test_sync_sensor_data_no_data_field(self):
        """Test syncing sensor data without 'data' field."""
        response = self.client.post(
            f"/api/patients/{self.patient_1_id}/sensors/{self.sensor_1_id}/sync",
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
            f"/api/patients/{INVALID_UUID}/sensors/{self.sensor_2_id}/sync",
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
            f"/api/patients/{self.patient_1_id}/sensors/{INVALID_UUID}/sync",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data["error"], "Sensor not found")


if __name__ == "__main__":
    unittest.main()
