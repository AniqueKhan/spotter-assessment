import csv
from functools import lru_cache
from django.conf import settings
from pathlib import Path


@lru_cache(maxsize=1)
def get_us_cities():
    """Return {city: {state: {"name": ..., "coords": (lat, lng)}}}."""
    file_path = Path(settings.BASE_DIR) / "us-cities.csv"
    cities = {}

    with open(file_path, encoding="utf-8") as file:
        for row in csv.DictReader(file):
            city = row["CITY"].strip()
            state = row["STATE_CODE"].strip()
            match = {
                "name": f"{city}, {state}",
                "coords": (float(row["LATITUDE"]), float(row["LONGITUDE"])),
            }
            # keep the first row if a city repeats in the same state
            cities.setdefault(city.casefold(), {}).setdefault(state, match)

    return cities


def find_city(location):
    """Find a US city from "Chicago" or "Dallas, TX". Raises ValueError if unclear."""
    city, _, state = location.partition(",")
    city, state = city.strip(), state.strip().upper()
    matches = get_us_cities().get(city.casefold(), {})

    if state:
        if state not in matches:
            raise ValueError(f"{city}, {state} was not found in the USA.")
        return matches[state]

    if not matches:
        raise ValueError(f"{city} was not found in the USA.")

    if len(matches) > 1:
        states = ", ".join(sorted(matches))
        raise ValueError(f"{city} exists in more than one state. Add one of: {states}.")

    return next(iter(matches.values()))