from functools import lru_cache
from rest_framework.exceptions import NotFound

MAX_RANGE_MILES = 500
MILES_PER_GALLON = 10
START_AREA_MILES = 25  # stations this close to the start can sell the first fuel
SECTION_MILES = 10  # keep only the cheapest station in each section
STOP_PENALTY = 5  # dollars, only used to compare plans, never shown


def plan_fuel(stations, distance_miles):
    """Choose where to buy fuel and how much. The vehicle starts empty."""
    if not stations:
        raise NotFound("No fuel stations found near this route.")

    places = _get_places(stations, distance_miles)
    finish = len(places) - 1

    @lru_cache(maxsize=None)
    def cheapest_from(here, fuel):
        """Return (cost, next place, miles of fuel to buy) for the rest of the trip."""
        if here == finish:
            return 0, None, 0

        best = (float("inf"), None, 0)
        for there in range(here + 1, len(places)):
            gap = places[there]["mile"] - places[here]["mile"]
            if gap > MAX_RANGE_MILES:
                break

            # the two sensible choices: just enough to get there, or a full tank
            for tank in (gap, MAX_RANGE_MILES):
                buy = tank - fuel
                if buy <= 0:
                    continue
                cost = buy / MILES_PER_GALLON * places[here]["price"] + STOP_PENALTY
                cost += cheapest_from(there, tank - gap)[0]
                if cost < best[0]:
                    best = (cost, there, buy)
        return best

    if cheapest_from(0, 0)[0] == float("inf"):
        raise NotFound("There is a gap of over 500 miles without a fuel station.")
    
    # follow the best choices from start to finish
    purchases = []
    here, fuel = 0, 0
    while here != finish:
        _, there, buy = cheapest_from(here, fuel)
        gallons = buy / MILES_PER_GALLON
        purchases.append({
            **places[here],
            "gallons": round(gallons, 2),
            "cost": round(gallons * places[here]["price"], 2),
        })
        fuel = fuel + buy - (places[there]["mile"] - places[here]["mile"])
        here = there

    return {
        "start_fuel": purchases[0],
        "fuel_stops": purchases[1:],
        "total_gallons": round(distance_miles / MILES_PER_GALLON, 2),
        "total_fuel_cost": round(sum(p["cost"] for p in purchases), 2),
    }


def _get_places(stations, distance_miles):
    """The start, the cheapest station in each section, then the finish."""
    near_start = [s for s in stations if s["mile"] <= START_AREA_MILES]
    # if nothing is near the start, use the first station's price as an estimate
    first = min(near_start, key=lambda s: s["price"]) if near_start else stations[0]

    sections = {}
    for station in stations:
        if station["mile"] <= START_AREA_MILES:
            continue
        section = station["mile"] // SECTION_MILES
        if section not in sections or station["price"] < sections[section]["price"]:
            sections[section] = station

    start = {**first, "mile": 0, "price_is_estimate": not near_start}
    return [start, *sections.values(), {"mile": distance_miles}]