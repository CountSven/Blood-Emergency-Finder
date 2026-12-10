from django.contrib import admin

from .models import Donation, Donor


class DonationInline(admin.TabularInline):
    model = Donation
    extra = 0
    fields = ("date", "hospital", "blood_request", "note")
    raw_id_fields = ("blood_request",)


@admin.register(Donor)
class DonorAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "blood_group",
        "area",
        "phone",
        "last_donation_date",
        "eligible_now",
        "is_available",
    )
    list_filter = ("blood_group", "is_available", "gender", "area__district")
    search_fields = ("full_name", "phone", "user__username", "area__name")
    list_select_related = ("area__district",)
    list_editable = ("is_available",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [DonationInline]

    @admin.display(boolean=True, description="Eligible now")
    def eligible_now(self, obj):
        return obj.is_eligible


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ("donor", "date", "hospital", "blood_request")
    list_filter = ("date", "donor__blood_group")
    search_fields = ("donor__full_name", "hospital")
    date_hierarchy = "date"
    list_select_related = ("donor", "blood_request")
    raw_id_fields = ("donor", "blood_request")
