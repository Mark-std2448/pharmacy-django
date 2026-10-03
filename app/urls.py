from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from pharmacy.views import ShowMedicinesView
from pharmacy.api import CategoryViewSet, MedicineViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet)
router.register("medicines", MedicineViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", ShowMedicinesView.as_view()),
    path("api/", include(router.urls)),
]
