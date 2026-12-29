import csv
from functools import lru_cache
from pathlib import Path
from statistics import median

from django.conf import settings

from core.utils import find_city

CANADIAN_PROVINCES = {"AB", "BC", "MB", "NB", "NS", "ON", "QC", "SK", "YT"}


@lru_cache(maxsize=1)
def get_fuel_stations():
    """Return every US fuel station with its price and coordinates."""
    file_path = Path(settings.BASE_DIR) / "fuel-prices-for-be-assessment.csv"
    stations = {}
    prices = {}

    with open(file_path, encoding="utf-8") as file:
        for row in csv.DictReader(file):
            state = row["State"].strip()
            if state in CANADIAN_PROVINCES:
                continue

            station_id = row["OPIS Truckstop ID"]
            prices.setdefault(station_id, []).append(float(row["Retail Price"]))

            # a station can appear many times, so keep its details once
            if station_id not in stations:
                stations[station_id] = {
                    "name": row["Truckstop Name"].strip(),
                    "address": row["Address"].strip(),
                    "city": row["City"].strip(),
                    "state": state,
                }

    located = []
    for station_id, station in stations.items():
        try:
            city = find_city(f"{station['city']}, {station['state']}")
        except ValueError:
            continue  # the city is not in our cities file

        station["price"] = median(prices[station_id])
        station["coords"] = city["coords"]
        located.append(station)

    return located