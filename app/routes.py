import threading
from flask import Blueprint, jsonify, request
from werkzeug.local import LocalProxy
from .dummy_service import DummyDataService
from .db_service import DatabaseService

main = Blueprint("main", __name__)

# Pick your poison
# DummyDataService will generate random sinusoidal data for testing.
# DatabaseService will (hypothetically) connect to MariaDB and fetch real data.

_service_instance = None
_service_lock = threading.Lock()


def _get_data_service():
    global _service_instance
    if _service_instance is None:
        with _service_lock:
            if _service_instance is None:
                _service_instance = DummyDataService()
                # _service_instance = DatabaseService()
    return _service_instance


data_service = LocalProxy(_get_data_service)


@main.route("/")
def home():
    return jsonify({"message": "API is running"})


@main.route("/api/patients", methods=["GET"])
def get_patients():
    return jsonify(data_service.get_patients()), 200


@main.route("/api/patients/<int:patient_id>/alerts", methods=["GET"])
def get_patient_alerts(patient_id):
    start = request.args.get("start", type=int)
    end = request.args.get("end", type=int)

    data, error, status = data_service.get_patient_alerts(patient_id, start, end)
    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status


@main.route("/api/patients/<int:patient_id>/sensors", methods=["GET"])
def get_patient_sensors(patient_id):
    data, error, status = data_service.get_patient_sensors(patient_id)
    if error:
        return jsonify({"error": error}), status
    return jsonify(data), status


@main.route(
    "/api/patients/<int:patient_id>/sensors/<int:sensor_id>/info", methods=["GET"]
)
def get_sensor_info(patient_id, sensor_id):
    data, error, status = data_service.get_sensor_info(patient_id, sensor_id)
    if error:
        return jsonify({"error": error}), status
    return jsonify(data), status


@main.route(
    "/api/patients/<int:patient_id>/sensors/<int:sensor_id>/query", methods=["GET"]
)
def query_sensor_data(patient_id, sensor_id):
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
    "/api/patients/<int:patient_id>/sensors/<int:sensor_id>/sync",
    methods=["POST"],
)
def sync_sensor_data(patient_id, sensor_id):
    payload = request.get_json()
    data, error, status = data_service.sync_sensor_data(patient_id, sensor_id, payload)

    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status
