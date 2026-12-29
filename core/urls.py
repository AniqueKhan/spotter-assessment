from core.views import RoutePlanView
from django.urls import path

urlpatterns = [
    path('', RoutePlanView.as_view(), name='route_plan_view'),
]