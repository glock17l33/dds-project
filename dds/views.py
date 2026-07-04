"""
Views для приложения ДДС.

Основные страницы:
  - TransactionListView    — главная страница с таблицей и фильтрами
  - TransactionCreateView  — создание новой записи
  - TransactionUpdateView  — редактирование записи
  - TransactionDeleteView  — удаление записи
  - DirectoryView          — управление справочниками

API endpoints (для динамической фильтрации через JS):
  - get_categories_by_type    — категории по типу
  - get_subcategories_by_cat  — подкатегории по категории
"""

import json
from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, ProtectedError
from django.utils import timezone

from .models import Transaction, Status, TransactionType, Category, Subcategory
from .forms import (
    TransactionForm, TransactionFilterForm,
    StatusForm, TransactionTypeForm, CategoryForm, SubcategoryForm
)


# ─── Главная страница: список записей ДДС ─────────────────────────────────────

class TransactionListView(View):
    """
    Главная страница приложения.
    Отображает таблицу всех записей с поддержкой фильтрации
    по дате, статусу, типу, категории и подкатегории.
    """
    template_name = 'dds/transaction_list.html'

    def get(self, request):
        form = TransactionFilterForm(request.GET or None)
        qs = Transaction.objects.select_related(
            'status', 'transaction_type', 'category', 'subcategory'
        )

        # Применяем фильтры если форма валидна
        if form.is_valid():
            if form.cleaned_data.get('date_from'):
                qs = qs.filter(date__gte=form.cleaned_data['date_from'])
            if form.cleaned_data.get('date_to'):
                qs = qs.filter(date__lte=form.cleaned_data['date_to'])
            if form.cleaned_data.get('status'):
                qs = qs.filter(status=form.cleaned_data['status'])
            if form.cleaned_data.get('transaction_type'):
                qs = qs.filter(transaction_type=form.cleaned_data['transaction_type'])
            if form.cleaned_data.get('category'):
                qs = qs.filter(category=form.cleaned_data['category'])
            if form.cleaned_data.get('subcategory'):
                qs = qs.filter(subcategory=form.cleaned_data['subcategory'])

        # Считаем итоги для отображения
        total_income = sum(
            t.amount for t in qs if t.transaction_type.name == 'Пополнение'
        )
        total_expense = sum(
            t.amount for t in qs if t.transaction_type.name == 'Списание'
        )

        context = {
            'form': form,
            'transactions': qs,
            'total_income': total_income,
            'total_expense': total_expense,
            'total_balance': total_income - total_expense,
        }
        return render(request, self.template_name, context)


# ─── Создание записи ──────────────────────────────────────────────────────────

class TransactionCreateView(View):
    """
    Страница создания новой записи ДДС.
    Форма с динамической фильтрацией категорий и подкатегорий через JS.
    """
    template_name = 'dds/transaction_form.html'

    def get(self, request):
        form = TransactionForm()
        # Устанавливаем дату по умолчанию — сегодня
        form.initial['date'] = timezone.now().date()
        return render(request, self.template_name, {
            'form': form,
            'title': 'Создание записи ДДС',
            'action': 'Создать',
        })

    def post(self, request):
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save()
            messages.success(request, f'Запись успешно создана: {transaction}')
            return redirect('dds:transaction_list')
        return render(request, self.template_name, {
            'form': form,
            'title': 'Создание записи ДДС',
            'action': 'Создать',
        })


# ─── Редактирование записи ────────────────────────────────────────────────────

class TransactionUpdateView(View):
    """
    Страница редактирования существующей записи ДДС.
    """
    template_name = 'dds/transaction_form.html'

    def get(self, request, pk):
        transaction = get_object_or_404(Transaction, pk=pk)
        form = TransactionForm(instance=transaction)
        return render(request, self.template_name, {
            'form': form,
            'title': 'Редактирование записи ДДС',
            'action': 'Сохранить',
            'transaction': transaction,
        })

    def post(self, request, pk):
        transaction = get_object_or_404(Transaction, pk=pk)
        form = TransactionForm(request.POST, instance=transaction)
        if form.is_valid():
            form.save()
            messages.success(request, 'Запись успешно обновлена.')
            return redirect('dds:transaction_list')
        return render(request, self.template_name, {
            'form': form,
            'title': 'Редактирование записи ДДС',
            'action': 'Сохранить',
            'transaction': transaction,
        })


# ─── Удаление записи ──────────────────────────────────────────────────────────

class TransactionDeleteView(View):
    """
    Удаление записи ДДС с подтверждением.
    """
    template_name = 'dds/transaction_confirm_delete.html'

    def get(self, request, pk):
        transaction = get_object_or_404(Transaction, pk=pk)
        return render(request, self.template_name, {'transaction': transaction})

    def post(self, request, pk):
        transaction = get_object_or_404(Transaction, pk=pk)
        transaction.delete()
        messages.success(request, 'Запись успешно удалена.')
        return redirect('dds:transaction_list')


# ─── Управление справочниками ─────────────────────────────────────────────────

class DirectoryView(View):
    """
    Страница управления всеми справочниками:
    статусы, типы, категории, подкатегории.
    Поддерживает добавление, редактирование и удаление.
    """
    template_name = 'dds/directories.html'

    def get_context(self):
        return {
            'statuses': Status.objects.all(),
            'types': TransactionType.objects.all(),
            'categories': Category.objects.select_related('transaction_type').all(),
            'subcategories': Subcategory.objects.select_related('category__transaction_type').all(),
            'status_form': StatusForm(),
            'type_form': TransactionTypeForm(),
            'category_form': CategoryForm(),
            'subcategory_form': SubcategoryForm(),
        }

    def get(self, request):
        return render(request, self.template_name, self.get_context())

    def post(self, request):
        action = request.POST.get('action', '')
        model_type = request.POST.get('model_type', '')

        # ── Добавление ──────────────────────────────────────────────────────
        if action == 'add':
            if model_type == 'status':
                form = StatusForm(request.POST)
                if form.is_valid():
                    form.save()
                    messages.success(request, 'Статус успешно добавлен.')
                else:
                    messages.error(request, f'Ошибка: {form.errors}')

            elif model_type == 'type':
                form = TransactionTypeForm(request.POST)
                if form.is_valid():
                    form.save()
                    messages.success(request, 'Тип операции успешно добавлен.')
                else:
                    messages.error(request, f'Ошибка: {form.errors}')

            elif model_type == 'category':
                form = CategoryForm(request.POST)
                if form.is_valid():
                    form.save()
                    messages.success(request, 'Категория успешно добавлена.')
                else:
                    messages.error(request, f'Ошибка: {form.errors}')

            elif model_type == 'subcategory':
                form = SubcategoryForm(request.POST)
                if form.is_valid():
                    form.save()
                    messages.success(request, 'Подкатегория успешно добавлена.')
                else:
                    messages.error(request, f'Ошибка: {form.errors}')

        # ── Удаление ────────────────────────────────────────────────────────
        elif action == 'delete':
            pk = request.POST.get('pk')
            try:
                if model_type == 'status':
                    obj = get_object_or_404(Status, pk=pk)
                    obj.delete()
                    messages.success(request, f'Статус «{obj.name}» удалён.')
                elif model_type == 'type':
                    obj = get_object_or_404(TransactionType, pk=pk)
                    obj.delete()
                    messages.success(request, f'Тип «{obj.name}» удалён.')
                elif model_type == 'category':
                    obj = get_object_or_404(Category, pk=pk)
                    obj.delete()
                    messages.success(request, f'Категория «{obj.name}» удалена.')
                elif model_type == 'subcategory':
                    obj = get_object_or_404(Subcategory, pk=pk)
                    obj.delete()
                    messages.success(request, f'Подкатегория «{obj.name}» удалена.')
            except ProtectedError:
                messages.error(
                    request,
                    'Невозможно удалить: существуют записи ДДС, использующие этот элемент.'
                )

        # ── Редактирование ──────────────────────────────────────────────────
        elif action == 'edit':
            pk = request.POST.get('pk')
            new_name = request.POST.get('name', '').strip()
            extra_id = request.POST.get('extra_id', '')

            if not new_name:
                messages.error(request, 'Название не может быть пустым.')
            else:
                try:
                    if model_type == 'status':
                        obj = get_object_or_404(Status, pk=pk)
                        obj.name = new_name
                        obj.save()
                        messages.success(request, 'Статус обновлён.')
                    elif model_type == 'type':
                        obj = get_object_or_404(TransactionType, pk=pk)
                        obj.name = new_name
                        obj.save()
                        messages.success(request, 'Тип обновлён.')
                    elif model_type == 'category':
                        obj = get_object_or_404(Category, pk=pk)
                        obj.name = new_name
                        if extra_id:
                            obj.transaction_type = get_object_or_404(TransactionType, pk=extra_id)
                        obj.save()
                        messages.success(request, 'Категория обновлена.')
                    elif model_type == 'subcategory':
                        obj = get_object_or_404(Subcategory, pk=pk)
                        obj.name = new_name
                        if extra_id:
                            obj.category = get_object_or_404(Category, pk=extra_id)
                        obj.save()
                        messages.success(request, 'Подкатегория обновлена.')
                except Exception as e:
                    messages.error(request, f'Ошибка при редактировании: {e}')

        return redirect('dds:directories')


# ─── API endpoints для динамической фильтрации (AJAX) ─────────────────────────

def get_categories_by_type(request):
    """
    API: возвращает JSON список категорий для выбранного типа операции.
    Используется JavaScript на странице создания/редактирования записи.
    GET /api/categories/?type_id=<id>
    """
    type_id = request.GET.get('type_id')
    categories = []
    if type_id:
        try:
            qs = Category.objects.filter(
                transaction_type_id=int(type_id)
            ).values('id', 'name').order_by('name')
            categories = list(qs)
        except (ValueError, TypeError):
            pass
    return JsonResponse({'categories': categories})


def get_subcategories_by_category(request):
    """
    API: возвращает JSON список подкатегорий для выбранной категории.
    Используется JavaScript на странице создания/редактирования записи.
    GET /api/subcategories/?category_id=<id>
    """
    category_id = request.GET.get('category_id')
    subcategories = []
    if category_id:
        try:
            qs = Subcategory.objects.filter(
                category_id=int(category_id)
            ).values('id', 'name').order_by('name')
            subcategories = list(qs)
        except (ValueError, TypeError):
            pass
    return JsonResponse({'subcategories': subcategories})
