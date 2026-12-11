<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/banner-dark.svg">
  <img alt="meteocontrol_api" src="docs/banner-light.svg">
</picture>

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-CSV--Export-150458?logo=pandas&logoColor=white)

Python-Paket, um Anlagendaten aus der VCOM API von meteocontrol abzurufen und als CSV zu speichern.

Dies ist ein privates Projekt und keine offizielle Bibliothek der meteocontrol GmbH.

[Funktionen](#funktionen) · [Installation](#installation) · [Zugangsdaten](#zugangsdaten) · [Beispiel](#beispiel) · [Ausgabe](#ausgabe) · [Grenzen der API](#grenzen-der-api) · [Zu beachten](#zu-beachten) · [Dokumentation](#dokumentation)

## Funktionen

| Bereich | Klasse | Inhalt |
| --- | --- | --- |
| Anlagen | `SystemData`, `TechnicalData` | Anlagenliste und technische Daten |
| Zähler | `MeterData` | Messwerte und CSV-Export |
| Wechselrichter | `InverterData` | Messwerte und CSV-Export |
| Sensoren | `SensorData` | Messwerte und CSV-Export |
| Stringboxen | `StringboxData` | Messwerte und CSV-Export |
| Statusgeräte | `StatusData` | Messwerte und CSV-Export |
| Parkregler (PPC) | `PowerPlantControllerData` | Messwerte und CSV-Export |
| Basisdaten | `BasicData` | Allgemeine Messwerte der Anlage |
| Einsparungen | `EnvironmentalSavings` | CO2- und Baum-Äquivalente |

Lange Zeiträume lassen sich mit `TimeIntervalSplitter` und `MultiRequestHandler` monatsweise abfragen und zusammenführen.

```mermaid
flowchart LR
    A[VCOM API] --> B[MeteocontrolClient]
    B --> C[Datenklassen]
    C --> D[pandas]
    D --> E[CSV-Datei]
```

## Installation

Benötigt Python 3.10 oder neuer und einen VCOM-Zugang mit API-Key.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Zugangsdaten

Benutzername und Passwort sind dieselben wie für VCOM. Den API-Key finden Partner in VCOM unter Portfolio > Administration > "VCOM API".

Im Ordner, aus dem das Skript gestartet wird, eine Datei `shell.env` anlegen. Für das Paket selbst sind nur die ersten drei Einträge nötig:

```bash
# --- Zugangsdaten ---
VCOM_USERNAME=dein-benutzername
VCOM_PASSWORD=dein-passwort
VCOM_API_KEY=dein-api-key
```

Optional lässt sich mit `VCOM_BASE_URL` eine andere API-Adresse setzen. Standard ist `https://api.meteocontrol.de`.

<details>
<summary>Weitere Einträge für eigene Skripte</summary>

Ich nutze die Datei außerdem für die Einstellungen meiner eigenen Skripte. Das Paket wertet diese Einträge nicht aus, sie müssen im eigenen Skript mit `os.getenv` gelesen werden:

```bash
# --- Zielsystem ---
VCOM_TEST_SYSTEM=ABCDE

# --- Auswahl Geräte (optional, mehrere IDs mit Komma getrennt) ---
#VCOM_TEST_METER=123456
#VCOM_TEST_SENSOR=123456
#VCOM_TEST_PPC=123456
#VCOM_TEST_INVERTER=Id123456.1
#VCOM_TEST_STATUS=123456
#VCOM_TEST_STRINGBOX=123456

# --- Zeitraum (ISO mit Offset) ---
VCOM_TEST_START=2026-01-01T00:00:00+01:00
VCOM_TEST_END=2026-01-31T23:59:00+01:00

# --- Auflösung und API-Parameter ---
#VCOM_RES_BASICS=fifteen-minutes
VCOM_RES_METER=fifteen-minutes
#VCOM_RES_SENSOR=fifteen-minutes
#VCOM_RES_PPC=fifteen-minutes
VCOM_RES_INVERTER=fifteen-minutes
VCOM_INCLUDE_INTERVAL=

# --- Abkürzungen (optional) ---
#VCOM_BASIC_ABBRS=E_Z_EVU
VCOM_METER_ABBRS=
#VCOM_SENSOR_ABBRS=SRAD,T1,T2
VCOM_INVERTER_ABBRS=
#VCOM_PPC_ABBRS=PPC_P_AC_INV,PPC_P_SET_REL

# --- Export ---
VCOM_EXPORT_DECIMAL_COMMA=
VCOM_WRITE_XLSX=

# --- Ausgabeordner ---
OUTPUT_DIR=out
```

</details>

`shell.env` enthält Zugangsdaten und gehört nicht ins Repository.

## Beispiel

```python
from meteocontrol_api import MeteocontrolClient, SystemData, MeterData

client = MeteocontrolClient()

# Verfügbare Anlagen
for system in SystemData(client).fetch_systems():
    print(system["key"], system["name"])

# Zähler einer Anlage
for meter in MeterData(client, "ABCDE").fetch_all_meters():
    print(meter["id"], meter["name"])

# Messwerte abrufen und speichern
meter = MeterData(client, "ABCDE", "123456", "M_AC_E_EXP")
start = "2026-01-01T00:00:00+01:00"
end = "2026-01-31T23:59:00+01:00"

data = meter.fetch_measurements(start, end)
meter.export_measurements_to_csv(
    data, "ABCDE", "123456", "M_AC_E_EXP", start, end, output_dir="out"
)
```

`ABCDE`, `123456` und `M_AC_E_EXP` durch die Werte der eigenen Anlage ersetzen.

## Ausgabe

Die CSV-Datei eines Zählers ist so aufgebaut (Werte frei erfunden):

```
timestamp;systemKey;plantName;meterName;abbreviation;value;interval;Einheit
2026-01-01T12:00:00+01:00;ABCDE;Beispiel Anlage;Zähler 1;M_AC_E_EXP;12.5;PT15M;kWh
```

## Grenzen der API

Maximaler Zeitraum pro Messwert-Abfrage eines Geräts:

| Auflösung | Zeitraum |
| --- | --- |
| `minute` | 1 Tag |
| `interval`, `fifteen-minutes`, `thirty-minutes`, `hour` | 31 Tage |
| `day` | 60 Tage |
| `month` | 1 Jahr |
| `year` | unbegrenzt |

Die Zahl der Aufrufe ist je nach gebuchtem Paket auf 30 bis 360 pro Minute und 500 bis 150.000 pro Tag begrenzt. Darüber antwortet die API mit HTTP 429. Das Paket bremst nicht selbst, bei großen Abfragen muss man darauf achten.

## Zu beachten

- Das Paket meldet sich mit Basic Auth an. Die API-Dokumentation führt dieses Verfahren als veraltet und bietet OAuth als Ersatz.
- Die Prüfung des SSL-Zertifikats ist derzeit abgeschaltet (`verify=False` in `client.py`). In fremden Netzwerken sollte man das Paket so nicht verwenden.
- `MergeExport.save_merged_data` verschiebt Zeitstempel standardmäßig um 2 Stunden. Mit `hours_offset=0` bleiben sie unverändert.

## Dokumentation

- [VCOM API Referenz](https://meteocontrol.github.io/vcom-api/)
- [FAQ zur VCOM API Schnittstelle](https://zammad.meteocontrol.de/help/de-de/30-faqs/106-vcom-vcom-api-schnittstelle)

Welche Endpunkte verfügbar sind, hängt vom Partnerzugang und von der Anlage ab.
