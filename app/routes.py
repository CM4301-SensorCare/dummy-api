import os
from flask import Blueprint, jsonify, request

from .dummy_service import DummyDataService
from .db_service import DatabaseService

main = Blueprint("main", __name__)

if os.getenv("USE_DUMMY_DATA", default="false").lower() == "true":
    # No database backend - generates random sinusoidal data for testing.
    data_service: DummyDataService = DummyDataService()
else:
    # MariaDB backend - draws directly from a localhost mariadb instance for fetching real data
    data_service: DatabaseService = DatabaseService(password=os.getenv("REMOTE_PASSWORD"))


@main.route("/")
def home():
    return jsonify({"message": "API is running"})


@main.route("/api/patients", methods=["GET"])
def get_patients():
    return jsonify(data_service.get_patients()), 200


@main.route("/api/patients/<patient_id>/alerts", methods=["GET"])
def get_patient_alerts(patient_id):
    start = request.args.get("start", type=int)
    end = request.args.get("end", type=int)

    data, error, status = data_service.get_patient_alerts(patient_id, start, end)
    if error:
        return jsonify({"error": error}), status

    return jsonify(data), status


@main.route("/api/patients/<patient_id>/sensors", methods=["GET"])
def get_patient_sensors(patient_id):
    data, error, status = data_service.get_patient_sensors(patient_id)
    if error:
        return jsonify({"error": error}), status
    return jsonify(data), status


@main.route(
    "/api/patients/<patient_id>/sensors/<sensor_id>/info", methods=["GET"]
)
def get_sensor_info(patient_id, sensor_id):
    data, error, status = data_service.get_sensor_info(patient_id, sensor_id)
    if error:
        return jsonify({"error": error}), status
    return jsonify(data), status


@main.route(
    "/api/patients/<patient_id>/sensors/<sensor_id>/query", methods=["GET"]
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
    "/api/patients/<patient_id>/sensors/<sensor_id>/sync",
    methods=["POST"],
)
def sync_sensor_data(patient_id, sensor_id):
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