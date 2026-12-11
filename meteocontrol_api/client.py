# meteocontrol_api/client.py

"""
client.py
---------
Verbindung zur Meteocontrol-API.
"""

import os
import requests
from urllib.parse import quote
from dotenv import load_dotenv

# .env laden
load_dotenv("shell.env")

# Warnung zu verify=False unterdrücken 
from requests.packages.urllib3.exceptions import InsecureRequestWarning  # type: ignore
requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)  # type: ignore


class MeteocontrolClient:
    def __init__(self):
        self.api_key = os.getenv("VCOM_API_KEY")
        self.base_url = os.getenv("VCOM_BASE_URL", "https://api.meteocontrol.de").rstrip("/")
        self.username = os.getenv("VCOM_USERNAME")
        self.password = os.getenv("VCOM_PASSWORD")
        self.verify_ssl = False

        if not all([self.api_key, self.username, self.password]):
            raise ValueError("API-Key, Benutzername oder Passwort fehlt in shell.env.")

        self.headers = {
            "X-API-KEY": self.api_key,
            "Accept": "application/json",
        }

    def make_request(self, endpoint, params=None, metadata_only=False, **kwargs):
        """
        Generische GET-Anfrage.

        :param endpoint: 'v2/systems/...'
        :param params: dict Query-Parameter
        :param metadata_only: True = Endpunkt sollte nur Metadaten liefern (keine Messwerte)
        :return: dict (JSON)
        """
        # Alten Parameternamen weiterhin unterstützen
        if "expect_measurements" in kwargs:
            metadata_only = not bool(kwargs.pop("expect_measurements"))

        url = f"{self.base_url}/{quote(endpoint)}"

        try:
            response = requests.get(
                url,
                headers=self.headers,
                auth=(self.username, self.password),
                params=params,
                timeout=60,
                verify=False,
            )
            response.raise_for_status()
            json_data = response.json()

            # Metadaten-Endpunkte dürfen keine Messwerte liefern
            if metadata_only and self._contains_measurement_data(json_data):
                raise ValueError("Die Antwort enthält Messwerte, obwohl nur Metadaten erwartet wurden.")

            return json_data

        except requests.RequestException as e:
            print(f"Fehler bei der Anfrage an {url}: {e}")
            raise

    @staticmethod
    def _contains_measurement_data(json_data):
        """
        Prüft, ob die JSON-Antwort Messdaten mit 'timestamp' enthält.
        """
        if isinstance(json_data, dict):
            # Antwortform: {"data": {... oder [...]}}
            data = json_data.get("data", json_data)
            # Verschachtelte Strukturen durchsuchen
            stack = [data]
            visited = set()
            while stack:
                current = stack.pop()
                if id(current) in visited:
                    continue
                visited.add(id(current))

                if isinstance(current, dict):
                    if "timestamp" in current and any(k in current for k in ("value", "interval")):
                        return True
                    for v in current.values():
                        if isinstance(v, (dict, list)):
                            stack.append(v)

                elif isinstance(current, list):
                    for it in current:
                        if isinstance(it, (dict, list)):
                            stack.append(it)

        return False
