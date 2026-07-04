"""
Команда для заполнения базы данных начальными (тестовыми) данными.
Запуск: python manage.py seed_data

Создаёт:
  - Статусы: Бизнес, Личное, Налог
  - Типы: Пополнение, Списание
  - Категории и подкатегории по условию задания
  - Несколько тестовых записей ДДС
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from decimal import Decimal
from dds.models import Status, TransactionType, Category, Subcategory, Transaction


class Command(BaseCommand):
    help = 'Заполняет базу данных начальными данными для демонстрации'

    def handle(self, *args, **options):
        self.stdout.write('Заполнение базы данных начальными данными...')

        # ── Статусы ───────────────────────────────────────────────────────────
        statuses = {}
        for name in ['Бизнес', 'Личное', 'Налог']:
            obj, created = Status.objects.get_or_create(name=name)
            statuses[name] = obj
            if created:
                self.stdout.write(f'  Создан статус: {name}')

        # ── Типы операций ─────────────────────────────────────────────────────
        types = {}
        for name in ['Пополнение', 'Списание']:
            obj, created = TransactionType.objects.get_or_create(name=name)
            types[name] = obj
            if created:
                self.stdout.write(f'  Создан тип: {name}')

        # ── Категории и подкатегории ───────────────────────────────────────────
        # Структура: {тип: {категория: [подкатегории]}}
        structure = {
            'Пополнение': {
                'Продажи': ['Основные продажи', 'Оптовые продажи'],
                'Инвестиции': ['Дивиденды', 'Продажа активов'],
            },
            'Списание': {
                'Инфраструктура': ['VPS', 'Proxy', 'Домены'],
                'Маркетинг': ['Farpost', 'Avito', 'Яндекс.Директ'],
                'Зарплата': ['Основной персонал', 'Фрилансеры'],
                'Налоги': ['НДС', 'Налог на прибыль', 'Страховые взносы'],
            },
        }

        categories = {}
        for type_name, cat_data in structure.items():
            for cat_name, subcats in cat_data.items():
                cat, created = Category.objects.get_or_create(
                    name=cat_name,
                    transaction_type=types[type_name]
                )
                categories[cat_name] = cat
                if created:
                    self.stdout.write(f'  Создана категория: {cat_name} [{type_name}]')

                for subcat_name in subcats:
                    subcat, created = Subcategory.objects.get_or_create(
                        name=subcat_name,
                        category=cat
                    )
                    if created:
                        self.stdout.write(f'    Создана подкатегория: {subcat_name}')

        # ── Тестовые записи ДДС ───────────────────────────────────────────────
        if Transaction.objects.count() == 0:
            from datetime import date

            test_data = [
                {
                    'date': date(2025, 1, 5),
                    'status': statuses['Бизнес'],
                    'transaction_type': types['Пополнение'],
                    'category': categories['Продажи'],
                    'subcategory': Subcategory.objects.get(name='Основные продажи'),
                    'amount': Decimal('150000.00'),
                    'comment': 'Оплата от клиента ООО «Ромашка»',
                },
                {
                    'date': date(2025, 1, 10),
                    'status': statuses['Бизнес'],
                    'transaction_type': types['Списание'],
                    'category': categories['Маркетинг'],
                    'subcategory': Subcategory.objects.get(name='Avito'),
                    'amount': Decimal('5000.00'),
                    'comment': 'Рекламная кампания январь 2025',
                },
                {
                    'date': date(2025, 1, 15),
                    'status': statuses['Бизнес'],
                    'transaction_type': types['Списание'],
                    'category': categories['Инфраструктура'],
                    'subcategory': Subcategory.objects.get(name='VPS'),
                    'amount': Decimal('3200.00'),
                    'comment': 'Аренда сервера за январь',
                },
                {
                    'date': date(2025, 1, 20),
                    'status': statuses['Налог'],
                    'transaction_type': types['Списание'],
                    'category': categories['Налоги'],
                    'subcategory': Subcategory.objects.get(name='НДС'),
                    'amount': Decimal('25000.00'),
                    'comment': '',
                },
                {
                    'date': date(2025, 2, 1),
                    'status': statuses['Личное'],
                    'transaction_type': types['Списание'],
                    'category': categories['Маркетинг'],
                    'subcategory': Subcategory.objects.get(name='Farpost'),
                    'amount': Decimal('2500.00'),
                    'comment': 'Размещение объявлений',
                },
                {
                    'date': date(2025, 2, 14),
                    'status': statuses['Бизнес'],
                    'transaction_type': types['Пополнение'],
                    'category': categories['Инвестиции'],
                    'subcategory': Subcategory.objects.get(name='Дивиденды'),
                    'amount': Decimal('50000.00'),
                    'comment': 'Квартальные дивиденды',
                },
            ]

            for data in test_data:
                Transaction.objects.create(**data)
                self.stdout.write(f'  Создана запись: {data["date"]} | {data["amount"]} руб.')

        self.stdout.write(self.style.SUCCESS('\nГотово! База данных заполнена начальными данными.'))
        self.stdout.write('Откройте браузер: http://127.0.0.1:8000/')
