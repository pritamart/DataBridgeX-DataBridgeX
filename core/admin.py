from django.contrib import admin
from .models import Connection

@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = ("name", "connector_type", "created_by", "created_at")
    search_fields = ("name", "connector_type")
    list_filter = ("connector_type",)
