"""
power_plant_controller_data.py
------------------------------
Arbeitet mit den Endpunkten:
- GET /v2/systems/<systemKey>/power-plant-controllers
- GET /v2/systems/<systemKey>/power-plant-controllers/<deviceId>
- GET /v2/systems/<systemKey>/power-plant-controllers/<deviceId>/abbreviations
- GET /v2/systems/<systemKey>/power-plant-controllers/<deviceId>/abbreviations/<abbreviationId>
- GET /v2/systems/<systemKey>/power-plant-controllers/<deviceId>/abbreviations/<abbreviationId>/measurements
"""

import os
import pandas as pd
from meteocontrol_api.system_data import SystemData


class PowerPlantControllerData:
    def __init__(self, client, system_key: str, device_id: str | None = None, abbreviation: str | None = None):
        """
        :param client: MeteocontrolClient
        :param system_key: Systemschlüssel
        :param device_id: (optional) PPC-Geräte-ID
        :param abbreviation: (optional) Abkürzung (z. B. PPC_P_AC)
        """
        self.client = client
        self.system_key = system_key
        self.device_id = device_id
        self.abbreviation = abbreviation
        self.system_data = SystemData(client)

    # --------- Listen & Details ---------

    def fetch_all_controllers(self):
        """Liste aller Power-Plant-Controller im System."""
        endpoint = f"v2/systems/{self.system_key}/power-plant-controllers"
        try:
            resp = self.client.make_request(endpoint, metadata_only=True)
            return resp.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der PPC-Liste: {e}")
            return []

    def fetch_controller_details(self, device_id: str):
        """Details eines PPC."""
        endpoint = f"v2/systems/{self.system_key}/power-plant-controllers/{device_id}"
        try:
            resp = self.client.make_request(endpoint, metadata_only=True)
            return resp.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der PPC-Details ({device_id}): {e}")
            return {}

    # --------- Abkürzungen ---------

    def fetch_abbreviations(self, device_id: str):
        """Liste der Abkürzungen eines PPC."""
        endpoint = f"v2/systems/{self.system_key}/power-plant-controllers/{device_id}/abbreviations"
        try:
            resp = self.client.make_request(endpoint, metadata_only=True)
            return resp.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der PPC-Abkürzungen ({device_id}): {e}")
            return []

    def fetch_abbreviation_info(self, device_id: str, abbreviation: str):
        """Info-Objekt einer Abkürzung (inkl. unit)."""
        endpoint = f"v2/systems/{self.system_key}/power-plant-controllers/{device_id}/abbreviations/{abbreviation}"
        try:
            resp = self.client.make_request(endpoint, metadata_only=True)
            return resp.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der PPC-Abkürzungs-Info ({device_id}, {abbreviation}): {e}")
            return {}

    # --------- Messwerte ---------

    def fetch_measurements(self, start_date: str, end_date: str,
                           resolution: str = "fifteen-minutes", include_interval: int = 0):
        """
        Ruft Messwerte für self.device_id + self.abbreviation ab.
        """
        if not self.device_id or not self.abbreviation:
            raise ValueError("'device_id' und 'abbreviation' sind erforderlich, um PPC-Messwerte abzurufen.")

        endpoint = (
            f"v2/systems/{self.system_key}/power-plant-controllers/{self.device_id}"
            f"/abbreviations/{self.abbreviation}/measurements"
        )
        params = {
            "from": start_date,
            "to": end_date,
            "resolution": resolution,
            "includeInterval": include_interval
        }
        try:
            resp = self.client.make_request(endpoint, params=params)
            return resp.get("data", {}).get(self.device_id, {}).get(self.abbreviation, [])
        except Exception as e:
            print(f"Fehler beim Abrufen der PPC-Messwerte ({self.device_id}, {self.abbreviation}): {e}")
            return []

    # --------- CSV-Export ---------

    def export_measurements_to_csv(self, data, system_key, device_id, abbreviation,
                                   start_date, end_date, output_dir: str | None = None):
        """
        CSV-Schema:
        timestamp;systemKey;plantName;controllerName;abbreviation;value;interval;Einheit
        """
        try:
            # Plant-Name
            try:
                systems = self.system_data.fetch_systems()
                plant_name = next((s.get("name") for s in systems if s.get("key") == system_key), system_key)
            except Exception:
                plant_name = system_key

            # Controller-Name
            details = self.fetch_controller_details(device_id)
            controller_name = details.get("name", "Unbekannt")

            # Unit holen
            abbr_info = self.fetch_abbreviation_info(device_id, abbreviation)
            unit = abbr_info.get("unit", "")

            # Dateiname
            start_clean = start_date[:10].replace("-", "")
            end_clean = end_date[:10].replace("-", "")
            fname = f"{system_key}_ppc_{device_id}_{abbreviation}_{start_clean}_{end_clean}.csv"

            # Ordner
            if output_dir is None:
                output_dir = os.getcwd()
            os.makedirs(output_dir, exist_ok=True)
            path = os.path.join(output_dir, fname)

            # Rows bauen
            rows = []
            for item in data or []:
                rows.append({
                    "timestamp": item.get("timestamp"),
                    "systemKey": system_key,
                    "plantName": plant_name,
                    "controllerName": controller_name,
                    "abbreviation": abbreviation,
                    "value": item.get("value"),
                    "interval": item.get("interval", "PT15M"),
                    "Einheit": unit
                })

            df = pd.DataFrame(rows)
            if not df.empty and "timestamp" in df.columns:
                df.sort_values(by="timestamp", inplace=True)

            df.to_csv(path, sep=";", index=False, encoding="utf-8", header=True)
            print(f"PPC-Messdaten erfolgreich in {path} gespeichert.")
            return path
        except Exception as e:
            print(f"Fehler beim PPC-CSV-Export: {e}")
            return None
