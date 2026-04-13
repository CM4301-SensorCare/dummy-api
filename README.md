# API Documentation

AI generated docs (without warranty don't @ me). Up to date as of 17/03/2026.

P.S. not sure if requirements.txt is up to date. Probably is though.

## Overview

This service exposes a small REST API for patient monitoring data.

- Base URL: `http://127.0.0.1:5000`
- Content type: `application/json`
- CORS: enabled for all origins

## Run Locally

```bash
pip install -r requirements.txt
python run.py
```

## Data Models

### Patient

```json
{
  "id": 1,
  "name": "Ms. Jones",
  "address": "13 Park Place, Cathays, Cardiff",
  "status": "warning"
}
```

### Alert

```json
{
  "id": 1,
  "patientId": 1,
  "severity": "warning",
  "sensor": "Bedroom Light Sensor",
  "message": "Bedroom light turned on at 10:28...",
  "time": "2026-03-03T10:30:00Z"
}
```

### Sensor

```json
{
  "sensor_id": 1,
  "friendly_name": "Bedroom Temperature",
  "data_type": "celsius",
  "description": "Monitors ambient temperature in the bedroom."
}
```

### Sensor Data Point

```json
{
  "timestamp": 1709462400,
  "data": 19.42
}
```

## Endpoints

### Health Check

`GET /`

Returns a simple API health response.

Response `200`:

```json
{
  "message": "API is running"
}
```

### List Patients

`GET /api/patients`

Returns all patients.

Response `200`:

```json
[
  {
    "id": 1,
    "name": "Ms. Jones",
    "address": "13 Park Place, Cathays, Cardiff",
    "status": "warning"
  }
]
```

### List Alerts for a Patient

`GET /api/patients/{patient_id}/alerts`

Returns alerts filtered by `patient_id`.

Path parameters:

- `patient_id` (integer): Patient identifier.

Response `200`:

```json
[
  {
    "id": 1,
    "patientId": 1,
    "severity": "warning",
    "sensor": "Bedroom Light Sensor",
    "message": "Bedroom light turned on at 10:28...",
    "time": "2026-03-03T10:30:00Z"
  }
]
```

Notes:

- If no alerts exist for the patient, an empty array is returned.
- This endpoint does not currently validate whether the patient exists.

### List Sensor IDs for a Patient

`GET /api/patients/{patient_id}/sensors`

Returns available sensor IDs.

Path parameters:

- `patient_id` (integer): Patient identifier.

Response `200`:

```json
{
  "ids": [1, 2, 3, 4]
}
```

Error `404`:

```json
{
  "error": "Patient not found"
}
```

### Get Sensor Metadata

`GET /api/patients/{patient_id}/sensors/{sensor_id}/info`

Returns metadata for a sensor.

Path parameters:

- `patient_id` (integer): Patient identifier.
- `sensor_id` (integer): Sensor identifier.

Response `200`:

```json
{
  "sensor_id": 1,
  "friendly_name": "Bedroom Temperature",
  "data_type": "celsius",
  "description": "Monitors ambient temperature in the bedroom."
}
```

Error `404` (patient):

```json
{
  "error": "Patient not found"
}
```

Error `404` (sensor):

```json
{
  "error": "Sensor not found"
}
```

### Query Sensor Time-Series Data

`GET /api/patients/{patient_id}/sensors/{sensor_id}/query`

Returns generated sensor readings for the given time window.

Path parameters:

- `patient_id` (integer): Patient identifier.
- `sensor_id` (integer): Sensor identifier.

Query parameters:

- `start` (integer, required): Start timestamp (Unix epoch seconds).
- `end` (integer, required): End timestamp (Unix epoch seconds).
- `interval` (integer, required): Minutes between samples.
- `window` (string, optional): Window label such as `24h` or `7d`. When this is day-based (for example `7d`), `start` is normalized to midnight (00:00:00 UTC).

Validation rules:

- `start`, `end`, and `interval` are required.
- `interval` must be greater than 0.
- `start` must be less than `end`.

Response `200`:

```json
{
  "data": [
    {"timestamp": 1709462400, "data": 19.42},
    {"timestamp": 1709466000, "data": 20.31}
  ],
  "interval": 60,
  "data_type": "celsius"
}
```

Error `400` (missing query params):

```json
{
  "error": "start, end, and interval query parameters are required"
}
```

Error `400` (invalid values):

```json
{
  "error": "Invalid query parameters"
}
```

Error `404` (patient):

```json
{
  "error": "Patient not found"
}
```

Error `404` (sensor):

```json
{
  "error": "Sensor not found"
}
```

## Sensor Data Ranges

Data in `/query` responses is generated from deterministic sinusoidal models keyed by `data_type` and the requested timestamp. Each model repeats over a daily cycle and is clipped to these ranges:

- `celsius`: `15.0` to `25.0`
- `decibels`: `30.0` to `80.0`
- `events`: `0.0` to `10.0`
- `lux`: `0.0` to `1000.0`

If a sensor type is unknown, the endpoint falls back to a generic sinusoidal model over the default range `0.0` to `100.0`.
