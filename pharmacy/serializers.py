from django.contrib.auth.models import User
from rest_framework import serializers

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


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = "__all__"


class PharmacyBranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyBranch
        fields = "__all__"


class MedicineSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.name", read_only=True, default=""
    )
    manufacturer_name = serializers.CharField(
        source="manufacturer.name", read_only=True, default=""
    )

    class Meta:
        model = Medicine
        fields = "__all__"


class ProfileSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source="user", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True, default=None)
    date_joined = serializers.DateTimeField(
        source="user.date_joined", read_only=True, default=None
    )
    branch_name = serializers.CharField(
        source="pharmacy_branch.name", read_only=True, default=""
    )
    branch_address = serializers.CharField(
        source="pharmacy_branch.address", read_only=True, default=""
    )

    def validate(self, attrs):
        request = self.context.get("request")
        if request and not request.user.is_superuser:
            if self.instance is None:
                attrs["user"] = request.user
        return attrs

    class Meta:
        model = Profile
        exclude = ["totp_key"]


class StockSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(
        source="medicine.name", read_only=True, default=""
    )
    branch_name = serializers.CharField(
        source="pharmacy_branch.name", read_only=True, default=""
    )
    branch_address = serializers.CharField(
        source="pharmacy_branch.address", read_only=True, default=""
    )

    def validate(self, attrs):
        request = self.context.get("request")
        if request and not request.user.is_superuser:
            forbidden = set(self.initial_data) - {"quantity", "price"}
            if forbidden:
                raise serializers.ValidationError(
                    "Фармацевт может изменять только количество и цену."
                )
        return attrs

    class Meta:
        model = Stock
        fields = "__all__"


class SaleLineSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(
        source="medicine.name", read_only=True, default="Препарат удалён"
    )

    class Meta:
        model = SaleItem
        fields = ["id", "medicine", "medicine_name", "quantity", "price"]


class SaleSerializer(serializers.ModelSerializer):
    sale_items = SaleLineSerializer(source="items", many=True, read_only=True)
    username = serializers.CharField(source="user.username", read_only=True, default="")
    branch_name = serializers.CharField(
        source="pharmacy_branch.name", read_only=True, default=""
    )
    branch_address = serializers.CharField(
        source="pharmacy_branch.address", read_only=True, default=""
    )
    total_price = serializers.SerializerMethodField()

    def get_total_price(self, obj):
        return sum(item.quantity * item.price for item in obj.items.all())

    def validate(self, attrs):
        request = self.context.get("request")
        if request and not request.user.is_superuser:
            if self.instance is None:
                attrs["user"] = request.user
            elif "user" in attrs and attrs["user"] != self.instance.user:
                raise serializers.ValidationError(
                    {"user": "Сотрудника может изменить только администратор."}
                )
        elif request and self.instance is None and not attrs.get("user"):
            attrs["user"] = request.user
        return attrs

    class Meta:
        model = Sale
        fields = "__all__"


class SaleItemSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(
        source="medicine.name", read_only=True, default=""
    )

    class Meta:
        model = SaleItem
        fields = "__all__"


class CheckoutItemSerializer(serializers.Serializer):
    medicine = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    pharmacy_branch = serializers.IntegerField(min_value=1)
    items = CheckoutItemSerializer(many=True, allow_empty=False)