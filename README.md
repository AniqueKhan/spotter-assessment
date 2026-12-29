# Fuel Route Planner

A Django API that plans a road trip between two US cities. It returns the route, the most cost effective places to buy fuel, the total fuel cost, and a link to a map.

The vehicle has a range of 500 miles and does 10 miles per gallon.

## Setup

You need Python 3.12 or newer.

```bash
git clone https://github.com/AniqueKhan/spotter-assessment.git
cd spotter-assessment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 manage.py runserver
```

No API key, migrations or data import are needed.

## Usage

`POST http://localhost:8000/route/plan/`

```json
{
  "start_location": "Chicago, IL",
  "finish_location": "Dallas, TX"
}
```

Response (shortened):

```json
{
  "map_url": "http://localhost:8000/route/map/?start_location=Chicago%2C+IL&finish_location=Dallas%2C+TX",
  "start": "Chicago, IL",
  "finish": "Dallas, TX",
  "distance_miles": 913.4,
  "duration_hours": 17.1,
  "fuel": {
    "start_fuel": {
      "name": "QUIKTRIP #7208",
      "city": "Bellwood",
      "state": "IL",
      "price": 3.199,
      "mile": 0,
      "price_is_estimate": false,
      "gallons": 30.4,
      "cost": 97.25
    },
    "fuel_stops": [
      {
        "name": "QUIKTRIP #605",
        "city": "Saint Louis",
        "state": "MO",
        "price": 2.899,
        "mile": 304.0,
        "gallons": 20.6,
        "cost": 59.72
      }
    ],
    "total_gallons": 91.34,
    "total_fuel_cost": 273.92
  },
  "route": { "type": "LineString", "coordinates": ["..."] }
}
```

Open `map_url` in a browser to see the route and fuel stops on a map.

The state is optional when only one state has a city with that name, so `Chicago` works. `Dallas` exists in nine states, so the API asks you to add one.

| Status | When |
|---|---|
| 400 | A location is missing, unknown, unclear, or both are the same |
| 404 | There is no road between the places, or no fuel station within range |
| 500 | The routing service is slow or unavailable |

## How it works

1. **Check the locations.** Cities are looked up in a local list of US cities, which also gives their coordinates. No geocoding API is needed.
2. **Get the route.** One call to [OSRM](https://project-osrm.org/), a free routing service. Routes are kept in memory, so a repeat request or opening the map does not call it again.
3. **Find nearby stations.** Stations within 10 miles of the route are kept, along with how far into the trip each one is.
4. **Choose the fuel stops.** Dynamic programming finds the cheapest plan. At each station there are two sensible choices: buy just enough to reach the next stop, or fill the tank.

| File | What it does |
|---|---|
| `core/utils.py` | Looks up US cities |
| `core/routing.py` | Calls OSRM |
| `core/stations.py` | Loads and cleans the fuel prices |
| `core/matching.py` | Finds stations near the route |
| `core/fuel.py` | Chooses where to buy fuel and how much |
| `core/views.py` | The API and the map page |

## Decisions

- **The vehicle starts empty** and buys its first fuel at the start, so the total covers the whole trip. If no station is within 25 miles of the start, the price of the first station on the route is used and marked with `price_is_estimate`.
- **A stop has to be worth it.** Each stop counts as an extra $5 when plans are compared. On Chicago to Dallas, the lowest price plan needs 4 stops and costs $273.88. This one needs 2 stops and costs $273.92. The $5 is never included in the reported cost.
- **Median price.** Some stations are listed several times with different prices and no dates, so the median is used.
- **Canadian stations are removed**, because trips are within the USA.
- **No database.** The data is small and never changes while the app runs, so it is read from the CSV files once and kept in memory.

## Limits

- The fuel price file has no coordinates, so a station's position is the centre of its city, not the exact highway exit.
- 12 of the 6,626 US stations are left out, because their city is not in the cities list.
- The extra miles to leave the route and reach a station are not counted.
- The plan can use the full 500 mile range, with no reserve in the tank.
- OSRM's public server gives car routes, not truck routes, and is meant for demos. A real product would use its own routing server.

## Tests

```bash
python3 manage.py test
```

The tests do not need the internet. The routing service is replaced with a fake one.

## Credits

- Routes: [OSRM](https://project-osrm.org/)
- Map: [Leaflet](https://leafletjs.com/) and [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors
- Cities: [US Cities Database](https://github.com/kelvins/US-Cities-Database) by Kelvin S. do Prado, MIT License
