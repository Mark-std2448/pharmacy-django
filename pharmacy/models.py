from django.db import models


class Category(models.Model):
    name = models.TextField("Название")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.name


class Medicine(models.Model):
    name = models.TextField("Название препарата")
    category = models.ForeignKey("Category", on_delete=models.CASCADE, null=True)

    class Meta:
        verbose_name = "Препарат"
        verbose_name_plural = "Препараты"

    def __str__(self) -> str:
        return self.name
