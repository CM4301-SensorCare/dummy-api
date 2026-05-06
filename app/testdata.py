patients = [
    {
        "id": 1,
        "name": "Ms. Jones",
        "address": "13 Park Place, Cathays, Cardiff",
        "status": "informational",
    },
    {
        "id": 2,
        "name": "Mr. Smith",
        "address": "22 Queen Street, Cardiff",
        "status": "informational",
    },
]

alerts = [
    # Alerts are now generated dynamically based on thresholds
    # See routes.py _generate_alerts() and _ALERT_THRESHOLDS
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
