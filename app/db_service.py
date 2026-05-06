import mariadb
import time
from mariadb import Connection, Cursor

from .util import *
from .services import DataService

# Duplicated from LocalHub -- it's easier to do this than to organise
# that as a local dependency.
class WrapCursor:

    def __init__(self, connection: Connection, should_auto_commit=True, **kwargs):
        self.should_auto_commit = should_auto_commit
        self.connection = connection
        self.cursor: Cursor = connection.cursor(**kwargs)

    def __enter__(self) -> Cursor:
        return self.cursor

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.should_auto_commit:
            self.connection.commit()
        self.cursor.close()
        self.connection.close()

    def commit(self):
        self.connection.commit()


class DatabaseService(DataService):

    # todo: chuck this on a proper config solution? Env variables work for now.
    def __init__(self, host="127.0.0.1", user="root", password=None, database="sensorhub"):
        self.config = {
            "host": host,
            "user": user,
            "password": password or "",
            "database": database,
        }

    def _get_connection(self):
        return mariadb.connect(**self.config)

    def get_patients(self):
        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                # Simplified: fetching all Accounts. In a production application we might filter by ResidenceMembership.is_carer
                cursor.execute("SELECT id, email AS name, '' AS address, 'normal' AS status FROM Account")
                patients = cursor.fetchall()
                return patients

        except Exception as e:
            print(f"Error: {e}")
            return []

    def get_patient_alerts(self, patient_id, start, end):
        if start is None or end is None:
            end = int(time.time())
            start = end - (3 * 24 * 60 * 60)

        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                # Map Insights to Alerts. In schema, Insights are tied to ActivityType, which is tied to Sensor and Residence.
                cursor.execute(
                    """
                    SELECT i.id, i.contents AS message, i.timestamp AS time, 'alert' AS severity, i.activity_type AS sensor
                    FROM Insight i
                    WHERE i.timestamp >= %s
                      AND i.timestamp <= %s
                    """,
                    (start, end)
                )
                alerts = cursor.fetchall()

                for alert in alerts:
                    alert["patientId"] = patient_id

                return alerts, None, 200
        except Exception as e:
            return None, str(e), 500

    def get_patient_sensors(self, patient_id):
        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                # Assuming patient_id maps to Account id, and we find their sensors via Residence
                cursor.execute(
                    """
                    SELECT s.sensor_id
                    FROM Sensor s
                             JOIN ResidenceMembership rm ON s.residence_id = rm.residence_id
                    WHERE rm.user_id = %s \
                    """,
                    (patient_id,)
                )
                sensors = cursor.fetchall()
                return {"ids": [s["sensor_id"] for s in sensors]}, None, 200

        except Exception as e:
            return None, str(e), 500

    def get_sensor_info(self, patient_id, sensor_id):
        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                cursor.execute(
                    "SELECT sensor_id, friendly_name, data_type, description FROM Sensor WHERE sensor_id = %s",
                    (sensor_id,)
                )
                sensor = cursor.fetchone()
                if sensor:
                    return sensor, None, 200
                else:
                    return None, "Sensor not found", 404
        except Exception as e:
            return None, str(e), 500

    def pair_sensor(self, residence_id, payload):
        sensor_id = payload["sensor_id"]
        friendly_name = payload["friendly_name"]
        data_type = payload["data_type"]
        encoding_type = payload["data_type"]
        description = payload["description"]
        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                cursor.execute(
                    "INSERT INTO Sensor VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (sensor_id, residence_id, friendly_name, encoding_type, data_type, description, unix_now())
                )
                return None, "Successfully Paired", 200
        except Exception as e:
            return None, str(e), 500

    def query_sensor_data(self, patient_id, sensor_id, start, end, interval, window):
        if not start or not end or not interval:
            return None, "start, end, and interval query parameters are required", 400

        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                cursor.execute(
                    """
                    SELECT start_time AS timestamp, val AS data 
                    FROM SensorData 
                    WHERE sensor_id = %s AND start_time >= %s AND start_time <= %s
                    ORDER BY start_time ASC
                    """,
                    (sensor_id, start, end)
                )
                results = cursor.fetchall()

                # Map blob val to float
                for row in results:
                    row["data"] = float(row["data"]) if row["data"] else 0.0

                # Need to get data_type
                cursor.execute(
                    "SELECT data_type FROM Sensor WHERE sensor_id = %s",
                    (sensor_id,)
                )
                sensor = cursor.fetchone()
                data_type = sensor["data_type"] if sensor else "unknown"

                # For simplicity, we just return the available data and let the frontend adapt
                return (
                    {"data": results, "interval": interval, "data_type": data_type},
                    None,
                    200,
                )
        except Exception as e:
            return None, str(e), 500

    def sync_sensor_data(self, patient_id, sensor_id, payload):
        if not payload or "data" not in payload:
            return None, "Invalid payload", 400

        try:
            with WrapCursor(self._get_connection(), dictionay=True) as cursor:
                data_to_insert = []
                for entry in payload["data"]:
                    data_to_insert.append(
                        (
                            sensor_id,
                            entry.get("start_time"),
                            entry.get("end_time"),
                            str(entry.get("data")).encode("utf-8"),
                        )
                    )

                cursor.executemany(
                    "INSERT INTO SensorData (sensor_id, start_time, end_time, val) VALUES (%s, %s, %s, %s)",
                    data_to_insert
                )

            return {"message": "Data synced successfully"}, None, 200
        except Exception as e:
            return None, str(e), 500