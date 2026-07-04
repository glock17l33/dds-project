"""
Формы для приложения ДДС.
Включают валидацию на стороне сервера и динамическую фильтрацию
подкатегорий по категории и категорий по типу.
"""

from django import forms
from django.core.exceptions import ValidationError
from .models import Transaction, Status, TransactionType, Category, Subcategory


class TransactionForm(forms.ModelForm):
    """
    Форма для создания и редактирования записи ДДС.
    Реализует бизнес-правила:
      - категория должна принадлежать выбранному типу
      - подкатегория должна принадлежать выбранной категории
    """

    class Meta:
        model = Transaction
        fields = ['date', 'status', 'transaction_type', 'category', 'subcategory', 'amount', 'comment']
        widgets = {
            'date': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'},
                format='%Y-%m-%d'
            ),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'transaction_type': forms.Select(attrs={'class': 'form-select', 'id': 'id_transaction_type'}),
            'category': forms.Select(attrs={'class': 'form-select', 'id': 'id_category'}),
            'subcategory': forms.Select(attrs={'class': 'form-select', 'id': 'id_subcategory'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Необязательное поле'}),
        }
        labels = {
            'date': 'Дата',
            'status': 'Статус',
            'transaction_type': 'Тип операции',
            'category': 'Категория',
            'subcategory': 'Подкатегория',
            'amount': 'Сумма (руб.)',
            'comment': 'Комментарий',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # При редактировании — фильтруем категории и подкатегории по текущим значениям
        if self.instance.pk:
            self.fields['category'].queryset = Category.objects.filter(
                transaction_type=self.instance.transaction_type
            )
            self.fields['subcategory'].queryset = Subcategory.objects.filter(
                category=self.instance.category
            )
        else:
            # При создании — пустые queryset (заполняются через JS)
            self.fields['category'].queryset = Category.objects.none()
            self.fields['subcategory'].queryset = Subcategory.objects.none()

        # Если переданы данные POST — фильтруем по ним
        if 'transaction_type' in self.data:
            try:
                type_id = int(self.data.get('transaction_type'))
                self.fields['category'].queryset = Category.objects.filter(
                    transaction_type_id=type_id
                ).order_by('name')
            except (ValueError, TypeError):
                pass

        if 'category' in self.data:
            try:
                category_id = int(self.data.get('category'))
                self.fields['subcategory'].queryset = Subcategory.objects.filter(
                    category_id=category_id
                ).order_by('name')
            except (ValueError, TypeError):
                pass

    def clean(self):
        """
        Серверная валидация логических зависимостей:
        - категория должна принадлежать выбранному типу
        - подкатегория должна принадлежать выбранной категории
        """
        cleaned_data = super().clean()
        transaction_type = cleaned_data.get('transaction_type')
        category = cleaned_data.get('category')
        subcategory = cleaned_data.get('subcategory')

        # Проверка: категория принадлежит выбранному типу
        if transaction_type and category:
            if category.transaction_type != transaction_type:
                raise ValidationError(
                    f'Категория «{category.name}» не относится к типу «{transaction_type.name}». '
                    'Пожалуйста, выберите корректную категорию.'
                )

        # Проверка: подкатегория принадлежит выбранной категории
        if category and subcategory:
            if subcategory.category != category:
                raise ValidationError(
                    f'Подкатегория «{subcategory.name}» не входит в категорию «{category.name}». '
                    'Пожалуйста, выберите корректную подкатегорию.'
                )

        return cleaned_data


# ─── Формы для справочников ───────────────────────────────────────────────────

class StatusForm(forms.ModelForm):
    class Meta:
        model = Status
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'class': 'form-control'})}
        labels = {'name': 'Название статуса'}


class TransactionTypeForm(forms.ModelForm):
    class Meta:
        model = TransactionType
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'class': 'form-control'})}
        labels = {'name': 'Название типа операции'}


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'transaction_type']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'transaction_type': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'name': 'Название категории',
            'transaction_type': 'Тип операции',
        }


class SubcategoryForm(forms.ModelForm):
    class Meta:
        model = Subcategory
        fields = ['name', 'category']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'name': 'Название подкатегории',
            'category': 'Категория',
        }


class TransactionFilterForm(forms.Form):
    """
    Форма фильтрации списка записей ДДС.
    Поля: период дат, статус, тип, категория, подкатегория.
    """
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='Дата с'
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='Дата по'
    )
    status = forms.ModelChoiceField(
        queryset=Status.objects.all(),
        required=False,
        empty_label='Все статусы',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Статус'
    )
    transaction_type = forms.ModelChoiceField(
        queryset=TransactionType.objects.all(),
        required=False,
        empty_label='Все типы',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Тип операции'
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label='Все категории',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Категория'
    )
    subcategory = forms.ModelChoiceField(
        queryset=Subcategory.objects.all(),
        required=False,
        empty_label='Все подкатегории',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Подкатегория'
    )
