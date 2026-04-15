from abc import ABC, abstractmethod


class DataService(ABC):
    @abstractmethod
    def get_patients(self):
        pass

    @abstractmethod
    def get_patient_alerts(self, patient_id, start, end):
        pass

    @abstractmethod
    def get_patient_sensors(self, patient_id):
        pass

    @abstractmethod
    def get_sensor_info(self, patient_id, sensor_id):
        pass

    @abstractmethod
    def query_sensor_data(self, patient_id, sensor_id, start, end, interval, window):
        pass

    @abstractmethod
    def sync_sensor_data(self, patient_id, sensor_id, payload):
        pass
