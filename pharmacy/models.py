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
    pharmacy_branch = models.ForeignKey(
        "PharmacyBranch",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Филиал аптеки",
    )
    totp_key = models.TextField("Ключ TOTP", null=True, blank=True)

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


class Category(models.Model):
    name = models.TextField("Название")
    picture = models.ImageField("Изображение", null=True, blank=True, upload_to="categories")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.name


class Manufacturer(models.Model):
    name = models.TextField("Название производителя")
    country = models.TextField("Страна", blank=True, default="")

    class Meta:
        verbose_name = "Производитель"
        verbose_name_plural = "Производители"

    def __str__(self) -> str:
        return self.name


class Medicine(models.Model):
    name = models.TextField("Название препарата")
    category = models.ForeignKey("Category", on_delete=models.CASCADE, null=True, verbose_name="Категория")
    manufacturer = models.ForeignKey("Manufacturer", on_delete=models.CASCADE, null=True, verbose_name="Производитель")

    class Meta:
        verbose_name = "Препарат"
        verbose_name_plural = "Препараты"

    def __str__(self) -> str:
        return self.name


class PharmacyBranch(models.Model):
    name = models.TextField("Название филиала", blank=True, default="")
    address = models.TextField("Адрес аптеки")

    class Meta:
        verbose_name = "Филиал аптеки"
        verbose_name_plural = "Филиалы аптек"

    def __str__(self) -> str:
        return f"{self.name} ({self.address})" if self.name else self.address


class Stock(models.Model):
    medicine = models.ForeignKey("Medicine", on_delete=models.CASCADE, null=True, verbose_name="Препарат")
    pharmacy_branch = models.ForeignKey("PharmacyBranch", on_delete=models.CASCADE, null=True, verbose_name="Филиал аптеки")
    quantity = models.IntegerField("Количество")
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Остаток на складе"
        verbose_name_plural = "Остатки на складах"

    def __str__(self) -> str:
        med_name = self.medicine.name if self.medicine else "Препарат"
        return f"{med_name} — {self.quantity} шт."


class Sale(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, verbose_name="Сотрудник (Фармацевт)")
    pharmacy_branch = models.ForeignKey(
        "PharmacyBranch",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Филиал аптеки",
    )
    date = models.DateTimeField("Дата", auto_now_add=True)

    class Meta:
        verbose_name = "Чек"
        verbose_name_plural = "Чеки"

    def __str__(self) -> str:
        return f"Чек {self.id}"


class SaleItem(models.Model):
    sale = models.ForeignKey("Sale", on_delete=models.CASCADE, null=True, related_name="items", verbose_name="Чек")
    medicine = models.ForeignKey("Medicine", on_delete=models.CASCADE, null=True, verbose_name="Препарат")
    quantity = models.IntegerField("Количество")
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Позиция в чеке"
        verbose_name_plural = "Позиции в чеках"

    def __str__(self) -> str:
        med_name = self.medicine.name if self.medicine else "Товар"
        return f"{med_name} x {self.quantity}"