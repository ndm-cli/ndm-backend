from django.contrib import admin

from analysis.models import Analysis

@admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = ('package', 'version', 'created_at')
    list_filter = ('created_at',)
