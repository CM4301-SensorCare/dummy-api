import os
import dotenv
import threading
from flask import Blueprint, jsonify, request
from werkzeug.local import LocalProxy

main = Blueprint("main", __name__)

# Service Selection:
# DummyDataService generates synthetic sinusoidal data for testing intuitively without real sensors.
# DatabaseService connects to a MariaDB instance to fetch persistent data.

_service_instance = None
_service_lock = threading.Lock()


def _get_data_service():
    """
    Returns the active data service instance based on the configuration.
    Currently uses DummyDataService by default.
    """
    global _service_instance
    dotenv.load_dotenv()
    if _service_instance is None:
        with _service_lock:
            if _service_instance is None:
                if os.getenv("USE_DUMMY_DATA", default="false").lower() == "true":
                    print("Using DummyDataService for data generation.")
                    from .dummy_service import DummyDataService
                    # No database backend - generates random sinusoidal data for testing.
                    _service_instance = DummyDataService(precalc_insights=True)
                else:
                    print("Using DatabaseService for real data fetching.")
                    from .db_service import DatabaseService
                    # MariaDB backend - draws directly from a localhost mariadb instance for fetching real data
                    _service_instance = DatabaseService(password=os.getenv("REMOTE_PASSWORD"))
    return _service_instance

data_service = LocalProxy(_get_data_service)


@main.route("/")
def home():
    """Health check endpoint to verify the API is running."""
    return jsonify({"message": "API is running"})


@main.route("/api/patients", methods=["GET"])
def get_patients():
    """Retrieve a list of all patients."""
    return jsonify(data_service.get_patients()), 200


@main.route("/api/patients/<patient_id>/alerts", methods=["GET"])
def get_patient_alerts(patient_id):
    """Retrieve alerts/insights for a specific patient within a time window."""
    start = request.args.get("start", type=int)
    end = request.args.get("end", type=int)

    data, error, status = data_service.get_patient_alerts(patient_id, start, end)
    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status


@main.route("/api/patients/<patient_id>/sensors", methods=["GET"])
def get_patient_sensors(patient_id):
    """Retrieve a list of available sensor IDs for a specific patient."""
    data, error, status = data_service.get_patient_sensors(patient_id)
    if error:
        return jsonify({"error": error}), status
    return jsonify(data), status


@main.route(
    "/api/patients/<patient_id>/sensors/<sensor_id>/info", methods=["GET"]
)
def get_sensor_info(patient_id, sensor_id):
    """Retrieve metadata and information for a specific sensor."""
    data, error, status = data_service.get_sensor_info(patient_id, sensor_id)
    if error:
        return jsonify({"error": error}), status
    return jsonify(data), status


@main.route(
    "/api/patients/<patient_id>/sensors/<sensor_id>/query", methods=["GET"]
)
def query_sensor_data(patient_id, sensor_id):
    """Query time-series data for a specific sensor over a given time range."""
    start = request.args.get("start", type=int)
    end = request.args.get("end", type=int)
    interval = request.args.get("interval", type=int)
    window = request.args.get("window", type=str)

    data, error, status = data_service.query_sensor_data(
        patient_id, sensor_id, start, end, interval, window
    )
    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status


@main.route(
    "/api/patients/<patient_id>/sensors/<sensor_id>/sync",
    methods=["POST"],
)
def sync_sensor_data(patient_id, sensor_id):
    """Sync/upload new sensor readings from local hub to db."""
    payload = request.get_json()
    data, error, status = data_service.sync_sensor_data(patient_id, sensor_id, payload)

    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status

@main.route(
    "/api/patients/<patient_id>/sensors/add",
    methods=["POST"],
)
def add_sensor_data(patient_id):
    payload = request.get_json()
    data, error, status = data_service.pair_sensor(patient_id, payload)

    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status