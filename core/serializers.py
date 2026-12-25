from rest_framework import serializers


# This serializer is only used for drf-spectacular
class HealthCheckResponseSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)
    service = serializers.CharField(read_only=True)


# This serializer is only used for drf-spectacular
class BackendModeResponseSerializer(serializers.Serializer):
    collector_mode = serializers.BooleanField(read_only=True)
    delete_logs = serializers.BooleanField(read_only=True)
