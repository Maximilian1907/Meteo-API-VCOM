class SystemData:
    """
    Diese Klasse kommuniziert mit dem Endpunkt /v2/systems der Meteocontrol API,
    um Informationen über verfügbare Systeme zu erhalten.
    """

    def __init__(self, client):
            self.client = client
            self.endpoint = "v2/systems"

    def fetch_systems(self):
        try:
            resp = self.client.make_request(self.endpoint, metadata_only=True)
            return resp.get("data", [])
        except Exception as e:
            print(f"Fehler beim Abrufen der Systeme: {e}")
            return []

    def fetch_system(self, system_key: str):
        """Setzt /v2/systems/{key} voraus, sonst wird {} zurückgegeben."""
        try:
            ep = f"{self.endpoint}/{system_key}"
            resp = self.client.make_request(ep, metadata_only=True)
            return resp.get("data", {})
        except Exception:
            return {}

    def get_plant_name(self, system_key: str) -> str:
        """
        Ermittelt den Anlagennamen:
        - Einzel-Endpoint (falls vorhanden)
        - Liste (Felder name, displayName, title)
        - Fallback: system_key
        """
        # 1) Einzelabruf versuchen
        try:
            single = self.fetch_system(system_key)
            if isinstance(single, dict):
                for fld in ("name", "displayName", "title"):
                    val = single.get(fld)
                    if val:
                        return val
        except Exception:
            pass

        # 2) Liste scannen
        try:
            for sys in self.fetch_systems():
                if sys.get("key") == system_key:
                    for fld in ("name", "displayName", "title"):
                        val = sys.get(fld)
                        if val:
                            return val
                    break
        except Exception:
            pass

        # 3) Fallback
        return system_key or "Unbekannt"