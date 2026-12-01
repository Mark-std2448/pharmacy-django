from io import BytesIO
from time import time

import pyotp
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, DecimalField, F, Sum
from django.http import FileResponse
from openpyxl import Workbook
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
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
from pharmacy.permissions import AdminWrites, PharmacistOrAdmin, TotpRequired
from pharmacy.serializers import (
    CategorySerializer,
    CheckoutSerializer,
    ManufacturerSerializer,
    MedicineSerializer,
    PharmacyBranchSerializer,
    ProfileSerializer,
    SaleItemSerializer,
    SaleSerializer,
    StockSerializer,
    UserSerializer,
)


class ListPagination(PageNumberPagination):
    page_size = 10

    def paginate_queryset(self, queryset, request, view=None):
        if "page" not in request.query_params:
            return None
        if not queryset.ordered:
            queryset = queryset.order_by("id")
        return super().paginate_queryset(queryset, request, view)


def filter_by_selected_user(queryset, request, field="user_id"):
    user = request.query_params.get("user")
    if not user:
        return queryset

    try:
        user = int(user)
        if user < 1 or user > 9223372036854775807:
            raise ValueError
    except ValueError:
        raise ValidationError({"user": "Укажите корректный ID пользователя."})
    return queryset.filter(**{field: user})


class UserViewSet(mixins.ListModelMixin, GenericViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = {"profile__role": ["exact"]}

    def get_queryset(self):
        if self.request.user.is_superuser:
            return self.queryset.all()
        return self.queryset.filter(id=self.request.user.id)


class CategoryViewSet(viewsets.ModelViewSet):
    filterset_fields = {"name": ["icontains"]}
    pagination_class = ListPagination
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AdminWrites]

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        categories = self.filter_queryset(self.get_queryset())
        with_picture = categories.filter(picture__isnull=False).exclude(picture="")
        return Response({
            "total": categories.count(),
            "with_picture": with_picture.count(),
        })


class ManufacturerViewSet(viewsets.ModelViewSet):
    filterset_fields = {"name": ["icontains"], "country": ["icontains"]}
    pagination_class = ListPagination
    queryset = Manufacturer.objects.all()
    serializer_class = ManufacturerSerializer
    permission_classes = [AdminWrites]

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        manufacturers = self.filter_queryset(self.get_queryset())
        return Response({
            "total": manufacturers.count(),
            "countries": manufacturers.exclude(country="").values("country").distinct().count(),
        })


class MedicineViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        "name": ["icontains"],
        "category": ["exact"],
        "manufacturer": ["exact"],
    }
    pagination_class = ListPagination
    queryset = Medicine.objects.select_related("category", "manufacturer")
    serializer_class = MedicineSerializer
    permission_classes = [AdminWrites]

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        medicines = self.filter_queryset(self.get_queryset())
        return Response(
            medicines.aggregate(
                total=Count("id"),
                categories=Count("category", distinct=True),
                manufacturers=Count("manufacturer", distinct=True),
            )
        )


class PharmacyBranchViewSet(viewsets.ModelViewSet):
    filterset_fields = {"name": ["icontains"], "address": ["icontains"]}
    pagination_class = ListPagination
    queryset = PharmacyBranch.objects.all()
    serializer_class = PharmacyBranchSerializer
    permission_classes = [AdminWrites]

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        branches = self.filter_queryset(self.get_queryset())
        return Response({"total": branches.count()})


class ProfileViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        "user__id": ["exact"],
        "user__username": ["icontains"],
        "role": ["exact"],
        "phone": ["icontains"],
        "pharmacy_branch": ["exact"],
    }
    pagination_class = ListPagination
    queryset = Profile.objects.select_related("user", "pharmacy_branch")
    serializer_class = ProfileSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_superuser:
            return queryset.filter(user=user)
        return filter_by_selected_user(queryset, self.request)

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        profiles = self.filter_queryset(self.get_queryset())
        return Response({
            "total": profiles.count(),
            "clients": profiles.filter(role=Profile.Role.CLIENT).count(),
            "pharmacists": profiles.filter(role=Profile.Role.PHARMACIST).count(),
            "admins": profiles.filter(role=Profile.Role.ADMIN).count(),
        })


class StockViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        "medicine": ["exact"],
        "medicine__name": ["icontains"],
        "pharmacy_branch": ["exact"],
        "quantity": ["exact"],
        "price": ["exact"],
    }
    pagination_class = ListPagination
    queryset = Stock.objects.select_related("medicine", "pharmacy_branch")
    serializer_class = StockSerializer
    permission_classes = [AdminWrites]

    def get_permissions(self):
        if self.action in ("update", "partial_update"):
            return [PharmacistOrAdmin(), TotpRequired()]
        return super().get_permissions()

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        stocks = self.filter_queryset(self.get_queryset())
        stats = stocks.aggregate(
            total=Count("id"),
            total_quantity=Sum("quantity", default=0),
            average_price=Avg("price"),
        )
        stats["out_of_stock"] = stocks.filter(quantity__lte=0).count()
        return Response(stats)


class SaleViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        "id": ["exact"],
        "user__username": ["icontains"],
        "pharmacy_branch": ["exact"],
        "date": ["gte", "lt"],
    }
    pagination_class = ListPagination
    queryset = Sale.objects.select_related("user", "pharmacy_branch").prefetch_related(
        "items__medicine"
    )
    serializer_class = SaleSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            return filter_by_selected_user(queryset, self.request)
        return queryset.filter(user=user).order_by("-id")

    @action(detail=False, methods=["POST"], permission_classes=[IsAuthenticated])
    def checkout(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        branch_id = serializer.validated_data["pharmacy_branch"]
        branch = PharmacyBranch.objects.filter(pk=branch_id).first()
        if branch is None:
            raise ValidationError({"pharmacy_branch": "Выбранный филиал не найден."})

        quantities = {}
        for item in serializer.validated_data["items"]:
            med_id = item["medicine"]
            quantities[med_id] = quantities.get(med_id, 0) + item["quantity"]

        with transaction.atomic():
            sale = Sale.objects.create(user=request.user, pharmacy_branch=branch)
            for med_id, quantity in sorted(quantities.items()):
                stock = (
                    Stock.objects.select_for_update()
                    .select_related("medicine")
                    .filter(pharmacy_branch=branch, medicine_id=med_id)
                    .first()
                )
                if stock is None:
                    raise ValidationError(
                        {"items": "Один из препаратов отсутствует в выбранном филиале."}
                    )
                if stock.quantity < quantity:
                    raise ValidationError(
                        {"items": f"Недостаточно препарата на складе: {stock.medicine.name}."}
                    )

                stock.quantity -= quantity
                stock.save(update_fields=["quantity"])
                SaleItem.objects.create(
                    sale=sale,
                    medicine=stock.medicine,
                    quantity=quantity,
                    price=stock.price,
                )

        return Response({"id": sale.id}, status=201)

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        sales = self.filter_queryset(self.get_queryset())
        total = sales.count()
        items = SaleItem.objects.filter(sale__in=sales)
        agg = items.aggregate(
            total_items=Sum("quantity", default=0),
            total_revenue=Sum(
                F("quantity") * F("price"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
                default=0,
            ),
        )
        average_total = agg["total_revenue"] / total if total else None
        return Response({
            "total": total,
            "total_items": agg["total_items"],
            "total_revenue": agg["total_revenue"],
            "average_total": average_total,
        })

    @action(detail=False, methods=["GET"])
    def export(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied()
        sales = self.filter_queryset(self.get_queryset()).order_by("id")
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Чеки"
        sheet.append(["Номер чека", "Дата", "Пользователь", "Филиал", "Позиций", "Сумма, ₽"])

        for sale in sales:
            items = list(sale.items.all())
            total_sum = sum(i.quantity * i.price for i in items)
            sheet.append([
                sale.id,
                sale.date.strftime("%Y-%m-%d %H:%M") if sale.date else "",
                sale.user.username if sale.user else "",
                str(sale.pharmacy_branch) if sale.pharmacy_branch else "",
                sum(i.quantity for i in items),
                total_sum,
            ])

        buffer = BytesIO()
        workbook.save(buffer)
        buffer.seek(0)
        return FileResponse(buffer, as_attachment=True, filename="sales.xlsx")


class SaleItemViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        "sale__id": ["exact"],
        "medicine__name": ["icontains"],
        "quantity": ["exact"],
        "price": ["exact"],
    }
    pagination_class = ListPagination
    queryset = SaleItem.objects.select_related("sale", "medicine")
    serializer_class = SaleItemSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            return filter_by_selected_user(queryset, self.request, "sale__user_id")
        return queryset.filter(sale__user=user)

    @action(detail=False, methods=["GET"])
    def stats(self, request):
        items = self.filter_queryset(self.get_queryset())
        return Response(
            items.aggregate(
                total=Count("id"),
                total_quantity=Sum("quantity", default=0),
                total_revenue=Sum(
                    F("quantity") * F("price"),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                    default=0,
                ),
            )
        )


class AuthProfileViewSet(GenericViewSet):
    queryset = User.objects.all()

    @action(
        detail=False,
        url_path="refresh-totp",
        methods=["POST"],
        permission_classes=[IsAuthenticated],
    )
    def refresh_totp(self, request, *args, **kwargs):
        profile = request.user.profile
        profile.totp_key = pyotp.random_base32()
        profile.save(update_fields=["totp_key"])
        request.session["totp_activated"] = False

        totp = pyotp.TOTP(profile.totp_key)
        url = totp.provisioning_uri(name=request.user.username, issuer_name="Аптека")
        return Response({"url": url})

    @action(
        detail=False,
        url_path="validate-totp",
        methods=["POST"],
        permission_classes=[IsAuthenticated],
    )
    def validate_totp(self, request, *args, **kwargs):
        class InnerSerializer(serializers.Serializer):
            key = serializers.CharField()

        serializer = InnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        key = request.user.profile.totp_key
        totp = pyotp.TOTP(key) if key else None

        if totp and totp.verify(serializer.validated_data["key"]):
            request.session["totp_activated"] = True
            request.session["totp_timeout"] = time() + 30
            return Response({"status": "ok"})

        request.session["totp_activated"] = False
        return Response({"status": "restricted"})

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
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(username=username, password=password)

        if user is None:
            return Response({"success": False}, status=403)

        django_login(request, user)
        return Response({"success": True})

    @action(detail=False, url_path="register", methods=["POST"])
    def register(self, request):
        class RegisterSerializer(serializers.Serializer):
            username = serializers.CharField(
                max_length=150, validators=[UnicodeUsernameValidator()]
            )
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
            if User.objects.filter(username=username).exists():
                raise ValidationError({"username": ["Логин уже занят."]}) from None
            raise

        django_login(request, user)
        return Response({"success": True}, status=201)