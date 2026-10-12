from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    class Role(models.IntegerChoices):
        UNDEFINED = 0, "Не определено"
        CLIENT = 1, "Клиент"
        PHARMACIST = 2, "Фармацевт"
        ADMIN = 3, "Администратор"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.IntegerField("Роль", choices=Role.choices, default=Role.CLIENT)
    phone = models.TextField("Номер телефона", null=True, blank=True)
    pharmacy_branch = models.ForeignKey("PharmacyBranch", on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


class Category(models.Model):
    name = models.TextField("Название")

    def __str__(self) -> str:
        return self.name


class Manufacturer(models.Model):
    name = models.TextField("Название производителя")

    def __str__(self) -> str:
        return self.name


class Medicine(models.Model):
    name = models.TextField("Название препарата")
    category = models.ForeignKey("Category", on_delete=models.CASCADE, null=True)
    manufacturer = models.ForeignKey("Manufacturer", on_delete=models.CASCADE, null=True)

    def __str__(self) -> str:
        return self.name


class PharmacyBranch(models.Model):
    address = models.TextField("Адрес аптеки")

    def __str__(self) -> str:
        return self.address


class Stock(models.Model):
    medicine = models.ForeignKey("Medicine", on_delete=models.CASCADE, null=True)
    pharmacy_branch = models.ForeignKey("PharmacyBranch", on_delete=models.CASCADE, null=True)
    quantity = models.IntegerField("Количество")


class Sale(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    date = models.DateTimeField("Дата", auto_now_add=True)


class SaleItem(models.Model):
    sale = models.ForeignKey("Sale", on_delete=models.CASCADE, null=True)
    medicine = models.ForeignKey("Medicine", on_delete=models.CASCADE, null=True)
    quantity = models.IntegerField("Количество")
