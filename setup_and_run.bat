@echo off
echo ========================================
echo  ДДС — Установка и запуск
echo ========================================
echo.

:: Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден!
    echo Скачайте Python с https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/5] Создание виртуального окружения...
python -m venv venv

echo [2/5] Активация окружения...
call venv\Scripts\activate.bat

echo [3/5] Установка зависимостей...
pip install -r requirements.txt

echo [4/5] Применение миграций...
python manage.py migrate

echo [5/5] Заполнение тестовыми данными...
python manage.py seed_data

echo.
echo ========================================
echo  Запуск сервера...
echo  Откройте браузер: http://127.0.0.1:8000/
echo ========================================
python manage.py runserver
pause
