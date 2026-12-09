from django.contrib import admin

from .models import BloodRequest


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = (
        "patient_name",
        "blood_group",
        "bags_needed",
        "urgency",
        "hospital_name",
        "area",
        "needed_by",
        "status",
        "created_by",
    )
    list_filter = ("status", "urgency", "blood_group", "area__district")
    search_fields = ("patient_name", "hospital_name", "contact_name", "contact_phone")
    list_select_related = ("area__district", "created_by")
    list_editable = ("status",)
    date_hierarchy = "needed_by"
    readonly_fields = ("created_at", "updated_at")
