#!/bin/bash
echo "========================================"
echo " ДДС — Установка и запуск (Mac/Linux)"
echo "========================================"

echo "[1/5] Создание виртуального окружения..."
python3 -m venv venv

echo "[2/5] Активация окружения..."
source venv/bin/activate

echo "[3/5] Установка зависимостей..."
pip install -r requirements.txt

echo "[4/5] Применение миграций..."
python manage.py migrate

echo "[5/5] Заполнение тестовыми данными..."
python manage.py seed_data

echo ""
echo "========================================"
echo " Запуск сервера..."
echo " Откройте браузер: http://127.0.0.1:8000/"
echo "========================================"
python manage.py runserver
