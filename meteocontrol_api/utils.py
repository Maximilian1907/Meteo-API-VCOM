# utils.py
from meteocontrol_api.meter_data import MeterData
from meteocontrol_api.basic_data import BasicData

def get_data_handler(client, system_key, abbreviation, meter_id=None):
    if meter_id:
        return MeterData(client, system_key, meter_id, abbreviation)
    else:
        return BasicData(client, system_key)
