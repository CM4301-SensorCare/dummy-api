import random
import math
import time
from flask import Blueprint, jsonify, request
from .testdata import patients, alerts, SENSORS

_patient_ids = {p["id"] for p in patients}
print(f"Loaded patient IDs: {_patient_ids}")
_data_ranges = {
    "celsius": (3.0, 25.0),
    "decibels": (10.0, 80.0),
    "events": (0.0, 15.0),
    "lux": (0.0, 1000.0),
}

_SECONDS_PER_DAY = 24 * 60 * 60


def _is_day_window(window):
    if not window:
        return False
    normalized = window.strip().lower()
    if normalized == "24h":
        return False
    return normalized.endswith("d") and normalized[:-1].isdigit()


# Comment out the Mr Smith entry below to disable the long-term drift.
_patient_long_term_trends = {
    2: {
        "decibels": {
            "start": 12 * _SECONDS_PER_DAY,
            "end": 0,
            "drop_fraction": 0.25,
        },
        "celsius": {
            "start": 10 * _SECONDS_PER_DAY,
            "end": 0,
            "drop_fraction": 0.5,
        },
        "events": {
            "start": 15 * _SECONDS_PER_DAY,
            "end": 0,
            "drop_fraction": 0.40,
        },
    },
}

_noise_levels = {
    "celsius": 0.2,
    "decibels": 1.2,
    "events": 0.35,
    "lux": 18.0,
}

_sensor_models = {
    "celsius": {
        "baseline": 19.5,
        "amplitude": 3.0,
        "period": _SECONDS_PER_DAY,
        "harmonics": ((0.9, _SECONDS_PER_DAY / 2, math.pi / 3),),
        "phase": -math.pi / 2,
    },
    "decibels": {
        "baseline": 54.0,
        "amplitude": 11.0,
        "period": _SECONDS_PER_DAY,
        "harmonics": ((0.35, _SECONDS_PER_DAY / 2, math.pi / 6),),
        "phase": -math.pi / 3,
    },
    "events": {
        "baseline": 6.0,
        "amplitude": 6,
        "period": _SECONDS_PER_DAY,
        "harmonics": ((0.55, 8 * 60 * 60, math.pi / 5),),
        "phase": -math.pi / 2,
    },
    "lux": {
        "baseline": 500.0,
        "amplitude": 380.0,
        "period": _SECONDS_PER_DAY,
        "harmonics": ((0.18, _SECONDS_PER_DAY / 2, math.pi / 4),),
        "phase": -math.pi / 2,
    },
}

# Configurable alert thresholds
_ALERT_THRESHOLDS = {
    "celsius": {
        "min": 15.0,
        "max": 35.0,
    },
    "events": {
        "no_activity_hours": 24,
    },
}


def _generate_sinusoidal_value(data_type, timestamp, sensor_id):
    lo, hi = _data_ranges.get(data_type, (0.0, 100.0))
    model = _sensor_models.get(
        data_type,
        {
            "baseline": (lo + hi) / 2,
            "amplitude": (hi - lo) / 4,
            "period": _SECONDS_PER_DAY,
            "harmonics": (),
            "phase": 0.0,
        },
    )

    cycle_position = timestamp / model["period"]
    sensor_phase = sensor_id * 0.37
    value = model["baseline"]

    value += model["amplitude"] * math.sin(
        2 * math.pi * cycle_position + model["phase"] + sensor_phase
    )

    for weight, harmonic_period, harmonic_phase in model["harmonics"]:
        value += (
            weight
            * model["amplitude"]
            * math.sin(
                2 * math.pi * timestamp / harmonic_period
                + harmonic_phase
                + sensor_phase / 2
            )
        )

    return value


def _apply_patient_trend(patient_id, data_type, timestamp, query_end_timestamp, value):
    trend = _patient_long_term_trends.get(patient_id, {}).get(data_type)
    if trend is None:
        return value

    trend_start = query_end_timestamp - trend["start"]
    trend_end = query_end_timestamp - trend.get("end", 0)

    if timestamp < trend_start or timestamp > trend_end:
        return value

    window_duration = trend_end - trend_start
    if window_duration <= 0:
        return value

    progress = (timestamp - trend_start) / window_duration
    smooth_progress = progress * progress * (3.0 - 2.0 * progress)
    drop_fraction = trend.get("drop_fraction", 0.0) * smooth_progress
    return value * (1.0 - drop_fraction)


def _apply_universal_noise(data_type, value):
    noise_level = _noise_levels.get(data_type, 1.0)
    return value + random.uniform(-noise_level, noise_level)


def _round_if_needed(data_type, value):
    if data_type in ["events"]:
        return round(value)
    return value


def _add_integer_noise(data_type, value):
    if data_type in ["events"]:
        return max(0, value + random.choice([-1, 0, 0, 0, 0, 1]))
    return value


def _clip_sensor_value(data_type, value):
    lo, hi = _data_ranges.get(data_type, (0.0, 100.0))
    return round(max(lo, min(hi, value)), 2)


def _get_current_sensor_value(sensor_id, patient_id, data_type):
    """Get the current simulated sensor reading at the given time."""
    now = int(time.time())
    value = _generate_sinusoidal_value(data_type, now, sensor_id)
    value = _apply_patient_trend(patient_id, data_type, now, now, value)
    value = _apply_universal_noise(data_type, value)
    value = _add_integer_noise(data_type, value)
    return _clip_sensor_value(data_type, value)


def _get_event_count_in_window(sensor_id, patient_id, start_time, end_time):
    """Count events in a time window for a motion sensor."""
    event_count = 0
    step = 60 * 60  # Check hourly
    ts = start_time
    while ts <= end_time:
        value = _generate_sinusoidal_value("events", ts, sensor_id)
        value = _apply_patient_trend(patient_id, "events", ts, end_time, value)
        value = _apply_universal_noise("events", value)
        value = _add_integer_noise("events", value)
        value = _round_if_needed("events", value)
        if value > 0:
            event_count += int(value)
        ts += step
    return event_count


def _get_sensor_value_for_day(sensor_id, patient_id, data_type, day_start_timestamp):
    """Get a representative sensor value for a specific day (midpoint of the day)."""
    day_midpoint = day_start_timestamp + (_SECONDS_PER_DAY // 2)
    value = _generate_sinusoidal_value(data_type, day_midpoint, sensor_id)
    value = _apply_patient_trend(
        patient_id, data_type, day_midpoint, day_midpoint, value
    )
    value = _apply_universal_noise(data_type, value)
    value = _add_integer_noise(data_type, value)
    return _clip_sensor_value(data_type, value)


def _generate_alerts():
    """Generate threshold-based alerts for temperature and motion sensors.

    Alerts are generated for each day that a threshold is violated, looking back
    over a 30-day window.
    """
    generated_alerts = []
    alert_id = 1
    now = int(time.time())

    # Look back 30 days
    days_to_check = 30
    window_start = now - (days_to_check * _SECONDS_PER_DAY)

    for patient in patients:
        patient_id = patient["id"]

        for sensor in SENSORS:
            sensor_id = sensor["sensor_id"]
            data_type = sensor["data_type"]
            friendly_name = sensor["friendly_name"]

            # Temperature threshold alerts - check each day
            if data_type == "celsius":
                thresholds = _ALERT_THRESHOLDS.get("celsius", {})
                min_threshold = thresholds.get("min", 0)
                max_threshold = thresholds.get("max", 100)

                # Check each day in the window
                day_ts = (window_start // _SECONDS_PER_DAY) * _SECONDS_PER_DAY
                while day_ts <= now:
                    value = _get_sensor_value_for_day(
                        sensor_id, patient_id, data_type, day_ts
                    )

                    if value < min_threshold:
                        alert = {
                            "id": alert_id,
                            "patientId": patient_id,
                            "severity": "alert",
                            "sensor": friendly_name,
                            "message": f"{friendly_name} below {min_threshold}°C (was {value}°C)",
                            "time": day_ts + _SECONDS_PER_DAY // 2,
                        }
                        generated_alerts.append(alert)
                        alert_id += 1
                    elif value > max_threshold:
                        alert = {
                            "id": alert_id,
                            "patientId": patient_id,
                            "severity": "alert",
                            "sensor": friendly_name,
                            "message": f"{friendly_name} above {max_threshold}°C (was {value}°C)",
                            "time": day_ts + _SECONDS_PER_DAY // 2,
                        }
                        generated_alerts.append(alert)
                        alert_id += 1

                    day_ts += _SECONDS_PER_DAY

            # Motion event threshold alerts - check each day
            elif data_type == "events":
                thresholds = _ALERT_THRESHOLDS.get("events", {})
                no_activity_hours = thresholds.get("no_activity_hours", 24)

                # Check each day in the window
                day_ts = (window_start // _SECONDS_PER_DAY) * _SECONDS_PER_DAY
                while day_ts <= now:
                    day_start = day_ts
                    day_end = day_ts + _SECONDS_PER_DAY

                    event_count = _get_event_count_in_window(
                        sensor_id, patient_id, day_start, day_end
                    )

                    if event_count == 0:
                        alert = {
                            "id": alert_id,
                            "patientId": patient_id,
                            "severity": "warning",
                            "sensor": friendly_name,
                            "message": f"No movement detected in {friendly_name} for {no_activity_hours} hours",
                            "time": day_ts + _SECONDS_PER_DAY // 2,
                        }
                        generated_alerts.append(alert)
                        alert_id += 1

                    day_ts += _SECONDS_PER_DAY

    return generated_alerts


main = Blueprint("main", __name__)


@main.route("/")
def home():
    return jsonify({"message": "API is running"})


@main.route("/api/patients", methods=["GET"])
def get_patients():
    return jsonify(patients), 200


@main.route("/api/patients/<int:patient_id>/alerts", methods=["GET"])
def get_patient_alerts(patient_id):
    if patient_id not in _patient_ids:
        return jsonify({"error": "Patient not found"}), 404

    start = request.args.get("start", type=int)
    end = request.args.get("end", type=int)

    # If no parameters provided, default to last 3 days
    if start is None or end is None:
        end = int(time.time())
        start = end - (3 * _SECONDS_PER_DAY)

    # Generate alerts based on current thresholds
    generated_alerts = _generate_alerts()

    # Filter alerts by patient and time range
    patient_alerts = [
        alert
        for alert in generated_alerts
        if alert["patientId"] == patient_id and start <= alert.get("time", 0) <= end
    ]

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
    window = request.args.get("window", type=str)

    if start is None or end is None or interval is None:
        return (
            jsonify(
                {"error": "start, end, and interval query parameters are required"}
            ),
            400,
        )
    if interval <= 0 or start >= end:
        return jsonify({"error": "Invalid query parameters"}), 400

    if _is_day_window(window):
        start -= start % _SECONDS_PER_DAY

    data_type = sensor["data_type"]
    step = interval * 60

    data = []
    ts = start
    while ts <= end:
        value = _generate_sinusoidal_value(data_type, ts, sensor_id)
        value = _apply_patient_trend(patient_id, data_type, ts, end, value)
        value = _apply_universal_noise(data_type, value)
        value = _add_integer_noise(data_type, value)
        value = _round_if_needed(data_type, value)
        data.append(
            {
                "timestamp": ts + (5 * 60 * 60),
                "data": _clip_sensor_value(data_type, value),
            }
        )
        ts += step
    print(data)
    return jsonify({"data": data, "interval": interval, "data_type": data_type}), 200


# POST /patients/:id/sensor/:sensor_id/sync
# Take a batch of timestamped sensor readings and commit them to an imaginary db
#
# {
#     "data": [
#         {
#             "start_time": int,
#             "end_time": int,
#             "data": float
#         }
#     ]
# }
@main.route(
    "/api/patients/<int:patient_id>/sensors/<int:sensor_id>/sync",
    methods=["POST"],
)
def sync_sensor_data(patient_id, sensor_id):
    if patient_id not in _patient_ids:
        return jsonify({"error": "Patient not found"}), 404
    sensor = next((s for s in SENSORS if s["sensor_id"] == sensor_id), None)
    if sensor is None:
        return jsonify({"error": "Sensor not found"}), 404

    payload = request.get_json()
    if not payload or "data" not in payload:
        return jsonify({"error": "Invalid payload"}), 400

    # Here we would normally process and store the data in a database
    # For this mock implementation, we'll just print it to the console
    print(f"Received data sync for patient {patient_id}, sensor {sensor_id}:")
    for entry in payload["data"]:
        print(entry)

    return jsonify({"message": "Data synced successfully"}), 200
