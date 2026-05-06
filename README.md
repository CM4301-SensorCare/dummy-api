# API Documentation

This service exposes a REST API for reading and syncing patient monitoring data.

- Base URL: `http://127.0.0.1:5000`
- Content type: `application/json`
- CORS: Enabled for all origins
---
> Note: Unfortunately our terminology has been slightly inconsistent across the project. A "patient" in the API refers to who is otherwise referred to as a "resident". This is simply a person in care.

## Prerequisites

- [Python 3.8+](https://www.python.org/downloads/)
- Optional: MariaDB/MySQL (if you plan to use the database backend instead of the dummy in-memory backend).

## Environment Variables:

First, determine the data source you would like to use & configure accordingly.

### Running with a MariaDB instance?
Either set your environment variables or create a .env file with the following set:

```
REMOTE_PASSWORD=...
USE_DUMMY_DATA=false
```

After these are set, ensure your MariaDB instance has a database named `sensorhub`. You'll need to configure a login for the user `root` as well with the password set in `REMOTE_PASSWORD`. From testing, empty passwords prevent the database from being written to.

### Running with Generated Data?

Set your environment variables or create a .env file with the following set:

```
USE_DUMMY_DATA=true
```


## Installation & Running

I recommend using a Python virtual environment to install dependencies:

```bash
# 1. Create a virtual environment
python3 -m venv venv

# 2. Activate it
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

## Running the API

Once dependencies are installed, you can start the development server:

```bash
python3 run.py
```
The server will start at `http://127.0.0.1:5000`.

## Testing

The API includes a test suite covering all endpoints, using the Python `unittest` framework. To run the tests, execute:

```bash
python3 -m unittest test_app.py
```
Or simply:
```bash
python3 test_app.py
```

## Backend Configuration

The API supports two data backends, allowing you to run it with or without a real database.

1. **DummyDataService (Default)**: Uses an in-memory simulation that mathematically generates deterministic sensor data, alerts, and patient information on the fly. No database setup is required.
2. **DatabaseService**: Connects to a real MariaDB/MySQL database (`monitoring` schema). To switch to this mode, edit `app/routes.py` and replace `DummyDataService()` with `DatabaseService()`.

## Database Population (Optional)

If you have switched the backend service to use the real database (`DatabaseService` instead of `DummyDataService`), you can quickly seed your local MariaDB instance with mock data:

```bash
# Ensure your MariaDB instance is running locally with a 'monitoring' schema.
python3 populate_db.py
```

This will log into MariaDB (`localhost`, `root`, `password` by default) and populate 3 months of historical sensor data, users, and dummy alert insights. It is entirely optional and only needed if you aren't using the default in-memory simulator.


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
  "time": 1711100000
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

Query parameters (optional):
- `start` (integer): Start timestamp (Unix epoch seconds). Default is 3 days ago.
- `end` (integer): End timestamp (Unix epoch seconds). Default is now.

Response `200`:

```json
[
  {
    "id": 1,
    "patientId": 1,
    "severity": "warning",
    "sensor": "Bedroom Light Sensor",
    "message": "Bedroom light turned on at 10:28...",
    "time": 1711100000
  }
]
```

Error `404` (patient):

```json
{
  "error": "Patient not found"
}
```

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

Error `404` (patient/sensor):

```json
{
  "error": "Patient not found"
}
```

### Query Sensor Time-Series Data

`GET /api/patients/{patient_id}/sensors/{sensor_id}/query`

Returns sensor readings for the given time window.

Path parameters:
- `patient_id` (integer): Patient identifier.
- `sensor_id` (integer): Sensor identifier.

Query parameters:
- `start` (integer, required): Start timestamp (Unix epoch seconds).
- `end` (integer, required): End timestamp (Unix epoch seconds).
- `interval` (integer, required): Minutes between samples.
- `window` (string, optional): Window label such as `24h` or `7d`. When this is day-based (for example `7d`), `start` is normalized to midnight.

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

Error `400` (missing query params or invalid values):

```json
{
  "error": "start, end, and interval query parameters are required"
}
```

Error `404` (patient/sensor):

```json
{
  "error": "Patient not found"
}
```

### Sync Sensor Data

`POST /api/patients/{patient_id}/sensors/{sensor_id}/sync`

Syncs a batch of timestamped sensor readings for a given patient and sensor id.

Path parameters:
- `patient_id` (integer): Patient identifier.
- `sensor_id` (integer): Sensor identifier.

Request Body:

```json
{
    "data": [
        {
            "start_time": 1709462400,
            "end_time": 1709466000,
            "data": 19.42
        }
    ]
}
```

Response `200`:

```json
{
  "message": "Data synced successfully"
}
```

Error `400` (invalid payload):

```json
{
  "error": "Invalid payload"
}
```

Error `404` (patient/sensor):

```json
{
  "error": "Sensor not found"
}
```
