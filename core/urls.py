from core.views import RoutePlanView,RouteMapView
from django.urls import path

urlpatterns = [
    path('plan/', RoutePlanView.as_view(), name='route_plan_view'),
    path("map/", RouteMapView.as_view(), name="route-map"),
]