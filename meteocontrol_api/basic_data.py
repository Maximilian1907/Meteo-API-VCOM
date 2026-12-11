"""
basic_data.py
-------------
Diese Datei enthält die Klasse `BasicData`, die spezifisch für die Arbeit mit `/basics/`-Endpunkten
der Meteocontrol-API entwickelt wurde. Sie ermöglicht das Abrufen von allgemeinen Systemmessdaten
(z. B. Gesamterzeugung, Eigenverbrauch).

Funktionen der Klasse:
- Abrufen von allgemeinen Messdaten über den Endpunkt `/basics/...`

Abhängigkeiten:
- Nutzt die `MeteocontrolClient`-Klasse aus `client.py` für die API-Kommunikation.
"""

class BasicData:
    def __init__(self, client, system_key: str):
        """
        Initialisiert die BasicData-Klasse für allgemeine Systemmessungen.

        :param client: Instanz der `MeteocontrolClient`-Klasse
        :param system_key: Systemschlüssel
        """
        self.client = client
        self.system_key = system_key

    def get_abbreviations(self):
        """
        Ruft die Liste der Abkürzungen für ein System ab (JSON).
        """
        endpoint = f"v2/systems/{self.system_key}/basics/abbreviations"
        return self.client.make_request(endpoint, metadata_only=True)

    def get_measurements(self, abbreviation: str, start_date: str, end_date: str,
                         resolution: str = "fifteen-minutes", include_interval: int = 1):
        """
        Ruft allgemeine Systemmessdaten ab (Messwerte, potenzieller CSV-Export).

        :param abbreviation: Abkürzung der Messdaten (z. B. M_AC_E_OWN)
        :param start_date: Startzeitpunkt im ISO-Format
        :param end_date: Endzeitpunkt im ISO-Format
        :param resolution: Datenauflösung (default: fifteen-minutes)
        :param include_interval: Ob das Intervall inkludiert werden soll (default: 1)
        :return: JSON-Antwort der API (wird von CSV-Export verarbeitet)
        """
        endpoint = f"v2/systems/{self.system_key}/basics/abbreviations/{abbreviation}/measurements"
        params = {
            "from": start_date,
            "to": end_date,
            "resolution": resolution,
            "includeInterval": include_interval
        }
        return self.client.make_request(endpoint, params=params)
