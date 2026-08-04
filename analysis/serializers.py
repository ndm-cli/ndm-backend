from rest_framework import serializers


class AnalyzeSerializer(serializers.Serializer):
    package = serializers.CharField(max_length=255)
    version = serializers.CharField(max_length=100)