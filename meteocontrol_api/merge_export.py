from __future__ import annotations

import os
from typing import Iterable, List, Dict, Optional

import pandas as pd
from meteocontrol_api.system_data import SystemData


class MergeExport:
    """
    Führt zusammengeführte Messdaten in eine CSV-Datei aus.
    - dedupliziert per 'timestamp'
    - sortiert nach 'timestamp'
    - ergänzt 'plantName', 'systemKey', 'abbreviation'
    - verschiebt optional Timestamps um X Stunden (default: +2h)
    """

    def __init__(self, client):
        self.client = client
        self.systems = SystemData(client)

    def _plant_name(self, system_key: str) -> str:
        try:
            data = self.systems.fetch_systems()
            return next((s.get("name") for s in data if s.get("key") == system_key), "Unbekannt")
        except Exception as e:
            print(f"Fehler beim Abrufen des Systemnamens: {e}")
            return "Unbekannt"

    @staticmethod
    def _clean_date_for_filename(iso_dt: str) -> str:
        return (iso_dt or "")[:10].replace("-", "")

    @staticmethod
    def _ensure_outdir(output_dir: Optional[str]) -> str:
        if not output_dir:
            return os.getcwd()
        os.makedirs(output_dir, exist_ok=True)
        return output_dir

    @staticmethod
    def _shift_timestamps_inplace(df: pd.DataFrame, hours_offset: Optional[int]) -> None:
        """
        Verschiebt df['timestamp'] inplace um 'hours_offset' Stunden.
        Funktioniert robust für ISO mit/ohne Zeitzone. Bei Parsing-Problemen: Werte bleiben unverändert.
        """
        if hours_offset in (None, 0) or "timestamp" not in df.columns:
            return
        try:
            ts = pd.to_datetime(df["timestamp"], errors="coerce", utc=False)
            # Zeitstempel ohne Zeitzone gelten als UTC
            ts_utc = ts.dt.tz_localize("UTC", nonexistent="NaT", ambiguous="NaT") if ts.dt.tz is None else ts
            shifted = ts_utc + pd.to_timedelta(hours_offset, unit="h")
            # ISO-String mit Offset (+00:00) zurückschreiben
            df["timestamp"] = shifted.dt.tz_convert("UTC").dt.strftime("%Y-%m-%dT%H:%M:%S%z")
            # +0000 in +00:00 umwandeln
            df["timestamp"] = df["timestamp"].str.replace(r"(\+|\-)(\d{2})(\d{2})$", r"\1\2:\3", regex=True)
        except Exception:
            # Bei Fehlern bleiben die Werte unverändert
            pass

    def save_merged_data(
        self,
        data: Iterable[Dict],
        system_key: str,
        abbreviation: str,
        start_date: str,
        end_date: str,
        meter_id: Optional[str] = None,
        *,
        output_dir: Optional[str] = None,
        hours_offset: Optional[int] = 2,  # Zeitverschiebung in Stunden
    ) -> str:
        """
        Speichert zusammengeführte Messdaten in eine CSV-Datei.

        :param data: Iterable mit Messobjekten (mind. 'timestamp', 'value' empfohlen)
        :param system_key: System-Key
        :param abbreviation: Abkürzung
        :param start_date: ISO Start
        :param end_date: ISO Ende
        :param meter_id: optional, nur für den Dateinamen
        :param output_dir: Zielordner (wird angelegt)
        :param hours_offset: Stundenverschiebung der Timestamps (None/0 = aus)
        :return: Pfad zur CSV
        """
        rows: List[Dict] = list(data)
        df = pd.DataFrame(rows)

        if df.empty:
            # Leere CSV mit Spaltenköpfen
            df = pd.DataFrame(columns=["timestamp", "value", "interval"])

        # Zeitstempel verschieben
        self._shift_timestamps_inplace(df, hours_offset)

        # Dedupe + Sort
        if "timestamp" in df.columns:
            df.drop_duplicates(subset=["timestamp"], inplace=True)
            df.sort_values(by="timestamp", inplace=True)

        # Kontextspalten
        df["systemKey"] = system_key
        df["abbreviation"] = abbreviation
        df["plantName"] = self._plant_name(system_key)

        # Dateiname
        start_clean = self._clean_date_for_filename(start_date)
        end_clean = self._clean_date_for_filename(end_date)
        filename = (
            f"{abbreviation}_{meter_id}_{start_clean}_{end_clean}.csv"
            if meter_id else f"{abbreviation}_{start_clean}_{end_clean}.csv"
        )

        outdir = self._ensure_outdir(output_dir)
        filepath = os.path.join(outdir, filename)
        df.to_csv(filepath, sep=";", index=False, encoding="utf-8", header=True)

        print(f"Zusammengeführte CSV-Datei erstellt: {filepath}")
        return filepath
