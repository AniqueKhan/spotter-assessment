from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response


class RoutePlanView(APIView):
    def post(self,request):
        try:
            data = request.data
            
            if not data.get("start_location") or not data.get("finish_location"):
                return Response({"error": "Please provide both start and end locations."}, status=400)
            
            return Response({"message": "Welcome to the Fuel Route Planner API"})
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=500)