import numpy as np

from core.stations import get_fuel_stations

MILES_PER_DEGREE = 69.0
SAMPLE_EVERY_MILES = 2
MAX_MILES_FROM_ROUTE = 10


def get_stations_near_route(geometry, distance_miles):
    """Return the stations close to the route, in the order you drive past them."""
    points = np.array(geometry["coordinates"])  # each point is (longitude, latitude)
    lngs, lats = points[:, 0], points[:, 1]

    # how many miles into the trip each point is
    lat_steps = np.diff(lats) * MILES_PER_DEGREE
    lng_steps = np.diff(lngs) * MILES_PER_DEGREE * np.cos(np.radians(lats[1:]))
    miles = np.concatenate([[0], np.cumsum(np.hypot(lat_steps, lng_steps))])
    miles *= distance_miles / miles[-1]  # match the distance OSRM gave us

    # one point every 2 miles is enough, instead of thousands
    sample_miles = np.arange(0, distance_miles, SAMPLE_EVERY_MILES)
    sample_lats = np.interp(sample_miles, miles, lats)
    sample_lngs = np.interp(sample_miles, miles, lngs)

    nearby = []
    for station in get_fuel_stations():
        lat, lng = station["coords"]
        lat_gap = (sample_lats - lat) * MILES_PER_DEGREE
        lng_gap = (sample_lngs - lng) * MILES_PER_DEGREE * np.cos(np.radians(lat))
        gaps = np.hypot(lat_gap, lng_gap)
        closest = gaps.argmin()

        if gaps[closest] <= MAX_MILES_FROM_ROUTE:
            nearby.append({**station, "mile": round(float(sample_miles[closest]), 1)})

    return sorted(nearby, key=lambda station: station["mile"])