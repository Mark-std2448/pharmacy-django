from decimal import Decimal
from io import BytesIO
from random import choice, randint

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
from PIL import Image, ImageDraw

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

CATALOG = {
    "Обезболивающие": ("Ибупрофен", "Нурофен", "Кеторол", "Парацетамол", "Анальгин"),
    "Антибиотики": ("Амоксиклав", "Азитромицин", "Ципрофлоксацин", "Флемоксин"),
    "Витамины": ("Витамин D3", "Компливит", "Магний B6", "Аскорбиновая кислота"),
    "Противовирусные": ("Арбидол", "Ингавирин", "Кагоцел", "Ацикловир"),
    "От простуды": ("Терафлю", "Ринза", "Колдрекс", "Стрепсилс"),
    "Антигистаминные": ("Цетрин", "Зодак", "Супрастин", "Лоратадин"),
    "Для пищеварения": ("Мезим", "Омез", "Смекта", "Энтеросгель", "Креон"),
    "Кардиология": ("Кардиомагнил", "Конкор", "Валидол", "Корвалол"),
    "Антисептики": ("Хлоргексидин", "Мирамистин", "Перекись водорода", "Йод"),
    "Капли для глаз и носа": ("Снуп", "Тизин", "Визин", "Аквалор"),
}

MANUFACTURERS = [
    ("Bayer", "Германия"),
    ("Фармстандарт", "Россия"),
    ("Тева", "Израиль"),
    ("KRKA", "Словения"),
    ("Sanofi", "Франция"),
    ("Биннофарм", "Россия"),
    ("Novartis", "Швейцария"),
    ("Вертекс", "Россия"),
    ("Gedeon Richter", "Венгрия"),
    ("Озон Фармацевтика", "Россия"),
    ("Berlin-Chemie", "Германия"),
    ("Эвалар", "Россия"),
]

DOSAGES = ("100 мг", "200 мг", "400 мг", "500 мг", "10 шт.", "20 шт.", "30 шт.", "50 мл", "100 мл")


def make_picture(text):
    image = Image.new("RGB", (480, 320), "#d9efe3")
    draw = ImageDraw.Draw(image)
    draw.text((30, 140), text, fill="#194f36", font_size=28)
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = "Генерация тестовых данных для аптечной сети"

    @transaction.atomic
    def handle(self, *args, **options):
        fake = Faker(["ru_RU"])

        branches = []
        for i in range(15):
            branches.append(
                PharmacyBranch.objects.create(
                    name=f"Аптека №{i + 1}",
                    address=fake.street_address(),
                )
            )

        manufacturers = []
        for name, country in MANUFACTURERS:
            manufacturers.append(
                Manufacturer.objects.create(name=name, country=country)
            )

        categories = []
        groups = list(CATALOG.keys())
        for i in range(30):
            group = groups[i % len(groups)]
            suffix = f" ({i // len(groups) + 1})" if i >= len(groups) else ""
            category = Category.objects.create(name=f"{group}{suffix}")
            file = make_picture(f"Category {category.id}")
            category.picture.save(f"category-{category.id}.jpg", file, save=True)
            categories.append((category, group))

        pharmacists = []
        number = 1
        for i in range(100):
            while User.objects.filter(username=f"demo_{number}").exists():
                number += 1
            user = User.objects.create_user(username=f"demo_{number}")
            number += 1
            profile = user.profile
            profile.phone = f"+79{fake.random_number(digits=9, fix_len=True)}"
            if (i + 1) % 5 == 0:
                profile.role = Profile.Role.PHARMACIST
                profile.pharmacy_branch = choice(branches)
                pharmacists.append(user)
            else:
                profile.role = Profile.Role.CLIENT
            profile.save()

        medicines = []
        for _ in range(1000):
            category, group = choice(categories)
            base_name = choice(CATALOG[group])
            dosage = choice(DOSAGES)
            medicines.append(
                Medicine.objects.create(
                    name=f"{base_name} {dosage}",
                    category=category,
                    manufacturer=choice(manufacturers),
                )
            )

        stocks = []
        for _ in range(1000):
            stocks.append(
                Stock.objects.create(
                    medicine=choice(medicines),
                    pharmacy_branch=choice(branches),
                    quantity=randint(0, 120),
                    price=Decimal(randint(45, 2500)),
                )
            )

        for _ in range(1000):
            pharmacist = choice(pharmacists)
            branch = pharmacist.profile.pharmacy_branch or choice(branches)
            sale = Sale.objects.create(user=pharmacist, pharmacy_branch=branch)
            for _ in range(randint(1, 3)):
                stock = choice(stocks)
                SaleItem.objects.create(
                    sale=sale,
                    medicine=stock.medicine,
                    quantity=randint(1, 4),
                    price=stock.price,
                )

        self.stdout.write(self.style.SUCCESS("Тестовые данные успешно сгенерированы."))