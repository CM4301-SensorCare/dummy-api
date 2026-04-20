import sys
import os
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "anomaly_insight"))

from feature_extractor import FeatureExtractor
from short_term_detector import ShortTermAnomalyDetector
from sustained_daily_detector import SustainedDailyAnomalyDetector, SustainedRule
from insight_generator import InsightGenerator, build_sensor_insight_inputs

NAMESPACE = uuid.UUID("12345678-1234-5678-1234-567812345678")

def make_sensor_uuid(sensor_id):
    return str(uuid.uuid5(NAMESPACE, f"sensor-{sensor_id}"))

def make_residence_uuid(patient_id):
    return str(uuid.uuid5(NAMESPACE, f"residence-{patient_id}"))

def infer_encoding_type(data_type):
    if data_type == "events":
        return "event_count"
    return "numeric"

def build_activity_types():
    return [
        {"id": "bedroom_environment", "description": "Bedroom temperature and light conditions."},
        {"id": "living_room_activity", "description": "Activity or sound changes in the living room."},
        {"id": "hallway_movement", "description": "Movement through the hallway."},
    ]

def choose_activity_type(sensor):
    friendly_name = sensor.get("friendly_name", "").lower()
    data_type = sensor.get("data_type", "").lower()
    if "bedroom" in friendly_name:
        return "bedroom_environment"
    if "living room" in friendly_name or data_type == "decibels":
        return "living_room_activity"
    if "hallway" in friendly_name or data_type == "events":
        return "hallway_movement"
    return "living_room_activity"

def convert_to_database_rows(payload, patient_id):
    residence_id = make_residence_uuid(patient_id)
    sensor_rows, sensor_data_rows, activity_sensor_rows = [], [], []
    next_sensor_data_id = 1

    for sensor in payload["sensors"]:
        sensor_uuid = make_sensor_uuid(sensor["sensor_id"])
        sensor_rows.append({
            "sensor_id": sensor_uuid,
            "friendly_name": sensor["friendly_name"],
            "encoding_type": infer_encoding_type(sensor["data_type"]),
            "data_type": sensor["data_type"],
            "residence_id": residence_id,
            "description": sensor.get("description", ""),
        })
        activity_sensor_rows.append({
            "activity_type": choose_activity_type(sensor),
            "sensor_id": sensor_uuid,
        })
        interval_seconds = int(sensor.get("interval", 1)) * 60
        for reading in sensor.get("data", []):
            start_time = int(reading["timestamp"])
            sensor_data_rows.append({
                "id": next_sensor_data_id,
                "sensor_id": sensor_uuid,
                "start_time": start_time,
                "end_time": start_time + interval_seconds,
                "val": reading["data"],
            })
            next_sensor_data_id += 1
            
    return {
        "Sensor": sensor_rows,
        "SensorData": sensor_data_rows,
        "ActivityType": build_activity_types(),
        "ActivitySensor": activity_sensor_rows,
    }

def generate_insights_for_alerts(payload, patient_id, end_time):
    db_shaped = convert_to_database_rows(payload, patient_id)
    
    if not db_shaped["SensorData"]:
        return []

    extractor = FeatureExtractor(
        min_daily_completeness=0.8,
        min_hourly_completeness=0.75,
        complete_windows_only=False, # We don't care about complete windows here
    )
    detector = ShortTermAnomalyDetector()
    sustained_detector = SustainedDailyAnomalyDetector()
    insight_generator = InsightGenerator()

    hourly_features, daily_features = extractor.build_features(
        sensors=db_shaped["Sensor"],
        sensor_data=db_shaped["SensorData"],
        activity_types=db_shaped["ActivityType"],
        activity_sensors=db_shaped["ActivitySensor"],
        interval_mins=60,
    )

    hourly_anomalies, daily_anomalies = detector.detect_short_term_anomalies(
        hourly_features=hourly_features,
        daily_features=daily_features
    )

    grouped_hourly_anomalies = detector.summarise_anomaly_hours(hourly_anomalies)
    grouped_daily_anomalies = detector.summarise_anomaly_days(daily_anomalies)

    sustained_daily_anomalies = sustained_detector.detect(
        daily_anomalies=daily_anomalies,
        rules=[SustainedRule(lookback_days=7, min_anomalous_days=3)],
    )  
    
    sensor_insight_inputs = build_sensor_insight_inputs(
        grouped_hourly=grouped_hourly_anomalies,
        grouped_daily_anomalies=grouped_daily_anomalies,
        sustained_daily_anomalies=sustained_daily_anomalies,
        rolling_shift_results="", 
    )

    alerts = []
    alert_id = 1
    for r in sensor_insight_inputs:
        try:
            insight = insight_generator.generate_insight(r)
            if insight and insight.strip() and insight != "All sensors appear stable.":
                alerts.append({
                    "id": alert_id,
                    "patientId": int(patient_id),
                    "severity": "alert",
                    "sensor": r["friendly_name"],
                    "message": insight,
                    "time": int(end_time),
                })
                alert_id += 1
        except Exception as e:
            pass

    return alerts
