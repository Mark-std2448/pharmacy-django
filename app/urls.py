from django.contrib import admin
from django.urls import path
from pharmacy.views import ShowMedicinesView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", ShowMedicinesView.as_view()),
]
