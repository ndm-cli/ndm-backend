from django.contrib import admin
from unfold.admin import ModelAdmin

from monitoring.models import Monitor, MonitorCheck
# Register your models here.

@admin.register(Monitor)
class MonitorAdmin(ModelAdmin):
    list_display = ["name", "url", "enabled"]
    list_filter = ["enabled", "created_at"]
    search_fields = ["name", "url"]

@admin.register(MonitorCheck)
class MonitorCheckAdmin(ModelAdmin):
    list_display = ["monitor", "is_up", "response_time_ms", "status_code", "checked_at"]
    list_filter = ["is_up", "checked_at"]
    search_fields = ["monitor__name"]
    autocomplete_fields = ["monitor"]