from unittest.mock import patch

import pyotp
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.test import TestCase
from model_bakery import baker
from rest_framework import status
from rest_framework.test import APIClient

from pharmacy.models import (
    Category,
    Manufacturer,
    Medicine,
    PharmacyBranch,
    Profile,
    Sale,
    SaleItem,
    Stock,
    create_user_profile,
)

User = get_user_model()


class RegistrationTestCase(TestCase):
    def test_registration_creates_and_signs_in_client(self):
        response = self.client.post(
            "/api/profile/register/",
            {
                "username": "new-client",
                "password": "SafePassword_492!Sky",
                "role": Profile.Role.PHARMACIST,
                "is_superuser": True,
            },
            content_type="application/json",
        )
        assert response.status_code == 201
        user = User.objects.get(username="new-client")
        assert user.check_password("SafePassword_492!Sky")
        assert not user.is_superuser
        me = self.client.get("/api/profile/me/").json()
        assert me["is_authenticated"]
        assert me["username"] == user.username
        assert me["role"] == Profile.Role.CLIENT

    def test_registration_rejects_taken_login_and_weak_password(self):
        baker.make(User, username="taken-user")
        for username, password, field in [
            ("taken-user", "SafePassword_492!Sky", "username"),
            ("another-user", "12345678", "password"),
        ]:
            with self.subTest(field=field):
                response = self.client.post(
                    "/api/profile/register/",
                    {"username": username, "password": password},
                    content_type="application/json",
                )
                assert response.status_code == 400
                assert field in response.json()
        assert User.objects.count() == 1


class UserDataAccessTestCase(TestCase):
    def confirm_totp(self):
        response = self.client.post("/api/profile/refresh-totp/")
        totp = pyotp.parse_uri(response.json()["url"])
        res = self.client.post("/api/profile/validate-totp/", {"key": totp.now()})
        assert res.json()["status"] == "ok"

    def setUp(self):
        self.user = baker.make(User)
        self.other = baker.make(User)
        self.admin = baker.make(User, is_superuser=True)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

        own_sale = baker.make(Sale, user=self.user)
        other_sale = baker.make(Sale, user=self.other)
        own_item = baker.make(SaleItem, sale=own_sale)
        other_item = baker.make(SaleItem, sale=other_sale)

        self.shared_models = [
            ("categories", Category),
            ("manufacturers", Manufacturer),
            ("medicines", Medicine),
            ("branches", PharmacyBranch),
            ("stocks", Stock),
        ]
        self.records = [
            ("profiles", Profile, self.user.profile, self.other.profile),
            ("sales", Sale, own_sale, other_sale),
            ("sale-items", SaleItem, own_item, other_item),
        ]
        for endpoint, model in self.shared_models:
            own, other = baker.make(model, _quantity=2)
            self.records.append((endpoint, model, own, other))

    def test_anonymous_cannot_read_data(self):
        self.client.force_authenticate(None)
        for endpoint, _, _, _ in self.records:
            with self.subTest(endpoint=endpoint):
                assert self.client.get(f"/api/{endpoint}/").status_code == 403
        assert self.client.get("/api/users/").status_code == 403

    def test_user_sees_shared_catalog_and_only_own_records(self):
        shared_set = {m for _, m in self.shared_models}
        for endpoint, model, own, _ in self.records:
            with self.subTest(endpoint=endpoint):
                for params in ({}, {"user": self.other.id}):
                    response = self.client.get(f"/api/{endpoint}/", params)
                    assert response.status_code == 200
                    ids = {item["id"] for item in response.json()}
                    if model in shared_set:
                        assert ids == set(model.objects.values_list("id", flat=True))
                    else:
                        assert ids == {own.id}

    def test_foreign_records_denied_for_regular_user(self):
        for endpoint, model, _, other in self.records[:3]:
            with self.subTest(endpoint=endpoint):
                url = f"/api/{endpoint}/{other.id}/"
                assert self.client.get(url).status_code == 404
                assert self.client.patch(url, {}, format="json").status_code == 403
                assert self.client.delete(url).status_code == 403
                assert model.objects.filter(id=other.id).exists()

    def test_only_admin_can_edit_shared_catalog(self):
        cat = baker.make(Category)
        med = baker.make(Medicine, category=cat)
        url = f"/api/medicines/{med.id}/"
        assert self.client.patch(url, {"name": "Blocked"}, format="json").status_code == 403

        self.client.force_authenticate(self.admin)
        response = self.client.patch(url, {"name": "Updated"}, format="json")
        assert response.status_code == 200
        med.refresh_from_db()
        assert med.name == "Updated"

    def test_superuser_sees_all_and_can_filter_by_user(self):
        self.client.force_authenticate(self.admin)
        for endpoint, model, _, other in self.records[:3]:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(f"/api/{endpoint}/")
                assert response.status_code == 200
                assert len(response.json()) == model.objects.count()

                response = self.client.get(f"/api/{endpoint}/", {"user": self.other.id})
                assert response.status_code == 200
                assert [item["id"] for item in response.json()] == [other.id]

                response = self.client.get(f"/api/{endpoint}/", {"user": "invalid"})
                assert response.status_code == 400

    def test_pharmacist_updates_stock_with_totp(self):
        pharmacist = baker.make(User)
        pharmacist.profile.role = Profile.Role.PHARMACIST
        pharmacist.profile.save(update_fields=["role"])
        stock = baker.make(Stock, quantity=10, price="150.00")
        other_med = baker.make(Medicine)
        url = f"/api/stocks/{stock.id}/"

        self.client.force_authenticate(pharmacist)
        assert self.client.patch(url, {"quantity": 20}, format="json").status_code == 403

        self.confirm_totp()
        assert self.client.patch(url, {"medicine": other_med.id}, format="json").status_code == 400

        res = self.client.patch(url, {"quantity": 25, "price": "199.50"}, format="json")
        assert res.status_code == 200
        stock.refresh_from_db()
        assert stock.quantity == 25
        assert str(stock.price) == "199.50"

    def test_checkout_creates_sale_and_deducts_stock(self):
        branch = baker.make(PharmacyBranch)
        med = baker.make(Medicine)
        stock = baker.make(Stock, pharmacy_branch=branch, medicine=med, quantity=5, price="120.00")

        response = self.client.post(
            "/api/sales/checkout/",
            {
                "pharmacy_branch": branch.id,
                "items": [
                    {"medicine": med.id, "quantity": 1},
                    {"medicine": med.id, "quantity": 2},
                ],
            },
            format="json",
        )
        assert response.status_code == 201
        sale = Sale.objects.get(id=response.json()["id"])
        assert sale.user_id == self.user.id
        assert sale.pharmacy_branch_id == branch.id
        item = sale.items.get()
        assert item.quantity == 3
        assert str(item.price) == "120.00"
        stock.refresh_from_db()
        assert stock.quantity == 2

    def test_checkout_rolls_back_when_out_of_stock(self):
        branch = baker.make(PharmacyBranch)
        med1 = baker.make(Medicine)
        med2 = baker.make(Medicine)
        stock1 = baker.make(Stock, pharmacy_branch=branch, medicine=med1, quantity=4, price="50.00")
        baker.make(Stock, pharmacy_branch=branch, medicine=med2, quantity=0, price="80.00")

        before = Sale.objects.count()
        response = self.client.post(
            "/api/sales/checkout/",
            {
                "pharmacy_branch": branch.id,
                "items": [
                    {"medicine": med1.id, "quantity": 2},
                    {"medicine": med2.id, "quantity": 1},
                ],
            },
            format="json",
        )
        assert response.status_code == 400
        stock1.refresh_from_db()
        assert stock1.quantity == 4
        assert Sale.objects.count() == before

    def test_export_sales_only_for_superuser(self):
        assert self.client.get("/api/sales/export/").status_code == 403
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/sales/export/")
        assert response.status_code == 200
        assert "sales.xlsx" in response["Content-Disposition"]

    def test_html_view_requires_login(self):
        med = baker.make(Medicine, name="Парацетамол-тест")
        self.client.force_login(self.user)
        response = self.client.get("/")
        assert med.name in response.content.decode()
        self.client.logout()
        response = self.client.get("/")
        assert med.name not in response.content.decode()


# 1. Category
class CategoryViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(baker.make(User, is_superuser=True))

    def test_get_list(self):
        baker.make(Category, _quantity=3)
        response = self.client.get("/api/categories/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 3

    def test_create(self):
        response = self.client.post("/api/categories/", {"name": "Обезболивающие"})
        assert response.status_code == status.HTTP_201_CREATED
        assert Category.objects.count() == 1

    def test_update(self):
        category = baker.make(Category, name="Старое")
        response = self.client.put(f"/api/categories/{category.id}/", {"name": "Новое"})
        assert response.status_code == status.HTTP_200_OK
        category.refresh_from_db()
        assert category.name == "Новое"

    def test_delete(self):
        category = baker.make(Category)
        response = self.client.delete(f"/api/categories/{category.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Category.objects.count() == 0


# 2. Manufacturer
class ManufacturerViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(baker.make(User, is_superuser=True))

    def test_get_list(self):
        baker.make(Manufacturer, _quantity=2)
        response = self.client.get("/api/manufacturers/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_create(self):
        response = self.client.post(
            "/api/manufacturers/", {"name": "Bayer", "country": "Германия"}
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Manufacturer.objects.count() == 1

    def test_update(self):
        item = baker.make(Manufacturer, name="Old", country="RU")
        response = self.client.put(
            f"/api/manufacturers/{item.id}/", {"name": "New", "country": "DE"}
        )
        assert response.status_code == status.HTTP_200_OK
        item.refresh_from_db()
        assert item.name == "New"
        assert item.country == "DE"

    def test_delete(self):
        item = baker.make(Manufacturer)
        response = self.client.delete(f"/api/manufacturers/{item.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Manufacturer.objects.count() == 0


# 3. Medicine
class MedicineViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(baker.make(User, is_superuser=True))

    def test_get_list(self):
        baker.make(Medicine, _quantity=3)
        response = self.client.get("/api/medicines/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 3

    def test_create(self):
        cat = baker.make(Category)
        man = baker.make(Manufacturer)
        data = {"name": "Аспирин", "category": cat.id, "manufacturer": man.id}
        response = self.client.post("/api/medicines/", data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Medicine.objects.count() == 1

    def test_update(self):
        cat = baker.make(Category)
        medicine = baker.make(Medicine, name="Старое", category=cat)
        man = baker.make(Manufacturer)
        data = {"name": "Обновленное", "category": cat.id, "manufacturer": man.id}
        response = self.client.put(f"/api/medicines/{medicine.id}/", data)
        assert response.status_code == status.HTTP_200_OK
        medicine.refresh_from_db()
        assert medicine.name == "Обновленное"

    def test_delete(self):
        medicine = baker.make(Medicine)
        response = self.client.delete(f"/api/medicines/{medicine.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Medicine.objects.count() == 0


# 4. PharmacyBranch
class PharmacyBranchViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(baker.make(User, is_superuser=True))

    def test_get_list(self):
        baker.make(PharmacyBranch, _quantity=2)
        response = self.client.get("/api/branches/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_create(self):
        response = self.client.post(
            "/api/branches/", {"name": "Аптека №1", "address": "ул. Ленина, 10"}
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert PharmacyBranch.objects.count() == 1

    def test_update(self):
        branch = baker.make(PharmacyBranch, name="Старая", address="Старый")
        response = self.client.put(
            f"/api/branches/{branch.id}/", {"name": "Новая", "address": "Новый"}
        )
        assert response.status_code == status.HTTP_200_OK
        branch.refresh_from_db()
        assert branch.name == "Новая"
        assert branch.address == "Новый"

    def test_delete(self):
        branch = baker.make(PharmacyBranch)
        response = self.client.delete(f"/api/branches/{branch.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert PharmacyBranch.objects.count() == 0


# 5. Profile
class ProfileViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = baker.make(User, is_superuser=True)
        self.client.force_authenticate(self.admin)

    def test_get_list(self):
        baker.make(User, _quantity=2)
        response = self.client.get("/api/profiles/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 3

    def test_create(self):
        post_save.disconnect(create_user_profile, sender=User)
        user = baker.make(User)
        post_save.connect(create_user_profile, sender=User)
        branch = baker.make(PharmacyBranch)
        response = self.client.post(
            "/api/profiles/",
            {
                "user": user.id,
                "role": Profile.Role.PHARMACIST,
                "pharmacy_branch": branch.id,
                "phone": "+79990001122",
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Profile.objects.filter(user=user).exists()

    def test_update(self):
        user = baker.make(User)
        profile = user.profile
        response = self.client.put(
            f"/api/profiles/{profile.id}/",
            {"user": user.id, "role": profile.role, "phone": "222"},
        )
        assert response.status_code == status.HTTP_200_OK
        profile.refresh_from_db()
        assert profile.phone == "222"

    def test_delete(self):
        user = baker.make(User)
        profile = user.profile
        response = self.client.delete(f"/api/profiles/{profile.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Profile.objects.filter(id=profile.id).exists()


# 6. Stock
class StockViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = baker.make(User, is_superuser=True)
        self.client.force_authenticate(self.admin)

    def test_get_list(self):
        baker.make(Stock, _quantity=2)
        response = self.client.get("/api/stocks/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_create(self):
        med = baker.make(Medicine)
        branch = baker.make(PharmacyBranch)
        response = self.client.post(
            "/api/stocks/",
            {
                "medicine": med.id,
                "pharmacy_branch": branch.id,
                "quantity": 50,
                "price": "250.00",
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Stock.objects.count() == 1

    def test_update_requires_totp(self):
        stock = baker.make(Stock, quantity=10, price="100.00")
        med = baker.make(Medicine)
        branch = baker.make(PharmacyBranch)
        url = f"/api/stocks/{stock.id}/"
        payload = {
            "medicine": med.id,
            "pharmacy_branch": branch.id,
            "quantity": 100,
            "price": "300.00",
        }

        assert self.client.put(url, payload, format="json").status_code == 403

        first_url = self.client.post("/api/profile/refresh-totp/").json()["url"]
        response = self.client.post("/api/profile/refresh-totp/")
        assert response.status_code == 200
        assert response.json()["url"] != first_url

        totp = pyotp.parse_uri(response.json()["url"])
        assert (
            self.client.post("/api/profile/validate-totp/", {"key": "wrong"}).json()["status"]
            == "restricted"
        )

        with patch("pharmacy.api.time", return_value=100), patch(
            "pharmacy.permissions.time", return_value=101
        ):
            assert (
                self.client.post(
                    "/api/profile/validate-totp/", {"key": totp.now()}
                ).json()["status"]
                == "ok"
            )
            r = self.client.put(url, payload, format="json")

        with patch("pharmacy.permissions.time", return_value=130):
            assert self.client.patch(url, {"quantity": 5}, format="json").status_code == 403

        assert r.status_code == status.HTTP_200_OK
        stock.refresh_from_db()
        assert stock.quantity == 100
        assert str(stock.price) == "300.00"

    def test_delete(self):
        stock = baker.make(Stock)
        response = self.client.delete(f"/api/stocks/{stock.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Stock.objects.count() == 0


# 7. Sale
class SaleViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(baker.make(User, is_superuser=True))

    def test_get_list(self):
        baker.make(Sale, _quantity=2)
        response = self.client.get("/api/sales/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_create(self):
        user = baker.make(User)
        branch = baker.make(PharmacyBranch)
        response = self.client.post(
            "/api/sales/", {"user": user.id, "pharmacy_branch": branch.id}
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Sale.objects.count() == 1

    def test_update(self):
        sale = baker.make(Sale)
        user = baker.make(User)
        branch = baker.make(PharmacyBranch)
        response = self.client.put(
            f"/api/sales/{sale.id}/", {"user": user.id, "pharmacy_branch": branch.id}
        )
        assert response.status_code == status.HTTP_200_OK
        sale.refresh_from_db()
        assert sale.user == user
        assert sale.pharmacy_branch == branch

    def test_delete(self):
        sale = baker.make(Sale)
        response = self.client.delete(f"/api/sales/{sale.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Sale.objects.count() == 0


# 8. SaleItem
class SaleItemViewSetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(baker.make(User, is_superuser=True))

    def test_get_list(self):
        baker.make(SaleItem, _quantity=2)
        response = self.client.get("/api/sale-items/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_create(self):
        sale = baker.make(Sale)
        med = baker.make(Medicine)
        response = self.client.post(
            "/api/sale-items/",
            {"sale": sale.id, "medicine": med.id, "quantity": 5, "price": "99.90"},
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert SaleItem.objects.count() == 1

    def test_update(self):
        item = baker.make(SaleItem, quantity=1, price="10.00")
        sale = baker.make(Sale)
        med = baker.make(Medicine)
        response = self.client.put(
            f"/api/sale-items/{item.id}/",
            {"sale": sale.id, "medicine": med.id, "quantity": 10, "price": "55.00"},
        )
        assert response.status_code == status.HTTP_200_OK
        item.refresh_from_db()
        assert item.quantity == 10
        assert str(item.price) == "55.00"

    def test_delete(self):
        item = baker.make(SaleItem)
        response = self.client.delete(f"/api/sale-items/{item.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert SaleItem.objects.count() == 0
