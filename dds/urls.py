"""
URL маршруты приложения ДДС.
"""

from django.urls import path
from . import views

app_name = 'dds'

urlpatterns = [
    # ── Главная страница (список записей) ─────────────────────────────────────
    path('', views.TransactionListView.as_view(), name='transaction_list'),

    # ── Создание / редактирование / удаление записей ──────────────────────────
    path('create/', views.TransactionCreateView.as_view(), name='transaction_create'),
    path('<int:pk>/edit/', views.TransactionUpdateView.as_view(), name='transaction_update'),
    path('<int:pk>/delete/', views.TransactionDeleteView.as_view(), name='transaction_delete'),

    # ── Управление справочниками ──────────────────────────────────────────────
    path('directories/', views.DirectoryView.as_view(), name='directories'),

    # ── API для динамической фильтрации (AJAX) ────────────────────────────────
    path('api/categories/', views.get_categories_by_type, name='api_categories'),
    path('api/subcategories/', views.get_subcategories_by_category, name='api_subcategories'),
]
