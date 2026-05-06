import random
import math
import time
from .services import DataService
from .testdata import patients, SENSORS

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
    """
    Checks if a provided window string represents a day-based window 
    (e.g., '7d'). Returns True if it is a multi-day format.
    """
    if not window:
        return False
    normalized = window.strip().lower()
    if normalized == "24h":
        return False
    return normalized.endswith("d") and normalized[:-1].isdigit()


# Comment out the Patient 2 entry below to disable the long-term drift.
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
    """
    Calculates a baseline sinusoidal value for a given timestamp and sensor type,
    ensuring natural cyclic variation appropriate to the sensor data type.
    """
    # offset the data by 4 hours to make the rest period more conventional
    timestamp -= 4 * 3600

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
    """
    Applies any long-term decay or increase based on predefined metrics
    within _patient_long_term_trends to simulate gradual degradation.
    """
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
    """Adds uniform randomness into generated base sensor values for realism."""
    noise_level = _noise_levels.get(data_type, 1.0)
    return value + random.uniform(-noise_level, noise_level)


def _round_if_needed(data_type, value):
    """Rounds values corresponding to data types that fundamentally record events rather than analogues."""
    if data_type in ["events"]:
        return round(value)
    return value


def _add_integer_noise(data_type, value):
    """Injects discrete single-variable noise values to event thresholds randomly."""
    if data_type in ["events"]:
        return max(0, value + random.choice([-1, 0, 0, 0, 0, 1]))
    return value


def _clip_sensor_value(data_type, value):
    """Locks a sensor value between its acceptable minimum and maximum mathematical thresholds."""
    lo, hi = _data_ranges.get(data_type, (0.0, 100.0))
    return round(max(lo, min(hi, value)), 2)


def _get_current_sensor_value(sensor_id, patient_id, data_type):
    """Assembles all noise generation components to evaluate exactly one current timestamp value."""
    now = int(time.time())
    value = _generate_sinusoidal_value(data_type, now, sensor_id)
    value = _apply_patient_trend(patient_id, data_type, now, now, value)
    value = _apply_universal_noise(data_type, value)
    value = _add_integer_noise(data_type, value)
    return _clip_sensor_value(data_type, value)


def _get_event_count_in_window(sensor_id, patient_id, start_time, end_time):
    """
    Computes the cumulative occurrences bounded between two timestamps for
    event-based sensors (e.g. motion detection).
    """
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
    """
    Estimates the median metric representation across a 24-hour period window
    to check against threshold severity logic.
    """
    day_midpoint = day_start_timestamp + (_SECONDS_PER_DAY // 2)
    value = _generate_sinusoidal_value(data_type, day_midpoint, sensor_id)
    value = _apply_patient_trend(
        patient_id, data_type, day_midpoint, day_midpoint, value
    )
    value = _apply_universal_noise(data_type, value)
    value = _add_integer_noise(data_type, value)
    return _clip_sensor_value(data_type, value)


def _generate_alerts():
    """
    Iterates across all configured sensors within the recent 30-day window
    to populate threshold breaches into actionable patient alerts.
    """
    generated_alerts = []
    alert_id = 1
    now = int(time.time())

    days_to_check = 30
    window_start = now - (days_to_check * _SECONDS_PER_DAY)

    for patient in patients:
        patient_id = patient["id"]

        for sensor in SENSORS:
            sensor_id = sensor["sensor_id"]
            data_type = sensor["data_type"]
            friendly_name = sensor["friendly_name"]

            if data_type == "celsius":
                thresholds = _ALERT_THRESHOLDS.get("celsius", {})
                min_threshold = thresholds.get("min", 0)
                max_threshold = thresholds.get("max", 100)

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

            elif data_type == "events":
                thresholds = _ALERT_THRESHOLDS.get("events", {})
                no_activity_hours = thresholds.get("no_activity_hours", 24)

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


class DummyDataService(DataService):
    """
    Simulates a backend data layer. Generates in-memory datasets of 
    sinusoidal long-term patterns for testing scenarios.
    """
    def __init__(self, precalc_insights: bool = True, precalc_insights: bool = True):
        print(
            "Generating 3 months of static dummy data for the session. Please wait..."
        )
        self._session_start_time = int(time.time())
        self._session_start_time -= self._session_start_time % 60
        self._3_month_start = self._session_start_time - (90 * _SECONDS_PER_DAY)
        self._db_data = {}
        for patient in patients:
            pid = patient["id"]
            self._db_data[pid] = {}
            for sensor in SENSORS:
                sid = sensor["sensor_id"]
                data_type = sensor["data_type"]
                minute_data = {}
                ts = self._3_month_start
                while ts <= self._session_start_time:
                    value = _generate_sinusoidal_value(data_type, ts, sid)
                    value = _apply_patient_trend(
                        pid, data_type, ts, self._session_start_time, value
                    )
                    value = _apply_universal_noise(data_type, value)
                    value = _add_integer_noise(data_type, value)
                    value = _round_if_needed(data_type, value)
                    minute_data[ts] = _clip_sensor_value(data_type, value)
                    ts += 60
                self._db_data[pid][sid] = minute_data

        self._alerts_cache = {}
        self._alerts_last_generated = {}

        self._precalced_7d = {}
        self._precalced_30d = {}

        if precalc_insights:
            if precalc_insights:
            print("Pre-calculating 7-day and 30-day insights for all patients...")
                from .anomaly_insight.api import generate_insights

                end_time = self._session_start_time
                for patient in patients:
                    pid = patient["id"]

                    payload_7d, _, _ = self.generate_patient_dataset(
                        pid, end_time - (37 * _SECONDS_PER_DAY), end_time, 60
                    )
                    alerts_7d = generate_insights(
                    
                    payload_7d, pid, end_time, analysis_days=7
                
                )
                    self._precalced_7d[pid] = alerts_7d

                    payload_30d, _, _ = self.generate_patient_dataset(
                        pid, end_time - (60 * _SECONDS_PER_DAY), end_time, 60
                    )
                    alerts_30d = generate_insights(
                    
                    payload_30d, pid, end_time, analysis_days=30
                
                )
                    self._precalced_30d[pid] = alerts_30d

                print("Finished pre-calculating insights.")

    def get_patients(self):
        """Returns the fully managed list of dummy patient dictionaries."""
        return patients

    def generate_patient_dataset(
        self,
        patient_id,
        start,
        end,
        interval,
        window=None,
    ):
        """
        Generate a fixed dataset for all sensors belonging to a patient.

        This is intended for offline testing, where the same generated baseline
        can be saved and reused before injecting scenario-specific anomalies.
        """
        if not hasattr(self, "_dataset_cache"):
            self._dataset_cache = {}

        # Round times to the nearest 5 minutes
        r_start = start - (start % 300) if start else start
        r_end = end - (end % 300) if end else end
        cache_key = (patient_id, r_start, r_end, interval, window)
        if cache_key in self._dataset_cache:
            return self._dataset_cache[cache_key], None, 200

        sensors_response, error, status = self.get_patient_sensors(patient_id)
        if error:
            return None, error, status

        sensors_payload = []

        for sensor_id in sensors_response["ids"]:
            sensor_info, error, status = self.get_sensor_info(patient_id, sensor_id)
            if error:
                return None, error, status

            sensor_data, error, status = self.query_sensor_data(
                patient_id=patient_id,
                sensor_id=sensor_id,
                start=start,
                end=end,
                interval=interval,
                window=window,
            )
            if error:
                return None, error, status

            sensors_payload.append(
                {
                    "sensor_id": sensor_id,
                    "friendly_name": sensor_info.get("friendly_name"),
                    "data_type": sensor_info.get("data_type"),
                    "description": sensor_info.get("description"),
                    "interval": sensor_data.get("interval"),
                    "data": sensor_data.get("data", []),
                }
            )

        res = {
            "patient_id": patient_id,
            "start_ts": start,
            "end_ts": end,
            "interval_minutes": interval,
            "sensors": sensors_payload,
        }
        self._dataset_cache[cache_key] = res
        return res, None, 200

    def get_patient_alerts(self, patient_id, start, end):
        """
        Retrieves the precalculated insights and alerts generated for the user
        """
        if patient_id not in _patient_ids:
            return None, "Patient not found", 404

        if start is None or end is None:
            duration = 7 * _SECONDS_PER_DAY
        else:
            duration = end - start

        if duration > 7 * _SECONDS_PER_DAY:
            alerts = getattr(self, "_precalced_30d", {}).get(patient_id, [])
        else:
            alerts = getattr(self, "_precalced_7d", {}).get(patient_id, [])

        return alerts, None, 200

    def get_patient_sensors(self, patient_id):
        """Fetches the available sensors attached to the selected dummy patient."""
        if patient_id not in _patient_ids:
            return None, "Patient not found", 404
        return {"ids": [s["sensor_id"] for s in SENSORS]}, None, 200

    def get_sensor_info(self, patient_id, sensor_id):
        """Returns the metadata attributes (friendly names, threshold details, data types) of a sensor."""
        if patient_id not in _patient_ids:
            return None, "Patient not found", 404
        sensor = next((s for s in SENSORS if s["sensor_id"] == sensor_id), None)
        if sensor is None:
            return None, "Sensor not found", 404
        return sensor, None, 200

    def query_sensor_data(self, patient_id, sensor_id, start, end, interval, window):
        """
        Returns the mocked sensor values over a specified timeframe window.
        """
        if not hasattr(self, "_sensor_cache"):
            self._sensor_cache = {}

        # Round times to the nearest 5 minutes so rapid session queries hit the same cache
        r_start = start - (start % 300) if start else start
        r_end = end - (end % 300) if end else end
        cache_key = (patient_id, sensor_id, r_start, r_end, interval, window)
        if cache_key in self._sensor_cache:
            return self._sensor_cache[cache_key], None, 200

        if patient_id not in _patient_ids:
            return None, "Patient not found", 404
        sensor = next((s for s in SENSORS if s["sensor_id"] == sensor_id), None)
        if sensor is None:
            return None, "Sensor not found", 404

        if start is None or end is None or interval is None:
            return None, "start, end, and interval query parameters are required", 400
        if interval <= 0 or start >= end:
            return None, "Invalid query parameters", 400

        if _is_day_window(window):
            start -= start % _SECONDS_PER_DAY

        data_type = sensor["data_type"]
        step = interval * 60

        data = []
        ts = start
        while ts < end:
            # align to 60 boundary
            lookup_ts = ts - (ts % 60)
            if (
                patient_id in self._db_data
                and sensor_id in self._db_data[patient_id]
                and lookup_ts in self._db_data[patient_id][sensor_id]
            ):
                value = self._db_data[patient_id][sensor_id][lookup_ts]
            else:
                value = _generate_sinusoidal_value(data_type, ts, sensor_id)
                value = _apply_patient_trend(patient_id, data_type, ts, end, value)
                value = _apply_universal_noise(data_type, value)
                value = _add_integer_noise(data_type, value)
                value = _round_if_needed(data_type, value)
                value = _clip_sensor_value(data_type, value)

            data.append(
                {
                    "timestamp": ts,
                    "data": value,
                }
            )
            ts += step

        res = {"data": data, "interval": interval, "data_type": data_type}
        self._sensor_cache[cache_key] = res
        return res, None, 200

    def sync_sensor_data(self, patient_id, sensor_id, payload):
        """
        Receives a stream input of external sensor parameters payload.
        
        This is a placeholder for the pending mariadb and sensor integration.
        """
        if patient_id not in _patient_ids:
            return None, "Patient not found", 404
        sensor = next((s for s in SENSORS if s["sensor_id"] == sensor_id), None)
        if sensor is None:
            return None, "Sensor not found", 404

        if not payload or "data" not in payload:
            return None, "Invalid payload", 400

        print(f"Received data sync for patient {patient_id}, sensor {sensor_id}:")
        for entry in payload["data"]:
            print(entry)

        return {"message": "Data synced successfully"}, None, 200
