from django.contrib import admin

from .models import Area, District


class AreaInline(admin.TabularInline):
    model = Area
    extra = 1


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ("name", "area_count")
    search_fields = ("name",)
    inlines = [AreaInline]

    @admin.display(description="Areas")
    def area_count(self, obj):
        return obj.areas.count()


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("name", "district")
    list_filter = ("district",)
    search_fields = ("name", "district__name")
    list_select_related = ("district",)
