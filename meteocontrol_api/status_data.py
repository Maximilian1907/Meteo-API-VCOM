import os
import json
import pandas as pd
from meteocontrol_api.system_data import SystemData
from meteocontrol_api.unit_resolver import UnitResolver

class StatusData:
    def __init__(self, client, system_key: str):
        self.client = client
        self.system_key = system_key

    def fetch_all_statuses(self):
        try:
            endpoint = f"v2/systems/{self.system_key}/statuses"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Statusgeräte: {e}")
            return []

    def save_all_statuses_to_json(self):
        try:
            statuses = self.fetch_all_statuses()
            if not statuses:
                print(f"Keine Statusgeräte für das System {self.system_key} gefunden.")
                return None
            json_filename = f"{self.system_key}_statuses.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(statuses, json_file, indent=4, ensure_ascii=False)
            print(f"Statusgeräte erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Statusgeräte: {e}")
            return None

    def fetch_status_details(self, status_id: str):
        try:
            endpoint = f"v2/systems/{self.system_key}/statuses/{status_id}"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der Details für Statusgerät {status_id}: {e}")
            return {}

    def save_status_details_to_json(self, status_id: str):
        try:
            status_details = self.fetch_status_details(status_id)
            if not status_details:
                print(f"Keine Details für Statusgerät {status_id} gefunden.")
                return None
            json_filename = f"{self.system_key}_status_{status_id}_details.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(status_details, json_file, indent=4, ensure_ascii=False)
            print(f"Statusgerät-Details erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Statusgerät-Details: {e}")
            return None

    def fetch_status_abbreviations(self, status_id: str):
        try:
            endpoint = f"v2/systems/{self.system_key}/statuses/{status_id}/abbreviations"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Abkürzungen für Statusgerät {status_id}: {e}")
            return []

    def save_status_abbreviations_to_json(self, status_id: str):
        try:
            abbreviations = self.fetch_status_abbreviations(status_id)
            if not abbreviations:
                print(f"Keine Abkürzungen für Statusgerät {status_id} gefunden.")
                return None
            json_filename = f"{self.system_key}_status_{status_id}_abbreviations.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(abbreviations, json_file, indent=4, ensure_ascii=False)
            print(f"Abkürzungen für Statusgerät erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Statusgerät-Abkürzungen: {e}")
            return None

    def fetch_measurements(self, status_id: str, abbreviation: str, start_date: str, end_date: str, include_interval: int = 0):
        try:
            endpoint = f"v2/systems/{self.system_key}/statuses/{status_id}/abbreviations/{abbreviation}/measurements"
            params = {"from": start_date, "to": end_date, "includeInterval": include_interval}
            response = self.client.make_request(endpoint, params=params)
            return response.get("data", {}).get(status_id, {}).get(abbreviation, [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Messwerte für Status {status_id}: {e}")
            return []

    def export_measurements_to_csv(
        self, data, system_key, status_id, abbreviation, start_date, end_date, output_dir="."
    ):
        """
        CSV: timestamp;systemKey;plantName;statusName;abbreviation;value;interval;Einheit
        """
        try:
            os.makedirs(output_dir, exist_ok=True)

            plant_name = SystemData(self.client).get_plant_name(system_key)
            status_details = self.fetch_status_details(status_id) or {}
            status_name = status_details.get("name", "Unbekannt")
            unit = UnitResolver(self.client).status_unit(system_key, status_id, abbreviation) or ""

            rows = []
            for item in (data or []):
                rows.append({
                    "timestamp": item.get("timestamp"),
                    "systemKey": system_key,
                    "plantName": plant_name,
                    "statusName": status_name,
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
            filename = f"{system_key}_status_{status_id}_{abbreviation}_{start_date_cleaned}_{end_date_cleaned}.csv"
            filepath = os.path.join(output_dir, filename)

            df.to_csv(filepath, sep=";", index=False, encoding="utf-8", header=True)
            print(f"Messdaten erfolgreich in {filepath} gespeichert.")
            return filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Messdaten in CSV: {e}")
            return None
