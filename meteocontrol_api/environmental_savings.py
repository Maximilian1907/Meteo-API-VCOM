# meteocontrol_api/environmental_savings.py
import os
import requests
import pandas as pd
from datetime import datetime, timedelta, date
from meteocontrol_api.system_data import SystemData

_VALID_RES = {"day", "month", "year"}


def _as_date_str(s: str | None) -> str | None:
    """Nimmt 'YYYY-MM-DD' oder ISO-Datetime und gibt 'YYYY-MM-DD' zurück."""
    if not s:
        return None
    return s[:10]


def _parse_date(s: str) -> date:
    """Parst 'YYYY-MM-DD' oder ISO-Datetime zu date."""
    return datetime.fromisoformat(s[:19] if "T" in s else s).date()


def _year_month_add(y: int, m: int, delta_months: int) -> tuple[int, int]:
    nm = m + delta_months
    y += (nm - 1) // 12
    m = ((nm - 1) % 12) + 1
    return y, m


class EnvironmentalSavings:
    """
    Wrapper für:
      GET /v2/systems/<systemKey>/environmental-savings/co2
      GET /v2/systems/<systemKey>/environmental-savings/tree

    Liefert Messdaten (timestamp,value). Diese Klasse splittet große Zeiträume
    automatisch in kleinere Fenster, um 400-Fehler ("Datetime range exceeded")
    zu vermeiden.
    """

    def __init__(self, client, system_key: str):
        self.client = client
        self.system_key = system_key
        self.system_data = SystemData(client)

    # ---------- Range-Splitting je nach resolution ----------

    def _iter_ranges(self, start: str, end: str, resolution: str):
        """
        Erzeugt (from,to)-Paare als 'YYYY-MM-DD' Strings.
        Konservative Fenstergrößen:
          - day   -> 30 Tage
          - month -> 12 Monate
          - year  -> kein Split (alles in einem)
        """
        sd = _parse_date(start)
        ed = _parse_date(end)

        if resolution == "year":
            yield _as_date_str(start), _as_date_str(end)
            return

        if resolution == "day":
            step = timedelta(days=30)
            cur = sd
            while cur <= ed:
                to_d = min(cur + step - timedelta(days=1), ed)
                yield cur.isoformat(), to_d.isoformat()
                cur = to_d + timedelta(days=1)
            return

        if resolution == "month":
            # in 12-Monats-Häppchen
            y, m = sd.year, sd.month
            end_y, end_m = ed.year, ed.month
            cur_start = date(y, m, 1)
            # Ende ist letzter Tag des end-Monats
            if end_m == 12:
                next_y, next_m = end_y + 1, 1
            else:
                next_y, next_m = end_y, end_m + 1
            month_end = date(next_y, next_m, 1) - timedelta(days=1)

            while cur_start <= month_end:
                y2, m2 = _year_month_add(cur_start.year, cur_start.month, 12)
                # Ende dieses Fensters = letzter Tag vor dem 1. des (y2,m2)
                win_end = date(y2, m2, 1) - timedelta(days=1)
                win_end = min(win_end, month_end)
                # clamp auf sd..ed (falls sd nicht Monatsanfang oder ed nicht Monatsende)
                f = max(cur_start, sd)
                t = min(win_end, ed)
                if f <= t:
                    yield f.isoformat(), t.isoformat()
                # nächsten Start = 1. des (y2,m2)
                cur_start = date(y2, m2, 1)
            return

        # Unbekannte resolution: 30 Tage
        step = timedelta(days=30)
        cur = sd
        while cur <= ed:
            to_d = min(cur + step - timedelta(days=1), ed)
            yield cur.isoformat(), to_d.isoformat()
            cur = to_d + timedelta(days=1)

    # ---------- Request ----------

    def _request_window(self, kind: str, start_date: str, end_date: str, resolution: str):
        """
        Ruft eine einzelne Fensteranfrage ab. Übergibt 'from','to' als YYYY-MM-DD
        und setzt 'resolution' wie gefordert.
        """
        endpoint = f"v2/systems/{self.system_key}/environmental-savings/{kind}"
        params = {
            "from": start_date,
            "to": end_date,
            "resolution": resolution,
        }
        return self.client.make_request(endpoint, params=params).get("data", [])

    def _request_lifetime(self, kind: str):
        endpoint = f"v2/systems/{self.system_key}/environmental-savings/{kind}"
        return self.client.make_request(endpoint).get("data", [])

    def _fetch(self, kind: str, start: str | None, end: str | None, resolution: str | None):
        if not start or not end:
            # Lifetime
            return self._request_lifetime(kind)

        if not resolution or resolution not in _VALID_RES:
            # Standard: day
            resolution = "day"

        # in Fenstern iterieren & zusammenführen
        combined = []
        for f, t in self._iter_ranges(start, end, resolution):
            try:
                chunk = self._request_window(kind, f, t, resolution)
                if isinstance(chunk, list):
                    combined.extend(chunk)
                else:
                    # Objekt-Antworten ignorieren
                    pass
            except requests.HTTPError as e:
                # 400 trotz Split: protokollieren und fortfahren
                if e.response is not None and e.response.status_code == 400:
                    txt = None
                    try:
                        txt = e.response.json()
                    except Exception:
                        try:
                            txt = e.response.text
                        except Exception:
                            pass
                    print(f"{kind.upper()} 400 für Fenster {f}..{t}: {txt}")
                    continue
                raise
        return combined

    # ---------- Public ----------

    def fetch_co2(self, start: str | None = None, end: str | None = None, resolution: str | None = "day"):
        return self._fetch("co2", start, end, resolution)

    def fetch_tree(self, start: str | None = None, end: str | None = None, resolution: str | None = "day"):
        return self._fetch("tree", start, end, resolution)

    # ---------- CSV Export ----------

    def export_to_csv(
        self,
        kind: str,                # "co2" | "tree"
        data: list,
        system_key: str,
        start: str | None,
        end: str | None,
        resolution: str | None = "day",
        output_dir: str = ".",
    ):
        """
        CSV-Schema:
        timestamp;systemKey;plantName;abbreviation;value;interval;Einheit
        """
        os.makedirs(output_dir, exist_ok=True)

        # Plant-Name
        plant_name = getattr(self.system_data, "get_plant_name", None)
        if callable(plant_name):
            plant_name = self.system_data.get_plant_name(system_key) or system_key
        else:
            try:
                systems = self.system_data.fetch_systems()
                plant_name = next((s.get("name") for s in systems if s.get("key") == system_key), system_key)
            except Exception:
                plant_name = system_key

        abbr = "CO2" if kind.lower() == "co2" else "TREE"
        unit = "kg" if kind.lower() == "co2" else "trees"
        interval = (resolution if (start and end and resolution) else "-")

        def _clean(d):
            return d[:10].replace("-", "") if d else "lifetime"

        filename = f"{system_key}_{abbr}_{_clean(start)}_{_clean(end)}.csv"
        path = os.path.join(output_dir, filename)

        rows = []
        for item in (data or []):
            rows.append({
                "timestamp": item.get("timestamp"),
                "systemKey": system_key,
                "plantName": plant_name,
                "abbreviation": abbr,
                "value": item.get("value"),
                "interval": interval,
                "Einheit": unit,
            })

        df = pd.DataFrame(rows)
        if "timestamp" in df.columns:
            df.sort_values(by="timestamp", inplace=True)

        df.to_csv(path, sep=";", index=False, encoding="utf-8", header=True)
        print(f"Environmental-Savings CSV erstellt: {path}")
        return path
