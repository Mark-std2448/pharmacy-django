from django.db import models


class Category(models.Model):
    name = models.TextField("Название")

    def __str__(self) -> str:
        return self.name


class Medicine(models.Model):
    name = models.TextField("Название препарата")
    category_name = models.TextField("Категория")
    category = models.ForeignKey("Category", on_delete=models.CASCADE, null=True)

    class Meta:
        verbose_name = "Препарат"
        verbose_name_plural = "Препараты"

    def __str__(self) -> str:
        return self.name
