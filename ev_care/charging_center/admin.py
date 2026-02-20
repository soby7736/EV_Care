from django.contrib import admin
from charging_center.models import *

# Register your models here.

@admin.register(Connector)
class ConnectorAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(ChargingStations)
class ChargingStationAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_approved')
    list_filter = ('is_approved',)
    filter_horizontal = ('connectors',)