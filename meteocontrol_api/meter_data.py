# meteocontrol_api/meter_data.py

from urllib.parse import quote
import os
import pandas as pd

from meteocontrol_api.system_data import SystemData
from meteocontrol_api.unit_resolver import UnitResolver


class MeterData:
    """
    Diese Klasse kombiniert die Funktionalität von Messwerten und Meta-Informationen für Zähler.
    Sie ermöglicht:
    - Abrufen der Liste aller Zähler (fetch_all_meters)
    - Abrufen von Messwerten für einen Zähler (fetch_measurements)
    - Abrufen von Meta-Informationen (Name, Details) für Zähler
    - Export der Messwerte in CSV inkl. plantName, meterName, Einheit
    """

    def __init__(self, client, system_key: str, meter_id: str = None, abbreviation: str = None):
        """
        :param client: Instanz der MeteocontrolClient-Klasse
        :param system_key: Systemschlüssel
        :param meter_id: (optional) Zähler-ID
        :param abbreviation: (optional) Abkürzung der Messdaten (z. B. M_AC_E_EXP)
        """
        self.client = client
        self.system_key = system_key
        self.meter_id = meter_id
        self.abbreviation = abbreviation
        self.meter_data_cache = {}  # Lokaler Cache für Meter-Namen

    # ---------------- Discovery / Metadaten ----------------

    def fetch_all_meters(self):
        """
        Ruft alle Meter eines Systems ab.
        :return: Liste mit Meter-Objekten (id, name, serial, ...)
        """
        try:
            endpoint = f"v2/systems/{self.system_key}/meters"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Meter-Liste: {e}")
            return []

    def fetch_meter_name(self, meter_id: str):
        """
        Ruft den Namen eines Meters basierend auf der Meter-ID ab (mit Cache).
        :param meter_id: ID des Meters
        :return: Meter-Name oder 'Unbekannt'
        """
        if meter_id in self.meter_data_cache:
            return self.meter_data_cache[meter_id]
        try:
            # Liste ziehen und in Cache legen
            endpoint = f"v2/systems/{self.system_key}/meters"
            response = self.client.make_request(endpoint, metadata_only=True)
            meters = response.get("data", [])
            for meter in meters:
                if isinstance(meter, dict):
                    self.meter_data_cache[meter["id"]] = meter.get("name", "Unbenannt")
            return self.meter_data_cache.get(meter_id, "Unbekannt")
        except Exception as e:
            print(f"Fehler beim Abrufen der Meterdaten für {self.system_key}: {e}")
            return "Unbekannt"

    def fetch_meter_details(self, meter_id: str):
        """
        Ruft detaillierte Informationen über einen spezifischen Zähler ab.
        :param meter_id: ID des Meters
        :return: Dict mit Details oder {}
        """
        try:
            endpoint = f"v2/systems/{self.system_key}/meters/{meter_id}"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der Zählerdetails für {meter_id}: {e}")
            return {}

    # ---------------- Messwerte ----------------

    def fetch_measurements(self, start_date: str, end_date: str,
                           resolution: str = "fifteen-minutes", include_interval: int = 0):
        """
        Ruft Messdaten eines Zählers für eine spezifische Abkürzung ab.
        :return: Liste der Messwerte (dicts mit timestamp, value, optional interval)
        """
        if not (self.meter_id and self.meter_id.strip()) or \
           not (self.abbreviation and self.abbreviation.strip()):
            raise ValueError("'meter_id' und 'abbreviation' sind erforderlich, um Messwerte abzurufen.")

        try:
            endpoint = (
                f"v2/systems/{self.system_key}/meters/{self.meter_id}/abbreviations/"
                f"{self.abbreviation}/measurements"
            )
            params = {
                "from": start_date,
                "to": end_date,
                "resolution": resolution,
                "includeInterval": include_interval
            }
            response = self.client.make_request(endpoint, params=params)
            return response.get("data", {}).get(self.meter_id, {}).get(self.abbreviation, [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Messwerte für Zähler {self.meter_id}: {e}")
            return []

    # ---------------- CSV-Export ----------------

    def export_measurements_to_csv(self, data, system_key, meter_id, abbreviation,
                                   start_date, end_date, output_dir="."):
        """
        Exportiert Messdaten eines Meters in eine CSV-Datei.
        Spalten: timestamp;systemKey;plantName;meterName;abbreviation;value;interval;Einheit
        """
        try:
            # Ordner
            os.makedirs(output_dir, exist_ok=True)

            # Dateiname
            start_date_cleaned = start_date[:10].replace("-", "")
            end_date_cleaned = end_date[:10].replace("-", "")
            filename = f"{system_key}_{meter_id}_{abbreviation}_{start_date_cleaned}_{end_date_cleaned}.csv"
            filepath = os.path.join(output_dir, filename)

            # plantName + meterName + Einheit
            plant_name = SystemData(self.client).get_plant_name(system_key) or system_key
            meter_name = self.fetch_meter_name(meter_id) or meter_id
            unit = UnitResolver(self.client).meter_unit(system_key, meter_id, abbreviation) or ""

            # Zeilen bauen
            rows = []
            for item in (data or []):
                rows.append({
                    "timestamp": item.get("timestamp"),
                    "systemKey": system_key,
                    "plantName": plant_name,
                    "meterName": meter_name,
                    "abbreviation": abbreviation,
                    "value": item.get("value"),
                    "interval": item.get("interval", "PT15M"),
                    "Einheit": unit,
                })

            # DataFrame + Aufräumen
            df = pd.DataFrame(rows)
            if "timestamp" in df.columns:
                df.drop_duplicates(subset=["timestamp"], inplace=True)
                df.sort_values(by="timestamp", inplace=True)

            # Schreiben
            df.to_csv(filepath, sep=";", index=False, encoding="utf-8", header=True)
            print(f"Messdaten erfolgreich in {filepath} gespeichert.")
            return filepath

        except Exception as e:
            print(f"Fehler beim Speichern der Messdaten in CSV: {e}")
            return None
