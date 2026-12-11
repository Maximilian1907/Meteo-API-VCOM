# technical_data.py
class TechnicalData:
    def __init__(self, client):
        self.client = client

    def fetch_technical_data(self, system_key):
        try:
            endpoint = f"v2/systems/{system_key}/technical-data"
            response = self.client.make_request(endpoint, expect_measurements=False)
            return response.get("data", {})
        except Exception as e:
            print(f"Fehler beim Abrufen der technischen Daten für {system_key}: {e}")
            return {}
