# multi_request_handler.py
class MultiRequestHandler:
    """
    Führt API-Anfragen für mehrere Zeitintervalle durch und führt die Ergebnisse zusammen.

    Unterstützte Handler-Klassen (Namensvergleich via __name__):
      - MeterData                      (ctor: client, system_key, device_id, abbreviation)
      - InverterData                   (ctor: client, system_key, device_id, abbreviation)
      - SensorData                     (ctor: client, system_key)
      - StatusData                     (ctor: client, system_key)
      - StringboxData                  (ctor: client, system_key)
      - PowerPlantControllerData       (ctor: client, system_key, device_id, abbreviation)
    """

    def __init__(self, client, handler_class, system_key, abbreviation=None, device_id=None):
        self.client = client
        self.handler_class = handler_class
        self.system_key = system_key
        self.abbreviation = abbreviation
        self.device_id = device_id

    def _build_handler(self):
        name = self.handler_class.__name__
        if name == "MeterData":
            return self.handler_class(self.client, self.system_key, self.device_id, self.abbreviation)
        if name == "InverterData":
            return self.handler_class(self.client, self.system_key, self.device_id, self.abbreviation)
        if name == "SensorData":
            return self.handler_class(self.client, self.system_key)
        if name == "StatusData":
            return self.handler_class(self.client, self.system_key)
        if name == "StringboxData":
            return self.handler_class(self.client, self.system_key)
        if name == "PowerPlantControllerData":
            return self.handler_class(self.client, self.system_key, self.device_id, self.abbreviation)
        # Fallback
        raise ValueError(f"Unbekannte Handler-Klasse: {name}")

    def fetch_data(self, intervals):
        """
        Erwartet eine Liste von 2-Tupeln [(start_iso, end_iso), ...].
        Ruft für jedes Intervall Messwerte ab und mergen die Ergebnisse in eine Liste.
        """
        all_data = []
        handler = self._build_handler()
        name = self.handler_class.__name__

        for start, end in intervals:
            print(f"Intervall: {start} bis {end}")
            try:
                if name in ("SensorData", "StatusData", "StringboxData"):
                    raw_data = handler.fetch_measurements(self.device_id, self.abbreviation, start, end)
                
                elif name in ("MeterData", "InverterData", "PowerPlantControllerData"):
                    raw_data = handler.fetch_measurements(start, end)
                else:
                    raise ValueError(f"Unbekannte Handler-Klasse im fetch: {name}")

                if isinstance(raw_data, list) and raw_data:
                    all_data.extend(raw_data)
                else:
                    print(f"Keine Daten für das Intervall {start} bis {end}.")
            except Exception as e:
                print(f"Fehler für Zeitraum {start} bis {end}: {e}")

        return all_data
