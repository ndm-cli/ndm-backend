from rest_framework import serializers


class AnalyzeSerializer(serializers.Serializer):
    package = serializers.CharField(
        max_length=255,
        required=True,
        help_text="Name of the npm package.",
    )

    version = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        allow_null=True,
        help_text="Version of the npm package. If not provided, the latest version will be used.",
    )

    def validate_package(self, value):
        value = value.strip().lower()

        if not value:
            raise serializers.ValidationError("Package name cannot be empty.")

        return value


# This serializer is only used for drf-spectacular
class AnalyzeResponseSerializer(serializers.Serializer):
    package = serializers.CharField()
    version = serializers.CharField()
    cached = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    duration_ms = serializers.IntegerField(allow_null=True)
    analysis = serializers.JSONField()

class AnalyzeResponseStartedSerializer(serializers.Serializer):
    job_id = serializers.CharField()
    status = serializers.CharField()

class AnalyzeResponseErrorSerializer(serializers.Serializer):
    package = serializers.CharField(required=False)
    version = serializers.CharField(required=False)