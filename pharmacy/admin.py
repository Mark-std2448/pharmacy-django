from django.contrib import admin
from pharmacy.models import (
    Category,
    Medicine,
    Manufacturer,
    PharmacyBranch,
    Profile,
    Stock,
    Sale,
    SaleItem,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "picture")


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "manufacturer")


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "country")


@admin.register(PharmacyBranch)
class PharmacyBranchAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "address")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "role", "pharmacy_branch", "phone")

    def has_add_permission(self, request):
        return False


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ("id", "medicine", "pharmacy_branch", "quantity", "price")


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "pharmacy_branch", "date")


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ("id", "sale", "medicine", "quantity", "price")
