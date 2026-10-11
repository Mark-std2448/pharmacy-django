from django.test import TestCase
from rest_framework.test import APIClient
from model_bakery import baker
from pharmacy.models import Category, Manufacturer, Medicine


class CategoryViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_get_list(self):
        baker.make(Category, _quantity=3)
        r = self.client.get("/api/categories/")
        assert r.status_code == 200
        assert len(r.data) == 3

    def test_create(self):
        r = self.client.post("/api/categories/", {"name": "Test"})
        assert r.status_code == 201


class ManufacturerViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_get_list(self):
        baker.make(Manufacturer, _quantity=2)
        r = self.client.get("/api/manufacturers/")
        assert r.status_code == 200


class MedicineViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_get_list(self):
        baker.make(Medicine, _quantity=2)
        r = self.client.get("/api/medicines/")
        assert r.status_code == 200
