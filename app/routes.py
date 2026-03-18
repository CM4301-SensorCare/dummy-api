import random
from flask import Blueprint, jsonify, request
from datetime import datetime
from .testdata import patients, alerts, SENSORS

_patient_ids = {p["id"] for p in patients}
print(f"Loaded patient IDs: {_patient_ids}")
_data_ranges = {
    "celsius": (15.0, 25.0),
    "decibels": (30.0, 80.0),
    "events": (0.0, 10.0),
    "lux": (0.0, 1000.0),
}

main = Blueprint("main", __name__)


@main.route("/")
def home():
    return jsonify({"message": "API is running"})


@main.route("/api/patients", methods=["GET"])
def get_patients():
    return jsonify(patients), 200


@main.route("/api/patients/<int:patient_id>/alerts", methods=["GET"])
def get_patient_alerts(patient_id):

    patient_alerts = [alert for alert in alerts if alert["patientId"] == patient_id]

    return jsonify(patient_alerts), 200


@main.route("/api/patients/<int:patient_id>/sensors", methods=["GET"])
def get_patient_sensors(patient_id):
    if patient_id not in _patient_ids:
        return jsonify({"error": "Patient not found"}), 404
    return jsonify({"ids": [s["sensor_id"] for s in SENSORS]}), 200


@main.route(
    "/api/patients/<int:patient_id>/sensors/<int:sensor_id>/info", methods=["GET"]
)
def get_sensor_info(patient_id, sensor_id):
    if patient_id not in _patient_ids:
        return jsonify({"error": "Patient not found"}), 404
    sensor = next((s for s in SENSORS if s["sensor_id"] == sensor_id), None)
    if sensor is None:
        return jsonify({"error": "Sensor not found"}), 404
    return jsonify(sensor), 200


@main.route(
    "/api/patients/<int:patient_id>/sensors/<int:sensor_id>/query", methods=["GET"]
)
def query_sensor_data(patient_id, sensor_id):
    if patient_id not in _patient_ids:
        return jsonify({"error": "Patient not found"}), 404
    sensor = next((s for s in SENSORS if s["sensor_id"] == sensor_id), None)
    if sensor is None:
        return jsonify({"error": "Sensor not found"}), 404

    start = request.args.get("start", type=int)
    end = request.args.get("end", type=int)
    interval = request.args.get("interval", type=int)

    if start is None or end is None or interval is None:
        return (
            jsonify(
                {"error": "start, end, and interval query parameters are required"}
            ),
            400,
        )
    if interval <= 0 or start >= end:
        return jsonify({"error": "Invalid query parameters"}), 400

    data_type = sensor["data_type"]
    lo, hi = _data_ranges.get(data_type, (0.0, 100.0))
    step = interval * 60

    data = []
    ts = start
    while ts <= end:
        data.append({"timestamp": ts, "data": round(random.uniform(lo, hi), 2)})
        ts += step

    return jsonify({"data": data, "interval": interval, "data_type": data_type}), 200
