"""
inverter_data.py
----------------
Arbeitet mit /inverters/ Endpunkten.
"""

import os
import pandas as pd
from meteocontrol_api.system_data import SystemData
from meteocontrol_api.unit_resolver import UnitResolver

class InverterData:
    def __init__(self, client, system_key=None, device_id=None, abbreviation=None):
        self.client = client
        self.system_key = system_key
        self.device_id = device_id
        self.abbreviation = abbreviation

    def fetch_all_inverters(self, system_key):
        try:
            endpoint = f"v2/systems/{system_key}/inverters"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Wechselrichter: {e}")
            return []

    def fetch_inverter_details(self, system_key, device_id):
        try:
            endpoint = f"v2/systems/{system_key}/inverters/{device_id}"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der Details für Wechselrichter {device_id}: {e}")
            return {}

    def fetch_measurements(self, start_date: str, end_date: str, resolution: str = "fifteen-minutes", include_interval: int = 0):
        if not self.system_key or not self.device_id or not self.abbreviation:
            raise ValueError("'system_key', 'device_id' und 'abbreviation' sind erforderlich, um Messwerte abzurufen.")
        try:
            endpoint = (f"v2/systems/{self.system_key}/inverters/{self.device_id}/abbreviations/"
                        f"{self.abbreviation}/measurements")
            params = {"from": start_date, "to": end_date, "resolution": resolution, "includeInterval": include_interval}
            response = self.client.make_request(endpoint, params=params)
            return response.get("data", {}).get(self.device_id, {}).get(self.abbreviation, [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Messwerte für {self.device_id}: {e}")
            return []

    def export_measurements_to_csv(
        self, data, system_key, device_id, abbreviation, start_date, end_date, output_dir="."
    ):
        """
        CSV: timestamp;systemKey;plantName;deviceName;abbreviation;value;interval;Einheit
        """
        try:
            os.makedirs(output_dir, exist_ok=True)

            plant_name = SystemData(self.client).get_plant_name(system_key)
            device_details = self.fetch_inverter_details(system_key, device_id) or {}
            device_name = device_details.get("name", "Unbekannt")
            unit = UnitResolver(self.client).inverter_unit(system_key, device_id, abbreviation) or ""

            rows = []
            for item in (data or []):
                rows.append({
                    "timestamp": item.get("timestamp"),
                    "systemKey": system_key,
                    "plantName": plant_name,
                    "deviceName": device_name,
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
            filename = f"{system_key}_{device_id}_{abbreviation}_{start_date_cleaned}_{end_date_cleaned}.csv"
            filepath = os.path.join(output_dir, filename)
            df.to_csv(filepath, sep=";", index=False, encoding="utf-8", header=True)

            print(f"Messdaten erfolgreich in {filepath} gespeichert.")
            return filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Messdaten in CSV: {e}")
            return None
