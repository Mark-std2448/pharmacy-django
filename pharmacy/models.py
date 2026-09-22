from django.db import models


class Medicine(models.Model):
    name = models.TextField()
    category_name = models.TextField()
