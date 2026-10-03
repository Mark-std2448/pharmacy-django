from rest_framework import mixins
from rest_framework.viewsets import GenericViewSet
from pharmacy.models import Category, Medicine
from pharmacy.serializers import CategorySerializer, MedicineSerializer


class CategoryViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class MedicineViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer
