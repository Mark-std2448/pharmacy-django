from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from pharmacy.models import (
    Category,
    Manufacturer,
    Medicine,
    PharmacyBranch,
    Profile,
    Sale,
    SaleItem,
    Stock,
)
from pharmacy.permissions import AdminWrites
from pharmacy.serializers import (
    CategorySerializer,
    ManufacturerSerializer,
    MedicineSerializer,
    PharmacyBranchSerializer,
    ProfileSerializer,
    SaleItemSerializer,
    SaleSerializer,
    StockSerializer,
    UserSerializer,
)


class UserViewSet(mixins.ListModelMixin, GenericViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_superuser:
            return self.queryset.all()
        return self.queryset.filter(id=self.request.user.id)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AdminWrites]


class ManufacturerViewSet(viewsets.ModelViewSet):
    queryset = Manufacturer.objects.all()
    serializer_class = ManufacturerSerializer
    permission_classes = [AdminWrites]


class MedicineViewSet(viewsets.ModelViewSet):
    queryset = Medicine.objects.select_related("category", "manufacturer")
    serializer_class = MedicineSerializer
    permission_classes = [AdminWrites]


class PharmacyBranchViewSet(viewsets.ModelViewSet):
    queryset = PharmacyBranch.objects.all()
    serializer_class = PharmacyBranchSerializer
    permission_classes = [AdminWrites]


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.select_related("user", "pharmacy_branch")
    serializer_class = ProfileSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_superuser:
            return queryset.filter(user=self.request.user)
        return queryset


class StockViewSet(viewsets.ModelViewSet):
    queryset = Stock.objects.select_related("medicine", "pharmacy_branch")
    serializer_class = StockSerializer
    permission_classes = [AdminWrites]


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.select_related("user", "pharmacy_branch")
    serializer_class = SaleSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_superuser:
            return queryset.filter(user=self.request.user)
        return queryset


class SaleItemViewSet(viewsets.ModelViewSet):
    queryset = SaleItem.objects.select_related("sale", "medicine")
    serializer_class = SaleItemSerializer
    permission_classes = [AdminWrites]


class AuthProfileViewSet(GenericViewSet):
    queryset = User.objects.all()

    @action(detail=False, url_path="me", methods=["GET"])
    def get_me(self, request, *args, **kwargs):
        user = request.user
        data = {"is_authenticated": user.is_authenticated}
        if user.is_authenticated:
            profile = getattr(user, "profile", None)
            data.update({
                "username": user.username,
                "id": user.id,
                "role": profile.role if profile else Profile.Role.UNDEFINED,
                "pharmacy_branch": profile.pharmacy_branch_id if profile else None,
                "is_superuser": user.is_superuser,
            })
        return Response(data)

    @action(detail=False, url_path="logout", methods=["POST"])
    def logout(self, request, *args, **kwargs):
        django_logout(request)
        return Response()

    @action(detail=False, url_path="login", methods=["POST"])
    def login(self, request, *args, **kwargs):
        user = authenticate(
            username=request.data.get("username", ""),
            password=request.data.get("password", ""),
        )
        if user is None:
            return Response({"success": False}, status=403)
        django_login(request, user)
        return Response({"success": True})

    @action(detail=False, url_path="register", methods=["POST"])
    def register(self, request):
        class RegisterSerializer(serializers.Serializer):
            username = serializers.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
            password = serializers.CharField(trim_whitespace=False, write_only=True)

        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = User.normalize_username(serializer.validated_data["username"])
        password = serializer.validated_data["password"]
        try:
            validate_password(password, User(username=username))
        except DjangoValidationError as error:
            raise ValidationError({"password": error.messages}) from error
        try:
            with transaction.atomic():
                user = User.objects.create_user(username=username, password=password)
                user.profile.role = Profile.Role.CLIENT
                user.profile.save(update_fields=["role"])
        except IntegrityError:
            raise ValidationError({"username": ["Логин уже занят."]}) from None
        django_login(request, user)
        return Response({"success": True}, status=201)
