from django.contrib import admin
from unfold.admin import ModelAdmin

from analysis.models import Analysis


@admin.register(Analysis)
class AnalysisAdmin(ModelAdmin):
    list_display = ("package", "version", "created_at", "last_accessed")
    list_display_links = ("package",)
    list_filter = ("created_at",)
    search_fields = ("package",)
