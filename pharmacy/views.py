from django.views.generic import TemplateView
from pharmacy.models import Medicine


class ShowMedicinesView(TemplateView):
    template_name = "pharmacy/show_medicines.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        medicines = Medicine.objects.all()
        if not self.request.user.is_authenticated:
            medicines = medicines.none()
        context["medicines"] = medicines
        return context