from django.contrib import admin
from pharmacy.models import Category, Medicine, Manufacturer, PharmacyBranch, Stock, Sale, SaleItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "manufacturer")


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ("id", "name")


@admin.register(PharmacyBranch)
class PharmacyBranchAdmin(admin.ModelAdmin):
    list_display = ("id", "address")


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ("id", "medicine", "pharmacy_branch", "quantity")


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("id", "date")


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ("id", "sale", "medicine", "quantity")
