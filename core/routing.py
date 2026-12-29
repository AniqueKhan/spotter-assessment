import requests
from functools import lru_cache
from rest_framework.exceptions import APIException, NotFound

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
METERS_PER_MILE = 1609.344


@lru_cache(maxsize=100)
def get_route(start, finish):
    start_lat,start_long = start
    finish_lat,finish_long = finish

    # OSRM wants longitude first
    url = f"{OSRM_URL}/{start_long},{start_lat};{finish_long},{finish_lat}"

    try:
        response = requests.get(url, params={"overview": "full", "geometries": "geojson"},
            headers={"User-Agent": "fuel-route-planner"},
            timeout=10,)
        data = response.json()
    except requests.Timeout:
        raise APIException("The routing service took too long.")
    except requests.RequestException:
        raise APIException("The routing service is not available.")

    code = data.get("code")
    if code in ("NoRoute", "NoSegment"):
        raise NotFound("No drivable route between these places.")
    if code != "Ok":
        raise APIException("The routing service returned an error.")

    route = data["routes"][0]
    return {
        "distance_miles": route["distance"] / METERS_PER_MILE,
        "duration_hours": route["duration"] / 3600,
        "geometry": route["geometry"],
        
    }