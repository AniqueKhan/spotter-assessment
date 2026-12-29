from unittest.mock import Mock, patch

import requests
from django.test import SimpleTestCase
from rest_framework.exceptions import NotFound

from core.fuel import plan_fuel
from core.routing import METERS_PER_MILE, get_route
from core.stations import get_fuel_stations
from core.utils import find_city


def station(mile, price):
    return {"name": f"Station {mile}", "mile": mile, "price": price}


class FindCityTests(SimpleTestCase):
    def test_finds_city_with_state(self):
        self.assertEqual(find_city(" dallas , tx ")["name"], "Dallas, TX")

    def test_state_is_optional_when_the_name_is_unique(self):
        self.assertEqual(find_city("chicago")["name"], "Chicago, IL")

    def test_asks_for_state_when_the_name_repeats(self):
        with self.assertRaisesMessage(ValueError, "more than one state"):
            find_city("Dallas")

    def test_rejects_places_outside_the_usa(self):
        with self.assertRaisesMessage(ValueError, "not found in the USA"):
            find_city("Toronto, ON")


class FuelStationTests(SimpleTestCase):
    def test_loads_us_stations_once_each(self):
        stations = get_fuel_stations()
        self.assertEqual(len(stations), 6614)
        self.assertNotIn("ON", {s["state"] for s in stations})


class PlanFuelTests(SimpleTestCase):
    def test_buys_just_enough_to_reach_a_cheaper_station(self):
        plan = plan_fuel([station(0, 4.0), station(200, 3.0)], 600)
        self.assertEqual(plan["start_fuel"]["gallons"], 20)
        self.assertEqual(plan["fuel_stops"][0]["gallons"], 40)
        self.assertEqual(plan["total_fuel_cost"], 200)  # 20 x $4 + 40 x $3

    def test_fills_up_when_later_fuel_costs_more(self):
        plan = plan_fuel([station(0, 3.0), station(400, 4.0)], 700)
        self.assertEqual(plan["start_fuel"]["gallons"], 50)
        self.assertEqual(plan["fuel_stops"][0]["gallons"], 20)

    def test_skips_a_stop_that_saves_very_little(self):
        plan = plan_fuel([station(0, 3.00), station(200, 2.99)], 400)
        self.assertEqual(plan["fuel_stops"], [])

    def test_fails_when_the_gap_is_over_500_miles(self):
        with self.assertRaises(NotFound):
            plan_fuel([station(0, 3.0), station(501, 3.0)], 900)

    def test_marks_the_start_price_as_an_estimate(self):
        plan = plan_fuel([station(100, 3.0)], 300)
        self.assertTrue(plan["start_fuel"]["price_is_estimate"])


class RoutePlanApiTests(SimpleTestCase):
    trip = {"start_location": "Chicago", "finish_location": "Dallas, TX"}

    def setUp(self):
        get_route.cache_clear()

    def post(self, data):
        return self.client.post("/route/plan/", data, content_type="application/json")

    def osrm_response(self):
        route = {
            "distance": 900 * METERS_PER_MILE,
            "duration": 15 * 3600,
            "geometry": {
                "type": "LineString",
                "coordinates": [[-87.62, 41.88], [-90.2, 38.6], [-93.3, 37.2], [-96.8, 32.8]],
            },
        }
        return Mock(json=lambda: {"code": "Ok", "routes": [route]})

    @patch("core.routing.requests.get")
    def test_plan_and_map_use_one_routing_call(self, mock_get):
        mock_get.return_value = self.osrm_response()

        response = self.post(self.trip)
        plan = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(plan["distance_miles"], 900)
        self.assertEqual(plan["fuel"]["total_gallons"], 90)

        self.post(self.trip)
        map_response = self.client.get(plan["map_url"])
        self.assertEqual(map_response.status_code, 200)
        self.assertEqual(mock_get.call_count, 1)

    @patch("core.routing.requests.get")
    def test_bad_city_never_calls_the_routing_api(self, mock_get):
        response = self.post({"start_location": "Dallas", "finish_location": "Chicago"})
        self.assertEqual(response.status_code, 400)
        mock_get.assert_not_called()

    @patch("core.routing.requests.get", side_effect=requests.Timeout)
    def test_timeout_returns_a_clear_message(self, mock_get):
        response = self.post(self.trip)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"], "The routing service took too long.")