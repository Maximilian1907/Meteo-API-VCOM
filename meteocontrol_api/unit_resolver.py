# meteocontrol_api/unit_resolver.py

class UnitResolver:
    """
    Holt und cached Einheiten (units) pro Entität/Abkürzung.
    Strategie:
      1) Versuch, Unit aus dem Abkürzungs-LIST-Endpoint zu lesen (falls dort enthalten)
      2) Fallback: Single-Abbreviation-Endpoint aufrufen und unit daraus holen
      3) Ergebnis cachen
    Erwartet: client.make_request(..., metadata_only=True)
    """

    def __init__(self, client):
        self.client = client
        self._cache = {}  # scope_key -> {abbr: unit}

    # ----------------- generische Helfer -----------------

    @staticmethod
    def _extract_abbr_list(data_obj):
        """
        Normiert resp.get("data") zu einer Liste von Abkürzungs-Objekten.
        Mögliche Formen:
          - Liste von Dicts/Strings
          - Dict mit Schlüssel 'abbreviations'
          - Dict-Mapping {abbr: {unit: ...}, ...}
        """
        if data_obj is None:
            return []
        if isinstance(data_obj, list):
            return data_obj
        if isinstance(data_obj, dict):
            if "abbreviations" in data_obj and isinstance(data_obj["abbreviations"], list):
                return data_obj["abbreviations"]
            # Map {abbr: {...}}
            out = []
            for k, v in data_obj.items():
                if isinstance(v, dict):
                    vv = v.copy()
                    vv.setdefault("name", k)
                    out.append(vv)
                else:
                    out.append({"name": k})
            return out
        return []

    @staticmethod
    def _extract_name(item) -> str:
        if isinstance(item, dict):
            for fld in ("name", "abbreviation", "abbr", "code", "id"):
                val = item.get(fld)
                if val:
                    return str(val)
        return str(item) if item is not None else ""

    @staticmethod
    def _extract_unit(item) -> str:
        if not isinstance(item, dict):
            return ""
        for fld in ("unit", "siUnit", "engineeringUnit", "symbol", "unitSymbol"):
            val = item.get(fld)
            if val:
                return str(val)
        return ""

    def _unit_from_list(self, data_obj, abbreviation: str) -> str:
        abbr_list = self._extract_abbr_list(data_obj)
        target = (abbreviation or "").lower()
        for it in abbr_list:
            name = self._extract_name(it).lower()
            if name == target:
                return self._extract_unit(it) or ""
        return ""

    @staticmethod
    def _unit_from_single_info(single_data_obj) -> str:
        """
        Erwartet resp.get("data") eines Single-Abbreviation-Endpoints.
        Z.B. {"aggregation":"SUM","precision":...,"description":"...","unit":"kWh"}
        """
        if isinstance(single_data_obj, dict):
            for fld in ("unit", "siUnit", "engineeringUnit", "symbol", "unitSymbol"):
                val = single_data_obj.get(fld)
                if val:
                    return str(val)
        return ""

    def _bucket(self, key: str):
        return self._cache.setdefault(key, {})

    # ----------------- Basics -----------------

    def basic_unit(self, system_key: str, abbreviation: str) -> str:
        bkey = f"basics:{system_key}"
        buck = self._bucket(bkey)
        if abbreviation in buck:
            return buck[abbreviation]

        # 1) Liste versuchen
        list_ep = f"v2/systems/{system_key}/basics/abbreviations"
        resp = self.client.make_request(list_ep, metadata_only=True)
        unit = self._unit_from_list(resp.get("data"), abbreviation)

        # 2) Fallback: Single-Abbr-Info
        if not unit:
            single_ep = f"v2/systems/{system_key}/basics/abbreviations/{abbreviation}"
            single = self.client.make_request(single_ep, metadata_only=True)
            unit = self._unit_from_single_info(single.get("data"))

        buck[abbreviation] = unit or ""
        return buck[abbreviation]

    # ----------------- Meter -----------------

    def meter_unit(self, system_key: str, meter_id: str, abbreviation: str) -> str:
        bkey = f"meters:{system_key}:{meter_id}"
        buck = self._bucket(bkey)
        if abbreviation in buck:
            return buck[abbreviation]

        list_ep = f"v2/systems/{system_key}/meters/{meter_id}/abbreviations"
        unit = ""
        try:
            resp = self.client.make_request(list_ep, metadata_only=True)
            unit = self._unit_from_list(resp.get("data"), abbreviation)
        except Exception as _e:
            # z.B. 404: weiter zum Fallback
            unit = ""

        if not unit:
            single_ep = f"v2/systems/{system_key}/meters/{meter_id}/abbreviations/{abbreviation}"
            try:
                single = self.client.make_request(single_ep, metadata_only=True)
                unit = self._unit_from_single_info(single.get("data"))
            except Exception as _e:
                unit = ""

        buck[abbreviation] = unit or ""
        return buck[abbreviation]


    # ----------------- Inverter -----------------

    def inverter_unit(self, system_key: str, device_id: str, abbreviation: str) -> str:
        bkey = f"inverters:{system_key}:{device_id}"
        buck = self._bucket(bkey)
        if abbreviation in buck:
            return buck[abbreviation]

        list_ep = f"v2/systems/{system_key}/inverters/{device_id}/abbreviations"
        resp = self.client.make_request(list_ep, metadata_only=True)
        unit = self._unit_from_list(resp.get("data"), abbreviation)

        if not unit:
            single_ep = f"v2/systems/{system_key}/inverters/{device_id}/abbreviations/{abbreviation}"
            single = self.client.make_request(single_ep, metadata_only=True)
            unit = self._unit_from_single_info(single.get("data"))

        buck[abbreviation] = unit or ""
        return buck[abbreviation]

    # ----------------- Sensor -----------------

    def sensor_unit(self, system_key: str, sensor_id: str, abbreviation: str) -> str:
        bkey = f"sensors:{system_key}:{sensor_id}"
        buck = self._bucket(bkey)
        if abbreviation in buck:
            return buck[abbreviation]

        list_ep = f"v2/systems/{system_key}/sensors/{sensor_id}/abbreviations"
        resp = self.client.make_request(list_ep, metadata_only=True)
        unit = self._unit_from_list(resp.get("data"), abbreviation)

        if not unit:
            single_ep = f"v2/systems/{system_key}/sensors/{sensor_id}/abbreviations/{abbreviation}"
            single = self.client.make_request(single_ep, metadata_only=True)
            unit = self._unit_from_single_info(single.get("data"))

        buck[abbreviation] = unit or ""
        return buck[abbreviation]

    # ----------------- Status -----------------

    def status_unit(self, system_key: str, status_id: str, abbreviation: str) -> str:
        bkey = f"statuses:{system_key}:{status_id}"
        buck = self._bucket(bkey)
        if abbreviation in buck:
            return buck[abbreviation]

        list_ep = f"v2/systems/{system_key}/statuses/{status_id}/abbreviations"
        resp = self.client.make_request(list_ep, metadata_only=True)
        unit = self._unit_from_list(resp.get("data"), abbreviation)

        if not unit:
            single_ep = f"v2/systems/{system_key}/statuses/{status_id}/abbreviations/{abbreviation}"
            single = self.client.make_request(single_ep, metadata_only=True)
            unit = self._unit_from_single_info(single.get("data"))

        buck[abbreviation] = unit or ""
        return buck[abbreviation]

    # ----------------- Stringbox -----------------

    def stringbox_unit(self, system_key: str, sb_id: str, abbreviation: str) -> str:
        bkey = f"stringboxes:{system_key}:{sb_id}"
        buck = self._bucket(bkey)
        if abbreviation in buck:
            return buck[abbreviation]

        list_ep = f"v2/systems/{system_key}/stringboxes/{sb_id}/abbreviations"
        resp = self.client.make_request(list_ep, metadata_only=True)
        unit = self._unit_from_list(resp.get("data"), abbreviation)

        if not unit:
            single_ep = f"v2/systems/{system_key}/stringboxes/{sb_id}/abbreviations/{abbreviation}"
            single = self.client.make_request(single_ep, metadata_only=True)
            unit = self._unit_from_single_info(single.get("data"))

        buck[abbreviation] = unit or ""
        return buck[abbreviation]
