# meteocontrol_api/stringbox_data.py

import os
import json
import pandas as pd
from meteocontrol_api.system_data import SystemData
from meteocontrol_api.unit_resolver import UnitResolver

class StringboxData:
    def __init__(self, client, system_key: str):
        self.client = client
        self.system_key = system_key

    def fetch_all_stringboxes(self):
        try:
            endpoint = f"v2/systems/{self.system_key}/stringboxes"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Stringboxen: {e}")
            return []

    def save_all_stringboxes_to_json(self):
        try:
            stringboxes = self.fetch_all_stringboxes()
            if not stringboxes:
                print(f"Keine Stringboxen für das System {self.system_key} gefunden.")
                return None
            json_filename = f"{self.system_key}_stringboxes.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(stringboxes, json_file, indent=4, ensure_ascii=False)
            print(f"Stringboxen erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Stringboxen: {e}")
            return None

    def fetch_stringbox_details(self, stringbox_id: str):
        try:
            endpoint = f"v2/systems/{self.system_key}/stringboxes/{stringbox_id}"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der Details für Stringbox {stringbox_id}: {e}")
            return {}

    def save_stringbox_details_to_json(self, stringbox_id: str):
        try:
            stringbox_details = self.fetch_stringbox_details(stringbox_id)
            if not stringbox_details:
                print(f"Keine Details für Stringbox {stringbox_id} gefunden.")
                return None
            json_filename = f"{self.system_key}_stringbox_{stringbox_id}_details.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(stringbox_details, json_file, indent=4, ensure_ascii=False)
            print(f"Stringbox-Details erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Stringbox-Details: {e}")
            return None

    def fetch_stringbox_abbreviations(self, stringbox_id: str):
        try:
            endpoint = f"v2/systems/{self.system_key}/stringboxes/{stringbox_id}/abbreviations"
            response = self.client.make_request(endpoint, metadata_only=True)
            return response.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Abkürzungen für Stringbox {stringbox_id}: {e}")
            return []

    def save_stringbox_abbreviations_to_json(self, stringbox_id: str):
        try:
            abbreviations = self.fetch_stringbox_abbreviations(stringbox_id)
            if not abbreviations:
                print(f"Keine Abkürzungen für Stringbox {stringbox_id} gefunden.")
                return None
            json_filename = f"{self.system_key}_stringbox_{stringbox_id}_abbreviations.json"
            json_filepath = os.path.join(os.getcwd(), json_filename)
            with open(json_filepath, "w", encoding="utf-8") as json_file:
                json.dump(abbreviations, json_file, indent=4, ensure_ascii=False)
            print(f"Abkürzungen erfolgreich in {json_filepath} gespeichert.")
            return json_filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Stringbox-Abkürzungen: {e}")
            return None

    # ---------- Discovery ----------

    def find_first_valid_stringbox_id(self) -> str | None:
        """Gibt die erste existierende Stringbox-ID zurück (oder None)."""
        boxes = self.fetch_all_stringboxes()
        if not boxes:
            return None
        # API liefert Liste aus Dicts mit 'id'
        return str(boxes[0].get("id")) if isinstance(boxes[0], dict) else str(boxes[0])

    def find_first_valid_abbreviation(self, stringbox_id: str) -> str | None:
        """Gibt eine existierende Abkürzung der Stringbox zurück (oder None)."""
        abbrs = self.fetch_stringbox_abbreviations(stringbox_id)
        if not abbrs:
            return None
        # Kann Liste von Strings sein oder Dicts
        first = abbrs[0]
        if isinstance(first, dict):
            return str(first.get("name") or first.get("abbreviation") or first.get("code") or "")
        return str(first)

    # ---------- Messwerte ----------

    def fetch_measurements(
        self,
        stringbox_id: str,
        abbreviation: str,
        start_date: str,
        end_date: str,
        resolution: str = "fifteen-minutes",
        include_interval: int = 0
    ):
        """
        Ruft Messdaten für eine Stringbox/Abkürzung ab.
        Prüft vorab, ob Stringbox und Abkürzung existieren.
        """
        # Vorab-Validierung: existiert die Stringbox?
        details = self.fetch_stringbox_details(stringbox_id)
        if not details:
            raise ValueError(
                f"Stringbox '{stringbox_id}' existiert nicht im System {self.system_key} "
                f"oder ist nicht abrufbar. Bitte mit fetch_all_stringboxes() prüfen."
            )

        # Vorab-Validierung: existiert die Abkürzung?
        abbrs = self.fetch_stringbox_abbreviations(stringbox_id)
        abbr_set = { (a.get('name') if isinstance(a, dict) else a) for a in abbrs }
        if abbreviation not in abbr_set:
            raise ValueError(
                f"Abkürzung '{abbreviation}' existiert nicht für Stringbox {stringbox_id}. "
                f"Verfügbare: {sorted(list(abbr_set))[:20]}{' ...' if len(abbr_set)>20 else ''}"
            )

        try:
            endpoint = f"v2/systems/{self.system_key}/stringboxes/{stringbox_id}/abbreviations/{abbreviation}/measurements"
            params = {
                "from": start_date,
                "to": end_date,
                "resolution": resolution,
                "includeInterval": include_interval
            }
            response = self.client.make_request(endpoint, params=params)
            return response.get("data", {}).get(stringbox_id, {}).get(abbreviation, [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Messwerte für Stringbox {stringbox_id} / {abbreviation}: {e}")
            return []

    def export_measurements_to_csv(
        self, data, system_key, stringbox_id, abbreviation, start_date, end_date, output_dir="."
    ):
        """
        CSV: timestamp;systemKey;plantName;stringboxName;abbreviation;value;interval;Einheit
        """
        try:
            os.makedirs(output_dir, exist_ok=True)

            plant_name = SystemData(self.client).get_plant_name(system_key)
            details = self.fetch_stringbox_details(stringbox_id) or {}
            stringbox_name = details.get("name") or stringbox_id
            unit = UnitResolver(self.client).stringbox_unit(system_key, stringbox_id, abbreviation) or ""

            rows = []
            for item in (data or []):
                rows.append({
                    "timestamp": item.get("timestamp"),
                    "systemKey": system_key,
                    "plantName": plant_name or system_key,
                    "stringboxName": stringbox_name,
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
            filename = f"{system_key}_stringbox_{stringbox_id}_{abbreviation}_{start_date_cleaned}_{end_date_cleaned}.csv"
            filepath = os.path.join(output_dir, filename)
            df.to_csv(filepath, sep=";", index=False, encoding="utf-8", header=True)

            print(f"Messdaten erfolgreich in {filepath} gespeichert.")
            return filepath
        except Exception as e:
            print(f"Fehler beim Speichern der Messdaten in CSV: {e}")
            return None
