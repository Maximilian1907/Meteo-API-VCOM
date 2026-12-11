"""
sensor_data.py
--------------
Arbeitet mit /sensors/ Endpunkten.
"""

import os
import json
import pandas as pd
from meteocontrol_api.system_data import SystemData
from meteocontrol_api.unit_resolver import UnitResolver

class SensorData:
    def __init__(self, client, system_key: str):
        self.client = client
        self.system_key = system_key

    def fetch_all_sensors(self):
        try:
            endpoint = f"v2/systems/{self.system_key}/sensors"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Sensoren: {e}")
            return []

    def save_all_sensors_to_json(self):
        try:
            sensors = self.fetch_all_sensors()
            if not sensors:
                print(f"Keine Sensoren für das System {self.system_key} gefunden.")
                return None
            json_filename = f"{self.system_key}_sensors.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(sensors, json_file, indent=4, ensure_ascii=False)
            print(f"Sensoren erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Sensordaten: {e}")
            return None

    def save_sensor_details_to_json(self, sensor_id: str):
        try:
            sensor_details = self.fetch_sensor_details(sensor_id)
            if not sensor_details:
                print(f"Keine Details für Sensor {sensor_id} gefunden.")
                return None
            json_filename = f"{self.system_key}_sensor_{sensor_id}_details.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(sensor_details, json_file, indent=4, ensure_ascii=False)
            print(f"Sensor-Details erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Sensor-Details: {e}")
            return None

    def save_sensor_abbreviations_to_json(self, sensor_id: str):
        try:
            abbreviations = self.fetch_sensor_abbreviations(sensor_id)
            if not abbreviations:
                print(f"Keine Abkürzungen für Sensor {sensor_id} gefunden.")
                return None
            json_filename = f"{self.system_key}_sensor_{sensor_id}_abbreviations.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(abbreviations, json_file, indent=4, ensure_ascii=False)
            print(f"Abkürzungen erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Sensor-Abkürzungen: {e}")
            return None

    def fetch_sensor_details(self, sensor_id: str):
        try:
            endpoint = f"v2/systems/{self.system_key}/sensors/{sensor_id}"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der Details für Sensor {sensor_id}: {e}")
            return {}

    def fetch_sensor_abbreviations(self, sensor_id: str):
        try:
            endpoint = f"v2/systems/{self.system_key}/sensors/{sensor_id}/abbreviations"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Abkürzungen für Sensor {sensor_id}: {e}")
            return []

    def fetch_measurements(self, sensor_id: str, abbreviation: str, start_date: str, end_date: str, resolution: str = "fifteen-minutes", include_interval: int = 0):
        try:
            endpoint = f"v2/systems/{self.system_key}/sensors/{sensor_id}/abbreviations/{abbreviation}/measurements"
            params = {"from": start_date, "to": end_date, "resolution": resolution, "includeInterval": include_interval}
            response = self.client.make_request(endpoint, params=params)
            return response.get("data", {}).get(sensor_id, {}).get(abbreviation, [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Messwerte für Sensor {sensor_id}: {e}")
            return []

    def export_measurements_to_csv(
        self, data, system_key, sensor_id, abbreviation, start_date, end_date, output_dir="."
    ):
        """
        CSV: timestamp;systemKey;plantName;sensorName;abbreviation;value;interval;Einheit
        """
        try:
            os.makedirs(output_dir, exist_ok=True)

            plant_name = SystemData(self.client).get_plant_name(system_key)
            sensor_details = self.fetch_sensor_details(sensor_id) or {}
            sensor_name = sensor_details.get("name", "Unbekannt")
            unit = UnitResolver(self.client).sensor_unit(system_key, sensor_id, abbreviation) or ""

            rows = []
            for item in (data or []):
                rows.append({
                    "timestamp": item.get("timestamp"),
                    "systemKey": system_key,
                    "plantName": plant_name,
                    "sensorName": sensor_name,
                    "abbreviation": abbreviation,
                    "value": item.get("value"),
                    "interval": item.get("interval", "PT15M"),
                    "Einheit": unit,
                })

            df = pd.DataFrame(rows)
            if "timestamp" in df.columns:
                df.drop_duplicates(subset=["timestamp"], inplace=True)
                df.sort_values(by="timestamp", inplace=True)

            start_date_cleaned = start_date[:10].replace("-", "")
            end_date_cleaned = end_date[:10].replace("-", "")
            filename = f"{system_key}_sensor_{sensor_id}_{abbreviation}_{start_date_cleaned}_{end_date_cleaned}.csv"
            filepath = os.path.join(output_dir, filename)
            df.to_csv(filepath, sep=";", index=False, encoding="utf-8", header=True)

            print(f"Messdaten erfolgreich in {filepath} gespeichert.")
            return filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Messdaten in CSV: {e}")
            return None
