from rest_framework.serializers import Serializer, CharField, ValidationError

from core.utils import find_city


class RoutePlanSerializer(Serializer):
    start_location = CharField()
    finish_location = CharField()

    def validate_start_location(self, value):
        return self._locate(value)

    def validate_finish_location(self, value):
        return self._locate(value)

    def validate(self, attrs):
        if attrs["start_location"]["coords"] == attrs["finish_location"]["coords"]:
            raise ValidationError("Start and finish must be different.")
        return attrs

    def _locate(self, value):
        try:
            return find_city(value)
        except ValueError as exc:
            raise ValidationError(str(exc))