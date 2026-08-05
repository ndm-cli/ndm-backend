from rest_framework import serializers


class AnalyzeSerializer(serializers.Serializer):
    package = serializers.CharField(
        max_length=255,
        required=True,
    )

    version = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    def validate_package(self, value):
        value = value.strip().lower()

        if not value:
            raise serializers.ValidationError("Package name cannot be empty.")

        return value