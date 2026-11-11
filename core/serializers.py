from rest_framework import serializers


# This serializer is only used for drf-spectacular
class HealthCheckResponseSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)
    service = serializers.CharField(read_only=True)
