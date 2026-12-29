from urllib.parse import urlencode

from django.shortcuts import render
from django.urls import reverse
from rest_framework.response import Response
from rest_framework.views import APIView

from core.fuel import plan_fuel
from core.matching import get_stations_near_route
from core.routing import get_route
from core.serializers import RoutePlanSerializer


def build_plan(data):
    """Check the input, then return the full trip plan."""
    serializer = RoutePlanSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    start = serializer.validated_data["start_location"]
    finish = serializer.validated_data["finish_location"]

    route = get_route(start["coords"], finish["coords"])
    stations = get_stations_near_route(route["geometry"], route["distance_miles"])

    return {
        "start": start["name"],
        "finish": finish["name"],
        "distance_miles": round(route["distance_miles"], 1),
        "duration_hours": round(route["duration_hours"], 1),
        "fuel": plan_fuel(stations, route["distance_miles"]),
        "route": route["geometry"],
    }


class RoutePlanView(APIView):
    def post(self, request):
        plan = build_plan(request.data)
        query = urlencode({
            "start_location": plan["start"],
            "finish_location": plan["finish"],
        })
        map_url = request.build_absolute_uri(f"{reverse('route-map')}?{query}")
        return Response({"map_url": map_url, **plan})


class RouteMapView(APIView):
    def get(self, request):
        return render(request, "core/map.html", {"plan": build_plan(request.query_params)})