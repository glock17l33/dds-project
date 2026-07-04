"""
Модели для приложения ДДС (Движение Денежных Средств).

Структура зависимостей:
  Статус (Status) — независимый справочник (Бизнес, Личное, Налог и т.д.)
  Тип (TransactionType) — независимый справочник (Пополнение, Списание и т.д.)
  Категория (Category) — привязана к Типу
  Подкатегория (Subcategory) — привязана к Категории
  Запись ДДС (Transaction) — основная запись, ссылается на все справочники
"""

from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Status(models.Model):
    """
    Справочник статусов записи ДДС.
    Примеры: Бизнес, Личное, Налог.
    Список расширяемый — можно добавить новые через интерфейс.
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Название статуса'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Статус'
        verbose_name_plural = 'Статусы'
        ordering = ['name']

    def __str__(self):
        return self.name


class TransactionType(models.Model):
    """
    Справочник типов операций.
    Примеры: Пополнение, Списание.
    Список расширяемый.
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Название типа'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Тип операции'
        verbose_name_plural = 'Типы операций'
        ordering = ['name']

    def __str__(self):
        return self.name


class Category(models.Model):
    """
    Справочник категорий, привязанных к типу операции.
    Примеры: Категория "Маркетинг" относится к типу "Списание".
    """
    name = models.CharField(
        max_length=100,
        verbose_name='Название категории'
    )
    transaction_type = models.ForeignKey(
        TransactionType,
        on_delete=models.PROTECT,
        related_name='categories',
        verbose_name='Тип операции'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['transaction_type__name', 'name']
        # Уникальность имени в рамках одного типа
        unique_together = ('name', 'transaction_type')

    def __str__(self):
        return f'{self.name} ({self.transaction_type.name})'


class Subcategory(models.Model):
    """
    Справочник подкатегорий, привязанных к категории.
    Примеры: "Farpost", "Avito" входят в категорию "Маркетинг".
    """
    name = models.CharField(
        max_length=100,
        verbose_name='Название подкатегории'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='subcategories',
        verbose_name='Категория'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Подкатегория'
        verbose_name_plural = 'Подкатегории'
        ordering = ['category__name', 'name']
        unique_together = ('name', 'category')

    def __str__(self):
        return f'{self.name} → {self.category.name}'


class Transaction(models.Model):
    """
    Основная запись о движении денежных средств (ДДС).
    Содержит всю информацию об одной финансовой операции.
    """
    date = models.DateField(
        verbose_name='Дата'
    )
    status = models.ForeignKey(
        Status,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='Статус'
    )
    transaction_type = models.ForeignKey(
        TransactionType,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='Тип операции'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='Категория'
    )
    subcategory = models.ForeignKey(
        Subcategory,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='Подкатегория'
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Сумма (руб.)'
    )
    comment = models.TextField(
        blank=True,
        default='',
        verbose_name='Комментарий'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания записи')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Запись ДДС'
        verbose_name_plural = 'Записи ДДС'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return (
            f'{self.date} | {self.transaction_type} | '
            f'{self.category} | {self.amount} руб.'
        )
