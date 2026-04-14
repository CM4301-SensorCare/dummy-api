patients = [
    {
        "id": 1,
        "name": "Ms. Jones",
        "address": "13 Park Place, Cathays, Cardiff",
        "status": "ok",
    },
    {
        "id": 2,
        "name": "Mr. Smith",
        "address": "22 Queen Street, Cardiff",
        "status": "ok",
    },
]

alerts = [
    {
        "id": 1,
        "patientId": 1,
        "severity": "warning",
        "sensor": "Bedroom Temperature",
        "message": "Temperature exceeded warning threshold",
        "time": 1776177069,
    },
    {
        "id": 2,
        "patientId": 2,
        "severity": "warning",
        "sensor": "Hallway Motion",
        "message": "Motion decreased by 30% over the past week",
        "time": 1776177069,
    },
    {
        "id": 3,
        "patientId": 2,
        "severity": "warning",
        "sensor": "Living Room Sound",
        "message": "Ambient noise levels decreased by 25% over the past week",
        "time": 1776177069,
    },
    {
        "id": 4,
        "patientId": 1,
        "severity": "alert",
        "sensor": "Bedroom Light",
        "message": "Unusual lighting pattern detected",
        "time": 1776177069,
    },
]

SENSORS = [
    {
        "sensor_id": 1,
        "friendly_name": "Bedroom Temperature",
        "data_type": "celsius",
        "description": "Monitors ambient temperature in the bedroom.",
        "thresholds": {
            "description": "Safety thresholds for bedroom temperature",
            "warning": {"min": 10.0, "max": 28.0},
            "alert": {"min": 5.0, "max": 34.0},
        },
    },
    {
        "sensor_id": 2,
        "friendly_name": "Living Room Sound",
        "data_type": "decibels",
        "description": "Monitors ambient sound levels in the living room.",
    },
    {
        "sensor_id": 3,
        "friendly_name": "Hallway Motion",
        "data_type": "events",
        "description": "Detects motion events in the hallway.",
    },
    {
        "sensor_id": 4,
        "friendly_name": "Bedroom Light",
        "data_type": "lux",
        "description": "Monitors light levels in the bedroom.",
    },
]
