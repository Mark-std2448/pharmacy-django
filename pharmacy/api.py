from rest_framework import viewsets
from pharmacy.models import Category, Medicine, Manufacturer, PharmacyBranch, Stock, Sale, SaleItem
from pharmacy.serializers import (
    CategorySerializer,
    MedicineSerializer,
    ManufacturerSerializer,
    PharmacyBranchSerializer,
    StockSerializer,
    SaleSerializer,
    SaleItemSerializer,
)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class MedicineViewSet(viewsets.ModelViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer


class ManufacturerViewSet(viewsets.ModelViewSet):
    queryset = Manufacturer.objects.all()
    serializer_class = ManufacturerSerializer


class PharmacyBranchViewSet(viewsets.ModelViewSet):
    queryset = PharmacyBranch.objects.all()
    serializer_class = PharmacyBranchSerializer


class StockViewSet(viewsets.ModelViewSet):
    queryset = Stock.objects.all()
    serializer_class = StockSerializer


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer


class SaleItemViewSet(viewsets.ModelViewSet):
    queryset = SaleItem.objects.all()
    serializer_class = SaleItemSerializer
