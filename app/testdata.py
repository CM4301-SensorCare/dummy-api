patients = [
    {
        "id": 1,
        "name": "Ms. Jones",
        "address": "13 Park Place, Cathays, Cardiff",
        "status": "warning",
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
        "severity": "info",
        "sensor": "Bedroom Light Sensor",
        "message": "Bedroom light turned on at 11:30 AM today, which is 2 hours later than usual.",
        "time": "2026-03-03T10:30:00Z",
    },
    {
        "id": 2,
        "patientId": 1,
        "severity": "alert",
        "sensor": "Kitchen Temperature Sensor",
        "message": "Kitchen temperature dropped below 10°C at 4:00 AM today, which is is below the safe threshold.",
        "time": "2026-03-03T04:00:00Z",
    },
]

SENSORS = [
    {
        "sensor_id": 1,
        "friendly_name": "Bedroom Temperature",
        "data_type": "celsius",
        "description": "Monitors ambient temperature in the bedroom.",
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
