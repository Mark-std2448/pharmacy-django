from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from pharmacy.views import ShowMedicinesView
from pharmacy.api import (
    CategoryViewSet,
    MedicineViewSet,
    ManufacturerViewSet,
    PharmacyBranchViewSet,
    StockViewSet,
    SaleViewSet,
    SaleItemViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet)
router.register("medicines", MedicineViewSet)
router.register("manufacturers", ManufacturerViewSet)
router.register("branches", PharmacyBranchViewSet)
router.register("stocks", StockViewSet)
router.register("sales", SaleViewSet)
router.register("sale-items", SaleItemViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", ShowMedicinesView.as_view()),
    path("api/", include(router.urls)),
]
