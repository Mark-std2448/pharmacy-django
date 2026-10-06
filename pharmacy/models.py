from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    name = models.TextField("Название")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.name


class Manufacturer(models.Model):
    name = models.TextField("Название производителя")

    class Meta:
        verbose_name = "Производитель"
        verbose_name_plural = "Производители"

    def __str__(self) -> str:
        return self.name


class Medicine(models.Model):
    name = models.TextField("Название препарата")
    category = models.ForeignKey("Category", on_delete=models.CASCADE, null=True)
    manufacturer = models.ForeignKey("Manufacturer", on_delete=models.CASCADE, null=True)

    class Meta:
        verbose_name = "Препарат"
        verbose_name_plural = "Препараты"

    def __str__(self) -> str:
        return self.name


class PharmacyBranch(models.Model):
    address = models.TextField("Адрес аптеки")

    class Meta:
        verbose_name = "Филиал аптеки"
        verbose_name_plural = "Филиалы аптек"

    def __str__(self) -> str:
        return self.address


class Pharmacist(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True)
    pharmacy_branch = models.ForeignKey("PharmacyBranch", on_delete=models.CASCADE, null=True)


class Stock(models.Model):
    medicine = models.ForeignKey("Medicine", on_delete=models.CASCADE, null=True)
    pharmacy_branch = models.ForeignKey("PharmacyBranch", on_delete=models.CASCADE, null=True)
    quantity = models.IntegerField("Количество")


class Sale(models.Model):
    pharmacist = models.ForeignKey("Pharmacist", on_delete=models.CASCADE, null=True)
    date = models.DateTimeField("Дата", auto_now_add=True)


class SaleItem(models.Model):
    sale = models.ForeignKey("Sale", on_delete=models.CASCADE, null=True)
    medicine = models.ForeignKey("Medicine", on_delete=models.CASCADE, null=True)
    quantity = models.IntegerField("Количество")
