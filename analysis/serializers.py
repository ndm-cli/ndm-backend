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
class AnalyzeNetworkMetricsSerializer(serializers.Serializer):
    connect_events = serializers.IntegerField()
    unique_ips = serializers.IntegerField()
    unique_ports = serializers.IntegerField()
    unique_targets = serializers.IntegerField()


class AnalyzeDataAccessMetricsSerializer(serializers.Serializer):
    read_files = serializers.IntegerField()
    opened_files = serializers.IntegerField()
    unique_files = serializers.IntegerField()
    written_files = serializers.IntegerField()
    file_extensions = serializers.DictField(child=serializers.IntegerField())


class AnalyzeProcessMetricsSerializer(serializers.Serializer):
    fork_events = serializers.IntegerField()
    clone_events = serializers.IntegerField()
    execve_events = serializers.IntegerField()
    executed_processes = serializers.IntegerField()


class AnalyzeDataQualityMetricsSerializer(serializers.Serializer):
    total_events = serializers.IntegerField()
    dropped_events = serializers.IntegerField()
    malformed_events = serializers.IntegerField()


class AnalyzeMetricsSerializer(serializers.Serializer):
    network = AnalyzeNetworkMetricsSerializer()
    data_access = AnalyzeDataAccessMetricsSerializer()
    process = AnalyzeProcessMetricsSerializer()
    data_quality = AnalyzeDataQualityMetricsSerializer()


class AnalyzeAnalysisSerializer(serializers.Serializer):
    errors = serializers.CharField()
    status = serializers.CharField()
    metrics = AnalyzeMetricsSerializer()
    implementation = serializers.CharField()


class AnalyzeResponseSerializer(serializers.Serializer):
    package = serializers.CharField()
    version = serializers.CharField()
    cached = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    duration_ms = serializers.IntegerField(allow_null=True)
    analysis = AnalyzeAnalysisSerializer()


class AnalyzeResponseStartedSerializer(serializers.Serializer):
    job_id = serializers.CharField(allow_blank=True)
    status = serializers.CharField(allow_blank=True)


class AnalyzeResponseErrorSerializer(serializers.Serializer):
    package = serializers.CharField(required=False)
    version = serializers.CharField(required=False)
