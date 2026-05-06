try:
    import mariadb
except ImportError:
    print("mariadb module not found. Please install it using 'pip install mariadb'")
    exit(1)
import os
import time
import random
import dotenv

from test_app import RESIDENCE_UUID, DUMMY_RESIDENT_UUID, DUMMY_SENSOR_1_UUID, DUMMY_SENSOR_2_UUID

dotenv.load_dotenv()

# Database config
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": os.getenv("REMOTE_PASSWORD") or "",  # Modify for production usage
    "database": "sensorhub"
}


SENSORS = [
    (DUMMY_SENSOR_1_UUID, "Bedroom Temp", "float", "celsius", RESIDENCE_UUID, "Temp sensor"),
    (DUMMY_SENSOR_2_UUID, "Living Room Noise", "float", "decibels", RESIDENCE_UUID, "Noise sensor")
]

def populate(n_months=3):
    try:
        conn = mariadb.connect(**DB_CONFIG)
        cursor = conn.cursor()

        print(f"Connected to database. Populating data for {n_months} months...")
        
        # 1. Create a Residence
        cursor.execute("INSERT INTO Residence (id, placeholder) VALUES (%s, %s)", 
                       (RESIDENCE_UUID, b'My Residence'))

        # 2. Create an Account (Patient)
        account_id = DUMMY_RESIDENT_UUID  # Forcing "1" so the API matches expectations easily
        cursor.execute("INSERT INTO Account (id, email, auth_details) VALUES (%s, %s, %s)", 
                       (account_id, 'patient_one@example.com', b'auth'))

        # 3. Create ResidenceMembership
        cursor.execute("INSERT INTO ResidenceMembership (residence_id, user_id, is_carer) VALUES (%s, %s, %s)", 
                       (RESIDENCE_UUID, account_id, False))

        # 4. Create Sensors
        insert_sensor = """
            INSERT INTO Sensor 
            (sensor_id, friendly_name, encoding_type, data_type, residence_id, description) 
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.executemany(insert_sensor, SENSORS)

        # 5. Populate Data for N months
        now = int(time.time())
        seconds_in_month = 30 * 24 * 60 * 60
        start_time = now - (n_months * seconds_in_month)
        
        print(f"Generating sensor data... (from {start_time} to {now})")
        
        data_to_insert = []
        current_time = start_time
        
        insert_data = """
            INSERT INTO SensorData 
            (sensor_id, start_time, end_time, val) 
            VALUES (%s, %s, %s, %s)
        """
        
        # Adding 1 point per hour per sensor to not overload DB
        step = 3600
        while current_time < now:
            for s_id, s_name, _, s_type, _, _ in SENSORS:
                if s_type == 'celsius':
                    val = 20.0 + (random.random() * 5)
                else:
                    val = 40.0 + (random.random() * 20)
                    
                data_to_insert.append((
                    s_id,
                    current_time,
                    current_time + step,
                    str(round(val, 2)).encode('utf-8')
                ))
                
            current_time += step
                
            # Batch inserts to reduce memory footprint
            if len(data_to_insert) >= 1000:
                cursor.executemany(insert_data, data_to_insert)
                data_to_insert.clear()

        # Insert remainder
        if data_to_insert:
            cursor.executemany(insert_data, data_to_insert)

        # 6. Activity Types and Insights (Alerts)
        cursor.execute("INSERT INTO ActivityType (id, description) VALUES (%s, %s)", 
                       ("high_temp", "Abnormal Temperature"))
                       
        cursor.execute("INSERT INTO ActivitySensor (activity_type, sensor_id) VALUES (%s, %s)", 
                       ("high_temp", "1"))
        
        insert_insight = """
            INSERT INTO Insight 
            (id, activity_type, is_generative, contents, associated_figure, timestamp) 
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        insight_data = [
            (1, "high_temp", False, "Temperature spiked to 26C.", "none", now - 86400),
            (2, "high_temp", True, "Possible fever detected based on 3 day trend.", "graph_1", now - 172800)
        ]
        cursor.executemany(insert_insight, insight_data)
        
        conn.commit()
        print("Data successfully generated and committed!")

    except Exception as e:
        print(f"An error occurred: {e}")
        if 'conn' in locals():
            conn.rollback()
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

if __name__ == "__main__":
    populate(n_months=3)
